"""
T-007-xx: Unit tests for auth_service.py JWT logic.
No DB calls — tests token creation and verification only.
"""

import os

os.environ.setdefault("APP_SECRET_KEY", "test-secret-key-32-chars-minimum!!")
os.environ.setdefault("MONGODB_URL", "mongodb://localhost:27017/test_db")
os.environ.setdefault("GOOGLE_CLIENT_ID", "test-client-id")
os.environ.setdefault("GOOGLE_CLIENT_SECRET", "test-client-secret")
os.environ.setdefault("ANTHROPIC_API_KEY", "sk-ant-test")
os.environ.setdefault("JWT_SECRET_KEY", "test-jwt-secret-key-32-chars-min!!")

from unittest.mock import MagicMock

from app.services.auth_service import AuthService


def _make_auth_service() -> AuthService:
    mock_repo = MagicMock()
    return AuthService(mock_repo)


def test_verify_access_token_returns_none_for_invalid():
    """T-007-01: verify_access_token returns None for invalid token."""
    svc = _make_auth_service()
    result = svc.verify_access_token("not-a-valid-token")
    assert result is None


def test_verify_access_token_returns_none_for_refresh_type():
    """T-007-02: verify_access_token returns None for refresh token type."""
    svc = _make_auth_service()
    refresh_token = svc._create_refresh_token("user-123")
    # Should reject refresh tokens when expecting access tokens
    result = svc.verify_access_token(refresh_token)
    assert result is None


def test_verify_refresh_token_returns_none_for_access_type():
    """T-007-03: verify_refresh_token returns None for access token type."""
    svc = _make_auth_service()
    access_token = svc._create_access_token("user-123")
    # Should reject access tokens when expecting refresh tokens
    result = svc.verify_refresh_token(access_token)
    assert result is None


def test_access_token_round_trip():
    """T-007-04: _create_access_token / verify_access_token round-trip succeeds."""
    svc = _make_auth_service()
    user_id = "user-abc-123"
    token = svc._create_access_token(user_id)
    assert isinstance(token, str)
    assert len(token) > 0
    result = svc.verify_access_token(token)
    assert result == user_id


def test_refresh_token_round_trip():
    """T-007-04b: _create_refresh_token / verify_refresh_token round-trip succeeds."""
    svc = _make_auth_service()
    user_id = "user-xyz-456"
    token = svc._create_refresh_token(user_id)
    result = svc.verify_refresh_token(token)
    assert result == user_id


def test_verify_access_token_returns_none_for_empty_string():
    """T-007-01b: verify_access_token returns None for empty string."""
    svc = _make_auth_service()
    result = svc.verify_access_token("")
    assert result is None


def test_verify_access_token_returns_none_for_tampered_token():
    """T-007-01c: verify_access_token returns None for tampered token."""
    svc = _make_auth_service()
    token = svc._create_access_token("user-123")
    # Tamper with the signature
    tampered = token[:-5] + "XXXXX"
    result = svc.verify_access_token(tampered)
    assert result is None
