import argparse
import os
import random
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "meter"))

from broker import CENTRAL_QUEUE, connect, publish, queue
from uuid import UUID
from zoneinfo import ZoneInfo


INTERVAL = timedelta(minutes=10)


def load_at(timestamp, base, rng):
    hour = timestamp.astimezone(ZoneInfo("Europe/Bucharest")).hour
    profile = (0.45, 0.40, 0.38, 0.37, 0.40, 0.55, 0.85, 1.35, 1.45, 1.10, 0.95, 0.90,
               1.15, 1.05, 0.95, 0.95, 1.15, 1.45, 1.75, 1.95, 1.85, 1.55, 1.10, 0.65)
    return round(base * profile[hour] * rng.uniform(0.85, 1.15) / 6, 4)


def start_time(value):
    timestamp = datetime.fromisoformat(value) if value else datetime.now(timezone.utc)
    if timestamp.utcoffset() is None:
        raise ValueError("Use an ISO 8601 timestamp with an offset")
    return timestamp.astimezone(timezone.utc).replace(
        minute=timestamp.minute // 10 * 10, second=0, microsecond=0
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("device_id", type=UUID)
    parser.add_argument("--demo", type=int, metavar="COUNT")
    parser.add_argument("--start", help="First interval start, with UTC offset")
    parser.add_argument("--seed", type=int)
    args = parser.parse_args()
    if args.demo is not None and args.demo < 1:
        parser.error("--demo requires a positive message count")
    try:
        timestamp = start_time(args.start)
    except ValueError as error:
        parser.error(str(error))

    os.environ.setdefault("RABBITMQ_URL", "amqp://ems:ems@localhost:5672/%2F")
    rng = random.Random(args.seed)
    base = rng.uniform(0.9, 2.4)
    remaining = args.demo
    while remaining is None or remaining:
        message = {
            "timestamp": timestamp.isoformat(),
            "device_id": str(args.device_id),
            "measurement_value": load_at(timestamp, base, rng),
        }
        with connect() as connection:
            channel = connection.channel()
            queue(channel, CENTRAL_QUEUE)
            channel.confirm_delivery()
            publish(channel, CENTRAL_QUEUE, message)
        print(message, flush=True)
        timestamp += INTERVAL
        if remaining is None:
            time.sleep(INTERVAL.total_seconds())
        else:
            remaining -= 1


if __name__ == "__main__":
    main()
