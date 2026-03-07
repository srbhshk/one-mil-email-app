from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional
from enum import Enum


class EmailFolder(str, Enum):
    INBOX = "inbox"
    SENT = "sent"
    DRAFT = "draft"
    TRASH = "trash"
    SPAM = "spam"


class EmailAddress(BaseModel):
    name: Optional[str] = None
    email: str


class EmailAttachment(BaseModel):
    filename: str
    mime_type: str
    size: int
    attachment_id: str


class Email(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    gmail_id: str
    thread_id: str
    user_id: str
    folder: EmailFolder
    subject: str = ""
    sender: EmailAddress
    recipients: list[EmailAddress] = []
    cc: list[EmailAddress] = []
    bcc: list[EmailAddress] = []
    body_text: str = ""
    body_html: str = ""
    snippet: str = ""
    is_read: bool = False
    is_starred: bool = False
    labels: list[str] = []
    attachments: list[EmailAttachment] = []
    date: datetime
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"populate_by_name": True}


class EmailListItem(BaseModel):
    """Lightweight email representation for list views."""
    id: str
    gmail_id: str
    thread_id: str
    folder: EmailFolder
    subject: str
    sender: EmailAddress
    snippet: str
    is_read: bool
    is_starred: bool
    date: datetime


class ComposeEmailRequest(BaseModel):
    to: list[str]
    cc: list[str] = []
    bcc: list[str] = []
    subject: str
    body: str
    reply_to_gmail_id: Optional[str] = None
    thread_id: Optional[str] = None


class EmailFilterParams(BaseModel):
    folder: EmailFolder = EmailFolder.INBOX
    sender: Optional[str] = None
    keyword: Optional[str] = None
    is_read: Optional[bool] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    page: int = 1
    page_size: int = 20
