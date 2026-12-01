"""
Phase 4 Unit & Boundary Tests: Deterministic Calculation Engines & Catalog Logic
Parent Legal Entity: J Qube Innovations Private Limited

Covers:
- Section 6.1: Utilization & 30%/50% Guardrail Engine, Boundary Tests (30.00%, 30.01%, 50.00%, 50.01%), Prepayment, Safe Card Closure
- Section 6.2: Minimum Amount Due (MAD) Compounding Debt Trap, 60-Month Cap, Multiplier
- Section 6.3: Points-to-Luxury Multiplier & Effective Return Rate (ERR)
- Sections 2.1, 2.2, 6.4: 5-Tier Income Routing, RuPay UPI, Kiwi Neon Breakeven Verification, Fee Waivers & Net ROI Suppression
- Section 7.4: Devaluation & New-Launch Matcher with Inquiry Guardrail
- Diagnostic SLA Performance Verification (< 2,500ms)
"""

import time
import uuid
from datetime import date, datetime
from decimal import Decimal
import pytest
from fastapi.testclient import TestClient

from src.engines import (
    GUARDRAIL_UTIL_PCT,
    RECOMMENDED_UTIL_PCT,
    AnnualSpendVector,
    CardClosureAnalysis,
    CardEvaluationResult,
    CardRecommendationCandidate,
    CardRewardProfile,
    CardUtilizationInput,
    DevaluationAndLaunchMatcher,
    MADDebtTrapCalculator,
    MidCyclePrepaymentAdvice,
    RewardEngine,
    TierRoutingEngine,
    UtilizationEngine,
    UtilizationMetrics,
    WaiverStatusEnum,
)
from src.gateway import create_gateway_app
from src.models import (
    BankingRelTierEnum,
    CardDevaluationEvent,
    CardNetworkEnum,
    DevaluationChangeTypeEnum,
    DevaluationSeverityEnum,
    IncomeTierEnum,
    NewCardLaunch,
    UtilizationZoneEnum,
)
from src.redis_cache import CreditIntelligenceCacheManager


# ==============================================================================
# 1. UTILIZATION & 30% / 50% BOUNDARY TESTS (SECTION 6.1)
# ==============================================================================

def test_utilization_boundaries_and_zones():
    """
    Exact boundary verification:
    - <= 30.00% -> GREEN_OPTIMAL
    - 30.01% - 50.00% -> AMBER_WARNING
    - > 50.00% -> RED_BREACH
    """
    # 1. Exact 30.00% Boundary -> GREEN_OPTIMAL
    cards_30_exact = [
        CardUtilizationInput(card_id="c1", credit_limit_inr=100000.0, current_outstanding_inr=30000.0)
    ]
    res_30 = UtilizationEngine.calculate_utilization(cards_30_exact)
    assert res_30.utilization_pct == 30.00
    assert res_30.utilization_zone == UtilizationZoneEnum.GREEN_OPTIMAL
    assert res_30.paydown_30_inr == 0.0
    assert res_30.paydown_50_inr == 0.0

    # 2. Exact 30.01% Boundary -> AMBER_WARNING
    cards_30_01 = [
        CardUtilizationInput(card_id="c1", credit_limit_inr=100000.0, current_outstanding_inr=30010.0)
    ]
    res_30_01 = UtilizationEngine.calculate_utilization(cards_30_01)
    assert res_30_01.utilization_pct == 30.01
    assert res_30_01.utilization_zone == UtilizationZoneEnum.AMBER_WARNING
    assert res_30_01.paydown_30_inr == 10.0  # 30,010 - 30,000
    assert res_30_01.paydown_50_inr == 0.0

    # 3. Exact 50.00% Boundary -> AMBER_WARNING
    cards_50_exact = [
        CardUtilizationInput(card_id="c1", credit_limit_inr=100000.0, current_outstanding_inr=50000.0)
    ]
    res_50 = UtilizationEngine.calculate_utilization(cards_50_exact)
    assert res_50.utilization_pct == 50.00
    assert res_50.utilization_zone == UtilizationZoneEnum.AMBER_WARNING
    assert res_50.paydown_30_inr == 20000.0
    assert res_50.paydown_50_inr == 0.0

    # 4. Exact 50.01% Boundary -> RED_BREACH
    cards_50_01 = [
        CardUtilizationInput(card_id="c1", credit_limit_inr=100000.0, current_outstanding_inr=50010.0)
    ]
    res_50_01 = UtilizationEngine.calculate_utilization(cards_50_01)
    assert res_50_01.utilization_pct == 50.01
    assert res_50_01.utilization_zone == UtilizationZoneEnum.RED_BREACH
    assert res_50_01.paydown_30_inr == 20010.0
    assert res_50_01.paydown_50_inr == 10.0


