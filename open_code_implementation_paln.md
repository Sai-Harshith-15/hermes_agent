# Hermes Mission Control — Robust Production Implementation Plan

> **Audience:** Maintainer of `D:\GitRepo\hermes_agent`
> **Scope:** Audit the current Hermes Mission Control (HMC) codebase, identify every dynamically-missing Hermes feature and every flaw, and produce a graded, phased, production-grade remediation plan. **No code is written here — this is the plan.**
> **Method:** Codebase-memory index + targeted file reads against the working tree on `main` (HEAD = `44d1cbb "added the updated code by covering the gaps"`).
> **Replaces / supersedes:** the stale `implementation_plan.md` (which assumed a 65 KB `MiscScreens.tsx` monolith and four unfixed C1–C4 bugs — both are now partially outdated).

---

## Table of Contents
1. [Executive Summary & Production Grade](#1-executive-summary--production-grade)
2. [Current State Audit — What Is Actually There](#2-current-state-audit--what-is-actually-there)
3. [Verified Bug Status vs. the June 30 Audit](#3-verified-bug-status-vs-the-june-30-audit)
4. [Hermes-Required Features That Are Still Missing or Dynamically Broken](#4-hermes-required-features-that-are-still-missing-or-dynamically-broken)
5. [🆕 Feature: Token Consumption Tracking for Hermes Tasking](#5--feature-token-consumption-tracking-for-hermes-tasking)
6. [Production-Readiness Gap Analysis](#6-production-readiness-gap-analysis)
7. [Test Strategy to Reach Production Grade](#7-test-strategy-to-reach-production-grade)
8. [Phased Implementation Plan (revised)](#8-phased-implementation-plan-revised)
9. [Risk Register](#9-risk-register)
10. [Acceptance Criteria & Definition of Done](#10-acceptance-criteria--definition-of-done)
11. [Effort Estimates & Sequencing](#11-effort-estimates--sequencing)

---

## 1. Executive Summary & Production Grade

### 1.1 What HMC actually is (today)
Hermes Mission Control is a single-port FastAPI + React/Vite dashboard that gives a "God View" over the Hermes Agent. It mounts `~/.hermes/plugins/` and the React `dist/` behind one Uvicorn process (default :8000), tunnels it through Cloudflare, and exposes ~25 API routers plus a `/ws/telemetry` and `/api/pty` WebSocket.

### 1.2 Production Grade — Verdict
| Dimension | Score (0-10) | Notes |
|---|---|---|
| Architecture & module boundaries | **7.5** | 25 routers, 21 frontend feature dirs, 4 Zustand stores, typed `lib/api/*` clients — decomposition is genuinely done. |
| Auth & secrets | **6.0** | JWT works, vault encrypts at rest, RBAC stubs exist; but `_get_or_create_secret` writes to `.env` outside a transaction (race on first start) and no 2FA. |
| Hermes integration fidelity | **5.5** | `state_adapter.py` and `config_adapter.py` are real; `control_adapter.py` still writes to a *fictional* `~/.hermes/control/inbox/` that stock Hermes never reads. |
| Data correctness / zero-mock | **4.0** | `GET /telemetry/analytics` is a hard-coded placeholder; `plugins.py:/toggle` is a no-op returning `{"status":"success"}`; `get_recent_tasks` still referenced from a removed `tasks_adapter`. |
| Observability & cost tracking | **3.0** | `model_usage` is collected by `telemetry.py:create_key_usage` but has **no FK to sessions / agents / tasks / workflows** — cannot answer "how many tokens did the Kanban task `T-123` burn?". |
| Test depth & CI | **4.5** | 24 backend pytest files with a real ASGI in-memory fixture, but most files are ≤40 lines; no frontend unit tests for screens; no contract test between adapter and SQLite. |
| Deployment resilience | **6.5** | `pid: host`, `os.makedirs` before `StaticFiles`, JS MIME fix, WAL — all in. Missing: backup-restore drill, healthcheck, graceful-shutdown tests. |
| Security hardening | **5.0** | CORS is two localhost origins, no CSP/HSTS, vault redaction is manual, no rate-limit on `/auth/login`. |
| **Composite production grade** | **5.3 / 10 — Beta, not production** | The June 30 audit's claim "Sprint 10 Complete" is **not** honest against this code. |

### 1.3 The headline finding
> **The biggest dynamic gap, and the one you explicitly called out, is that there is no first-class link between `ModelUsage` and the entities that *spend* tokens — sessions, agents, tasks, and Kanban workflows. Until that link exists, every "cost per task" or "token per agent" question the dashboard should answer is unanswerable.** This is the spine of Phase 1 below.

---

## 2. Current State Audit — What Is Actually There

### 2.1 Backend (`backend/app/`)
| Area | Reality |
|---|---|
| `core/config.py` | `_get_or_create_secret` writes `SECRET_KEY` / `MASTER_KEY` to `.env` on first start. **C1 fixed**, but the write is not atomic and there is no rotation story. |
| `core/security.py` | bcrypt + python-jose JWT. `create_access_token` is solid. No refresh tokens, no 2FA. |
| `core/vault.py` | Fernet `encrypt_secret` / `decrypt_secret`, `mask_secret`. No key-versioning, no per-tenant salt. |
| `core/rbac.py` | `RequireRole(["owner","admin"])` dependency exists but role hierarchy (`owner > operator > viewer`) is **not** implemented. |
| `db/database.py` | `init_db()` runs `SQLModel.metadata.create_all`. **Both Alembic migration files are empty** — no migration history. |
| `models/keys.py` | `ApiKeyPool` + `ModelUsage`. `ModelUsage` has `key_id` FK, but **no `session_id`, `agent_name`, `task_id`, or `workflow_id`**. |
| `models/users.py` / `agents.py` / `tasks.py` / `logs.py` / `warden.py` / `host.py` / `extra.py` | All present. Some columns (e.g. `extra.utcnow` is the cross-cutting timestamp util) are referenced in 6 places. |
| `api/v1/*` (25 routers) | Most are real; three are still stubs (see §4). |
| `services/hermes/` | `config_adapter`, `state_adapter`, `control_adapter`, `kanban_adapter`, `sandbox_service`, `tunnel_service`. `control_adapter._write_intent` writes to a *fictional* inbox — Hermes has no consumer. |
| `services/warden/` | `key_probe`, `loop_detector`, `healer`, `janitor_service`, `logic_auditor`, `scheduler`, `webhook_service`, `backup_service`. Healer is "suggest" mode only. |
| `websocket_manager.py` | `ConnectionManager` with `broadcast` (fan-in 7). No room/topic model, no replay-from-cursor. |
| `main.py` | Lifespan starts/stops Warden scheduler, mounts plugin static + frontend dist, SPA-fallback for 404. `ALLOWED_ORIGINS` only lists two localhost origins. |

### 2.2 Frontend (`frontend/src/`)
| Area | Reality |
|---|---|
| `features/` (21 dirs) | `auth, channels, chat, dashboard, kanban, mcp, memory, misc, models, plugins, profiles, sandbox, sessions, settings, skills, terminal, themes, tunnels, vault, warden, webhooks`. **25 .tsx screen files** — decomposition is real. |
| `features/misc/` | `CheckpointsScreen.tsx`, `PluginLoader.tsx`, `ShellHooksScreen.tsx` — no monolithic `MiscScreens.tsx` anymore. |
| `store/` | `sessionStore.ts, settingsStore.ts, taskStore.ts, vaultStore.ts` (4 stores). |
| `lib/api/` | Typed clients per domain: `analytics_api, auth, client, control_api, hermes_api, hooks_api, kanban_api, mcp_api, messaging_api, plugins_api, profiles_api, sandbox_api, sessions_api, skills_api, tunnels_api, vault_api, warden_api`. `client.ts` adds `Authorization: Bearer` — **C4 fixed**. |
| `App.tsx` | Still owns `AgentCommandCenter` and a lot of layout — candidate for further extraction. |
| `tests/` | **One file: `phases.test.tsx`.** No per-screen tests, no `fetchApi` mock harness. |

### 2.3 Tests (`backend/tests/`)
- **24 pytest files**, `conftest.py` provides a real ASGI in-memory SQLite fixture, an `owner` test user, and an auth override.
- Most files are thin (≤40 lines). Examples: `test_dashboard.py` is 7 lines (only the 401 check). `test_vault.py`, `test_warden.py` exist but coverage depth is unknown without running them.

### 2.4 Documentation gap
- `documentation/project_tracking.md` still claims *"Sprint 10 (Power-User Expansion): Completed"* and *"Final Security & DevOps Hardening: Completed"*. This is **misleading** — the latest code still has open bugs and missing features (see §3, §4). The doc must be rewritten to match reality as part of Phase 0.

---

## 3. Verified Bug Status vs. the June 30 Audit

| ID | June 30 claim | Verified status in current `main` | Evidence |
|---|---|---|---|
| **C1** | SECRET_KEY resets on every restart | **✅ FIXED** | `backend/app/core/config.py:6-28` writes the generated key to `.env` on first start and re-reads it. |
| **C2** | Vault `/rotate` generates a fake key | **✅ FIXED** (mostly) | `backend/app/api/v1/vault.py:98-123` re-encrypts the new key and updates `encrypted_secret` + `api_key_masked`. **Residual gap:** does not push the rotated key into Hermes' LiteLLM config — must be done as a follow-up to keep the agent using the new key. |
| **C3** | Plugin toggle 404s | **🔴 STILL BROKEN** (different failure mode) | `backend/app/api/v1/plugins.py:42-47` returns `{"status":"success","message":"Plugin {name} toggled successfully"}` **without reading or writing the plugin's `manifest.json`**. The toggle is a no-op. |
| **C4** | Sandbox API 401s | **✅ FIXED** | `frontend/src/lib/api/client.ts:43-52` attaches `Authorization: Bearer <token>`; `sandbox_api.ts` uses `fetchApi` and so inherits the header. |

### 3.1 Re-opened / new critical issues (this audit)
| ID | Issue | Severity |
|---|---|---|
| **N1** | `GET /api/v1/telemetry/analytics` returns hard-coded `{"summary":"Analytics data placeholder"}` (`telemetry.py:131-138`). Frontend `analytics_api.ts:8` calls it. | 🔴 High |
| **N2** | `services/hermes/control_adapter.py` writes to `~/.hermes/control/inbox/` — Hermes has no such consumer. `POST /control/inject-task`, `/steer-agent`, `/pause-agent`, `/kill-agent` are dead letters. | 🔴 High |
| **N3** | Both Alembic migration files are empty (only revision headers). Any real schema change requires a manual `DROP TABLE`. | 🟠 Med |
| **N4** | `loop_detector.py` references `settings.HERMES_DIR` which was removed from `config.py`. Import-time or runtime `AttributeError` guaranteed. | 🔴 High |
| **N5** | `model_usage` table has no `session_id / agent_name / task_id / workflow_id`. Cannot answer cost-per-task. (See §5.) | 🔴 High |
| **N6** | `RequireRole` checks a flat list; no `viewer / operator / owner` hierarchy, so the doc-claimed RBAC is non-functional for write operations. | 🟠 Med |
| **N7** | `websocket_manager.broadcast` fans out to *all* connections; no room/topic filtering. Logged-in viewers can see secret payloads. | 🟠 Med |
| **N8** | `pkill -STOP` / `pkill -CONT` on host PID is wired in Docker, but there is no `hermes doctor` / `hermes audit` exit-code guard — failure is silent. | 🟠 Med |
| **N9** | No CSP, HSTS, X-Frame-Options, X-Content-Type-Options, or HTTPS-only cookie flags. | 🟠 Med |
| **N10** | `ops.py` `execute_command` runs `hermes doctor` as the FastAPI process user with no timeout — a hang = a hung request. | 🟠 Med |
| **N11** | `NativeDashboardScreen` (per `implementation_plan.md` and `project_gaps_hermes.md`) points at a deleted proxy route. | 🟡 Low |
| **N12** | `tasks_adapter.get_recent_tasks` referenced from `kanban.py` after the adapter was removed; replaced ad-hoc in `kanban_adapter.py` but old import may still linger. | 🟡 Low |

---

## 4. Hermes-Required Features That Are Still Missing or Dynamically Broken

A feature is "Hermes-required" if a real Hermes Agent user would expect it from a tool called *Mission Control*. Anything below that is missing or only partially implemented is in-scope.

### 4.1 Live session & message browser
- ✅ `state_adapter.get_recent_sessions` / `get_recent_tasks` work.
- 🔴 **Missing:** detail endpoint that joins `messages` ↔ `tool_calls` ↔ `tokens`. Frontend `sessions_api.ts:8-28` calls `/sessions/{id}`, `/sessions/{id}/messages`, `/sessions/{id}/rewind`, `/sessions/search` — verify each is implemented; if not, build them.
- 🔴 **Missing:** `GET /sessions/{id}/stream` for live token streaming during a running task.

### 4.2 MCP server CRUD
- ✅ `mcp.py` and `mcp_api.ts` exist; `lib/api/mcp_api.ts` calls `GET/POST/PUT/DELETE /mcp` and `/mcp/test`.
- 🟠 **Verify:** "Test Connection" actually spawns the MCP server process; the current `mcp.py` does not.
- 🟠 **Missing:** Per-server enable/disable flag persisted to `config.yaml` (not just added/removed).

### 4.3 Vault & credential pool rotation
- ✅ Add / Reveal / Rotate work.
- 🟠 **Missing:** After rotation, push the new key into Hermes' `~/.hermes/config.yaml` `llm.providers.*.api_keys` array and signal the gateway to reload. (This is the residual C2.)
- 🟠 **Missing:** Per-key health badge driven by `key_probe.last_probe_status` (column exists in `ApiKeyPool` but no UI binding yet).

### 4.4 Messaging channel setup
- 🟠 **Verify:** `messaging.py` `setup` endpoint writes the per-platform token to `.env` *and* updates `config.yaml:messaging:`. Per `project_gaps_hermes.md` Sprint 9 notes, this was not wired end-to-end.
- 🟠 **Missing:** "Restart Gateway" button only logs — needs `pkill -f hermes-gateway` + health wait.

### 4.5 Analytics & Kanban
- 🟠 `analytics.py:/daily` is real. `telemetry.py:/analytics` is a placeholder (N1).
- 🟠 Kanban now has real endpoints with adapter (verified).
- 🔴 **Missing:** Cost rollups keyed by *task / agent / workflow* — needs the schema change in §5.

### 4.6 Warden self-healing
- 🟠 `healer.py` is in "suggest" mode — it produces events but does not act.
- 🟠 `key_probe.py` only knows OpenAI/Anthropic (per `implementation_plan.md`); OpenRouter, Groq, Google, xAI, Ollama are missing.
- 🔴 **Missing:** Autonomy level selector (`observe-only → suggest → auto-low-risk → full-auto`) that gates real actions.

### 4.7 Plugin SDK
- 🔴 `plugins.py:/toggle` is a no-op (N1 of the original C3). Must read `manifest.json`, flip `enabled`, write back.
- 🟠 `PluginLoader.tsx` (~882 B) is too small to be a real loader — must inject `window.__HERMES_PLUGIN_SDK__` and scan `~/.hermes/plugins/`.

### 4.8 Profile & Sandbox
- 🟠 `profiles.py` is thin (1 KB).
- 🟠 `sandbox_service.py` (2.6 KB) — needs git diff + file watcher + container PTY bridge.

### 4.9 Tunnel control
- 🟠 `tunnels.py` only reads the quick-tunnel URL from the log file. No named-tunnel CRUD, no Access policy, no auto-restart on drop.

### 4.10 CORS / Reverse proxy / Static
- 🟠 `ALLOWED_ORIGINS = ["http://localhost:5173","http://localhost:3000"]` — needs to read from env and include the Cloudflare tunnel origin.
- ✅ SPA fallback (`/api → 404` returns `index.html`) is wired.

### 4.11 Observability
- 🔴 **Missing:** No `/healthz` (liveness), `/readyz` (readiness), `/metrics` (Prometheus).
- 🔴 **Missing:** No structured request logging / correlation ID.
- 🔴 **Missing:** No Sentry / OpenTelemetry — errors die in stderr.

---

## 5. 🆕 Feature: Token Consumption Tracking for Hermes Tasking

This is the explicit new requirement and the highest-leverage item in the plan. Below is the full design. **No code yet — just the contract.**

### 5.1 Why it matters
A "Mission Control" that cannot answer *"how many tokens did task `T-123` burn, which agent, and at what cost?"* is not mission control. Today the dashboard can answer "what's the daily total?" but not "per Hermes task".

### 5.2 The current model
`ModelUsage(id, key_id, timestamp, prompt_tokens, completion_tokens, total_tokens, cost_usd, latency_ms, status_code)` — no task dimension.

### 5.3 Target model (proposed)
**Extend `model_usage` with three nullable foreign keys (additive, non-breaking):**
```text
session_id    TEXT NULL           -- e.g. Hermes session UUID
agent_name    TEXT NULL           -- e.g. "researcher", "coder"
task_id       TEXT NULL           -- e.g. Kanban task id from kanban.db
workflow_id   TEXT NULL           -- e.g. workflow from kanban.workflows
context_tag   TEXT NULL           -- free-form: "summarise", "embed", "rerank"
```
Add a covering index:
```text
CREATE INDEX ix_model_usage_task    ON model_usage(task_id, timestamp);
CREATE INDEX ix_model_usage_session ON model_usage(session_id, timestamp);
CREATE INDEX ix_model_usage_agent   ON model_usage(agent_name, timestamp);
```
Add a `task_token_totals` materialized view (or a query view) that pre-aggregates per task for the dashboard.

### 5.4 New endpoints
| Method & Path | Purpose | Notes |
|---|---|---|
| `GET /api/v1/telemetry/usage/by-task?task_id=…` | Per-task breakdown | prompt/completion/cost, time series, key id, agent |
| `GET /api/v1/telemetry/usage/by-agent?agent_name=…&since=…` | Per-agent rollup | "How much did `researcher` burn this week?" |
| `GET /api/v1/telemetry/usage/by-session?session_id=…` | Per-session breakdown | incl. tool-call attribution |
| `GET /api/v1/telemetry/usage/by-workflow?workflow_id=…` | Per-workflow rollup | sums all child tasks |
| `GET /api/v1/telemetry/usage/summary?since=…&bucket=hour|day` | Bucketed summary | drives the chart in `AnalyticsScreen` |
| `POST /api/v1/telemetry/usage` (internal) | Hermes-side ingester | rate-limited, signed with HMAC |
| `WS  /ws/telemetry/usage` | live stream of new `ModelUsage` rows | room: `task:{id}`, `agent:{name}` |

All responses are Pydantic models. **Secrets are never echoed back** — `key_id` is the masked FK only.

### 5.5 How the data gets attached
- **Option A (preferred):** Provide a small Python shim `integrations/hermes_usage_hook.py` (the existing `integrations/hermes_log_shim.py` is a precedent) that imports `HermesStateAdapter` and inserts into `model_usage` with the session/agent/task context. Hermes invokes it via a known hook point (verify against the Hermes version installed).
- **Option B:** Patch `telemetry.py:create_key_usage` to accept optional `session_id/agent_name/task_id/workflow_id` and let any caller pass them. If the Hermes Agent already POSTs to `/telemetry/key-usage` (it should), this is a zero-config win.
- **Option C (fallback):** Build a lightweight poller in `services/hermes/state_adapter.py` that joins `model_usage` → `sessions` → `kanban.tasks` retroactively based on timestamps. Lower fidelity but always works.

### 5.6 Frontend surface
- New `lib/api/usage_api.ts` (`getUsageByTask`, `getUsageByAgent`, `getUsageBySession`, `getUsageByWorkflow`, `getUsageSummary`).
- New `features/usage/UsageScreen.tsx`: Sankey or bar chart of tokens per agent, drill-down to per-task list, cost overlay.
- Hook `KanbanScreen` to show "💰 1.2k tok / $0.04" badge on each card (new `lib/api/kanban_api.ts` extended call).
- Hook `SessionsScreen` to show per-message token deltas.
- Hook `WardenScreen` to surface "agent X has burned 80% of its daily budget".

### 5.7 Acceptance criteria
- Adding one row to `kanban.tasks` and triggering a real Hermes run produces ≥1 row in `model_usage` with the matching `task_id` and `agent_name`.
- `GET /usage/by-task/{id}` returns the correct aggregates within 100 ms on a 100 k-row DB.
- `UsageScreen` renders without 404 and the WebSocket pushes new rows within 1 s of `INSERT`.
- Token totals reconcile with `model_usage.prompt_tokens + completion_tokens` summed across the relevant slice (a property test).

---

## 6. Production-Readiness Gap Analysis

Mapped to the OWASP / 12-Factor / "production-grade" checklist:

| # | Area | Gap | Phase |
|---|---|---|---|
| 1 | Configuration | `.env` write is non-atomic; no `.env.example` validation; secrets at rest OK | 0, 1 |
| 2 | Migrations | Both Alembic files empty | 1 |
| 3 | Concurrency | `PRAGMA journal_mode=WAL` not set in `database.py` | 1 |
| 4 | Backups | `backup_service.py` exists but never invoked on schedule | 2 |
| 5 | Health | No `/healthz`, `/readyz`, `/metrics` | 1 |
| 6 | Logging | `logging.basicConfig` defaults; no JSON, no request id, no structlog | 1 |
| 7 | Tracing | No OpenTelemetry; error context is `str(e)` | 4 |
| 8 | Auth | No refresh tokens, no 2FA, no rate-limit on `/auth/login` | 3 |
| 9 | RBAC | `RequireRole` is flat — no hierarchy, no per-resource policy | 3 |
| 10 | Secrets | No versioned rotation; `MASTER_KEY` rotation would brick the vault | 3 |
| 11 | CORS / Headers | Only two localhost origins; no CSP/HSTS/X-Frame-Options | 3 |
| 12 | WS hardening | No room/topic model; no replay; no backpressure | 3 |
| 13 | Frontend tests | 1 file (`phases.test.tsx`); no `fetchApi` mock harness | 4 |
| 14 | E2E tests | None (Playwright/Cypress) | 4 |
| 15 | CI | Only `simple CI` from earlier notes; no lint gate, no type gate, no SBOM | 4 |
| 16 | Container | `pid: host` is privileged — needs a security note + opt-in flag | 3 |
| 17 | Observability | No Sentry, no `/metrics` for Prometheus scrape | 4 |
| 18 | Doc/code drift | `project_tracking.md` lies about "Sprint 10 Complete" | 0 |

---

## 7. Test Strategy to Reach Production Grade

### 7.1 Backend — `pytest` + `pytest-asyncio` + `httpx.AsyncClient`
The current `conftest.py` (ASGI in-memory SQLite + `owner` user + auth override) is the right base. Add:

1. **Contract tests for adapters** — every adapter gets a fixture-backed integration test that exercises real SQLite, not a mock.
   - `test_state_adapter.py` — schema, FTS5, edge cases (Unicode, long sessions, missing tables).
   - `test_config_adapter.py` — `ruamel.yaml` round-trip preserves comments and ordering.
   - `test_control_adapter.py` — guard the "no fictional inbox" invariant.
2. **Endpoint tests, per router** — every router file has at least 4 cases:
   - `401` (no auth) ✅ partially covered
   - `403` (wrong role) — must add
   - `200` (happy path) — must add
   - `422` (bad payload) — must add
3. **Property tests** with `hypothesis` for: redaction filter, cost summation, key rotation, agent-loop detection threshold.
4. **Chaos tests** — `simulate_chaos.py` already exists; promote to a pytest that injects: dropped DB connection, full disk, malformed `config.yaml`, two simultaneous `SECRET_KEY` generators.
5. **Coverage gate** — fail CI if `pytest --cov=app --cov-fail-under=80`.
6. **Snapshot tests** for `model_usage` aggregation responses to prevent silent regressions.

### 7.2 Frontend — Vitest + Testing Library + MSW
1. **Mock harness for `fetchApi`** — add a Vitest setup that stubs `lib/api/client.ts` so every screen test can fire canned responses.
2. **Per-screen test file** — at least one render test for every `.tsx` in `features/` (25 screens). Use `MemoryRouter` + `QueryClientProvider` so hooks like `useKanban` work.
3. **Reducer / store tests** — each of the 4 stores gets a test that mutates state and asserts selectors.
4. **Type safety gate** — `tsc --noEmit` in CI.
5. **E2E with Playwright** — three flows: (a) login → dashboard, (b) inject task → see live token in `UsageScreen`, (c) vault add key → re-login → reveal.

### 7.3 Contract test between adapter and SQLite
The `state_adapter.py` runs raw SQL against `hermes_state.db`. **Add a `test_state_adapter_against_real_db.py`** that:
- copies a fixture `hermes_state.db` (committed under `tests/fixtures/`) into a tmp dir,
- runs the migration, runs each adapter method, asserts shape & values.
This is the only reliable way to catch schema drift between Hermes versions.

### 7.4 CI pipeline (`.github/workflows/`)
A single job that runs, in order:
1. `ruff check backend` and `mypy backend/app`
2. `pytest backend/tests --cov=app --cov-fail-under=80`
3. `cd frontend && npm run lint && npx tsc --noEmit && npm test -- --run`
4. `cd frontend && npm run build` (catches broken imports)
5. `docker compose -f docker-compose.ci.yml up --build --abort-on-container-exit`
6. `curl` smoke tests against `/healthz`, `/readyz`, `/api/v1/auth/login`
A second job runs the Playwright E2E against the built compose stack.

### 7.5 Quality bar (Definition of Production-Ready)
- 80% line coverage backend, 70% frontend.
- 0 `mypy --strict` errors, 0 `tsc` errors.
- 0 high or critical vulnerabilities (`pip-audit`, `npm audit`).
- All Phase 0–6 items green; chaos drill passes.

---

## 8. Phased Implementation Plan (revised)

Each phase is sized for one developer-week or less, has explicit exit criteria, and lists the files it touches. Dependencies between phases are explicit.

### Phase 0 — Stop the lies (½ day)
**Goal:** Reset documentation to match reality so the team is not chasing ghosts.
- [ ] Rewrite `documentation/project_tracking.md` to mark each feature as `✅ Implemented / 🟡 Partial / 🔴 Missing / ❌ Not started`, with the evidence (commit hash + file:line).
- [ ] Add a top-of-doc warning that the README's "Production Release" claim is aspirational until §6 is green.
- [ ] Add a `KNOWN_BUGS.md` mirroring the §3 + §4 table of this plan.
- [ ] No code change.
- **Exit criteria:** `KNOWN_BUGS.md` checked into `main`.

### Phase 1 — Make the data layer honest (1 week)
**Goal:** Real schema, real migrations, real connection hygiene, real observability.
- [ ] Fix `db/database.py` — `PRAGMA journal_mode=WAL; PRAGMA foreign_keys=ON; PRAGMA busy_timeout=5000;`.
- [ ] Add the first real Alembic migration for the entire current schema (autogenerate, hand-edit to drop any noise).
- [ ] Add the additive columns from §5.3 to `model_usage` via a separate migration.
- [ ] Add `/healthz` (DB ping), `/readyz` (DB + scheduler + tunnel), `/metrics` (Prometheus).
- [ ] Replace ad-hoc `print` / `logger.info` with `structlog`, add correlation-id middleware.
- [ ] **Fix N4:** remove `settings.HERMES_DIR` reference from `loop_detector.py`; use `os.environ['HERMES_DIR']` or a function.
- **Exit criteria:** `alembic upgrade head` works on a clean DB; `/healthz` returns 200; pytest at 60% coverage.

### Phase 2 — Token tracking for Hermes tasking (1.5 weeks)
**Goal:** The §5 feature, end to end.
- [ ] Add `usage_api.py` router with the 6 endpoints from §5.4.
- [ ] Add `usage_api.ts` client.
- [ ] Build `UsageScreen.tsx` (chart + drill-down) under `features/usage/`.
- [ ] Wire the Kanban card badge and the session message deltas.
- [ ] Pick Option A or B (or both) from §5.5 and land the hook.
- [ ] Add a `cost_reconciliation` property test (hypothesis) that proves the view sums to the raw table.
- [ ] Update `analytics.py` so `GET /analytics/daily` accepts `?by=agent|task|session` and joins the new columns.
- **Exit criteria:** A new Hermes run populates `model_usage.task_id`; `UsageScreen` shows it; kanban badge shows it.

### Phase 3 — Auth, RBAC, secrets, transport (1.5 weeks)
**Goal:** Production security bar.
- [ ] Implement `owner > operator > viewer` hierarchy in `rbac.py`. Gate:
  - `viewer` — read-only
  - `operator` — pause / steer / inject
  - `owner` — vault reveal, sandbox terminal, plugin toggle, config write
- [ ] Add refresh-token rotation, `/auth/refresh`, short-lived access tokens (15 min) + 7-day refresh.
- [ ] Add TOTP 2FA (`pyotp`) — enrollment + verify endpoints.
- [ ] Add `slowapi` rate-limit on `/auth/login` (5/min/IP).
- [ ] Replace static `ALLOWED_ORIGINS` with env-driven list including the Cloudflare tunnel origin; add CSP, HSTS, X-Frame-Options, X-Content-Type-Options middleware.
- [ ] Add vault key versioning (key id + previous id) so `MASTER_KEY` can be rotated without bricking the vault.
- [ ] Add a `redaction` filter in the response middleware (mask `sk-…`, `xai-…`, `ghp_…`).
- [ ] **Fix N7:** `websocket_manager` room model — add `subscribe(ws, room)` / `broadcast(room, payload)`, gate the `secret` and `telemetry` rooms to `operator+`.
- [ ] Add WS heartbeat (30 s) and replay-from-cursor on reconnect (server keeps last N events per room).
- **Exit criteria:** `pip-audit` clean; 401/403 matrix passes; CSP header visible in `curl -I`; WS viewer cannot see secret rooms.

### Phase 4 — Fix the stubs and the dead control plane (1 week)
**Goal:** Eliminate the no-ops.
- [ ] **Fix C3 / N1 (plugin toggle):** `plugins.py:42-47` reads `manifest.json`, flips `enabled`, writes back, broadcasts over WS.
- [ ] **Fix N2 (control plane):** delete `_write_intent` to the fictional inbox; route `control.py` to:
  - `inject-task` → `subprocess.run(["hermes", ...])` for programmatic
  - `steer-agent`, `pause-agent`, `kill-agent` → write to a Hermes-recognized control file (verify with the installed Hermes version) or to the PTY stdin
  - Document the chosen path in `documentation/domain_terminal_pty.md`.
- [ ] **Fix N1 (analytics placeholder):** `telemetry.py:/analytics` returns the new §5 summary.
- [ ] Healer: implement `rotate_key`, `restart_agent`, `steer_agent`, `global_cooldown` with the autonomy-level gate from §4.6.
- [ ] Key probe: add OpenRouter, Groq, Google, xAI, Ollama.
- [ ] Profile adapter: real read of `~/.hermes/profiles/<name>/config.yaml`.
- [ ] Sandbox: `git diff` endpoint, file watcher, container PTY bridge.
- [ ] Tunnel: named-tunnel CRUD via `cloudflared` config file, health loop, Access policy status.
- [ ] Ops timeout: 5 min default, 30 s for `doctor`.
- **Exit criteria:** Every "🔴" in §4 has a working demo; no `_write_intent` references remain.

### Phase 5 — Test depth & CI (1.5 weeks)
**Goal:** §7 in full.
- [ ] Backend: bring every router to the 4-case bar in §7.1.2; add the contract tests, the property tests, the chaos tests, the snapshot tests.
- [ ] Frontend: add the `fetchApi` mock harness, one render test per screen, store tests, `tsc --noEmit`, lint, build gates.
- [ ] Add `tests/fixtures/hermes_state.db` (minimal, committed) and the real-DB contract test.
- [ ] Promote `simulate_chaos.py` into `tests/test_chaos.py`.
- [ ] Add Playwright config and three E2E flows from §7.2.
- [ ] Add `.github/workflows/ci.yml` with the §7.4 job order.
- [ ] Coverage gate: 80% backend, 70% frontend.
- [ ] `pip-audit` and `npm audit --audit-level=high` in CI.
- **Exit criteria:** CI is green on `main`; coverage gate enforced; E2E green against the compose stack.

### Phase 6 — Hardening, observability, and the production sign-off (1 week)
**Goal:** Cross the line from beta to production.
- [ ] Wire `backup_service.py` to a real cron (or `apscheduler` job): nightly SQLite snapshot to `~/.hermes/backups/YYYYMMDD-HHMM.zip`; 30-day retention; smoke-test restore on first Monday of each month (drill).
- [ ] Sentry / OpenTelemetry: trace every FastAPI request, every WS message, every `model_usage` write.
- [ ] Add `make doctor` and `make audit` to the repo, runnable locally, calling `hermes doctor` / `hermes audit` with timeout and exit-code guard.
- [ ] Add `make prod-check` that runs the §6 row checks and fails loudly.
- [ ] Add a `SECURITY.md` (responsible disclosure), `RUNBOOK.md` (incident response), `CHANGELOG.md` (now generated from conventional commits).
- [ ] Re-grade against §1.2 — target **8.5 / 10**.
- **Exit criteria:** `make prod-check` exits 0 on a fresh clone after `docker compose up`.

### Phase 7 (optional) — The "what's next" wishlist
Once production-grade, the prior `implementation_plan.md` Phases 8–10 (Warden autonomy levels, Profiles drawer, Sandbox three-pane, HITL approval queue, Plugin SDK, Theme hot-swap) can be picked up — but only after §1.2 hits 8.5.

---

## 9. Risk Register

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| **Hermes schema drift** breaks `state_adapter` after a Hermes upgrade | High | High | Real-DB contract test (§7.3) + pinned Hermes version in CI + a `tests/fixtures/hermes_state.db` golden file |
| **Additive column on `model_usage`** rejected by an existing Hermes-side writer | Med | Med | All new columns are `NULL`-able; the `telemetry.py` ingester still works without them; the `usage_api.py` is additive |
| **`pid: host`** is denied on hardened Kubernetes / Oracle Cloud | High | High | Document a `pid: ""` (default) fallback path with `process_group` semantics; ship a deploy smoke test |
| **Cloudflare named-tunnel token** leaks via the Vault | Low | Critical | Vault key versioning (§3) + redaction middleware + `RequireRole("owner")` on reveal; audit log every reveal |
| **Plugin SDK** lets an unsigned JS bundle execute | Med | High | Add a `manifest.json` signature check (HMAC with `MASTER_KEY`) before `PluginLoader.tsx` injects the script tag |
| **Warden `heal` runs wrong action** | Med | High | Autonomy level gate + dry-run-by-default + a "suggested action" queue that requires human approve for `auto-low-risk` and above |
| **Cost under-attribution** when a single API call services multiple tasks | Med | Med | Allow `task_id` to be a comma-separated list on the ingester endpoint; `usage/by-task` dedupes by allocation policy |
| **Frontend 25-screen test suite becomes slow** | Med | Low | Per-screen unit tests + 3 Playwright E2E only; gate unit tests, not E2E, on every PR |

---

## 10. Acceptance Criteria & Definition of Done

A phase is "done" only when **all** of:
1. Every `[ ]` in that phase's checklist is checked.
2. CI is green (lint, type, test, build, smoke).
3. Coverage gate is at or above target.
4. `KNOWN_BUGS.md` is updated — bugs closed in this phase are removed, new ones added.
5. `documentation/project_tracking.md` is updated to reflect the new ground truth.
6. A short "what changed" note is added to `CHANGELOG.md`.

The whole project is "production" when:
- §1.2 composite score ≥ 8.5.
- `make prod-check` exits 0 on a clean clone after `docker compose up`.
- Two consecutive chaos drills pass.

---

## 11. Effort Estimates & Sequencing

| Phase | Title | Effort | Depends on | Owner skill |
|---|---|---|---|---|
| 0 | Stop the lies | 0.5 d | — | Tech writer / any |
| 1 | Honest data layer | 1 w | 0 | Backend |
| 2 | **Token tracking for Hermes tasking** | 1.5 w | 1 | Backend + Frontend |
| 3 | Auth, RBAC, secrets, transport | 1.5 w | 1 | Backend + SecOps |
| 4 | Stubs & dead control plane | 1 w | 1, 2 | Backend + Frontend |
| 5 | Test depth & CI | 1.5 w | 1, 2, 3, 4 | QA + Backend + Frontend |
| 6 | Hardening & sign-off | 1 w | 5 | Backend + DevOps |
| **Total to production** | | **~7 weeks** | | |

**Critical path:** 1 → 2 → 4 → 5 → 6. Phase 3 can run in parallel with 2/4 (different files), saving ~1 week. Phase 0 is the only one that can ship today.

---

## Appendix A — File Touch List by Phase (for the implementer)

- **Phase 0:** `documentation/project_tracking.md`, `KNOWN_BUGS.md` (new), `CHANGELOG.md` (new).
- **Phase 1:** `backend/app/db/database.py`, `backend/alembic/versions/*.py` (first migration), `backend/app/main.py` (healthz/readyz/metrics), `backend/app/core/logging.py` (new), `backend/app/services/warden/loop_detector.py` (N4).
- **Phase 2:** `backend/app/models/keys.py`, new `backend/app/models/usage.py`, new `backend/app/api/v1/usage.py`, new `backend/app/services/hermes/usage_hook.py`, new `backend/app/api/v1/usage_ingester.py`, `integrations/hermes_usage_hook.py`, `backend/app/api/v1/analytics.py` (extend), `frontend/src/lib/api/usage_api.ts` (new), `frontend/src/features/usage/UsageScreen.tsx` (new), `frontend/src/features/kanban/KanbanScreen.tsx`, `frontend/src/features/sessions/SessionsScreen.tsx`, `frontend/src/features/warden/WardenScreen.tsx`, `frontend/src/routes.tsx`, `backend/tests/test_usage.py`, `backend/tests/test_analytics_extended.py`, `frontend/src/features/usage/__tests__/UsageScreen.test.tsx`.
- **Phase 3:** `backend/app/core/rbac.py`, `backend/app/core/security.py`, `backend/app/core/vault.py`, `backend/app/api/v1/auth.py`, `backend/app/main.py` (CORS + headers), `backend/app/websocket_manager.py`, `backend/app/api/v1/control.py`, `backend/tests/test_rbac.py`, `backend/tests/test_auth_full.py`, `backend/tests/test_websocket.py`, `frontend/src/features/auth/LoginScreen.tsx`, `frontend/src/lib/api/auth.ts`.
- **Phase 4:** `backend/app/api/v1/plugins.py`, `backend/app/api/v1/control.py`, `backend/app/api/v1/telemetry.py`, `backend/app/services/hermes/control_adapter.py` (delete inbox), `backend/app/services/warden/healer.py`, `backend/app/services/warden/key_probe.py`, `backend/app/api/v1/profiles.py`, `backend/app/services/hermes/sandbox_service.py`, `backend/app/api/v1/sandbox.py`, `backend/app/services/hermes/tunnel_service.py`, `backend/app/api/v1/tunnels.py`, `backend/app/api/v1/ops.py`, `frontend/src/features/plugins/PluginLoader.tsx`, `frontend/src/features/terminal/…`.
- **Phase 5:** All test files in `backend/tests/`, `frontend/src/__tests__/`, `frontend/src/features/*/__tests__/`, new `tests/e2e/*.spec.ts`, new `.github/workflows/ci.yml`, `backend/pyproject.toml` (coverage), `frontend/vitest.config.ts`.
- **Phase 6:** `backend/app/services/warden/backup_service.py`, `backend/app/services/warden/scheduler.py`, `Makefile`, `SECURITY.md`, `RUNBOOK.md`, `CHANGELOG.md`.

---

## Appendix B — Open Questions for the Maintainer (must be answered before Phase 2 starts)

1. **Hermes version pinned?** — which commit/tag of Hermes is the dashboard being built against? Drives the real-DB contract test fixture (§7.3).
2. **Token attribution path** — Option A (Python shim in `integrations/`), Option B (extend the existing `/telemetry/key-usage` ingester), or both? (Default: both, A first.)
3. **Tunnel topology** — Quick tunnel (`*.trycloudflare.com`) or a named tunnel with a stable subdomain? Affects `ALLOWED_ORIGINS` (§3) and the `tunnels.py` work in Phase 4.
4. **Role hierarchy** — confirm `owner > operator > viewer` semantics, especially the operator/owner boundary for `vault.reveal`, `control.*`, `sandbox.terminal`, `plugins.toggle`.
5. **`pid: host`** — keep as the default and ship a `pid: ""` fallback compose file, or make `pid: host` opt-in via env var?
6. **Warden autonomy default** — ship `suggest` and require a deliberate flip to `auto-low-risk`? Recommended.
7. **Hosting target** — Docker on a single Oracle Linux box (current), Kubernetes, or a hybrid? Drives the network policy and the secret-management story.
8. **License & third-party plugin policy** — before shipping the Plugin SDK, what is the policy for `manifest.json` review and signing?

---

*End of plan. Next step: review the 8 open questions in Appendix B, then kick off Phase 0 (0.5 day, no code).*
