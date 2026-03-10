import logging
from datetime import datetime

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.user import GoogleTokens, User

logger = logging.getLogger(__name__)


class UserRepository:
    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self.collection = db["users"]

    async def ensure_indexes(self) -> None:
        await self.collection.create_index("google_id", unique=True)
        await self.collection.create_index("email", unique=True)

    async def find_by_google_id(self, google_id: str) -> User | None:
        doc = await self.collection.find_one({"google_id": google_id})
        if doc:
            doc["_id"] = str(doc["_id"])
            return User(**doc)
        return None

    async def find_by_id(self, user_id: str) -> User | None:
        from bson import ObjectId

        try:
            doc = await self.collection.find_one({"_id": ObjectId(user_id)})
        except Exception:
            return None
        if doc:
            doc["_id"] = str(doc["_id"])
            return User(**doc)
        return None

    async def upsert(self, user: User) -> User:
        now = datetime.utcnow()
        data = user.model_dump(exclude={"id"})
        data["updated_at"] = now
        result = await self.collection.find_one_and_update(
            {"google_id": user.google_id},
            {"$set": data, "$setOnInsert": {"created_at": now}},
            upsert=True,
            return_document=True,
        )
        result["_id"] = str(result["_id"])
        return User(**result)

    async def update_tokens(self, user_id: str, tokens: GoogleTokens) -> None:
        from bson import ObjectId

        await self.collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": {"tokens": tokens.model_dump(), "updated_at": datetime.utcnow()}},
        )

    async def update_history_id(self, user_id: str, history_id: str) -> None:
        from bson import ObjectId

        await self.collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": {"history_id": history_id, "updated_at": datetime.utcnow()}},
        )

    async def update_watch_expiry(self, user_id: str, expiry: datetime) -> None:
        from bson import ObjectId

        await self.collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": {"watch_expiry": expiry, "updated_at": datetime.utcnow()}},
        )

    async def update_refresh_token_hash(self, user_id: str, token_hash: str | None) -> None:
        """Store or clear the SHA-256 hash of the current refresh token (G-008)."""
        from bson import ObjectId

        await self.collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": {"refresh_token_hash": token_hash, "updated_at": datetime.utcnow()}},
        )
