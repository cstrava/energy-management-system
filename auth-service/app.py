import os
from pathlib import Path
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import Depends, HTTPException, Response
from psycopg.errors import UniqueViolation
from pydantic import AfterValidator, BaseModel, StringConstraints

from api_common import ProfileInput, access, create_app, non_blank
from database import connect
from migration import migrate_legacy_users
from passwords import hash_password, matches_password
from security import issue_token
from service_http import ServiceError, call_service


app = create_app("Auth Service", Path(__file__).with_name("schema.sql"), initialize=migrate_legacy_users)
administrator = access("ADMIN")
reader = access("ADMIN", "CLIENT")
user_service_url = os.getenv("USER_SERVICE_URL", "http://user-service:8080")
device_service_url = os.getenv("DEVICE_SERVICE_URL", "http://device-service:8081")


class LoginInput(BaseModel):
    username: Annotated[str, AfterValidator(non_blank)]
    password: Annotated[str, AfterValidator(non_blank)]


class Registration(ProfileInput):
    password: Annotated[str, StringConstraints(min_length=8, max_length=100), AfterValidator(non_blank)]


class ProfileResponse(BaseModel):
    userId: UUID
    username: str
    name: str
    role: str


class LoginResponse(BaseModel):
    token: str
    tokenType: str
    userId: UUID
    username: str
    role: str


@app.post("/auth/login")
def login(body: LoginInput) -> LoginResponse:
    with connect() as database:
        credential = database.execute("""
            SELECT user_id, username, password_hash, role, pending_delete FROM credentials WHERE username = %s
            """, (body.username,)).fetchone()
    if credential is None:
        raise HTTPException(401, "Invalid username or password")
    if credential["pending_delete"]:
        raise HTTPException(403, "Account is pending deletion")
    if not matches_password(body.password, credential["password_hash"]):
        raise HTTPException(401, "Invalid username or password")
    user_id, username, role = credential["user_id"], credential["username"], credential["role"]
    return LoginResponse(
        token=issue_token(user_id, role, username=username),
        tokenType="Bearer", userId=user_id, username=username, role=role,
    )


@app.post("/auth/register", status_code=201)
def register(body: Registration) -> ProfileResponse:
    return register_client(body)


@app.post("/auth/admin/users", status_code=201)
def register_for_admin(body: Registration, authenticated=Depends(administrator)) -> ProfileResponse:
    with connect() as database:
        require_admin(database, authenticated[0])
    return register_client(body)


@app.put("/auth/admin/users/{id}")
def update_account(id: UUID, body: ProfileInput, authenticated=Depends(administrator)) -> ProfileResponse:
    username = body.username.strip()
    if len(username) < 3:
        raise HTTPException(400, "Invalid username")
    profile = ProfileInput(username=username, name=body.name.strip())
    try:
        with connect() as database:
            require_admin(database, authenticated[0])
            target = lock_client(database, id, "edited")
            if target["pending_delete"]:
                raise HTTPException(409, "Account is pending deletion")
            database.execute("UPDATE credentials SET username = %s WHERE user_id = %s", (profile.username, id))
            update_remote_profile(id, profile)
    except UniqueViolation as error:
        raise HTTPException(409, "Username already exists") from error
    except ServiceError as error:
        raise HTTPException(502, "Could not update user profile") from error
    return ProfileResponse(userId=id, username=profile.username, name=profile.name, role="CLIENT")


@app.delete("/auth/admin/users/{id}", status_code=204)
def delete_account(id: UUID, authenticated=Depends(administrator)):
    with connect() as database:
        require_admin(database, authenticated[0])
        lock_client(database, id, "deleted")
        database.execute("UPDATE credentials SET pending_delete = true WHERE user_id = %s", (id,))
    try:
        with connect() as database:
            if database.execute("SELECT id FROM credentials WHERE user_id = %s FOR UPDATE", (id,)).fetchone():
                service_request(device_service_url, "device-service", f"/devices/internal/unassign/{id}", "PUT")
                service_request(user_service_url, "user-service", f"/users/internal/profiles/{id}", "DELETE")
                database.execute("DELETE FROM credentials WHERE user_id = %s", (id,))
    except ServiceError as error:
        raise HTTPException(502, "Deletion incomplete. Retry the operation.") from error
    return Response(status_code=204)


@app.get("/internal/gateway/admin", include_in_schema=False, dependencies=[Depends(administrator)])
@app.get("/internal/gateway/reader", include_in_schema=False, dependencies=[Depends(reader)])
def authorize_gateway():
    return Response(status_code=200)


def register_client(body):
    user_id = uuid4()
    password_hash = hash_password(body.password)
    try:
        with connect() as database:
            database.execute("""
                INSERT INTO credentials (id, user_id, username, password_hash, role) VALUES (%s, %s, %s, %s, 'CLIENT')
                """, (uuid4(), user_id, body.username, password_hash))
            service_request(user_service_url, "user-service", "/users/internal/profiles", "POST", {
                "userId": str(user_id), "username": body.username, "name": body.name,
            })
    except UniqueViolation as error:
        raise HTTPException(409, "Username already exists") from error
    except ServiceError as error:
        raise HTTPException(502, "Could not create user profile") from error
    return ProfileResponse(userId=user_id, username=body.username, name=body.name, role="CLIENT")


def update_remote_profile(user_id, profile):
    service_request(
        user_service_url, "user-service", f"/users/internal/profiles/{user_id}", "PUT", profile.model_dump(),
    )


def require_admin(database, user_id):
    credential = database.execute("SELECT role, pending_delete FROM credentials WHERE user_id = %s", (user_id,)).fetchone()
    if credential is None or credential["role"] != "ADMIN" or credential["pending_delete"]:
        raise HTTPException(403, "Administrator privileges required")


def lock_client(database, user_id, operation):
    credential = database.execute("""
        SELECT role, pending_delete FROM credentials WHERE user_id = %s FOR UPDATE
        """, (user_id,)).fetchone()
    if credential is None:
        raise HTTPException(404, "User not found")
    if credential["role"] != "CLIENT":
        raise HTTPException(403, f"Only CLIENT accounts can be {operation}")
    return credential


def service_request(url, service, path, method, body=None):
    token = issue_token("auth-service", "SERVICE", aud=[service])
    return call_service(url, path, token, method=method, body=body)
