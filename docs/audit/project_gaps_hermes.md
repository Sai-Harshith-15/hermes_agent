✅ Audit Complete — Hermes Agent Mission Control

    Repo cloned: /tmp/hermes_agent/
    All 9 known bugs from KNOWN_BUGS.md are CONFIRMED FIXED:

    | Bug     | What was broken                            | Status                              |
    |---------|--------------------------------------------|-------------------------------------|
    | C1      | SECRET_KEY resets on restart               | Fixed ✅ persists to .env           |
    | C2      | Vault /rotate generated fake key           | Fixed ✅ re-encrypts properly       |
    | C3      | Plugin toggle was no-op                    | Fixed ✅ reads/writes manifest.json |
    | C4      | Sandbox API 401s                           | Fixed ✅ Bearer token in client.ts  |
    | N1      | Placeholder analytics data                 | Fixed ✅ real aggregate queries     |
    | N10     | ops.py no timeout                          | Fixed ✅ 30s/60s/300s per command   |
    | DB1-DB3 | Missing pragmas, health endpoints, logging | Fixed ✅ all implemented            |



    🔴 NEW Critical Issues (not in KNOWN_BUGS.md)

    A1 — WS URLs hardcoded to localhost:8000
    frontend/.env.example has:

    VITE_WS_BASE_URL=ws://localhost:8000/ws/telemetry
    VITE_PTY_WS_URL=ws://localhost:8000/api/pty

    These are absolute — behind Cloudflare tunnel they try to connect to the client machine's localhost, not the server. Must be relative: /ws/telemetry, /api/pty

    A2 — ACCESS_TOKEN_EXPIRE_MINUTES mismatch
    .env.example says 1440 (24h), but config.py:35 hardcodes 30 as default class value. These should match.



    🟠 Medium Issues

    | ID    | Issue                                             | Fix                                  |
    |-------|---------------------------------------------------|--------------------------------------|
    | B1    | depends_on: service_started                       | Change to condition: service_healthy |
    | B2    | No mem_limit/cpus in compose                      | Add resource constraints             |
    | B3    | nginx missing gzip, rate limits, security headers | Add to nginx.conf                    |
    | B6    | CI skips npm test                                 | Add test step to workflow            |
    | B7    | CI has no Docker build check                      | Add docker compose build             |
    | B8-B9 | CI no caching, no security scanning               | Add actions/cache + Dependabot       |
    | B10   | Backend Docker runs as root                       | Add USER directive                   |
    | B11   | Uses npm install not npm ci                       | Switch to npm ci                     |



    🟡 Low Issues

    - 2 dead Zustand stores (sessionStore, taskStore — created but never imported)
    - ~38 unused icon imports across 3 screens
    - 52 TypeScript unknown type errors (known R5)
    - CHANGELOG has all entries in [Unreleased] — no versioned releases
    - 14+ loose planning files in repo root (king-mode.md, etc.)
    - Frontend README is default Vite boilerplate — not customized
    - No .npm caching layer in frontend Docker



    Bottom Line

    The project is functionally solid — all 25 API endpoints and 26 frontend screens work. The issues are mostly ops/hygiene: Docker hardening, CI completeness, WS URLs for tunnel, and some dead code cleanup.

    Full audit report: /opt/data/hermes_audit_report.md (11.6 KB)

    Want me to fix any of these? Top priority would be A1 (WS URLs) since it breaks the Cloudflare tunnel, then B10 (root user in Docker) for security.