"""
The Wealth Project - Guest Mode & Zero-Write Enforcement Guard
Parent Legal Entity: J Qube Innovations Private Limited
Phase 2: Authentication, Locale & Guest Mode Middleware (Section 8)
"""

from typing import Optional, Set
from uuid import UUID, uuid4
from fastapi import HTTPException, status
from src.auth import AuthContext

MUTATING_METHODS: Set[str] = {"POST", "PUT", "PATCH", "DELETE"}

# Protected user-data path prefixes where persistent writes are prohibited for guests
PERSISTENT_USER_WRITE_PREFIXES: Set[str] = {
    "/api/v1/diagnostics",
    "/api/v1/bureau",
    "/api/v1/vault",
    "/api/v1/user",
    "/api/v1/profile/credit-score/cibil-pdf"
}


def parse_guest_session_header(guest_header: Optional[str]) -> Optional[UUID]:
    """
    Parses and validates ephemeral X-Guest-Session-Id header.
    Accepts raw UUID or 'guest_' prefixed UUID.
    Returns UUID if valid, or None.
    """
    if not guest_header or not guest_header.strip():
        return None
    raw = guest_header.strip()
    if raw.lower().startswith("guest_"):
        raw = raw[6:]
    try:
        return UUID(raw)
    except ValueError:
        return None


class GuestWriteProtectionViolation(HTTPException):
    def __init__(self, detail: str = "Guest Mode: Persistent writes to user tables are strictly prohibited for guest sessions. Please authenticate."):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail
        )


def enforce_guest_zero_write_policy(auth_context: AuthContext, method: str, path: str) -> None:
    """
    Enforces Zero-Write policy for Guest Mode requests.
    Raises GuestWriteProtectionViolation (403 Forbidden) if a guest attempts any mutating operation
    on persistent user tables or diagnostic ingestion routes.
    """
    if not auth_context.is_guest:
        return

    upper_method = method.upper()
    if upper_method in MUTATING_METHODS:
        # Check if the target route attempts to persist or mutate user records
        for prefix in PERSISTENT_USER_WRITE_PREFIXES:
            if path.startswith(prefix):
                raise GuestWriteProtectionViolation(
                    f"Guest Mode: Persistent writes to '{path}' are strictly prohibited for guest sessions. Please authenticate."
                )
