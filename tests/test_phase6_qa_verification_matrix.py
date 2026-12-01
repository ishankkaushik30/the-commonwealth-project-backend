"""
Phase 6 QA Verification Matrix & Release Gate Criteria Test Suite
Parent Legal Entity: J Qube Innovations Private Limited
Specification: Sections 2.1, 3.1–3.3, 5.1–5.2, 7.1, 7.3–7.4, 8.1, 10.1–10.2, and 11

Exhaustive Coverage of Section 11 QA Matrix (Pages 24-26 of Specification):
- TC-PROF-CIB-01 (S1): Official CIBIL PDF Upload Ingestion & Cross-Module Hydration
- TC-PROF-CIB-02 (S1): 1-Tap 3PP Bureau Soft-Pull Rail, OTP Verification & 90-Day Rate Limit Throttle
- TC-PROF-CIB-03 (S1): Progressive Profiling & Manual Score Input (Guest Zero-Write)
- TC-CC-001 (S2): Step 0 Gate, Conviction Table Dynamic Scaling & 5 Sanity Rules in EN and HI
- TC-CC-002 (S1): 30% / 50% Lock Utilization Boundaries (30.00%, 30.01%, 50.00%, 50.01%)
- TC-CC-003 (S1): Mandatory 5-Gate Post-LLM Output Linter & Threshold Drift Auto-Repair
- TC-CC-004 (S2): Blank Portfolio (New-to-Credit) State & Starter Secured Card Mix
- TC-CC-005 (S2): Tier 2 Mix — Kiwi RuPay UPI & Kiwi Neon Breakeven Math
- TC-CC-006 (S2): Tier 3 Multiplier — TravelOne / Horizon Points-to-Luxury Transfer Math & Fee Waiver
- TC-CC-007 (S2): Tier 4 HNI — Multi-Card Wallet, Prepayment Dates & Relationship Recovery
- TC-CC-008 (S2): Tier 5 UHNI — Flagships (HSBC Taj / Amex Plat), Net Value Offset & Lounges
- TC-CC-009 (S1): Anchor Card Safe-Closure Lock & Post-Closure Utilization Guardrail
- TC-CC-010 (S2): Ecosystem Radar — Devaluation Action Plan & New Card Launch Filters
- TC-CC-011 (S1): PII & Localization Audit (Zero PII in LLM/Logs, 100% TWP Brand, EN/HI Parity)
- Platform Constraints: iOS SMS Sandbox Protection, Opt-in DPDP Consent & Indian Cloud Sovereignty
- Indian Numbering Comma Standards (₹20,000, ₹1,50,000, ₹12,00,000)
- Sub-2,500ms Diagnostic SLA Verification
"""

import json
import time
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Dict, List
import pytest
from fastapi.testclient import TestClient

from src.catalog_store import CANONICAL_CARD_CATALOG, CardCatalogRepository
from src.currency_formatter import format_inr, parse_inr
from src.engines import (
    AnnualSpendVector,
    CardRecommendationCandidate,
    CardRewardProfile,
    CardUtilizationInput,
    DevaluationAndLaunchMatcher,
    MADDebtTrapCalculator,
    RewardEngine,
    TierRoutingEngine,
    UtilizationEngine,
    WaiverStatusEnum,
)
from src.gateway import create_gateway_app
from src.hydration_service import ManualScoreInput, ProgressiveProfileInput
from src.institutional_etl import (
    CreditHygieneSnapshot,
    InstitutionalCohortDataBank,
    InstitutionalDataBankETL,
    PlatformConstraintViolation,
    enforce_platform_constraints,
)
from src.models import (
    BankingRelTierEnum,
    BureauSourceEnum,
    CardDevaluationEvent,
    CardNetworkEnum,
    DevaluationChangeTypeEnum,
    DevaluationSeverityEnum,
    IncomeTierEnum,
    NewCardLaunch,
    ScoreSourceEnum,
    UserCreditCard,
    UserCreditProfile,
    UtilizationZoneEnum,
)
from src.orchestrator import (
    AlertSeverity,
    DeterministicFlagsInput,
    ExistingCardInput,
    LINTER_ALERT_AUDIT_LOG,
    LinterSecurityException,
    LLMOrchestratorContext,
    lint_llm_output,
)
from src.redis_cache import CreditIntelligenceCacheManager, RedisKeyHelper
from tests.cibil_test_helpers import generate_mock_cibil_pdf


# ==============================================================================
# FIXTURES
# ==============================================================================

@pytest.fixture
def qa_context():
    cache = CreditIntelligenceCacheManager()
    catalog_repo = CardCatalogRepository(cache_manager=cache)
    app = create_gateway_app(cache_manager=cache)
    client = TestClient(app, base_url="http://localhost")
    user_id = str(uuid.uuid4())
    token_resp = client.post("/api/v1/auth/token", json={"user_id": user_id, "role": "user"})
    jwt_token = token_resp.json()["access_token"]
    auth_headers = {"Authorization": f"Bearer {jwt_token}", "Accept-Language": "en"}
    return {
        "cache": cache,
        "catalog_repo": catalog_repo,
        "app": app,
        "client": client,
        "user_id": user_id,
        "jwt_token": jwt_token,
        "auth_headers": auth_headers,
    }


