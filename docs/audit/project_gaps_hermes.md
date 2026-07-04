 Sent to Telegram (msg #247). Full fix guide also saved at /opt/data/remaining_8_bugs_fix_guide.md.

    Here's the quick reference — 8 bugs, priority order:

    ID: N8 🟠
    File: backend/app/api/v1/ops.py
    What to Fix: /doctor & /audit always return "success" even if command fails — check exit code
    Effort: 15 min
    ────────────────────────────────────────
    ID: R2 🟠
    File: backend/app/api/v1/vault.py
    What to Fix: Key rotation stores in DB but never updates Hermes config.yaml/.env
    Effort: 30 min
    ────────────────────────────────────────
    ID: R3 🟠
    File: backend/app/core/config.py:40
    What to Fix: Allowed origins hardcoded to localhost — Cloudflare tunnel gets CORS error
    Effort: 5 min
    ────────────────────────────────────────
    ID: R4 🟠
    File: security.py, auth.py
    What to Fix: No refresh tokens + 2FA/TOTP column exists but unused
    Effort: 1-2 hrs
    ────────────────────────────────────────
    ID: N11 🟡
    File: frontend/src/.../NativeDashboardScreen.tsx
    What to Fix: iframe points to deleted /docs route — shows blank page
    Effort: 10 min
    ────────────────────────────────────────
    ID: N12 🟡
    File: Various backend/
    What to Fix: tasks_adapter references (might already be fixed — grep returned empty)
    Effort: Verify
    ────────────────────────────────────────
    ID: R6 🟡
    File: backend/.../warden/key_probe.py
    What to Fix: Missing xAI + Ollama provider probes (silently skipped)
    Effort: 20 min
    ────────────────────────────────────────
    ID: R7 🟡
    File: backend/.../warden/healer.py
    What to Fix: Healer is suggest-only, no autonomy level gate
    Effort: 30 min