def test_mid_cycle_prepayment_trigger():
    """
    Prepayment Trigger:
    Triggered when S_month > 0.30 * L_total:
    - Prepayment amount = max(0, S_month - 0.30 * L_total)
    - Prepayment day = billing_cycle_day - 3
    """
    total_limit = 500000.0
    threshold_30 = 150000.0  # 30% of 5L

    # 1. Monthly spend <= 30% (₹1,20,000) -> NOT triggered
    advice_safe = UtilizationEngine.evaluate_mid_cycle_prepayment(
        monthly_spend_inr=120000.0,
        total_limit_inr=total_limit,
        billing_cycle_day=15
    )
    assert advice_safe.is_prepayment_triggered is False
    assert advice_safe.recommended_prepayment_amount_inr == 0.0

    # 2. Monthly spend > 30% (₹2,20,000) -> Triggered
    advice_triggered = UtilizationEngine.evaluate_mid_cycle_prepayment(
        monthly_spend_inr=220000.0,
        total_limit_inr=total_limit,
        billing_cycle_day=15
    )
    assert advice_triggered.is_prepayment_triggered is True
    assert advice_triggered.recommended_prepayment_amount_inr == 70000.0  # 2,20,000 - 1,50,000
    assert advice_triggered.recommended_prepayment_day == 12             # 15 - 3


def test_safe_card_closure_guardrails():
    """
    Card Closure Rules:
    - Oldest anchor card -> can_close = False
    - Post-close utilization > 50% -> can_close = False
    - Post-close utilization > 30% -> can_close = True with advisory warning
    - Post-close utilization <= 30% -> can_close = True, safe
    """
    cards = [
        CardUtilizationInput(card_id="c_oldest", credit_limit_inr=200000.0, current_outstanding_inr=10000.0, is_oldest_card=True),
        CardUtilizationInput(card_id="c_large_limit", credit_limit_inr=400000.0, current_outstanding_inr=50000.0),
        CardUtilizationInput(card_id="c_small_limit", credit_limit_inr=100000.0, current_outstanding_inr=5000.0)
    ]
    # Total Limit = 700,000 | Total Balance = 65,000 (Initial Util = 9.29%)

    # Rule 1: Attempt to close oldest anchor card -> BLOCKED
    res_oldest = UtilizationEngine.evaluate_card_closure("c_oldest", cards, oldest_card_id="c_oldest")
    assert res_oldest.can_close is False
    assert "oldest anchor card" in res_oldest.block_reason.lower()

    # Rule 2: Close card that leaves remaining utilization > 50%
    # If remaining limit is 50,000 and total balance is 35,000 (70% util) -> BLOCKED
    high_util_cards = [
        CardUtilizationInput(card_id="c1", credit_limit_inr=100000.0, current_outstanding_inr=30000.0),
        CardUtilizationInput(card_id="c2", credit_limit_inr=50000.0, current_outstanding_inr=5000.0)
    ]
    # Total limit = 150k, total bal = 35k. Close c1 -> remaining limit = 50k, bal = 35k -> Util = 70%
    res_red = UtilizationEngine.evaluate_card_closure("c1", high_util_cards, oldest_card_id="c2")
    assert res_red.can_close is False
    assert res_red.post_closure_utilization_pct == 70.00
    assert "50% bureau ceiling" in res_red.block_reason

    # Rule 3: Close card that elevates utilization between 30% and 50% -> ALLOWED WITH ADVISORY
    amber_cards = [
        CardUtilizationInput(card_id="c1", credit_limit_inr=100000.0, current_outstanding_inr=40000.0),
        CardUtilizationInput(card_id="c2", credit_limit_inr=100000.0, current_outstanding_inr=0.0)
    ]
    # Close c2 -> remaining limit = 100k, bal = 40k -> Util = 40%
    res_amber = UtilizationEngine.evaluate_card_closure("c2", amber_cards, oldest_card_id="c1")
    assert res_amber.can_close is True
    assert res_amber.has_advisory_warning is True
    assert res_amber.post_closure_utilization_pct == 40.00
    assert "30%" in res_amber.advisory_message

    # Rule 4: Clean safe closure (post-close <= 30%)
    safe_cards = [
        CardUtilizationInput(card_id="c1", credit_limit_inr=300000.0, current_outstanding_inr=30000.0),
        CardUtilizationInput(card_id="c2", credit_limit_inr=100000.0, current_outstanding_inr=0.0)
    ]
    # Close c2 -> remaining limit = 300k, bal = 30k -> Util = 10%
    res_safe = UtilizationEngine.evaluate_card_closure("c2", safe_cards, oldest_card_id="c1")
    assert res_safe.can_close is True
    assert res_safe.has_advisory_warning is False
    assert res_safe.post_closure_utilization_pct == 10.00


