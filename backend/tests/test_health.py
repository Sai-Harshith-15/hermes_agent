import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_healthz(client: AsyncClient):
    response = await client.get("/api/v1/healthz")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

@pytest.mark.asyncio
async def test_readyz(client: AsyncClient):
    response = await client.get("/api/v1/readyz")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ready"
    assert data["database"] == "ok"

@pytest.mark.asyncio
async def test_metrics(client: AsyncClient):
    response = await client.get("/api/v1/metrics")
    assert response.status_code == 200
    data = response.json()
    assert "model_usage_total" in data
    assert "api_key_pool_total" in data
    assert "active_agent_runs" in data
    assert "warden_events_total" in data

@pytest.mark.asyncio
async def test_healthz_no_auth_required(unauth_client: AsyncClient):
    response = await unauth_client.get("/api/v1/healthz")
    assert response.status_code == 200
