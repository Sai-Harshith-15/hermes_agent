import pytest
from app.core.vault import encrypt_secret, decrypt_secret, mask_secret

def test_vault_encryption():
    plaintext = "sk-test-super-secret-key-12345"
    encrypted = encrypt_secret(plaintext)
    assert encrypted != plaintext
    assert len(encrypted) > len(plaintext)
    decrypted = decrypt_secret(encrypted)
    assert decrypted == plaintext

def test_vault_mask_secret():
    assert mask_secret("sk-1234567890abcdef") == "sk-1...cdef"
    assert mask_secret("short") == "***"
    assert mask_secret("") == ""

@pytest.mark.asyncio
async def test_vault_add_requires_auth(unauth_client):
    response = await unauth_client.post("/api/v1/vault/add", json={"provider": "openai", "key": "sk-test"})
    assert response.status_code == 401

@pytest.mark.asyncio
async def test_vault_list(client):
    response = await client.get("/api/v1/vault")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
