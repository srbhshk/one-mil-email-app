"""
T-004-xx: Assistant endpoint tests.
The Anthropic API is mocked — we test the HTTP contract, not Claude's responses.
"""

from unittest.mock import MagicMock, patch

import pytest


@pytest.mark.asyncio
async def test_chat_returns_401_without_token(test_client):
    """T-004-01: POST /api/v1/assistant/chat returns 401 without token."""
    response = await test_client.post(
        "/api/v1/assistant/chat",
        json={"message": "Hello", "context": {}},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_chat_returns_422_missing_message(test_client, auth_headers):
    """T-004-02: POST /api/v1/assistant/chat returns 422 with missing message."""
    response = await test_client.post(
        "/api/v1/assistant/chat",
        json={"context": {}},  # missing message
        headers=auth_headers,
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_chat_returns_response_structure(test_client, auth_headers):
    """T-004-03: POST /api/v1/assistant/chat returns message + ui_actions structure."""
    # Mock the Anthropic client to avoid real API calls
    mock_text_block = MagicMock()
    mock_text_block.type = "text"
    mock_text_block.text = "I'll help you with that!"

    mock_response = MagicMock()
    mock_response.content = [mock_text_block]
    mock_response.usage = MagicMock(input_tokens=10, output_tokens=20)

    with patch("app.services.assistant_service.anthropic.Anthropic") as mock_anthropic_cls:
        mock_client = MagicMock()
        mock_client.messages.create.return_value = mock_response
        mock_anthropic_cls.return_value = mock_client

        response = await test_client.post(
            "/api/v1/assistant/chat",
            json={
                "message": "Show me my inbox",
                "context": {"current_view": "inbox"},
            },
            headers=auth_headers,
        )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    data = body["data"]
    assert "message" in data
    assert "ui_actions" in data
    assert isinstance(data["ui_actions"], list)
    assert "token_usage" in data
    assert isinstance(data["message"], str)
    assert len(data["message"]) > 0


@pytest.mark.asyncio
async def test_chat_with_tool_use_returns_ui_action(test_client, auth_headers):
    """T-004-03b: Chat with tool use returns correct ui_action for compose."""
    # Simulate Claude returning a tool_use block for compose_email
    mock_tool_block = MagicMock()
    mock_tool_block.type = "tool_use"
    mock_tool_block.id = "tool-123"
    mock_tool_block.name = "compose_email"
    mock_tool_block.input = {
        "to": ["john@example.com"],
        "subject": "Meeting Tomorrow",
        "body": "Let's meet at 3pm",
        "auto_send": False,
    }

    mock_text_block = MagicMock()
    mock_text_block.type = "text"
    mock_text_block.text = "Opening compose view..."

    mock_response = MagicMock()
    mock_response.content = [mock_tool_block]
    mock_response.usage = MagicMock(input_tokens=50, output_tokens=30)

    mock_followup = MagicMock()
    mock_followup.content = [mock_text_block]
    mock_followup.usage = MagicMock(input_tokens=60, output_tokens=15)

    with patch("app.services.assistant_service.anthropic.Anthropic") as mock_anthropic_cls:
        mock_client = MagicMock()
        mock_client.messages.create.side_effect = [mock_response, mock_followup]
        mock_anthropic_cls.return_value = mock_client

        response = await test_client.post(
            "/api/v1/assistant/chat",
            json={
                "message": "Send an email to john@example.com with subject 'Meeting Tomorrow' and body 'Let's meet at 3pm'",
                "context": {"current_view": "inbox"},
            },
            headers=auth_headers,
        )

    assert response.status_code == 200
    body = response.json()
    data = body["data"]
    assert len(data["ui_actions"]) == 1
    action = data["ui_actions"][0]
    assert action["action"] == "compose"
    assert "john@example.com" in action["params"]["to"]
    assert action["params"]["subject"] == "Meeting Tomorrow"
