import base64
import os
from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt


SECRET = base64.b64decode(os.environ["APP_JWT_SECRET"], validate=True)
ISSUER = "energy-management-auth"
if len(SECRET) < 32:
    raise ValueError("JWT secret must contain at least 32 bytes")


def claims_for(token, audience=None):
    return jwt.decode(
        token, SECRET, algorithms=["HS256"], issuer=ISSUER, audience=audience,
        options={"require": ["exp", "sub", "role"]},
    )


def identity(token, roles):
    return user_identity(claims_for(token), roles)


def user_identity(claims, roles):
    if claims["role"] not in roles:
        raise jwt.InvalidTokenError("Invalid role")
    try:
        return UUID(claims["sub"]), claims
    except (ValueError, TypeError) as error:
        raise jwt.InvalidTokenError("Invalid subject") from error


def issue_token(subject, role, **claims):
    now = datetime.now(timezone.utc)
    duration = timedelta(minutes=2) if role == "SERVICE" else timedelta(hours=1)
    return jwt.encode({
        **claims, "iss": ISSUER, "sub": str(subject), "role": role,
        "iat": now, "exp": now + duration,
    }, SECRET, algorithm="HS256")
