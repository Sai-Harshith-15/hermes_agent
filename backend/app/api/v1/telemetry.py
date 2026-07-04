from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func
from sqlmodel import select

from app.db.database import get_db
from app.websocket_manager import manager
from app.models import (
    HostMetrics, ApiKeyPool, ModelUsage, AgentRuns, Tasks, AgentLogs
)

router = APIRouter()

# 1. Host Metrics POST
@router.post("/metrics/host", response_model=HostMetrics)
async def create_host_metrics(metrics: HostMetrics, session: AsyncSession = Depends(get_db)):
    session.add(metrics)
    await session.commit()
    await session.refresh(metrics)
    
    await manager.broadcast({
        "type": "host_metrics",
        "data": metrics.model_dump(mode="json")
    })
    return metrics

# 2. Agent Logs POST
@router.post("/log", response_model=AgentLogs)
async def create_agent_log(log: AgentLogs, session: AsyncSession = Depends(get_db)):
    session.add(log)
    await session.commit()
    await session.refresh(log)
    
    await manager.broadcast({
        "type": "agent_log",
        "data": log.model_dump(mode="json")
    })
    return log

# 3. API Key pool manager POST
@router.post("/key", response_model=ApiKeyPool)
async def create_or_update_key(key: ApiKeyPool, session: AsyncSession = Depends(get_db)):
    result = await session.execute(select(ApiKeyPool).where(ApiKeyPool.api_key_masked == key.api_key_masked))
    existing = result.scalars().first()
    if existing:
        existing.status = key.status
        existing.current_usage_pct = key.current_usage_pct
        existing.rpm_limit = key.rpm_limit
        existing.updated_at = datetime.utcnow()
        session.add(existing)
        await session.commit()
        await session.refresh(existing)
        key = existing
    else:
        session.add(key)
        await session.commit()
        await session.refresh(key)
        
    await manager.broadcast({
        "type": "api_key_status",
        "data": key.model_dump(mode="json")
    })
    return key

# 4. API Key usages POST
@router.post("/key-usage", response_model=ModelUsage)
async def create_key_usage(usage: ModelUsage, session: AsyncSession = Depends(get_db)):
    session.add(usage)
    await session.commit()
    await session.refresh(usage)
    
    key = await session.get(ApiKeyPool, usage.key_id)
    if key:
        key.current_usage_pct = min(100.00, key.current_usage_pct + 5.0)
        session.add(key)
        await session.commit()
        
    await manager.broadcast({
        "type": "api_key_usage",
        "data": usage.model_dump(mode="json")
    })
    return usage

# 5. Agent Run session start/stop POST
@router.post("/agent-run", response_model=AgentRuns)
async def create_or_update_run(run: AgentRuns, session: AsyncSession = Depends(get_db)):
    existing = await session.get(AgentRuns, run.id)
    if existing:
        existing.status = run.status
        if run.end_time:
            existing.end_time = run.end_time
        session.add(existing)
        await session.commit()
        await session.refresh(existing)
        run = existing
    else:
        session.add(run)
        await session.commit()
        await session.refresh(run)
        
    await manager.broadcast({
        "type": "agent_run",
        "data": run.model_dump(mode="json")
    })
    return run

# 6. Tasks POST
@router.post("/task", response_model=Tasks)
async def create_or_update_task(task: Tasks, session: AsyncSession = Depends(get_db)):
    existing = await session.get(Tasks, task.id)
    if existing:
        existing.status = task.status
        existing.agent_name = task.agent_name
        existing.updated_at = datetime.utcnow()
        session.add(existing)
        await session.commit()
        await session.refresh(existing)
        task = existing
    else:
        session.add(task)
        await session.commit()
        await session.refresh(task)
        
    await manager.broadcast({
        "type": "task_status",
        "data": task.model_dump(mode="json")
    })
    return task

