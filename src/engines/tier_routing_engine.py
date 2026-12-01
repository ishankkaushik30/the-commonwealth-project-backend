"""
The Wealth Project - 5-Tier Income Routing, RuPay UPI & Net ROI Engine
Parent Legal Entity: J Qube Innovations Private Limited
Phase 4: Deterministic Backend Calculation Engines (Sections 2.1, 2.2 & 6.4)
"""

from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from src.engines.reward_engine import (
    AnnualSpendVector,
    CardRewardCalculationResult,
    CardRewardProfile,
    RewardEngine,
)
from src.models import (
    BankingRelTierEnum,
    CardNetworkEnum,
    IncomeTierEnum,
)

KIWI_NEON_ANNUAL_FEE_INR: float = 999.0      # Kiwi Neon annual membership cost
KIWI_NEON_MIN_UPI_SPEND_INR: float = 150000.0 # ₹1,50,000 minimum annual UPI spend for Neon activation
KIWI_BASE_UPI_CASHBACK_RATE: float = 0.015   # 1.5% base LTF cashback
KIWI_NEON_UPI_CASHBACK_RATE: float = 0.05    # 5.0% boosted cashback
KIWI_NEON_INCREMENTAL_RATE: float = 0.035     # 5.0% - 1.5% = 3.5% additional return


class WaiverStatusEnum(str, Enum):
    RELATIONSHIP_WAIVED = "RELATIONSHIP_WAIVED"
    SPEND_WAIVED = "SPEND_WAIVED"
    FEE_PAYABLE = "FEE_PAYABLE"
    LIFETIME_FREE = "LIFETIME_FREE"


class CardRecommendationCandidate(BaseModel):
    card_id: str
    card_name: str
    issuer_bank: str
    network: CardNetworkEnum
    is_rupay_upi: bool = False
    is_lifetime_free: bool = False
    base_annual_fee_inr: float = 0.0
    fee_waiver_spend_threshold_inr: Optional[float] = None
    relationship_waiver_tier: Optional[BankingRelTierEnum] = None
    renewal_benefit_val_inr: float = 0.0
    guaranteed_stay_voucher_inr: float = 0.0
    target_income_tier: IncomeTierEnum
    reward_profile: CardRewardProfile


class CardEvaluationResult(BaseModel):
    card_id: str
    card_name: str
    issuer_bank: str
    network: CardNetworkEnum
    is_rupay_upi: bool
    is_lifetime_free: bool
    base_annual_fee_inr: float
    fee_gst_inr: float
    effective_fee_inr: float
    waiver_status: WaiverStatusEnum
    spend_gap_to_waive_inr: float
    total_annual_spend_inr: float
    luxury_value_inr: float
    renewal_bonus_value_inr: float
    guaranteed_stay_voucher_inr: float
    net_roi_inr: float
    effective_return_rate_pct: float
    is_suppressed: bool
    suppression_reason: Optional[str] = None
    is_kiwi_neon_recommended: bool = False


