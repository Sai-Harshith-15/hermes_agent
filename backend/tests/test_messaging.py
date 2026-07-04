import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_messaging_requires_auth(unauth_client: AsyncClient):
    response = await unauth_client.get("/api/v1/messaging/pairing")
    assert response.status_code == 401

@pytest.mark.asyncio
async def test_messaging_pairing(client: AsyncClient):
    response = await client.get("/api/v1/messaging/pairing")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
