"""
Gmail API client — wraps google-api-python-client for async-friendly use.
All methods are synchronous wrappers called via asyncio.to_thread() where needed.
"""

import base64
import logging
import re
from datetime import UTC, datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.config import get_settings
from app.models.email import Email, EmailAddress, EmailFolder
from app.models.user import GoogleTokens

logger = logging.getLogger(__name__)

GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.modify",
]


def _build_credentials(tokens: GoogleTokens) -> Credentials:
    settings = get_settings()
    creds = Credentials(
        token=tokens.access_token,
        refresh_token=tokens.refresh_token,
        token_uri=tokens.token_uri,
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret,
        scopes=tokens.scopes or GMAIL_SCOPES,
    )
    if tokens.expiry:
        creds.expiry = tokens.expiry
    return creds


def _refresh_if_needed(creds: Credentials) -> Credentials:
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
    return creds


def _parse_email_address(raw: str) -> EmailAddress:
    """Parse 'Name <email@example.com>' or 'email@example.com'."""
    match = re.match(r"^(.*?)\s*<(.+?)>$", raw.strip())
    if match:
        return EmailAddress(name=match.group(1).strip() or None, email=match.group(2).strip())
    return EmailAddress(email=raw.strip())


def _get_header(headers: list[dict], name: str) -> str:
    for h in headers:
        if h["name"].lower() == name.lower():
            return h["value"]
    return ""


def _decode_body(part: dict) -> str:
    data = part.get("body", {}).get("data", "")
    if data:
        return base64.urlsafe_b64decode(data + "==").decode("utf-8", errors="replace")
    return ""


def _extract_body(payload: dict) -> tuple[str, str]:
    """Returns (text_body, html_body)."""
    mime_type = payload.get("mimeType", "")
    parts = payload.get("parts", [])

    if mime_type == "text/plain":
        return _decode_body(payload), ""
    if mime_type == "text/html":
        return "", _decode_body(payload)

    text_body = ""
    html_body = ""
    for part in parts:
        sub_mime = part.get("mimeType", "")
        if sub_mime == "text/plain":
            text_body = _decode_body(part)
        elif sub_mime == "text/html":
            html_body = _decode_body(part)
        elif sub_mime.startswith("multipart/"):
            t, h = _extract_body(part)
            if t:
                text_body = t
            if h:
                html_body = h
    return text_body, html_body


def _label_to_folder(labels: list[str]) -> EmailFolder:
    if "SENT" in labels:
        return EmailFolder.SENT
    if "DRAFT" in labels:
        return EmailFolder.DRAFT
    if "TRASH" in labels:
        return EmailFolder.TRASH
    if "SPAM" in labels:
        return EmailFolder.SPAM
    return EmailFolder.INBOX


def parse_gmail_message(msg: dict, user_id: str) -> Email:
    """Convert a raw Gmail API message dict into an Email model."""
    payload = msg.get("payload", {})
    headers = payload.get("headers", [])
    labels = msg.get("labelIds", [])

    subject = _get_header(headers, "Subject")
    from_raw = _get_header(headers, "From")
    to_raw = _get_header(headers, "To")
    cc_raw = _get_header(headers, "Cc")
    date_raw = _get_header(headers, "Date")

    sender = _parse_email_address(from_raw) if from_raw else EmailAddress(email="unknown")
    recipients = (
        [_parse_email_address(r.strip()) for r in to_raw.split(",") if r.strip()] if to_raw else []
    )
    cc = [_parse_email_address(r.strip()) for r in cc_raw.split(",") if r.strip()] if cc_raw else []

    # Parse date
    try:
        from email.utils import parsedate_to_datetime

        date = parsedate_to_datetime(date_raw)
        if date.tzinfo is None:
            date = date.replace(tzinfo=UTC)
        date = date.astimezone(UTC).replace(tzinfo=None)
    except Exception:
        date = datetime.utcnow()

    body_text, body_html = _extract_body(payload)
    folder = _label_to_folder(labels)
    is_read = "UNREAD" not in labels

    return Email(
        gmail_id=msg["id"],
        thread_id=msg.get("threadId", ""),
        user_id=user_id,
        folder=folder,
        subject=subject,
        sender=sender,
        recipients=recipients,
        cc=cc,
        body_text=body_text,
        body_html=body_html,
        snippet=msg.get("snippet", ""),
        is_read=is_read,
        is_starred="STARRED" in labels,
        labels=labels,
        date=date,
    )


