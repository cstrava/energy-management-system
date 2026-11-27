import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class ServiceError(Exception):
    def __init__(self, status=None):
        super().__init__(status)
        self.status = status


def call_service(base, path, token, *, method="GET", body=None):
    request = Request(
        base + path, method=method, data=None if body is None else json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    for attempt in range(2):
        try:
            with urlopen(request, timeout=3) as reply:
                data = reply.read()
                return json.loads(data) if data else None
        except HTTPError as error:
            error.close()
            if error.code < 500 or attempt == 1:
                raise ServiceError(error.code) from error
        except (URLError, TimeoutError, OSError, ValueError) as error:
            if attempt == 1:
                raise ServiceError() from error
