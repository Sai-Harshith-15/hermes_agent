import asyncio
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.logging import setup_logging
from app.db.database import init_db
from app.websocket_manager import manager
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.middleware import SlowAPIMiddleware
from slowapi.errors import RateLimitExceeded

# API Routers
from app.api.v1.telemetry import router as telemetry_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.auth import router as auth_router
from app.api.v1.agents import router as agents_router
from app.api.v1.sessions import router as sessions_router
from app.api.v1.skills import router as skills_router
from app.api.v1.memory import router as memory_router
from app.api.v1.profiles import router as profiles_router
from app.api.v1.warden import router as warden_router
from app.api.v1.control import router as control_router
from app.api.v1.sandbox import router as sandbox_router
from app.api.v1.tunnels import router as tunnels_router
from app.api.v1.pty import router as pty_router
from app.api.v1.kanban import router as kanban_router
from app.api.v1.config import router as config_router
from app.api.v1.ops import router as ops_router
from app.api.v1.analytics import router as analytics_router
from app.api.v1.mcp import router as mcp_router
from app.api.v1.vault import router as vault_router
from app.api.v1.messaging import router as messaging_router
from app.api.v1.checkpoints import router as checkpoints_router
from app.api.v1.hooks import router as hooks_router
from app.api.v1.curator import router as curator_router
from app.api.v1.plugins import router as plugins_router
from app.api.v1.health import router as health_router
from app.api.v1.usage import router as usage_router
from app.api.v1.health import CorrelationIdMiddleware
import mimetypes
from jose import jwt, JWTError
from app.services.warden.scheduler import start_scheduler, stop_scheduler
from app.api.deps import get_current_user
from app.core.limiter import limiter

@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging(
        level=os.environ.get("LOG_LEVEL", "INFO"),
        json_output=os.environ.get("LOG_JSON", "false").lower() == "true",
    )
    await init_db()
    start_scheduler()
    yield
    stop_scheduler()

app = FastAPI(title=settings.PROJECT_NAME, version="1.0.0", lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)
app.add_middleware(CorrelationIdMiddleware)

_origins = settings.ALLOWED_ORIGINS
_env_origins = os.environ.get("ALLOWED_ORIGINS", "")
if _env_origins:
    _origins = [o.strip() for o in _env_origins.split(",") if o.strip()]

cors_kwargs = {
    "allow_credentials": True,
    "allow_methods": ["*"],
    "allow_headers": ["*"],
}

if "*" in _origins or _env_origins.strip() == "*":
    cors_kwargs["allow_origin_regex"] = ".*"
else:
    cors_kwargs["allow_origins"] = _origins

app.add_middleware(
    CORSMiddleware,
    **cors_kwargs
)

# Include API Routers
app.include_router(auth_router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(health_router, prefix="/api/v1", tags=["health"])

auth_deps = [Depends(get_current_user)]
app.include_router(telemetry_router, prefix="/api/v1/telemetry", tags=["telemetry"], dependencies=auth_deps)
app.include_router(dashboard_router, prefix="/api/v1/dashboard", tags=["dashboard"], dependencies=auth_deps)
app.include_router(agents_router, prefix="/api/v1/agents", tags=["agents"], dependencies=auth_deps)
app.include_router(sessions_router, prefix="/api/v1/sessions", tags=["sessions"], dependencies=auth_deps)
app.include_router(skills_router, prefix="/api/v1/skills", tags=["skills"], dependencies=auth_deps)
app.include_router(memory_router, prefix="/api/v1/memory", tags=["memory"], dependencies=auth_deps)
app.include_router(profiles_router, prefix="/api/v1/profiles", tags=["profiles"], dependencies=auth_deps)
app.include_router(warden_router, prefix="/api/v1/warden", tags=["warden"], dependencies=auth_deps)
app.include_router(control_router, prefix="/api/v1/control", tags=["control"], dependencies=auth_deps)
app.include_router(sandbox_router, prefix="/api/v1/sandbox", tags=["sandbox"], dependencies=auth_deps)
app.include_router(tunnels_router, prefix="/api/v1/tunnels", tags=["tunnels"], dependencies=auth_deps)
app.include_router(kanban_router, prefix="/api/v1/kanban", tags=["kanban"], dependencies=auth_deps)
app.include_router(config_router, prefix="/api/v1/config", tags=["config"], dependencies=auth_deps)
app.include_router(ops_router, prefix="/api/v1/ops", tags=["ops"], dependencies=auth_deps)
app.include_router(analytics_router, prefix="/api/v1/analytics", tags=["analytics"], dependencies=auth_deps)
app.include_router(mcp_router, prefix="/api/v1/mcp", tags=["mcp"], dependencies=auth_deps)
app.include_router(vault_router, prefix="/api/v1/vault", tags=["vault"], dependencies=auth_deps)
app.include_router(messaging_router, prefix="/api/v1/messaging", tags=["messaging"], dependencies=auth_deps)
app.include_router(checkpoints_router, prefix="/api/v1/ops/checkpoints", tags=["checkpoints"], dependencies=auth_deps)
app.include_router(hooks_router, prefix="/api/v1/ops/hooks", tags=["hooks"], dependencies=auth_deps)
app.include_router(curator_router, prefix="/api/v1/skills/curator", tags=["curator"], dependencies=auth_deps)
app.include_router(plugins_router, prefix="/api/v1/plugins", tags=["plugins"], dependencies=auth_deps)
app.include_router(usage_router, prefix="/api/v1/telemetry/usage", tags=["usage"], dependencies=auth_deps)
app.include_router(pty_router, prefix="/api/pty", tags=["pty"])
# WebSocket Endpoint
@app.websocket("/ws/telemetry")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        auth_data = await websocket.receive_json()
        token = auth_data.get("token")
        if not token:
            await websocket.close(code=1008)
            return
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            await websocket.close(code=1008)
            return
    except Exception:
        await websocket.close(code=1008)
        return

    manager.active_connections.append(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)

import os

# Initialize mimetypes for JS
mimetypes.add_type('application/javascript', '.js')

# Mount Plugin static files
# CRITICAL: Prevents boot crashes on fresh deployments
plugin_dir = os.path.expanduser("~/.hermes/plugins")
rollback_dir = os.path.expanduser("~/.hermes/rollback")
os.makedirs(plugin_dir, exist_ok=True)
os.makedirs(rollback_dir, exist_ok=True)

# NOW it is safe to mount and scan
app.mount("/api/plugins-static", StaticFiles(directory=plugin_dir), name="plugins")

# Frontend static mount fallback (for local development without Docker/NGINX)
frontend_dist = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist"))
if os.path.isdir(frontend_dist):
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")

from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.responses import FileResponse, JSONResponse

@app.exception_handler(StarletteHTTPException)
async def spa_exception_handler(request, exc):
    if exc.status_code == 404 and not request.url.path.startswith("/api"):
        index_path = os.path.join(frontend_dist, "index.html")
        if os.path.exists(index_path):
            return FileResponse(index_path)
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
