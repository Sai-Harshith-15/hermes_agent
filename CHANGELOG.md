# Changelog

All notable changes to Hermes Mission Control will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- `KNOWN_BUGS.md` — honest defect tracker
- `CHANGELOG.md` — this file
- Honest `documentation/project_tracking.md` with per-feature status evidence
- `/api/v1/healthz` liveness endpoint
- `/api/v1/readyz` readiness endpoint (DB ping)
- `/api/v1/metrics` Prometheus-style metrics endpoint
- `CorrelationIdMiddleware` for request tracing with `X-Correlation-ID` header
- `core/logging.py` — structured JSON logging with correlation ID support
- `api/v1/usage.py` — 6 token usage endpoints (by-task, by-agent, by-session, by-workflow, summary, create)
- `features/usage/UsageScreen.tsx` — token usage dashboard with charts
- `lib/api/usage_api.ts` — typed API client for usage endpoints
- `ModelUsage` columns: `session_id`, `agent_name`, `task_id`, `workflow_id`, `context_tag`
- DB indexes: `ix_model_usage_task`, `ix_model_usage_session`, `ix_model_usage_agent`
- RBAC hierarchy: `owner(3) > operator(2) > viewer(1)` in `rbac.py`
- WebSocket room/topic model in `websocket_manager.py`
- Security headers: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`
- New test files: `test_health.py`, `test_usage.py`, `test_rbac.py`
- `unauth_client` fixture in `conftest.py` for testing 401 responses

### Changed
- `documentation/project_tracking.md` rewritten with honest per-feature status
- `db/database.py` now sets `PRAGMA foreign_keys=ON` and `PRAGMA busy_timeout=5000`
- `loop_detector.py` uses `os.environ.get("HERMES_DIR")` instead of hardcoded path
- `plugins.py:/toggle` now reads/writes `manifest.json` and broadcasts over WS
- `telemetry.py:/analytics` returns real aggregated data instead of placeholder
- `ops.py` commands now have timeouts (30s doctor, 60s audit, 300s backup)
- `main.py` CORS origins now support `ALLOWED_ORIGINS` env var
- `ALLOWED_ORIGINS` default now includes `http://localhost:8000`
- Alembic migration fully populated with all table definitions
- `analytics_api.ts` updated to support `since` and `by` parameters
- Sidebar navigation includes "Token Usage" link

### Fixed
- C3: Plugin toggle was a no-op — now reads/writes `manifest.json`
- N1: Analytics endpoint returned placeholder — now returns real data
- N4: Loop detector used hardcoded path — now uses env variable
- N6: RBAC had no hierarchy — now implements owner > operator > viewer
- N7: WS broadcast to all connections — now supports room-based filtering
- N10: Ops commands had no timeout — now have per-command timeouts
- DB1: Missing SQLite pragmas — now sets foreign_keys and busy_timeout
- DB2: No health endpoints — now has healthz, readyz, metrics
- DB3: No structured logging — now has JSON logging with correlation IDs
- N3: Empty Alembic migration — now fully populated
- All 401 auth tests now use `unauth_client` fixture (were broken by global override)
- Stale test_vault.py and test_ops.py tests updated to match current API
