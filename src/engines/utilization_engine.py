"""
The Wealth Project - Utilization & 30% / 50% Guardrail Engine
Parent Legal Entity: J Qube Innovations Private Limited
Phase 4: Deterministic Backend Calculation Engines (Section 6.1)
"""

from typing import Dict, List, Optional, Union
from uuid import UUID
from pydantic import AliasChoices, BaseModel, Field

from src.models import UtilizationZoneEnum

# Hard-coded deterministic bureau thresholds per LLD Section 6.1
RECOMMENDED_UTIL_PCT: float = 30.0  # The Wealth Project recommendation
GUARDRAIL_UTIL_PCT: float = 50.0    # CIBIL & credit bureau maximum ceiling


class CardUtilizationInput(BaseModel):
    card_id: str
    credit_limit_inr: float = Field(ge=0, validation_alias=AliasChoices("credit_limit_inr", "credit_limit"))
    current_outstanding_inr: float = Field(
        default=0.0,
        ge=0,
        validation_alias=AliasChoices("current_outstanding_inr", "current_outstanding"),
    )
    billing_cycle_day: int = Field(default=15, ge=1, le=31)
    is_oldest_card: bool = Field(default=False, validation_alias=AliasChoices("is_oldest_card", "is_anchor_oldest"))


class UtilizationMetrics(BaseModel):
    total_limit_inr: float
    total_outstanding_inr: float
    utilization_pct: float
    utilization_zone: UtilizationZoneEnum
    paydown_30_inr: float
    paydown_50_inr: float
    is_under_recommended: bool
    is_breaching_guardrail: bool


class MidCyclePrepaymentAdvice(BaseModel):
    is_prepayment_triggered: bool
    monthly_spend_inr: float
    threshold_30_inr: float
    recommended_prepayment_amount_inr: float
    recommended_prepayment_day: int
    advice_summary: str


class CardClosureAnalysis(BaseModel):
    card_id: str
    card_limit_inr: float
    card_outstanding_inr: float
    post_closure_total_limit_inr: float
    post_closure_utilization_pct: float
    can_close: bool
    is_oldest_card: bool
    has_advisory_warning: bool
    block_reason: Optional[str] = None
    advisory_message: Optional[str] = None


