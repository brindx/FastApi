from fastapi import FastAPI, Body, Path, Query, Depends, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.security import HTTPBearer
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List
from user_jwt import createToken, validateToken
from db.database import Session, engine, Base
from models.movie import Movie as MovieModel
from sqlalchemy import select


app = FastAPI(
    title='Aprendiendo FastAPi',
    description='Una api en los primeros pasos',
    version='0.0.1'
)


# Habilitar CORS para permitir consumo desde frontend desplegado en otro origen
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Crear las tablas en la base de datos (ORM SQLAlchemy)
Base.metadata.create_all(bind=engine)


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
    async def __call__(self, request: Request):
        auth = await super().__call__(request)

        data = validateToken(auth.credentials)

        if data['email'] != 'carlos@gmail.com':
            raise HTTPException(
                status_code=403,
                detail='Credenciales no son validas'
            )

        return data


@app.get("/", tags=['inicio'])
def read_root():
    return HTMLResponse('<h2>Hola mundo!</h2>')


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


@app.get('/movies/{id}', tags=['Movies'], status_code=200)
def get_movie(id: int = Path(ge=1, le=100)):
    db = Session()
    data = db.execute(
        select(MovieModel).where(MovieModel.id == id)
    ).scalars().first()
    db.close()
    if not data:
        return []
    return JSONResponse(content=jsonable_encoder(data))


@app.get('/movies/', tags=['Movies'])
def get_movies_by_category(
    category: str = Query(min_length=3, max_length=15)
):
    db = Session()
    data = db.execute(
        select(MovieModel).where(MovieModel.category == category)
    ).scalars().all()
    db.close()
    return JSONResponse(content=jsonable_encoder(data))


@app.post('/movies', tags=['Movies'], status_code=201)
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


@app.put('/movies/{id}', tags=['Movies'], status_code=200)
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


@app.delete('/movies/{id}', tags=['Movies'], status_code=200)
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
    if user.email == 'carlos@gmail.com' and user.password == '123456':
        token = createToken(user.model_dump())

        return JSONResponse(
            content={
                'token': token
            }
        )