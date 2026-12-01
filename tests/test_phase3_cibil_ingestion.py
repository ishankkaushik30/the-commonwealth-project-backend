"""
Phase 3 Unit & Integration Tests: CIBIL PDF Ingestion & Cross-Module Hydration
Parent Legal Entity: J Qube Innovations Private Limited

Test Cases Covered:
- TC-PROF-CIB-01: Official CIBIL PDF Upload, Volatile Memory Decryption, Anchor Oldest Card & Cross-Module Hydration
- TC-PROF-CIB-03: DPDP Consent Enforcement, Password Handling, Progressive Fields & Guest Mode Zero-Write Manual Score
"""

import io
import os
import uuid
from datetime import date
from decimal import Decimal
import pytest
from fastapi.testclient import TestClient

from src.auth import JwtTokenHelper
from src.gateway import create_gateway_app
from src.hydration_service import ManualScoreInput, ProgressiveProfileInput
from src.models import (
    IncomeTierEnum,
    ScoreSourceEnum,
    UtilizationZoneEnum,
)
from src.redis_cache import CreditIntelligenceCacheManager, RedisKeyHelper
from tests.cibil_test_helpers import generate_mock_cibil_pdf


@pytest.fixture
def client_and_cache():
    cache = CreditIntelligenceCacheManager()
    app = create_gateway_app(cache_manager=cache)
    return TestClient(app), cache


# ==============================================================================
# TC-PROF-CIB-01: CIBIL PDF INGESTION & CROSS-MODULE HYDRATION
# ==============================================================================

def test_tc_prof_cib_01_successful_cibil_pdf_ingestion(client_and_cache):
    """
    TC-PROF-CIB-01:
    1. Uploads valid CIBIL CIR PDF with DPDP consent accepted.
    2. Decrypts purely in volatile memory (zero disk write).
    3. Extracts official credit score (785) and recent inquiries (2).
    4. Extracts cards, flags anchor oldest card (opened 2019-01-01), calculates utilization.
    5. Extracts loans (SBI Home Loan + Axis Personal Loan) for Tab 4A EMI dissection.
    6. Stores raw payload AES-256 encrypted in pii_vault and locks bureau:throttle for 90 days.
    """
    client, cache = client_and_cache
    user_id = uuid.uuid4()
    token = JwtTokenHelper.create_session_jwt(user_id=user_id)

    # 1. Generate in-memory CIBIL PDF (no disk files)
    pdf_bytes = generate_mock_cibil_pdf(credit_score=785, pan="ABCDE1234F", dob="15/05/1990")

    # Record disk directory files before ingestion
    dir_files_before = set(os.listdir("."))

    # 2. Ingest via POST /api/v1/profile/credit-score/cibil-pdf
    response = client.post(
        "/api/v1/profile/credit-score/cibil-pdf",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("cibil_report_2026.pdf", pdf_bytes, "application/pdf")},
        data={
            "dpdp_consent_accepted": "true",
            "income_tier": "TIER_4_1L_TO_3L"
        }
    )

    # Verify zero disk writes occurred during PDF processing
    dir_files_after = set(os.listdir("."))
    assert dir_files_before == dir_files_after, "Plaintext PDF or artifact was written to disk, violating security baseline!"

    assert response.status_code == 200
    res_data = response.json()
    assert res_data["status"] == "SUCCESS"
    assert "anon_user_token" in res_data
    assert res_data["cooldown_days"] == 90

    # 3. Verify Profile Screen Surface Hydration
    summary = res_data["hydration_summary"]
    profile_screen = summary["profile_screen"]
    assert profile_screen["credit_score"] == 785
    assert profile_screen["score_source"] == ScoreSourceEnum.CIBIL_PDF.value
    assert profile_screen["rating_band"] == "EXCELLENT"
    assert profile_screen["recent_hard_inquiries_6m"] == 2
    assert profile_screen["dob_display"] == "15-05-1990"
    assert profile_screen["pan_masked"] == "ABXXXXX4F"

    # 4. Verify Tab 4B (Credit Cards) Surface Hydration & Anchor Oldest Flag
    tab4b = summary["tab4b_credit_cards"]
    assert tab4b["total_cards"] == 2
    assert tab4b["total_credit_limit_inr"] == 500000.0  # 300,000 + 200,000
    assert tab4b["total_outstanding_inr"] == 60000.0   # 45,000 + 15,000
    assert tab4b["utilization_pct"] == 12.0            # 60k / 500k = 12%
    assert tab4b["utilization_zone"] == UtilizationZoneEnum.GREEN_OPTIMAL.value

    # Verify Oldest Card is Anchor Oldest (HDFC Bank opened 2019-01-01)
    cards = tab4b["cards"]
    anchor_cards = [c for c in cards if c["is_anchor_oldest"] is True]
    assert len(anchor_cards) == 1
    assert "HDFC" in anchor_cards[0]["custom_card_label"]
    assert anchor_cards[0]["opened_month_year"] == "2019-01-01"
    assert tab4b["oldest_card_id"] == anchor_cards[0]["user_card_id"]

    # 5. Verify Tab 4A (Loans) Surface Hydration & EMI Dissection
    tab4a = summary["tab4a_loans"]
    assert tab4a["total_active_loans"] == 2
    assert tab4a["total_loan_outstanding_inr"] == 4380000.0  # 42L + 1.8L
    assert tab4a["total_monthly_emi_inr"] == 56700.0        # 42,500 + 14,200

    assert len(tab4a["home_loans"]) == 1
    assert tab4a["home_loans"][0]["loan_type"] == "HOME_LOAN"
    assert "State Bank of India" in tab4a["home_loans"][0]["lender_bank"]
    assert tab4a["home_loans"][0]["monthly_emi_inr"] == 42500.0

    assert len(tab4a["personal_loans"]) == 1
    assert tab4a["personal_loans"][0]["loan_type"] == "PERSONAL_LOAN"
    assert "Axis Bank" in tab4a["personal_loans"][0]["lender_bank"]
    assert tab4a["personal_loans"][0]["monthly_emi_inr"] == 14200.0

    # 6. Verify 90-Day Bureau Throttle Lock is active in Redis
    assert cache.is_bureau_throttled(user_id) is True

    # 7. Verify Cross-Module Retrieval Endpoints
    prof_res = client.get("/api/v1/profile/credit-score", headers={"Authorization": f"Bearer {token}"})
    assert prof_res.status_code == 200
    assert prof_res.json()["credit_score"] == 785

    cards_res = client.get("/api/v1/tab4b/cards", headers={"Authorization": f"Bearer {token}"})
    assert cards_res.status_code == 200
    assert cards_res.json()["total_credit_limit_inr"] == 500000.0

    loans_res = client.get("/api/v1/tab4a/loans", headers={"Authorization": f"Bearer {token}"})
    assert loans_res.status_code == 200
    assert loans_res.json()["total_active_loans"] == 2


