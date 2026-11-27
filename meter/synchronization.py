import json
import logging
from threading import Event, Thread
from uuid import UUID

import pika

from broker import MONITORING_SYNC, SYNC_EXCHANGE, connect as rabbit_connection, queue
from database import connect, lock_owner


DEVICES_SYNC = "sync.devices"
TARGETS = {"user": DEVICES_SYNC, "device": MONITORING_SYNC}
logger = logging.getLogger("synchronization")


class Synchronization:
    def __init__(self, topic):
        self.topic = topic
        self.stopping = Event()
        self.thread = None

    def start(self):
        self.stopping.clear()
        self.thread = Thread(target=self.run, daemon=True)
        self.thread.start()

    def stop(self):
        self.stopping.set()
        self.thread.join(timeout=3)

    def run(self):
        while not self.stopping.is_set():
            try:
                with rabbit_connection() as connection:
                    channel = connection.channel()
                    channel.exchange_declare(exchange=SYNC_EXCHANGE, exchange_type="topic", durable=True)
                    target = TARGETS[self.topic]
                    queue(channel, target)
                    channel.queue_bind(queue=target, exchange=SYNC_EXCHANGE, routing_key=self.topic)
                    if self.topic == "device":
                        queue(channel, DEVICES_SYNC)
                        channel.queue_bind(queue=DEVICES_SYNC, exchange=SYNC_EXCHANGE, routing_key="user")
                        queue(channel, "sync.devices.invalid")
                    channel.confirm_delivery()
                    while not self.stopping.is_set():
                        if self.topic == "device":
                            consume_users(channel)
                        self.publish(channel)
                        connection.process_data_events(time_limit=0.5)
            except Exception as error:
                if not self.stopping.is_set():
                    logger.warning("Synchronization will retry: %s", error)
                    self.stopping.wait(2)

    def publish(self, channel):
        with connect() as database:
            rows = database.execute("""
                SELECT revision, payload::text AS payload FROM sync_outbox
                ORDER BY revision LIMIT 100 FOR UPDATE SKIP LOCKED
                """).fetchall()
            for row in rows:
                payload = json.loads(row["payload"])
                payload["revision"] = row["revision"]
                channel.basic_publish(
                    SYNC_EXCHANGE, self.topic, json.dumps(payload, allow_nan=False).encode(),
                    properties=pika.BasicProperties(content_type="application/json", delivery_mode=2),
                    mandatory=True,
                )
                database.execute("DELETE FROM sync_outbox WHERE revision = %s", (row["revision"],))


def consume_users(channel):
    for _ in range(100):
        delivery, _, body = channel.basic_get(DEVICES_SYNC, auto_ack=False)
        if delivery is None:
            return
        try:
            data = json.loads(body)
            owner = UUID(data["id"])
            revision = data["revision"]
            deleted = data["deleted"]
            if type(revision) is not int or not 0 < revision < 2**63 or type(deleted) is not bool:
                raise ValueError("Invalid user synchronization event")
        except (ValueError, TypeError, KeyError, AttributeError):
            logger.warning("Quarantining invalid user synchronization event")
            channel.basic_publish(
                "", "sync.devices.invalid", body, properties=pika.BasicProperties(delivery_mode=2),
                mandatory=True,
            )
        else:
            apply_user(owner, revision, deleted)
        channel.basic_ack(delivery.delivery_tag)


def apply_user(owner, revision, deleted):
    with connect() as database:
        lock_owner(database, owner)
        database.execute("""
            WITH changed AS (
                INSERT INTO known_users (id, revision, deleted) VALUES (%s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET revision = excluded.revision, deleted = excluded.deleted
                WHERE known_users.revision < excluded.revision RETURNING id, deleted
            )
            UPDATE devices SET user_id = NULL
            FROM changed WHERE changed.deleted AND devices.user_id = changed.id
            """, (owner, revision, deleted))
