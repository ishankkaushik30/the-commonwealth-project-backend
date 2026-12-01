"""
Phase 2 Unit Tests: Auth Middleware, Locale Negotiation & Guest Mode Zero-Write Enforcement
Parent Legal Entity: J Qube Innovations Private Limited
"""

import uuid
from datetime import timedelta
import pytest
from fastapi.testclient import TestClient

from src.auth import JwtTokenHelper
from src.gateway import create_gateway_app
from src.localization import parse_accept_language
from src.redis_cache import CreditIntelligenceCacheManager


@pytest.fixture
def client():
    cache = CreditIntelligenceCacheManager()
    app = create_gateway_app(cache_manager=cache)
    return TestClient(app)


def test_locale_header_negotiation():
    # 'en' variants
    assert parse_accept_language("en") == "en"
    assert parse_accept_language("en-US,en;q=0.9") == "en"
    assert parse_accept_language("en-GB") == "en"

    # 'hi' variants
    assert parse_accept_language("hi") == "hi"
    assert parse_accept_language("hi-IN,hi;q=0.9") == "hi"
    assert parse_accept_language("hi;q=1.0,en;q=0.5") == "hi"

    # Fallback to 'en' when unsupported language supplied
    assert parse_accept_language("fr-FR,fr;q=0.9") == "en"
    assert parse_accept_language("de") == "en"
    assert parse_accept_language(None) == "en"
    assert parse_accept_language("") == "en"


def test_health_endpoint_and_security_headers(client):
    response = client.get("/api/v1/health", headers={"Accept-Language": "hi"})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "HEALTHY"
    assert data["entity"] == "J Qube Innovations Private Limited"
    assert data["sovereignty_region"] == "ap-south-1"

    # Security Headers
    assert response.headers["Content-Language"] == "hi"
    assert "max-age=63072000" in response.headers["Strict-Transport-Security"]
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["X-Sovereignty-Region"] == "ap-south-1"


def test_jwt_auth_success(client):
    user_id = uuid.uuid4()
    token = JwtTokenHelper.create_session_jwt(user_id=user_id, role="premium_user")

    # Protected endpoint call
    response = client.post(
        "/api/v1/diagnostics/cards",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "issuer": "HDFC",
            "card_name": "Regalia Gold",
            "credit_limit": 300000
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "CREATED"
    assert "anon_user_token" in data


def test_jwt_auth_missing_token_on_protected_endpoint(client):
    # Calling protected endpoint without token returns 401
    response = client.post(
        "/api/v1/diagnostics/cards",
        json={"issuer": "HDFC", "credit_limit": 100000}
    )
    assert response.status_code == 401
    assert "Authentication required" in response.json()["detail"]


def test_jwt_auth_expired_token(client):
    user_id = uuid.uuid4()
    # Create expired token
    expired_token = JwtTokenHelper.create_session_jwt(
        user_id=user_id,
        expires_delta=timedelta(seconds=-10)
    )

    response = client.post(
        "/api/v1/diagnostics/cards",
        headers={"Authorization": f"Bearer {expired_token}"},
        json={"issuer": "HDFC"}
    )
    assert response.status_code == 401
    assert "Session authentication failed" in response.json()["detail"]


def test_guest_mode_read_allowed(client):
    guest_session_id = uuid.uuid4()
    # Guest GET request on diagnostics cards is allowed (read-only simulation)
    response = client.get(
        "/api/v1/diagnostics/cards",
        headers={"X-Guest-Session-Id": str(guest_session_id)}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["mode"] == "GUEST_SIMULATION"
    assert data["guest_session_id"] == str(guest_session_id)


def test_guest_mode_zero_write_enforcement(client):
    guest_session_id = uuid.uuid4()

    # Guest POST request attempting to persist a card must be blocked with 403 Forbidden
    response = client.post(
        "/api/v1/diagnostics/cards",
        headers={"X-Guest-Session-Id": str(guest_session_id)},
        json={
            "issuer": "SBI",
            "card_name": "SBI Cashback",
            "credit_limit": 150000
        }
    )
    assert response.status_code == 403
    assert "Guest Mode: Persistent writes" in response.json()["detail"]

    # Guest POST request to bureau refresh must be blocked with 403 Forbidden
    response_bureau = client.post(
        "/api/v1/bureau/refresh",
        headers={"X-Guest-Session-Id": str(guest_session_id)},
        json={"raw_payload": "CIBIL_REPORT"}
    )
    assert response_bureau.status_code == 403
    assert "Guest Mode: Persistent writes" in response_bureau.json()["detail"]
