import hashlib
import re
import secrets
from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from jwt.exceptions import InvalidTokenError

from app.core.config import Settings, get_settings
from app.core.db_base import utc_now
from app.core.errors import UnauthorizedError

MIN_PASSWORD_LENGTH = 12
MAX_PASSWORD_LENGTH = 128
JWT_ALGORITHM = "HS256"

_UPPER_RE = re.compile(r"[A-Z]")
_LOWER_RE = re.compile(r"[a-z]")
_DIGIT_OR_SYMBOL_RE = re.compile(r"[^A-Za-z]")

_password_hasher = PasswordHasher()
_dummy_password_hash: str | None = None


@dataclass(frozen=True)
class AccessTokenClaims:
    """Verified JWT access-token claims (DEC-010)."""

    user_id: UUID
    system_role: str
    session_id: UUID
    issued_at: int
    expires_at: int


def validate_password_policy(password: str) -> str:
    """Enforce TaskFlow password policy (DEC-008): 12-128 chars, upper, lower, digit/symbol."""
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters long.")
    if len(password) > MAX_PASSWORD_LENGTH:
        raise ValueError(f"Password must be at most {MAX_PASSWORD_LENGTH} characters long.")
    if not _UPPER_RE.search(password):
        raise ValueError("Password must contain at least one uppercase letter.")
    if not _LOWER_RE.search(password):
        raise ValueError("Password must contain at least one lowercase letter.")
    if not _DIGIT_OR_SYMBOL_RE.search(password):
        raise ValueError("Password must contain at least one number or symbol.")
    return password


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored Argon2id hash in constant time."""
    try:
        return bool(_password_hasher.verify(password_hash, password))
    except (VerifyMismatchError, InvalidHashError):
        return False


def verify_dummy_password(password: str) -> None:
    """Run an Argon2id check against a dummy hash to equalize unknown-account login timing."""
    global _dummy_password_hash
    if _dummy_password_hash is None:
        _dummy_password_hash = hash_password("TaskFlow-Dummy-Timing-Equalizer-2026!")
    verify_password(password, _dummy_password_hash)


def generate_secure_token(num_bytes: int = 32) -> str:
    """Generate a cryptographically secure URL-safe random token."""
    return secrets.token_urlsafe(num_bytes)


def hash_token(raw_token: str) -> str:
    """Hash a raw token with SHA-256 hex digest before database storage."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def create_access_token(
    *,
    user_id: UUID,
    system_role: str,
    session_id: UUID,
    settings: Settings | None = None,
) -> tuple[str, int]:
    """Issue a signed HS256 JWT access token with DEC-010 claims and return (token, expires_in)."""
    cfg = settings or get_settings()
    now = utc_now()
    expires_in = cfg.access_token_expire_minutes * 60
    exp_dt = now + timedelta(seconds=expires_in)

    payload: dict[str, str | int] = {
        "sub": str(user_id),
        "sys_role": system_role,
        "sid": str(session_id),
        "iat": int(now.timestamp()),
        "exp": int(exp_dt.timestamp()),
    }
    encoded = jwt.encode(payload, cfg.secret_key.get_secret_value(), algorithm=JWT_ALGORITHM)
    return encoded, expires_in


def decode_access_token(
    token: str,
    *,
    settings: Settings | None = None,
) -> AccessTokenClaims:
    """Verify and decode a TaskFlow JWT access token, raising UnauthorizedError on failure."""
    cfg = settings or get_settings()
    try:
        raw_claims = jwt.decode(
            token,
            cfg.secret_key.get_secret_value(),
            algorithms=[JWT_ALGORITHM],
            options={"require": ["sub", "sys_role", "sid", "iat", "exp"]},
        )
        sub_raw = raw_claims.get("sub")
        role_raw = raw_claims.get("sys_role")
        sid_raw = raw_claims.get("sid")
        iat_raw = raw_claims.get("iat")
        exp_raw = raw_claims.get("exp")

        if (
            not isinstance(sub_raw, str)
            or not isinstance(role_raw, str)
            or not isinstance(sid_raw, str)
            or not isinstance(iat_raw, int)
            or not isinstance(exp_raw, int)
        ):
            raise UnauthorizedError(
                "Invalid or expired access token.",
                code="INVALID_ACCESS_TOKEN",
            )

        return AccessTokenClaims(
            user_id=UUID(sub_raw),
            system_role=role_raw,
            session_id=UUID(sid_raw),
            issued_at=iat_raw,
            expires_at=exp_raw,
        )
    except (InvalidTokenError, ValueError) as exc:
        raise UnauthorizedError(
            "Invalid or expired access token.",
            code="INVALID_ACCESS_TOKEN",
        ) from exc


def mask_email(email: str) -> str:
    """Return a privacy-conscious masked representation of an email address (Design.md §9.3)."""
    local, _, domain = email.partition("@")
    if not domain:
        return "***"
    masked_local = f"{local[:1]}***" if len(local) <= 2 else f"{local[:2]}***{local[-1]}"
    return f"{masked_local}@{domain}"
