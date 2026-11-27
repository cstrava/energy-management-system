CREATE TABLE IF NOT EXISTS conversations (
    client_id uuid PRIMARY KEY,
    username text NOT NULL,
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    client_id uuid NOT NULL REFERENCES conversations (client_id),
    sender_role text NOT NULL CHECK (sender_role IN ('CLIENT', 'ADMIN', 'BOT')),
    sender_name text NOT NULL,
    text text NOT NULL,
    sent_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS chat_messages_conversation
    ON chat_messages (client_id, id DESC);

CREATE TABLE IF NOT EXISTS delivered_alerts (
    id text PRIMARY KEY,
    delivered_at timestamptz NOT NULL DEFAULT now()
);
