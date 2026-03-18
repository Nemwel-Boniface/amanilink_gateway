"""User/auth schemas.

This file defines request and response data models for auth endpoints.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    """Schema for creating a new user (Registration)"""

    username: str = Field(..., min_length=3, max_length=150)
    email: EmailStr
    password: str = Field(..., min_length=8)
    first_name: Optional[str] = None
    last_name: Optional[str] = None


class UserOut(BaseModel):
    """Schema for public user data (Response)"""

    id: UUID
    username: str
    email: EmailStr
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    is_active: bool
    is_staff: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TokenPair(BaseModel):
    """Schema for returning JWT pairs"""

    access: str
    refresh: str


class LoginIn(BaseModel):
    """Schema for incoming login requests"""

    email: EmailStr
    password: str


class LogoutIn(BaseModel):
    """Schema for passing the refresh token to the blacklist on logout"""

    refresh: str
