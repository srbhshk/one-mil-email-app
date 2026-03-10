# Test Plan — One Million Email App

Generated: 2026-03-07  
Source: Codebase analysis (no PRD file — test cases derived from router contracts, service logic, and feature scope in state.json)

---

## Test ID Mapping

| Test ID  | Feature Area       | Description                                                        | Type | File Path                            | Status  |
| -------- | ------------------ | ------------------------------------------------------------------ | ---- | ------------------------------------ | ------- |
| T-001-01 | Health             | GET /health returns 200 with status ok                             | API  | tests/test_health.py                 | Pending |
| T-002-01 | Auth               | GET /api/v1/auth/login returns auth_url and state                  | API  | tests/test_auth.py                   | Pending |
| T-002-02 | Auth               | GET /api/v1/auth/me returns 401 without token                      | API  | tests/test_auth.py                   | Pending |
| T-002-03 | Auth               | GET /api/v1/auth/me returns user profile with valid token          | API  | tests/test_auth.py                   | Pending |
| T-002-04 | Auth               | POST /api/v1/auth/logout returns 200 and clears cookies            | API  | tests/test_auth.py                   | Pending |
| T-002-05 | Auth               | POST /api/v1/auth/refresh returns 401 without refresh cookie       | API  | tests/test_auth.py                   | Pending |
| T-003-01 | Emails             | GET /api/v1/emails returns 401 without token                       | API  | tests/test_emails.py                 | Pending |
| T-003-02 | Emails             | GET /api/v1/emails returns paginated list with valid token         | API  | tests/test_emails.py                 | Pending |
| T-003-03 | Emails             | GET /api/v1/emails?folder=sent returns sent folder                 | API  | tests/test_emails.py                 | Pending |
| T-003-04 | Emails             | GET /api/v1/emails?is_read=false returns only unread               | API  | tests/test_emails.py                 | Pending |
| T-003-05 | Emails             | GET /api/v1/emails?sender=test filters by sender                   | API  | tests/test_emails.py                 | Pending |
| T-003-06 | Emails             | GET /api/v1/emails?keyword=hello filters by keyword                | API  | tests/test_emails.py                 | Pending |
| T-003-07 | Emails             | GET /api/v1/emails?date_from=X&date_to=Y filters by date range     | API  | tests/test_emails.py                 | Pending |
| T-003-08 | Emails             | GET /api/v1/emails/{id} returns 401 without token                  | API  | tests/test_emails.py                 | Pending |
| T-003-09 | Emails             | GET /api/v1/emails/{id} returns 404 for nonexistent email          | API  | tests/test_emails.py                 | Pending |
| T-003-10 | Emails             | GET /api/v1/emails/{id} returns full email and marks as read       | API  | tests/test_emails.py                 | Pending |
| T-003-11 | Emails             | POST /api/v1/emails/send returns 401 without token                 | API  | tests/test_emails.py                 | Pending |
| T-003-12 | Emails             | POST /api/v1/emails/send returns 422 with missing required fields  | API  | tests/test_emails.py                 | Pending |
| T-003-13 | Emails             | GET /api/v1/emails/search returns 401 without token                | API  | tests/test_emails.py                 | Pending |
| T-003-14 | Emails             | GET /api/v1/emails/search?q=hello returns matching emails          | API  | tests/test_emails.py                 | Pending |
| T-003-15 | Emails             | GET /api/v1/emails/search returns 422 without q param              | API  | tests/test_emails.py                 | Pending |
| T-004-01 | Assistant          | POST /api/v1/assistant/chat returns 401 without token              | API  | tests/test_assistant.py              | Pending |
| T-004-02 | Assistant          | POST /api/v1/assistant/chat returns 422 with missing message       | API  | tests/test_assistant.py              | Pending |
| T-004-03 | Assistant          | POST /api/v1/assistant/chat returns message + ui_actions structure | API  | tests/test_assistant.py              | Pending |
| T-005-01 | Webhooks           | POST /api/v1/webhooks/gmail/push returns 400 on invalid JSON       | API  | tests/test_webhooks.py               | Pending |
| T-005-02 | Webhooks           | POST /api/v1/webhooks/gmail/push returns 200 on empty message      | API  | tests/test_webhooks.py               | Pending |
| T-005-03 | Webhooks           | POST /api/v1/webhooks/gmail/push returns 400 on invalid base64     | API  | tests/test_webhooks.py               | Pending |
| T-005-04 | Webhooks           | POST /api/v1/webhooks/gmail/push returns 200 for unknown email     | API  | tests/test_webhooks.py               | Pending |
| T-006-01 | Unit: gmail_client | \_parse_email_address parses Name <email> format                   | Unit | tests/unit/test_gmail_client.py      | Pending |
| T-006-02 | Unit: gmail_client | \_parse_email_address parses bare email format                     | Unit | tests/unit/test_gmail_client.py      | Pending |
| T-006-03 | Unit: gmail_client | \_label_to_folder maps SENT label correctly                        | Unit | tests/unit/test_gmail_client.py      | Pending |
| T-006-04 | Unit: gmail_client | \_label_to_folder maps INBOX as default                            | Unit | tests/unit/test_gmail_client.py      | Pending |
| T-006-05 | Unit: gmail_client | \_extract_body extracts text/plain body                            | Unit | tests/unit/test_gmail_client.py      | Pending |
| T-006-06 | Unit: gmail_client | \_extract_body extracts text/html body from multipart              | Unit | tests/unit/test_gmail_client.py      | Pending |
| T-006-07 | Unit: gmail_client | parse_gmail_message builds correct Email model                     | Unit | tests/unit/test_gmail_client.py      | Pending |
| T-007-01 | Unit: auth_service | verify_access_token returns None for invalid token                 | Unit | tests/unit/test_auth_service.py      | Pending |
| T-007-02 | Unit: auth_service | verify_access_token returns None for refresh token type            | Unit | tests/unit/test_auth_service.py      | Pending |
| T-007-03 | Unit: auth_service | verify_refresh_token returns None for access token type            | Unit | tests/unit/test_auth_service.py      | Pending |
| T-007-04 | Unit: auth_service | \_create_access_token / verify round-trip succeeds                 | Unit | tests/unit/test_auth_service.py      | Pending |
| T-008-01 | Unit: email_repo   | list_emails filters by is_read correctly                           | Unit | tests/unit/test_email_repository.py  | Pending |
| T-008-02 | Unit: email_repo   | list_emails filters by sender regex                                | Unit | tests/unit/test_email_repository.py  | Pending |
| T-008-03 | Unit: email_repo   | list_emails filters by keyword in subject                          | Unit | tests/unit/test_email_repository.py  | Pending |
| T-008-04 | Unit: email_repo   | list_emails filters by date range                                  | Unit | tests/unit/test_email_repository.py  | Pending |
| T-008-05 | Unit: email_repo   | search returns results matching query                              | Unit | tests/unit/test_email_repository.py  | Pending |
| T-009-01 | Unit: assistant    | UIAction compose maps tool input correctly                         | Unit | tests/unit/test_assistant_service.py | Pending |
| T-009-02 | Unit: assistant    | UIAction filter maps folder/sender/keyword                         | Unit | tests/unit/test_assistant_service.py | Pending |
| T-009-03 | Unit: assistant    | UIAction navigate maps view correctly                              | Unit | tests/unit/test_assistant_service.py | Pending |
| T-009-04 | Unit: assistant    | reply_to_current uses open_email context                           | Unit | tests/unit/test_assistant_service.py | Pending |

---

## Testing Pyramid Execution Order

1. **TIER 1 — API Tests** (T-001 through T-005): pytest + httpx.AsyncClient, mongomock
2. **TIER 4 — Unit Tests** (T-006 through T-009): pytest, no DB, pure function tests
3. **TIER 2 — E2E Tests**: CANNOT VERIFY AT RUNTIME — no running browser/server environment
4. **TIER 3 — Component Tests**: CANNOT VERIFY AT RUNTIME — no browser environment

---

## Cannot-Verify List

| Test                                    | Reason                                                     |
| --------------------------------------- | ---------------------------------------------------------- |
| E2E: Login flow via Google OAuth        | Requires real Google OAuth credentials and browser         |
| E2E: Send email end-to-end              | Requires real Gmail account and credentials                |
| E2E: Real-time push notification        | Requires Gmail Pub/Sub subscription and public webhook URL |
| Component: EmailList renders            | No browser environment in CI                               |
| Component: AssistantPanel sends message | No browser environment in CI                               |
| Component: ComposeForm validation       | No browser environment in CI                               |
