import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_plugins_requires_auth(unauth_client: AsyncClient):
    response = await unauth_client.get("/api/v1/plugins/manifests")
    assert response.status_code == 401

@pytest.mark.asyncio
async def test_plugins_manifests(client: AsyncClient):
    response = await client.get("/api/v1/plugins/manifests")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

@pytest.mark.asyncio
async def test_plugin_toggle_not_found(client: AsyncClient):
    response = await client.post("/api/v1/plugins/nonexistent_plugin/toggle")
    assert response.status_code == 404
