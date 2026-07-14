"""API integration tests."""

import pytest
from httpx import ASGITransport, AsyncClient

from main import app


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_health_check(client):
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "version" in data


@pytest.mark.asyncio
async def test_root(client):
    response = await client.get("/")
    assert response.status_code == 200
    assert response.json()["name"] == "NexusAI Enterprise Agent Platform"


@pytest.mark.asyncio
async def test_register_and_login(client):
    register_data = {
        "email": "test@nexusai.io",
        "password": "testpassword123",
        "full_name": "Test User",
    }
    response = await client.post("/api/v1/auth/register", json=register_data)
    assert response.status_code == 200
    tokens = response.json()
    assert "access_token" in tokens
    assert "refresh_token" in tokens

    login_response = await client.post("/api/v1/auth/login", json={
        "email": "test@nexusai.io",
        "password": "testpassword123",
    })
    assert login_response.status_code == 200
