"""
The Wealth Project - API Gateway Rate Limiter & 90-Day Bureau Refresh Throttle
Parent Legal Entity: J Qube Innovations Private Limited
Phase 2: Rate Limiting & Bureau Refresh Throttle Hooks (Sections 5.1 & 7.4)
"""

import time
from typing import Dict, List, Optional, Tuple, Union
from uuid import UUID
from fastapi import HTTPException, Request, status

from src.redis_cache import (
    BUREAU_THROTTLE_TTL_SECONDS,
    CreditIntelligenceCacheManager,
    RedisKeyHelper,
)


class BureauRefreshThrottledException(HTTPException):
    def __init__(self, remaining_seconds: int, user_id: Union[str, UUID]):
        remaining_days = max(1, remaining_seconds // 86400)
        detail = {
            "error": "BUREAU_REFRESH_THROTTLED",
            "message": f"Bureau soft pull throttled: 90-day statutory cooldown active. Next refresh available in {remaining_days} days.",
            "user_id": str(user_id),
            "throttle_key": RedisKeyHelper.bureau_throttle_key(user_id),
            "cooldown_remaining_seconds": remaining_seconds,
            "cooldown_remaining_days": remaining_days
        }
        super().__init__(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=detail,
            headers={"Retry-After": str(remaining_seconds)}
        )


class BureauThrottleHook:
    """
    Enforces the fast-path 90-day rate limit for bureau soft pulls.
    Utilizes Redis key: bureau:throttle:{user_id} with TTL = 90 days (7,776,000s).
    """

    def __init__(self, cache_manager: Optional[CreditIntelligenceCacheManager] = None):
        self.cache = cache_manager or CreditIntelligenceCacheManager()

    def check_and_enforce_throttle(self, user_id: Union[str, UUID]) -> None:
        """
        Fast-path check: Raises BureauRefreshThrottledException (429) if throttled.
        """
        if self.cache.is_bureau_throttled(user_id):
            key = RedisKeyHelper.bureau_throttle_key(user_id)
            ttl = self.cache.get_ttl(key) or BUREAU_THROTTLE_TTL_SECONDS
            raise BureauRefreshThrottledException(remaining_seconds=ttl, user_id=user_id)

    def record_successful_pull(
        self,
        user_id: Union[str, UUID],
        bureau_source: str = "CIBIL_PDF"
    ) -> str:
        """
        Activates the 90-day lock upon successful bureau soft pull.
        """
        return self.cache.record_bureau_pull(
            user_id=user_id,
            bureau_meta={"source": bureau_source, "pulled_at": time.time()},
            ttl_seconds=BUREAU_THROTTLE_TTL_SECONDS
        )


class SlidingWindowRateLimiter:
    """
    Perimeter in-memory / fast sliding window rate limiter for the API gateway.
    Protects edge endpoints against DDoS, credential stuffing, and brute force.
    """

    def __init__(self, requests_per_window: int = 60, window_seconds: int = 60):
        self.requests_per_window = requests_per_window
        self.window_seconds = window_seconds
        # In-memory sliding window timestamps: key -> list of float timestamps
        self._windows: Dict[str, List[float]] = {}

    def is_rate_limited(self, identifier: str) -> Tuple[bool, int]:
        """
        Returns (is_limited, retry_after_seconds).
        Cleans expired timestamps outside the sliding window.
        """
        now = time.time()
        cutoff = now - self.window_seconds

        timestamps = self._windows.get(identifier, [])
        # Retain only timestamps within active window
        valid_timestamps = [t for t in timestamps if t > cutoff]

        if len(valid_timestamps) >= self.requests_per_window:
            oldest = valid_timestamps[0]
            retry_after = max(1, int(self.window_seconds - (now - oldest)))
            self._windows[identifier] = valid_timestamps
            return True, retry_after

        valid_timestamps.append(now)
        self._windows[identifier] = valid_timestamps
        return False, 0
