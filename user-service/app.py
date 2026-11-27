from pathlib import Path
from uuid import UUID

from fastapi import Depends, HTTPException, Response
from psycopg.errors import UniqueViolation
from pydantic import BaseModel

from api_common import ProfileInput, access, create_app, internal
from database import connect
from synchronization import Synchronization


app = create_app("User Service", Path(__file__).with_name("schema.sql"), synchronization=Synchronization("user"))
administrator = access("ADMIN")
profile_service = internal("user-service")


class ProfileRegistration(ProfileInput):
    userId: UUID


class UserProfile(BaseModel):
    id: UUID
    username: str
    name: str | None
    role: str | None


@app.get("/users", dependencies=[Depends(administrator)])
def list_users() -> list[UserProfile]:
    with connect() as database:
        return database.execute("SELECT id, username, name, role FROM users ORDER BY username").fetchall()


@app.get("/users/{id}", dependencies=[Depends(administrator)])
def get_user(id: UUID) -> UserProfile:
    with connect() as database:
        user = database.execute("SELECT id, username, name, role FROM users WHERE id = %s", (id,)).fetchone()
    if user is None:
        raise HTTPException(404, "User not found")
    return user


@app.post("/users", include_in_schema=False, dependencies=[Depends(access("ADMIN", "CLIENT"))])
@app.api_route("/users/{id}", methods=["PUT", "DELETE"], include_in_schema=False,
               dependencies=[Depends(access("ADMIN", "CLIENT"))])
def direct_profile_write():
    raise HTTPException(403, "Use the authenticated account management endpoints")


@app.post("/users/internal/profiles", status_code=201, include_in_schema=False, dependencies=[Depends(profile_service)])
def create_profile(body: ProfileRegistration) -> UserProfile:
    try:
        with connect() as database:
            user = database.execute("""
                INSERT INTO users (id, username, name, role) VALUES (%s, %s, %s, 'CLIENT')
                ON CONFLICT (id) DO NOTHING RETURNING id, username, name, role
                """, (body.userId, body.username, body.name)).fetchone()
            if user is None:
                user = database.execute("""
                    SELECT id, username, name, role FROM users
                    WHERE id = %s AND username = %s AND name = %s AND role = 'CLIENT'
                    """, (body.userId, body.username, body.name)).fetchone()
            if user is None:
                raise HTTPException(409, "User ID already exists")
            return user
    except UniqueViolation as error:
        raise HTTPException(409, "Username already exists") from error


@app.put("/users/internal/profiles/{id}", include_in_schema=False, dependencies=[Depends(profile_service)])
def update_profile(id: UUID, body: ProfileInput) -> UserProfile:
    try:
        with connect() as database:
            require_client(database, id)
            return database.execute("""
                UPDATE users SET username = %s, name = %s WHERE id = %s
                RETURNING id, username, name, role
                """, (body.username, body.name, id)).fetchone()
    except UniqueViolation as error:
        raise HTTPException(409, "Username already exists") from error


@app.delete("/users/internal/profiles/{id}", status_code=204, include_in_schema=False,
            dependencies=[Depends(profile_service)])
def delete_profile(id: UUID):
    with connect() as database:
        role = database.execute("SELECT role FROM users WHERE id = %s FOR UPDATE", (id,)).fetchone()
        if role is not None:
            if role["role"] != "CLIENT":
                raise HTTPException(403, "Only CLIENT profiles can be deleted")
            database.execute("DELETE FROM users WHERE id = %s", (id,))
    return Response(status_code=204)


def require_client(database, user_id):
    user = database.execute("SELECT role FROM users WHERE id = %s FOR UPDATE", (user_id,)).fetchone()
    if user is None:
        raise HTTPException(404, "User not found")
    if user["role"] != "CLIENT":
        raise HTTPException(403, "Only CLIENT profiles can be edited")
