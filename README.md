# Energy Management System

Distributed Systems · Assignment 1 · UTCN · Group 30242 · Strava Cosmin Paul

An administrator manages client accounts, smart meters and device assignments. A client signs in to view the meters assigned to their account. Removing a client keeps their devices available for reassignment.

## Build and run

Start Docker Desktop with Linux containers and open PowerShell in the repository root. Docker Compose builds the Java 17 / Spring Boot services and the React frontend. It automatically loads both `docker-compose.yml` and `docker-compose.override.yml`. The override supplies the frontend and the local Swagger ports.

**Existing installation.** Keep the existing root `.env` and database volumes. PostgreSQL uses the password set when its volume was first initialized.

**Fresh installation.** If the root `.env` is missing, this PowerShell block creates it with a random PostgreSQL password and a separate Base64-encoded 32-byte JWT signing key. The file stays local.

```powershell
if (!(Test-Path .env)) {
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $dbBytes = New-Object byte[] 32
        $jwtBytes = New-Object byte[] 32
        $rng.GetBytes($dbBytes)
        $rng.GetBytes($jwtBytes)
        @(
            "POSTGRES_PASSWORD=$([Convert]::ToBase64String($dbBytes))"
            "JWT_SECRET=$([Convert]::ToBase64String($jwtBytes))"
        ) | Set-Content -Encoding ascii .env
    } finally {
        $rng.Dispose()
    }
}
```

```powershell
docker compose config --quiet
docker compose up -d --build
docker compose ps
```

Open the [frontend login](http://localhost:5174/login) after the services finish starting. If a service fails to start, inspect its logs with `docker compose logs --tail=100 auth-service user-service device-service`. Stop the stack with `docker compose down`. This preserves the named database volumes.

### First administrator on empty databases

If the demo data is already present, sign in with the existing administrator account. On **empty databases**, public registration creates a CLIENT. To bootstrap a local demo administrator:

1. Register a new account through the frontend using a username and password of your choice. Sign in once through Swagger Auth using `POST /auth/login` and copy the returned `userId`.
2. In PowerShell, run the following using the ID of that newly created account. Check that each update reports `UPDATE 1`.

   ```powershell
   $id = [guid](Read-Host "New demo account userId")
   docker compose exec -T user-db psql -U postgres -d users_db -v ON_ERROR_STOP=1 -c "UPDATE users SET role='ADMIN' WHERE id='$id';"
   docker compose exec -T auth-db psql -U postgres -d credentials_db -v ON_ERROR_STOP=1 -c "UPDATE credentials SET role='ADMIN' WHERE user_id='$id';"
   ```

3. Sign in again to obtain a new token with the ADMIN role. Additional accounts created via the UI receive the CLIENT role.

## Deployment

![Deployment diagram of the Energy Management System](docs/deployment.svg)

| Component | Responsibility | Local entry point |
|---|---|---|
| React and Nginx | Serve the UI and forward browser requests under `/api/` to Traefik | [Frontend](http://localhost:5174) |
| Traefik | Route API requests and call Auth through ForwardAuth on protected routes | [API gateway](http://localhost:8085) · [Dashboard](http://localhost:8088/dashboard/) |
| Auth Service | Register clients, check BCrypt passwords, issue signed JWTs and coordinate account changes | [Auth Swagger](http://localhost:8092/swagger-ui/index.html) |
| User Service | Store user profiles and serve administrator queries | [Users Swagger](http://localhost:8090/swagger-ui/index.html) |
| Device Service | Store devices, verify owner IDs with User Service and enforce ownership on reads | [Devices Swagger](http://localhost:8091/swagger-ui/index.html) |

Each service owns a PostgreSQL 17 database and a named volume. Auth uses `credentials_db`, Users uses `users_db`, and Devices uses `devices_db`. The services connect over the Compose network on database port 5432. The three database dumps for submission should come from the same demo state, with account, profile and owner UUIDs preserved across databases.

## API routes

Send API calls to `http://localhost:8085`. The browser uses the same routes under Nginx's `/api` prefix.

| Method and path | Access and behavior |
|---|---|
| `POST /auth/register`, `POST /auth/login` | Public. Registration creates a CLIENT. Login returns a token, user ID and role. |
| `POST /auth/admin/users` | ADMIN creates a client account and profile. |
| `PUT /auth/admin/users/{id}`, `DELETE /auth/admin/users/{id}` | ADMIN edits or removes a client. Deletion unassigns their devices. |
| `GET /users`, `GET /users/{id}` | ADMIN lists profiles or reads one by ID. |
| `GET /devices` | ADMIN sees all devices and may filter by `userId`. CLIENT sees only devices owned by the JWT subject. |
| `GET /devices/{id}` | ADMIN or the owning CLIENT can read the device. |
| `POST /devices`, `PUT /devices/{id}` | ADMIN creates or edits a device. A null `userId` leaves it unassigned. An unknown owner returns 422. |
| `DELETE /devices/{id}` | ADMIN deletes the device. Success returns 204. |

Auth calls Users and Devices with a service token for internal profile and unassignment operations. Device Service uses the requesting administrator's bearer token to check a non-null owner against Users before saving an assignment.

## Presentation walkthrough

1. **Show the gateway boundary.** Run the command below. The gateway should return `401` when the request has no token.

   ```powershell
   curl.exe -s -o NUL -w "HTTP %{http_code}\n" http://localhost:8085/devices
   ```

2. **Compare roles in Swagger.** In Auth Swagger, open `POST /auth/login`, choose **Try it out**, enter the account credentials and execute. Copy the token value into **Authorize** in the target service's Swagger UI. Paste only the token. In Users Swagger, `GET /users` returns `200` for ADMIN and `403` for CLIENT. Use **Authorize → Logout** before switching accounts. Swagger calls the service directly on its local port. Use port 8085 to demonstrate Traefik.
3. **Demonstrate ownership.** In the tested demo data, Andrei sees the apartment and kitchen meters. Reading Maria's device by ID returns `403`. Trying to delete a device as Andrei also returns `403`.
4. **Demonstrate admin CRUD.** In the frontend, create a temporary client, edit its display name, create a device and assign it to that client. Change its maximum consumption and reload the page. Delete the client and verify the device appears as **Unassigned**, then remove the temporary device.
5. **Test an invalid owner.** As ADMIN, create a device with a nonexistent owner UUID. Expect `422`. Repeat with `userId: null` and expect `200`. An update to the nonexistent owner also returns `422` and preserves the original assignment. Assigning the device to an existing client succeeds. Delete the test device and expect `204`.

These workflows were tested manually on the local Compose deployment. The Docker image builds skip Maven tests. A successful image build alone does not exercise authentication, ownership or cross-service calls.
