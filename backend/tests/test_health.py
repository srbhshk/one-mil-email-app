"""
T-001-01: Health endpoint tests.
"""

import pytest


@pytest.mark.asyncio
async def test_health_returns_200(test_client):
    """T-001-01: GET /health returns 200 with status ok."""
    response = await test_client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "service" in body
