# Hermes Mission Control — Robust Gap Remediation Plan

> **Source:** `project_gaps_hermes.md` audit findings
> **Goal:** Resolve **every** identified issue — critical, medium, and low — to bring HMC to production readiness.
> **Method:** Phased execution, each phase independently shippable and verifiable.

---

## Table of Contents
1. [Issue Registry](#1-issue-registry)
2. [Phase 0 — Critical Quick Fixes (Day 1)](#2-phase-0--critical-quick-fixes-day-1)
3. [Phase 1 — Docker & Compose Hardening (Day 2–3)](#3-phase-1--docker--compose-hardening-day-23)
4. [Phase 2 — Nginx Hardening (Day 3)](#4-phase-2--nginx-hardening-day-3)
5. [Phase 3 — CI/CD Pipeline from Scratch (Day 4–5)](#5-phase-3--cicd-pipeline-from-scratch-day-45)
6. [Phase 4 — Frontend Dead Code & Type Cleanup (Day 5–6)](#6-phase-4--frontend-dead-code--type-cleanup-day-56)
7. [Phase 5 — Repo Hygiene & Documentation (Day 6–7)](#7-phase-5--repo-hygiene--documentation-day-67)
8. [Verification Matrix](#8-verification-matrix)
9. [File Touch List](#9-file-touch-list)
10. [Risk Register](#10-risk-register)

---

## 1. Issue Registry

Every issue from `project_gaps_hermes.md` mapped to a phase.

### Critical (Red)

| ID | Issue | Root Cause | Phase |
|----|-------|------------|-------|
| **A1** | WS URLs hardcoded to `localhost:8000` in `frontend/.env.example` (lines 12, 15) | Absolute URLs `ws://localhost:8000/ws/telemetry` and `ws://localhost:8000/api/pty` break behind Cloudflare tunnel — client tries to connect to its own localhost | 0 |
| **A2** | `ACCESS_TOKEN_EXPIRE_MINUTES` mismatch — `config.py:35` defaults to `30`, but docs/env claim `1440` (24h) | Class default and documented intent disagree | 0 |

### Medium (Orange)

| ID | Issue | Root Cause | Phase |
|----|-------|------------|-------|
| **B1** | `depends_on: condition: service_started` in `docker-compose.yml:37-39` | Frontend starts before backend is healthy | 1 |
| **B2** | No `mem_limit` / `cpus` / `deploy.resources` in compose | Any service can consume all host resources | 1 |
| **B3** | `nginx.conf` missing gzip, rate limits, security headers | Bare-minimum nginx config — no `X-Frame-Options`, `X-Content-Type-Options`, CSP, HSTS, gzip, or `limit_req` | 2 |
| **B6** | CI has no `npm test` step | No `.github/` directory exists at all | 3 |
| **B7** | CI has no Docker build check | No `.github/` directory exists at all | 3 |
| **B8** | CI has no caching | No `.github/` directory exists at all | 3 |
| **B9** | CI has no security scanning (Dependabot, pip-audit, npm audit) | No `.github/` directory exists at all | 3 |
| **B10** | Backend Docker runs as root — no `USER` directive in `backend.Dockerfile` | Container escape = full host compromise | 1 |
| **B11** | `frontend.Dockerfile:6` uses `npm install` not `npm ci` | Non-deterministic builds, slower in CI | 1 |

### Low (Yellow)

| ID | Issue | Root Cause | Phase |
|----|-------|------------|-------|
| **L1** | 2 dead Zustand stores: `sessionStore.ts`, `taskStore.ts` — created but never imported | Dead code | 4 |
| **L2** | ~22 unused icon imports across 3 screens (`ObsidianScreen`, `SettingsScreen`, `App.tsx`) | Copy-paste residue | 4 |
| **L3** | 57 `any` type usages across frontend (known R5) | Missing type definitions | 4 |
| **L4** | `CHANGELOG.md` — all entries under `[Unreleased]`, no versioned releases | Never tagged a release | 5 |
| **L5** | 14+ loose planning `.md` files in repo root | Organic growth | 5 |
| **L6** | `frontend/README.md` is default Vite boilerplate | Never customized | 5 |
| **L7** | No `.npm` caching layer in `frontend.Dockerfile` | Every build re-downloads all packages | 1 |

---

## 2. Phase 0 — Critical Quick Fixes (Day 1)

**Goal:** Fix the two issues that break production deployment behind Cloudflare tunnel.

### 2.1 Fix A1 — WebSocket URLs

**Problem:** `frontend/.env.example:12,15` has absolute `ws://localhost:8000/...` URLs. Behind a Cloudflare tunnel, the browser on the client machine tries to connect to the client's own `localhost:8000`, not the server.

**Files to change:**
- `frontend/.env.example` (lines 12, 15)
- `frontend/.env` (line 2 — hardcoded tunnel URL)

**Fix:**
1. In `frontend/.env.example`, change both WS URLs to **relative** (no host):
   - `VITE_WS_BASE_URL=/ws/telemetry`
   - `VITE_PTY_WS_URL=/api/pty`
2. In `frontend/.env`, remove the hardcoded tunnel URL. Either:
   - Delete `VITE_WS_BASE_URL` entirely (let the fallback in `client.ts:2-3` derive from `window.location`), OR
   - Set to relative: `VITE_WS_BASE_URL=/ws/telemetry`
3. Verify `frontend/src/lib/api/client.ts:2-3` fallback logic handles relative paths correctly. Current fallback constructs `wss://${window.location.host}/ws/telemetry` — this is correct for tunnel use. Update the fallback to also handle the case where the env var is a relative path (starts with `/`):
   ```
   If VITE_WS_BASE_URL starts with '/', prepend window.location.protocol (ws/wss) + window.location.host
   ```

**Acceptance criteria:**
- [ ] `frontend/.env.example` contains only relative paths
- [ ] `frontend/.env` has no hardcoded tunnel hostname
- [ ] `client.ts` correctly resolves WS URLs whether env var is absolute (`wss://...`) or relative (`/ws/...`)
- [ ] Tested: open dashboard via Cloudflare tunnel → WS connects successfully

### 2.2 Fix A2 — ACCESS_TOKEN_EXPIRE_MINUTES Mismatch

**Problem:** `backend/app/core/config.py:35` hardcodes `ACCESS_TOKEN_EXPIRE_MINUTES: int = 30`. Documentation and `.env.example` references suggest 1440 (24h). These must agree.

**Files to change:**
- `backend/app/core/config.py` (line 35)
- `backend/.env.example` (create if missing — add the variable)

**Fix:**
1. Decide on the canonical value. **Recommendation: 1440 (24h)** for a self-hosted dashboard where users don't want to re-login daily. Keep the 30-minute value only if security policy demands it.
2. Update `config.py:35` default to match the chosen value:
   ```python
   ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))
   ```
3. Create or update `backend/.env.example` to document the variable with the same default:
   ```
   ACCESS_TOKEN_EXPIRE_MINUTES=1440
   ```

**Acceptance criteria:**
- [ ] `config.py` default matches `.env.example`
- [ ] Token expiry is configurable via env var without code change
- [ ] `POST /auth/login` returns a token; `GET /auth/me` succeeds within the configured window

---

## 3. Phase 1 — Docker & Compose Hardening (Day 2–3)

**Goal:** Fix all Docker and Compose issues (B1, B2, B10, B11, L7).

### 3.1 Fix B1 — `depends_on` Health Condition

**Problem:** `docker-compose.yml:37-39` uses `condition: service_started`. Frontend starts before backend is healthy, causing initial 502s.

**File:** `docker-compose.yml`

**Fix:**
1. Change frontend's `depends_on` to:
   ```yaml
   depends_on:
     backend:
       condition: service_healthy
   ```
2. Fix the backend healthcheck (currently hits `/api/v1/auth/me` which returns 401 without auth — not a valid health probe). Change to hit `/healthz` or `/api/v1/health` (a no-auth endpoint). If no such endpoint exists yet, add one:
   ```yaml
   healthcheck:
     test: ["CMD", "curl", "-f", "http://localhost:8000/healthz"]
     interval: 10s
     timeout: 5s
     retries: 3
     start_period: 15s
   ```
3. Add a healthcheck to the frontend (nginx) service:
   ```yaml
   healthcheck:
     test: ["CMD", "curl", "-f", "http://localhost:80/"]
     interval: 15s
     timeout: 5s
     retries: 3
   ```
4. Change cloudflare-tunnel's `depends_on` to use condition form:
   ```yaml
   depends_on:
     frontend:
       condition: service_healthy
   ```

**Acceptance criteria:**
- [ ] `docker compose up` — frontend waits for backend healthy before starting
- [ ] `docker compose ps` shows all services as `healthy`
- [ ] No 502 errors on first load after `docker compose up`

### 3.2 Fix B2 — Resource Constraints

**Problem:** No `mem_limit`, `cpus`, or `deploy.resources` on any service. A memory leak or runaway process can crash the host.

**File:** `docker-compose.yml`

**Fix:** Add resource limits to each service. Recommended values for a single-host deployment:

```yaml
services:
  backend:
    deploy:
      resources:
        limits:
          memory: 512M
          cpus: '1.0'
        reservations:
          memory: 128M
          cpus: '0.25'

  frontend:
    deploy:
      resources:
        limits:
          memory: 128M
          cpus: '0.5'
        reservations:
          memory: 32M
          cpus: '0.1'

  cloudflare-tunnel:
    deploy:
      resources:
        limits:
          memory: 128M
          cpus: '0.5'
        reservations:
          memory: 32M
          cpus: '0.1'
```

**Acceptance criteria:**
- [ ] `docker stats` shows limits are applied
- [ ] Backend does not exceed 512MB under normal load

### 3.3 Fix B10 — Non-Root Docker User

**Problem:** `backend.Dockerfile` has no `USER` directive — runs as root. Container escape = full host compromise.

**File:** `backend.Dockerfile`

**Fix:**
1. Add a non-root user after `apt-get install`:
   ```dockerfile
   RUN groupadd -r appuser && useradd -r -g appuser -d /home/appuser -s /sbin/nologin appuser
   ```
2. Change ownership of the app directory:
   ```dockerfile
   RUN chown -R appuser:appuser /app
   ```
3. Switch to non-root user before `EXPOSE`:
   ```dockerfile
   USER appuser
   ```
4. Update the volume mount in `docker-compose.yml` from `~/.hermes:/root/.hermes` to `~/.hermes:/home/appuser/.hermes`
5. Ensure `HERMES_DIR` env var or the app's path resolution works with the new home directory

**Also fix `frontend.Dockerfile`:**
1. The nginx stage runs as root by default. Add:
   ```dockerfile
   # In the nginx stage
   RUN chown -R nginx:nginx /usr/share/nginx/html && \
       chown -R nginx:nginx /var/cache/nginx && \
       chown -R nginx:nginx /var/log/nginx && \
       touch /var/run/nginx.pid && chown nginx:nginx /var/run/nginx.pid
   USER nginx
   ```
   Note: nginx needs to listen on port 80 (non-privileged > 1024 is fine, but 80 requires root or `setcap`). Options:
   - Change to listen on port 8080 in `nginx.conf` and map in compose, OR
   - Use `setcap 'cap_net_bind_service=+ep' /usr/sbin/nginx`

**Acceptance criteria:**
- [ ] `docker exec backend whoami` returns `appuser`, not `root`
- [ ] `docker exec frontend whoami` returns `nginx`, not `root`
- [ ] App functions correctly (read/write to `~/.hermes/`, serve API, serve frontend)

### 3.4 Fix B11 — `npm ci` Instead of `npm install`

**Problem:** `frontend.Dockerfile:6` uses `npm install` which is non-deterministic and slower in CI.

**File:** `frontend.Dockerfile`

**Fix:**
1. Change line 6 from `RUN npm install` to `RUN npm ci`
2. Ensure `frontend/package-lock.json` is committed to the repo (required for `npm ci`)
3. If `package-lock.json` doesn't exist, run `npm install` locally once to generate it, then commit

**Acceptance criteria:**
- [ ] `docker compose build frontend` succeeds with `npm ci`
- [ ] `frontend/package-lock.json` is in version control

### 3.5 Fix L7 — npm Cache Layer in Docker

**Problem:** `frontend.Dockerfile` re-downloads all npm packages on every build.

**File:** `frontend.Dockerfile`

**Fix:** The current structure already copies `package*.json` before `npm ci`, which allows Docker layer caching. Ensure the layer order is optimal:
```dockerfile
FROM node:20-alpine AS frontend-builder
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build
```
This is already correct. The fix is ensuring `npm ci` (from B11) is used, which combined with the layer order gives proper caching.

**Acceptance criteria:**
- [ ] Second `docker compose build` (no package changes) completes in < 10s (cache hit)

---

## 4. Phase 2 — Nginx Hardening (Day 3)

**Goal:** Fix B3 — add gzip, rate limits, security headers to `nginx.conf`.

### 4.1 Fix B3 — Nginx Production Config

**Problem:** `nginx.conf` (46 lines) is bare-minimum — no compression, no rate limiting, no security headers.

**File:** `nginx.conf`

**Fix — add the following blocks:**

**Gzip compression** (add at `server` level):
```nginx
gzip on;
gzip_vary on;
gzip_proxied any;
gzip_comp_level 6;
gzip_min_length 256;
gzip_types
    text/plain
    text/css
    text/javascript
    application/json
    application/javascript
    application/xml
    image/svg+xml;
```

**Security headers** (add inside `location /` or at `server` level):
```nginx
add_header X-Frame-Options "SAMEORIGIN" always;
add_header X-Content-Type-Options "nosniff" always;
add_header X-XSS-Protection "1; mode=block" always;
add_header Referrer-Policy "strict-origin-when-cross-origin" always;
add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self' ws: wss:;" always;
add_header Permissions-Policy "camera=(), microphone=(), geolocation=()" always;
```

**Rate limiting** (add at `http` level — note: if this is included via `conf.d/`, the `http` block is implicit in the include, so use a map or add to the main nginx config):
```nginx
# In the server block or a shared config:
limit_req_zone $binary_remote_addr zone=api:10m rate=30r/s;
limit_req_zone $binary_remote_addr zone=login:10m rate=5r/m;
```
Apply to locations:
```nginx
location /api/ {
    limit_req zone=api burst=50 nodelay;
    proxy_pass http://backend:8000;
    ...
}

location /api/v1/auth/login {
    limit_req zone=login burst=3 nodelay;
    proxy_pass http://backend:8000;
    ...
}
```

**Client body size limit:**
```nginx
client_max_body_size 10M;
```

**Acceptance criteria:**
- [ ] `curl -I http://localhost/` returns `X-Frame-Options: SAMEORIGIN`, `X-Content-Type-Options: nosniff`, etc.
- [ ] `curl -H "Accept-Encoding: gzip" -I http://localhost/assets/main.js` returns `Content-Encoding: gzip`
- [ ] Rapid requests to `/api/v1/auth/login` (> 5/min) return `503` or `429`
- [ ] `nginx -t` passes config validation

---

## 5. Phase 3 — CI/CD Pipeline from Scratch (Day 4–5)

**Goal:** Fix B6, B7, B8, B9 — create the entire CI pipeline. Currently **no `.github/` directory exists**.

### 5.1 Create `.github/workflows/ci.yml`

**File:** `.github/workflows/ci.yml` (new)

**Pipeline stages:**

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  backend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Cache pip
        uses: actions/cache@v4                    # B8: caching
        with:
          path: ~/.cache/pip
          key: ${{ runner.os }}-pip-${{ hashFiles('backend/requirements.txt') }}
          restore-keys: ${{ runner.os }}-pip-

      - name: Install dependencies
        run: pip install -r backend/requirements.txt

      - name: Lint (ruff)
        run: pip install ruff && ruff check backend/

      - name: Type check (mypy)
        run: pip install mypy && mypy backend/app --ignore-missing-imports

      - name: Test
        run: pytest backend/tests/ -v --cov=backend/app --cov-report=term-missing

  frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Node
        uses: actions/setup-node@v4
        with:
          node-version: '20'

      - name: Cache npm                                 # B8: caching
        uses: actions/cache@v4
        with:
          path: ~/.npm
          key: ${{ runner.os }}-npm-${{ hashFiles('frontend/package-lock.json') }}
          restore-keys: ${{ runner.os }}-npm-

      - name: Install
        run: npm ci                                     # B11: npm ci
        working-directory: frontend

      - name: Lint
        run: npm run lint
        working-directory: frontend

      - name: Type check
        run: npx tsc --noEmit
        working-directory: frontend

      - name: Test                                      # B6: npm test
        run: npm test -- --run
        working-directory: frontend

      - name: Build
        run: npm run build
        working-directory: frontend

  docker:
    runs-on: ubuntu-latest
    needs: [backend, frontend]
    steps:
      - uses: actions/checkout@v4

      - name: Build Docker images                       # B7: Docker build check
        run: docker compose build

      - name: Smoke test
        run: |
          docker compose up -d
          sleep 15
          curl -f http://localhost:80/ || exit 1
          curl -f http://localhost:8080/healthz || exit 1
          docker compose down

  security:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: pip-audit                                 # B9: security scanning
        run: pipx run pip-audit -r backend/requirements.txt

      - name: npm audit                                 # B9: security scanning
        run: |
          cd frontend
          npm ci
          npm audit --audit-level=high
```

### 5.2 Create `.github/dependabot.yml`

**File:** `.github/dependabot.yml` (new)

```yaml
version: 2
updates:
  - package-ecosystem: "pip"
    directory: "/backend"
    schedule:
      interval: "weekly"

  - package-ecosystem: "npm"
    directory: "/frontend"
    schedule:
      interval: "weekly"

  - package-ecosystem: "docker"
    directory: "/"
    schedule:
      interval: "weekly"

  - package-ecosystem: "github-actions"
    directory: "/"
    schedule:
      interval: "weekly"
```

### 5.3 Add `test` Script to Frontend `package.json`

**File:** `frontend/package.json`

**Fix:** Ensure a `test` script exists:
```json
"scripts": {
  "test": "vitest"
}
```
If Vitest is not installed, add it:
```bash
npm install -D vitest @testing-library/react @testing-library/jest-dom jsdom
```

**Acceptance criteria:**
- [ ] Push to `main` triggers the CI pipeline
- [ ] Backend job: lint + type check + test all pass
- [ ] Frontend job: lint + type check + test + build all pass
- [ ] Docker job: compose build + smoke test passes
- [ ] Security job: pip-audit and npm audit pass (no high/critical)
- [ ] Dependabot PRs are opened for outdated dependencies
- [ ] pip and npm caches reduce install time by > 50%

---

## 6. Phase 4 — Frontend Dead Code & Type Cleanup (Day 5–6)

**Goal:** Fix L1, L2, L3 — remove dead code, clean imports, reduce `any` usage.

### 6.1 Fix L1 — Delete Dead Zustand Stores

**Problem:** `sessionStore.ts` and `taskStore.ts` are created but never imported by any file.

**Files to delete:**
- `frontend/src/store/sessionStore.ts` (21 lines, 0 imports)
- `frontend/src/store/taskStore.ts` (21 lines, 0 imports)

**Verification:** Run `grep -r "sessionStore\|taskStore" frontend/src/` — must return 0 results before deletion.

**Acceptance criteria:**
- [ ] Both files deleted
- [ ] `npm run build` succeeds (no broken imports)
- [ ] `npm test` passes

### 6.2 Fix L2 — Remove Unused Icon Imports

**Problem:** 22 unused icon imports across 3 screens.

**Files to change:**

| File | Unused Imports to Remove |
|------|--------------------------|
| `frontend/src/features/memory/ObsidianScreen.tsx` | `Bot, Globe, Settings, Plus, CheckCircle, Edit3, Tv, Link, Shield, ToggleLeft` (10 icons) |
| `frontend/src/features/settings/SettingsScreen.tsx` | `Bot, Globe, Settings, Plus, CheckCircle, Edit3, Clock, Tv, Link, ToggleLeft` (10 icons) |
| `frontend/src/App.tsx` | `Network, ChevronRight` (2 icons) |

**Acceptance criteria:**
- [ ] All 22 unused imports removed
- [ ] `npx tsc --noEmit` passes
- [ ] All screens render correctly (visual check)

### 6.3 Fix L3 — Reduce `any` Type Usage (57 instances)

**Problem:** 57 uses of `: any` or `as any` across the frontend. These suppress TypeScript's type checking.

**Strategy:** Define proper interfaces for the most common `any` usages. Priority order:

1. **Store types** (highest impact — used everywhere):
   - `frontend/src/store/settingsStore.ts` (5 `any`s): Define `HostMetrics`, `LogEntry` interfaces
   - `frontend/src/store/vaultStore.ts` (4 `any`s): Define `ApiKey`, `VaultEntry` interfaces

2. **Screen callback types** (medium impact):
   - `features/sessions/SessionsScreen.tsx` (3 `any`s): Define `Session`, `Message` types
   - `features/kanban/KanbanScreen.tsx` (4 `any`s): Define `Task`, `KanbanColumn` types
   - `features/dashboard/DashboardScreen.tsx` (3 `any`s): Define `DashboardTask`, `WardenJob` types

3. **Error catch blocks** (low impact):
   - Replace `catch (err: any)` with `catch (err: unknown)` and use type guards

**New file:** `frontend/src/types/index.ts` — centralize all shared interfaces.

**Acceptance criteria:**
- [ ] `any` count reduced from 57 to ≤ 15 (remaining are third-party library boundaries)
- [ ] `npx tsc --noEmit` passes
- [ ] All screens render and function correctly

### 6.4 Enable `noUnusedLocals` in TypeScript Config

**File:** `frontend/tsconfig.app.json`

**Fix:** Change line 19 from `"noUnusedLocals": false` to `"noUnusedLocals": true`.

This will catch future unused imports/variables at compile time, preventing L2-type drift.

**Acceptance criteria:**
- [ ] `npx tsc --noEmit` passes after all unused imports are removed (6.2)
- [ ] Adding a new unused import produces a compile error

---

## 7. Phase 5 — Repo Hygiene & Documentation (Day 6–7)

**Goal:** Fix L4, L5, L6 — clean up the repo structure and documentation.

### 7.1 Fix L4 — Version the CHANGELOG

**Problem:** `CHANGELOG.md` has all entries under `[Unreleased]` with no versioned releases.

**File:** `CHANGELOG.md`

**Fix:**
1. Cut the current `[Unreleased]` content into a versioned release:
   ```markdown
   ## [1.0.0] - 2026-07-04
   ### Added
   ... (move existing entries here)
   
   ### Fixed
   ... (move existing entries here)
   ```
2. Add a fresh empty `[Unreleased]` section above it
3. Add comparison links at the bottom:
   ```markdown
   [Unreleased]: https://github.com/<org>/hermes_agent/compare/v1.0.0...HEAD
   [1.0.0]: https://github.com/<org>/hermes_agent/releases/tag/v1.0.0
   ```
4. Create a git tag: `git tag -a v1.0.0 -m "First production release"`

**Acceptance criteria:**
- [ ] `CHANGELOG.md` has at least one versioned release with a date
- [ ] Git tag `v1.0.0` exists

### 7.2 Fix L5 — Organize Loose Planning Files

**Problem:** 14+ `.md` files in repo root, including planning docs, research notes, and AI protocol files.

**Files to move:**

| File | Destination |
|------|-------------|
| `implementation_plan.md` | `docs/planning/` |
| `claude_implementation_plan.md` | `docs/planning/` |
| `hermes_sprint_10_power_user.md` | `docs/planning/` |
| `king-mode.md` | `docs/planning/` |
| `Hermes Agent.md` | `docs/research/` |
| `Hermes Agent-2.md` | `docs/research/` |
| `agent_os_recommendation.md` | `docs/research/` |
| `free_youtube_resources.md` | `docs/research/` |
| `project_gaps_hermes.md` | `docs/audit/` |

**Files to keep in root:**
- `README.md` — project README
- `CHANGELOG.md` — changelog
- `KNOWN_BUGS.md` — active defect tracker
- `USER_MANUAL.md` — user-facing docs
- `open_code_implementation_paln.md` — active plan (or rename to fix typo: `open_code_implementation_plan.md`)

**Acceptance criteria:**
- [ ] Repo root has ≤ 6 `.md` files
- [ ] `docs/planning/`, `docs/research/`, `docs/audit/` directories created
- [ ] No broken internal links (grep for references to moved files)

### 7.3 Fix L6 — Customize Frontend README

**Problem:** `frontend/README.md` is the default Vite boilerplate with zero project-specific information.

**File:** `frontend/README.md`

**Fix:** Replace with project-specific content:

```markdown
# Hermes Mission Control — Frontend

React + Vite dashboard for the Hermes Agent Mission Control.

## Prerequisites
- Node.js 20+
- npm 10+

## Development

\`\`\`bash
npm install
npm run dev
\`\`\`

Opens at `http://localhost:5173`.

## Environment Variables

Copy `.env.example` to `.env`:

| Variable | Default | Description |
|----------|---------|-------------|
| `VITE_API_BASE_URL` | `/api/v1` | Backend API base URL |
| `VITE_WS_BASE_URL` | `/ws/telemetry` | Telemetry WebSocket path |
| `VITE_PTY_WS_URL` | `/api/pty` | PTY WebSocket path |

## Build

\`\`\`bash
npm run build
\`\`\`

Output in `dist/` — served by the backend or nginx in production.

## Testing

\`\`\`bash
npm test
\`\`\`

## Project Structure

\`\`\`
src/
  features/     # 21 feature directories (auth, kanban, vault, etc.)
  store/        # Zustand state stores
  lib/api/      # Typed API clients per domain
  App.tsx       # Root component
\`\`\`
```

**Acceptance criteria:**
- [ ] `frontend/README.md` contains project-specific setup, env var, and structure docs
- [ ] No Vite boilerplate remains

---

## 8. Verification Matrix

Every issue mapped to its verification method.

| ID | Verification |
|----|-------------|
| **A1** | Open dashboard via Cloudflare tunnel → WebSocket connects (DevTools Network tab shows `wss://tunnel-host/ws/telemetry`) |
| **A2** | `POST /auth/login` → decode JWT → `exp` claim matches configured minutes |
| **B1** | `docker compose up` → `docker compose ps` → all services show `(healthy)` |
| **B2** | `docker stats` → limits column shows configured values |
| **B3** | `curl -I http://localhost/` → security headers present; `curl -H "Accept-Encoding: gzip"` → gzip response |
| **B6** | CI pipeline → frontend job → `npm test` step runs and passes |
| **B7** | CI pipeline → docker job → `docker compose build` step runs and passes |
| **B8** | CI pipeline → cache hit on second run (check step logs for "Cache restored") |
| **B9** | CI pipeline → security job → `pip-audit` and `npm audit` pass |
| **B10** | `docker exec backend whoami` → `appuser`; `docker exec frontend whoami` → `nginx` |
| **B11** | `frontend.Dockerfile` contains `npm ci`; `package-lock.json` is committed |
| **L1** | `sessionStore.ts` and `taskStore.ts` deleted; `npm run build` succeeds |
| **L2** | `grep -r "unused" frontend/src/` → 0 unused imports; `tsc --noEmit` passes |
| **L3** | `grep -c "any" frontend/src/**/*.{ts,tsx}` ≤ 15 |
| **L4** | `CHANGELOG.md` has `## [1.0.0]` with a date |
| **L5** | `ls *.md` in repo root ≤ 6 files |
| **L6** | `frontend/README.md` contains "Hermes Mission Control" |
| **L7** | Second `docker compose build` uses cache (build time < 10s) |

---

## 9. File Touch List

All files that will be created, modified, or deleted.

### Modified Files
| File | Phase | Changes |
|------|-------|---------|
| `frontend/.env.example` | 0 | Relative WS URLs |
| `frontend/.env` | 0 | Remove hardcoded tunnel URL |
| `frontend/src/lib/api/client.ts` | 0 | Handle relative WS URL env vars |
| `backend/app/core/config.py` | 0 | Fix `ACCESS_TOKEN_EXPIRE_MINUTES` default + env override |
| `docker-compose.yml` | 1 | `service_healthy`, resource limits, non-root volume paths, healthchecks |
| `backend.Dockerfile` | 1 | Add `USER appuser` |
| `frontend.Dockerfile` | 1 | `npm ci`, npm cache, non-root nginx user |
| `nginx.conf` | 2 | Gzip, security headers, rate limits, body size limit |
| `frontend/package.json` | 3 | Add `test` script |
| `frontend/tsconfig.app.json` | 4 | `noUnusedLocals: true` |
| `frontend/src/features/memory/ObsidianScreen.tsx` | 4 | Remove 10 unused icon imports |
| `frontend/src/features/settings/SettingsScreen.tsx` | 4 | Remove 10 unused icon imports |
| `frontend/src/App.tsx` | 4 | Remove 2 unused icon imports |
| `frontend/src/store/settingsStore.ts` | 4 | Replace `any` with typed interfaces |
| `frontend/src/store/vaultStore.ts` | 4 | Replace `any` with typed interfaces |
| `frontend/src/features/sessions/SessionsScreen.tsx` | 4 | Replace `any` with typed interfaces |
| `frontend/src/features/kanban/KanbanScreen.tsx` | 4 | Replace `any` with typed interfaces |
| `frontend/src/features/dashboard/DashboardScreen.tsx` | 4 | Replace `any` with typed interfaces |
| `CHANGELOG.md` | 5 | Version the unreleased entries as `1.0.0` |
| `frontend/README.md` | 5 | Replace Vite boilerplate with project docs |
| `backend/.env.example` | 0 | Create/update with `ACCESS_TOKEN_EXPIRE_MINUTES` |

### New Files
| File | Phase | Purpose |
|------|-------|---------|
| `.github/workflows/ci.yml` | 3 | CI pipeline (lint, test, build, docker, security) |
| `.github/dependabot.yml` | 3 | Automated dependency updates |
| `frontend/src/types/index.ts` | 4 | Centralized TypeScript interfaces |
| `docs/planning/` (directory) | 5 | Moved planning docs |
| `docs/research/` (directory) | 5 | Moved research notes |
| `docs/audit/` (directory) | 5 | Moved audit reports |

### Deleted Files
| File | Phase | Reason |
|------|-------|--------|
| `frontend/src/store/sessionStore.ts` | 4 | Dead code — never imported |
| `frontend/src/store/taskStore.ts` | 4 | Dead code — never imported |

### Moved Files
| File | From | To | Phase |
|------|------|----|-------|
| `implementation_plan.md` | root | `docs/planning/` | 5 |
| `claude_implementation_plan.md` | root | `docs/planning/` | 5 |
| `hermes_sprint_10_power_user.md` | root | `docs/planning/` | 5 |
| `king-mode.md` | root | `docs/planning/` | 5 |
| `Hermes Agent.md` | root | `docs/research/` | 5 |
| `Hermes Agent-2.md` | root | `docs/research/` | 5 |
| `agent_os_recommendation.md` | root | `docs/research/` | 5 |
| `free_youtube_resources.md` | root | `docs/research/` | 5 |
| `project_gaps_hermes.md` | root | `docs/audit/` | 5 |

---

## 10. Risk Register

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Non-root user breaks `~/.hermes` volume access | Med | High | Test with `docker compose up` + full workflow; adjust volume mount path and permissions |
| `npm ci` fails due to missing `package-lock.json` | Med | Low | Run `npm install` locally first to generate lock file, then commit |
| Nginx rate limiting blocks legitimate API usage | Low | Med | Set generous `burst` values; monitor 429s in first week |
| Moving files breaks internal doc links | Low | Low | Grep for references before moving; update any cross-references |
| TypeScript `noUnusedLocals: true` surfaces hidden errors | Low | Low | Fix all errors before merging; do not disable the flag |
| CI pipeline is slow (> 10 min) | Med | Low | Use caching aggressively; run backend and frontend jobs in parallel |
| `ACCESS_TOKEN_EXPIRE_MINUTES=1440` is too long for some security policies | Low | Low | Make it env-configurable; document the tradeoff |
| Backend healthcheck endpoint doesn't exist yet | High | Med | Add a simple `/healthz` endpoint that returns 200 with no auth required |

---

## Execution Summary

| Phase | Duration | Issues Resolved | Shippable? |
|-------|----------|----------------|------------|
| 0 — Critical Quick Fixes | 1 day | A1, A2 | Yes — tunnel works, tokens consistent |
| 1 — Docker & Compose Hardening | 2 days | B1, B2, B10, B11, L7 | Yes — secure, resource-bounded containers |
| 2 — Nginx Hardening | 1 day | B3 | Yes — production-grade reverse proxy |
| 3 — CI/CD Pipeline | 2 days | B6, B7, B8, B9 | Yes — automated quality gates |
| 4 — Frontend Cleanup | 2 days | L1, L2, L3 + `noUnusedLocals` | Yes — clean, typed frontend |
| 5 — Repo Hygiene | 1 day | L4, L5, L6 | Yes — organized, documented repo |
| **Total** | **~9 days** | **All 17 issues** | **Production-ready baseline** |

**Critical path:** 0 → 1 → 2 → 3. Phases 4 and 5 can run in parallel with 3.
