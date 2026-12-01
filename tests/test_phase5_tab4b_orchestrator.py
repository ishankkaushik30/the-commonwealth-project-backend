"""
Phase 5 Unit & Compliance Tests: Tab 4B Spend & Earn Intelligence & Post-LLM Linter
Parent Legal Entity: J Qube Innovations Private Limited
Specification: Sections 2.1, 5.1, 5.2, 7.4, 8.2, and 9.1–9.4

Test Cases Covered:
- TC-CC-001: Onboarding Gate & Sanity Pledge (Conviction Table, Localized 5 Sanity Rules, Guest Zero-Write)
- TC-CC-002: Holdings Sync & Redis Invalidation (Existing Portfolio vs Blank New-to-Credit, user:cc_diag cache purge)
- TC-CC-003: MAD Debt-Trap Calculator (50,000 INR, 42% APR, 18% GST, 60m Cap, TAD Cost: 0)
- TC-CC-004: Full Tab 4B Analyze Pipeline (PII Check -> Deterministic Math -> Synthesis -> 5-Gate Linter -> Redis 30m Cache)
- TC-CC-009: Mandatory 5-Gate Post-LLM Compliance & Output Linter:
    - Gate 1: 30%/50% Guardrail, Zone Mismatch, Legacy 3%/5% Drift & S2 Alert Auto-Repair
    - Gate 2: Mandatory RuPay UPI Card Presence & Verification
    - Gate 3: Catalog Grounding (Rejection of Hallucinated Cards)
    - Gate 4: Anchor Card & Safe-Closure Lock (Oldest Card CONSIDER_CLOSE Blocked)
    - Gate 5: PII & Legacy Brand Leak Check (PAN, Phone, Email, 16-Digit Card, Retired Brands -> S1 Alert & Hard Block)
- Diagnostic SLA Latency Verification (< 2,500ms)
"""

import time
import uuid
from decimal import Decimal
from typing import Any, Dict
import pytest
from fastapi.testclient import TestClient

from src.catalog_store import CANONICAL_CARD_CATALOG, CardCatalogRepository
from src.gateway import create_gateway_app
from src.models import IncomeTierEnum
from src.orchestrator import (
    AlertSeverity,
    DeterministicFlagsInput,
    ExistingCardInput,
    LINTER_ALERT_AUDIT_LOG,
    LinterSecurityException,
    LLMOrchestratorContext,
    PostLLMOutputLinter,
    SpendCapitalizationOrchestrator,
    SpendCapitalizationOutput,
    lint_llm_output,
)
from src.redis_cache import CreditIntelligenceCacheManager, RedisKeyHelper


# ==============================================================================
# FIXTURES
# ==============================================================================

@pytest.fixture
def test_setup():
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
# TC-CC-001: ONBOARDING GATE & SANITY PLEDGE
# ==============================================================================

