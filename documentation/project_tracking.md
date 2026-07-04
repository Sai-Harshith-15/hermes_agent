# Project Tracking — Hermes Mission Control

> **WARNING:** This project is in **Beta** (composite production grade: 5.3/10). Claims of "Production Release" or "Sprint 10 Complete" in earlier revisions were aspirational, not factual. See `KNOWN_BUGS.md` for the current defect list.

## Overview
Hermes Mission Control (HMC) is a single-port FastAPI + React/Vite dashboard that provides a "God View" over the Hermes Agent. It mounts `~/.hermes/plugins/` and the React `dist/` behind one Uvicorn process (default :8000), tunnels it through Cloudflare, and exposes ~25 API routers plus WebSocket endpoints.

## Folder Structure
- **`backend/`**: FastAPI implementation, SQLite adapters (`services/hermes/`, `services/warden/`), PTY websocket (`pty.py`), and static file mounting for the frontend.
- **`frontend/`**: React + Vite SPA containing the dashboard widgets, `@xterm/xterm` terminal, and dynamic API endpoints.
- **`docker-compose.yml`**: Unified single-port setup combining backend, frontend, and automated Cloudflare Tunnel deployment.
- **`documentation/`**: Modular markdown documentation outlining the architecture and domains.
- **`integrations/`**: Hermes log shim and usage hook for bridging Hermes Agent data.

## Feature Status (Honest Assessment)

### Phase 1 — Core Architecture
| Feature | Status | Evidence |
|---|---|---|
| PTY Terminal (`@xterm/xterm`) | ✅ Implemented | `api/v1/pty.py`, `features/terminal/TerminalScreen.tsx` |
| Single-port backend + frontend | ✅ Implemented | `main.py` mounts both, SPA fallback works |
| Reverse Proxy / Cloudflare Tunnel | 🟡 Partial | `tunnel_service.py` reads quick-tunnel URL only; no named-tunnel CRUD |
| FTS5 Sessions View | ✅ Implemented | `state_adapter.py:search_sessions` |
| Kanban Boards | ✅ Implemented | `kanban_adapter.py`, `api/v1/kanban.py`, `KanbanScreen.tsx` |
| Profile Manager | 🟡 Partial | `api/v1/profiles.py` is thin (1 KB); no real profile read |
| Monaco Config Editors | ✅ Implemented | `SettingsScreen.tsx` |

### Phase 2 — Important Features
| Feature | Status | Evidence |
|---|---|---|
| MCP Server Hub | 🟡 Partial | `api/v1/mcp.py` exists; "Test Connection" does not spawn process |
| Skills Management | ✅ Implemented | `api/v1/skills.py`, `SkillsScreen.tsx` |

### Phase 3 — Polish
| Feature | Status | Evidence |
|---|---|---|
| Analytics / Token Metrics | 🔴 Broken | `telemetry.py:/analytics` returns hard-coded placeholder (N1) |
| Dynamic Themes | ✅ Implemented | `ThemesScreen.tsx` parses `~/.hermes/dashboard-themes/` |
| Webhooks | ✅ Implemented | `webhook_service.py` handles HMAC |

### Sprint 10 — Power-User Expansion
| Feature | Status | Evidence |
|---|---|---|
| Checkpoint Management | ✅ Implemented | `api/v1/checkpoints.py`, `CheckpointsScreen.tsx` |
| Shell Hooks | ✅ Implemented | `api/v1/hooks.py`, `ShellHooksScreen.tsx` |
| Skill Curator | ✅ Implemented | `api/v1/curator.py` |
| Plugin Loader SDK | 🔴 Broken | `plugins.py:/toggle` is a no-op (C3); `PluginLoader.tsx` too thin |

### Security & DevOps
| Feature | Status | Evidence |
|---|---|---|
| PID namespace (`pid: host`) | ✅ Implemented | `docker-compose.yml` |
| Path traversal fix | ✅ Implemented | Checkpoints API |
| Static mount boot fix | ✅ Implemented | `os.makedirs` before `StaticFiles` |
| JS MIME type fix | ✅ Implemented | `mimetypes.add_type` in `main.py` |
| WAL mode | ✅ Implemented | `database.py` pragma on connect |

### Auth & RBAC
| Feature | Status | Evidence |
|---|---|---|
| JWT authentication | ✅ Implemented | `security.py`, `deps.py` |
| Rate-limit on `/auth/login` | ✅ Implemented | `slowapi` 5/min in `auth.py` |
| RBAC hierarchy | 🔴 Missing | `rbac.py` is flat list; no `owner > operator > viewer` hierarchy (N6) |
| Refresh tokens | 🔴 Missing | Only access tokens, no rotation |
| 2FA / TOTP | 🔴 Missing | Column exists in `User` model but no endpoints |

### Observability & Cost Tracking
| Feature | Status | Evidence |
|---|---|---|
| `/healthz`, `/readyz`, `/metrics` | 🔴 Missing | No health endpoints exist (N11) |
| Token-per-task tracking | 🔴 Missing | `ModelUsage` has no `task_id`/`session_id`/`agent_name` FK (N5) |
| Structured logging | 🔴 Missing | Uses `logging.basicConfig`; no JSON, no correlation ID |
| Sentry / OpenTelemetry | 🔴 Missing | Errors die in stderr |

### Warden Self-Healing
| Feature | Status | Evidence |
|---|---|---|
| Key probe | 🟡 Partial | `key_probe.py` covers OpenAI/Anthropic/OpenRouter/Groq/Google; xAI/Ollama missing |
| Loop detector | 🟡 Partial | Works but uses hardcoded path (N4 residual) |
| Healer | 🟡 Partial | "Suggest" mode only; no autonomy level gate |
| Backup service | 🟡 Partial | Exists but never verified via drill |

### Control Plane
| Feature | Status | Evidence |
|---|---|---|
| Inject task / Steer / Pause / Kill | 🟡 Partial | `control_adapter.py` uses CLI; graceful degradation when hermes unavailable |
| Messaging channel setup | 🟡 Partial | `messaging.py` exists; end-to-end not verified |

### Data Layer
| Feature | Status | Evidence |
|---|---|---|
| Alembic migrations | 🔴 Broken | Both migration files are empty (N3) |
| Foreign keys pragma | 🔴 Missing | Not set in `database.py` |
| Busy timeout | 🔴 Missing | Not set in `database.py` |

## Kanban Tracking Integration
Hermes handles its own internal work tracking using a local `kanban.db` (SQLite).
The Mission Control dashboard integrates with this tracking system to show the current phase and health of the overarching project.
- **Data Source**: `~/.hermes/kanban.db`
- **Visualization**: The React frontend polls `kanban.db` (via the backend) and renders active agents, their delegated tasks, and status (Todo / In-Progress / Done) dynamically.
