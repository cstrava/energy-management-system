# Web client

The React client provides account management, device assignment, daily consumption charts, and real-time support. In Docker, Nginx serves the production build and forwards the browser's `/api` requests and WebSocket connections to Traefik.

Run the full application from the repository root using the [main setup guide](../README.md#run-locally). To verify the frontend independently, run these commands from this directory with Node.js 24.

```bash
npm ci
npm run build
```