# 7. Analytics GET
@router.get("/analytics")
async def get_analytics(
    since: str = Query(default=None, description="ISO date or '7d','30d'"),
    by: str = Query(default="day", description="Group by: day, agent, task, session"),
    session: AsyncSession = Depends(get_db),
):
    if since and since.endswith("d"):
        days = int(since[:-1])
        cutoff = datetime.utcnow() - timedelta(days=days)
    elif since:
        cutoff = datetime.fromisoformat(since)
    else:
        cutoff = datetime.utcnow() - timedelta(days=30)

    if by == "agent":
        stmt = (
            select(
                ModelUsage.agent_name,
                func.sum(ModelUsage.prompt_tokens).label("prompt_tokens"),
                func.sum(ModelUsage.completion_tokens).label("completion_tokens"),
                func.sum(ModelUsage.total_tokens).label("total_tokens"),
                func.sum(ModelUsage.cost_usd).label("total_cost"),
                func.count(ModelUsage.id).label("request_count"),
            )
            .where(ModelUsage.timestamp >= cutoff)
            .group_by(ModelUsage.agent_name)
        )
    elif by == "task":
        stmt = (
            select(
                ModelUsage.task_id,
                func.sum(ModelUsage.prompt_tokens).label("prompt_tokens"),
                func.sum(ModelUsage.completion_tokens).label("completion_tokens"),
                func.sum(ModelUsage.total_tokens).label("total_tokens"),
                func.sum(ModelUsage.cost_usd).label("total_cost"),
                func.count(ModelUsage.id).label("request_count"),
            )
            .where(ModelUsage.timestamp >= cutoff)
            .group_by(ModelUsage.task_id)
        )
    elif by == "session":
        stmt = (
            select(
                ModelUsage.session_id,
                func.sum(ModelUsage.prompt_tokens).label("prompt_tokens"),
                func.sum(ModelUsage.completion_tokens).label("completion_tokens"),
                func.sum(ModelUsage.total_tokens).label("total_tokens"),
                func.sum(ModelUsage.cost_usd).label("total_cost"),
                func.count(ModelUsage.id).label("request_count"),
            )
            .where(ModelUsage.timestamp >= cutoff)
            .group_by(ModelUsage.session_id)
        )
    else:
        stmt = (
            select(
                func.date(ModelUsage.timestamp).label("day"),
                func.sum(ModelUsage.prompt_tokens).label("prompt_tokens"),
                func.sum(ModelUsage.completion_tokens).label("completion_tokens"),
                func.sum(ModelUsage.total_tokens).label("total_tokens"),
                func.sum(ModelUsage.cost_usd).label("total_cost"),
                func.count(ModelUsage.id).label("request_count"),
            )
            .where(ModelUsage.timestamp >= cutoff)
            .group_by(func.date(ModelUsage.timestamp))
        )

    result = await session.execute(stmt)
    rows = result.all()

    summary_stmt = (
        select(
            func.sum(ModelUsage.prompt_tokens).label("prompt_tokens"),
            func.sum(ModelUsage.completion_tokens).label("completion_tokens"),
            func.sum(ModelUsage.total_tokens).label("total_tokens"),
            func.sum(ModelUsage.cost_usd).label("total_cost"),
            func.count(ModelUsage.id).label("request_count"),
        )
        .where(ModelUsage.timestamp >= cutoff)
    )
    summary_result = await session.execute(summary_stmt)
    summary_row = summary_result.one()

    return {
        "status": "success",
        "data": {
            "grouped_by": by,
            "since": cutoff.isoformat(),
            "rows": [dict(row._mapping) for row in rows],
            "summary": {
                "prompt_tokens": summary_row.prompt_tokens or 0,
                "completion_tokens": summary_row.completion_tokens or 0,
                "total_tokens": summary_row.total_tokens or 0,
                "total_cost": summary_row.total_cost or 0.0,
                "request_count": summary_row.request_count or 0,
            },
        },
    }
