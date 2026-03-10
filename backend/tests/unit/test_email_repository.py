"""
T-008-xx: Unit tests for EmailRepository filter logic.
Uses mongomock for an in-memory DB.
"""

import os
import sys

os.environ.setdefault("APP_SECRET_KEY", "test-secret-key-32-chars-minimum!!")
os.environ.setdefault("MONGODB_URL", "mongodb://localhost:27017/test_db")
os.environ.setdefault("GOOGLE_CLIENT_ID", "test-client-id")
os.environ.setdefault("GOOGLE_CLIENT_SECRET", "test-client-secret")
os.environ.setdefault("ANTHROPIC_API_KEY", "sk-ant-test")
os.environ.setdefault("JWT_SECRET_KEY", "test-jwt-secret-key-32-chars-min!!")

# sys.path manipulation must happen before importing conftest/app modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from datetime import datetime, timedelta  # noqa: E402

import mongomock  # noqa: E402
import pytest  # noqa: E402
from bson import ObjectId  # noqa: E402
from conftest import MockAsyncIOMotorDatabase  # noqa: E402

from app.models.email import EmailFilterParams, EmailFolder  # noqa: E402
from app.repositories.email_repository import EmailRepository  # noqa: E402


def _make_mock_db_with_emails():
    """Create a fresh mongomock DB with test emails."""
    client = mongomock.MongoClient()
    db = client["test_db"]
    user_id = str(ObjectId())

    emails = [
        {
            "_id": ObjectId(),
            "gmail_id": "g001",
            "thread_id": "t001",
            "user_id": user_id,
            "folder": "inbox",
            "subject": "Hello from Alice",
            "sender": {"name": "Alice", "email": "alice@example.com"},
            "recipients": [],
            "cc": [],
            "bcc": [],
            "body_text": "Hello body",
            "body_html": "",
            "snippet": "Hello snippet",
            "is_read": False,
            "is_starred": False,
            "labels": ["INBOX", "UNREAD"],
            "attachments": [],
            "date": datetime.utcnow() - timedelta(days=1),
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
        },
        {
            "_id": ObjectId(),
            "gmail_id": "g002",
            "thread_id": "t002",
            "user_id": user_id,
            "folder": "inbox",
            "subject": "Project Update",
            "sender": {"name": "Bob", "email": "bob@example.com"},
            "recipients": [],
            "cc": [],
            "bcc": [],
            "body_text": "Project body",
            "body_html": "",
            "snippet": "Project snippet",
            "is_read": True,
            "is_starred": False,
            "labels": ["INBOX"],
            "attachments": [],
            "date": datetime.utcnow() - timedelta(days=10),
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
        },
        {
            "_id": ObjectId(),
            "gmail_id": "g003",
            "thread_id": "t003",
            "user_id": user_id,
            "folder": "sent",
            "subject": "Sent Email",
            "sender": {"name": "Me", "email": "me@example.com"},
            "recipients": [],
            "cc": [],
            "bcc": [],
            "body_text": "Sent body",
            "body_html": "",
            "snippet": "Sent snippet",
            "is_read": True,
            "is_starred": False,
            "labels": ["SENT"],
            "attachments": [],
            "date": datetime.utcnow() - timedelta(days=2),
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
        },
    ]
    db["emails"].insert_many(emails)
    return db, user_id


@pytest.mark.asyncio
async def test_list_emails_filter_by_is_read_false():
    """T-008-01: list_emails filters by is_read=False correctly."""
    db, user_id = _make_mock_db_with_emails()
    mock_db = MockAsyncIOMotorDatabase(db)
    repo = EmailRepository(mock_db)

    filters = EmailFilterParams(folder=EmailFolder.INBOX, is_read=False)
    items, total = await repo.list_emails(user_id, filters)

    assert total == 1
    assert all(not e.is_read for e in items)
    assert items[0].sender.email == "alice@example.com"


