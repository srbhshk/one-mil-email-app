"""
Shared test fixtures for the One Million Email App backend.

Strategy:
- Uses mongomock for an in-memory MongoDB (no real DB needed).
- Overrides the get_db dependency so all tests use the mock DB.
- Creates a real JWT access token for auth_headers (no real Google OAuth needed).
- Seeds test emails directly into the mock DB.
"""

# ── App imports (after env is set) ────────────────────────────────────────────
import os
from collections.abc import AsyncGenerator
from datetime import datetime, timedelta

# ── Patch mongomock BEFORE importing app modules ──────────────────────────────
import mongomock
import mongomock.mongo_client
import pytest
import pytest_asyncio
from bson import ObjectId
from httpx import ASGITransport, AsyncClient

os.environ.setdefault("APP_SECRET_KEY", "test-secret-key-32-chars-minimum!!")
os.environ.setdefault("MONGODB_URL", "mongodb://localhost:27017/test_db")
os.environ.setdefault("MONGODB_DB_NAME", "test_db")
os.environ.setdefault("GOOGLE_CLIENT_ID", "test-client-id")
os.environ.setdefault("GOOGLE_CLIENT_SECRET", "test-client-secret")
os.environ.setdefault("GOOGLE_REDIRECT_URI", "http://localhost:8000/api/v1/auth/callback")
os.environ.setdefault("ANTHROPIC_API_KEY", "sk-ant-test-key")
os.environ.setdefault("JWT_SECRET_KEY", "test-jwt-secret-key-32-chars-min!!")
os.environ.setdefault("JWT_ALGORITHM", "HS256")
os.environ.setdefault("ACCESS_TOKEN_EXPIRE_MINUTES", "15")
os.environ.setdefault("REFRESH_TOKEN_EXPIRE_DAYS", "7")

from app.config import get_settings
from app.main import create_app

# ── Test user fixture data ────────────────────────────────────────────────────

TEST_USER_ID = str(ObjectId())
TEST_USER = {
    "_id": ObjectId(TEST_USER_ID),
    "google_id": "google-test-123",
    "email": "testuser@example.com",
    "name": "Test User",
    "picture": None,
    "tokens": {
        "access_token": "fake-google-access-token",
        "refresh_token": "fake-google-refresh-token",
        "token_uri": "https://oauth2.googleapis.com/token",
        "scopes": [],
        "expiry": None,
    },
    "history_id": "12345",
    "watch_expiry": None,
    "created_at": datetime.utcnow(),
    "updated_at": datetime.utcnow(),
}

TEST_EMAIL_ID = str(ObjectId())
TEST_EMAIL_2_ID = str(ObjectId())


def _make_test_email(
    email_id: str,
    gmail_id: str,
    subject: str,
    sender_email: str,
    sender_name: str,
    is_read: bool = False,
    folder: str = "inbox",
    date_offset_days: int = 0,
) -> dict:
    return {
        "_id": ObjectId(email_id),
        "gmail_id": gmail_id,
        "thread_id": f"thread-{gmail_id}",
        "user_id": TEST_USER_ID,
        "folder": folder,
        "subject": subject,
        "sender": {"name": sender_name, "email": sender_email},
        "recipients": [{"name": "Test User", "email": "testuser@example.com"}],
        "cc": [],
        "bcc": [],
        "body_text": f"Body of {subject}",
        "body_html": f"<p>Body of {subject}</p>",
        "snippet": f"Snippet of {subject}",
        "is_read": is_read,
        "is_starred": False,
        "labels": ["INBOX"] if folder == "inbox" else ["SENT"],
        "attachments": [],
        "date": datetime.utcnow() - timedelta(days=date_offset_days),
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
    }


TEST_EMAILS = [
    _make_test_email(
        TEST_EMAIL_ID,
        "gmail-001",
        "Hello from Alice",
        "alice@example.com",
        "Alice",
        is_read=False,
        folder="inbox",
        date_offset_days=1,
    ),
    _make_test_email(
        TEST_EMAIL_2_ID,
        "gmail-002",
        "Project Update",
        "bob@example.com",
        "Bob",
        is_read=True,
        folder="inbox",
        date_offset_days=5,
    ),
    _make_test_email(
        str(ObjectId()),
        "gmail-003",
        "Sent: Meeting Tomorrow",
        "testuser@example.com",
        "Test User",
        is_read=True,
        folder="sent",
        date_offset_days=2,
    ),
]