class UtilizationEngine:
    """
    Deterministic calculation engine for credit card utilization, 
    prepayment triggers, and safe card closure guardrails.
    """

    @classmethod
    def calculate_utilization(cls, cards: List[CardUtilizationInput]) -> UtilizationMetrics:
        """
        Given active cards i = 1..n:
        - L_total = sum(L_i), B_total = sum(B_i)
        - U_pct = 0 if L_total == 0 else round((B_total / L_total) * 100, 2)
        - Paydown_30% = max(0, B_total - 0.30 * L_total)
        - Paydown_50% = max(0, B_total - 0.50 * L_total)
        - Zone: GREEN_OPTIMAL (<= 30%), AMBER_WARNING (30% - 50%), RED_BREACH (> 50%)
        """
        total_limit = sum(c.credit_limit_inr for c in cards)
        total_outstanding = sum(c.current_outstanding_inr for c in cards)

        if total_limit == 0:
            u_pct = 0.0
        else:
            u_pct = round((total_outstanding / total_limit) * 100.0, 2)

        # Precise boundary checks: <= 30.00% is GREEN, <= 50.00% is AMBER, > 50.00% is RED
        if u_pct <= RECOMMENDED_UTIL_PCT:
            zone = UtilizationZoneEnum.GREEN_OPTIMAL
        elif u_pct <= GUARDRAIL_UTIL_PCT:
            zone = UtilizationZoneEnum.AMBER_WARNING
        else:
            zone = UtilizationZoneEnum.RED_BREACH

        paydown_30 = round(max(0.0, total_outstanding - (RECOMMENDED_UTIL_PCT / 100.0) * total_limit), 2)
        paydown_50 = round(max(0.0, total_outstanding - (GUARDRAIL_UTIL_PCT / 100.0) * total_limit), 2)

        return UtilizationMetrics(
            total_limit_inr=round(total_limit, 2),
            total_outstanding_inr=round(total_outstanding, 2),
            utilization_pct=u_pct,
            utilization_zone=zone,
            paydown_30_inr=paydown_30,
            paydown_50_inr=paydown_50,
            is_under_recommended=(u_pct <= RECOMMENDED_UTIL_PCT),
            is_breaching_guardrail=(u_pct > GUARDRAIL_UTIL_PCT)
        )

    @classmethod
    def evaluate_mid_cycle_prepayment(
        cls,
        monthly_spend_inr: float,
        total_limit_inr: float,
        billing_cycle_day: int = 15
    ) -> MidCyclePrepaymentAdvice:
        """
        Mid-Cycle Prepayment Trigger:
        Whenever S_month > 0.30 * L_total:
        - prepayment date: billing_cycle_day - 3 days
        - prepayment amount: max(0, S_month - 0.30 * L_total)
        """
        threshold_30 = round(0.30 * total_limit_inr, 2)
        is_triggered = monthly_spend_inr > threshold_30

        if is_triggered:
            prepayment_amount = round(max(0.0, monthly_spend_inr - threshold_30), 2)
            # Cycle day - 3 days (wrap to 28 if <= 0)
            target_day = billing_cycle_day - 3
            if target_day <= 0:
                target_day += 28

            advice = (
                f"Mid-cycle prepayment recommended: Monthly spend (₹{monthly_spend_inr:,.2f}) "
                f"exceeds 30% limit threshold (₹{threshold_30:,.2f}). Prepay ₹{prepayment_amount:,.2f} "
                f"by day {target_day} ({billing_cycle_day - 3 if billing_cycle_day > 3 else target_day}th of the month) "
                f"to prevent reporting high utilization to bureau."
            )
        else:
            prepayment_amount = 0.0
            target_day = max(1, billing_cycle_day - 3)
            advice = "Monthly spend is within optimal 30% utilization ceiling. No mid-cycle prepayment required."

        return MidCyclePrepaymentAdvice(
            is_prepayment_triggered=is_triggered,
            monthly_spend_inr=round(monthly_spend_inr, 2),
            threshold_30_inr=threshold_30,
            recommended_prepayment_amount_inr=prepayment_amount,
            recommended_prepayment_day=target_day,
            advice_summary=advice
        )

    @classmethod
    def evaluate_card_closure(
        cls,
        card_id: str,
        cards: List[CardUtilizationInput],
        oldest_card_id: Optional[str] = None
    ) -> CardClosureAnalysis:
        """
        Safe Card Closure Guardrail:
        Before proposing closure of card k:
        - U_post-close(k) = (B_total / (L_total - L_k)) * 100
        - Set can_close = false if:
          * card_k == oldest_card_id
          * L_total - L_k <= 0
          * U_post-close(k) > 50.00%
        - Flag advisory warning if U_post-close(k) > 30.00%
        """
        target_card = next((c for c in cards if c.card_id == card_id), None)
        if not target_card:
            raise ValueError(f"Card with id '{card_id}' not found in active card list.")

        total_limit = sum(c.credit_limit_inr for c in cards)
        total_outstanding = sum(c.current_outstanding_inr for c in cards)

        is_oldest = (card_id == oldest_card_id) or target_card.is_oldest_card
        post_close_limit = total_limit - target_card.credit_limit_inr

        # Rule 1: Cannot close oldest anchor card
        if is_oldest:
            return CardClosureAnalysis(
                card_id=card_id,
                card_limit_inr=target_card.credit_limit_inr,
                card_outstanding_inr=target_card.current_outstanding_inr,
                post_closure_total_limit_inr=post_close_limit,
                post_closure_utilization_pct=0.0,
                can_close=False,
                is_oldest_card=True,
                has_advisory_warning=False,
                block_reason="Cannot close oldest anchor card. Closing your oldest tradeline shortens your average credit history length and damages your CIBIL score."
            )

        # Rule 2: Limit exhaustion
        if post_close_limit <= 0:
            return CardClosureAnalysis(
                card_id=card_id,
                card_limit_inr=target_card.credit_limit_inr,
                card_outstanding_inr=target_card.current_outstanding_inr,
                post_closure_total_limit_inr=post_close_limit,
                post_closure_utilization_pct=100.0 if total_outstanding > 0 else 0.0,
                can_close=False,
                is_oldest_card=False,
                has_advisory_warning=False,
                block_reason="Closing this card leaves zero remaining credit limit."
            )

        # Compute post-closure utilization
        post_close_u = round((total_outstanding / post_close_limit) * 100.0, 2)

        # Rule 3: Post-closure utilization > 50.00% (Red breach)
        if post_close_u > GUARDRAIL_UTIL_PCT:
            return CardClosureAnalysis(
                card_id=card_id,
                card_limit_inr=target_card.credit_limit_inr,
                card_outstanding_inr=target_card.current_outstanding_inr,
                post_closure_total_limit_inr=post_close_limit,
                post_closure_utilization_pct=post_close_u,
                can_close=False,
                is_oldest_card=False,
                has_advisory_warning=False,
                block_reason=f"Closure blocked: Post-closure utilization would breach the 50% bureau ceiling ({post_close_u:.2f}% > 50.00%)."
            )

        # Rule 4: Post-closure utilization > 30.00% (Advisory warning)
        if post_close_u > RECOMMENDED_UTIL_PCT:
            return CardClosureAnalysis(
                card_id=card_id,
                card_limit_inr=target_card.credit_limit_inr,
                card_outstanding_inr=target_card.current_outstanding_inr,
                post_closure_total_limit_inr=post_close_limit,
                post_closure_utilization_pct=post_close_u,
                can_close=True,
                is_oldest_card=False,
                has_advisory_warning=True,
                advisory_message=f"Advisory Warning: Closing this card elevates overall utilization above recommended 30% to {post_close_u:.2f}%. Consider prepaying outstanding balance first."
            )

        # Safe closure: under 30%
        return CardClosureAnalysis(
            card_id=card_id,
            card_limit_inr=target_card.credit_limit_inr,
            card_outstanding_inr=target_card.current_outstanding_inr,
            post_closure_total_limit_inr=post_close_limit,
            post_closure_utilization_pct=post_close_u,
            can_close=True,
            is_oldest_card=False,
            has_advisory_warning=False
        )
