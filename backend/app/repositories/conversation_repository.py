from motor.motor_asyncio import AsyncIOMotorDatabase
from app.models.conversation import Conversation, ConversationMessage
from datetime import datetime
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class ConversationRepository:
    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self.collection = db["conversations"]

    async def ensure_indexes(self) -> None:
        await self.collection.create_index("user_id")
        await self.collection.create_index("updated_at")

    async def find_or_create(self, user_id: str) -> Conversation:
        """Get the active conversation for a user, or create one."""
        doc = await self.collection.find_one(
            {"user_id": user_id}, sort=[("updated_at", -1)]
        )
        if doc:
            doc["_id"] = str(doc["_id"])
            return Conversation(**doc)
        # Create new conversation
        conv = Conversation(user_id=user_id)
        data = conv.model_dump(exclude={"id"})
        result = await self.collection.insert_one(data)
        conv.id = str(result.inserted_id)
        return conv

    async def append_message(
        self, conversation_id: str, message: ConversationMessage
    ) -> None:
        from bson import ObjectId
        await self.collection.update_one(
            {"_id": ObjectId(conversation_id)},
            {
                "$push": {"messages": message.model_dump()},
                "$set": {"updated_at": datetime.utcnow()},
            },
        )

    async def update_context(
        self, conversation_id: str, context: dict
    ) -> None:
        from bson import ObjectId
        await self.collection.update_one(
            {"_id": ObjectId(conversation_id)},
            {
                "$set": {
                    "context": context,
                    "updated_at": datetime.utcnow(),
                }
            },
        )

    async def get_recent_messages(
        self, conversation_id: str, limit: int = 20
    ) -> list[ConversationMessage]:
        from bson import ObjectId
        doc = await self.collection.find_one({"_id": ObjectId(conversation_id)})
        if not doc:
            return []
        messages = doc.get("messages", [])
        # Return last `limit` messages
        return [ConversationMessage(**m) for m in messages[-limit:]]
