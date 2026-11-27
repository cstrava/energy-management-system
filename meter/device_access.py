import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen


DEVICE_SERVICE_URL = os.getenv("DEVICE_SERVICE_URL", "http://device-service:8081")


def current_owner(device_id, token):
    request = Request(f"{DEVICE_SERVICE_URL}/devices/{device_id}", headers={
        "Authorization": f"Bearer {token}",
    })
    try:
        with urlopen(request, timeout=3) as response:
            return json.load(response)["userId"]
    except HTTPError as error:
        if error.code in (401, 403, 404):
            raise PermissionError(error.code) from error
        raise
