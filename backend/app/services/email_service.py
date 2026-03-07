"""
Email service — business logic for fetching, syncing, and sending emails.
No DB calls here; delegates to EmailRepository and GmailClient.
"""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Optional

from app.models.email import (
    ComposeEmailRequest,
    Email,
    EmailFilterParams,
    EmailFolder,
    EmailListItem,
)
from app.models.user import User
from app.repositories.email_repository import EmailRepository
from app.repositories.user_repository import UserRepository
from app.services.gmail_client import GmailClient, parse_gmail_message

logger = logging.getLogger(__name__)

LABEL_MAP = {
    EmailFolder.INBOX: ["INBOX"],
    EmailFolder.SENT: ["SENT"],
}


class EmailService:
    def __init__(
        self,
        email_repo: EmailRepository,
        user_repo: UserRepository,
    ) -> None:
        self._email_repo = email_repo
        self._user_repo = user_repo

    def _get_client(self, user: User) -> GmailClient:
        return GmailClient(user.tokens)

    async def _save_refreshed_tokens(self, user: User, client: GmailClient) -> None:
        refreshed = client.get_refreshed_tokens()
        if refreshed.access_token != user.tokens.access_token:
            await self._user_repo.update_tokens(user.id, refreshed)

    async def initial_sync(self, user: User, max_per_folder: int = 100) -> int:
        """Fetch recent emails from Gmail and store in MongoDB. Returns count synced."""
        client = self._get_client(user)
        total = 0

        for folder, labels in LABEL_MAP.items():
            ids, _ = await asyncio.to_thread(
                client.fetch_message_ids, labels, max_per_folder
            )
            for gmail_id in ids:
                try:
                    msg = await asyncio.to_thread(client.fetch_message, gmail_id)
                    email = parse_gmail_message(msg, user.id)
                    await self._email_repo.upsert(email)
                    total += 1
                except Exception as exc:
                    logger.error("Failed to sync message %s: %s", gmail_id, exc)

        await self._save_refreshed_tokens(user, client)

        # Store latest history ID
        try:
            profile = await asyncio.to_thread(client.get_profile)
            history_id = profile.get("historyId", "")
            if history_id:
                await self._user_repo.update_history_id(user.id, history_id)
        except Exception as exc:
            logger.warning("Could not fetch history ID: %s", exc)

        return total

    async def incremental_sync(self, user: User) -> int:
        """Sync new/changed emails since last history ID."""
        if not user.history_id:
            return await self.initial_sync(user)

        client = self._get_client(user)
        history = await asyncio.to_thread(client.get_history, user.history_id)
        synced = 0

        for record in history:
            for added in record.get("messagesAdded", []):
                gmail_id = added["message"]["id"]
                try:
                    msg = await asyncio.to_thread(client.fetch_message, gmail_id)
                    email = parse_gmail_message(msg, user.id)
                    await self._email_repo.upsert(email)
                    synced += 1
                except Exception as exc:
                    logger.error("Incremental sync failed for %s: %s", gmail_id, exc)

        await self._save_refreshed_tokens(user, client)

        # Update history ID
        try:
            profile = await asyncio.to_thread(client.get_profile)
            history_id = profile.get("historyId", "")
            if history_id:
                await self._user_repo.update_history_id(user.id, history_id)
        except Exception as exc:
            logger.warning("Could not update history ID: %s", exc)

        return synced

    async def list_emails(
        self, user: User, filters: EmailFilterParams
    ) -> tuple[list[EmailListItem], int]:
        return await self._email_repo.list_emails(user.id, filters)

    async def get_email(self, user: User, email_id: str) -> Optional[Email]:
        email = await self._email_repo.find_by_id(email_id, user.id)
        if email and not email.is_read:
            # Mark as read in DB and Gmail
            await self._email_repo.mark_read(email_id, user.id)
            try:
                client = self._get_client(user)
                await asyncio.to_thread(client.mark_as_read, email.gmail_id)
                await self._save_refreshed_tokens(user, client)
            except Exception as exc:
                logger.warning("Could not mark as read in Gmail: %s", exc)
        return email

    async def send_email(
        self, user: User, request: ComposeEmailRequest
    ) -> Email:
        client = self._get_client(user)
        sent_msg = await asyncio.to_thread(
            client.send_message,
            request.to,
            request.subject,
            request.body,
            request.cc or None,
            request.bcc or None,
            request.thread_id,
            request.reply_to_gmail_id,
        )
        await self._save_refreshed_tokens(user, client)

        # Fetch the full sent message and store it
        full_msg = await asyncio.to_thread(client.fetch_message, sent_msg["id"])
        email = parse_gmail_message(full_msg, user.id)
        return await self._email_repo.upsert(email)

    async def setup_push_notifications(self, user: User) -> None:
        from app.config import get_settings
        settings = get_settings()
        if not settings.gmail_pubsub_topic:
            logger.warning("GMAIL_PUBSUB_TOPIC not configured, skipping push setup")
            return

        client = self._get_client(user)
        result = await asyncio.to_thread(
            client.setup_push_notifications, settings.gmail_pubsub_topic
        )
        expiry_ms = result.get("expiration", 0)
        if expiry_ms:
            expiry = datetime.utcfromtimestamp(int(expiry_ms) / 1000)
            await self._user_repo.update_watch_expiry(user.id, expiry)
        await self._save_refreshed_tokens(user, client)
        logger.info("Gmail push notifications set up for user %s", user.id)

    async def search_emails(
        self, user: User, query: str, limit: int = 20
    ) -> list[EmailListItem]:
        return await self._email_repo.search(user.id, query, limit)
