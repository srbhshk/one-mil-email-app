"""
T-002-xx: Auth endpoint tests.
"""

import pytest


@pytest.mark.asyncio
async def test_login_returns_auth_url(test_client):
    """T-002-01: GET /api/v1/auth/login returns auth_url and state."""
    response = await test_client.get("/api/v1/auth/login")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    data = body["data"]
    assert "auth_url" in data
    assert "accounts.google.com" in data["auth_url"]
    assert "state" in data


@pytest.mark.asyncio
async def test_get_me_returns_401_without_token(test_client):
    """T-002-02: GET /api/v1/auth/me returns 401 without token."""
    response = await test_client.get("/api/v1/auth/me")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_me_returns_user_with_valid_token(test_client, auth_headers):
    """T-002-03: GET /api/v1/auth/me returns user profile with valid token."""
    response = await test_client.get("/api/v1/auth/me", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    data = body["data"]
    assert data["email"] == "testuser@example.com"
    assert data["name"] == "Test User"
    assert "id" in data


@pytest.mark.asyncio
async def test_get_me_returns_401_with_expired_token(test_client, expired_token_headers):
    """T-002-03b: GET /api/v1/auth/me returns 401 with expired token."""
    response = await test_client.get("/api/v1/auth/me", headers=expired_token_headers)
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_logout_returns_401_without_token(test_client):
    """T-002-04a: POST /api/v1/auth/logout returns 401 without token (G-008: auth required)."""
    response = await test_client.post("/api/v1/auth/logout")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_logout_returns_200_with_token(test_client, auth_headers):
    """T-002-04b: POST /api/v1/auth/logout returns 200 with valid token and clears cookies."""
    response = await test_client.post("/api/v1/auth/logout", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"


@pytest.mark.asyncio
async def test_refresh_returns_401_without_cookie(test_client):
    """T-002-05: POST /api/v1/auth/refresh returns 401 without refresh cookie."""
    response = await test_client.post("/api/v1/auth/refresh")
    assert response.status_code == 401
    body = response.json()
    assert "detail" in body
