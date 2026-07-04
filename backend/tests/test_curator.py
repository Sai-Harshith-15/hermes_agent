import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_curator_requires_auth(unauth_client: AsyncClient):
    response = await unauth_client.get("/api/v1/skills/curator")
    assert response.status_code == 401
