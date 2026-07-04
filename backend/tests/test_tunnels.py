import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_tunnels_requires_auth(unauth_client: AsyncClient):
    response = await unauth_client.get("/api/v1/tunnels/url")
    assert response.status_code == 401

@pytest.mark.asyncio
async def test_tunnels_url(client: AsyncClient):
    response = await client.get("/api/v1/tunnels/url")
    assert response.status_code == 200
