"""
The Wealth Project - LLM Orchestrator Input/Output JSON Contracts
Parent Legal Entity: J Qube Innovations Private Limited
Phase 5: Tab 4B Spend & Earn Intelligence Contracts (Sections 5.2, 9.1–9.3)
"""

from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Literal, Optional, Union
from uuid import UUID
from pydantic import BaseModel, Field


# ==============================================================================
# INPUT CONTRACT (ORCHESTRATOR CONTEXT)
# Fiduciary Coach context with zero raw PII and pre-computed math
# ==============================================================================

class DeterministicFlagsInput(BaseModel):
    utilization_pct: float = Field(ge=0.0)
    utilization_zone: str = Field(description="'GREEN_OPTIMAL' | 'AMBER_WARNING' | 'RED_BREACH'")
    paydown_30_pct_inr: float = Field(default=0.0, ge=0.0)
    paydown_50_pct_inr: float = Field(default=0.0, ge=0.0)
    total_credit_limit_inr: float = Field(default=0.0, ge=0.0)
    total_outstanding_inr: float = Field(default=0.0, ge=0.0)


class CardSimulationSummary(BaseModel):
    card_id: str
    card_name: str
    issuer_bank: str
    is_rupay_upi: bool = False
    is_lifetime_free: bool = False
    annual_fee_inr: float = 0.0
    effective_annual_fee_inr: float = 0.0
    fee_waived: bool = False
    waiver_reason: Optional[str] = None
    annual_spend_inr: float = 0.0
    gross_benefit_inr: float = 0.0
    net_roi_inr: float = 0.0
    effective_return_rate_pct: float = 0.0
    is_suppressed: bool = False
    is_recommended: bool = True
    justification: Optional[str] = None


class ExistingCardInput(BaseModel):
    card_id: str
    card_catalog_id: Optional[str] = None
    custom_card_label: Optional[str] = None
    credit_limit_inr: float = Field(gt=0.0)
    current_outstanding_inr: float = Field(default=0.0, ge=0.0)
    billing_cycle_day: Optional[int] = None
    is_anchor_oldest: bool = False
    opened_month_year: Optional[str] = None


class LLMOrchestratorContext(BaseModel):
    """
    Ingress context for LLM Spend-Capitalization Coach.
    Zero raw PII (anon_user_token only). Pre-computed deterministic variables.
    """
    anon_user_token: UUID
    monthly_income_tier: str
    preferred_language: Literal["EN", "HI", "HINGLISH"] = "EN"
    deterministic_flags: DeterministicFlagsInput
    deterministic_card_simulations: List[CardSimulationSummary] = Field(default_factory=list)
    oldest_card_id: Optional[str] = None
    has_rupay_upi_card: bool = False
    inquiry_cooldown_active: bool = False
    eligible_catalog_subset: List[str] = Field(default_factory=list)
    existing_cards: List[ExistingCardInput] = Field(default_factory=list)
    monthly_spend_profile: Dict[str, float] = Field(default_factory=dict)
    credit_score: Optional[int] = None
    recent_hard_inquiries_6m: int = 0


# ==============================================================================
# OUTPUT CONTRACT: STRICT STRUCTURED JSON RESPONSE (SECTION 9.3)
# ==============================================================================

class CreditHygieneAudit(BaseModel):
    utilization_pct: float = Field(ge=0.0)
    utilization_zone: str = Field(description="Must match deterministic utilization zone")
    utilization_guidance: str = Field(description="Localized guidance enforcing 30% recommendation and 50% ceiling")
    score_assessment: str
    recent_inquiries_assessment: str
    total_credit_limit_inr: float = Field(default=0.0, ge=0.0)
    total_outstanding_inr: float = Field(default=0.0, ge=0.0)
    paydown_for_30_pct_inr: float = Field(default=0.0, ge=0.0)
    paydown_for_50_pct_inr: float = Field(default=0.0, ge=0.0)


class MidCyclePrepaymentAdviceOutput(BaseModel):
    is_triggered: bool
    recommended_prepayment_date: Optional[str] = None
    prepayment_amount_inr: float = Field(default=0.0, ge=0.0)
    guidance: str


class AnchorCardProtectionOutput(BaseModel):
    oldest_card_id: Optional[str] = None
    guidance: str
    never_close_warning: str


class CategoryCapitalizationItem(BaseModel):
    category: str
    monthly_spend_inr: float
    recommended_card: str
    expected_earn_rate_pct: float
    annual_benefit_inr: float


class HowYourSpendsCapitalize(BaseModel):
    primary_spend_driver: str
    capitalization_strategy: str
    category_breakdown: List[CategoryCapitalizationItem] = Field(default_factory=list)
    unclaimed_annual_value_inr: float = Field(default=0.0, ge=0.0)
    luxury_value_inr: float = Field(default=0.0, ge=0.0)
    net_roi_inr: float = Field(default=0.0)
    effective_reward_rate_pct: float = Field(default=0.0, ge=0.0)


class RedemptionWisdom(BaseModel):
    recommended_strategy: str
    high_value_partners: List[str] = Field(default_factory=list)
    low_value_warning: str = Field(default="Avoid direct catalogue cash/statement vouchers; prioritize flight/hotel transfer multipliers.")


class RecommendedCardItem(BaseModel):
    card_catalog_id: str
    card_name: str
    issuer_bank: str
    annual_fee_inr: float
    effective_return_rate_pct: float
    net_roi_inr: float
    is_rupay_upi: bool
    justification: str
    is_catalog_grounded: bool = True
    source_badge: Optional[str] = None


class RecommendedCardMix(BaseModel):
    mandatory_rupay_upi_card: RecommendedCardItem
    core_and_luxury_cards: List[RecommendedCardItem] = Field(default_factory=list)


class KeepDowngradeCloseItem(BaseModel):
    card_id: str
    card_catalog_id: Optional[str] = None
    card_name: str
    action: Literal["KEEP", "DOWNGRADE", "CONSIDER_CLOSE", "KEEP_ANCHOR", "KEEP_OPTIMIZE", "REQUEST_LTF_DOWNGRADE"]
    rationale: str
    safe_to_close: bool = False


class ExistingPortfolioDiagnostics(BaseModel):
    is_blank_portfolio: bool = False
    overlap_and_fee_leakage: Union[str, List[str]] = Field(default_factory=list)
    keep_downgrade_close_matrix: List[KeepDowngradeCloseItem] = Field(default_factory=list)


class SpendCapitalizationOutput(BaseModel):
    """
    Strict production JSON output schema for Tab 4B Credit Card Intelligence.
    Section 9.3 of LLD specification.
    """
    monthly_income_tier: str
    headline_summary: str
    credit_hygiene_audit: CreditHygieneAudit
    mid_cycle_prepayment_advice: MidCyclePrepaymentAdviceOutput
    anchor_card_protection: AnchorCardProtectionOutput
    sanity_reminders: List[str] = Field(default_factory=list)
    how_your_spends_capitalize: HowYourSpendsCapitalize
    redemption_wisdom: RedemptionWisdom
    recommended_card_mix: RecommendedCardMix
    existing_portfolio_diagnostics: ExistingPortfolioDiagnostics
    devaluation_alerts: List[Dict[str, Any]] = Field(default_factory=list)
    first_90_day_playbook: Optional[List[str]] = None
    recommendation_source: str = "CATALOG_DETERMINISTIC"
    ai_external_cards_enabled: bool = False