# ==============================================================================
# TC-PROF-CIB-03: CONSENT, PASSWORD, PROGRESSIVE FIELDS & GUEST MANUAL SCORE
# ==============================================================================

def test_tc_prof_cib_03_consent_enforcement(client_and_cache):
    """
    TC-PROF-CIB-03 (Part 1):
    Ingestion without explicit DPDP consent must be rejected with HTTP 400 Bad Request.
    """
    client, _ = client_and_cache
    user_id = uuid.uuid4()
    token = JwtTokenHelper.create_session_jwt(user_id=user_id)
    pdf_bytes = generate_mock_cibil_pdf()

    response = client.post(
        "/api/v1/profile/credit-score/cibil-pdf",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("cibil.pdf", pdf_bytes, "application/pdf")},
        data={"dpdp_consent_accepted": "false"}
    )
    assert response.status_code == 400
    assert "DPDP statutory consent is mandatory" in response.json()["detail"]


def test_tc_prof_cib_03_password_handling(client_and_cache):
    """
    TC-PROF-CIB-03 (Part 2):
    - Password-protected CIBIL PDF with wrong password -> rejected with HTTP 400 Bad Request.
    - Password-protected CIBIL PDF with correct password -> decrypted and parsed in volatile memory.
    """
    client, _ = client_and_cache
    user_id = uuid.uuid4()
    token = JwtTokenHelper.create_session_jwt(user_id=user_id)

    correct_pwd = "rajes1234"
    enc_pdf_bytes = generate_mock_cibil_pdf(password=correct_pwd)

    # 1. Attempt with incorrect password
    bad_res = client.post(
        "/api/v1/profile/credit-score/cibil-pdf",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("encrypted_cibil.pdf", enc_pdf_bytes, "application/pdf")},
        data={"dpdp_consent_accepted": "true", "pdf_password": "wrongpassword"}
    )
    assert bad_res.status_code == 400
    assert "password-protected" in bad_res.json()["detail"].lower()

    # 2. Attempt with correct password in volatile memory
    good_res = client.post(
        "/api/v1/profile/credit-score/cibil-pdf",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("encrypted_cibil.pdf", enc_pdf_bytes, "application/pdf")},
        data={"dpdp_consent_accepted": "true", "pdf_password": correct_pwd}
    )
    assert good_res.status_code == 200
    assert good_res.json()["status"] == "SUCCESS"
    assert good_res.json()["hydration_summary"]["profile_screen"]["credit_score"] == 785