class TierRoutingEngine:
    """
    Deterministic 5-tier routing, mandatory RuPay UPI prioritization,
    fee waiver evaluation, and Net ROI suppression engine.
    """

    @classmethod
    def evaluate_fee_waiver(
        cls,
        candidate: CardRecommendationCandidate,
        annual_spend_inr: float,
        user_banking_tier: BankingRelTierEnum = BankingRelTierEnum.STANDARD
    ) -> tuple[float, WaiverStatusEnum, float]:
        """
        Calculates:
        - F_gst = 1.18 * base_fee
        1. Relationship Waiver: if user banking relationship tier matches, effective_fee = 0
        2. Spend Waiver: if annual spend >= waiver threshold, effective_fee = 0
        3. Else effective_fee = F_gst, spend_gap = W_c - S_annual
        """
        if candidate.is_lifetime_free or candidate.base_annual_fee_inr == 0:
            return 0.0, WaiverStatusEnum.LIFETIME_FREE, 0.0

        fee_gst = round(candidate.base_annual_fee_inr * 1.18, 2)

        # 1. Relationship Waiver check
        if candidate.relationship_waiver_tier:
            # Hierarchy: PRIVATE_WEALTH > BURGUNDY > PREMIER > STANDARD
            tier_weights = {
                BankingRelTierEnum.STANDARD: 1,
                BankingRelTierEnum.PREMIER: 2,
                BankingRelTierEnum.BURGUNDY: 3,
                BankingRelTierEnum.PRIVATE_WEALTH: 4
            }
            user_weight = tier_weights.get(user_banking_tier, 1)
            required_weight = tier_weights.get(candidate.relationship_waiver_tier, 99)
            if user_weight >= required_weight:
                return 0.0, WaiverStatusEnum.RELATIONSHIP_WAIVED, 0.0

        # 2. Spend Waiver check
        if candidate.fee_waiver_spend_threshold_inr:
            w_c = candidate.fee_waiver_spend_threshold_inr
            if annual_spend_inr >= w_c:
                return 0.0, WaiverStatusEnum.SPEND_WAIVED, 0.0
            spend_gap = round(max(0.0, w_c - annual_spend_inr), 2)
            return fee_gst, WaiverStatusEnum.FEE_PAYABLE, spend_gap

        return fee_gst, WaiverStatusEnum.FEE_PAYABLE, 0.0

    @classmethod
    def evaluate_kiwi_rupay_upi(
        cls,
        annual_upi_spend_inr: float
    ) -> CardEvaluationResult:
        """
        Deterministic Kiwi RuPay UPI & Kiwi Neon Membership evaluator:
        - Base: 1.5% LTF on UPI scan & pay.
        - Kiwi Neon: ₹999/yr for up to 5% cashback (3.5% incremental).
        - Rule: Only recommend Kiwi Neon when annual UPI spend >= ₹1,50,000 AND Net ROI > 0.
        """
        base_cashback = round(annual_upi_spend_inr * KIWI_BASE_UPI_CASHBACK_RATE, 2)

        # Evaluate Kiwi Neon breakeven
        neon_incremental_cashback = round(annual_upi_spend_inr * KIWI_NEON_INCREMENTAL_RATE, 2)
        neon_net_roi = round(neon_incremental_cashback - KIWI_NEON_ANNUAL_FEE_INR, 2)

        is_neon_eligible = (annual_upi_spend_inr >= KIWI_NEON_MIN_UPI_SPEND_INR) and (neon_net_roi > 0)

        if is_neon_eligible:
            # Boosted Neon Tier
            total_luxury_val = round(annual_upi_spend_inr * KIWI_NEON_UPI_CASHBACK_RATE, 2)
            eff_fee = KIWI_NEON_ANNUAL_FEE_INR
            net_roi = round(total_luxury_val - eff_fee, 2)
            err_pct = round((total_luxury_val / annual_upi_spend_inr) * 100.0, 2) if annual_upi_spend_inr > 0 else 0.0

            return CardEvaluationResult(
                card_id="KIWI_AXIS_RUPAY_NEON",
                card_name="Kiwi RuPay UPI (Neon Boosted)",
                issuer_bank="Axis Bank / Kiwi",
                network=CardNetworkEnum.RUPAY,
                is_rupay_upi=True,
                is_lifetime_free=False,
                base_annual_fee_inr=KIWI_NEON_ANNUAL_FEE_INR,
                fee_gst_inr=KIWI_NEON_ANNUAL_FEE_INR,
                effective_fee_inr=eff_fee,
                waiver_status=WaiverStatusEnum.FEE_PAYABLE,
                spend_gap_to_waive_inr=0.0,
                total_annual_spend_inr=round(annual_upi_spend_inr, 2),
                luxury_value_inr=total_luxury_val,
                renewal_bonus_value_inr=0.0,
                guaranteed_stay_voucher_inr=0.0,
                net_roi_inr=net_roi,
                effective_return_rate_pct=err_pct,
                is_suppressed=False,
                is_kiwi_neon_recommended=True
            )
        else:
            # Base 1.5% LTF Kiwi RuPay Tier
            err_pct = round(KIWI_BASE_UPI_CASHBACK_RATE * 100.0, 2)
            return CardEvaluationResult(
                card_id="KIWI_AXIS_RUPAY_LTF",
                card_name="Kiwi RuPay UPI Credit Card (LTF)",
                issuer_bank="Axis Bank / Kiwi",
                network=CardNetworkEnum.RUPAY,
                is_rupay_upi=True,
                is_lifetime_free=True,
                base_annual_fee_inr=0.0,
                fee_gst_inr=0.0,
                effective_fee_inr=0.0,
                waiver_status=WaiverStatusEnum.LIFETIME_FREE,
                spend_gap_to_waive_inr=0.0,
                total_annual_spend_inr=round(annual_upi_spend_inr, 2),
                luxury_value_inr=base_cashback,
                renewal_bonus_value_inr=0.0,
                guaranteed_stay_voucher_inr=0.0,
                net_roi_inr=base_cashback,
                effective_return_rate_pct=err_pct,
                is_suppressed=False,
                is_kiwi_neon_recommended=False
            )

    @classmethod
    def evaluate_card(
        cls,
        candidate: CardRecommendationCandidate,
        spends: AnnualSpendVector,
        user_banking_tier: BankingRelTierEnum = BankingRelTierEnum.STANDARD
    ) -> CardEvaluationResult:
        """
        Evaluates a single card candidate:
        - Calculates reward points & luxury value via RewardEngine
        - Computes fee waiver & effective fee
        - Computes NetROI_INR = LuxuryValue + RenewalBonus + StayVoucher - effective_fee
        - Applies Suppression Rule: NetROI <= 0 suppresses card recommendation!
        """
        total_spend = spends.total_annual_spend
        reward_result = RewardEngine.calculate_card_returns(candidate.reward_profile, spends)

        effective_fee, waiver_status, spend_gap = cls.evaluate_fee_waiver(
            candidate=candidate,
            annual_spend_inr=total_spend,
            user_banking_tier=user_banking_tier
        )

        fee_gst = round(candidate.base_annual_fee_inr * 1.18, 2) if candidate.base_annual_fee_inr > 0 else 0.0

        # Net Annual Value Offset:
        # NetROI = LuxuryValue + RenewalBonus + GuaranteedStayVoucher - effective_fee
        net_roi = round(
            reward_result.luxury_value_inr
            + candidate.renewal_benefit_val_inr
            + candidate.guaranteed_stay_voucher_inr
            - effective_fee,
            2
        )

        # Suppression Rule: Never recommend when NetROI <= 0
        is_suppressed = net_roi <= 0.0
        suppression_reason = None
        if is_suppressed:
            suppression_reason = (
                f"Suppressed: Net ROI is non-positive (₹{net_roi:,.2f} <= ₹0). "
                f"Effective fee (₹{effective_fee:,.2f}) exceeds projected rewards and renewal value (₹{reward_result.luxury_value_inr + candidate.renewal_benefit_val_inr:,.2f})."
            )

        return CardEvaluationResult(
            card_id=candidate.card_id,
            card_name=candidate.card_name,
            issuer_bank=candidate.issuer_bank,
            network=candidate.network,
            is_rupay_upi=candidate.is_rupay_upi,
            is_lifetime_free=candidate.is_lifetime_free,
            base_annual_fee_inr=candidate.base_annual_fee_inr,
            fee_gst_inr=fee_gst,
            effective_fee_inr=effective_fee,
            waiver_status=waiver_status,
            spend_gap_to_waive_inr=spend_gap,
            total_annual_spend_inr=round(total_spend, 2),
            luxury_value_inr=reward_result.luxury_value_inr,
            renewal_bonus_value_inr=candidate.renewal_benefit_val_inr,
            guaranteed_stay_voucher_inr=candidate.guaranteed_stay_voucher_inr,
            net_roi_inr=net_roi,
            effective_return_rate_pct=reward_result.effective_return_rate_pct,
            is_suppressed=is_suppressed,
            suppression_reason=suppression_reason
        )

    @classmethod
    def route_and_recommend(
        cls,
        income_tier: IncomeTierEnum,
        candidates: List[CardRecommendationCandidate],
        spends: AnnualSpendVector,
        user_banking_tier: BankingRelTierEnum = BankingRelTierEnum.STANDARD
    ) -> List[CardEvaluationResult]:
        """
        Routes across income tier, enforces mandatory RuPay UPI in every tier,
        filters out suppressed cards (NetROI <= 0), and sorts by Net ROI descending.
        """
        # Normalize income tier alias if needed
        tier_key = income_tier.value
        if "1_5L" in tier_key:
            tier_key = tier_key.replace("1_5L", "1L")

        results: List[CardEvaluationResult] = []

        # 1. Mandatory RuPay UPI Card for the tier
        upi_spend = spends.upi_daily
        # If Tier 2 or above, prioritize Kiwi RuPay UPI
        if income_tier in (
            IncomeTierEnum.TIER_2_20K_TO_50K,
            IncomeTierEnum.TIER_3_50K_TO_1L,
            IncomeTierEnum.TIER_3_50K_TO_1_5L,
            IncomeTierEnum.TIER_4_1L_TO_3L,
            IncomeTierEnum.TIER_4_1_5L_TO_3L,
            IncomeTierEnum.TIER_5_3L_PLUS
        ):
            kiwi_upi = cls.evaluate_kiwi_rupay_upi(upi_spend)
            results.append(kiwi_upi)
        else:
            # Tier 1 RuPay UPI LTF
            results.append(cls.evaluate_kiwi_rupay_upi(upi_spend))

        # 2. Evaluate catalog cards for the tier
        for candidate in candidates:
            # Check tier eligibility
            cand_tier_val = candidate.target_income_tier.value.replace("1_5L", "1L")
            if cand_tier_val != tier_key:
                continue

            eval_res = cls.evaluate_card(candidate, spends, user_banking_tier)
            if not eval_res.is_suppressed:
                results.append(eval_res)

        # Sort non-UPI recommendations by Net ROI descending
        rupay_cards = [r for r in results if r.is_rupay_upi]
        other_cards = [r for r in results if not r.is_rupay_upi]
        other_cards.sort(key=lambda x: x.net_roi_inr, reverse=True)

        return rupay_cards + other_cards
