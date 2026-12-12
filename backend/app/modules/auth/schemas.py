from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.core.security import validate_password_policy


class RegisterRequest(BaseModel):
    """User registration payload validated against DEC-008 account rules."""

    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Full name must be at least 2 characters long.")
        return cleaned

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return value.strip().lower()

    @field_validator("password")
    @classmethod
    def check_password_policy(cls, value: str) -> str:
        return validate_password_policy(value)


class RegisterResponse(BaseModel):
    """Response returned after successful registration (201 Created)."""

    user_id: UUID
    email_masked: str
    full_name: str
    email_verified: bool
    message: str


class VerifyEmailRequest(BaseModel):
    """Email verification token submission payload."""

    token: str = Field(min_length=16, max_length=256)

    @field_validator("token")
    @classmethod
    def strip_token(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 16:
            raise ValueError("Invalid verification token format.")
        return cleaned


class VerifyEmailResponse(BaseModel):
    """Response returned when email verification succeeds."""

    verified: bool
    message: str


class ResendVerificationRequest(BaseModel):
    """Request to resend an email verification link."""

    email: EmailStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return value.strip().lower()


class ResendVerificationResponse(BaseModel):
    """Non-revealing response for verification email resend."""

    message: str
    cooldown_seconds: int


class LoginRequest(BaseModel):
    """User login credentials payload (DEC-008, DEC-010)."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return value.strip().lower()


class AuthUserResponse(BaseModel):
    """Authenticated user summary returned by login and /auth/me."""

    id: UUID
    email: str
    full_name: str
    system_role: str
    email_verified: bool
    timezone: str
    avatar_url: str | None = None


class LoginResponse(BaseModel):
    """Response returned upon successful login or refresh alongside the HttpOnly refresh cookie."""

    access_token: str
    token_type: Literal["bearer"] = "bearer"  # noqa: S105
    expires_in: int
    session_id: UUID
    user: AuthUserResponse


class LogoutResponse(BaseModel):
    """Response returned when the active session is logged out."""

    message: str


class LogoutAllResponse(BaseModel):
    """Response returned when all sessions for the current user are revoked."""

    message: str
    revoked_count: int


class SessionInfoResponse(BaseModel):
    """Summary of an active user session for session management."""

    id: UUID
    user_agent: str | None
    ip_address: str | None
    created_at: datetime
    expires_at: datetime
    is_current: bool
