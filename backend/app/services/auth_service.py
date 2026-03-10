"""
Auth service — handles Google OAuth flow and JWT token management.
No DB calls here; delegates to UserRepository.
"""

import hashlib
import logging
from datetime import UTC, datetime, timedelta

import jwt as pyjwt
from google_auth_oauthlib.flow import Flow

from app.config import get_settings
from app.models.user import GoogleTokens, User
from app.repositories.user_repository import UserRepository
from app.services.gmail_client import GMAIL_SCOPES, GmailClient

logger = logging.getLogger(__name__)


def _build_flow() -> Flow:
    settings = get_settings()
    return Flow.from_client_config(
        client_config={
            "web": {
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [settings.google_redirect_uri],
            }
        },
        scopes=GMAIL_SCOPES,
        redirect_uri=settings.google_redirect_uri,
    )


class AuthService:
    def __init__(self, user_repo: UserRepository) -> None:
        self._user_repo = user_repo

    def get_authorization_url(self) -> tuple[str, str]:
        """Returns (auth_url, state)."""
        flow = _build_flow()
        flow.oauth2session.params["access_type"] = "offline"
        flow.oauth2session.params["prompt"] = "consent"
        auth_url, state = flow.authorization_url(
            access_type="offline",
            prompt="consent",
            include_granted_scopes="true",
        )
        return auth_url, state

    async def handle_callback(self, code: str) -> tuple[User, str, str]:
        """
        Exchange auth code for tokens, upsert user, return (user, access_token, refresh_token).
        """
        flow = _build_flow()
        flow.fetch_token(code=code)

        creds = flow.credentials
        tokens = GoogleTokens(
            access_token=creds.token,
            refresh_token=creds.refresh_token,
            token_uri=creds.token_uri,
            scopes=list(creds.scopes or GMAIL_SCOPES),
            expiry=creds.expiry,
        )

        # Fetch user profile from Gmail
        gmail = GmailClient(tokens)
        profile = gmail.get_profile()
        google_email = profile.get("emailAddress", "")

        # Fetch user info from Google
        import httpx

        async with httpx.AsyncClient() as client:
            resp = await client.get(
                "https://www.googleapis.com/oauth2/v2/userinfo",
                headers={"Authorization": f"Bearer {creds.token}"},
            )
            user_info = resp.json()

        user = User(
            google_id=user_info.get("id", google_email),
            email=google_email,
            name=user_info.get("name", google_email),
            picture=user_info.get("picture"),
            tokens=tokens,
        )
        saved_user = await self._user_repo.upsert(user)

        access_token = self._create_access_token(saved_user.id)
        refresh_token = self._create_refresh_token(saved_user.id)

        # G-008: Store hash of refresh token so we can invalidate it on logout
        token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
        await self._user_repo.update_refresh_token_hash(saved_user.id, token_hash)

        return saved_user, access_token, refresh_token

    def _create_access_token(self, user_id: str) -> str:
        settings = get_settings()
        expire = datetime.now(UTC) + timedelta(minutes=settings.access_token_expire_minutes)
        payload = {"sub": user_id, "exp": expire, "type": "access"}
        return pyjwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)

    def _create_refresh_token(self, user_id: str) -> str:
        settings = get_settings()
        expire = datetime.now(UTC) + timedelta(days=settings.refresh_token_expire_days)
        payload = {"sub": user_id, "exp": expire, "type": "refresh"}
        return pyjwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)

    def verify_access_token(self, token: str) -> str | None:
        """Returns user_id if valid, None otherwise."""
        settings = get_settings()
        try:
            payload = pyjwt.decode(
                token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm]
            )
            if payload.get("type") != "access":
                return None
            return payload.get("sub")
        except pyjwt.exceptions.PyJWTError:
            return None

    def verify_refresh_token(self, token: str) -> str | None:
        """Returns user_id if valid refresh token."""
        settings = get_settings()
        try:
            payload = pyjwt.decode(
                token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm]
            )
            if payload.get("type") != "refresh":
                return None
            return payload.get("sub")
        except pyjwt.exceptions.PyJWTError:
            return None

    async def refresh_access_token(self, refresh_token: str) -> str | None:
        """Returns new access token if refresh token is valid and not invalidated."""
        user_id = self.verify_refresh_token(refresh_token)
        if not user_id:
            return None
        user = await self._user_repo.find_by_id(user_id)
        if not user:
            return None
        # G-008: Verify the token hash matches what we stored at login
        if user.refresh_token_hash is not None:
            incoming_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
            if incoming_hash != user.refresh_token_hash:
                logger.warning(
                    "Refresh token hash mismatch for user %s — possible token theft", user_id
                )
                return None
        new_access_token = self._create_access_token(user_id)
        return new_access_token

    async def invalidate_refresh_token(self, user_id: str) -> None:
        """Clear the stored refresh token hash, invalidating any outstanding refresh tokens (G-008)."""
        await self._user_repo.update_refresh_token_hash(user_id, None)
