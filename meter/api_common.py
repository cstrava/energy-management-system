from contextlib import asynccontextmanager
from typing import Annotated

import jwt
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import AfterValidator, BaseModel, StringConstraints
from starlette.exceptions import HTTPException as StarletteHTTPException

from database import connect
from security import claims_for, user_identity


bearer = HTTPBearer(auto_error=False)


def create_app(title, schema, *, synchronization=None, initialize=None):
    @asynccontextmanager
    async def lifespan(application):
        with connect() as database:
            database.execute("SELECT pg_advisory_xact_lock(92714)")
            database.execute(schema.read_text())
            if initialize:
                initialize(database)
        if synchronization is not None:
            synchronization.start()
        try:
            yield
        finally:
            if synchronization is not None:
                synchronization.stop()

    app = FastAPI(
        title=title, lifespan=lifespan, docs_url="/swagger-ui/index.html",
        openapi_url="/v3/api-docs", redoc_url=None, redirect_slashes=False,
    )

    @app.get("/swagger-ui.html", include_in_schema=False)
    def swagger():
        return RedirectResponse("/swagger-ui/index.html")

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, error: StarletteHTTPException):
        return JSONResponse(
            {"status": error.status_code, "message": error.detail, "path": request.url.path},
            status_code=error.status_code, headers=error.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, error: RequestValidationError):
        return JSONResponse(
            {"status": 400, "message": "Invalid request", "path": request.url.path},
            status_code=400,
        )

    return app


def bearer_token(credentials):
    if credentials is None:
        unauthorized()
    return credentials.credentials


def unauthorized():
    raise HTTPException(401, "Authentication required", headers={"WWW-Authenticate": "Bearer"})


def parsed_claims(token, audience=None):
    try:
        return claims_for(token, audience)
    except jwt.InvalidAudienceError as error:
        raise HTTPException(403, "Invalid token audience") from error
    except jwt.MissingRequiredClaimError as error:
        if error.claim == "aud":
            raise HTTPException(403, "Invalid token audience") from error
        unauthorized()
    except jwt.InvalidTokenError:
        unauthorized()


def access(*roles):
    def authenticated(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
        token = bearer_token(credentials)
        claims = parsed_claims(token)
        if claims["role"] not in roles:
            raise HTTPException(403, "Insufficient permissions")
        try:
            user_id, _ = user_identity(claims, roles)
        except jwt.InvalidTokenError:
            unauthorized()
        return user_id, claims["role"], token
    return authenticated


def internal(audience):
    def authorized(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
        claims = parsed_claims(bearer_token(credentials), audience)
        if claims["role"] != "SERVICE" or claims["sub"] != "auth-service":
            raise HTTPException(403, "Invalid service token")
    return authorized


def non_blank(value):
    if not value.strip():
        raise ValueError("Must not be blank")
    return value


class ProfileInput(BaseModel):
    username: Annotated[str, StringConstraints(min_length=3, max_length=50), AfterValidator(non_blank)]
    name: Annotated[str, StringConstraints(max_length=255), AfterValidator(non_blank)]
