# Energy Management System

Distributed Systems, UTCN, Group 30242, Strava Cosmin Paul

Administrators manage client accounts, smart meters and assignments. Clients can view their own meters and hourly energy consumption.

## Run from WSL

Start Docker with the Compose plugin. From the repository root, keep any existing `.env` and named volumes. PostgreSQL and RabbitMQ retain their original credentials when reusing initialized volumes. For a fresh installation, create local credentials.

```bash
if [ ! -f .env ]; then
  umask 077
  {
    printf 'POSTGRES_PASSWORD=%s\n' "$(openssl rand -hex 24)"
    printf 'JWT_SECRET=%s\n' "$(openssl rand -base64 32)"
    printf 'RABBITMQ_USER=ems\nRABBITMQ_PASSWORD=%s\n' "$(openssl rand -hex 24)"
  } > .env
fi
docker compose config --quiet
docker compose up -d --build
docker compose ps
```

Open the frontend at <http://localhost:5174>. Traefik exposes the HTTP API on port 8085 and its local dashboard at <http://localhost:8088/dashboard/>. RabbitMQ's local management UI is at <http://localhost:15672>. Run `docker compose down` to stop the project and retain named volumes.

### Bootstrap a demo administrator

Register an account in the UI. On fresh databases, obtain its `userId` from the response to `POST /auth/login` on port 8085, then run the following with that UUID. Each command should update one row. Sign in again for a new token.

```bash
read -r -p 'Demo administrator userId: ' admin_id
docker compose exec -T user-db psql -U postgres -d users_db -v ON_ERROR_STOP=1 -c "UPDATE users SET role='ADMIN' WHERE id='$admin_id';"
docker compose exec -T auth-db psql -U postgres -d credentials_db -v ON_ERROR_STOP=1 -c "UPDATE credentials SET role='ADMIN' WHERE user_id='$admin_id';"
```

## Assignment 2 demo

1. As administrator, create a client and assign a new device to the client. Get its UUID via `GET /devices` using the administrator JWT, or from Device Swagger at <http://localhost:8091/swagger-ui/index.html>.
2. In WSL, run the simulator with that UUID.

   ```bash
   python3 -m venv .venv
   .venv/bin/pip install -r meter/requirements.txt
   set -a
   source .env
   set +a
   export RABBITMQ_URL="amqp://${RABBITMQ_USER:-ems}:${RABBITMQ_PASSWORD:-ems}@localhost:${RABBITMQ_PORT:-5672}/%2F"
   read -r -p 'Device UUID: ' device_id
   start="$(date -u +%FT00:00:00+00:00)"
   .venv/bin/python simulator/simulate.py "$device_id" --demo 18 --start "$start" --seed 42
   docker compose logs --tail=25 monitoring-service
   ```

3. Sign in as the assigned client. In **Daily Energy Consumption**, select the device and the UTC date used in the demo. Use **Refresh** to load newly processed readings. Repeating the same simulator command keeps the totals unchanged. A different client receives HTTP 403 for the same device's history endpoint.

Without `--demo`, the simulator submits one reading every 10 minutes. The timestamp is the ISO 8601 start of the interval, including a UTC offset. The simulator uses the Europe/Bucharest time of day to shape the load. Each `measurement_value` is the energy consumed during the following 10 minutes, in kWh. Monitoring normalizes timestamps to UTC, assigns the entire reading to its start hour, and retains the first reading for each device and timestamp. Inserting the raw row and accumulating the hour occur in one database transaction. The chart and calendar use UTC, with 24 one-hour buckets per date and zero for any hour without readings.

## Services and interfaces

| Service | Responsibility |
| --- | --- |
| Auth | Credentials, signed JWTs and coordination of account operations |
| Users | Profiles and the authoritative source of user synchronization events |
| Devices | Smart meters, ownership, local user IDs and publishing device synchronization events |
| RabbitMQ | Durable `measurements` queue and topic exchange `synchronization` |
| Monitoring | Device projection, measurement ingestion and daily history from its own PostgreSQL database |
| Traefik and Nginx | API routing, authorization middleware and the React frontend |

Users and Devices record events in transactional outboxes, including existing rows during first startup. They publish persistent events after committing the source change. The durable `sync.devices` queue receives user events and `sync.monitoring` receives device events. Revision checks handle retries, reordering and tombstones. Auth owns credentials and writes profiles through User Service. Profile changes produce user events without copying credentials. Device Service confirms ownership with User Service on assignment, including the interval before a create event arrives. History checks current ownership through Device Service on every request, including when a transfer or deletion is still propagating. Removing a client unassigns their devices. Raw and hourly measurements remain associated with their device ID.

The browser prefixes API paths with `/api`. Direct gateway paths are available on port 8085.

| Route | Access |
| --- | --- |
| `POST /auth/login`, `POST /auth/register` | Public |
| `POST /auth/admin/users`, `PUT /auth/admin/users/{id}`, `DELETE /auth/admin/users/{id}` | Administrator |
| `GET /users`, `GET /users/{id}` | Administrator |
| `GET /devices`, `GET /devices/{id}` | Administrator or owning client |
| `POST /devices`, `PUT /devices/{id}`, `DELETE /devices/{id}` | Administrator |
| `GET /monitoring/devices/{id}/daily?day=YYYY-MM-DD` | Owning client |

The local Swagger ports are 8090 for Users, 8091 for Devices and 8092 for Auth. The monitoring service rejects malformed messages into `monitoring.invalid` and logs accepted readings and duplicates.
