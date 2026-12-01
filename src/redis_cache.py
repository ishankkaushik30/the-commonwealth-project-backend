"""
The Wealth Project - Redis Caching Architecture & Invalidation Engine
Parent Legal Entity: J Qube Innovations Private Limited
Phase 1: Foundation, Indian Data Sovereignty & Redis Caching
"""

import json
from typing import Any, Dict, Optional, Union
from uuid import UUID


# ==============================================================================
# REDIS TTL CONSTANTS & KEY SPECIFICATIONS
# ==============================================================================

# 1. Card Catalog Cache
# Key Pattern: catalog:cards:v{ver}
# TTL: 6 Hours (21,600 Seconds)
CATALOG_CARDS_KEY_PREFIX = "catalog:cards:v"
CATALOG_CARDS_TTL_SECONDS = 3600 * 6  # 21,600 seconds (6 hours)

# 2. Pseudonymized Credit Diagnostics Cache
# Key Pattern: user:cc_diag:{anon_user_token}
# TTL: 30 Minutes (1,800 Seconds)
# Invalidation Triggers: Card CRUD, Monthly Spend Profile Update
USER_CC_DIAG_KEY_PREFIX = "user:cc_diag:"
USER_CC_DIAG_TTL_SECONDS = 1800  # 30 minutes

# 3. Bureau Soft Pull Throttle
# Key Pattern: bureau:throttle:{user_id}
# TTL: 90 Days (7,776,000 Seconds)
BUREAU_THROTTLE_KEY_PREFIX = "bureau:throttle:"
BUREAU_THROTTLE_TTL_SECONDS = 90 * 86400  # 7,776,000 seconds (90 days)


class RedisKeyHelper:
    """Helper methods for generating strictly formatted Redis keys."""

    @staticmethod
    def catalog_cards_key(version: Union[int, str] = 1) -> str:
        """Generates key for credit card catalog version: catalog:cards:v{ver}"""
        return f"{CATALOG_CARDS_KEY_PREFIX}{version}"

    @staticmethod
    def user_credit_diagnostics_key(anon_user_token: Union[str, UUID]) -> str:
        """Generates key for user credit diagnostics: user:cc_diag:{anon_user_token}"""
        return f"{USER_CC_DIAG_KEY_PREFIX}{str(anon_user_token).lower()}"

    @staticmethod
    def bureau_throttle_key(user_id: Union[str, UUID]) -> str:
        """Generates key for bureau soft pull rate-limiting: bureau:throttle:{user_id}"""
        return f"{BUREAU_THROTTLE_KEY_PREFIX}{str(user_id).lower()}"


class CreditIntelligenceCacheManager:
    """
    Manages Redis caching, serialization, and invalidation rules for Tab 4B
    and Credit Diagnostics under sovereign Indian residency.
    Supports in-memory mock backend or live Redis client.
    """

    def __init__(self, redis_client: Optional[Any] = None):
        self._client = redis_client
        self._mock_store: Dict[str, Any] = {}
        self._mock_ttls: Dict[str, int] = {}

    # -------------------------------------------------------------------------
    # Card Catalog Caching (TTL: 6 Hours)
    # -------------------------------------------------------------------------
    def get_card_catalog(self, version: Union[int, str] = 1) -> Optional[Dict[str, Any]]:
        """Retrieves cached card catalog or returns None on miss."""
        key = RedisKeyHelper.catalog_cards_key(version)
        if self._client:
            raw = self._client.get(key)
            return json.loads(raw) if raw else None
        return self._mock_store.get(key)

    def set_card_catalog(
        self,
        catalog_payload: Dict[str, Any],
        version: Union[int, str] = 1,
        ttl_seconds: int = CATALOG_CARDS_TTL_SECONDS
    ) -> str:
        """Caches card catalog with 6-hour TTL."""
        key = RedisKeyHelper.catalog_cards_key(version)
        if self._client:
            self._client.setex(key, ttl_seconds, json.dumps(catalog_payload, default=str))
        else:
            self._mock_store[key] = catalog_payload
            self._mock_ttls[key] = ttl_seconds
        return key

    # -------------------------------------------------------------------------
    # User Credit Diagnostics Caching (TTL: 30 Minutes)
    # -------------------------------------------------------------------------
    def get_user_credit_diagnostics(
        self,
        anon_user_token: Union[str, UUID]
    ) -> Optional[Dict[str, Any]]:
        """Retrieves cached pseudonymous diagnostics for Tab 4B."""
        key = RedisKeyHelper.user_credit_diagnostics_key(anon_user_token)
        if self._client:
            raw = self._client.get(key)
            return json.loads(raw) if raw else None
        return self._mock_store.get(key)

    def set_user_credit_diagnostics(
        self,
        anon_user_token: Union[str, UUID],
        diagnostics_payload: Dict[str, Any],
        ttl_seconds: int = USER_CC_DIAG_TTL_SECONDS
    ) -> str:
        """Caches user credit diagnostics with 30-minute TTL."""
        key = RedisKeyHelper.user_credit_diagnostics_key(anon_user_token)
        if self._client:
            self._client.setex(key, ttl_seconds, json.dumps(diagnostics_payload, default=str))
        else:
            self._mock_store[key] = diagnostics_payload
            self._mock_ttls[key] = ttl_seconds
        return key

    def invalidate_user_credit_diagnostics(
        self,
        anon_user_token: Union[str, UUID]
    ) -> bool:
        """
        Invalidates diagnostic cache on card CRUD or spend profile update.
        Ensures immediate consistency for Tab 4B recommendations.
        """
        key = RedisKeyHelper.user_credit_diagnostics_key(anon_user_token)
        if self._client:
            return bool(self._client.delete(key))
        if key in self._mock_store:
            del self._mock_store[key]
            self._mock_ttls.pop(key, None)
            return True
        return False

    # -------------------------------------------------------------------------
    # Bureau Soft Pull Throttling (TTL: 90 Days)
    # -------------------------------------------------------------------------
    def is_bureau_throttled(self, user_id: Union[str, UUID]) -> bool:
        """
        Checks whether bureau soft pull is throttled within 90-day statutory window.
        Returns True if throttled (active lock), False if allowed.
        """
        key = RedisKeyHelper.bureau_throttle_key(user_id)
        if self._client:
            return bool(self._client.exists(key))
        return key in self._mock_store

    def record_bureau_pull(
        self,
        user_id: Union[str, UUID],
        bureau_meta: Optional[Dict[str, Any]] = None,
        ttl_seconds: int = BUREAU_THROTTLE_TTL_SECONDS
    ) -> str:
        """
        Sets a 90-day rate limit lock for user bureau soft pulls.
        """
        key = RedisKeyHelper.bureau_throttle_key(user_id)
        payload = bureau_meta or {"pulled": True}
        if self._client:
            self._client.setex(key, ttl_seconds, json.dumps(payload, default=str))
        else:
            self._mock_store[key] = payload
            self._mock_ttls[key] = ttl_seconds
        return key

    def get_ttl(self, key: str) -> Optional[int]:
        """Returns the TTL remaining for testing or monitoring."""
        if self._client:
            return self._client.ttl(key)
        return self._mock_ttls.get(key)
