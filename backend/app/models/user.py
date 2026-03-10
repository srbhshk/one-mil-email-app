from datetime import datetime

from pydantic import BaseModel, Field


class GoogleTokens(BaseModel):
    access_token: str
    refresh_token: str | None = None
    token_uri: str = "https://oauth2.googleapis.com/token"
    scopes: list[str] = []
    expiry: datetime | None = None


class User(BaseModel):
    id: str | None = Field(default=None, alias="_id")
    google_id: str
    email: str
    name: str
    picture: str | None = None
    tokens: GoogleTokens
    history_id: str | None = None  # Gmail history ID for incremental sync
    watch_expiry: datetime | None = None  # Gmail push notification expiry
    refresh_token_hash: str | None = None  # SHA-256 hash of current refresh token (G-008)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"populate_by_name": True}


class UserPublic(BaseModel):
    id: str
    email: str
    name: str
    picture: str | None = None