@pytest.mark.asyncio
async def test_list_emails_filter_by_is_read_true():
    """T-008-01b: list_emails filters by is_read=True correctly."""
    db, user_id = _make_mock_db_with_emails()
    mock_db = MockAsyncIOMotorDatabase(db)
    repo = EmailRepository(mock_db)

    filters = EmailFilterParams(folder=EmailFolder.INBOX, is_read=True)
    items, total = await repo.list_emails(user_id, filters)

    assert total == 1
    assert all(e.is_read for e in items)
    assert items[0].sender.email == "bob@example.com"


@pytest.mark.asyncio
async def test_list_emails_filter_by_sender_regex():
    """T-008-02: list_emails filters by sender regex."""
    db, user_id = _make_mock_db_with_emails()
    mock_db = MockAsyncIOMotorDatabase(db)
    repo = EmailRepository(mock_db)

    filters = EmailFilterParams(folder=EmailFolder.INBOX, sender="alice")
    items, total = await repo.list_emails(user_id, filters)

    assert total == 1
    assert items[0].sender.email == "alice@example.com"


@pytest.mark.asyncio
async def test_list_emails_filter_by_keyword_in_subject():
    """T-008-03: list_emails filters by keyword in subject."""
    db, user_id = _make_mock_db_with_emails()
    mock_db = MockAsyncIOMotorDatabase(db)
    repo = EmailRepository(mock_db)

    filters = EmailFilterParams(folder=EmailFolder.INBOX, keyword="Project")
    items, total = await repo.list_emails(user_id, filters)

    assert total == 1
    assert "Project" in items[0].subject


@pytest.mark.asyncio
async def test_list_emails_filter_by_date_range():
    """T-008-04: list_emails filters by date range."""
    db, user_id = _make_mock_db_with_emails()
    mock_db = MockAsyncIOMotorDatabase(db)
    repo = EmailRepository(mock_db)

    # Only include emails from last 3 days (alice is 1 day ago, bob is 10 days ago)
    date_from = datetime.utcnow() - timedelta(days=3)
    date_to = datetime.utcnow()
    filters = EmailFilterParams(
        folder=EmailFolder.INBOX,
        date_from=date_from,
        date_to=date_to,
    )
    items, total = await repo.list_emails(user_id, filters)

    assert total == 1
    assert items[0].sender.email == "alice@example.com"


@pytest.mark.asyncio
async def test_search_returns_results_matching_query():
    """T-008-05: search returns results matching query."""
    db, user_id = _make_mock_db_with_emails()
    mock_db = MockAsyncIOMotorDatabase(db)
    repo = EmailRepository(mock_db)

    results = await repo.search(user_id, "Alice", limit=10)

    assert len(results) >= 1
    assert any("alice" in r.sender.email for r in results)


@pytest.mark.asyncio
async def test_search_returns_empty_for_no_match():
    """T-008-05b: search returns empty list for no match."""
    db, user_id = _make_mock_db_with_emails()
    mock_db = MockAsyncIOMotorDatabase(db)
    repo = EmailRepository(mock_db)

    results = await repo.search(user_id, "xyznonexistent123", limit=10)

    assert results == []


@pytest.mark.asyncio
async def test_list_emails_returns_all_inbox_without_filters():
    """T-008-01c: list_emails returns all inbox emails without filters."""
    db, user_id = _make_mock_db_with_emails()
    mock_db = MockAsyncIOMotorDatabase(db)
    repo = EmailRepository(mock_db)

    filters = EmailFilterParams(folder=EmailFolder.INBOX)
    items, total = await repo.list_emails(user_id, filters)

    assert total == 2
    assert len(items) == 2


@pytest.mark.asyncio
async def test_list_emails_sent_folder():
    """T-008-01d: list_emails returns sent folder emails."""
    db, user_id = _make_mock_db_with_emails()
    mock_db = MockAsyncIOMotorDatabase(db)
    repo = EmailRepository(mock_db)

    filters = EmailFilterParams(folder=EmailFolder.SENT)
    items, total = await repo.list_emails(user_id, filters)

    assert total == 1
    assert items[0].folder == EmailFolder.SENT