# ── mongomock async wrapper ───────────────────────────────────────────────────


class MockAsyncIOMotorDatabase:
    """Wraps mongomock to provide an async-compatible interface."""

    def __init__(self, mock_db):
        self._db = mock_db
        self._collections: dict = {}

    def __getitem__(self, name: str):
        if name not in self._collections:
            self._collections[name] = MockAsyncCollection(self._db[name])
        return self._collections[name]

    def get_collection(self, name: str):
        return self[name]


class MockAsyncCollection:
    """Wraps a mongomock collection with async methods."""

    def __init__(self, collection):
        self._col = collection

    async def find_one(self, *args, **kwargs):
        sort = kwargs.pop("sort", None)
        if sort:
            # mongomock find_one doesn't support sort kwarg directly
            results = list(self._col.find(*args, **kwargs))
            if results:
                key, direction = sort[0]
                results.sort(key=lambda x: x.get(key, 0), reverse=(direction == -1))
                return results[0]
            return None
        return self._col.find_one(*args, **kwargs)

    async def find_one_and_update(self, *args, **kwargs):
        return self._col.find_one_and_update(*args, **kwargs)

    async def insert_one(self, *args, **kwargs):
        return self._col.insert_one(*args, **kwargs)

    async def update_one(self, *args, **kwargs):
        return self._col.update_one(*args, **kwargs)

    async def count_documents(self, *args, **kwargs):
        return self._col.count_documents(*args, **kwargs)

    async def create_index(self, *args, **kwargs):
        return None  # no-op for tests

    def find(self, *args, **kwargs):
        return MockAsyncCursor(self._col.find(*args, **kwargs))


class MockAsyncCursor:
    def __init__(self, cursor):
        self._cursor = cursor
        self._sorted = None
        self._skipped = 0
        self._limited = None

    def sort(self, key, direction):
        self._sorted = (key, direction)
        return self

    def skip(self, n):
        self._skipped = n
        return self

    def limit(self, n):
        self._limited = n
        return self

    async def to_list(self, length=None):
        results = list(self._cursor)
        if self._sorted:
            key, direction = self._sorted
            results.sort(
                key=lambda x: x.get(key, datetime.min),
                reverse=(direction == -1),
            )
        results = results[self._skipped :]
        if self._limited is not None:
            results = results[: self._limited]
        if length is not None:
            results = results[:length]
        return results


# ── Fixtures ──────────────────────────────────────────────────────────────────


@pytest.fixture(scope="function")
def mock_db():
    """Fresh in-memory MongoDB for each test."""
    client = mongomock.MongoClient()
    db = client["test_db"]
    # Seed data
    db["users"].insert_one(TEST_USER.copy())
    for email in TEST_EMAILS:
        db["emails"].insert_one(email.copy())
    return MockAsyncIOMotorDatabase(db)


@pytest.fixture(scope="function")
def app(mock_db):
    """FastAPI app with DB dependency overridden."""
    from app.database import get_db

    fastapi_app = create_app()
    fastapi_app.dependency_overrides[get_db] = lambda: mock_db
    return fastapi_app


@pytest_asyncio.fixture(scope="function")
async def test_client(app) -> AsyncGenerator[AsyncClient]:
    """Async HTTP client for API tests."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        yield client


@pytest.fixture(scope="function")
def auth_headers(app) -> dict[str, str]:
    """Valid JWT Bearer headers for the test user."""
    settings = get_settings()
    from datetime import datetime, timedelta

    from jose import jwt

    expire = datetime.utcnow() + timedelta(minutes=15)
    token = jwt.encode(
        {"sub": TEST_USER_ID, "exp": expire, "type": "access"},
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="function")
def expired_token_headers() -> dict[str, str]:
    """Expired JWT Bearer headers."""
    settings = get_settings()
    from datetime import datetime, timedelta

    from jose import jwt

    expire = datetime.utcnow() - timedelta(minutes=1)
    token = jwt.encode(
        {"sub": TEST_USER_ID, "exp": expire, "type": "access"},
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    return {"Authorization": f"Bearer {token}"}
