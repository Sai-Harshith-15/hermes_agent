import pytest
from httpx import AsyncClient

from unittest.mock import patch

@pytest.mark.asyncio
@patch("app.api.v1.ops.execute_command")
async def test_ops_doctor(mock_exec, client: AsyncClient):
    mock_exec.return_value = (0, "mock output")
    response = await client.post("/api/v1/ops/doctor")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"

@pytest.mark.asyncio
@patch("app.api.v1.ops.execute_command")
async def test_ops_audit(mock_exec, client: AsyncClient):
    mock_exec.return_value = (0, "mock output")
    response = await client.post("/api/v1/ops/audit")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"

@pytest.mark.asyncio
@patch("app.api.v1.ops.execute_command")
async def test_ops_backup(mock_exec, client: AsyncClient):
    mock_exec.return_value = (0, "mock output")
    response = await client.post("/api/v1/ops/backup")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
