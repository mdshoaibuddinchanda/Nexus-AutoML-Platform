# Nexus web application

The frontend is a React 19 + TypeScript + Vite application. It uses React
Query for server state and a cookie-backed API session; no demo data or static
admin token is bundled in the client.

```powershell
npm ci
npm run dev       # Vite proxies /api to http://localhost:8000
npm run typecheck
npm run lint
npm run build
```

Set `VITE_API_URL` in `.env.local` only when the API is hosted separately. In
the production Docker setup it remains `/api/v1` and Caddy routes that path to
the private API service.