class GmailClient:
    def __init__(self, tokens: GoogleTokens) -> None:
        self._tokens = tokens
        self._creds: Credentials | None = None
        self._service = None

    def _get_service(self):
        if self._service is None:
            self._creds = _build_credentials(self._tokens)
            self._creds = _refresh_if_needed(self._creds)
            self._service = build("gmail", "v1", credentials=self._creds, cache_discovery=False)
        return self._service

    def get_refreshed_tokens(self) -> GoogleTokens:
        """Return updated tokens after potential refresh."""
        if self._creds:
            return GoogleTokens(
                access_token=self._creds.token,
                refresh_token=self._creds.refresh_token,
                token_uri=self._creds.token_uri,
                scopes=list(self._creds.scopes or []),
                expiry=self._creds.expiry,
            )
        return self._tokens

    def fetch_message_ids(
        self,
        label_ids: list[str],
        max_results: int = 50,
        page_token: str | None = None,
    ) -> tuple[list[str], str | None]:
        """Fetch a page of message IDs for given labels."""
        svc = self._get_service()
        params: dict = {
            "userId": "me",
            "labelIds": label_ids,
            "maxResults": max_results,
        }
        if page_token:
            params["pageToken"] = page_token
        result = svc.users().messages().list(**params).execute()
        messages = result.get("messages", [])
        ids = [m["id"] for m in messages]
        next_token = result.get("nextPageToken")
        return ids, next_token

    def fetch_message(self, gmail_id: str) -> dict:
        """Fetch full message by ID."""
        svc = self._get_service()
        return svc.users().messages().get(userId="me", id=gmail_id, format="full").execute()

    def send_message(
        self,
        to: list[str],
        subject: str,
        body: str,
        cc: list[str] | None = None,
        bcc: list[str] | None = None,
        thread_id: str | None = None,
        reply_to_gmail_id: str | None = None,
    ) -> dict:
        """Send an email and return the sent message dict."""
        svc = self._get_service()

        msg = MIMEMultipart("alternative")
        msg["To"] = ", ".join(to)
        msg["Subject"] = subject
        if cc:
            msg["Cc"] = ", ".join(cc)
        if bcc:
            msg["Bcc"] = ", ".join(bcc)

        # If replying, add In-Reply-To header
        if reply_to_gmail_id:
            original = self.fetch_message(reply_to_gmail_id)
            orig_headers = original.get("payload", {}).get("headers", [])
            message_id_header = _get_header(orig_headers, "Message-ID")
            if message_id_header:
                msg["In-Reply-To"] = message_id_header
                msg["References"] = message_id_header

        msg.attach(MIMEText(body, "plain"))

        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        body_payload: dict = {"raw": raw}
        if thread_id:
            body_payload["threadId"] = thread_id

        return svc.users().messages().send(userId="me", body=body_payload).execute()

    def mark_as_read(self, gmail_id: str) -> None:
        svc = self._get_service()
        svc.users().messages().modify(
            userId="me",
            id=gmail_id,
            body={"removeLabelIds": ["UNREAD"]},
        ).execute()

    def get_profile(self) -> dict:
        svc = self._get_service()
        return svc.users().getProfile(userId="me").execute()

    def setup_push_notifications(self, topic_name: str) -> dict:
        """Set up Gmail push notifications via Pub/Sub."""
        svc = self._get_service()
        return (
            svc.users()
            .watch(
                userId="me",
                body={
                    "topicName": topic_name,
                    "labelIds": ["INBOX", "SENT"],
                },
            )
            .execute()
        )

    def stop_push_notifications(self) -> None:
        svc = self._get_service()
        svc.users().stop(userId="me").execute()

    def get_history(self, start_history_id: str) -> list[dict]:
        """Get incremental history since a given historyId."""
        svc = self._get_service()
        try:
            result = (
                svc.users()
                .history()
                .list(
                    userId="me",
                    startHistoryId=start_history_id,
                    historyTypes=["messageAdded", "messageDeleted", "labelAdded", "labelRemoved"],
                )
                .execute()
            )
            return result.get("history", [])
        except HttpError as e:
            if e.resp.status == 404:
                logger.warning("History ID expired, full sync needed")
                return []
            raise
