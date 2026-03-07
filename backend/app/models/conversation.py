from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, Any


class ConversationMessage(BaseModel):
    role: str  # "user" | "assistant"
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class UIAction(BaseModel):
    """Represents a UI action the AI assistant wants to perform."""
    action: str  # e.g. "navigate", "compose", "filter", "open_email"
    params: dict[str, Any] = {}


class Conversation(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    messages: list[ConversationMessage] = []
    context: dict[str, Any] = {}  # current UI context (open email, current view, etc.)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"populate_by_name": True}


class AssistantRequest(BaseModel):
    message: str
    context: dict[str, Any] = {}  # UI context from frontend


class AssistantResponse(BaseModel):
    message: str
    ui_actions: list[UIAction] = []
    token_usage: dict[str, int] = {}
