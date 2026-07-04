import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_ops_doctor(client: AsyncClient):
    response = await client.post("/api/v1/ops/doctor")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"

@pytest.mark.asyncio
async def test_ops_audit(client: AsyncClient):
    response = await client.post("/api/v1/ops/audit")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"

@pytest.mark.asyncio
async def test_ops_backup(client: AsyncClient):
    response = await client.post("/api/v1/ops/backup")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
