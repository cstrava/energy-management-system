CREATE TABLE IF NOT EXISTS devices (
    id uuid PRIMARY KEY,
    name varchar(255) NOT NULL,
    description varchar(255),
    maximum_consumption double precision NOT NULL,
    user_id uuid
);

CREATE TABLE IF NOT EXISTS sync_outbox (
    revision bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    payload jsonb NOT NULL
);

CREATE TABLE IF NOT EXISTS known_users (
    id uuid PRIMARY KEY,
    revision bigint NOT NULL,
    deleted boolean NOT NULL
);

CREATE OR REPLACE FUNCTION enqueue_device_sync() RETURNS trigger AS $$
DECLARE
    row_data devices%ROWTYPE;
BEGIN
    IF TG_OP = 'DELETE' THEN
        row_data := OLD;
    ELSE
        row_data := NEW;
    END IF;
    INSERT INTO sync_outbox (payload)
    VALUES (jsonb_build_object('id', row_data.id, 'owner_id', row_data.user_id, 'name', row_data.name, 'limit', row_data.maximum_consumption, 'deleted', TG_OP = 'DELETE'));
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

DO $$
BEGIN
    LOCK TABLE devices IN SHARE ROW EXCLUSIVE MODE;
    IF NOT EXISTS (SELECT 1 FROM pg_trigger
                   WHERE tgrelid = 'devices'::regclass AND tgname = 'device_sync') THEN
        CREATE TRIGGER device_sync AFTER INSERT OR UPDATE OR DELETE ON devices
        FOR EACH ROW EXECUTE FUNCTION enqueue_device_sync();
        INSERT INTO sync_outbox (payload)
        SELECT jsonb_build_object('id', id, 'owner_id', user_id, 'name', name, 'limit', maximum_consumption, 'deleted', false) FROM devices;
    END IF;
END;
$$;
