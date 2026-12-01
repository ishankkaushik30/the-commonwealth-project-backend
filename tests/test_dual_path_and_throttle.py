"""
Phase 2 Unit Tests: Dual-Path Ingress Routing, Anon User Token Mapping & 90-Day Bureau Throttle
Parent Legal Entity: J Qube Innovations Private Limited
"""

import uuid
import pytest
from fastapi.testclient import TestClient

from src.auth import JwtTokenHelper
from src.dual_path_router import DualPathRouter
from src.gateway import create_gateway_app
from src.rate_limiter import (
    BureauRefreshThrottledException,
    BureauThrottleHook,
    SlidingWindowRateLimiter,
)
from src.redis_cache import (
    BUREAU_THROTTLE_TTL_SECONDS,
    CreditIntelligenceCacheManager,
    RedisKeyHelper,
)


def test_one_way_anon_token_mapping():
    router = DualPathRouter()
    user_id = uuid.uuid4()

    token1 = router.token_manager.generate_anon_token(user_id)
    token2 = router.token_manager.generate_anon_token(user_id)

    # Deterministic mapping for identical user_id
    assert token1 == token2
    assert isinstance(token1, uuid.UUID)

    # Distinct user gets distinct pseudonymous token
    other_user = uuid.uuid4()
    assert router.token_manager.generate_anon_token(other_user) != token1


def test_dual_path_router_separation():
    router = DualPathRouter()
    user_id = uuid.uuid4()
    raw_cibil_pdf = b"%PDF-1.4 simulated confidential CIBIL report bytes"
    raw_pan = "ABCDE1234F"
    raw_dob = "1990-01-01"

    financial_signals = {
        "full_name": "Ishan Sharma",
        "mobile": "+919876543210",
        "credit_score": 780,
        "active_cards_count": 3,
        "total_credit_limit": 600000.0,
        "total_outstanding": 45000.0
    }

    vault_pkt, diag_pkt = router.process_bureau_ingestion(
        user_id=user_id,
        raw_bureau_payload=raw_cibil_pdf,
        bureau_source="CIBIL_PDF",
        raw_pan=raw_pan,
        raw_dob=raw_dob,
        extracted_financial_signals=financial_signals
    )

    # -------------------------------------------------------------------------
    # Verify Path 1 (pii_vault): Raw PII is AES-256 Encrypted
    # -------------------------------------------------------------------------
    assert vault_pkt.bureau_artifact is not None
    assert vault_pkt.bureau_artifact.user_id == user_id
    assert isinstance(vault_pkt.bureau_artifact.raw_payload_encrypted, bytes)
    # Ensure ciphertext is not plaintext
    assert raw_cibil_pdf not in vault_pkt.bureau_artifact.raw_payload_encrypted

    assert vault_pkt.user_identity is not None
    assert vault_pkt.user_identity.user_id == user_id
    assert len(vault_pkt.user_identity.pan_hash) == 64
    assert raw_pan.encode() not in vault_pkt.user_identity.pan_encrypted

    # Decrypt verification using crypto engine
    decrypted_pan = router.crypto.decrypt_str(vault_pkt.user_identity.pan_encrypted)
    assert decrypted_pan == raw_pan

    # -------------------------------------------------------------------------
    # Verify Path 2 (credit_diagnostics): Strictly Scrubbed, Zero PII
    # -------------------------------------------------------------------------
    assert diag_pkt.contains_zero_pii is True
    assert diag_pkt.anon_user_token == router.token_manager.generate_anon_token(user_id)
    assert diag_pkt.anon_user_token != user_id

    # Prohibited PII stripped from diagnostics
    assert "full_name" not in diag_pkt.scrubbed_diagnostics
    assert "mobile" not in diag_pkt.scrubbed_diagnostics

    # Safe financial metrics preserved
    assert diag_pkt.scrubbed_diagnostics["credit_score"] == 780
    assert diag_pkt.scrubbed_diagnostics["total_credit_limit"] == 600000.0


def test_bureau_90_day_throttle_hook():
    cache = CreditIntelligenceCacheManager()
    hook = BureauThrottleHook(cache)
    user_id = uuid.uuid4()

    # Initially unlocked
    assert cache.is_bureau_throttled(user_id) is False

    # First pull succeeds and sets 90-day lock
    hook.record_successful_pull(user_id, "CIBIL_PDF")
    assert cache.is_bureau_throttled(user_id) is True
    key = RedisKeyHelper.bureau_throttle_key(user_id)
    assert cache.get_ttl(key) == BUREAU_THROTTLE_TTL_SECONDS
    assert cache.get_ttl(key) == 90 * 86400

    # Second pull within 90 days raises BureauRefreshThrottledException (429)
    with pytest.raises(BureauRefreshThrottledException) as exc_info:
        hook.check_and_enforce_throttle(user_id)

    assert exc_info.value.status_code == 429
    detail = exc_info.value.detail
    assert detail["error"] == "BUREAU_REFRESH_THROTTLED"
    assert detail["cooldown_remaining_days"] == 90


def test_gateway_bureau_refresh_endpoint_throttle_lifecycle():
    cache = CreditIntelligenceCacheManager()
    app = create_gateway_app(cache_manager=cache)
    client = TestClient(app)

    user_id = uuid.uuid4()
    token = JwtTokenHelper.create_session_jwt(user_id=user_id)

    payload = {
        "raw_payload": "CIBIL_SCORE_795_REPORT",
        "bureau_source": "CIBIL_PDF",
        "pan": "ABCDE1234F",
        "dob": "1990-05-15",
        "financial_signals": {
            "credit_score": 795,
            "total_limit": 500000
        }
    }

    # First request: Successful refresh and dual-path routing
    res1 = client.post(
        "/api/v1/bureau/refresh",
        headers={"Authorization": f"Bearer {token}"},
        json=payload
    )
    assert res1.status_code == 200
    data1 = res1.json()
    assert data1["status"] == "SUCCESS"
    assert data1["cooldown_days"] == 90
    assert "anon_user_token" in data1

    # Second request immediately following: Blocked with HTTP 429 Too Many Requests
    res2 = client.post(
        "/api/v1/bureau/refresh",
        headers={"Authorization": f"Bearer {token}"},
        json=payload
    )
    assert res2.status_code == 429
    data2 = res2.json()
    assert data2["detail"]["error"] == "BUREAU_REFRESH_THROTTLED"
    assert data2["detail"]["cooldown_remaining_days"] == 90
    assert "Retry-After" in res2.headers


def test_perimeter_sliding_window_rate_limiter():
    limiter = SlidingWindowRateLimiter(requests_per_window=3, window_seconds=60)
    user_id = "test_user_rate_limit"

    # First 3 requests allowed
    assert limiter.is_rate_limited(user_id)[0] is False
    assert limiter.is_rate_limited(user_id)[0] is False
    assert limiter.is_rate_limited(user_id)[0] is False

    # 4th request rate-limited
    is_limited, retry_after = limiter.is_rate_limited(user_id)
    assert is_limited is True
    assert retry_after > 0
