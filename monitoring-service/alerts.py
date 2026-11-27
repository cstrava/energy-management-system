import logging
import time

import psycopg

from broker import connect, publish, queue
from routing import ALERT_QUEUE


def lock_device(database, device_id):
    database.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 1548))", (str(device_id),))


def record_alert(database, device_id, hour, total):
    device = database.execute("""
        SELECT owner_id, name, hourly_limit, deleted FROM monitored_devices WHERE id = %s
        """, (device_id,)).fetchone()
    if device is None:
        database.execute("""
            INSERT INTO pending_alert_hours (device_id, hour_start)
            VALUES (%s, %s) ON CONFLICT DO NOTHING
            """, (device_id, hour))
        return
    owner, name, limit, deleted = device
    if deleted or owner is None or limit is None or total <= limit:
        return

    database.execute("""
        INSERT INTO alert_outbox (device_id, hour_start, payload)
        VALUES (%s, %s, jsonb_build_object(
            'id', %s::text, 'deviceId', %s::uuid, 'hour', %s::text, 'ownerId', %s::uuid,
            'deviceName', %s::text, 'kwh', %s::numeric, 'limitKwh', %s::numeric
        ))
        ON CONFLICT DO NOTHING
        """, (device_id, hour, f"{device_id}/{hour.isoformat()}", device_id, hour.isoformat(),
              owner, name, total, limit))


def evaluate_pending(database, device_id):
    rows = database.execute("""
        DELETE FROM pending_alert_hours AS pending USING hourly_consumption AS hourly
        WHERE pending.device_id = %s AND pending.device_id = hourly.device_id
            AND pending.hour_start = hourly.hour_start
        RETURNING pending.hour_start, hourly.kwh
        """, (device_id,)).fetchall()
    for hour, total in rows:
        record_alert(database, device_id, hour, total)


def publish_alerts(dsn):
    while True:
        try:
            with connect() as connection, psycopg.connect(dsn, autocommit=True) as database:
                channel = connection.channel()
                queue(channel, ALERT_QUEUE)
                channel.confirm_delivery()
                while connection.is_open:
                    with database.transaction():
                        row = database.execute("""
                            SELECT device_id, hour_start, payload FROM alert_outbox
                            WHERE published_at IS NULL ORDER BY hour_start LIMIT 1
                            FOR UPDATE SKIP LOCKED
                            """).fetchone()
                        if row:
                            publish(channel, ALERT_QUEUE, row[2])
                            database.execute("""
                                UPDATE alert_outbox SET published_at = now()
                                WHERE device_id = %s AND hour_start = %s
                                """, row[:2])
                    connection.process_data_events(time_limit=0 if row else 0.5)
        except Exception:
            logging.exception("Alert publisher will reconnect")
            time.sleep(2)
