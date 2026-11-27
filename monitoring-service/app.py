import json
import logging
import os
from contextlib import asynccontextmanager
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from threading import Thread
from urllib.error import URLError
from uuid import UUID

import jwt
import psycopg
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from alerts import evaluate_pending, lock_device, publish_alerts, record_alert
from broker import MONITORING_SYNC, SYNC_EXCHANGE, InvalidMessage, consume, queue
from device_access import current_owner
from readings import reading
from routing import ingest_queue
from security import identity


logging.basicConfig(level=logging.INFO)
logging.getLogger("pika").setLevel(logging.WARNING)
logger = logging.getLogger("monitoring")
bearer = HTTPBearer(auto_error=False)
DSN = os.environ["DATABASE_URL"]
REPLICA = int(os.getenv("MONITORING_REPLICA", "1"))


def setup(channel):
    channel.exchange_declare(exchange=SYNC_EXCHANGE, exchange_type="topic", durable=True)
    queue(channel, MONITORING_SYNC)
    channel.queue_bind(queue=MONITORING_SYNC, exchange=SYNC_EXCHANGE, routing_key="device")
    ingest = ingest_queue(REPLICA)
    queue(channel, ingest)
    return MONITORING_SYNC, ingest


def synchronize(body):
    try:
        data = json.loads(body)
        params = (
            UUID(data["id"]), int(data["revision"]), data["deleted"],
            UUID(data["owner_id"]) if data["owner_id"] else None, data["name"], data["limit"],
        )
    except (KeyError, ValueError, TypeError, AttributeError) as error:
        raise InvalidMessage("Invalid device event") from error
    with psycopg.connect(DSN) as database:
        lock_device(database, params[0])
        changed = database.execute("""
            INSERT INTO monitored_devices (id, revision, deleted, owner_id, name, hourly_limit)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (id) DO UPDATE
            SET revision = excluded.revision, deleted = excluded.deleted,
                owner_id = excluded.owner_id, name = excluded.name, hourly_limit = excluded.hourly_limit
            WHERE monitored_devices.revision < excluded.revision
            RETURNING id
            """, params).fetchone()
        if changed:
            evaluate_pending(database, params[0])


def ingest(body):
    timestamp, device_id, value = reading(body)
    hour = timestamp.replace(minute=0, second=0, microsecond=0)
    with psycopg.connect(DSN) as database:
        lock_device(database, device_id)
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
            record_alert(database, device_id, hour, total[0])
    if total:
        logger.info("Processed replica=%s device=%s timestamp=%s interval_kWh=%s hourly_kWh=%s",
                    REPLICA, device_id, timestamp, value, total[0])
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
    Thread(target=publish_alerts, args=(DSN,), daemon=True).start()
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
    try:
        device_owner = current_owner(device_id, token)
    except PermissionError as error:
        raise HTTPException(error.args[0], "Device access denied") from error
    except (URLError, TimeoutError) as error:
        raise HTTPException(503, "Device ownership is unavailable") from error
    if device_owner != str(owner):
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
