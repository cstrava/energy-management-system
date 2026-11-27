import os
from pathlib import Path

import psycopg
from psycopg.rows import dict_row


DSN = os.environ["DATABASE_URL"]


def initialize():
    with psycopg.connect(DSN) as database:
        database.execute(Path(__file__).with_name("schema.sql").read_text())


def conversation_list():
    with psycopg.connect(DSN) as database:
        return [{"clientId": str(client), "username": name} for client, name in database.execute("""
            SELECT client_id, username FROM conversations ORDER BY updated_at DESC
            """)]


def conversation_exists(client):
    with psycopg.connect(DSN) as database:
        return database.execute("SELECT 1 FROM conversations WHERE client_id = %s", (client,)).fetchone() is not None


def serialize(row):
    return {
        "id": row["id"], "clientId": str(row["client_id"]), "role": row["sender_role"],
        "sender": row["sender_name"], "text": row["text"], "sentAt": row["sent_at"].isoformat(),
        "username": row["username"],
    }


def history(client):
    with psycopg.connect(DSN, row_factory=dict_row) as database:
        rows = database.execute("""
            SELECT messages.*, conversations.username
            FROM chat_messages messages JOIN conversations USING (client_id)
            WHERE client_id = %s ORDER BY id DESC LIMIT 100
            """, (client,)).fetchall()
    return [serialize(row) for row in reversed(rows)]


def add_message(client, role, sender, text):
    with psycopg.connect(DSN, row_factory=dict_row) as database:
        if role == "CLIENT":
            database.execute("""
                INSERT INTO conversations (client_id, username) VALUES (%s, %s)
                ON CONFLICT (client_id) DO UPDATE SET username = excluded.username, updated_at = now()
                """, (client, sender))
        conversation = database.execute("""
            UPDATE conversations SET updated_at = now()
            WHERE client_id = %s RETURNING username
            """, (client,)).fetchone()
        if conversation is None:
            raise ValueError("Conversation unavailable")
        message = database.execute("""
            INSERT INTO chat_messages (client_id, sender_role, sender_name, text)
            VALUES (%s, %s, %s, %s) RETURNING *
            """, (client, role, sender, text)).fetchone()
    return serialize(message | conversation)


def reserve_alert(alert_id):
    with psycopg.connect(DSN) as database:
        return database.execute("""
            INSERT INTO delivered_alerts (id) VALUES (%s)
            ON CONFLICT DO NOTHING RETURNING id
            """, (alert_id,)).fetchone() is not None
