from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional


class GoogleTokens(BaseModel):
    access_token: str
    refresh_token: Optional[str] = None
    token_uri: str = "https://oauth2.googleapis.com/token"
    scopes: list[str] = []
    expiry: Optional[datetime] = None


class User(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    google_id: str
    email: str
    name: str
    picture: Optional[str] = None
    tokens: GoogleTokens
    history_id: Optional[str] = None  # Gmail history ID for incremental sync
    watch_expiry: Optional[datetime] = None  # Gmail push notification expiry
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"populate_by_name": True}


class UserPublic(BaseModel):
    id: str
    email: str
    name: str
    picture: Optional[str] = None
