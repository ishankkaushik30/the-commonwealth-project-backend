"""
CORS Middleware Unit & Preflight Verification Tests
Parent Legal Entity: J Qube Innovations Private Limited
"""

import pytest
from fastapi.testclient import TestClient
from src.gateway import create_gateway_app


@pytest.fixture
def client():
    app = create_gateway_app()
    return TestClient(app)


def test_cors_preflight_localhost(client):
    headers = {
        "Origin": "http://localhost:5173",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "authorization,content-type,accept-language,x-guest-session-id",
    }
    response = client.options("/api/v1/credit-cards/mad-debt-trap", headers=headers)
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert response.headers.get("access-control-allow-credentials") == "true"
    allow_methods = response.headers.get("access-control-allow-methods", "")
    for method in ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]:
        assert method in allow_methods
    allow_headers = response.headers.get("access-control-allow-headers", "").lower()
    for header in ["authorization", "content-type", "accept-language", "x-guest-session-id"]:
        assert header in allow_headers


def test_cors_preflight_127_0_0_1(client):
    headers = {
        "Origin": "http://127.0.0.1:5173",
        "Access-Control-Request-Method": "GET",
        "Access-Control-Request-Headers": "accept-language,x-guest-session-id",
    }
    response = client.options("/api/v1/credit-cards/onboarding-gate", headers=headers)
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://127.0.0.1:5173"
    assert response.headers.get("access-control-allow-credentials") == "true"


def test_cors_actual_request_headers(client):
    headers = {
        "Origin": "http://localhost:5173",
        "Accept-Language": "en",
    }
    response = client.get("/api/v1/health", headers=headers)
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert response.headers.get("access-control-allow-credentials") == "true"


def test_cors_unauthorized_origin_rejected(client):
    headers = {
        "Origin": "http://malicious-site.com",
        "Access-Control-Request-Method": "POST",
    }
    response = client.options("/api/v1/credit-cards/mad-debt-trap", headers=headers)
    assert response.headers.get("access-control-allow-origin") is None