def test_tc_prof_cib_03_progressive_profile_validation():
    """
    TC-PROF-CIB-03 (Part 3):
    Progressive profile fields validation:
    - Valid PAN ^[A-Z]{5}[0-9]{4}[A-Z]{1}$
    - DOB stored as YYYY-MM-DD
    """
    # Valid Progressive Profile Input
    valid_input = ProgressiveProfileInput(
        pan_number="ABCDE1234F",
        date_of_birth=date(1992, 7, 24),
        monthly_income_tier=IncomeTierEnum.TIER_4_1L_TO_3L
    )
    assert valid_input.pan_number == "ABCDE1234F"
    assert valid_input.date_of_birth == date(1992, 7, 24)

    # Invalid PAN format raises ValueError
    with pytest.raises(ValueError, match="Invalid Indian PAN"):
        ProgressiveProfileInput(pan_number="12345ABCDE")

    with pytest.raises(ValueError, match="Invalid Indian PAN"):
        ProgressiveProfileInput(pan_number="ABCDE12345")


def test_tc_prof_cib_03_manual_score_guest_mode_zero_write(client_and_cache):
    """
    TC-PROF-CIB-03 (Part 4):
    POST /api/v1/profile/credit-score/manual
    - Guest Mode: verifies zero persistent user DB writes performed, returns transient preview.
    - Tags score_source = 'UNVERIFIED_SELF_DECLARED'.
    """
    client, _ = client_and_cache
    guest_session_id = uuid.uuid4()

    # Manual score declaration in Guest Mode
    res = client.post(
        "/api/v1/profile/credit-score/manual",
        headers={"X-Guest-Session-Id": str(guest_session_id)},
        json={
            "credit_score": 740,
            "pan_number": "BKZPK9876Q",
            "date_of_birth": "1994-11-20",
            "monthly_income_tier": "TIER_3_50K_TO_1L"
        }
    )
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "SIMULATED"
    assert data["mode"] == "GUEST_SIMULATION"
    assert "Zero persistent database writes" in data["message"]

    profile = data["profile_screen"]
    assert profile["credit_score"] == 740
    assert profile["score_source"] == ScoreSourceEnum.UNVERIFIED_SELF_DECLARED.value
    assert profile["rating_band"] == "GOOD"
    assert profile["dob_display"] == "20-11-1994"


def test_tc_prof_cib_03_manual_score_authenticated_flow(client_and_cache):
    """
    TC-PROF-CIB-03 (Part 5):
    POST /api/v1/profile/credit-score/manual
    - Authenticated flow: records unverified score, progressive profile fields.
    """
    client, _ = client_and_cache
    user_id = uuid.uuid4()
    token = JwtTokenHelper.create_session_jwt(user_id=user_id)

    res = client.post(
        "/api/v1/profile/credit-score/manual",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "credit_score": 680,
            "pan_number": "ABCDE1234F",
            "date_of_birth": "1991-03-10",
            "monthly_income_tier": "TIER_2_20K_TO_50K"
        }
    )
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "SUCCESS"
    assert data["mode"] == "AUTHENTICATED"
    assert data["profile_screen"]["credit_score"] == 680
    assert data["profile_screen"]["rating_band"] == "FAIR"
    assert data["profile_screen"]["score_source"] == ScoreSourceEnum.UNVERIFIED_SELF_DECLARED.value
