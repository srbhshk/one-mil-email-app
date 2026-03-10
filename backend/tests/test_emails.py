"""
T-003-xx: Email endpoint tests.
"""

import pytest

from tests.conftest import TEST_EMAIL_ID


@pytest.mark.asyncio
async def test_list_emails_returns_401_without_token(test_client):
    """T-003-01: GET /api/v1/emails returns 401 without token."""
    response = await test_client.get("/api/v1/emails")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_emails_returns_paginated_list(test_client, auth_headers):
    """T-003-02: GET /api/v1/emails returns paginated list with valid token."""
    response = await test_client.get("/api/v1/emails", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    data = body["data"]
    assert "emails" in data
    assert "total" in data
    assert "page" in data
    assert "page_size" in data
    assert "total_pages" in data
    assert isinstance(data["emails"], list)
    # We seeded 2 inbox emails
    assert data["total"] == 2


@pytest.mark.asyncio
async def test_list_emails_sent_folder(test_client, auth_headers):
    """T-003-03: GET /api/v1/emails?folder=sent returns sent folder."""
    response = await test_client.get("/api/v1/emails?folder=sent", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    data = body["data"]
    assert data["total"] == 1
    assert data["emails"][0]["folder"] == "sent"


@pytest.mark.asyncio
async def test_list_emails_filter_unread(test_client, auth_headers):
    """T-003-04: GET /api/v1/emails?is_read=false returns only unread."""
    response = await test_client.get("/api/v1/emails?is_read=false", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    data = body["data"]
    # Only 1 unread inbox email (alice@example.com)
    assert data["total"] == 1
    assert data["emails"][0]["is_read"] is False


@pytest.mark.asyncio
async def test_list_emails_filter_by_sender(test_client, auth_headers):
    """T-003-05: GET /api/v1/emails?sender=alice filters by sender."""
    response = await test_client.get("/api/v1/emails?sender=alice", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    data = body["data"]
    assert data["total"] == 1
    assert "alice" in data["emails"][0]["sender"]["email"]


@pytest.mark.asyncio
async def test_list_emails_filter_by_keyword(test_client, auth_headers):
    """T-003-06: GET /api/v1/emails?keyword=Project filters by keyword."""
    response = await test_client.get("/api/v1/emails?keyword=Project", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    data = body["data"]
    assert data["total"] == 1
    assert "Project" in data["emails"][0]["subject"]


@pytest.mark.asyncio
async def test_list_emails_filter_by_date_range(test_client, auth_headers):
    """T-003-07: GET /api/v1/emails?date_from=X&date_to=Y filters by date range."""
    from datetime import datetime, timedelta

    # date_from = 3 days ago, date_to = now → should include alice (1 day ago) but not bob (5 days ago)
    date_from = (datetime.utcnow() - timedelta(days=3)).isoformat()
    date_to = datetime.utcnow().isoformat()
    response = await test_client.get(
        f"/api/v1/emails?date_from={date_from}&date_to={date_to}",
        headers=auth_headers,
    )
    assert response.status_code == 200
    body = response.json()
    data = body["data"]
    assert data["total"] == 1
    assert data["emails"][0]["sender"]["email"] == "alice@example.com"


@pytest.mark.asyncio
async def test_get_email_returns_401_without_token(test_client):
    """T-003-08: GET /api/v1/emails/{id} returns 401 without token."""
    response = await test_client.get(f"/api/v1/emails/{TEST_EMAIL_ID}")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_email_returns_404_for_nonexistent(test_client, auth_headers):
    """T-003-09: GET /api/v1/emails/{id} returns 404 for nonexistent email."""
    from bson import ObjectId

    fake_id = str(ObjectId())
    response = await test_client.get(f"/api/v1/emails/{fake_id}", headers=auth_headers)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_email_returns_full_email(test_client, auth_headers):
    """T-003-10: GET /api/v1/emails/{id} returns full email and marks as read."""
    response = await test_client.get(f"/api/v1/emails/{TEST_EMAIL_ID}", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    data = body["data"]
    assert data["id"] == TEST_EMAIL_ID
    assert data["subject"] == "Hello from Alice"
    assert "body_text" in data
    assert "body_html" in data
    assert data["sender"]["email"] == "alice@example.com"


@pytest.mark.asyncio
async def test_send_email_returns_401_without_token(test_client):
    """T-003-11: POST /api/v1/emails/send returns 401 without token."""
    response = await test_client.post(
        "/api/v1/emails/send",
        json={"to": ["test@example.com"], "subject": "Test", "body": "Hello"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_send_email_returns_422_missing_fields(test_client, auth_headers):
    """T-003-12: POST /api/v1/emails/send returns 422 with missing required fields."""
    response = await test_client.post(
        "/api/v1/emails/send",
        json={"to": ["test@example.com"]},  # missing subject and body
        headers=auth_headers,
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_search_emails_returns_401_without_token(test_client):
    """T-003-13: GET /api/v1/emails/search returns 401 without token."""
    response = await test_client.get("/api/v1/emails/search?q=hello")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_search_emails_returns_results(test_client, auth_headers):
    """T-003-14: GET /api/v1/emails/search?q=Alice returns matching emails."""
    response = await test_client.get("/api/v1/emails/search?q=Alice", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    data = body["data"]
    assert "emails" in data
    assert "total" in data
    assert data["total"] >= 1


@pytest.mark.asyncio
async def test_search_emails_returns_422_without_q(test_client, auth_headers):
    """T-003-15: GET /api/v1/emails/search returns 422 without q param."""
    response = await test_client.get("/api/v1/emails/search", headers=auth_headers)
    assert response.status_code == 422
