import json
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from broker import InvalidMessage


def reading(body):
    try:
        data = json.loads(body, parse_float=Decimal)
        timestamp = datetime.fromisoformat(data["timestamp"])
        device_id = UUID(data["device_id"])
        value = data["measurement_value"]
        if isinstance(value, bool) or not isinstance(value, (int, Decimal)):
            raise ValueError("Expected numeric kWh")
        if not 0 <= value <= 1_000_000_000:
            raise ValueError("Invalid kWh")
        if timestamp.utcoffset() is None:
            raise ValueError("Expected a timestamp offset")
        return timestamp.astimezone(timezone.utc), device_id, Decimal(value)
    except (KeyError, ValueError, TypeError, AttributeError, ArithmeticError) as error:
        raise InvalidMessage("Invalid reading") from error
