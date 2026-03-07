"""
FastAPI application entry point.
"""
import logging
import logging.config

import sentry_sdk
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.starlette import StarletteIntegration

from app.config import get_settings
from app.database import close_db, connect_db
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.email_repository import EmailRepository
from app.repositories.user_repository import UserRepository
from app.routers import assistant, auth, emails, webhooks, ws
from app.database import get_database

# ── Logging ───────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger(__name__)


# ── App factory ───────────────────────────────────────────────────────────────

def create_app() -> FastAPI:
    settings = get_settings()

    # Sentry
    if settings.sentry_dsn:
        sentry_sdk.init(
            dsn=settings.sentry_dsn,
            integrations=[FastApiIntegration(), StarletteIntegration()],
            traces_sample_rate=0.1,
            environment=settings.app_env,
        )

    app = FastAPI(
        title="One Million Email App",
        description="Mail client with AI assistant that controls the UI",
        version="1.0.0",
        docs_url="/docs" if not settings.is_production else None,
        redoc_url="/redoc" if not settings.is_production else None,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Lifecycle
    @app.on_event("startup")
    async def startup() -> None:
        await connect_db()
        db = get_database()
        # Ensure MongoDB indexes
        await UserRepository(db).ensure_indexes()
        await EmailRepository(db).ensure_indexes()
        await ConversationRepository(db).ensure_indexes()
        logger.info("Application started")

    @app.on_event("shutdown")
    async def shutdown() -> None:
        await close_db()
        logger.info("Application stopped")

    # Routers
    api_prefix = "/api/v1"
    app.include_router(auth.router, prefix=api_prefix)
    app.include_router(emails.router, prefix=api_prefix)
    app.include_router(assistant.router, prefix=api_prefix)
    app.include_router(webhooks.router, prefix=api_prefix)
    app.include_router(ws.router)  # WebSocket — no /api/v1 prefix

    # Health check
    @app.get("/health")
    async def health() -> dict:
        return {"status": "ok", "service": "email-app-backend"}

    return app


app = create_app()
