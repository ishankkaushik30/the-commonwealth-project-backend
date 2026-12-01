"""
The Wealth Project - Session Authentication, JWT & Guest Context Engine
Parent Legal Entity: J Qube Innovations Private Limited
Phase 2: Authentication, Locale & Guest Mode Middleware (Section 8)
"""

import os
import time
from datetime import datetime, timedelta, timezone
from typing import Optional, Union
from uuid import UUID, uuid4
import jwt
from pydantic import BaseModel, Field


# JWT Configuration Baseline
JWT_SECRET_KEY = os.getenv("SESSION_JWT_SECRET", "J_QUBE_INNOVATIONS_JWT_SECRET_KEY_2026_SOVEREIGN")
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_MINUTES = 60 * 24  # 24 hours


class AuthContext(BaseModel):
    """
    Unified security context representing either an authenticated user or an ephemeral guest.
    """
    is_authenticated: bool
    is_guest: bool
    user_id: Optional[UUID] = None
    guest_session_id: Optional[UUID] = None
    role: str = Field(default="user")
    locale: str = Field(default="en")
    issued_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def identity_identifier(self) -> str:
        """Returns string representation of the active identity."""
        if self.is_authenticated and self.user_id:
            return str(self.user_id)
        if self.is_guest and self.guest_session_id:
            return f"guest:{self.guest_session_id}"
        return "anonymous"


class JwtTokenHelper:
    """Helper methods for generating and verifying session JWTs."""

    @classmethod
    def create_session_jwt(
        cls,
        user_id: Union[str, UUID],
        role: str = "user",
        expires_delta: Optional[timedelta] = None,
        secret_key: str = JWT_SECRET_KEY
    ) -> str:
        """Creates a signed session JWT for an authenticated user."""
        uid_str = str(user_id)
        exp_delta = expires_delta or timedelta(minutes=JWT_EXPIRATION_MINUTES)
        now = datetime.now(timezone.utc)
        payload = {
            "sub": uid_str,
            "role": role,
            "iat": int(now.timestamp()),
            "exp": int((now + exp_delta).timestamp()),
            "iss": "the-wealth-project:j-qube"
        }
        return jwt.encode(payload, secret_key, algorithm=JWT_ALGORITHM)

    @classmethod
    def decode_and_verify_jwt(
        cls,
        token: str,
        secret_key: str = JWT_SECRET_KEY
    ) -> dict:
        """
        Verifies session JWT signature and expiration.
        Raises jwt.PyJWTError on invalid, expired, or tampered token.
        """
        return jwt.decode(
            token,
            secret_key,
            algorithms=[JWT_ALGORITHM],
            issuer="the-wealth-project:j-qube"
        )


def extract_bearer_token(auth_header: Optional[str]) -> Optional[str]:
    """Extracts raw bearer token from 'Authorization: Bearer <token>' header."""
    if not auth_header:
        return None
    parts = auth_header.strip().split()
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1]
    return None
