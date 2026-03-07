"""
FastAPI dependency injection — auth, DB, repositories, services.
"""
from typing import Annotated, Optional

from fastapi import Cookie, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.database import get_db
from app.models.user import User
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.email_repository import EmailRepository
from app.repositories.user_repository import UserRepository
from app.services.assistant_service import AssistantService
from app.services.auth_service import AuthService
from app.services.email_service import EmailService
from motor.motor_asyncio import AsyncIOMotorDatabase

bearer_scheme = HTTPBearer(auto_error=False)


# ── Repository dependencies ───────────────────────────────────────────────────

async def get_user_repo(
    db: Annotated[AsyncIOMotorDatabase, Depends(get_db)],
) -> UserRepository:
    return UserRepository(db)


async def get_email_repo(
    db: Annotated[AsyncIOMotorDatabase, Depends(get_db)],
) -> EmailRepository:
    return EmailRepository(db)


async def get_conv_repo(
    db: Annotated[AsyncIOMotorDatabase, Depends(get_db)],
) -> ConversationRepository:
    return ConversationRepository(db)


# ── Service dependencies ──────────────────────────────────────────────────────

async def get_auth_service(
    user_repo: Annotated[UserRepository, Depends(get_user_repo)],
) -> AuthService:
    return AuthService(user_repo)


async def get_email_service(
    email_repo: Annotated[EmailRepository, Depends(get_email_repo)],
    user_repo: Annotated[UserRepository, Depends(get_user_repo)],
) -> EmailService:
    return EmailService(email_repo, user_repo)


async def get_assistant_service(
    conv_repo: Annotated[ConversationRepository, Depends(get_conv_repo)],
    email_repo: Annotated[EmailRepository, Depends(get_email_repo)],
) -> AssistantService:
    return AssistantService(conv_repo, email_repo)


# ── Auth dependencies ─────────────────────────────────────────────────────────

async def get_current_user(
    credentials: Annotated[Optional[HTTPAuthorizationCredentials], Depends(bearer_scheme)],
    access_token: Annotated[Optional[str], Cookie()] = None,
    auth_service: AuthService = Depends(get_auth_service),
    user_repo: UserRepository = Depends(get_user_repo),
) -> User:
    token: Optional[str] = None

    if credentials:
        token = credentials.credentials
    elif access_token:
        token = access_token

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = auth_service.verify_access_token(token)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = await user_repo.find_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    return user
