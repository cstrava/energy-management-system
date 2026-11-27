CREATE TABLE IF NOT EXISTS users (
    id uuid PRIMARY KEY,
    username varchar(255) NOT NULL UNIQUE,
    name varchar(255),
    role varchar(255)
);

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM pg_attribute
        WHERE attrelid = 'users'::regclass AND attname = 'password' AND NOT attisdropped
    ) THEN
        ALTER TABLE users ALTER COLUMN password DROP NOT NULL;
    END IF;
END;
$$;

CREATE TABLE IF NOT EXISTS sync_outbox (
    revision bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    payload jsonb NOT NULL
);


CREATE OR REPLACE FUNCTION enqueue_user_sync() RETURNS trigger AS $$
DECLARE
    row_data users%ROWTYPE;
BEGIN
    IF TG_OP = 'DELETE' THEN
        row_data := OLD;
    ELSE
        row_data := NEW;
    END IF;
    INSERT INTO sync_outbox (payload)
    VALUES (jsonb_build_object('id', row_data.id,  'deleted', TG_OP = 'DELETE'));
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

DO $$
BEGIN
    LOCK TABLE users IN SHARE ROW EXCLUSIVE MODE;
    IF NOT EXISTS (SELECT 1 FROM pg_trigger
                   WHERE tgrelid = 'users'::regclass AND tgname = 'user_sync') THEN
        CREATE TRIGGER user_sync AFTER INSERT OR UPDATE OR DELETE ON users
        FOR EACH ROW EXECUTE FUNCTION enqueue_user_sync();
        INSERT INTO sync_outbox (payload)
        SELECT jsonb_build_object('id', id,  'deleted', false) FROM users;
    END IF;
END;
$$;
