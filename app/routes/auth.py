"""This file contains the authentication routes.

This file defines auth API endpoints and keeps handlers thin by delegating
business logic to the AuthService.
"""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.dependencies import get_current_user
from app.schemas.user import LoginIn, LogoutIn, TokenPair, UserCreate, UserOut
from app.services.auth_service import AuthService


router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=dict[str, Any], status_code=status.HTTP_201_CREATED)
async def register(payload: UserCreate, db: AsyncSession = Depends(get_db)):
    """Registers a new user and issues an initial JWT pair."""
    service = AuthService(db)
    try:
        user = await service.register_user(payload)
    except ValueError as ex:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ex))

    access, refresh = await service.create_tokens_for_user(user)
    return {
        "user": UserOut.model_validate(user),
        "access": access,
        "refresh": refresh,
    }


@router.post("/login", response_model=dict[str, Any])
async def login(payload: LoginIn, db: AsyncSession = Depends(get_db)):
    """Authenticates a user and returns a fresh JWT pair."""
    service = AuthService(db)
    user = await service.authenticate_user(payload.email, payload.password)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    access, refresh = await service.create_tokens_for_user(user)
    return {
        "user": UserOut.model_validate(user),
        "access": access,
        "refresh": refresh,
    }


@router.post("/logout", status_code=status.HTTP_200_OK)
async def logout(payload: LogoutIn, request: Request, db: AsyncSession = Depends(get_db)):
    """Blacklists both the current access token and the provided refresh token."""
    authorization = request.headers.get("Authorization")
    access_token = None

    if authorization:
        parts = authorization.split()
        if len(parts) == 2 and parts[0].lower() == "bearer":
            access_token = parts[1]

    service = AuthService(db)
    await service.logout(access_token=access_token, refresh_token=payload.refresh)
    return {"message": "Successfully logged out and tokens revoked"}


@router.post("/refresh", response_model=TokenPair)
async def refresh(payload: dict[str, str], db: AsyncSession = Depends(get_db)):
    """Issues a new access token using a valid refresh token."""
    refresh_token = payload.get("refresh")
    if not refresh_token:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Refresh token required")

    service = AuthService(db)
    try:
        access, new_refresh = await service.refresh_tokens(refresh_token)
    except Exception as ex:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(ex))

    return {"access": access, "refresh": new_refresh}


@router.get("/me", response_model=UserOut)
async def get_me(user=Depends(get_current_user)):
    """Returns the profile data of the currently authenticated user."""
    return user
