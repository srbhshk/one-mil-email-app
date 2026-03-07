// ── Email types ───────────────────────────────────────────────────────────────

export type EmailFolder = "inbox" | "sent" | "draft" | "trash" | "spam";

export interface EmailAddress {
  name?: string;
  email: string;
}

export interface EmailAttachment {
  filename: string;
  mime_type: string;
  size: number;
  attachment_id: string;
}

export interface Email {
  id: string;
  gmail_id: string;
  thread_id: string;
  user_id: string;
  folder: EmailFolder;
  subject: string;
  sender: EmailAddress;
  recipients: EmailAddress[];
  cc: EmailAddress[];
  bcc: EmailAddress[];
  body_text: string;
  body_html: string;
  snippet: string;
  is_read: boolean;
  is_starred: boolean;
  labels: string[];
  attachments: EmailAttachment[];
  date: string;
  created_at: string;
  updated_at: string;
}

export interface EmailListItem {
  id: string;
  gmail_id: string;
  thread_id: string;
  folder: EmailFolder;
  subject: string;
  sender: EmailAddress;
  snippet: string;
  is_read: boolean;
  is_starred: boolean;
  date: string;
}

export interface EmailListResponse {
  emails: EmailListItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface ComposeEmailRequest {
  to: string[];
  cc?: string[];
  bcc?: string[];
  subject: string;
  body: string;
  reply_to_gmail_id?: string;
  thread_id?: string;
}

export interface EmailFilters {
  folder: EmailFolder;
  sender?: string;
  keyword?: string;
  is_read?: boolean;
  date_from?: string;
  date_to?: string;
  page?: number;
  page_size?: number;
}

// ── User types ────────────────────────────────────────────────────────────────

export interface User {
  id: string;
  email: string;
  name: string;
  picture?: string;
}

// ── Assistant types ───────────────────────────────────────────────────────────

export interface UIAction {
  action: string;
  params: Record<string, unknown>;
}

export interface AssistantMessage {
  role: "user" | "assistant";
  content: string;
  timestamp?: string;
}

export interface AssistantResponse {
  message: string;
  ui_actions: UIAction[];
  token_usage: Record<string, number>;
}

// ── UI context (sent to assistant) ───────────────────────────────────────────

export interface UIContext {
  current_view: "inbox" | "sent" | "compose" | "email_detail";
  open_email?: {
    id: string;
    gmail_id: string;
    thread_id: string;
    subject: string;
    sender: EmailAddress;
    date: string;
  };
  active_filters?: EmailFilters;
}

// ── Compose form ──────────────────────────────────────────────────────────────

export interface ComposeFormValues {
  to: string;
  cc: string;
  subject: string;
  body: string;
}
