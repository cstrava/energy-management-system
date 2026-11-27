import logging
import os
from uuid import uuid4

import psycopg
from psycopg.rows import dict_row

from passwords import hash_password


def migrate_legacy_users(database):
    source = os.getenv("LEGACY_USERS_DATABASE_URL")
    if not source:
        return
    migrated = skipped = 0
    with psycopg.connect(source, row_factory=dict_row, connect_timeout=5) as legacy:
        for user in legacy.execute("SELECT id, username, password, role FROM users"):
            existing = database.execute("""
                SELECT user_id, username FROM credentials WHERE user_id = %s OR username = %s
                """, (user["id"], user["username"])).fetchall()
            if existing:
                if existing == [{"user_id": user["id"], "username": user["username"]}]:
                    skipped += 1
                    continue
                raise ValueError("Conflicting legacy credential")
            if not user["password"] or not user["password"].strip() or user["role"] not in ("ADMIN", "CLIENT"):
                raise ValueError("Invalid legacy credential")
            database.execute("""
                INSERT INTO credentials (id, user_id, username, password_hash, role) VALUES (%s, %s, %s, %s, %s)
                """, (uuid4(), user["id"], user["username"], hash_password(user["password"]), user["role"]))
            migrated += 1
    logging.info("Legacy credential migration completed: %s migrated, %s already present", migrated, skipped)