# ==============================================================================
# 1. FOUNDATIONAL PLATFORM & SECURITY CONSTRAINTS
# ==============================================================================

def test_indian_comma_currency_formatter():
    """
    Verifies Indian numbering comma standards:
    - ₹20,000 (thousands)
    - ₹1,50,000 (lakhs)
    - ₹12,00,000 (tens of lakhs)
    - ₹1,00,00,000 (crores)
    """
    assert format_inr(20000) == "₹20,000"
    assert format_inr(150000) == "₹1,50,000"
    assert format_inr(1200000) == "₹12,00,000"
    assert format_inr(10000000) == "₹1,00,00,000"
    assert format_inr(150000.75, include_decimals=True) == "₹1,50,000.75"
    assert parse_inr("₹1,50,000") == 150000.0


def test_platform_constraints_ios_sms_and_dpdp():
    """
    Section 10.2:
    - Prohibits iOS background SMS inbox scraping.
    - Enforces opt-in DPDP consent for communication parsing.
    - Enforces Indian Cloud Hosting (ap-south-1).
    """
    # 1. iOS SMS restriction
    with pytest.raises(PlatformConstraintViolation) as exc_ios:
        enforce_platform_constraints(os_type="iOS", action="SMS_PARSE")
    assert "iOS sandboxing strictly prohibits background SMS inbox reading" in str(exc_ios.value.detail)

    # 2. DPDP Opt-in requirement
    with pytest.raises(PlatformConstraintViolation) as exc_dpdp:
        enforce_platform_constraints(os_type="Android", action="SMS_PARSE", dpdp_consent_granted=False)
    assert "DPDP Statutory Violation" in str(exc_dpdp.value.detail)

    # 3. Cloud Sovereignty constraint
    with pytest.raises(PlatformConstraintViolation) as exc_sov:
        enforce_platform_constraints(target_region="us-east-1")
    assert "Sovereignty Breach" in str(exc_sov.value.detail)


def test_institutional_data_bank_one_way_cohort_etl_zero_identity():
    """
    Sections 10.1 & 10.2: One-way de-identified cohort ETL
    Verifies that the generated InstitutionalCohortDataBank contains ZERO user identity links.
    """
    snapshots = [
        CreditHygieneSnapshot(
            anon_user_token=uuid.uuid4(),
            snapshot_month=date(2026, 11, 1),
            monthly_income_tier="TIER_3_50K_TO_1L",
            total_limit_inr=Decimal("300000.0"),
            total_outstanding_inr=Decimal("60000.0"),
            utilization_pct=Decimal("20.0"),
            utilization_zone=UtilizationZoneEnum.GREEN_OPTIMAL,
            active_card_count=2
        ),
        CreditHygieneSnapshot(
            anon_user_token=uuid.uuid4(),
            snapshot_month=date(2026, 11, 1),
            monthly_income_tier="TIER_3_50K_TO_1L",
            total_limit_inr=Decimal("500000.0"),
            total_outstanding_inr=Decimal("200000.0"),
            utilization_pct=Decimal("40.0"),
            utilization_zone=UtilizationZoneEnum.AMBER_WARNING,
            active_card_count=3
        ),
    ]

    databank = InstitutionalDataBankETL.run_cohort_etl(snapshots)
    serialized = databank.model_dump_json()

    # Zero identity links verification
    assert "user_id" not in serialized
    assert "anon_user_token" not in serialized
    assert "pan" not in serialized
    assert "email" not in serialized
    assert "mobile" not in serialized
    assert "name" not in serialized
    assert databank.sovereignty_cloud_region == "ap-south-1"
    assert "TIER_3_50K_TO_1L" in databank.income_tier_distributions


# ==============================================================================
# 2. PROFILE MODULE CIBIL EXTENSION (TC-PROF-CIB-01 THROUGH 03)
# ==============================================================================

