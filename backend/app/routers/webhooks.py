"""
Webhooks router — Gmail Pub/Sub push notifications for real-time email sync.
"""

import base64
import json
import logging
from typing import Annotated, Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.config import get_settings
from app.database import get_db
from app.repositories.email_repository import EmailRepository
from app.repositories.user_repository import UserRepository
from app.services.email_service import EmailService
from app.services.websocket_manager import WebSocketManager, get_ws_manager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


async def _process_push_notification(
    user_id: str,
    history_id: str,
    db: AsyncIOMotorDatabase,
    ws_manager: WebSocketManager,
) -> None:
    """Background task: incremental sync triggered by Gmail push."""
    try:
        user_repo = UserRepository(db)
        email_repo = EmailRepository(db)
        email_service = EmailService(email_repo, user_repo)

        user = await user_repo.find_by_id(user_id)
        if not user:
            logger.warning("Push notification for unknown user %s", user_id)
            return

        synced = await email_service.incremental_sync(user)
        logger.info("Incremental sync for user %s: %d new emails", user_id, synced)

        if synced > 0:
            # Notify connected WebSocket clients
            await ws_manager.broadcast_to_user(
                user_id,
                {"type": "new_emails", "count": synced},
            )
    except Exception as exc:
        logger.error("Push notification processing failed: %s", exc)


@router.post("/gmail/push")
async def gmail_push(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Annotated[AsyncIOMotorDatabase, Depends(get_db)],
    ws_manager: Annotated[WebSocketManager, Depends(get_ws_manager)],
    token: str = Query(default=""),
) -> dict:
    """
    Receive Gmail Pub/Sub push notifications.
    Google sends a POST with a base64-encoded message containing emailAddress and historyId.
    The push subscription URL must include ?token=<PUBSUB_WEBHOOK_SECRET> for authentication.
    """
    # G-004: Verify the shared secret token in the query parameter.
    # The Pub/Sub subscription push URL must be configured as:
    #   https://<host>/api/v1/webhooks/gmail/push?token=<PUBSUB_WEBHOOK_SECRET>
    settings = get_settings()
    if settings.pubsub_webhook_secret:
        if not token or token != settings.pubsub_webhook_secret:
            logger.warning("Webhook request with invalid or missing token")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid webhook token",
            )

    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON")

    # Pub/Sub message format
    message = body.get("message", {})
    data_b64 = message.get("data", "")

    if not data_b64:
        return {"status": "ok"}

    try:
        data_bytes = base64.b64decode(data_b64)
        data: dict[str, Any] = json.loads(data_bytes)
    except Exception as exc:
        logger.error("Failed to decode Pub/Sub message: %s", exc)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid message data")

    email_address = data.get("emailAddress", "")
    history_id = str(data.get("historyId", ""))

    if not email_address:
        return {"status": "ok"}

    # Look up user by email
    user_repo = UserRepository(db)
    user_doc = await user_repo.collection.find_one({"email": email_address})
    if not user_doc:
        logger.warning("Push notification for unregistered email: %s", email_address)
        return {"status": "ok"}

    user_id = str(user_doc["_id"])
    background_tasks.add_task(_process_push_notification, user_id, history_id, db, ws_manager)

    return {"status": "ok"}
