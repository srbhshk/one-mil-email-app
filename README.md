# One Million Email App

A full-stack mail web application with an integrated AI assistant that controls the UI programmatically — composing emails, navigating between views, displaying filtered results, and interacting with the interface on the user's behalf.

## Architecture

```
one-mil-email-app/
├── backend/          # FastAPI + Python 3.13
├── frontend/         # Next.js 15 + TypeScript
├── docker-compose.yml
└── README.md
```

## Stack

| Layer         | Technology                                                                                 |
| ------------- | ------------------------------------------------------------------------------------------ |
| Frontend      | Next.js 15, TypeScript, Tailwind CSS, shadcn/ui, React Query, react-hook-form, Zod, sonner |
| Backend       | Python 3.13, FastAPI, Motor (async MongoDB), Pydantic v2                                   |
| Database      | MongoDB                                                                                    |
| Auth          | Google OAuth 2.0 (Gmail)                                                                   |
| Mail Provider | Gmail API                                                                                  |
| Real-time     | Gmail Pub/Sub webhooks + WebSocket                                                         |
| AI            | Anthropic Claude (claude-sonnet-4-6) with tool use                                         |

## Features

- **Inbox** — List of received emails with sender, subject, preview, date
- **Sent** — List of sent emails
- **Compose** — Write and send emails (To, Subject, Body)
- **Email Detail** — Full email content view
- **Real-time Sync** — New emails appear without manual refresh via Gmail Pub/Sub
- **AI Assistant** — Natural language UI control:
  - Compose & send emails via chat
  - Search and filter emails
  - Navigate to specific emails
  - Context-aware replies
- **Filters** — Date range, sender, keyword, read/unread (UI controls + AI commands)

## Prerequisites

- Node.js 20+
- Python 3.13+
- MongoDB (local or Atlas)
- Google Cloud Project with Gmail API enabled
- Anthropic API key

## Setup

### 1. Clone and configure environment

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env.local
```

Fill in all required values in both `.env` files.

### 2. Google Cloud Setup

1. Create a project at [console.cloud.google.com](https://console.cloud.google.com)
2. Enable the **Gmail API**
3. Enable the **Cloud Pub/Sub API**
4. Create OAuth 2.0 credentials (Web application)
5. Add `http://localhost:8000/api/v1/auth/callback` as an authorized redirect URI
6. Create a Pub/Sub topic named `gmail-push`
7. Grant `gmail-api-push@system.gserviceaccount.com` the `Pub/Sub Publisher` role on the topic

### 3. Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 4. Frontend

```bash
cd frontend
npm install
npm run dev
```

### 5. Docker (alternative)

```bash
docker-compose up --build
```

## API Documentation

Once running, visit [http://localhost:8000/docs](http://localhost:8000/docs) for the interactive API docs.

## Environment Variables

See `backend/.env.example` and `frontend/.env.example` for all required variables.
