"""
T-009-xx: Unit tests for AssistantService._execute_tool() UIAction mapping.
No Anthropic API calls — tests the tool→UIAction translation logic only.
"""

import os

os.environ.setdefault("APP_SECRET_KEY", "test-secret-key-32-chars-minimum!!")
os.environ.setdefault("MONGODB_URL", "mongodb://localhost:27017/test_db")
os.environ.setdefault("GOOGLE_CLIENT_ID", "test-client-id")
os.environ.setdefault("GOOGLE_CLIENT_SECRET", "test-client-secret")
os.environ.setdefault("ANTHROPIC_API_KEY", "sk-ant-test")
os.environ.setdefault("JWT_SECRET_KEY", "test-jwt-secret-key-32-chars-min!!")

from unittest.mock import AsyncMock, MagicMock

import pytest

from app.models.user import GoogleTokens, User
from app.services.assistant_service import AssistantService


def _make_service() -> AssistantService:
    mock_conv_repo = MagicMock()
    mock_email_repo = MagicMock()
    mock_email_repo.search = AsyncMock(return_value=[])
    return AssistantService(mock_conv_repo, mock_email_repo)


def _make_user() -> User:
    return User(
        google_id="g-123",
        email="test@example.com",
        name="Test User",
        tokens=GoogleTokens(access_token="tok", token_uri="https://oauth2.googleapis.com/token"),
    )


@pytest.mark.asyncio
async def test_execute_tool_compose_email():
    """T-009-01: UIAction compose maps tool input correctly."""
    svc = _make_service()
    user = _make_user()
    context = {"current_view": "inbox"}

    action = await svc._execute_tool(
        "compose_email",
        {
            "to": ["john@example.com"],
            "subject": "Meeting Tomorrow",
            "body": "Let's meet at 3pm",
            "cc": [],
            "auto_send": False,
        },
        user,
        context,
    )

    assert action is not None
    assert action.action == "compose"
    assert "john@example.com" in action.params["to"]
    assert action.params["subject"] == "Meeting Tomorrow"
    assert action.params["body"] == "Let's meet at 3pm"
    assert action.params["auto_send"] is False


@pytest.mark.asyncio
async def test_execute_tool_filter_emails():
    """T-009-02: UIAction filter maps folder/sender/keyword correctly."""
    svc = _make_service()
    user = _make_user()
    context = {"current_view": "inbox"}

    action = await svc._execute_tool(
        "filter_emails",
        {
            "folder": "inbox",
            "sender": "alice@example.com",
            "keyword": "project",
            "is_read": False,
        },
        user,
        context,
    )

    assert action is not None
    assert action.action == "filter"
    assert action.params["folder"] == "inbox"
    assert action.params["sender"] == "alice@example.com"
    assert action.params["keyword"] == "project"
    assert action.params["is_read"] is False


@pytest.mark.asyncio
async def test_execute_tool_navigate_to():
    """T-009-03: UIAction navigate maps view correctly."""
    svc = _make_service()
    user = _make_user()
    context = {}

    action = await svc._execute_tool(
        "navigate_to",
        {"view": "sent"},
        user,
        context,
    )

    assert action is not None
    assert action.action == "navigate"
    assert action.params["view"] == "sent"


@pytest.mark.asyncio
async def test_execute_tool_navigate_to_email_detail():
    """T-009-03b: UIAction navigate to email_detail includes email_id."""
    svc = _make_service()
    user = _make_user()
    context = {}

    action = await svc._execute_tool(
        "navigate_to",
        {"view": "email_detail", "email_id": "abc123"},
        user,
        context,
    )

    assert action is not None
    assert action.action == "navigate"
    assert action.params["view"] == "email_detail"
    assert action.params["email_id"] == "abc123"


@pytest.mark.asyncio
async def test_execute_tool_reply_to_current_with_open_email():
    """T-009-04: reply_to_current uses open_email context."""
    svc = _make_service()
    user = _make_user()
    context = {
        "current_view": "email_detail",
        "open_email": {
            "id": "email-123",
            "gmail_id": "gmail-456",
            "thread_id": "thread-789",
            "subject": "Original Subject",
            "sender": {"name": "Alice", "email": "alice@example.com"},
            "date": "2026-03-07T10:00:00",
        },
    }

    action = await svc._execute_tool(
        "reply_to_current",
        {"body": "Thanks for your email!"},
        user,
        context,
    )

    assert action is not None
    assert action.action == "compose"
    assert "alice@example.com" in action.params["to"]
    assert action.params["subject"] == "Re: Original Subject"
    assert action.params["body"] == "Thanks for your email!"
    assert action.params["reply_to_gmail_id"] == "gmail-456"
    assert action.params["thread_id"] == "thread-789"


@pytest.mark.asyncio
async def test_execute_tool_reply_to_current_without_open_email():
    """T-009-04b: reply_to_current returns show_message when no email is open."""
    svc = _make_service()
    user = _make_user()
    context = {"current_view": "inbox"}  # no open_email

    action = await svc._execute_tool(
        "reply_to_current",
        {},
        user,
        context,
    )

    assert action is not None
    assert action.action == "show_message"
    assert "No email" in action.params["message"]


@pytest.mark.asyncio
async def test_execute_tool_search_and_open_no_results():
    """T-009-04c: search_and_open returns show_message when no results found."""
    svc = _make_service()
    user = _make_user()
    context = {}

    action = await svc._execute_tool(
        "search_and_open",
        {"query": "nonexistent email xyz"},
        user,
        context,
    )

    assert action is not None
    assert action.action == "show_message"


@pytest.mark.asyncio
async def test_execute_tool_filter_with_date_range():
    """T-009-02b: UIAction filter maps date_from and date_to."""
    svc = _make_service()
    user = _make_user()
    context = {}

    action = await svc._execute_tool(
        "filter_emails",
        {
            "folder": "inbox",
            "date_from": "2026-02-25T00:00:00",
            "date_to": "2026-03-07T00:00:00",
        },
        user,
        context,
    )

    assert action is not None
    assert action.action == "filter"
    assert action.params["date_from"] == "2026-02-25T00:00:00"
    assert action.params["date_to"] == "2026-03-07T00:00:00"
