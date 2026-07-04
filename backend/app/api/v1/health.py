import time
import logging
from fastapi import APIRouter, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from app.core.logging import new_correlation_id

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/healthz")
async def healthz():
    return {"status": "ok"}


@router.get("/readyz")
async def readyz():
    from app.db.database import engine
    from sqlalchemy import text
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return {"status": "ready", "database": "ok"}
    except Exception as e:
        return Response(
            status_code=503,
            content=f'{{"status":"not_ready","database":"{str(e)}"}}',
            media_type="application/json",
        )


@router.get("/metrics")
async def metrics():
    from app.db.database import async_session_maker
    from sqlmodel import select, func
    from app.models.keys import ModelUsage, ApiKeyPool
    from app.models.agents import AgentRuns
    from app.models.warden import WardenEvent

    async with async_session_maker() as session:
        usage_count = (await session.execute(select(func.count(ModelUsage.id)))).scalar() or 0
        key_count = (await session.execute(select(func.count(ApiKeyPool.id)))).scalar() or 0
        active_runs = (
            await session.execute(
                select(func.count(AgentRuns.id)).where(AgentRuns.status == "Active")
            )
        ).scalar() or 0
        warden_events = (await session.execute(select(func.count(WardenEvent.id)))).scalar() or 0

    return {
        "model_usage_total": usage_count,
        "api_key_pool_total": key_count,
        "active_agent_runs": active_runs,
        "warden_events_total": warden_events,
    }


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        cid = request.headers.get("X-Correlation-ID", new_correlation_id())
        request.state.correlation_id = cid
        start = time.perf_counter()
        response: Response = await call_next(request)
        duration_ms = (time.perf_counter() - start) * 1000
        response.headers["X-Correlation-ID"] = cid
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        logger.info(
            "%s %s %d %.1fms",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
            extra={"correlation_id": cid},
        )
        return response
