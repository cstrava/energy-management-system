# Energy Management System

A web application for monitoring smart meter consumption. Clients can chart their hourly energy use, receive live alerts when a meter exceeds its limit, and contact support. Administrators manage accounts and meters and reply to clients from a support inbox.

The application uses React, Python with FastAPI, PostgreSQL, and RabbitMQ. It runs locally with Docker Compose and deploys to an Azure VM with Docker Swarm.

## Architecture

![Deployment diagram showing the Docker Compose services, host port mappings, and Azure ingress](docs/deployment.svg)

[PlantUML source](docs/deployment.puml)

- The simulator publishes a reading for each 10-minute interval. The load balancer routes readings by device ID to one of two monitoring replicas, each with its own RabbitMQ ingest queue.
- Monitoring inserts raw readings and updates hourly totals in one PostgreSQL transaction. Redelivering the same device ID and timestamp leaves the total unchanged. The chart uses 24 hourly buckets in UTC, measured in kWh.
- User and device changes use transactional outboxes and RabbitMQ to synchronize local records. Monitoring checks current ownership when serving daily histories. An alert goes to the device owner while their WebSocket session is active.
- Support opens a JWT-authenticated WebSocket for chat and alerts. It answers common questions with rules and can send unmatched questions to Gemini when a key is configured.

## Run locally

You need Docker Engine or Docker Desktop with Docker Compose. Bash and OpenSSL are used below to generate local credentials.

```bash
if [ ! -f .env ]; then
  umask 077
  {
    printf 'POSTGRES_PASSWORD=%s\n' "$(openssl rand -hex 24)"
    printf 'JWT_SECRET=%s\n' "$(openssl rand -base64 32)"
    printf 'RABBITMQ_USER=ems\nRABBITMQ_PASSWORD=%s\n' "$(openssl rand -hex 24)"
  } > .env
fi

docker compose up -d --build
docker compose ps
```

Open [the web application](http://localhost:5174). The local gateway is on port 8085, and the [RabbitMQ management UI](http://localhost:15672) uses `RABBITMQ_USER` and `RABBITMQ_PASSWORD` from `.env`. Local Swagger interfaces are available for [Auth](http://localhost:8092/swagger-ui/index.html), [Users](http://localhost:8090/swagger-ui/index.html), and [Devices](http://localhost:8091/swagger-ui/index.html).

Stop the stack with `docker compose down`. Keep the same `.env` when reusing initialized database and broker volumes.

## Try the application

**Create an administrator.** Register a new account in the UI. Get its `userId` from the response to `POST /auth/login` in the [Auth API docs](http://localhost:8092/swagger-ui/index.html). Grant that account the admin role in the two local databases, then sign in again to get a new token.

```bash
read -r -p 'Administrator user ID: ' admin_id

docker compose exec -T user-db psql -U postgres -d users_db \
  -v ON_ERROR_STOP=1 -v account_id="$admin_id" <<'SQL'
UPDATE users SET role = 'ADMIN' WHERE id = :'account_id'::uuid;
SQL

docker compose exec -T auth-db psql -U postgres -d credentials_db \
  -v ON_ERROR_STOP=1 -v account_id="$admin_id" <<'SQL'
UPDATE credentials SET role = 'ADMIN' WHERE user_id = :'account_id'::uuid;
SQL
```

**Simulate a meter.** As the administrator, create a client, assign a device, and copy its UUID from `GET /devices` in the [Devices API docs](http://localhost:8091/swagger-ui/index.html). With Python 3.12 available, run the simulator from the repository root.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r meter/requirements.txt

set -a
source .env
set +a

export RABBITMQ_URL="amqp://${RABBITMQ_USER}:${RABBITMQ_PASSWORD}@localhost:${RABBITMQ_PORT:-5672}/%2F"
read -r -p 'Device UUID: ' device_id
.venv/bin/python simulator/simulate.py "$device_id" \
  --demo 18 --start "$(date -u +%FT00:00:00+00:00)" --seed 42
```

Sign in as the client and select the device and today's UTC date to see three hours of readings. To test a live alert, set a device limit of `0.01` kWh and simulate an hour that has no readings while the client is connected. Open the client chat and the admin inbox in separate browser sessions to test replies in both directions. For the optional Gemini fallback, set `GEMINI_API_KEY` in `.env` and run `docker compose up -d --force-recreate support-service`.

## Cloud deployment

The [GitHub Actions workflow](.github/workflows/ci-cd.yml) runs backend tests, builds seven application images, and checks login and WebSockets in a temporary Swarm. A tag matching `v*` also publishes the images to GitHub Container Registry with the commit SHA as the image tag. The workflow deploys those images over SSH and checks the public HTTPS and WebSocket endpoints. Caddy handles HTTPS, while RabbitMQ and the databases stay on the private overlay network.

1. Provision an Ubuntu VM with Docker Swarm. The [Azure provisioning script](deploy/provision-azure.sh) accepts an Azure subscription ID, a DNS label, and an SSH public key. Set `AZURE_LOCATION` to a region available to your subscription before running it. The VM initializes its application configuration in `~/.config/ems/cloud.env`.
2. Authorize a dedicated SSH key for the deployment account and add the settings below to the GitHub repository. For private container images, authenticate Docker to `ghcr.io` on the VM as the deployment user with a token that has `read:packages` and access to the packages.
3. Push a release tag from the desired commit. Follow the **verify**, **publish**, and **deploy** jobs and use `docker stack services ems` on the manager to see the running services.

| GitHub setting | Value |
| --- | --- |
| Variable `EMS_PUBLIC_HOST` | Public DNS hostname used by Caddy and the smoke check |
| Variable `SWARM_SSH_HOST` | SSH hostname of the Swarm manager |
| Variable `SWARM_SSH_USER` | Deploy account on the VM |
| Secret `SWARM_SSH_PRIVATE_KEY` | Private key for the deploy account |
| Secret `SWARM_SSH_KNOWN_HOSTS` | Verified host key entry for the manager |

## Tests

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r meter/requirements-web.txt bcrypt==5.0.0
.venv/bin/python -m unittest discover -s tests -v
```
