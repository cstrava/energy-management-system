import asyncio
import json
import logging
import os
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from threading import Thread
from urllib.parse import urlsplit
from uuid import UUID

import jwt
from fastapi import FastAPI, WebSocket, WebSocketDisconnect

import store
from bot import UNAVAILABLE, gemini_answer, rule_answer
from broker import InvalidMessage, consume, queue
from device_access import current_owner
from routing import ALERT_QUEUE
from security import identity


logging.basicConfig(level=logging.INFO)
logging.getLogger("pika").setLevel(logging.WARNING)
ALLOWED_ORIGINS = {value.strip() for value in os.getenv("SUPPORT_ALLOWED_ORIGINS", "").split(",") if value.strip()}
sessions = set()
bot_jobs = set()
bot_capacity = asyncio.Semaphore(4)


class RequestError(ValueError):
    pass


@dataclass(eq=False)
class Session:
    socket: WebSocket
    user_id: UUID
    role: str
    username: str
    token: str
    expires: int
    sending: asyncio.Lock = field(default_factory=asyncio.Lock)

    async def send(self, data):
        if time.time() >= self.expires:
            return
        try:
            async with self.sending:
                await asyncio.wait_for(self.socket.send_json(data), timeout=3)
        except (RuntimeError, OSError, TimeoutError, WebSocketDisconnect):
            sessions.discard(self)


def allowed_origin(socket):
    origin = socket.headers.get("origin")
    if origin is None:
        return True
    try:
        source = urlsplit(origin)
    except ValueError:
        return False
    return origin in ALLOWED_ORIGINS or (
        source.scheme in ("http", "https") and source.netloc == socket.headers.get("host")
    )


async def event(socket):
    frame = await socket.receive()
    if frame["type"] == "websocket.disconnect":
        raise WebSocketDisconnect(frame["code"])
    data = json.loads(frame.get("text") or "")
    if not isinstance(data, dict):
        raise ValueError("Invalid message")
    return data


async def broadcast_message(message):
    client_id = UUID(message["clientId"])
    recipients = [
        session for session in sessions
        if session.role == "ADMIN" or session.user_id == client_id
    ]
    await asyncio.gather(*(session.send({"type": "message", "message": message}) for session in recipients))


async def bot_reply(client, text):
    answer = rule_answer(text)
    if answer is None:
        try:
            async with asyncio.timeout(9):
                async with bot_capacity:
                    answer = await asyncio.to_thread(gemini_answer, text)
        except TimeoutError:
            answer = UNAVAILABLE
    message = await asyncio.to_thread(store.add_message, client, "BOT", "Assistant", answer)
    await broadcast_message(message)


def finish_job(task):
    bot_jobs.discard(task)
    if not task.cancelled() and task.exception() is not None:
        logging.error("Bot reply failed", exc_info=task.exception())


async def handle_message(session, data):
    kind = data.get("type")
    if session.role == "ADMIN":
        client = UUID(data.get("clientId", ""))
        if not await asyncio.to_thread(store.conversation_exists, client):
            raise RequestError("Conversation unavailable")
    else:
        client = session.user_id
        if "clientId" in data and UUID(data["clientId"]) != client:
            raise RequestError("Conversation access denied")

    if kind == "history":
        messages = await asyncio.to_thread(store.history, client)
        await session.send({"type": "history", "clientId": str(client), "messages": messages})
        return

    text = data.get("text")
    if kind != "message" or not isinstance(text, str) or not text.strip() or len(text) > 2000:
        raise RequestError("Enter a message of 1 to 2000 characters")

    message = await asyncio.to_thread(store.add_message, client, session.role, session.username, text)
    await broadcast_message(message)
    if session.role == "CLIENT":
        task = asyncio.create_task(bot_reply(client, text))
        bot_jobs.add(task)
        task.add_done_callback(finish_job)


async def deliver_alert(alert):
    client = UUID(alert["ownerId"])
    active = [
        session for session in sessions
        if session.role == "CLIENT" and session.user_id == client and time.time() < session.expires
    ]
    if not active:
        return
    try:
        owner = await asyncio.to_thread(current_owner, UUID(alert["deviceId"]), active[0].token)
    except PermissionError:
        return
    if owner == str(client) and await asyncio.to_thread(store.reserve_alert, alert["id"]):
        await asyncio.gather(*(session.send({"type": "alert", "alert": alert}) for session in active))


def setup_alerts(channel):
    queue(channel, ALERT_QUEUE)
    return (ALERT_QUEUE,)


@asynccontextmanager
async def lifespan(application):
    await asyncio.to_thread(store.initialize)
    loop = asyncio.get_running_loop()

    def receive_alert(channel, source, body):
        try:
            alert = json.loads(body)
            UUID(alert["ownerId"])
            UUID(alert["deviceId"])
            if not isinstance(alert["id"], str):
                raise ValueError("Invalid alert ID")
        except (KeyError, ValueError, TypeError, AttributeError) as error:
            raise InvalidMessage("Invalid consumption alert") from error
        asyncio.run_coroutine_threadsafe(deliver_alert(alert), loop).result(timeout=12)

    Thread(target=consume, args=(setup_alerts, receive_alert),
           kwargs={"quarantine": "notifications.invalid"}, daemon=True).start()
    yield
    for task in list(bot_jobs):
        task.cancel()


app = FastAPI(lifespan=lifespan)


@app.websocket("/support/ws")
async def websocket(socket: WebSocket):
    if not allowed_origin(socket):
        await socket.close(code=1008)
        return
    await socket.accept()
    try:
        auth = await asyncio.wait_for(event(socket), timeout=5)
        token = auth.get("token")
        if auth.get("type") != "authenticate" or not isinstance(token, str):
            raise ValueError("Authentication required")
        user_id, claims = identity(token, {"ADMIN", "CLIENT"})
        username = claims.get("username")
        if not isinstance(username, str) or not username:
            raise ValueError("Invalid username")
    except (ValueError, jwt.InvalidTokenError, TimeoutError):
        await socket.close(code=1008)
        return
    except WebSocketDisconnect:
        return

    session = Session(socket, user_id, claims["role"], username, token, claims["exp"])
    sessions.add(session)
    try:
        await session.send({"type": "ready", "userId": str(user_id), "role": session.role})
        if session.role == "ADMIN":
            await session.send({"type": "conversations", "conversations": await asyncio.to_thread(store.conversation_list)})
        else:
            await handle_message(session, {"type": "history"})
        async with asyncio.timeout(max(0, session.expires - time.time())):
            while True:
                try:
                    await handle_message(session, await event(socket))
                except RequestError as error:
                    await session.send({"type": "error", "message": str(error)})
                except (ValueError, TypeError, AttributeError):
                    await session.send({"type": "error", "message": "Invalid support request"})
    except WebSocketDisconnect:
        pass
    except TimeoutError:
        await socket.close(code=1008)
    finally:
        sessions.discard(session)
