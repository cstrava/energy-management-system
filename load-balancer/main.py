import logging
import os

import pika

from broker import CENTRAL_QUEUE, consume, queue
from readings import reading
from routing import ingest_queue, replica_for


logging.basicConfig(level=logging.INFO)
logging.getLogger("pika").setLevel(logging.WARNING)


def setup(channel):
    queue(channel, CENTRAL_QUEUE)
    for slot in range(1, int(os.getenv("MONITORING_REPLICAS", "2")) + 1):
        queue(channel, ingest_queue(slot))
    return (CENTRAL_QUEUE,)


def forward(channel, source, body):
    _, device_id, _ = reading(body)
    destination = ingest_queue(replica_for(device_id))
    channel.basic_publish(
        exchange="", routing_key=destination, body=body, mandatory=True,
        properties=pika.BasicProperties(content_type="application/json", delivery_mode=2),
    )
    logging.info("Routed device=%s queue=%s", device_id, destination)


if __name__ == "__main__":
    consume(setup, forward, quarantine="measurements.invalid")