# ==============================================================================
# 2. MINIMUM AMOUNT DUE (MAD) DEBT TRAP CALCULATOR (SECTION 6.2)
# ==============================================================================

def test_mad_debt_trap_simulation_60m_cap():
    """
    Simulates ₹1,00,000 balance paying only 5% MAD:
    - 42% APR (3.5% monthly) + 18% GST on interest
    - Verifies 60-month cap behavior and severe multiplier.
    """
    sim = MADDebtTrapCalculator.simulate_mad_payoff(
        statement_balance_inr=100000.0,
        apr=0.42,
        display_cap_months=60
    )

    assert sim.initial_statement_balance_inr == 100000.0
    assert sim.reaches_60m_cap is True
    assert len(sim.schedule) == 60
    assert sim.remaining_balance_at_60m_inr > 0.0

    # Multiplier: total interest and GST paid is massive
    assert sim.total_interest_and_gst_lost_inr > 50000.0
    assert sim.extra_cost_multiplier > 1.50
    assert "DEBT TRAP ALERT" in sim.summary_warning


def test_mad_debt_trap_payoff_under_60m():
    """
    Simulates a small balance of ₹2,500 clearing within 60 months.
    """
    sim = MADDebtTrapCalculator.simulate_mad_payoff(
        statement_balance_inr=2500.0,
        apr=0.42,
        display_cap_months=60
    )
    assert sim.reaches_60m_cap is False
    assert sim.remaining_balance_at_60m_inr == 0.0
    assert sim.total_months_to_clear < 60
    assert sim.extra_cost_multiplier > 1.0


def test_mad_debt_trap_custom_monthly_mad_pct():
    """
    Verifies that changing monthly_mad_pct dynamically alters payment schedule:
    - 10% MAD pays down balance significantly faster than 5% default.
    - Total interest and GST lost is lower at 10% vs 5%.
    """
    sim_5 = MADDebtTrapCalculator.simulate_mad_payoff(
        statement_balance_inr=50000.0,
        apr=0.42,
        monthly_mad_pct=5.0
    )
    sim_10 = MADDebtTrapCalculator.simulate_mad_payoff(
        statement_balance_inr=50000.0,
        apr=0.42,
        monthly_mad_pct=10.0
    )

    assert sim_5.monthly_mad_pct == 5.0
    assert sim_10.monthly_mad_pct == 10.0
    assert sim_10.total_interest_and_gst_lost_inr < sim_5.total_interest_and_gst_lost_inr
    assert sim_10.extra_cost_multiplier < sim_5.extra_cost_multiplier
    assert sim_10.remaining_balance_at_60m_inr < sim_5.remaining_balance_at_60m_inr


