"""
Unit tests for Redis Caching, Key formatting, and Invalidation Engine.
Phase 1: Foundation, Indian Data Sovereignty & Redis Caching
Parent Legal Entity: J Qube Innovations Private Limited
"""

import uuid
from src.redis_cache import (
    CreditIntelligenceCacheManager,
    RedisKeyHelper,
    CATALOG_CARDS_KEY_PREFIX,
    CATALOG_CARDS_TTL_SECONDS,
    USER_CC_DIAG_KEY_PREFIX,
    USER_CC_DIAG_TTL_SECONDS,
    BUREAU_THROTTLE_KEY_PREFIX,
    BUREAU_THROTTLE_TTL_SECONDS,
)


def test_redis_key_generation_and_ttls():
    anon_token = uuid.uuid4()
    user_id = uuid.uuid4()
    
    # 1. Catalog Cards: catalog:cards:v{ver} (6 Hours / 21,600s)
    cat_key = RedisKeyHelper.catalog_cards_key(version=2)
    assert cat_key == f"catalog:cards:v2"
    assert CATALOG_CARDS_TTL_SECONDS == 3600 * 6
    assert CATALOG_CARDS_TTL_SECONDS == 21600
    
    # 2. User Credit Diagnostics: user:cc_diag:{anon_user_token} (30 Mins / 1,800s)
    diag_key = RedisKeyHelper.user_credit_diagnostics_key(anon_token)
    assert diag_key == f"user:cc_diag:{str(anon_token).lower()}"
    assert USER_CC_DIAG_TTL_SECONDS == 1800
    
    # 3. Bureau Soft Pull Throttle: bureau:throttle:{user_id} (90 Days / 7,776,000s)
    throttle_key = RedisKeyHelper.bureau_throttle_key(user_id)
    assert throttle_key == f"bureau:throttle:{str(user_id).lower()}"
    assert BUREAU_THROTTLE_TTL_SECONDS == 90 * 86400
    assert BUREAU_THROTTLE_TTL_SECONDS == 7776000


def test_cache_manager_card_catalog():
    cache = CreditIntelligenceCacheManager()
    catalog_data = {
        "cards": [
            {"card_id": "HDFC_INFINIA", "bank": "HDFC", "reward_type": "REWARD_POINTS"},
            {"card_id": "AXIS_MAGNUS", "bank": "AXIS", "reward_type": "MILES"}
        ]
    }
    
    cache.set_card_catalog(catalog_data, version=1)
    retrieved = cache.get_card_catalog(version=1)
    assert retrieved == catalog_data
    assert cache.get_ttl(RedisKeyHelper.catalog_cards_key(1)) == CATALOG_CARDS_TTL_SECONDS


def test_cache_manager_user_diagnostics_and_invalidation():
    cache = CreditIntelligenceCacheManager()
    anon_token = uuid.uuid4()
    diag_data = {
        "credit_score": 790,
        "utilization_pct": 14.5,
        "recommendation": "Maintain utilization below 30%"
    }
    
    cache.set_user_credit_diagnostics(anon_token, diag_data)
    assert cache.get_user_credit_diagnostics(anon_token) == diag_data
    assert cache.get_ttl(RedisKeyHelper.user_credit_diagnostics_key(anon_token)) == USER_CC_DIAG_TTL_SECONDS
    
    # Trigger invalidation on Card CRUD / Spend Profile Update
    invalidated = cache.invalidate_user_credit_diagnostics(anon_token)
    assert invalidated is True
    assert cache.get_user_credit_diagnostics(anon_token) is None


def test_cache_manager_bureau_throttling():
    cache = CreditIntelligenceCacheManager()
    user_id = uuid.uuid4()
    
    # Initially not throttled
    assert cache.is_bureau_throttled(user_id) is False
    
    # Record soft pull -> 90 days lock set
    cache.record_bureau_pull(user_id, {"source": "CIBIL_PDF"})
    assert cache.is_bureau_throttled(user_id) is True
    assert cache.get_ttl(RedisKeyHelper.bureau_throttle_key(user_id)) == BUREAU_THROTTLE_TTL_SECONDS
