CREATE TABLE IF NOT EXISTS credentials (
    id uuid PRIMARY KEY,
    user_id uuid NOT NULL UNIQUE,
    username varchar(255) NOT NULL UNIQUE,
    password_hash varchar(255) NOT NULL,
    role varchar(255) NOT NULL,
    pending_delete boolean NOT NULL DEFAULT false
);

ALTER TABLE credentials ADD COLUMN IF NOT EXISTS pending_delete boolean NOT NULL DEFAULT false;
ALTER TABLE credentials ALTER COLUMN pending_delete SET DEFAULT false;