# ==============================================================================
# 3. REWARD ENGINE & ERR CALCULATION (SECTION 6.3)
# ==============================================================================

def test_reward_engine_points_to_luxury_multiplier():
    """
    Calculates points, milestone unlock, transfer multiplier, and ERR%:
    - Spends: ₹10,00,000 total (Flights/Hotels ₹3L, Online ₹4L, Dining ₹3L)
    - Infinia profile: SmartBuy 33.3%, Base 3.33%, 1:1 Accor/Krisflyer (₹1/pt)
    """
    spends = AnnualSpendVector(
        upi_daily=0.0,
        travel_flights_hotels=300000.0,
        online_shopping=400000.0,
        utilities_bills=0.0,
        groceries_dining=300000.0,
        forex_international=0.0,
        tax_insurance_other=0.0
    )
    assert spends.total_annual_spend == 1000000.0

    infinia_profile = CardRewardProfile(
        card_id="HDFC_INFINIA",
        card_name="HDFC Infinia Metal",
        issuer_bank="HDFC Bank",
        category_earn_rates={
            "travel_flights_hotels": 0.1666,  # 16.66% on travel SmartBuy
            "online_shopping": 0.0333,       # 3.33% base
            "groceries_dining": 0.0333,
            "base": 0.0333
        },
        category_caps={
            "travel_flights_hotels": 100000.0  # Cap of 1L points
        },
        milestones=[
            {"spend_threshold": 1000000.0, "bonus_points": 10000.0}
        ],
        best_transfer_ratio=1.0,
        partner_inr_per_unit=1.0  # ₹1.00 per unit for luxury redemption
    )

    res = RewardEngine.calculate_card_returns(infinia_profile, spends)

    assert res.total_annual_spend_inr == 1000000.0
    # Travel: 300,000 * 0.1666 = 49,980
    # Online: 400,000 * 0.0333 = 13,320
    # Dining: 300,000 * 0.0333 = 9,990
    # Base sum = 73,290. Milestone bonus = 10,000 -> Total = 83,290
    assert res.milestone_bonus_points == 10000.0
    assert res.total_points_annual > 80000.0
    assert res.luxury_value_inr == res.total_points_annual * 1.0 * 1.0
    # ERR% should be around ~8.33%
    assert res.effective_return_rate_pct >= 8.00


# ==============================================================================
# 4. 5-TIER ROUTING, KIWI NEON & NET ROI SUPPRESSION (SECTIONS 2.1, 2.2, 6.4)
# ==============================================================================

def test_kiwi_neon_breakeven_verification():
    """
    Kiwi Neon Rule:
    - Base 1.5% LTF on UPI.
    - Neon ₹999 fee for 5% cashback (3.5% incremental).
    - Breakeven spend threshold: ₹999 / 0.035 = ₹28,543.
    - Rule: Only recommend Neon if annual UPI spend >= ₹1,50,000 AND Net ROI > 0!
    """
    # 1. Spend = ₹50,000 (< ₹1.5L ceiling) -> Kiwi Neon NOT recommended, LTF selected
    res_low = TierRoutingEngine.evaluate_kiwi_rupay_upi(annual_upi_spend_inr=50000.0)
    assert res_low.is_kiwi_neon_recommended is False
    assert res_low.is_lifetime_free is True
    assert res_low.effective_fee_inr == 0.0
    assert res_low.luxury_value_inr == 750.0  # 50,000 * 1.5%
    assert res_low.net_roi_inr == 750.0

    # 2. Spend = ₹2,00,000 (>= ₹1.5L) -> Kiwi Neon recommended with positive Net ROI
    res_high = TierRoutingEngine.evaluate_kiwi_rupay_upi(annual_upi_spend_inr=200000.0)
    assert res_high.is_kiwi_neon_recommended is True
    assert res_high.effective_fee_inr == 999.0
    assert res_high.luxury_value_inr == 10000.0  # 2,00,000 * 5.0%
    assert res_high.net_roi_inr == 9001.0        # 10,000 - 999


