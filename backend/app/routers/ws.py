"""
WebSocket router — real-time push to frontend clients.
"""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect

from app.dependencies import get_auth_service, get_user_repo
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService
from app.services.websocket_manager import WebSocketManager, get_ws_manager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ws", tags=["websocket"])


@router.websocket("/mail/{token}")
async def websocket_endpoint(
    websocket: WebSocket,
    token: str,
    ws_manager: Annotated[WebSocketManager, Depends(get_ws_manager)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    user_repo: Annotated[UserRepository, Depends(get_user_repo)],
) -> None:
    """
    WebSocket endpoint for real-time mail updates.
    Client connects with their JWT access token in the URL path.
    """
    user_id = auth_service.verify_access_token(token)
    if not user_id:
        await websocket.close(code=4001, reason="Unauthorized")
        return

    user = await user_repo.find_by_id(user_id)
    if not user:
        await websocket.close(code=4001, reason="User not found")
        return

    await ws_manager.connect(user_id, websocket)
    try:
        # Send initial connection confirmation
        import json

        await websocket.send_text(json.dumps({"type": "connected", "user_id": user_id}))

        # Keep connection alive — listen for pings from client
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect(user_id, websocket)
    except Exception as exc:
        logger.error("WebSocket error for user %s: %s", user_id, exc)
        ws_manager.disconnect(user_id, websocket)
