import os
from hashlib import sha256


ALERT_QUEUE = "notifications.consumption"


def ingest_queue(slot):
    return f"measurements.ingest.{slot}"


def replica_for(device_id):
    count = int(os.getenv("MONITORING_REPLICAS", "2"))
    if count < 1:
        raise ValueError("MONITORING_REPLICAS must be positive")
    digest = sha256(device_id.bytes).digest()
    return 1 + int.from_bytes(digest[:8], "big") % count
