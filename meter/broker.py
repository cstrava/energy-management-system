import json
import logging
import os
import time
from functools import partial

import pika


CENTRAL_QUEUE = "measurements"
SYNC_EXCHANGE = "synchronization"
MONITORING_SYNC = "sync.monitoring"


def connect():
    url = os.getenv("RABBITMQ_URL", "amqp://ems:ems@localhost:5672/%2F")
    params = pika.URLParameters(url)
    params.socket_timeout = 5
    params.blocked_connection_timeout = 15
    return pika.BlockingConnection(params)


def queue(channel, name):
    channel.queue_declare(queue=name, durable=True)


def publish(channel, destination, data):
    channel.basic_publish(
        exchange="",
        routing_key=destination,
        body=json.dumps(data, allow_nan=False).encode(),
        properties=pika.BasicProperties(content_type="application/json", delivery_mode=2),
        mandatory=True,
    )


def consume(setup, process, *, quarantine=None):
    while True:
        try:
            with connect() as connection:
                channel = connection.channel()
                channel.basic_qos(prefetch_count=16)
                names = setup(channel)
                if quarantine:
                    queue(channel, quarantine)
                    channel.confirm_delivery()

                def receive(name, channel, delivery, properties, body):
                    try:
                        process(channel, name, body)
                    except InvalidMessage as error:
                        logging.warning("Invalid message from %s: %s", name, error)
                        if quarantine:
                            channel.basic_publish(
                                exchange="", routing_key=quarantine, body=body,
                                properties=pika.BasicProperties(delivery_mode=2), mandatory=True,
                            )
                    channel.basic_ack(delivery.delivery_tag)

                for name in names:
                    channel.basic_consume(queue=name, on_message_callback=partial(receive, name))
                channel.start_consuming()
        except Exception:
            logging.exception("Consumer will reconnect")
            time.sleep(2)


class InvalidMessage(ValueError):
    pass
