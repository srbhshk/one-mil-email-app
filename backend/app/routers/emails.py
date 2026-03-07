"""
Emails router — list, get, send, sync endpoints.
"""
from typing import Annotated, Optional
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.dependencies import get_current_user, get_email_service
from app.models.email import (
    ComposeEmailRequest,
    EmailFilterParams,
    EmailFolder,
)
from app.models.user import User
from app.services.email_service import EmailService

router = APIRouter(prefix="/emails", tags=["emails"])


@router.get("")
async def list_emails(
    current_user: Annotated[User, Depends(get_current_user)],
    email_service: Annotated[EmailService, Depends(get_email_service)],
    folder: EmailFolder = Query(EmailFolder.INBOX),
    sender: Optional[str] = Query(None),
    keyword: Optional[str] = Query(None),
    is_read: Optional[bool] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> dict:
    """List emails with optional filters."""
    filters = EmailFilterParams(
        folder=folder,
        sender=sender,
        keyword=keyword,
        is_read=is_read,
        date_from=date_from,
        date_to=date_to,
        page=page,
        page_size=page_size,
    )
    items, total = await email_service.list_emails(current_user, filters)
    return {
        "data": {
            "emails": [e.model_dump() for e in items],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size,
        },
        "status": "ok",
    }


@router.get("/search")
async def search_emails(
    current_user: Annotated[User, Depends(get_current_user)],
    email_service: Annotated[EmailService, Depends(get_email_service)],
    q: str = Query(..., min_length=1),
    limit: int = Query(20, ge=1, le=100),
) -> dict:
    """Full-text search across emails."""
    results = await email_service.search_emails(current_user, q, limit)
    return {
        "data": {"emails": [e.model_dump() for e in results], "total": len(results)},
        "status": "ok",
    }


@router.get("/{email_id}")
async def get_email(
    email_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    email_service: Annotated[EmailService, Depends(get_email_service)],
) -> dict:
    """Get a single email by ID (marks as read)."""
    email = await email_service.get_email(current_user, email_id)
    if not email:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Email not found",
        )
    return {"data": email.model_dump(), "status": "ok"}


@router.post("/send")
async def send_email(
    request: ComposeEmailRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    email_service: Annotated[EmailService, Depends(get_email_service)],
) -> dict:
    """Send an email."""
    try:
        sent = await email_service.send_email(current_user, request)
        return {"data": sent.model_dump(), "status": "ok"}
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send email: {exc}",
        ) from exc


@router.post("/sync")
async def sync_emails(
    current_user: Annotated[User, Depends(get_current_user)],
    email_service: Annotated[EmailService, Depends(get_email_service)],
    full: bool = Query(False),
) -> dict:
    """Trigger email sync. Use full=true for initial sync."""
    if full:
        count = await email_service.initial_sync(current_user)
    else:
        count = await email_service.incremental_sync(current_user)
    return {"data": {"synced": count}, "status": "ok"}


@router.post("/watch")
async def setup_watch(
    current_user: Annotated[User, Depends(get_current_user)],
    email_service: Annotated[EmailService, Depends(get_email_service)],
) -> dict:
    """Set up Gmail push notifications for real-time sync."""
    await email_service.setup_push_notifications(current_user)
    return {"data": {"message": "Push notifications configured"}, "status": "ok"}