def test_tc_cc_001_onboarding_gate_and_conviction_table(test_setup):
    client = test_setup["client"]
    auth_headers = test_setup["auth_headers"]

    # 1. Fetch onboarding gate for Tier 3 (English)
    resp = client.get("/api/v1/credit-cards/onboarding-gate?tier=TIER_3_50K_TO_1L", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "SUCCESS"
    assert data["income_tier"] == "TIER_3_50K_TO_1L"
    assert data["sanity_pledge_ack"] is False
    assert data["pledge_version"] == "TWP_30_50_V1"

    # Verify conviction table
    table = data["conviction_table"]
    assert table["income_tier"] == "TIER_3_50K_TO_1L"
    assert table["typical_annual_spend_inr"] == 600000.0
    assert table["expected_annual_net_benefit_inr"] == 28500.0
    assert table["effective_return_rate_pct"] == 4.75
    assert len(table["capitalization_highlights"]) >= 3

    # Verify 5 localized sanity rules in English
    rules_en = data["sanity_rules"]
    assert len(rules_en) == 5
    assert "30%" in rules_en[0] and "50%" in rules_en[0]
    assert "TAD" in rules_en[1]
    assert "Anchor Card" in rules_en[2]
    assert "RuPay UPI" in rules_en[3]
    assert "0% Commission" in rules_en[4]

    # 2. Fetch onboarding gate in Hindi
    hi_headers = dict(auth_headers)
    hi_headers["Accept-Language"] = "hi"
    resp_hi = client.get("/api/v1/credit-cards/onboarding-gate?tier=TIER_3_50K_TO_1L", headers=hi_headers)
    assert resp_hi.status_code == 200
    rules_hi = resp_hi.json()["sanity_rules"]
    assert len(rules_hi) == 5
    assert "30%" in rules_hi[0] and "50%" in rules_hi[0]
    assert "RuPay UPI" in rules_hi[3]

    # 3. Submit valid sanity pledge
    pledge_resp = client.post(
        "/api/v1/credit-cards/sanity-pledge",
        json={"acknowledged": True, "pledge_version": "TWP_30_50_V1"},
        headers=auth_headers
    )
    assert pledge_resp.status_code == 200
    pledge_data = pledge_resp.json()
    assert pledge_data["status"] == "SUCCESS"
    assert pledge_data["mode"] == "AUTHENTICATED"
    assert pledge_data["sanity_pledge_ack"] is True

    # Check that onboarding-gate now reflects sanity_pledge_ack = True
    gate_after = client.get("/api/v1/credit-cards/onboarding-gate", headers=auth_headers).json()
    assert gate_after["sanity_pledge_ack"] is True


def test_tc_cc_001_guest_mode_zero_write_sanity_pledge(test_setup):
    client = test_setup["client"]
    guest_session_id = str(uuid.uuid4())
    guest_headers = {"X-Guest-Session-Id": guest_session_id}

    # Fetch onboarding gate as guest
    resp = client.get("/api/v1/credit-cards/onboarding-gate?tier=TIER_2_20K_TO_50K", headers=guest_headers)
    assert resp.status_code == 200
    assert resp.json()["sanity_pledge_ack"] is False

    # Acknowledge pledge in Guest Mode
    pledge_resp = client.post(
        "/api/v1/credit-cards/sanity-pledge",
        json={"acknowledged": True, "pledge_version": "TWP_30_50_V1"},
        headers=guest_headers
    )
    assert pledge_resp.status_code == 200
    data = pledge_resp.json()
    assert data["mode"] == "GUEST"
    assert data["sanity_pledge_ack"] is True

    # Re-check onboarding gate for same guest
    gate_after = client.get("/api/v1/credit-cards/onboarding-gate", headers=guest_headers).json()
    assert gate_after["sanity_pledge_ack"] is True


def test_tc_cc_001_invalid_pledge_version_rejected(test_setup):
    client = test_setup["client"]
    auth_headers = test_setup["auth_headers"]

    # Invalid version
    resp = client.post(
        "/api/v1/credit-cards/sanity-pledge",
        json={"acknowledged": True, "pledge_version": "INVALID_V9"},
        headers=auth_headers
    )
    assert resp.status_code == 400
    assert "Invalid pledge version" in resp.json()["detail"]


# ==============================================================================
# TC-CC-002: HOLDINGS SYNC & REDIS INVALIDATION
# ==============================================================================

def test_tc_cc_002_holdings_sync_and_cache_invalidation(test_setup):
    client = test_setup["client"]
    auth_headers = test_setup["auth_headers"]
    cache = test_setup["cache"]
    user_id = test_setup["user_id"]

    # 1. Sync active holdings
    holdings_payload = {
        "has_no_credit_cards": False,
        "cards": [
            {
                "card_catalog_id": "HDFC_REGALIA_GOLD",
                "custom_card_label": "HDFC Regalia Gold",
                "credit_limit_inr": 400000.0,
                "current_outstanding_inr": 60000.0,
                "billing_cycle_day": 15,
                "opened_month_year": "2021-06-01",
                "is_anchor_oldest": True
            },
            {
                "card_catalog_id": "ICICI_AMAZON_PAY",
                "custom_card_label": "Amazon Pay ICICI",
                "credit_limit_inr": 200000.0,
                "current_outstanding_inr": 20000.0,
                "billing_cycle_day": 20,
                "opened_month_year": "2023-01-01",
                "is_anchor_oldest": False
            }
        ],
        "monthly_spend_profile": {
            "upispend": 15000.0,
            "dining_entertainment": 10000.0,
            "online_shopping": 20000.0
        }
    }

    # Pre-populate a fake diagnostic cache key in Redis
    from src.crypto import IdentityTokenManager
    anon_token = IdentityTokenManager().get_or_create_anon_token(uuid.UUID(user_id))
    cache.set_user_credit_diagnostics(anon_token, {"cached_diag": "old_data"}, ttl_seconds=1800)
    assert cache.get_user_credit_diagnostics(anon_token) is not None

    # Call holdings sync
    sync_resp = client.post("/api/v1/credit-cards/holdings", json=holdings_payload, headers=auth_headers)
    assert sync_resp.status_code == 200
    sync_data = sync_resp.json()
    assert sync_data["status"] == "SUCCESS"
    assert sync_data["card_count"] == 2
    assert sync_data["cache_invalidated"] is True

    # Verify Redis cache key was purged
    assert cache.get_user_credit_diagnostics(anon_token) is None

    # 2. Sync blank New-to-Credit portfolio
    blank_payload = {"has_no_credit_cards": True, "cards": [], "monthly_spend_profile": {}}
    blank_resp = client.post("/api/v1/credit-cards/holdings", json=blank_payload, headers=auth_headers)
    assert blank_resp.status_code == 200
    assert blank_resp.json()["has_no_credit_cards"] is True
    assert blank_resp.json()["card_count"] == 0


def test_tc_cc_002_catalog_search_autocomplete_and_caching(test_setup):
    client = test_setup["client"]

    # Search by query "Kiwi"
    resp = client.get("/api/v1/credit-cards/catalog/search?q=Kiwi")
    assert resp.status_code == 200
    cards = resp.json()["cards"]
    assert len(cards) >= 1
    assert any("KIWI" in c["card_catalog_id"] for c in cards)

    # Search by UPI filter
    upi_resp = client.get("/api/v1/credit-cards/catalog/search?is_upi_only=true")
    assert upi_resp.status_code == 200
    upi_cards = upi_resp.json()["cards"]
    assert all(c["is_upi_enabled"] for c in upi_cards)


# ==============================================================================
# TC-CC-003: MAD DEBT-TRAP CALCULATOR
# ==============================================================================

def test_tc_cc_003_mad_debt_trap_calculator_endpoint(test_setup):
    client = test_setup["client"]

    # Statement balance ₹50,000 at 42% APR
    resp = client.post(
        "/api/v1/credit-cards/calculators/mad-trap",
        json={"statement_balance_inr": 50000.0, "apr_pct": 42.0}
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "SUCCESS"
    assert data["statement_balance_inr"] == 50000.0
    assert data["apr_pct"] == 42.0
    assert data["months_to_clear"] == 60
    assert data["is_display_capped"] is True
    assert data["total_interest_and_gst_lost_inr"] > 40000.0
    assert data["tad_interest_cost_inr"] == 0.0
    assert data["cost_multiplier_vs_tad"] > 1.8
    assert "Minimum Amount Due (MAD) is a 42% APR compounding debt-trap" in data["fiduciary_guidance"]


# ==============================================================================
# TC-CC-004: FULL TAB 4B SPEND & EARN ANALYSIS PIPELINE
# ==============================================================================

def test_tc_cc_004_full_tab4b_analyze_pipeline_and_caching(test_setup):
    client = test_setup["client"]
    auth_headers = test_setup["auth_headers"]

    analyze_payload = {
        "monthly_income_tier": "TIER_3_50K_TO_1L",
        "cards": [
            {
                "card_id": "HDFC_REGALIA_01",
                "card_catalog_id": "HDFC_REGALIA_GOLD",
                "custom_card_label": "HDFC Regalia Gold",
                "credit_limit_inr": 300000.0,
                "current_outstanding_inr": 60000.0,
                "billing_cycle_day": 15,
                "opened_month_year": "2020-01-01",
                "is_anchor_oldest": True
            }
        ],
        "monthly_spend_profile": {
            "upispend": 15000.0,
            "dining_entertainment": 10000.0,
            "flights_hotels": 15000.0
        },
        "preferred_language": "EN"
    }

    # 1. First invocation: Cache MISS -> Runs pipeline -> Caches output
    resp1 = client.post("/api/v1/credit-cards/analyze", json=analyze_payload, headers=auth_headers)
    assert resp1.status_code == 200
    assert resp1.headers.get("x-cache-status") == "MISS"
    out = resp1.json()

    # Verify structured output schema conformance (Section 9.3)
    assert out["monthly_income_tier"] == "TIER_3_50K_TO_1L"
    assert "headline_summary" in out
    assert "credit_hygiene_audit" in out
    assert out["credit_hygiene_audit"]["utilization_pct"] == 20.0
    assert out["credit_hygiene_audit"]["utilization_zone"] == "GREEN_OPTIMAL"
    assert "30%" in out["credit_hygiene_audit"]["utilization_guidance"]
    assert "50%" in out["credit_hygiene_audit"]["utilization_guidance"]

    # Mid-cycle advice (30% of 300k is 90k; spend is 40k -> not triggered)
    assert out["mid_cycle_prepayment_advice"]["is_triggered"] is False

    # Anchor card protection
    assert out["anchor_card_protection"]["oldest_card_id"] == "HDFC_REGALIA_01"
    assert "NEVER close this card" in out["anchor_card_protection"]["never_close_warning"]

    # Sanity reminders
    assert len(out["sanity_reminders"]) >= 5

    # Recommended card mix (Mandatory RuPay UPI)
    mix = out["recommended_card_mix"]
    assert mix["mandatory_rupay_upi_card"]["is_rupay_upi"] is True
    assert mix["mandatory_rupay_upi_card"]["card_catalog_id"] in ("KIWI_AXIS_RUPAY", "KIWI_NEON")

    # 2. Second invocation: Fast Cache HIT from Redis
    resp2 = client.post("/api/v1/credit-cards/analyze", json=analyze_payload, headers=auth_headers)
    assert resp2.status_code == 200
    assert resp2.headers.get("x-cache-status") == "HIT"


def test_tc_cc_004_guest_mode_analyze_zero_persistent_writes(test_setup):
    client = test_setup["client"]
    guest_headers = {"X-Guest-Session-Id": str(uuid.uuid4())}

    analyze_payload = {
        "monthly_income_tier": "TIER_2_20K_TO_50K",
        "cards": [],
        "monthly_spend_profile": {"upispend": 5000.0}
    }

    resp = client.post("/api/v1/credit-cards/analyze", json=analyze_payload, headers=guest_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["existing_portfolio_diagnostics"]["is_blank_portfolio"] is True
    assert data["recommended_card_mix"]["mandatory_rupay_upi_card"]["is_rupay_upi"] is True


# ==============================================================================
# TC-CC-009: 5-GATE POST-LLM COMPLIANCE & OUTPUT LINTER
# ==============================================================================

def create_sample_context() -> LLMOrchestratorContext:
    return LLMOrchestratorContext(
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
        eligible_catalog_subset=["HDFC_REGALIA_GOLD", "KIWI_AXIS_RUPAY", "ICICI_AMAZON_PAY"],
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


def test_tc_cc_009_gate_1_utilization_guardrail_patch():
    """
    Gate 1: Verifies zone mismatch and legacy 3%/5% drift triggers S2 alert & auto-patch.
    """
    ctx = create_sample_context()
    catalog_repo = CardCatalogRepository()

    # Flawed output with zone mismatch (GREEN instead of RED_BREACH) and legacy drift ("5% utilization")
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
            "guidance": "Pay down immediately"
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
                "card_name": "Kiwi RuPay",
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
            "keep_downgrade_close_matrix": [
                {
                    "card_id": "OLD_ANCHOR_CARD",
                    "card_catalog_id": "HDFC_REGALIA_GOLD",
                    "card_name": "Regalia Gold",
                    "action": "KEEP",
                    "rationale": "Anchor card",
                    "safe_to_close": False
                }
            ]
        }
    }

    repaired = lint_llm_output(flawed_output, ctx, catalog_repo)

    # Verify auto-patch repaired zone to RED_BREACH and enforced 30%/50% guidance
    assert repaired.credit_hygiene_audit.utilization_zone == "RED_BREACH"
    assert repaired.credit_hygiene_audit.utilization_pct == 65.0
    assert ("30%" in repaired.credit_hygiene_audit.utilization_guidance or "30.0%" in repaired.credit_hygiene_audit.utilization_guidance)
    assert ("50%" in repaired.credit_hygiene_audit.utilization_guidance or "50.0%" in repaired.credit_hygiene_audit.utilization_guidance)

    # Verify S2 alert was logged
    s2_alerts = [a for a in LINTER_ALERT_AUDIT_LOG if a.gate == "GATE_1_UTILIZATION_GUARDRAIL"]
    assert len(s2_alerts) > 0


def test_tc_cc_009_gate_2_mandatory_rupay_upi_presence():
    """
    Gate 2: Verifies missing or non-UPI card in mandatory_rupay_upi_card triggers auto-patch.
    """
    ctx = create_sample_context()
    catalog_repo = CardCatalogRepository()

    # Flawed output with non-UPI card as mandatory_rupay_upi_card
    flawed_output = {
        "monthly_income_tier": "TIER_3_50K_TO_1L",
        "headline_summary": "Summary",
        "credit_hygiene_audit": {
            "utilization_pct": 65.0,
            "utilization_zone": "RED_BREACH",
            "utilization_guidance": "Maintain 30% utilization and never exceed 50% ceiling.",
            "score_assessment": "Good",
            "recent_inquiries_assessment": "0"
        },
        "mid_cycle_prepayment_advice": {"is_triggered": False, "guidance": "None", "prepayment_amount_inr": 0.0},
        "anchor_card_protection": {"oldest_card_id": "OLD_ANCHOR_CARD", "guidance": "Hold", "never_close_warning": "Warning"},
        "sanity_reminders": ["R1", "R2", "R3", "R4", "R5"],
        "how_your_spends_capitalize": {"primary_spend_driver": "UPI", "capitalization_strategy": "Cap", "category_breakdown": []},
        "redemption_wisdom": {"recommended_strategy": "Transfer", "high_value_partners": [], "low_value_warning": "Warn"},
        "recommended_card_mix": {
            # Non-UPI card provided as RuPay UPI card
            "mandatory_rupay_upi_card": {
                "card_catalog_id": "ICICI_AMAZON_PAY",  # VISA, not UPI!
                "card_name": "Amazon Pay ICICI",
                "issuer_bank": "ICICI Bank",
                "annual_fee_inr": 0.0,
                "effective_return_rate_pct": 1.0,
                "net_roi_inr": 1000.0,
                "is_rupay_upi": False,
                "justification": "Invalid"
            },
            "core_and_luxury_cards": []
        },
        "existing_portfolio_diagnostics": {"is_blank_portfolio": False, "overlap_and_fee_leakage": "None", "keep_downgrade_close_matrix": []}
    }

    repaired = lint_llm_output(flawed_output, ctx, catalog_repo)

    # Verify auto-patch replaced it with valid RuPay UPI card
    assert repaired.recommended_card_mix.mandatory_rupay_upi_card.is_rupay_upi is True
    assert repaired.recommended_card_mix.mandatory_rupay_upi_card.card_catalog_id in ("KIWI_AXIS_RUPAY", "KIWI_NEON")


def test_tc_cc_009_gate_3_catalog_grounding_strips_hallucinations():
    """
    Gate 3: Verifies hallucinated card catalog ID is caught and purged.
    """
    ctx = create_sample_context()
    catalog_repo = CardCatalogRepository()

    flawed_output = {
        "monthly_income_tier": "TIER_3_50K_TO_1L",
        "headline_summary": "Summary",
        "credit_hygiene_audit": {
            "utilization_pct": 65.0,
            "utilization_zone": "RED_BREACH",
            "utilization_guidance": "30% recommendation and 50% ceiling.",
            "score_assessment": "Good",
            "recent_inquiries_assessment": "0"
        },
        "mid_cycle_prepayment_advice": {"is_triggered": False, "guidance": "None", "prepayment_amount_inr": 0.0},
        "anchor_card_protection": {"oldest_card_id": "OLD_ANCHOR_CARD", "guidance": "Hold", "never_close_warning": "Warning"},
        "sanity_reminders": ["R1", "R2", "R3", "R4", "R5"],
        "how_your_spends_capitalize": {"primary_spend_driver": "UPI", "capitalization_strategy": "Cap", "category_breakdown": []},
        "redemption_wisdom": {"recommended_strategy": "Transfer", "high_value_partners": [], "low_value_warning": "Warn"},
        "recommended_card_mix": {
            "mandatory_rupay_upi_card": {
                "card_catalog_id": "KIWI_AXIS_RUPAY",
                "card_name": "Kiwi RuPay",
                "issuer_bank": "Axis Bank",
                "annual_fee_inr": 0.0,
                "effective_return_rate_pct": 1.5,
                "net_roi_inr": 1500.0,
                "is_rupay_upi": True,
                "justification": "Valid"
            },
            "core_and_luxury_cards": [
                {
                    "card_catalog_id": "HALLUCINATED_CARD_XYZ",  # Hallucinated!
                    "card_name": "Fake Super Card",
                    "issuer_bank": "Fake Bank",
                    "annual_fee_inr": 0.0,
                    "effective_return_rate_pct": 10.0,
                    "net_roi_inr": 10000.0,
                    "is_rupay_upi": False,
                    "justification": "Fake"
                }
            ]
        },
        "existing_portfolio_diagnostics": {"is_blank_portfolio": False, "overlap_and_fee_leakage": "None", "keep_downgrade_close_matrix": []}
    }

    repaired = lint_llm_output(flawed_output, ctx, catalog_repo)

    # Hallucinated card must be purged from core_and_luxury_cards
    core_ids = [c.card_catalog_id for c in repaired.recommended_card_mix.core_and_luxury_cards]
    assert "HALLUCINATED_CARD_XYZ" not in core_ids


def test_tc_cc_009_gate_4_anchor_card_safe_closure_lock():
    """
    Gate 4: Oldest anchor card must NEVER have CONSIDER_CLOSE.
    """
    ctx = create_sample_context()
    catalog_repo = CardCatalogRepository()

    flawed_output = {
        "monthly_income_tier": "TIER_3_50K_TO_1L",
        "headline_summary": "Summary",
        "credit_hygiene_audit": {
            "utilization_pct": 65.0,
            "utilization_zone": "RED_BREACH",
            "utilization_guidance": "30% recommendation and 50% ceiling.",
            "score_assessment": "Good",
            "recent_inquiries_assessment": "0"
        },
        "mid_cycle_prepayment_advice": {"is_triggered": False, "guidance": "None", "prepayment_amount_inr": 0.0},
        "anchor_card_protection": {"oldest_card_id": "OLD_ANCHOR_CARD", "guidance": "Hold", "never_close_warning": "Warning"},
        "sanity_reminders": ["R1", "R2", "R3", "R4", "R5"],
        "how_your_spends_capitalize": {"primary_spend_driver": "UPI", "capitalization_strategy": "Cap", "category_breakdown": []},
        "redemption_wisdom": {"recommended_strategy": "Transfer", "high_value_partners": [], "low_value_warning": "Warn"},
        "recommended_card_mix": {
            "mandatory_rupay_upi_card": {
                "card_catalog_id": "KIWI_AXIS_RUPAY",
                "card_name": "Kiwi RuPay",
                "issuer_bank": "Axis Bank",
                "annual_fee_inr": 0.0,
                "effective_return_rate_pct": 1.5,
                "net_roi_inr": 1500.0,
                "is_rupay_upi": True,
                "justification": "Valid"
            },
            "core_and_luxury_cards": []
        },
        "existing_portfolio_diagnostics": {
            "is_blank_portfolio": False,
            "overlap_and_fee_leakage": "None",
            "keep_downgrade_close_matrix": [
                {
                    "card_id": "OLD_ANCHOR_CARD",
                    "card_catalog_id": "HDFC_REGALIA_GOLD",
                    "card_name": "Regalia Gold",
                    "action": "CONSIDER_CLOSE",  # FORBIDDEN for anchor card!
                    "rationale": "Close this old card to save annual fee",
                    "safe_to_close": True
                }
            ]
        }
    }

    repaired = lint_llm_output(flawed_output, ctx, catalog_repo)

    # Must be locked to KEEP and safe_to_close = False
    matrix_item = repaired.existing_portfolio_diagnostics.keep_downgrade_close_matrix[0]
    assert matrix_item.action == "KEEP"
    assert matrix_item.safe_to_close is False
    assert "anchor" in matrix_item.rationale.lower()


def test_tc_cc_009_gate_5_pii_and_retired_brand_hard_block():
    """
    Gate 5: Leaked PAN, phone, email, card numbers or retired brands must raise
    LinterSecurityException (S1 Critical) and completely abort response emission.
    """
    ctx = create_sample_context()
    catalog_repo = CardCatalogRepository()

    valid_base = {
        "monthly_income_tier": "TIER_3_50K_TO_1L",
        "headline_summary": "Summary",
        "credit_hygiene_audit": {
            "utilization_pct": 65.0,
            "utilization_zone": "RED_BREACH",
            "utilization_guidance": "30% recommendation and 50% ceiling.",
            "score_assessment": "Good",
            "recent_inquiries_assessment": "0"
        },
        "mid_cycle_prepayment_advice": {"is_triggered": False, "guidance": "None", "prepayment_amount_inr": 0.0},
        "anchor_card_protection": {"oldest_card_id": "OLD_ANCHOR_CARD", "guidance": "Hold", "never_close_warning": "Warning"},
        "sanity_reminders": ["R1", "R2", "R3", "R4", "R5"],
        "how_your_spends_capitalize": {"primary_spend_driver": "UPI", "capitalization_strategy": "Cap", "category_breakdown": []},
        "redemption_wisdom": {"recommended_strategy": "Transfer", "high_value_partners": [], "low_value_warning": "Warn"},
        "recommended_card_mix": {
            "mandatory_rupay_upi_card": {
                "card_catalog_id": "KIWI_AXIS_RUPAY",
                "card_name": "Kiwi RuPay",
                "issuer_bank": "Axis Bank",
                "annual_fee_inr": 0.0,
                "effective_return_rate_pct": 1.5,
                "net_roi_inr": 1500.0,
                "is_rupay_upi": True,
                "justification": "Valid"
            },
            "core_and_luxury_cards": []
        },
        "existing_portfolio_diagnostics": {"is_blank_portfolio": False, "overlap_and_fee_leakage": "None", "keep_downgrade_close_matrix": []}
    }

    # 1. PAN leak in headline
    pan_leak = dict(valid_base)
    pan_leak["headline_summary"] = "Your PAN ABCDE1234F is registered with high spend."
    with pytest.raises(LinterSecurityException) as exc_info:
        lint_llm_output(pan_leak, ctx, catalog_repo)
    assert exc_info.value.alert.severity == AlertSeverity.S1

    # 2. Email leak in guidance
    email_leak = dict(valid_base)
    email_leak["headline_summary"] = "Contact customer.support@gmail.com for details."
    with pytest.raises(LinterSecurityException) as exc_info:
        lint_llm_output(email_leak, ctx, catalog_repo)
    assert exc_info.value.alert.severity == AlertSeverity.S1

    # 3. Mobile phone number leak
    mobile_leak = dict(valid_base)
    mobile_leak["headline_summary"] = "OTP sent to 9876543210 for verification."
    with pytest.raises(LinterSecurityException) as exc_info:
        lint_llm_output(mobile_leak, ctx, catalog_repo)
    assert exc_info.value.alert.severity == AlertSeverity.S1

    # 4. 16-digit card number leak
    card_leak = dict(valid_base)
    card_leak["headline_summary"] = "Your card 4111 2222 3333 4444 needs payment."
    with pytest.raises(LinterSecurityException) as exc_info:
        lint_llm_output(card_leak, ctx, catalog_repo)
    assert exc_info.value.alert.severity == AlertSeverity.S1

    # 5. Retired brand name leak
    brand_leak = dict(valid_base)
    brand_leak["headline_summary"] = "Powered by CreditSeva technology."
    with pytest.raises(LinterSecurityException) as exc_info:
        lint_llm_output(brand_leak, ctx, catalog_repo)
    assert exc_info.value.alert.severity == AlertSeverity.S1


def test_tc_cc_sla_latency_under_2500ms(test_setup):
    """
    Verifies that full Tab 4B orchestration and linter pipeline completes in < 2,500ms.
    """
    client = test_setup["client"]
    auth_headers = test_setup["auth_headers"]

    payload = {
        "monthly_income_tier": "TIER_4_1L_TO_3L",
        "cards": [
            {
                "card_id": "AXIS_ATLAS_01",
                "card_catalog_id": "AXIS_ATLAS",
                "credit_limit_inr": 500000.0,
                "current_outstanding_inr": 125000.0,
                "billing_cycle_day": 15,
                "opened_month_year": "2021-01-01",
                "is_anchor_oldest": True
            }
        ],
        "monthly_spend_profile": {
            "upispend": 25000.0,
            "flights_hotels": 50000.0,
            "dining_entertainment": 20000.0
        },
        "force_refresh": True  # Bypass cache to measure compute latency
    }

    start = time.perf_counter()
    resp = client.post("/api/v1/credit-cards/analyze", json=payload, headers=auth_headers)
    elapsed_ms = (time.perf_counter() - start) * 1000.0

    assert resp.status_code == 200
    assert elapsed_ms < 2500.0, f"Execution took {elapsed_ms:.2f}ms, exceeding 2,500ms SLA!"
