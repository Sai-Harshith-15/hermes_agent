# Hermes Mission Control — Frontend

React + Vite dashboard for the Hermes Agent Mission Control.

## Prerequisites
- Node.js 20+
- npm 10+

## Development

```bash
npm install
npm run dev
```

Opens at `http://localhost:5173`.

## Environment Variables

Copy `.env.example` to `.env`:

| Variable | Default | Description |
|----------|---------|-------------|
| `VITE_API_BASE_URL` | `/api/v1` | Backend API base URL |
| `VITE_WS_BASE_URL` | `/ws/telemetry` | Telemetry WebSocket path |
| `VITE_PTY_WS_URL` | `/api/pty` | PTY WebSocket path |

All URLs are relative — the frontend resolves them against `window.location`, so the dashboard works behind any reverse proxy (nginx, Cloudflare tunnel, etc.) without changes.

## Build

```bash
npm run build
```

Output in `dist/` — served by the backend or nginx in production.

## Testing

```bash
npm test
```

Runs the Vitest suite. Tests live in `src/__tests__/` and alongside the components they cover.

## Linting & Type Checking

```bash
npm run lint
npx tsc --noEmit
```

`tsconfig.app.json` has `noUnusedLocals: true` — unused imports and locals produce a compile error.

## Project Structure

```
src/
  features/     # Feature directories (auth, kanban, vault, dashboard, ...)
  store/        # Zustand state stores (settingsStore, vaultStore)
  lib/api/      # Typed API clients per domain (auth, sessions, kanban, ...)
  types/        # Centralized TypeScript interfaces (HostMetrics, Task, Session, ...)
  components/   # Shared layout (NavItem, NavSection, TopBar)
  App.tsx       # Root component
  routes.tsx    # Route table
  main.tsx      # Entry point + plugin SDK wiring
```
