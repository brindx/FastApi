import os
import json
from pathlib import Path as FilePath

from fastapi import FastAPI, Path, Query, Depends, Request, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.security import HTTPBearer
from fastapi.staticfiles import StaticFiles
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional
from jwt import InvalidTokenError
from user_jwt import createToken, validateToken
from db.database import Session, engine, Base
from models.movie import Movie as MovieModel
from sqlalchemy import select


APP_ENV = os.getenv("APP_ENV", "development")
LOGIN_EMAIL = os.getenv("LOGIN_EMAIL", "carlos@gmail.com")
LOGIN_PASSWORD = os.getenv("LOGIN_PASSWORD", "123456")
if APP_ENV == "production" and (
    not os.getenv("JWT_SECRET")
    or not os.getenv("LOGIN_EMAIL")
    or not os.getenv("LOGIN_PASSWORD")
):
    raise RuntimeError(
        "JWT_SECRET, LOGIN_EMAIL, and LOGIN_PASSWORD are required in production"
    )

FRONTEND_DIR = FilePath(__file__).parent / "frontend"
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://127.0.0.1:4000,http://localhost:4000",
    ).split(",")
    if origin.strip()
]

app = FastAPI(
    title='Aprendiendo FastAPi',
    description='Una api en los primeros pasos',
    version='0.0.1'
)


# Habilitar CORS para permitir consumo desde frontend desplegado en otro origen
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


# Crear las tablas en la base de datos (ORM SQLAlchemy)
Base.metadata.create_all(bind=engine)


def seed_movies_if_missing():
    with open(
        FilePath(__file__).parent / "db" / "seed_movies.json",
        encoding="utf-8",
    ) as seed_file:
        seed_movies = json.load(seed_file)

    db = Session()
    try:
        existing_ids = set(db.execute(select(MovieModel.id)).scalars().all())
        missing_movies = [
            MovieModel(**movie)
            for movie in seed_movies
            if movie["id"] not in existing_ids
        ]
        if missing_movies:
            db.add_all(missing_movies)
            db.commit()
    finally:
        db.close()


seed_movies_if_missing()
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


# Schema Pydantic para request / response
class Movie(BaseModel):
    id: Optional[int] = None
    title: str = Field(
        default='Titulo de la pelicula',
        min_length=5,
        max_length=60
    )
    overview: str = Field(
        default='Descripcion de la pelicula',
        min_length=15,
        max_length=60
    )
    year: int = Field(default=2023)
    rating: float = Field(ge=1, le=10)
    category: str = Field(
        min_length=3,
        max_length=15,
        default='Aqui va la categoria'
    )


class User(BaseModel):
    email: str
    password: str


class BearerJWT(HTTPBearer):
    def __init__(self):
        super().__init__(auto_error=False)

    async def __call__(self, request: Request):
        auth = await super().__call__(request)

        if not auth:
            raise HTTPException(
                status_code=401,
                detail='Se requiere autenticacion Bearer',
                headers={"WWW-Authenticate": "Bearer"},
            )

        try:
            data = validateToken(auth.credentials)
        except InvalidTokenError as exc:
            raise HTTPException(
                status_code=401,
                detail='Token invalido o expirado',
                headers={"WWW-Authenticate": "Bearer"},
            ) from exc

        if data.get('email') != LOGIN_EMAIL:
            raise HTTPException(
                status_code=401,
                detail='Credenciales no son validas',
                headers={"WWW-Authenticate": "Bearer"},
            )

        return data


@app.get("/", tags=['inicio'])
def read_root():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get(
    '/movies',
    tags=['Movies'],
    dependencies=[Depends(BearerJWT())]
)
def get_movies():
    db = Session()
    data = db.execute(select(MovieModel)).scalars().all()
    db.close()
    return JSONResponse(content=jsonable_encoder(data))


@app.get(
    '/movies/{id}',
    tags=['Movies'],
    status_code=200,
    dependencies=[Depends(BearerJWT())],
)
def get_movie(id: int = Path(ge=1, le=100)):
    db = Session()
    data = db.execute(
        select(MovieModel).where(MovieModel.id == id)
    ).scalars().first()
    db.close()
    if not data:
        raise HTTPException(
            status_code=404,
            detail='No se encontro la pelicula',
        )
    return JSONResponse(content=jsonable_encoder(data))


@app.get(
    '/movies/',
    tags=['Movies'],
    dependencies=[Depends(BearerJWT())],
)
def get_movies_by_category(
    category: str = Query(min_length=3, max_length=15)
):
    db = Session()
    data = db.execute(
        select(MovieModel).where(MovieModel.category == category)
    ).scalars().all()
    db.close()
    return JSONResponse(content=jsonable_encoder(data))


@app.post(
    '/movies',
    tags=['Movies'],
    status_code=201,
    dependencies=[Depends(BearerJWT())],
)
def create_movie(movie: Movie):
    db = Session()
    new_movie = MovieModel(
        title=movie.title,
        overview=movie.overview,
        year=movie.year,
        rating=movie.rating,
        category=movie.category
    )
    db.add(new_movie)
    db.commit()
    db.refresh(new_movie)
    db.close()

    return JSONResponse(
        status_code=201,
        content={
            'message': 'Se ha cargado una nueva pelicula',
            'movie': jsonable_encoder(new_movie)
        }
    )


@app.put(
    '/movies/{id}',
    tags=['Movies'],
    status_code=200,
    dependencies=[Depends(BearerJWT())],
)
def update_movie(id: int, movie: Movie):
    db = Session()
    data = db.execute(
        select(MovieModel).where(MovieModel.id == id)
    ).scalars().first()

    if not data:
        db.close()
        return JSONResponse(
            status_code=404,
            content={'message': 'No se encontro la pelicula'}
        )

    data.title = movie.title
    data.overview = movie.overview
    data.year = movie.year
    data.rating = movie.rating
    data.category = movie.category

    db.commit()
    db.close()

    return JSONResponse(
        content={
            'message': 'Se ha modificado la pelicula'
        }
    )


@app.delete(
    '/movies/{id}',
    tags=['Movies'],
    status_code=200,
    dependencies=[Depends(BearerJWT())],
)
def delete_movie(id: int):
    db = Session()
    data = db.execute(
        select(MovieModel).where(MovieModel.id == id)
    ).scalars().first()

    if not data:
        db.close()
        return JSONResponse(
            status_code=404,
            content={'message': 'No se encontro la pelicula'}
        )

    db.delete(data)
    db.commit()
    db.close()

    return JSONResponse(
        content={
            'message': 'Se ha eliminado una pelicula'
        }
    )


@app.post('/login', tags=['authentication'])
def login(user: User):
    if user.email == LOGIN_EMAIL and user.password == LOGIN_PASSWORD:
        token = createToken({"email": user.email})

        return JSONResponse(
            content={
                'token': token
            }
        )
    raise HTTPException(
        status_code=401,
        detail='Correo o contrasena incorrectos',
    )