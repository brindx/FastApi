import os
import subprocess
import sys
import unittest
from pathlib import Path
os.environ["APP_ENV"] = "test"
os.environ["JWT_SECRET"] = "test-secret-for-deployment-checks"
os.environ["LOGIN_EMAIL"] = "carlos@gmail.com"
os.environ["LOGIN_PASSWORD"] = "123456"
os.environ["CORS_ORIGINS"] = "http://testserver"

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import main


class DeploymentApiTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        main.Base.metadata.create_all(bind=self.engine)
        self.test_session = sessionmaker(bind=self.engine)
        self.original_session = main.Session
        main.Session = self.test_session
        self.client = TestClient(main.app)

    def tearDown(self):
        main.Session = self.original_session
        self.client.close()
        self.engine.dispose()

    def login(self):
        return self.client.post(
            "/login",
            json={"email": "carlos@gmail.com", "password": "123456"},
        )

    def auth_headers(self):
        response = self.login()
        self.assertEqual(response.status_code, 200)
        return {"Authorization": f"Bearer {response.json()['token']}"}

    def movie_payload(self, **updates):
        return {
            "title": "Arrival",
            "overview": "A linguist studies an alien arrival.",
            "year": 2016,
            "rating": 8.0,
            "category": "Sci-Fi",
            **updates,
        }

    def test_root_serves_frontend_and_assets(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("/static/script.js", response.text)
        self.assertEqual(self.client.get("/static/script.js").status_code, 200)

    def test_production_requires_environment_secrets(self):
        environment = os.environ.copy()
        environment["APP_ENV"] = "production"
        for key in ("JWT_SECRET", "LOGIN_EMAIL", "LOGIN_PASSWORD"):
            environment.pop(key, None)

        result = subprocess.run(
            [sys.executable, "-c", "import main"],
            cwd=Path(__file__).resolve().parents[1],
            env=environment,
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("are required in production", result.stderr)

    def test_seed_loads_local_movies_and_is_idempotent(self):
        main.seed_movies_if_missing()
        main.seed_movies_if_missing()

        with self.test_session() as db:
            movies = db.query(main.MovieModel).order_by(main.MovieModel.id).all()

        self.assertEqual(
            [(movie.id, movie.title) for movie in movies],
            [
                (2, "Interestelar"),
                (3, "Interestelar"),
                (4, "El Padrino"),
                (5, "El Padrino"),
            ],
        )

    def test_seed_preserves_existing_rows_and_adds_missing_local_movies(self):
        with self.test_session() as db:
            db.add(
                main.MovieModel(
                    id=2,
                    title="Cloud edit",
                    overview="This existing cloud movie stays intact.",
                    year=2020,
                    rating=7.0,
                    category="Drama",
                )
            )
            db.commit()

        main.seed_movies_if_missing()

        with self.test_session() as db:
            movies = db.query(main.MovieModel).order_by(main.MovieModel.id).all()

        self.assertEqual([movie.id for movie in movies], [2, 3, 4, 5])
        self.assertEqual(movies[0].title, "Cloud edit")
        self.assertEqual(movies[1].title, "Interestelar")

    def test_login_rejects_bad_credentials_and_token_excludes_password(self):
        invalid = self.client.post(
            "/login",
            json={"email": "wrong@example.com", "password": "wrong"},
        )
        self.assertEqual(invalid.status_code, 401)

        valid = self.login()
        self.assertEqual(valid.status_code, 200)
        import jwt

        payload = jwt.decode(
            valid.json()["token"],
            "test-secret-for-deployment-checks",
            algorithms=["HS256"],
        )
        self.assertEqual(payload["email"], "carlos@gmail.com")
        self.assertNotIn("password", payload)

    def test_all_movie_routes_require_a_valid_bearer_token(self):
        protected_requests = [
            ("get", "/movies"),
            ("get", "/movies/1"),
            ("get", "/movies/?category=Sci-Fi"),
            ("post", "/movies", self.movie_payload()),
            ("put", "/movies/1", self.movie_payload()),
            ("delete", "/movies/1"),
        ]
        for method, url, *body in protected_requests:
            request_options = {}
            if body:
                request_options["json"] = body[0]
            response = getattr(self.client, method)(url, **request_options)
            self.assertEqual(response.status_code, 401, f"{method.upper()} {url}")

        expired_or_invalid = self.client.get(
            "/movies",
            headers={"Authorization": "Bearer not-a-token"},
        )
        self.assertEqual(expired_or_invalid.status_code, 401)

    def test_authenticated_crud_persists_values_and_returns_not_found(self):
        headers = self.auth_headers()
        created = self.client.post(
            "/movies", json=self.movie_payload(), headers=headers
        )
        self.assertEqual(created.status_code, 201)
        movie_id = created.json()["movie"]["id"]

        fetched = self.client.get(f"/movies/{movie_id}", headers=headers)
        self.assertEqual(fetched.status_code, 200)
        self.assertEqual(fetched.json()["title"], "Arrival")

        filtered = self.client.get(
            "/movies/?category=Sci-Fi", headers=headers
        )
        self.assertEqual(len(filtered.json()), 1)

        updated = self.client.put(
            f"/movies/{movie_id}",
            json=self.movie_payload(title="Arrival Updated"),
            headers=headers,
        )
        self.assertEqual(updated.status_code, 200)
        confirmed = self.client.get(f"/movies/{movie_id}", headers=headers)
        self.assertEqual(confirmed.json()["title"], "Arrival Updated")

        deleted = self.client.delete(f"/movies/{movie_id}", headers=headers)
        self.assertEqual(deleted.status_code, 200)
        missing = self.client.get(f"/movies/{movie_id}", headers=headers)
        self.assertEqual(missing.status_code, 404)

    def test_cors_allows_configured_origin_only(self):
        allowed = self.client.options(
            "/login",
            headers={
                "Origin": "http://testserver",
                "Access-Control-Request-Method": "POST",
            },
        )
        self.assertEqual(
            allowed.headers.get("access-control-allow-origin"),
            "http://testserver",
        )

        blocked = self.client.options(
            "/login",
            headers={
                "Origin": "https://untrusted.example",
                "Access-Control-Request-Method": "POST",
            },
        )
        self.assertNotIn("access-control-allow-origin", blocked.headers)


if __name__ == "__main__":
    unittest.main()
