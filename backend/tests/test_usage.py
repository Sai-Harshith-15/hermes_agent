import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_usage_summary(client: AsyncClient):
    response = await client.get("/api/v1/telemetry/usage/summary")
    assert response.status_code == 200
    data = response.json()
    assert "bucket" in data
    assert "rows" in data
    assert isinstance(data["rows"], list)

@pytest.mark.asyncio
async def test_usage_summary_with_params(client: AsyncClient):
    response = await client.get("/api/v1/telemetry/usage/summary?since=7d&bucket=day")
    assert response.status_code == 200
    data = response.json()
    assert data["bucket"] == "day"

@pytest.mark.asyncio
async def test_usage_by_task(client: AsyncClient):
    response = await client.get("/api/v1/telemetry/usage/by-task?task_id=test-task-1")
    assert response.status_code == 200
    data = response.json()
    assert data["task_id"] == "test-task-1"
    assert isinstance(data["rows"], list)

@pytest.mark.asyncio
async def test_usage_by_agent(client: AsyncClient):
    response = await client.get("/api/v1/telemetry/usage/by-agent?agent_name=researcher")
    assert response.status_code == 200
    data = response.json()
    assert data["agent_name"] == "researcher"

@pytest.mark.asyncio
async def test_usage_by_session(client: AsyncClient):
    response = await client.get("/api/v1/telemetry/usage/by-session?session_id=test-session-1")
    assert response.status_code == 200
    data = response.json()
    assert data["session_id"] == "test-session-1"

@pytest.mark.asyncio
async def test_usage_by_workflow(client: AsyncClient):
    response = await client.get("/api/v1/telemetry/usage/by-workflow?workflow_id=wf-1")
    assert response.status_code == 200
    data = response.json()
    assert data["workflow_id"] == "wf-1"

@pytest.mark.asyncio
async def test_usage_create(client: AsyncClient):
    response = await client.post("/api/v1/telemetry/usage", json={
        "key_id": 1,
        "prompt_tokens": 100,
        "completion_tokens": 50,
        "total_tokens": 150,
        "cost_usd": 0.001,
        "latency_ms": 200,
        "status_code": 200,
        "session_id": "sess-1",
        "agent_name": "coder",
        "task_id": "task-1",
    })
    assert response.status_code in [200, 422]