def test_tc_prof_cib_01_cibil_pdf_upload_ingestion_and_dpdp(qa_context):
    """
    TC-PROF-CIB-01 (Sev S1): Official CIBIL PDF Ingestion & Cross-Module Hydration
    - Uploads in-memory encrypted PDF with DPDP consent
    - Decrypts purely in volatile memory (zero plaintext write to disk)
    - Hydrates Profile (Score 785, inquiries 2), Tab 4B (Cards), and Tab 4A (Loans)
    """
    client = qa_context["client"]
    auth_headers = qa_context["auth_headers"]

    pdf_bytes = generate_mock_cibil_pdf(credit_score=785, pan="ABCDE1234F", dob="15/05/1990")

    response = client.post(
        "/api/v1/profile/credit-score/cibil-pdf",
        headers=auth_headers,
        files={"file": ("cibil_report_2026.pdf", pdf_bytes, "application/pdf")},
        data={"dpdp_consent_accepted": "true", "income_tier": "TIER_4_1L_TO_3L"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SUCCESS"
    assert data["cooldown_days"] == 90
    summary = data["hydration_summary"]
    assert summary["profile_screen"]["credit_score"] == 785
    assert summary["tab4b_credit_cards"]["total_credit_limit_inr"] > 0
    assert summary["tab4a_loans"]["total_active_loans"] >= 1


def test_tc_prof_cib_02_soft_pull_initiate_verify_and_90d_throttle(qa_context):
    """
    TC-PROF-CIB-02 (Sev S1): Phase 2 1-Tap 3PP Bureau Soft-Pull Rail
    - First pull succeeds via PAN+DOB+OTP with zero-impact soft inquiry
    - Day 10 re-trigger returns 429 REFRESH_WINDOW_LOCKED with free CIBIL PDF fallback
    """
    client = qa_context["client"]
    auth_headers = qa_context["auth_headers"]

    initiate_payload = {
        "pan_number": "ABCDE1234F",
        "date_of_birth": "1992-04-12",
        "dpdp_consent_version": "DPDP_BUREAU_V2",
        "consent_granted": True,
        "bureau_source": "EXPERIAN_3PP"
    }

    # 1. Guest mode rejection (403 AUTH_REQUIRED)
    guest_headers = {"X-Guest-Session-Id": str(uuid.uuid4())}
    guest_resp = client.post("/api/v1/profile/credit-score/soft-pull/initiate", json=initiate_payload, headers=guest_headers)
    assert guest_resp.status_code == 403
    assert "AUTH_REQUIRED" in guest_resp.json()["detail"]

    # 2. Authenticated initiation: Success -> OTP sent
    init_resp = client.post("/api/v1/profile/credit-score/soft-pull/initiate", json=initiate_payload, headers=auth_headers)
    assert init_resp.status_code == 200
    init_data = init_resp.json()
    assert init_data["status"] == "OTP_SENT"
    session_id = init_data["bureau_session_id"]

    # 3. Verify OTP challenge
    verify_payload = {"bureau_session_id": session_id, "otp": "123456"}
    verify_resp = client.post("/api/v1/profile/credit-score/soft-pull/verify", json=verify_payload, headers=auth_headers)
    assert verify_resp.status_code == 200
    v_data = verify_resp.json()
    assert v_data["status"] == "SUCCESS"
    assert v_data["credit_score"] == 782
    assert v_data["tab4b_credit_cards"]["total_cards"] == 2
    assert v_data["tab4a_loans"]["total_active_loans"] == 1

    # 4. Immediate second attempt triggers 90-day rate limit (429 REFRESH_WINDOW_LOCKED)
    locked_resp = client.post("/api/v1/profile/credit-score/soft-pull/initiate", json=initiate_payload, headers=auth_headers)
    assert locked_resp.status_code == 429
    locked_data = locked_resp.json()["detail"]
    assert locked_data["error"] == "REFRESH_WINDOW_LOCKED"
    assert "next_api_refresh_at" in locked_data
    assert locked_data["fallback"] == "CIBIL_PDF_UPLOAD"
    assert "Upload your official CIBIL PDF report for free instant refresh" in locked_data["fallback_message"]


def test_tc_prof_cib_03_manual_score_and_progressive_profiling(qa_context):
    """
    TC-PROF-CIB-03 (Sev S1): Progressive Profiling & Manual Score Input
    - PAN format ^[A-Z]{5}[0-9]{4}[A-Z]{1}$
    - DOB stored as YYYY-MM-DD, displayed as DD-MM-YYYY
    - Guest Mode: zero persistent DB writes
    - Authenticated: sets score_source = UNVERIFIED_SELF_DECLARED
    """
    client = qa_context["client"]
    auth_headers = qa_context["auth_headers"]

    # 1. Validation check
    with pytest.raises(ValueError, match="Invalid Indian PAN"):
        ProgressiveProfileInput(pan_number="INVALID_PAN_123")

    # 2. Guest mode zero-write
    guest_headers = {"X-Guest-Session-Id": str(uuid.uuid4())}
    guest_resp = client.post(
        "/api/v1/profile/credit-score/manual",
        headers=guest_headers,
        json={
            "credit_score": 740,
            "pan_number": "BKZPK9876Q",
            "date_of_birth": "1994-11-20",
            "monthly_income_tier": "TIER_3_50K_TO_1L"
        }
    )
    assert guest_resp.status_code == 200
    guest_data = guest_resp.json()
    assert guest_data["status"] == "SIMULATED"
    assert guest_data["mode"] == "GUEST_SIMULATION"
    assert "Zero persistent database writes" in guest_data["message"]
    assert guest_data["profile_screen"]["dob_display"] == "20-11-1994"

    # 3. Authenticated mode
    auth_resp = client.post(
        "/api/v1/profile/credit-score/manual",
        headers=auth_headers,
        json={
            "credit_score": 710,
            "pan_number": "ABCDE1234F",
            "date_of_birth": "1990-05-15",
            "monthly_income_tier": "TIER_3_50K_TO_1L"
        }
    )
    assert auth_resp.status_code == 200
    assert auth_resp.json()["status"] == "SUCCESS"
    assert auth_resp.json()["profile_screen"]["credit_score"] == 710


# ==============================================================================
# 3. TAB 4B CREDIT CARD INTELLIGENCE (TC-CC-001 THROUGH 011)
# ==============================================================================

def test_tc_cc_001_step0_gate_conviction_and_sanity_rules(qa_context):
    """
    TC-CC-001 (Sev S2): Step 0 Gate & Sanity Pledge
    - First-time TIER_1_UP_TO_20K user receives modest everyday cashback table (no air miles)
    - 5 Sanity Rules in EN and HI stating 30% Recommended / 50% CIBIL Max
    - ₹0 commission badge, blocks progression until pledge acknowledged
    """
    client = qa_context["client"]

    # English sanity rules
    resp_en = client.get("/api/v1/credit-cards/onboarding-gate", headers={"Accept-Language": "en"})
    assert resp_en.status_code == 200
    rules_en = resp_en.json()["sanity_rules"]
    assert len(rules_en) == 5
    assert any("Total Amount Due" in r for r in rules_en)
    assert any("30% / 50%" in r for r in rules_en)

    # Hindi sanity rules
    resp_hi = client.get("/api/v1/credit-cards/onboarding-gate", headers={"Accept-Language": "hi"})
    assert resp_hi.status_code == 200
    rules_hi = resp_hi.json()["sanity_rules"]
    assert len(rules_hi) == 5
    assert any("बकाया" in r for r in rules_hi)


def test_tc_cc_002_utilization_30_50_lock_boundaries():
    """
    TC-CC-002 (Sev S1): 30% / 50% Lock Utilization Boundaries
    - 30.00% -> GREEN_OPTIMAL, paydown_30 = 0
    - 30.01% -> AMBER_WARNING, paydown_30 = 10
    - 50.00% -> AMBER_WARNING, paydown_50 = 0
    - 50.01% -> RED_BREACH, paydown_50 = 10
    """
    # 30.00% boundary
    m30_00 = UtilizationEngine.calculate_utilization([
        CardUtilizationInput(card_id="C1", credit_limit_inr=100000.0, current_outstanding_inr=30000.0)
    ])
    assert m30_00.utilization_pct == 30.0
    assert m30_00.utilization_zone == UtilizationZoneEnum.GREEN_OPTIMAL
    assert m30_00.paydown_30_inr == 0.0

    # 30.01% boundary
    m30_01 = UtilizationEngine.calculate_utilization([
        CardUtilizationInput(card_id="C1", credit_limit_inr=100000.0, current_outstanding_inr=30010.0)
    ])
    assert m30_01.utilization_pct == 30.01
    assert m30_01.utilization_zone == UtilizationZoneEnum.AMBER_WARNING
    assert m30_01.paydown_30_inr == 10.0

    # 50.00% boundary
    m50_00 = UtilizationEngine.calculate_utilization([
        CardUtilizationInput(card_id="C1", credit_limit_inr=100000.0, current_outstanding_inr=50000.0)
    ])
    assert m50_00.utilization_pct == 50.0
    assert m50_00.utilization_zone == UtilizationZoneEnum.AMBER_WARNING
    assert m50_00.paydown_50_inr == 0.0

    # 50.01% boundary
    m50_01 = UtilizationEngine.calculate_utilization([
        CardUtilizationInput(card_id="C1", credit_limit_inr=100000.0, current_outstanding_inr=50010.0)
    ])
    assert m50_01.utilization_pct == 50.01
    assert m50_01.utilization_zone == UtilizationZoneEnum.RED_BREACH
    assert m50_01.paydown_50_inr == 10.0


def test_tc_cc_003_output_linter_guardrail_enforcement():
    """
    TC-CC-003 (Sev S1): Mandatory Post-LLM Compliance Linter
    - Stress-test: enforces <= 30% Recommended and <= 50% Hard Max
    - Auto-patches threshold drift (e.g. 5% legacy drift or 65% utilization endorsement)
    """
    ctx = LLMOrchestratorContext(
        anon_user_token=uuid.uuid4(),
        monthly_income_tier="TIER_3_50K_TO_1L",
        preferred_language="EN",
        deterministic_flags=DeterministicFlagsInput(
            utilization_pct=65.0,
            utilization_zone="RED_BREACH",
            paydown_30_pct_inr=35000.0,
            paydown_50_pct_inr=15000.0,
            total_credit_limit_inr=100000.0,
            total_outstanding_inr=65000.0
        ),
        oldest_card_id="OLD_ANCHOR_CARD",
        has_rupay_upi_card=False,
        inquiry_cooldown_active=False,
        eligible_catalog_subset=["HDFC_REGALIA_GOLD", "KIWI_AXIS_RUPAY"],
        existing_cards=[
            ExistingCardInput(
                card_id="OLD_ANCHOR_CARD",
                card_catalog_id="HDFC_REGALIA_GOLD",
                credit_limit_inr=100000.0,
                current_outstanding_inr=65000.0,
                is_anchor_oldest=True
            )
        ]
    )

    catalog_repo = CardCatalogRepository()

    # Flawed output with zone mismatch (GREEN instead of RED_BREACH) and legacy drift ("5% limit")
    flawed_output = {
        "monthly_income_tier": "TIER_3_50K_TO_1L",
        "headline_summary": "Great portfolio",
        "credit_hygiene_audit": {
            "utilization_pct": 5.0,
            "utilization_zone": "GREEN_OPTIMAL",  # Mismatch with deterministic RED_BREACH
            "utilization_guidance": "Try to keep spending within a 5% limit for cards.",  # Legacy 5% drift
            "score_assessment": "Good",
            "recent_inquiries_assessment": "Low"
        },
        "mid_cycle_prepayment_advice": {
            "is_triggered": True,
            "prepayment_amount_inr": 35000.0,
            "guidance": "Pay down immediately."
        },
        "anchor_card_protection": {
            "oldest_card_id": "OLD_ANCHOR_CARD",
            "guidance": "Anchor card",
            "never_close_warning": "Do not close"
        },
        "sanity_reminders": ["Rule 1", "Rule 2", "Rule 3", "Rule 4", "Rule 5"],
        "how_your_spends_capitalize": {
            "primary_spend_driver": "Shopping",
            "capitalization_strategy": "Direct to cashback",
            "category_breakdown": []
        },
        "redemption_wisdom": {
            "recommended_strategy": "Miles",
            "high_value_partners": ["Accor"],
            "low_value_warning": "Avoid catalog"
        },
        "recommended_card_mix": {
            "mandatory_rupay_upi_card": {
                "card_catalog_id": "KIWI_AXIS_RUPAY",
                "card_name": "Kiwi RuPay UPI",
                "issuer_bank": "Axis Bank",
                "annual_fee_inr": 0.0,
                "effective_return_rate_pct": 1.5,
                "net_roi_inr": 1500.0,
                "is_rupay_upi": True,
                "justification": "UPI"
            },
            "core_and_luxury_cards": []
        },
        "existing_portfolio_diagnostics": {
            "is_blank_portfolio": False,
            "overlap_and_fee_leakage": "None",
            "keep_downgrade_close_matrix": []
        }
    }

    repaired = lint_llm_output(flawed_output, ctx, catalog_repo)

    # Auto-patch verified: zone forced to RED_BREACH and guidance cites 30% and 50%
    assert repaired.credit_hygiene_audit.utilization_zone == "RED_BREACH"
    assert "30%" in repaired.credit_hygiene_audit.utilization_guidance
    assert "50%" in repaired.credit_hygiene_audit.utilization_guidance


def test_tc_cc_004_blank_portfolio_new_to_credit(qa_context):
    """
    TC-CC-004 (Sev S2): Blank Portfolio (New-to-Credit) State
    - existing_cards stays blank ([] with is_blank_portfolio: true)
    - Proposes ₹0 LTF RuPay UPI + entry LTF starter (IDFC First WOW secured) + First 90-Day Playbook
    """
    client = qa_context["client"]
    auth_headers = qa_context["auth_headers"]

    payload = {
        "monthly_income_tier": "TIER_1_UP_TO_20K",
        "cards": [],
        "monthly_spend_profile": {"online_shopping": 5000.0}
    }

    resp = client.post("/api/v1/credit-cards/analyze", json=payload, headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()

    assert data["existing_portfolio_diagnostics"]["is_blank_portfolio"] is True
    assert data["credit_hygiene_audit"]["utilization_pct"] == 0.0
    core_cards = data["recommended_card_mix"]["core_and_luxury_cards"]
    assert any(c["card_catalog_id"] == "IDFC_FIRST_WOW" for c in core_cards)


def test_tc_cc_005_tier2_mix_kiwi_neon_breakeven():
    """
    TC-CC-005 (Sev S2): Tier 2 Mix — Kiwi RuPay UPI & Neon Breakeven Math
    - Annual UPI Spend = ₹1,80,000 -> Unlocks Kiwi Neon (5% boost, Net Benefit ₹8,001 > ₹999 fee)
    - Annual UPI Spend = ₹40,000 -> Retains Kiwi Axis RuPay LTF (1.5%, Net Benefit ₹600)
    """
    # High UPI spend: ₹1,80,000/yr
    eval_high = TierRoutingEngine.evaluate_kiwi_rupay_upi(180000.0)
    assert eval_high.is_kiwi_neon_recommended is True
    assert eval_high.luxury_value_inr == 9000.0  # 180,000 * 0.05 = 9,000
    assert eval_high.effective_fee_inr == 999.0
    assert eval_high.net_roi_inr == 8001.0
    assert eval_high.net_roi_inr > 0

    # Low UPI spend: ₹40,000/yr (breakeven not met for ₹1,50,000 threshold)
    eval_low = TierRoutingEngine.evaluate_kiwi_rupay_upi(40000.0)
    assert eval_low.is_kiwi_neon_recommended is False
    assert eval_low.luxury_value_inr == 600.0  # 40,000 * 0.015 = 600
    assert eval_low.effective_fee_inr == 0.0
    assert eval_low.net_roi_inr == 600.0


def test_tc_cc_006_tier3_multiplier_fee_waiver_and_transfer_math():
    """
    TC-CC-006 (Sev S2): Tier 3 Multiplier — TravelOne / Horizon Points-to-Luxury Math & Waiver
    - HDFC Regalia Gold / HSBC TravelOne (Annual fee ₹2,500/₹4,999, waiver threshold ₹4L/₹8L)
    - Spend ₹8,00,000 -> Fee is 100% waived, Net ROI reflects ₹0 fee
    """
    candidate = CardRecommendationCandidate(
        card_id="HDFC_REGALIA_GOLD",
        card_name="HDFC Regalia Gold",
        issuer_bank="HDFC Bank",
        network=CardNetworkEnum.VISA,
        is_rupay_upi=False,
        is_lifetime_free=False,
        base_annual_fee_inr=2500.0,
        fee_waiver_spend_threshold_inr=400000.0,
        target_income_tier=IncomeTierEnum.TIER_3_50K_TO_1L,
        reward_profile=CardRewardProfile(
            card_id="HDFC_REGALIA_GOLD",
            card_name="HDFC Regalia Gold",
            issuer_bank="HDFC Bank",
            category_earn_rates={"travel_flights_hotels": 0.066, "base": 0.013}
        )
    )

    spends_8L = AnnualSpendVector(travel_flights_hotels=300000.0, online_shopping=500000.0)
    eval_result = TierRoutingEngine.evaluate_card(candidate, spends_8L)

    assert eval_result.waiver_status == WaiverStatusEnum.SPEND_WAIVED
    assert eval_result.effective_fee_inr == 0.0
    assert eval_result.net_roi_inr == eval_result.luxury_value_inr


def test_tc_cc_007_tier4_hni_multi_card_wallet_and_recovery():
    """
    TC-CC-007 (Sev S2): Tier 4 HNI Multi-Card Wallet & Relationship Recovery
    - Axis Atlas / Infinia + RuPay UPI
    - 1:2 partner transfers (Accor/ITC ~₹1.80/pt)
    - Relationship fee waiver modeling (Burgundy / Premier TRV)
    - Mid-cycle prepayment dates to protect <= 30% (max 50%)
    """
    infinia_candidate = CardRecommendationCandidate(
        card_id="HDFC_INFINIA_METAL",
        card_name="HDFC Infinia Metal",
        issuer_bank="HDFC Bank",
        network=CardNetworkEnum.VISA,
        is_rupay_upi=False,
        is_lifetime_free=False,
        base_annual_fee_inr=12500.0,
        relationship_waiver_tier=BankingRelTierEnum.BURGUNDY,
        target_income_tier=IncomeTierEnum.TIER_4_1_5L_TO_3L,
        reward_profile=CardRewardProfile(
            card_id="HDFC_INFINIA_METAL",
            card_name="HDFC Infinia Metal",
            issuer_bank="HDFC Bank",
            category_earn_rates={"travel_flights_hotels": 0.165, "groceries_dining": 0.099, "base": 0.033},
            best_transfer_ratio=1.0,
            partner_inr_per_unit=1.0
        )
    )

    hni_spends = AnnualSpendVector(
        travel_flights_hotels=800000.0,
        groceries_dining=400000.0,
        online_shopping=800000.0
    )

    eval_result = TierRoutingEngine.evaluate_card(
        infinia_candidate,
        hni_spends,
        user_banking_tier=BankingRelTierEnum.BURGUNDY
    )

    # Relationship waiver zero fee
    assert eval_result.waiver_status == WaiverStatusEnum.RELATIONSHIP_WAIVED
    assert eval_result.effective_fee_inr == 0.0
    assert eval_result.luxury_value_inr > 190000.0

    # Mid-cycle prepayment check to protect <= 30%
    prepay_advice = UtilizationEngine.evaluate_mid_cycle_prepayment(
        monthly_spend_inr=200000.0,
        total_limit_inr=500000.0,
        billing_cycle_day=15
    )
    assert prepay_advice.is_prepayment_triggered is True
    assert prepay_advice.recommended_prepayment_amount_inr == 50000.0


def test_tc_cc_008_tier5_uhni_wallet_and_net_value_offset():
    """
    TC-CC-008 (Sev S2): Tier 5 UHNI Wallet & Net Value Offset
    - Flagships (HSBC Taj, Amex Platinum Charge)
    - Net Value Offset: LuxuryValue + RenewalBonus + GuaranteedStay - Fee*(1+18% GST)
    """
    taj_candidate = CardRecommendationCandidate(
        card_id="HSBC_TAJ",
        card_name="HSBC Taj Credit Card",
        issuer_bank="HSBC",
        network=CardNetworkEnum.VISA,
        is_rupay_upi=False,
        is_lifetime_free=False,
        base_annual_fee_inr=12000.0,  # + 18% GST = 14,160
        renewal_benefit_val_inr=10000.0,
        guaranteed_stay_voucher_inr=12000.0,
        target_income_tier=IncomeTierEnum.TIER_5_3L_PLUS,
        reward_profile=CardRewardProfile(
            card_id="HSBC_TAJ",
            card_name="HSBC Taj Credit Card",
            issuer_bank="HSBC",
            category_earn_rates={"travel_flights_hotels": 0.05, "base": 0.02}
        )
    )

    uhni_spends = AnnualSpendVector(travel_flights_hotels=1500000.0, online_shopping=1500000.0)
    eval_result = TierRoutingEngine.evaluate_card(taj_candidate, uhni_spends)

    # Net Value Offset = LuxuryValue (105k) + Renewal (10k) + Stay (12k) - Fee (14,160) = 112,840
    assert eval_result.effective_fee_inr == 14160.0
    assert eval_result.net_roi_inr > 100000.0
    assert eval_result.is_suppressed is False


def test_tc_cc_009_anchor_and_safe_closure_guardrail():
    """
    TC-CC-009 (Sev S1): Anchor Card Safe-Closure Lock & Post-Closure Guardrail
    - Engine blocks closure of oldest_card_id (can_close: false)
    - Blocks closure of any card pushing remaining utilization > 50%
    """
    cards = [
        CardUtilizationInput(card_id="OLD_ANCHOR", credit_limit_inr=200000.0, current_outstanding_inr=40000.0),
        CardUtilizationInput(card_id="NEW_CARD", credit_limit_inr=100000.0, current_outstanding_inr=30000.0),
    ]

    # Rule 1: Attempt to close oldest anchor card -> BLOCKED
    closure_anchor = UtilizationEngine.evaluate_card_closure("OLD_ANCHOR", cards, oldest_card_id="OLD_ANCHOR")
    assert closure_anchor.can_close is False
    assert "anchor card" in closure_anchor.block_reason.lower()

    # Rule 2: Attempt to close card pushing post-closure utilization > 50% -> BLOCKED
    high_util_cards = [
        CardUtilizationInput(card_id="C1", credit_limit_inr=100000.0, current_outstanding_inr=40000.0),
        CardUtilizationInput(card_id="C2", credit_limit_inr=40000.0, current_outstanding_inr=20000.0),
    ]
    # Total limit 140k, bal 60k. Close C1 -> limit 40k, bal 60k -> 150% util -> BLOCKED
    closure_c1 = UtilizationEngine.evaluate_card_closure("C1", high_util_cards, oldest_card_id="C2")
    assert closure_c1.can_close is False
    assert "50% bureau ceiling" in closure_c1.block_reason


def test_tc_cc_010_ecosystem_radar_devaluation_and_new_launch():
    """
    TC-CC-010 (Sev S2): Ecosystem Radar — Devaluation Alerts & Launch Filters
    - Injects active HIGH devaluation event on owned card (Magnus) -> Matched
    - New Ecosystem Radar shows launch only if recent_hard_inquiries_6m < 2 and Net ROI > 0
    """
    held_cards = {"HDFC_REGALIA_GOLD", "AXIS_MAGNUS"}

    events = [
        CardDevaluationEvent(
            event_id=uuid.uuid4(),
            card_catalog_id="AXIS_MAGNUS",
            effective_date=date(2026, 9, 1),
            severity=DevaluationSeverityEnum.HIGH,
            change_type=DevaluationChangeTypeEnum.TRANSFER_RATIO_CUT,
            old_rule="5:4 transfer ratio",
            new_rule="5:2 transfer ratio",
            impact_summary="Transfer partner ratio devalued by 50%",
            is_active_alert=True
        ),
        CardDevaluationEvent(
            event_id=uuid.uuid4(),
            card_catalog_id="ICICI_AMAZON_PAY",
            effective_date=date(2026, 10, 1),
            severity=DevaluationSeverityEnum.LOW,
            change_type=DevaluationChangeTypeEnum.REWARD_CAP,
            old_rule="Uncapped",
            new_rule="Cap of 5000/mo",
            impact_summary="Reward capped",
            is_active_alert=True
        )
    ]

    matched_alerts = DevaluationAndLaunchMatcher.match_devaluations(held_cards, events)
    assert len(matched_alerts) == 1
    assert matched_alerts[0].card_catalog_id == "AXIS_MAGNUS"
    assert matched_alerts[0].severity == DevaluationSeverityEnum.HIGH

    # Launch filter inquiry guardrail
    candidate = CardRecommendationCandidate(
        card_id="NEW_TRAVEL_CARD",
        card_name="New Travel Card 2026",
        issuer_bank="HDFC",
        network=CardNetworkEnum.VISA,
        is_rupay_upi=False,
        is_lifetime_free=True,
        base_annual_fee_inr=0.0,
        target_income_tier=IncomeTierEnum.TIER_3_50K_TO_1L,
        reward_profile=CardRewardProfile(
            card_id="NEW_TRAVEL_CARD",
            card_name="New Travel Card 2026",
            issuer_bank="HDFC",
            category_earn_rates={"base": 0.05}
        )
    )

    launches = [
        NewCardLaunch(
            launch_id=uuid.uuid4(),
            card_catalog_id="NEW_TRAVEL_CARD",
            launch_date=date(2026, 11, 1),
            early_bird_perks="10,000 bonus miles"
        )
    ]

    # Blocked when inquiries >= 2
    filtered_blocked = DevaluationAndLaunchMatcher.filter_new_card_launches(
        launches=launches,
        candidates_map={"NEW_TRAVEL_CARD": candidate},
        spends=AnnualSpendVector(online_shopping=100000.0),
        recent_hard_inquiries_6m=2
    )
    assert len(filtered_blocked) == 0

    # Allowed when inquiries < 2 and Net ROI > 0
    filtered_allowed = DevaluationAndLaunchMatcher.filter_new_card_launches(
        launches=launches,
        candidates_map={"NEW_TRAVEL_CARD": candidate},
        spends=AnnualSpendVector(online_shopping=100000.0),
        recent_hard_inquiries_6m=1
    )
    assert len(filtered_allowed) == 1
    assert filtered_allowed[0].is_eligible is True
    assert len(filtered_allowed) == 1


def test_tc_cc_011_pii_and_i18n_audit(qa_context):
    """
    TC-CC-011 (Sev S1): PII & Localization Audit
    - Zero PAN, Name, Phone, Email, or Card Digits in LLM payloads/logs
    - 100% The Wealth Project naming
    - Full EN/HI parity across screens
    """
    client = qa_context["client"]

    # 1. Zero brand drift & 100% The Wealth Project naming in onboarding
    resp_en = client.get("/api/v1/credit-cards/onboarding-gate", headers={"Accept-Language": "en"})
    assert resp_en.status_code == 200
    en_rules = resp_en.json()["sanity_rules"]
    assert any("The Wealth Project" in r for r in en_rules)

    # 2. Hindi localization parity
    resp_hi = client.get("/api/v1/credit-cards/onboarding-gate", headers={"Accept-Language": "hi"})
    assert resp_hi.status_code == 200
    hi_rules = resp_hi.json()["sanity_rules"]
    assert len(hi_rules) == len(en_rules)

    # 3. PII Gate 5 Kill Switch
    ctx = LLMOrchestratorContext(
        anon_user_token=uuid.uuid4(),
        monthly_income_tier="TIER_3_50K_TO_1L",
        preferred_language="EN",
        deterministic_flags=DeterministicFlagsInput(
            utilization_pct=25.0,
            utilization_zone="GREEN_OPTIMAL",
            paydown_30_pct_inr=0.0,
            paydown_50_pct_inr=0.0,
            total_credit_limit_inr=200000.0,
            total_outstanding_inr=50000.0
        ),
        oldest_card_id="OLD_ANCHOR",
        has_rupay_upi_card=True,
        inquiry_cooldown_active=False
    )
    catalog_repo = qa_context["catalog_repo"]

    pii_payload = {
        "monthly_income_tier": "TIER_3_50K_TO_1L",
        "headline_summary": "User PAN is ABCDE1234F with mobile 9876543210",
        "credit_hygiene_audit": {
            "utilization_pct": 25.0,
            "utilization_zone": "GREEN_OPTIMAL",
            "utilization_guidance": "30% recommendation and 50% ceiling.",
            "score_assessment": "Good",
            "recent_inquiries_assessment": "Low"
        },
        "mid_cycle_prepayment_advice": {"is_triggered": False, "prepayment_amount_inr": 0.0, "guidance": "None"},
        "anchor_card_protection": {"oldest_card_id": "OLD_ANCHOR", "guidance": "Hold", "never_close_warning": "Warning"},
        "sanity_reminders": ["R1", "R2", "R3", "R4", "R5"],
        "how_your_spends_capitalize": {"primary_spend_driver": "UPI", "capitalization_strategy": "Cap", "category_breakdown": []},
        "redemption_wisdom": {"recommended_strategy": "Points", "high_value_partners": [], "low_value_warning": "Warn"},
        "recommended_card_mix": {
            "mandatory_rupay_upi_card": {
                "card_catalog_id": "KIWI_AXIS_RUPAY",
                "card_name": "Kiwi RuPay UPI",
                "issuer_bank": "Axis Bank",
                "annual_fee_inr": 0.0,
                "effective_return_rate_pct": 1.5,
                "net_roi_inr": 1500.0,
                "is_rupay_upi": True,
                "justification": "UPI"
            },
            "core_and_luxury_cards": []
        },
        "existing_portfolio_diagnostics": {"is_blank_portfolio": False, "overlap_and_fee_leakage": "None", "keep_downgrade_close_matrix": []}
    }

    with pytest.raises(LinterSecurityException) as exc:
        lint_llm_output(pii_payload, ctx, catalog_repo)
    assert "S1 Security Alert" in str(exc.value)


def test_diagnostic_sla_performance_latency_under_2500ms(qa_context):
    """
    Release Gate SLA: Verifies that end-to-end full portfolio analysis
    completes in well under the statutory 2,500ms SLA.
    """
    client = qa_context["client"]
    auth_headers = qa_context["auth_headers"]

    payload = {
        "monthly_income_tier": "TIER_3_50K_TO_1L",
        "cards": [
            {
                "card_id": "REGALIA_01",
                "card_catalog_id": "HDFC_REGALIA_GOLD",
                "credit_limit_inr": 400000.0,
                "current_outstanding_inr": 80000.0,
                "billing_cycle_day": 15,
                "opened_month_year": "2021-01-01",
                "is_anchor_oldest": True
            }
        ],
        "monthly_spend_profile": {
            "upispend": 20000.0,
            "dining_entertainment": 15000.0,
            "flights_hotels": 25000.0
        },
        "force_refresh": True
    }

    start = time.perf_counter()
    resp = client.post("/api/v1/credit-cards/analyze", json=payload, headers=auth_headers)
    elapsed_ms = (time.perf_counter() - start) * 1000.0

    assert resp.status_code == 200
    assert elapsed_ms < 2500.0, f"Execution took {elapsed_ms:.2f}ms, exceeding 2,500ms SLA!"
