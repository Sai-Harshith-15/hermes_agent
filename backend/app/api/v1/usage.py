from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func
from sqlmodel import select

from app.db.database import get_db
from app.models.keys import ModelUsage, ApiKeyPool

router = APIRouter()


@router.get("/by-task")
async def usage_by_task(
    task_id: str = Query(..., description="Kanban task ID"),
    since: Optional[str] = Query(default=None),
    session: AsyncSession = Depends(get_db),
):
    cutoff = _parse_since(since)
    stmt = (
        select(
            ModelUsage.task_id,
            ModelUsage.agent_name,
            ModelUsage.key_id,
            func.sum(ModelUsage.prompt_tokens).label("prompt_tokens"),
            func.sum(ModelUsage.completion_tokens).label("completion_tokens"),
            func.sum(ModelUsage.total_tokens).label("total_tokens"),
            func.sum(ModelUsage.cost_usd).label("total_cost"),
            func.count(ModelUsage.id).label("request_count"),
            func.min(ModelUsage.timestamp).label("first_usage"),
            func.max(ModelUsage.timestamp).label("last_usage"),
        )
        .where(ModelUsage.task_id == task_id, ModelUsage.timestamp >= cutoff)
        .group_by(ModelUsage.task_id, ModelUsage.agent_name, ModelUsage.key_id)
    )
    result = await session.execute(stmt)
    rows = result.all()
    return {"task_id": task_id, "rows": [dict(r._mapping) for r in rows]}


@router.get("/by-agent")
async def usage_by_agent(
    agent_name: str = Query(..., description="Agent name"),
    since: Optional[str] = Query(default=None),
    session: AsyncSession = Depends(get_db),
):
    cutoff = _parse_since(since)
    stmt = (
        select(
            ModelUsage.agent_name,
            func.sum(ModelUsage.prompt_tokens).label("prompt_tokens"),
            func.sum(ModelUsage.completion_tokens).label("completion_tokens"),
            func.sum(ModelUsage.total_tokens).label("total_tokens"),
            func.sum(ModelUsage.cost_usd).label("total_cost"),
            func.count(ModelUsage.id).label("request_count"),
        )
        .where(ModelUsage.agent_name == agent_name, ModelUsage.timestamp >= cutoff)
        .group_by(ModelUsage.agent_name)
    )
    result = await session.execute(stmt)
    rows = result.all()
    return {"agent_name": agent_name, "rows": [dict(r._mapping) for r in rows]}


@router.get("/by-session")
async def usage_by_session(
    session_id: str = Query(..., description="Hermes session UUID"),
    session: AsyncSession = Depends(get_db),
):
    stmt = (
        select(
            ModelUsage.session_id,
            ModelUsage.agent_name,
            ModelUsage.task_id,
            ModelUsage.key_id,
            func.sum(ModelUsage.prompt_tokens).label("prompt_tokens"),
            func.sum(ModelUsage.completion_tokens).label("completion_tokens"),
            func.sum(ModelUsage.total_tokens).label("total_tokens"),
            func.sum(ModelUsage.cost_usd).label("total_cost"),
            func.count(ModelUsage.id).label("request_count"),
        )
        .where(ModelUsage.session_id == session_id)
        .group_by(ModelUsage.session_id, ModelUsage.agent_name, ModelUsage.task_id, ModelUsage.key_id)
    )
    result = await session.execute(stmt)
    rows = result.all()
    return {"session_id": session_id, "rows": [dict(r._mapping) for r in rows]}


@router.get("/by-workflow")
async def usage_by_workflow(
    workflow_id: str = Query(..., description="Workflow ID from kanban"),
    since: Optional[str] = Query(default=None),
    session: AsyncSession = Depends(get_db),
):
    cutoff = _parse_since(since)
    stmt = (
        select(
            ModelUsage.workflow_id,
            func.sum(ModelUsage.prompt_tokens).label("prompt_tokens"),
            func.sum(ModelUsage.completion_tokens).label("completion_tokens"),
            func.sum(ModelUsage.total_tokens).label("total_tokens"),
            func.sum(ModelUsage.cost_usd).label("total_cost"),
            func.count(ModelUsage.id).label("request_count"),
        )
        .where(ModelUsage.workflow_id == workflow_id, ModelUsage.timestamp >= cutoff)
        .group_by(ModelUsage.workflow_id)
    )
    result = await session.execute(stmt)
    rows = result.all()
    return {"workflow_id": workflow_id, "rows": [dict(r._mapping) for r in rows]}


@router.get("/summary")
async def usage_summary(
    since: Optional[str] = Query(default=None),
    bucket: str = Query(default="day", description="Bucket: hour or day"),
    session: AsyncSession = Depends(get_db),
):
    cutoff = _parse_since(since)

    if bucket == "hour":
        time_col = func.strftime("%Y-%m-%d %H:00", ModelUsage.timestamp).label("bucket")
    else:
        time_col = func.date(ModelUsage.timestamp).label("bucket")

    stmt = (
        select(
            time_col,
            func.sum(ModelUsage.prompt_tokens).label("prompt_tokens"),
            func.sum(ModelUsage.completion_tokens).label("completion_tokens"),
            func.sum(ModelUsage.total_tokens).label("total_tokens"),
            func.sum(ModelUsage.cost_usd).label("total_cost"),
            func.count(ModelUsage.id).label("request_count"),
        )
        .where(ModelUsage.timestamp >= cutoff)
        .group_by(time_col)
        .order_by(time_col)
    )
    result = await session.execute(stmt)
    rows = result.all()
    return {"bucket": bucket, "since": cutoff.isoformat(), "rows": [dict(r._mapping) for r in rows]}


@router.post("")
async def create_usage(
    usage: ModelUsage,
    session: AsyncSession = Depends(get_db),
):
    session.add(usage)
    await session.commit()
    await session.refresh(usage)

    key = await session.get(ApiKeyPool, usage.key_id)
    if key:
        key.current_usage_pct = min(100.00, key.current_usage_pct + 5.0)
        session.add(key)
        await session.commit()

    from app.websocket_manager import manager
    await manager.broadcast({
        "type": "usage_update",
        "data": usage.model_dump(mode="json"),
    })
    return usage


def _parse_since(since: Optional[str]) -> datetime:
    if since is None:
        return datetime.utcnow() - timedelta(days=30)
    if since.endswith("d"):
        return datetime.utcnow() - timedelta(days=int(since[:-1]))
    if since.endswith("h"):
        return datetime.utcnow() - timedelta(hours=int(since[:-1]))
    return datetime.fromisoformat(since)
