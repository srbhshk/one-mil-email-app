"""
Auth router — Google OAuth flow, token refresh, user profile.
"""
from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from fastapi.responses import RedirectResponse

from app.dependencies import get_auth_service, get_current_user, get_user_repo
from app.models.user import User, UserPublic
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])

FRONTEND_URL = "http://localhost:3000"


@router.get("/login")
async def login(
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> dict:
    """Return the Google OAuth authorization URL."""
    auth_url, state = auth_service.get_authorization_url()
    return {"data": {"auth_url": auth_url, "state": state}, "status": "ok"}


@router.get("/callback")
async def callback(
    code: str,
    response: Response,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> RedirectResponse:
    """Handle Google OAuth callback, set cookies, redirect to frontend."""
    try:
        user, access_token, refresh_token = await auth_service.handle_callback(code)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"OAuth callback failed: {exc}",
        ) from exc

    redirect = RedirectResponse(url=f"{FRONTEND_URL}/auth/success")
    redirect.set_cookie(
        "access_token",
        access_token,
        httponly=True,
        secure=False,  # Set True in production
        samesite="lax",
        max_age=15 * 60,
    )
    redirect.set_cookie(
        "refresh_token",
        refresh_token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=7 * 24 * 60 * 60,
    )
    return redirect


@router.post("/refresh")
async def refresh_token(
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
async def logout(response: Response) -> dict:
    """Clear auth cookies."""
    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")
    return {"data": None, "status": "ok"}
