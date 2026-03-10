"""
T-006-xx: Unit tests for gmail_client.py pure functions.
No network calls — tests parsing logic only.
"""

import base64
import os

os.environ.setdefault("APP_SECRET_KEY", "test-secret-key-32-chars-minimum!!")
os.environ.setdefault("MONGODB_URL", "mongodb://localhost:27017/test_db")
os.environ.setdefault("GOOGLE_CLIENT_ID", "test-client-id")
os.environ.setdefault("GOOGLE_CLIENT_SECRET", "test-client-secret")
os.environ.setdefault("ANTHROPIC_API_KEY", "sk-ant-test")
os.environ.setdefault("JWT_SECRET_KEY", "test-jwt-secret-key-32-chars-min!!")

from app.models.email import EmailFolder
from app.services.gmail_client import (
    _extract_body,
    _get_header,
    _label_to_folder,
    _parse_email_address,
    parse_gmail_message,
)


def test_parse_email_address_name_and_email():
    """T-006-01: _parse_email_address parses 'Name <email>' format."""
    result = _parse_email_address("Alice Smith <alice@example.com>")
    assert result.name == "Alice Smith"
    assert result.email == "alice@example.com"


def test_parse_email_address_bare_email():
    """T-006-02: _parse_email_address parses bare email format."""
    result = _parse_email_address("alice@example.com")
    assert result.name is None
    assert result.email == "alice@example.com"


def test_parse_email_address_empty_name():
    """T-006-01b: _parse_email_address handles empty name in angle brackets."""
    result = _parse_email_address("<alice@example.com>")
    assert result.email == "alice@example.com"


def test_label_to_folder_sent():
    """T-006-03: _label_to_folder maps SENT label correctly."""
    result = _label_to_folder(["SENT", "UNREAD"])
    assert result == EmailFolder.SENT


def test_label_to_folder_inbox_default():
    """T-006-04: _label_to_folder maps INBOX as default."""
    result = _label_to_folder(["INBOX", "UNREAD"])
    assert result == EmailFolder.INBOX


def test_label_to_folder_draft():
    """T-006-04b: _label_to_folder maps DRAFT correctly."""
    result = _label_to_folder(["DRAFT"])
    assert result == EmailFolder.DRAFT


def test_label_to_folder_trash():
    """T-006-04c: _label_to_folder maps TRASH correctly."""
    result = _label_to_folder(["TRASH"])
    assert result == EmailFolder.TRASH


def test_label_to_folder_empty_defaults_to_inbox():
    """T-006-04d: _label_to_folder with no known labels defaults to INBOX."""
    result = _label_to_folder([])
    assert result == EmailFolder.INBOX


def _b64(text: str) -> str:
    return base64.urlsafe_b64encode(text.encode()).decode()


def test_extract_body_plain_text():
    """T-006-05: _extract_body extracts text/plain body."""
    payload = {
        "mimeType": "text/plain",
        "body": {"data": _b64("Hello, world!")},
    }
    text, html = _extract_body(payload)
    assert "Hello, world!" in text
    assert html == ""


def test_extract_body_html():
    """T-006-05b: _extract_body extracts text/html body."""
    payload = {
        "mimeType": "text/html",
        "body": {"data": _b64("<p>Hello</p>")},
    }
    text, html = _extract_body(payload)
    assert text == ""
    assert "<p>Hello</p>" in html


def test_extract_body_multipart():
    """T-006-06: _extract_body extracts text/html body from multipart."""
    payload = {
        "mimeType": "multipart/alternative",
        "parts": [
            {
                "mimeType": "text/plain",
                "body": {"data": _b64("Plain text")},
            },
            {
                "mimeType": "text/html",
                "body": {"data": _b64("<p>HTML content</p>")},
            },
        ],
    }
    text, html = _extract_body(payload)
    assert "Plain text" in text
    assert "<p>HTML content</p>" in html


def test_get_header_case_insensitive():
    """T-006-06b: _get_header is case-insensitive."""
    headers = [
        {"name": "Subject", "value": "Test Subject"},
        {"name": "From", "value": "alice@example.com"},
    ]
    assert _get_header(headers, "subject") == "Test Subject"
    assert _get_header(headers, "SUBJECT") == "Test Subject"
    assert _get_header(headers, "from") == "alice@example.com"
    assert _get_header(headers, "missing") == ""


def test_parse_gmail_message_builds_email_model():
    """T-006-07: parse_gmail_message builds correct Email model."""
    msg = {
        "id": "gmail-test-001",
        "threadId": "thread-001",
        "labelIds": ["INBOX", "UNREAD"],
        "snippet": "Test snippet",
        "payload": {
            "mimeType": "text/plain",
            "headers": [
                {"name": "Subject", "value": "Test Email"},
                {"name": "From", "value": "Alice <alice@example.com>"},
                {"name": "To", "value": "Bob <bob@example.com>"},
                {"name": "Date", "value": "Mon, 07 Mar 2026 10:00:00 +0000"},
            ],
            "body": {"data": _b64("Hello Bob!")},
        },
    }
    email = parse_gmail_message(msg, "user-123")
    assert email.gmail_id == "gmail-test-001"
    assert email.thread_id == "thread-001"
    assert email.user_id == "user-123"
    assert email.subject == "Test Email"
    assert email.sender.name == "Alice"
    assert email.sender.email == "alice@example.com"
    assert email.folder == EmailFolder.INBOX
    assert email.is_read is False  # UNREAD label present
    assert "Hello Bob!" in email.body_text
    assert email.snippet == "Test snippet"


def test_parse_gmail_message_sent_folder():
    """T-006-07b: parse_gmail_message maps SENT label to sent folder."""
    msg = {
        "id": "gmail-sent-001",
        "threadId": "thread-sent-001",
        "labelIds": ["SENT"],
        "snippet": "Sent snippet",
        "payload": {
            "mimeType": "text/plain",
            "headers": [
                {"name": "Subject", "value": "Sent Email"},
                {"name": "From", "value": "me@example.com"},
                {"name": "To", "value": "them@example.com"},
                {"name": "Date", "value": "Mon, 07 Mar 2026 10:00:00 +0000"},
            ],
            "body": {"data": _b64("Sent body")},
        },
    }
    email = parse_gmail_message(msg, "user-123")
    assert email.folder == EmailFolder.SENT
    assert email.is_read is True  # no UNREAD label
