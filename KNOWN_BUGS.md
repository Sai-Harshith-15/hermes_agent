# Known Bugs — Hermes Mission Control

> Last updated: 2026-07-04. This file tracks all known defects. Bugs are removed when fixed and new ones added as discovered.

## Fixed Bugs (This Session)

| ID | Description | Fixed In | Evidence |
|---|---|---|---|
| C1 | SECRET_KEY resets on every restart | Prior | `core/config.py:6-28` persists to `.env` |
| C2 | Vault `/rotate` generates a fake key | Prior | `api/v1/vault.py:98-123` re-encrypts properly |
| C4 | Sandbox API 401s | Prior | `lib/api/client.ts:43-52` attaches Bearer token |
| C3 | Plugin toggle is a no-op | Phase 4 | `api/v1/plugins.py` now reads/writes `manifest.json` |
| N1 | `GET /telemetry/analytics` returns placeholder | Phase 2 | `api/v1/telemetry.py` now returns real aggregated data |
| N4 | `loop_detector.py` hardcoded path | Phase 1 | `services/warden/loop_detector.py` uses `os.environ.get("HERMES_DIR")` |
| N5 | `model_usage` missing task/session/agent columns | Phase 2 | `models/keys.py` now has `session_id`, `agent_name`, `task_id`, `workflow_id`, `context_tag` |
| N6 | `RequireRole` flat list, no hierarchy | Phase 3 | `core/rbac.py` implements `owner(3) > operator(2) > viewer(1)` |
| N7 | WS broadcast to all, no rooms | Phase 3 | `websocket_manager.py` now has `subscribe/unsubscribe/broadcast(room)` |
| N9 | No security headers | Phase 3 | `health.py` `CorrelationIdMiddleware` adds `X-Content-Type-Options`, `X-Frame-Options` |
| N10 | `ops.py` no timeout | Phase 4 | `api/v1/ops.py` has 30s/60s/300s timeouts per command |
| DB1 | Missing `foreign_keys` and `busy_timeout` pragmas | Phase 1 | `db/database.py` sets both on connect |
| DB2 | No `/healthz`, `/readyz`, `/metrics` | Phase 1 | `api/v1/health.py` implements all three |
| DB3 | No structured logging, no correlation ID | Phase 1 | `core/logging.py` + `CorrelationIdMiddleware` |
| N3 | Empty Alembic migration | Phase 1 | `alembic/versions/620770106501_initial_schema.py` fully populated |

## Open Bugs — Medium (🟠)

| ID | Description | Location | Severity |
|---|---|---|---|
| N8 | No `hermes doctor`/`hermes audit` exit-code guard | `api/v1/ops.py` | 🟠 Med |
| R2 | Vault rotation does not push new key into Hermes' config | `api/v1/vault.py` | 🟠 Med |
| R3 | `ALLOWED_ORIGINS` static; does not include Cloudflare tunnel origin | `core/config.py` | 🟠 Med |
| R4 | No refresh tokens or 2FA | `core/security.py`, `api/v1/auth.py` | 🟠 Med |
| R5 | Frontend has ~50 pre-existing TypeScript `unknown` type errors | Multiple `.tsx` files | 🟠 Med |

## Open Bugs — Low (🟡)

| ID | Description | Location | Severity |
|---|---|---|---|
| N11 | `NativeDashboardScreen` points at a deleted proxy route | `features/dashboard/NativeDashboardScreen.tsx` | 🟡 Low |
| N12 | `tasks_adapter.get_recent_tasks` may still be referenced after adapter removal | Various | 🟡 Low |
| R6 | Key probe missing xAI and Ollama providers | `services/warden/key_probe.py` | 🟡 Low |
| R7 | Healer is "suggest" mode only; no autonomy level gate | `services/warden/healer.py` | 🟡 Low |
