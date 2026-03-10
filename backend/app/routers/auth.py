"""
Auth router — Google OAuth flow, token refresh, user profile.
"""

import logging
from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.config import get_settings
from app.dependencies import get_auth_service, get_current_user
from app.models.user import User, UserPublic
from app.services.auth_service import AuthService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])
limiter = Limiter(key_func=get_remote_address)

FRONTEND_URL = "http://localhost:3000"

# Cookie name used to store the OAuth state for CSRF protection (G-005)
_OAUTH_STATE_COOKIE = "oauth_state"


@router.get("/login")
@limiter.limit("10/minute")
async def login(
    request: Request,
    response: Response,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> dict:
    """Return the Google OAuth authorization URL and set a state cookie for CSRF protection."""
    settings = get_settings()
    auth_url, state = auth_service.get_authorization_url()

    # G-005: Store the state in a short-lived httpOnly cookie so we can verify it in /callback
    response.set_cookie(
        _OAUTH_STATE_COOKIE,
        state,
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        max_age=10 * 60,  # 10 minutes — enough time to complete the OAuth flow
    )
    return {"data": {"auth_url": auth_url, "state": state}, "status": "ok"}


@router.get("/callback")
@limiter.limit("10/minute")
async def callback(
    request: Request,
    code: str,
    state: str,
    response: Response,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    oauth_state: Annotated[str | None, Cookie()] = None,
) -> RedirectResponse:
    """Handle Google OAuth callback, verify CSRF state, set cookies, redirect to frontend."""
    settings = get_settings()

    # G-005: Validate the OAuth state parameter to prevent CSRF attacks
    if not oauth_state or state != oauth_state:
        logger.warning("OAuth callback state mismatch — possible CSRF attack")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid OAuth state parameter",
        )

    try:
        user, access_token, refresh_token = await auth_service.handle_callback(code)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"OAuth callback failed: {exc}",
        ) from exc

    redirect = RedirectResponse(url=f"{FRONTEND_URL}/auth/success")

    # Clear the state cookie now that it has been consumed
    redirect.delete_cookie(_OAUTH_STATE_COOKIE)

    # G-009: secure flag is conditional on environment
    redirect.set_cookie(
        "access_token",
        access_token,
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        max_age=15 * 60,
    )
    redirect.set_cookie(
        "refresh_token",
        refresh_token,
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        max_age=7 * 24 * 60 * 60,
    )
    return redirect


@router.post("/refresh")
@limiter.limit("20/minute")
async def refresh_token(
    request: Request,
    refresh_token: Annotated[str | None, Cookie()] = None,
    auth_service: AuthService = Depends(get_auth_service),
) -> dict:
    """Issue a new access token using the refresh token cookie."""
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No refresh token",
        )
    new_access_token = await auth_service.refresh_access_token(refresh_token)
    if not new_access_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )
    return {"data": {"access_token": new_access_token}, "status": "ok"}


@router.get("/me")
async def get_me(
    current_user: Annotated[User, Depends(get_current_user)],
) -> dict:
    """Return the authenticated user's public profile."""
    return {
        "data": UserPublic(
            id=current_user.id,
            email=current_user.email,
            name=current_user.name,
            picture=current_user.picture,
        ).model_dump(),
        "status": "ok",
    }


@router.post("/logout")
async def logout(
    response: Response,
    current_user: Annotated[User, Depends(get_current_user)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> dict:
    """Clear auth cookies and invalidate the refresh token server-side (G-008)."""
    # G-008: Invalidate the refresh token in the DB so it cannot be reused
    if current_user.id:
        await auth_service.invalidate_refresh_token(current_user.id)

    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")
    return {"data": None, "status": "ok"}
