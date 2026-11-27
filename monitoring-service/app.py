import json
import logging
import os
from contextlib import asynccontextmanager
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from threading import Thread
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import UUID

import jwt
import psycopg
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from broker import CENTRAL_QUEUE, MONITORING_SYNC, SYNC_EXCHANGE, InvalidMessage, consume, queue
from readings import reading
from security import identity


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("monitoring")
bearer = HTTPBearer(auto_error=False)
DSN = os.environ["DATABASE_URL"]
DEVICE_SERVICE_URL = os.getenv("DEVICE_SERVICE_URL", "http://device-service:8081")


def setup(channel):
    channel.exchange_declare(exchange=SYNC_EXCHANGE, exchange_type="topic", durable=True)
    queue(channel, MONITORING_SYNC)
    channel.queue_bind(queue=MONITORING_SYNC, exchange=SYNC_EXCHANGE, routing_key="device")
    queue(channel, CENTRAL_QUEUE)
    return MONITORING_SYNC, CENTRAL_QUEUE


def synchronize(body):
    try:
        data = json.loads(body)
        params = (
            UUID(data["id"]), int(data["revision"]), data["deleted"],
            UUID(data["owner_id"]) if data["owner_id"] else None, data["name"], data["limit"],
        )
    except (KeyError, ValueError, TypeError) as error:
        raise InvalidMessage("Invalid device event") from error
    with psycopg.connect(DSN) as database:
        database.execute("""
            INSERT INTO monitored_devices (id, revision, deleted, owner_id, name, hourly_limit)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (id) DO UPDATE
            SET revision = excluded.revision, deleted = excluded.deleted,
                owner_id = excluded.owner_id, name = excluded.name, hourly_limit = excluded.hourly_limit
            WHERE monitored_devices.revision < excluded.revision
            """, params)


def ingest(body):
    timestamp, device_id, value = reading(body)
    hour = timestamp.replace(minute=0, second=0, microsecond=0)
    with psycopg.connect(DSN) as database:
        total = database.execute("""
            WITH inserted AS (
                INSERT INTO measurements (device_id, measured_at, kwh)
                VALUES (%s, %s, %s)
                ON CONFLICT DO NOTHING
                RETURNING device_id, kwh
            )
            INSERT INTO hourly_consumption (device_id, hour_start, kwh)
            SELECT device_id, %s, kwh FROM inserted
            ON CONFLICT (device_id, hour_start)
            DO UPDATE SET kwh = hourly_consumption.kwh + excluded.kwh
            RETURNING kwh
            """, (device_id, timestamp, value, hour)).fetchone()
    if total:
        logger.info("Processed device=%s timestamp=%s interval_kWh=%s hourly_kWh=%s",
                    device_id, timestamp, value, total[0])
    else:
        logger.info("Ignored duplicate device=%s timestamp=%s", device_id, timestamp)


def process(channel, source, body):
    if source == MONITORING_SYNC:
        synchronize(body)
    else:
        ingest(body)


@asynccontextmanager
async def lifespan(application):
    with psycopg.connect(DSN) as database:
        database.execute("SELECT pg_advisory_xact_lock(62417)")
        database.execute(Path(__file__).with_name("schema.sql").read_text())
    Thread(target=consume, args=(setup, process),
           kwargs={"quarantine": "monitoring.invalid"}, daemon=True).start()
    yield


app = FastAPI(lifespan=lifespan)


def owned_device(device_id, credentials):
    if credentials is None:
        raise HTTPException(401, "Authentication required")
    token = credentials.credentials
    try:
        owner, _ = identity(token, {"CLIENT"})
    except jwt.InvalidTokenError as error:
        raise HTTPException(403, "Client access required") from error
    request = Request(f"{DEVICE_SERVICE_URL}/devices/{device_id}", headers={
        "Authorization": f"Bearer {token}",
    })
    try:
        with urlopen(request, timeout=3) as response:
            device = json.load(response)
    except HTTPError as error:
        if error.code in (401, 403, 404):
            raise HTTPException(error.code, "Device access denied") from error
        raise HTTPException(503, "Device ownership is unavailable") from error
    except (URLError, TimeoutError) as error:
        raise HTTPException(503, "Device ownership is unavailable") from error
    if device["userId"] != str(owner):
        raise HTTPException(403, "Device access denied")


@app.get("/monitoring/devices/{device_id}/daily")
def daily(device_id: UUID, day: date, credentials: HTTPAuthorizationCredentials = Depends(bearer)):
    owned_device(device_id, credentials)
    start = datetime.combine(day, time.min, tzinfo=timezone.utc)
    end = start + timedelta(days=1)
    with psycopg.connect(DSN) as database:
        rows = database.execute("""
            SELECT hour_start, kwh FROM hourly_consumption
            WHERE device_id = %s AND hour_start >= %s AND hour_start < %s
            """, (device_id, start, end)).fetchall()
    totals = {hour: float(value) for hour, value in rows}
    return {
        "date": day, "timezone": "UTC",
        "hours": [
            {"start": hour, "kwh": totals.get(hour, 0)}
            for hour in (start + timedelta(hours=index) for index in range(24))
        ],
    }
