
import os

import jwt


def _secret():
    secret = os.getenv("JWT_SECRET")
    if secret:
        return secret
    if os.getenv("APP_ENV") == "production":
        raise RuntimeError("JWT_SECRET is required in production")
    return "local-development-secret-do-not-use-in-production"


def createToken(data: dict):
    token = jwt.encode(
        payload=data,
        key=_secret(),
        algorithm='HS256'
    )

    return token


def validateToken(token: str):
    data = jwt.decode(
        token,
        key=_secret(),
        algorithms=['HS256']
    )

    return data
