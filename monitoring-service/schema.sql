CREATE TABLE IF NOT EXISTS monitored_devices (
    id uuid PRIMARY KEY,
    revision bigint NOT NULL,
    deleted boolean NOT NULL,
    owner_id uuid,
    name text,
    hourly_limit numeric
);

CREATE TABLE IF NOT EXISTS measurements (
    device_id uuid NOT NULL,
    measured_at timestamptz NOT NULL,
    kwh numeric NOT NULL CHECK (kwh >= 0),
    PRIMARY KEY (device_id, measured_at)
);

CREATE TABLE IF NOT EXISTS hourly_consumption (
    device_id uuid NOT NULL,
    hour_start timestamptz NOT NULL,
    kwh numeric NOT NULL CHECK (kwh >= 0),
    PRIMARY KEY (device_id, hour_start)
);
