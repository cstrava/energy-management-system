import base64
import os
from uuid import UUID

import jwt


SECRET = base64.b64decode(os.environ["APP_JWT_SECRET"], validate=True)
if len(SECRET) < 32:
    raise ValueError("JWT secret must contain at least 32 bytes")


def identity(token, roles):
    claims = jwt.decode(
        token, SECRET, algorithms=["HS256"], issuer="energy-management-auth",
        options={"require": ["exp", "sub", "role"]},
    )
    if claims["role"] not in roles:
        raise jwt.InvalidTokenError("Invalid role")
    try:
        return UUID(claims["sub"]), claims
    except (ValueError, TypeError) as error:
        raise jwt.InvalidTokenError("Invalid subject") from error