def test_fee_waivers_relationship_and_spend():
    """
    Tests:
    1. Relationship Waiver: Burgundy user gets fee waived on Axis card.
    2. Spend Waiver: Spending >= ₹8,00,000 waives fee on TravelOne.
    3. Fee Payable: Spending < threshold charges 1.18 * base_fee.
    """
    candidate_travelone = CardRecommendationCandidate(
        card_id="HSBC_TRAVELONE",
        card_name="HSBC TravelOne",
        issuer_bank="HSBC",
        network=CardNetworkEnum.MASTERCARD,
        is_rupay_upi=False,
        is_lifetime_free=False,
        base_annual_fee_inr=4999.0,
        fee_waiver_spend_threshold_inr=800000.0,
        relationship_waiver_tier=BankingRelTierEnum.PREMIER,
        target_income_tier=IncomeTierEnum.TIER_4_1_5L_TO_3L,
        reward_profile=CardRewardProfile(
            card_id="HSBC_TRAVELONE",
            card_name="HSBC TravelOne",
            issuer_bank="HSBC",
            category_earn_rates={"base": 0.02}
        )
    )

    # 1. Relationship Waiver: User has PREMIER relationship
    fee_rel, status_rel, _ = TierRoutingEngine.evaluate_fee_waiver(
        candidate=candidate_travelone,
        annual_spend_inr=200000.0,  # Below spend waiver
        user_banking_tier=BankingRelTierEnum.PREMIER
    )
    assert fee_rel == 0.0
    assert status_rel == WaiverStatusEnum.RELATIONSHIP_WAIVED

    # 2. Spend Waiver: User spends ₹8,50,000 (STANDARD banking tier)
    fee_spend, status_spend, _ = TierRoutingEngine.evaluate_fee_waiver(
        candidate=candidate_travelone,
        annual_spend_inr=850000.0,
        user_banking_tier=BankingRelTierEnum.STANDARD
    )
    assert fee_spend == 0.0
    assert status_spend == WaiverStatusEnum.SPEND_WAIVED

    # 3. Fee Payable: User spends ₹5,00,000 (STANDARD tier)
    fee_pay, status_pay, gap = TierRoutingEngine.evaluate_fee_waiver(
        candidate=candidate_travelone,
        annual_spend_inr=500000.0,
        user_banking_tier=BankingRelTierEnum.STANDARD
    )
    assert fee_pay == round(4999.0 * 1.18, 2)
    assert status_pay == WaiverStatusEnum.FEE_PAYABLE
    assert gap == 300000.0  # 800,000 - 500,000


def test_suppression_rule_when_net_roi_non_positive():
    """
    Suppression Rule: Never recommend a paid card when NetROI <= 0!
    """
    expensive_low_return_card = CardRecommendationCandidate(
        card_id="SUPER_PREMIUM_EXPENSIVE",
        card_name="Ultra High Fee Card",
        issuer_bank="Luxury Bank",
        network=CardNetworkEnum.VISA,
        is_rupay_upi=False,
        is_lifetime_free=False,
        base_annual_fee_inr=50000.0,  # ₹59,000 with GST
        fee_waiver_spend_threshold_inr=5000000.0,
        renewal_benefit_val_inr=5000.0,
        guaranteed_stay_voucher_inr=0.0,
        target_income_tier=IncomeTierEnum.TIER_4_1L_TO_3L,
        reward_profile=CardRewardProfile(
            card_id="SUPER_PREMIUM_EXPENSIVE",
            card_name="Ultra High Fee Card",
            issuer_bank="Luxury Bank",
            category_earn_rates={"base": 0.01}
        )
    )

    # User with modest spend of ₹2,00,000
    spends = AnnualSpendVector(online_shopping=200000.0)
    eval_res = TierRoutingEngine.evaluate_card(
        candidate=expensive_low_return_card,
        spends=spends,
        user_banking_tier=BankingRelTierEnum.STANDARD
    )

    # Rewards = 2,000, Renewal = 5,000 -> Total = 7,000. Fee = 59,000 -> Net ROI = -52,000
    assert eval_res.net_roi_inr < 0.0
    assert eval_res.is_suppressed is True
    assert "Net ROI is non-positive" in eval_res.suppression_reason


