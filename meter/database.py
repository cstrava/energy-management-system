import os

import psycopg
from psycopg.rows import dict_row


def connect(**kwargs):
    return psycopg.connect(
        host=os.environ["DB_HOST"],
        dbname=os.environ["DB_NAME"],
        user=os.environ.get("DB_USER", "postgres"),
        password=os.environ["DB_PASSWORD"],
        connect_timeout=5,
        row_factory=dict_row,
        **kwargs,
    )


def lock_owner(database, owner_id):
    database.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 88439))", (str(owner_id),))
