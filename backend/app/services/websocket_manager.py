"""
WebSocket connection manager — broadcasts real-time events to connected clients.
"""

import json
import logging
from typing import Any

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class WebSocketManager:
    def __init__(self) -> None:
        # user_id -> list of active WebSocket connections
        self._connections: dict[str, list[WebSocket]] = {}

    async def connect(self, user_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        if user_id not in self._connections:
            self._connections[user_id] = []
        self._connections[user_id].append(websocket)
        logger.info(
            "WebSocket connected for user %s (total: %d)", user_id, len(self._connections[user_id])
        )

    def disconnect(self, user_id: str, websocket: WebSocket) -> None:
        if user_id in self._connections:
            try:
                self._connections[user_id].remove(websocket)
            except ValueError:
                pass
            if not self._connections[user_id]:
                del self._connections[user_id]
        logger.info("WebSocket disconnected for user %s", user_id)

    async def broadcast_to_user(self, user_id: str, data: dict[str, Any]) -> None:
        """Send a JSON message to all connections for a user."""
        connections = self._connections.get(user_id, [])
        dead: list[WebSocket] = []
        for ws in connections:
            try:
                await ws.send_text(json.dumps(data))
            except Exception as exc:
                logger.warning("Failed to send WebSocket message: %s", exc)
                dead.append(ws)
        for ws in dead:
            self.disconnect(user_id, ws)

    def get_connection_count(self, user_id: str) -> int:
        return len(self._connections.get(user_id, []))


# Singleton instance
_ws_manager = WebSocketManager()


def get_ws_manager() -> WebSocketManager:
    return _ws_manager
