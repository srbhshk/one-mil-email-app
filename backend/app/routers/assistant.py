"""
Assistant router — AI chat endpoint with UI action responses.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.dependencies import get_assistant_service, get_current_user
from app.models.conversation import AssistantRequest
from app.models.user import User
from app.services.assistant_service import AssistantService

router = APIRouter(prefix="/assistant", tags=["assistant"])
limiter = Limiter(key_func=get_remote_address)


@router.post("/chat")
@limiter.limit("20/minute")
async def chat(
    request: Request,
    body: AssistantRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    assistant_service: Annotated[AssistantService, Depends(get_assistant_service)],
) -> dict:
    """
    Send a message to the AI assistant.
    Returns a text response plus a list of UI actions to execute on the frontend.
    """
    response = await assistant_service.chat(current_user, body)
    return {
        "data": {
            "message": response.message,
            "ui_actions": [a.model_dump() for a in response.ui_actions],
            "token_usage": response.token_usage,
        },
        "status": "ok",
    }
