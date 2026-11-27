# Energy Management System

Distributed Systems, UTCN, Group 30242, Strava Cosmin Paul

All backend services and the smart meter simulator run on Python. The web interface uses React. Administrators manage client accounts, smart meters and assignments. Clients can view their own meters and hourly energy consumption.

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

### Upgrade an installation using Java service images

Keep the same Compose project name, JWT key and PostgreSQL credentials. Rebuild the application images in that project.

```bash
docker compose up -d --build
```

Auth, Users and Devices use the same PostgreSQL tables, UUIDs, BCrypt credentials, API paths and Swagger URLs as the Java services. The databases keep their current rows and the synchronization outbox retains pending events. Existing, unexpired JWTs work with the same signing key.

The optional `LEGACY_USERS_DATABASE_URL` setting accepts a PostgreSQL connection string for the older schema that held plaintext passwords in `users.password`. Set it for the one-time credential import on Auth startup, then remove it. The settings are unnecessary for a normal Assignment 1 upgrade where credentials already live in `credentials_db`.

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

## Assignment 3 demo

The current stack includes customer support, live consumption alerts and load-balanced meter ingestion. The same stack runs the Assignment 2 demo.

For a local Compose run, use `docker compose up -d --build`. When upgrading an existing Assignment 2 Compose deployment, stop its Monitoring consumer first with `docker compose stop monitoring-service`. Then start the new version under the same project name to retain its volumes and any measurements waiting in RabbitMQ.

1. Sign in as a client and an administrator in separate browser profiles. Send a message from **Customer Support**, then select the client's username and ID in **Support Inbox** and reply. Only the assigned conversation receives the reply. Both roles can retrieve the latest 100 messages when rejoining a conversation.
2. Send “How do I view the chart?” to match a support rule. Send an unmatched question, such as “Could rain interfere with a smart meter?” to exercise the Gemini fallback. With no key or a failed provider request, the client sees an automated availability message and the administrator still receives the original message.
3. Set a demo device's **Hourly Limit (kWh)** to 0.01. With its client online, run the Assignment 2 simulator command for a UTC hour with no existing readings and select the same date in the chart. The limit alert appears as soon as the hourly total strictly exceeds 0.01 kWh. Run the same command again to check that the alert and chart total are unchanged.
4. Simulate several distinct device IDs. In Compose, inspect `docker compose logs --tail=50 load-balancer monitoring-service monitoring-replica-2`. In Swarm, inspect `docker service logs "$EMS_STACK_NAME"_load-balancer` and `docker service logs "$EMS_STACK_NAME"_monitoring-service`. Log entries name the selected queue and the consuming replica.

The Assignment 1 `maximumConsumption` field stored a number without a declared unit. It now represents the energy limit for one UTC hour, in kWh. Existing values keep their numerical value. Monitoring stores at most one alert per device and UTC hour, in the same transaction as the reading and aggregate. It publishes the alert from a persistent outbox and uses the current device assignment to check the recipient before WebSocket delivery. Alerts are live while the owner is connected.

Only Load Balancer reads the durable `measurements` queue. SHA-256 of the device UUID selects a stable slot, 1 or 2. Load Balancer publishes to `measurements.ingest.1` or `measurements.ingest.2` with RabbitMQ publisher confirms before acknowledging the original delivery. Both Monitoring tasks share the same PostgreSQL database. In Swarm each task uses its stable `Task.Slot` for the queue name. To change the replica count, update both the Swarm replica count and `MONITORING_REPLICAS`, and drain ingest queues that will be retired before scaling down.

### Gemini configuration

Set `GEMINI_API_KEY` in the local `.env` and recreate Support Service. `GEMINI_MODEL` selects the model and `GEMINI_BASE_URL` defaults to `https://generativelanguage.googleapis.com`. Only Support Service receives the key. It sends the unmatched message text to Gemini, without the account ID or conversation history. [Gemini generateContent API](https://ai.google.dev/api/generate-content)

```bash
docker compose up -d --no-deps --force-recreate support-service
```

### Deploy to Docker Swarm

On a single Docker Engine, initialize Swarm once with `docker swarm init` if it is inactive. Use the same `.env` format as Compose and pick free published ports if Compose is still running.

```bash
set -a
source .env
set +a
export EMS_STACK_NAME=ems
export EMS_IMAGE_PREFIX=ems-local
export EMS_IMAGE_TAG=latest
export GATEWAY_PORT=8085 FRONTEND_PORT=5174 RABBITMQ_PORT=5672

docker compose build
docker stack config --compose-file docker-stack.yml >/dev/null
docker stack deploy --resolve-image never --compose-file docker-stack.yml "$EMS_STACK_NAME"
docker stack services "$EMS_STACK_NAME"
docker service ps "$EMS_STACK_NAME"_monitoring-service
```

Open the frontend at `http://127.0.0.1:5174` for the default local ports. Traefik routes both HTTP and WebSocket upgrades. The simulator uses the Swarm node address and `RABBITMQ_PORT`. Swarm's ingress publishes ports on all participating nodes, so restrict these ports to your demo network. PostgreSQL ports stay on the overlay network. For the first administrator on fresh Swarm volumes, use the same SQL as in the Compose instructions. Run it with `docker exec -i <database-task-container> psql ...` on the node hosting the database task.

For a multi-node deployment, use a registry reachable by every node and set `EMS_IMAGE_PREFIX` to that registry and namespace. Build with `docker compose build` and publish the application images with `docker compose push`, then deploy with `--with-registry-auth` for a private registry. You can also distribute the exact image tags to every node with `docker image save` and `docker image load`, then keep `--resolve-image never`. Keep local database and RabbitMQ volumes on one chosen storage node. Label that node and export `EMS_STORAGE_CONSTRAINT='node.labels.ems.storage == true'` before deployment. The default placement works on a single manager. `docker stack rm "$EMS_STACK_NAME"` removes services and retains named volumes. [Docker stack deployment](https://docs.docker.com/engine/swarm/stack-deploy/)