# ==============================================================================
# 5. DEVALUATION & NEW-LAUNCH MATCHER WITH INQUIRY GUARDRAIL (SECTION 7.4)
# ==============================================================================

def test_devaluation_event_matching():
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

    alerts = DevaluationAndLaunchMatcher.match_devaluations(held_cards, events)
    # Only AXIS_MAGNUS matches; ICICI Amazon Pay is not held
    assert len(alerts) == 1
    assert alerts[0].card_catalog_id == "AXIS_MAGNUS"
    assert alerts[0].severity == DevaluationSeverityEnum.HIGH


def test_new_card_launch_inquiry_guardrail():
    """
    New card launches surface ONLY when:
    - recent_hard_inquiries_6m < 2
    - NetROI > 0
    """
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
            early_bird_perks="10,000 bonus miles on first swipe"
        )
    ]

    spends = AnnualSpendVector(travel_flights_hotels=200000.0)

    # 1. Clean bureau (0 inquiries) -> Recommended
    recs_clean = DevaluationAndLaunchMatcher.filter_new_card_launches(
        launches=launches,
        candidates_map={"NEW_TRAVEL_CARD": candidate},
        spends=spends,
        recent_hard_inquiries_6m=0
    )
    assert len(recs_clean) == 1
    assert recs_clean[0].is_eligible is True

    # 2. Inquiries = 2 (Guardrail breached) -> Suppressed
    recs_inq = DevaluationAndLaunchMatcher.filter_new_card_launches(
        launches=launches,
        candidates_map={"NEW_TRAVEL_CARD": candidate},
        spends=spends,
        recent_hard_inquiries_6m=2
    )
    assert len(recs_inq) == 0


# ==============================================================================
# 6. PERFORMANCE & LATENCY SLA (< 2,500ms)
# ==============================================================================

def test_calculation_engines_performance_sla():
    """
    Verifies that all deterministic calculation engines execute well under
    the 2,500ms platform SLA (typically < 20ms).
    """
    start_time = time.perf_counter()

    # 1. Run Utilization Engine
    cards = [
        CardUtilizationInput(card_id=f"c_{i}", credit_limit_inr=100000.0, current_outstanding_inr=25000.0)
        for i in range(5)
    ]
    util_res = UtilizationEngine.calculate_utilization(cards)
    prepay_res = UtilizationEngine.evaluate_mid_cycle_prepayment(150000.0, util_res.total_limit_inr)
    closure_res = UtilizationEngine.evaluate_card_closure("c_1", cards, oldest_card_id="c_0")

    # 2. Run MAD Calculator
    mad_res = MADDebtTrapCalculator.simulate_mad_payoff(75000.0)

    # 3. Run Reward Engine & Tier Routing
    spends = AnnualSpendVector(upi_daily=180000.0, travel_flights_hotels=250000.0, online_shopping=300000.0)
    kiwi_res = TierRoutingEngine.evaluate_kiwi_rupay_upi(spends.upi_daily)

    elapsed_ms = (time.perf_counter() - start_time) * 1000.0

    assert elapsed_ms < 2500.0, f"Calculation engines exceeded 2,500ms SLA: took {elapsed_ms:.2f}ms"
    # Even more strictly, deterministic Python logic completes in < 50ms
    assert elapsed_ms < 100.0
