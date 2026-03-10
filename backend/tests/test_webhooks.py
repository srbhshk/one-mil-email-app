"""
T-005-xx: Webhook endpoint tests.
"""

import base64
import json

import pytest


def _make_pubsub_body(email_address: str, history_id: str) -> dict:
    """Build a valid Gmail Pub/Sub push notification body."""
    data = json.dumps({"emailAddress": email_address, "historyId": history_id})
    data_b64 = base64.b64encode(data.encode()).decode()
    return {
        "message": {
            "data": data_b64,
            "messageId": "test-message-id",
            "publishTime": "2026-03-07T00:00:00Z",
        },
        "subscription": "projects/test/subscriptions/gmail-push",
    }


@pytest.mark.asyncio
async def test_gmail_push_returns_400_on_invalid_json(test_client):
    """T-005-01: POST /api/v1/webhooks/gmail/push returns 400 on invalid JSON."""
    response = await test_client.post(
        "/api/v1/webhooks/gmail/push",
        content=b"not-json",
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_gmail_push_returns_200_on_empty_message(test_client):
    """T-005-02: POST /api/v1/webhooks/gmail/push returns 200 on empty message."""
    response = await test_client.post(
        "/api/v1/webhooks/gmail/push",
        json={"message": {}},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"


@pytest.mark.asyncio
async def test_gmail_push_returns_400_on_invalid_base64(test_client):
    """T-005-03: POST /api/v1/webhooks/gmail/push returns 400 on invalid base64."""
    response = await test_client.post(
        "/api/v1/webhooks/gmail/push",
        json={"message": {"data": "!!!not-valid-base64!!!"}},
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_gmail_push_returns_200_for_unknown_email(test_client):
    """T-005-04: POST /api/v1/webhooks/gmail/push returns 200 for unknown email."""
    body = _make_pubsub_body("unknown@example.com", "99999")
    response = await test_client.post(
        "/api/v1/webhooks/gmail/push",
        json=body,
    )
    assert response.status_code == 200
    resp_body = response.json()
    assert resp_body["status"] == "ok"


@pytest.mark.asyncio
async def test_gmail_push_returns_200_for_known_email(test_client):
    """T-005-04b: POST /api/v1/webhooks/gmail/push returns 200 for known email (triggers background task)."""
    body = _make_pubsub_body("testuser@example.com", "12346")
    response = await test_client.post(
        "/api/v1/webhooks/gmail/push",
        json=body,
    )
    assert response.status_code == 200
    resp_body = response.json()
    assert resp_body["status"] == "ok"
