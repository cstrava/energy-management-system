import argparse
import json
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

from websockets.exceptions import ConnectionClosed, WebSocketException
from websockets.sync.client import connect


def request(base_url, path, expected, body=None, token=None):
    headers = {}
    if body is not None:
        headers["Content-Type"] = "application/json"
    if token is not None:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(body).encode() if body is not None else None

    try:
        with urlopen(Request(f"{base_url}{path}", data=data, headers=headers), timeout=5) as response:
            status = response.status
            content = response.read()
    except HTTPError as error:
        with error:
            status = error.code
        content = b""

    if status != expected:
        raise RuntimeError(f"{path} returned {status}, expected {expected}")
    return content


def socket_url(base_url):
    scheme, address = base_url.split("://", 1)
    return f"{'wss' if scheme == 'https' else 'ws'}://{address}/api/support/ws"


def wait_until_ready(base_url, credentials, wait_seconds):
    deadline = time.monotonic() + wait_seconds
    while True:
        try:
            page = request(base_url, "/", 200)
            if b'id="root"' not in page:
                raise RuntimeError("The frontend root element is missing")
            request(base_url, "/api/auth/login", 401, credentials)
            request(base_url, "/api/devices", 401)
            with connect(socket_url(base_url), origin=base_url, open_timeout=5) as socket:
                socket.send(json.dumps({"type": "authenticate", "token": "invalid"}))
                try:
                    socket.recv(timeout=5)
                except ConnectionClosed as closed:
                    if closed.rcvd is None or closed.rcvd.code != 1008:
                        raise
                else:
                    raise RuntimeError("The support socket accepted an invalid token")
            return
        except (RuntimeError, OSError, WebSocketException) as error:
            if time.monotonic() >= deadline:
                raise SystemExit(f"Application did not become ready: {error}") from error
            time.sleep(3)


def check_client(base_url, credentials):
    request(base_url, "/api/auth/register", 201, {**credentials, "name": "CI Smoke Test"})
    login = json.loads(request(base_url, "/api/auth/login", 200, credentials))
    devices = json.loads(request(base_url, "/api/devices", 200, token=login["token"]))
    if login["role"] != "CLIENT" or devices != []:
        raise RuntimeError("Unexpected client session or visible devices")

    with connect(socket_url(base_url), origin=base_url, open_timeout=5) as socket:
        socket.send(json.dumps({"type": "authenticate", "token": login["token"]}))
        ready = json.loads(socket.recv(timeout=5))
        history = json.loads(socket.recv(timeout=5))
        if ready.get("type") != "ready" or ready.get("userId") != login["userId"] or history.get("type") != "history":
            raise RuntimeError("The support socket did not open the client's conversation")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("url")
    parser.add_argument("--wait-seconds", type=int, default=120)
    parser.add_argument("--exercise-client", action="store_true")
    args = parser.parse_args()
    base_url = args.url.rstrip("/")
    credentials = {"username": f"smoke-{uuid4().hex[:16]}", "password": uuid4().hex}

    wait_until_ready(base_url, credentials, args.wait_seconds)
    if args.exercise_client:
        check_client(base_url, credentials)
    print(f"HTTP and WebSocket checks passed for {base_url}")


if __name__ == "__main__":
    main()
