import os
from pathlib import Path
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import Depends, HTTPException, Response
from pydantic import BaseModel, FiniteFloat, StringConstraints

from api_common import access, create_app, internal
from database import connect, lock_owner
from service_http import ServiceError, call_service
from synchronization import Synchronization


app = create_app("Device Service", Path(__file__).with_name("schema.sql"), synchronization=Synchronization("device"))
reader = access("ADMIN", "CLIENT")
administrator = access("ADMIN")
user_service_url = os.getenv("USER_SERVICE_URL", "http://user-service:8080")


class DeviceInput(BaseModel):
    name: Annotated[str, StringConstraints(max_length=255)]
    description: Annotated[str, StringConstraints(max_length=255)] | None = None
    maximumConsumption: FiniteFloat
    userId: UUID | None = None


class Device(BaseModel):
    id: UUID
    name: str
    description: str | None
    maximumConsumption: float
    userId: UUID | None


@app.get("/devices")
def list_devices(userId: UUID | None = None, authenticated=Depends(reader)) -> list[Device]:
    subject, role, _ = authenticated
    owner = userId if role == "ADMIN" else subject
    with connect() as database:
        if owner is not None:
            return database.execute("""
                SELECT id, name, description, maximum_consumption AS "maximumConsumption", user_id AS "userId"
                FROM devices WHERE user_id = %s ORDER BY name, id
                """, (owner,)).fetchall()
        return database.execute("""
            SELECT id, name, description, maximum_consumption AS "maximumConsumption", user_id AS "userId"
            FROM devices ORDER BY name, id
            """).fetchall()


@app.get("/devices/{id}")
def get_device(id: UUID, authenticated=Depends(reader)) -> Device:
    subject, role, _ = authenticated
    with connect() as database:
        device = database.execute("""
            SELECT id, name, description, maximum_consumption AS "maximumConsumption", user_id AS "userId"
            FROM devices WHERE id = %s
            """, (id,)).fetchone()
    if device is None:
        raise HTTPException(404, "Device not found")
    if role == "CLIENT" and device["userId"] != subject:
        raise HTTPException(403, "You cannot access this device")
    return device


@app.post("/devices")
def create_device(body: DeviceInput, authenticated=Depends(administrator)) -> Device:
    with connect() as database:
        require_owner(database, body.userId, authenticated[2])
        return database.execute("""
            INSERT INTO devices (id, name, description, maximum_consumption, user_id) VALUES (%s, %s, %s, %s, %s)
            RETURNING id, name, description, maximum_consumption AS "maximumConsumption", user_id AS "userId"
            """, (uuid4(), body.name, body.description, body.maximumConsumption, body.userId)).fetchone()


@app.put("/devices/{id}")
def update_device(id: UUID, body: DeviceInput, authenticated=Depends(administrator)) -> Device:
    with connect() as database:
        if database.execute("SELECT id FROM devices WHERE id = %s", (id,)).fetchone() is None:
            raise HTTPException(404, "Device not found")
        require_owner(database, body.userId, authenticated[2])
        device = database.execute("""
            UPDATE devices SET name = %s, description = %s, maximum_consumption = %s, user_id = %s
            WHERE id = %s
            RETURNING id, name, description, maximum_consumption AS "maximumConsumption", user_id AS "userId"
            """, (body.name, body.description, body.maximumConsumption, body.userId, id)).fetchone()
        if device is None:
            raise HTTPException(404, "Device not found")
        return device


@app.delete("/devices/{id}", status_code=204, dependencies=[Depends(administrator)])
def delete_device(id: UUID):
    with connect() as database:
        if not database.execute("DELETE FROM devices WHERE id = %s", (id,)).rowcount:
            raise HTTPException(404, "Device not found")
    return Response(status_code=204)


@app.put("/devices/internal/unassign/{user_id}", status_code=204, include_in_schema=False,
         dependencies=[Depends(internal("device-service"))])
def unassign_devices(user_id: UUID):
    with connect() as database:
        lock_owner(database, user_id)
        database.execute("UPDATE devices SET user_id = NULL WHERE user_id = %s", (user_id,))
    return Response(status_code=204)


def require_owner(database, owner, token):
    if owner is None:
        return
    lock_owner(database, owner)
    known = database.execute("SELECT deleted FROM known_users WHERE id = %s", (owner,)).fetchone()
    if known and known["deleted"]:
        raise HTTPException(422, "Unknown device owner")
    try:
        call_service(user_service_url, f"/users/{owner}", token)
    except ServiceError as error:
        if error.status == 404:
            raise HTTPException(422, "Unknown device owner") from error
        raise HTTPException(503, "Cannot verify device owner") from error
