from motor.motor_asyncio import AsyncIOMotorDatabase
from app.models.email import Email, EmailListItem, EmailFolder, EmailFilterParams
from datetime import datetime
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class EmailRepository:
    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self.collection = db["emails"]

    async def ensure_indexes(self) -> None:
        await self.collection.create_index([("user_id", 1), ("gmail_id", 1)], unique=True)
        await self.collection.create_index([("user_id", 1), ("folder", 1), ("date", -1)])
        await self.collection.create_index([("user_id", 1), ("is_read", 1)])
        await self.collection.create_index([("user_id", 1), ("sender.email", 1)])
        await self.collection.create_index("thread_id")

    def _doc_to_email(self, doc: dict) -> Email:
        doc["_id"] = str(doc["_id"])
        return Email(**doc)

    def _doc_to_list_item(self, doc: dict) -> EmailListItem:
        return EmailListItem(
            id=str(doc["_id"]),
            gmail_id=doc["gmail_id"],
            thread_id=doc["thread_id"],
            folder=doc["folder"],
            subject=doc.get("subject", ""),
            sender=doc["sender"],
            snippet=doc.get("snippet", ""),
            is_read=doc.get("is_read", False),
            is_starred=doc.get("is_starred", False),
            date=doc["date"],
        )

    async def upsert(self, email: Email) -> Email:
        now = datetime.utcnow()
        data = email.model_dump(exclude={"id"})
        data["updated_at"] = now
        result = await self.collection.find_one_and_update(
            {"user_id": email.user_id, "gmail_id": email.gmail_id},
            {"$set": data, "$setOnInsert": {"created_at": now}},
            upsert=True,
            return_document=True,
        )
        return self._doc_to_email(result)

    async def find_by_id(self, email_id: str, user_id: str) -> Optional[Email]:
        from bson import ObjectId
        try:
            doc = await self.collection.find_one(
                {"_id": ObjectId(email_id), "user_id": user_id}
            )
        except Exception:
            return None
        if doc:
            return self._doc_to_email(doc)
        return None

    async def find_by_gmail_id(self, gmail_id: str, user_id: str) -> Optional[Email]:
        doc = await self.collection.find_one({"gmail_id": gmail_id, "user_id": user_id})
        if doc:
            return self._doc_to_email(doc)
        return None

    async def list_emails(
        self, user_id: str, filters: EmailFilterParams
    ) -> tuple[list[EmailListItem], int]:
        query: dict = {"user_id": user_id, "folder": filters.folder.value}

        if filters.sender:
            query["sender.email"] = {"$regex": filters.sender, "$options": "i"}
        if filters.is_read is not None:
            query["is_read"] = filters.is_read
        if filters.date_from or filters.date_to:
            date_query: dict = {}
            if filters.date_from:
                date_query["$gte"] = filters.date_from
            if filters.date_to:
                date_query["$lte"] = filters.date_to
            query["date"] = date_query
        if filters.keyword:
            query["$or"] = [
                {"subject": {"$regex": filters.keyword, "$options": "i"}},
                {"snippet": {"$regex": filters.keyword, "$options": "i"}},
                {"body_text": {"$regex": filters.keyword, "$options": "i"}},
                {"sender.name": {"$regex": filters.keyword, "$options": "i"}},
                {"sender.email": {"$regex": filters.keyword, "$options": "i"}},
            ]

        total = await self.collection.count_documents(query)
        skip = (filters.page - 1) * filters.page_size

        cursor = (
            self.collection.find(query)
            .sort("date", -1)
            .skip(skip)
            .limit(filters.page_size)
        )
        docs = await cursor.to_list(length=filters.page_size)
        items = [self._doc_to_list_item(doc) for doc in docs]
        return items, total

    async def mark_read(self, email_id: str, user_id: str, is_read: bool = True) -> None:
        from bson import ObjectId
        await self.collection.update_one(
            {"_id": ObjectId(email_id), "user_id": user_id},
            {"$set": {"is_read": is_read, "updated_at": datetime.utcnow()}},
        )

    async def get_latest_by_sender(
        self, user_id: str, sender_email: str
    ) -> Optional[EmailListItem]:
        doc = await self.collection.find_one(
            {"user_id": user_id, "sender.email": {"$regex": sender_email, "$options": "i"}},
            sort=[("date", -1)],
        )
        if doc:
            return self._doc_to_list_item(doc)
        return None

    async def search(
        self, user_id: str, query_text: str, limit: int = 20
    ) -> list[EmailListItem]:
        query = {
            "user_id": user_id,
            "$or": [
                {"subject": {"$regex": query_text, "$options": "i"}},
                {"snippet": {"$regex": query_text, "$options": "i"}},
                {"body_text": {"$regex": query_text, "$options": "i"}},
                {"sender.name": {"$regex": query_text, "$options": "i"}},
                {"sender.email": {"$regex": query_text, "$options": "i"}},
            ],
        }
        cursor = self.collection.find(query).sort("date", -1).limit(limit)
        docs = await cursor.to_list(length=limit)
        return [self._doc_to_list_item(doc) for doc in docs]
