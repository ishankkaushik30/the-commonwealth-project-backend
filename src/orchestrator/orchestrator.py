"""
The Wealth Project - Spend-Capitalization LLM Orchestrator
Parent Legal Entity: J Qube Innovations Private Limited
Phase 5: Tab 4B Spend & Earn Intelligence (Sections 5.2, 9.1–9.3)
"""

from decimal import Decimal
from typing import Any, Callable, Dict, List, Optional, Union
from uuid import UUID

from src.catalog_store import CardCatalogRepository
from src.engines import (
    AnnualSpendVector,
    CardRecommendationCandidate,
    CardRewardProfile,
    CardUtilizationInput,
    RewardEngine,
    TierRoutingEngine,
    UtilizationEngine,
)
from src.models import (
    CardCatalog,
    CardNetworkEnum,
    IncomeTierEnum,
    RewardCurrencyTypeEnum,
)
from src.orchestrator.contracts import (
    AnchorCardProtectionOutput,
    CategoryCapitalizationItem,
    CreditHygieneAudit,
    DeterministicFlagsInput,
    ExistingCardInput,
    ExistingPortfolioDiagnostics,
    HowYourSpendsCapitalize,
    KeepDowngradeCloseItem,
    LLMOrchestratorContext,
    MidCyclePrepaymentAdviceOutput,
    RedemptionWisdom,
    RecommendedCardItem,
    RecommendedCardMix,
    SpendCapitalizationOutput,
)
from src.orchestrator.linter import PostLLMOutputLinter, lint_llm_output
from src.orchestrator.system_prompt import get_system_prompt


class SpendCapitalizationOrchestrator:
    """
    Orchestrates the entire Tab 4B Spend & Earn Intelligence diagnostic pipeline:
    1. Pre-computes all quantitative metrics deterministically (zero LLM math).
    2. Builds grounded, zero-PII context with anon_user_token.
    3. Synthesizes structured SpendCapitalizationOutput using Fiduciary Coach persona.
    4. Enforces the Mandatory 5-Gate Output Linter before returning to client.
    """

    def __init__(
        self,
        catalog_repo: Optional[CardCatalogRepository] = None,
        llm_client: Optional[Callable[[str, str], Dict[str, Any]]] = None
    ):
        self.catalog_repo = catalog_repo or CardCatalogRepository()
        self.llm_client = llm_client

    def build_context(
        self,
        anon_user_token: UUID,
        income_tier: str,
        existing_cards: List[Dict[str, Any]],
        monthly_spend_profile: Dict[str, float],
        preferred_language: str = "EN",
        credit_score: Optional[int] = None,
        recent_hard_inquiries_6m: int = 0
    ) -> LLMOrchestratorContext:
        """
        Gathers inputs and pre-computes all deterministic flags, card simulations, and catalog grounding.
        """
        # Normalize spend keys so both backend canonical ("upispend") and frontend ("upi_offline") work uniformly
        normalized_spends: Dict[str, float] = {k: float(v or 0.0) for k, v in monthly_spend_profile.items()}
        if "upispend" not in normalized_spends and "upi_offline" in normalized_spends:
            normalized_spends["upispend"] = normalized_spends.pop("upi_offline")

        # Convert cards for utilization engine
        util_inputs = [
            CardUtilizationInput(
                card_id=c.get("card_id", c.get("card_catalog_id", "CARD_UNKNOWN")),
                credit_limit_inr=float(c.get("credit_limit_inr", c.get("credit_limit", 100000.0))),
                current_outstanding_inr=float(c.get("current_outstanding_inr", c.get("current_outstanding", 0.0))),
                billing_cycle_day=c.get("billing_cycle_day", 15)
            )
            for c in existing_cards
        ]

        util_metrics = UtilizationEngine.calculate_utilization(util_inputs)

        # Pre-compute mid-cycle prepayment
        total_monthly_spend = sum(normalized_spends.values())
        mid_cycle = UtilizationEngine.evaluate_mid_cycle_prepayment(
            monthly_spend_inr=total_monthly_spend,
            total_limit_inr=util_metrics.total_limit_inr,
            billing_cycle_day=15
        )

        det_flags = DeterministicFlagsInput(
            utilization_pct=util_metrics.utilization_pct,
            utilization_zone=util_metrics.utilization_zone.value,
            paydown_30_pct_inr=util_metrics.paydown_30_inr,
            paydown_50_pct_inr=util_metrics.paydown_50_inr,
            total_credit_limit_inr=util_metrics.total_limit_inr,
            total_outstanding_inr=util_metrics.total_outstanding_inr
        )

        # Identify oldest card
        oldest_card_id = None
        has_rupay_upi = False
        parsed_existing_cards: List[ExistingCardInput] = []

        for c in existing_cards:
            cid = c.get("card_id", c.get("card_catalog_id", "CARD_UNKNOWN"))
            is_anchor = bool(c.get("is_anchor_oldest", c.get("is_oldest_card", False)))
            if is_anchor or not oldest_card_id:
                oldest_card_id = cid

            catalog_id = c.get("card_catalog_id")
            if catalog_id:
                card_obj = self.catalog_repo.get_card(catalog_id)
                if card_obj and card_obj.is_upi_enabled:
                    has_rupay_upi = True

            parsed_existing_cards.append(
                ExistingCardInput(
                    card_id=cid,
                    card_catalog_id=catalog_id,
                    custom_card_label=c.get("custom_card_label"),
                    credit_limit_inr=float(c.get("credit_limit_inr", c.get("credit_limit", 100000.0))),
                    current_outstanding_inr=float(c.get("current_outstanding_inr", c.get("current_outstanding", 0.0))),
                    billing_cycle_day=c.get("billing_cycle_day"),
                    is_anchor_oldest=is_anchor,
                    opened_month_year=c.get("opened_month_year")
                )
            )

        # Eligible catalog subset based on tier
        eligible_subset = self.catalog_repo.get_eligible_catalog_ids(income_tier=income_tier)

        lang = preferred_language.upper()
        if lang not in ("EN", "HI", "HINGLISH"):
            lang = "EN"

        return LLMOrchestratorContext(
            anon_user_token=anon_user_token,
            monthly_income_tier=income_tier,
            preferred_language=lang,  # type: ignore
            deterministic_flags=det_flags,
            oldest_card_id=oldest_card_id,
            has_rupay_upi_card=has_rupay_upi,
            inquiry_cooldown_active=(recent_hard_inquiries_6m >= 2),
            eligible_catalog_subset=eligible_subset,
            existing_cards=parsed_existing_cards,
            monthly_spend_profile=normalized_spends,
            credit_score=credit_score,
            recent_hard_inquiries_6m=recent_hard_inquiries_6m
        )

    def synthesize(
        self,
        context: LLMOrchestratorContext
    ) -> SpendCapitalizationOutput:
        """
        Synthesizes the LLM response adhering strictly to the Fiduciary Coach rules,
        then validates through all 5 post-LLM linter gates.
        """
        # If an external LLM client is provided, invoke it
        if self.llm_client:
            prompt = get_system_prompt(context.preferred_language)
            user_msg = context.model_dump_json()
            raw_response = self.llm_client(prompt, user_msg)
            return PostLLMOutputLinter.lint_and_repair(raw_response, context, self.catalog_repo)

        # In-built zero-hallucination deterministic synthesis engine
        synthesized_dict = self._generate_structured_payload(context)
        return PostLLMOutputLinter.lint_and_repair(synthesized_dict, context, self.catalog_repo)

    def _generate_structured_payload(self, context: LLMOrchestratorContext) -> Dict[str, Any]:
        """
        Deterministic, grounded generator creating strict JSON matching Section 9.3 schema.
        Zero raw mathematical hallucinations.
        """
        det = context.deterministic_flags
        lang = context.preferred_language
        is_blank = (len(context.existing_cards) == 0)

        # 1. Headline Summary
        if is_blank:
            if lang == "HI":
                headline = "नया क्रेडिट पोर्टफोलियो: 0% कमीशन और सुरक्षित निर्माण के साथ अपनी वित्तीय यात्रा शुरू करें।"
            elif lang == "HINGLISH":
                headline = "New-to-Credit Portfolio: Zero commission aur secured foundation ke saath start karein."
            else:
                headline = "New-to-Credit Portfolio: Begin your wealth-building journey with zero-annual-fee foundation cards."
        else:
            if det.utilization_zone == "RED_BREACH":
                headline = f"Action Required: High credit utilization ({det.utilization_pct}%) requires immediate paydown to prevent score damage."
            elif det.utilization_zone == "AMBER_WARNING":
                headline = f"Advisory: Utilization is at {det.utilization_pct}%. Prepay before bill generation to reach the optimal 30% zone."
            else:
                headline = f"Portfolio Optimal: Healthy {det.utilization_pct}% utilization. Capitalize everyday spends into travel and rewards."

        # 2. Credit Hygiene Audit
        if lang == "HI":
            guidance = f"द वेल्थ प्रोजेक्ट का सुझाव है कि उपयोगिता को 30% ({det.utilization_pct}%) के नीचे रखें। 50% सिबिल सीमा कभी पार न करें।"
            score_txt = f"आपका क्रेडिट स्कोर {context.credit_score or 'अप्राप्य'} है। समय पर 100% भुगतान से यह मजबूत बना रहेगा।"
            inq_txt = f"पिछले 6 महीनों में {context.recent_hard_inquiries_6m} हार्ड इन्क्वायरी दर्ज हैं।"
        elif lang == "HINGLISH":
            guidance = f"The Wealth Project recommendation: 30% ({det.utilization_pct}%) ke andar rahein. 50% bureau ceiling cross na karein."
            score_txt = f"Aapka credit score {context.credit_score or 'N/A'} hai. 100% timely TAD payment se score strong rahega."
            inq_txt = f"Recent 6 months mein {context.recent_hard_inquiries_6m} hard inquiries hain."
        else:
            guidance = f"The Wealth Project strictly recommends keeping credit utilization at or below 30% ({det.utilization_pct}% current). Never exceed the 50% CIBIL bureau ceiling."
            score_txt = f"Credit score is {context.credit_score or 'Unscored'}. Maintain 100% Total Amount Due payments to maximize rating."
            inq_txt = f"Recent 6-month hard inquiries: {context.recent_hard_inquiries_6m}."

        hygiene_audit = {
            "utilization_pct": det.utilization_pct,
            "utilization_zone": det.utilization_zone,
            "utilization_guidance": guidance,
            "score_assessment": score_txt,
            "recent_inquiries_assessment": inq_txt,
            "total_credit_limit_inr": det.total_credit_limit_inr,
            "total_outstanding_inr": det.total_outstanding_inr,
            "paydown_for_30_pct_inr": det.paydown_30_pct_inr,
            "paydown_for_50_pct_inr": det.paydown_50_pct_inr,
        }

        # 3. Mid-Cycle Prepayment Advice
        total_monthly_spend = sum(context.monthly_spend_profile.values())
        prepayment_triggered = (det.total_credit_limit_inr > 0 and total_monthly_spend > 0.30 * det.total_credit_limit_inr)
        prepayment_amount = max(0.0, total_monthly_spend - 0.30 * det.total_credit_limit_inr) if prepayment_triggered else 0.0

        mid_cycle_advice = {
            "is_triggered": prepayment_triggered,
            "recommended_prepayment_date": "Cycle Day 12 (3 days before billing cycle)" if prepayment_triggered else None,
            "prepayment_amount_inr": prepayment_amount,
            "guidance": "Prepay mid-cycle before the statement date to report sub-30% utilization to bureaus." if prepayment_triggered else "Spend velocity is well within the 30% threshold; standard cycle payment is sufficient."
        }

        # 4. Anchor Card Protection
        anchor_advice = {
            "oldest_card_id": context.oldest_card_id,
            "guidance": f"Card '{context.oldest_card_id}' is your oldest active tradeline, anchoring your average credit age.",
            "never_close_warning": "NEVER close this card. Closing your oldest tradeline permanently reduces credit history length and causes score drops."
        }

        # 5. Sanity Reminders (Localized 5 Rules)
        sanity_reminders = [
            "Rule 1: Adhere strictly to the 30% TWP recommendation and 50% bureau maximum ceiling.",
            "Rule 2: Always pay 100% Total Amount Due (TAD) by due date; Minimum Amount Due (MAD) is a 42% APR compounding debt-trap.",
            "Rule 3: Never close your oldest anchor credit card.",
            "Rule 4: Route everyday merchant QR payments through a RuPay UPI credit card.",
            "Rule 5: Zero swipe-picking; all advice is 100% fiduciary with 0% affiliate kickbacks."
        ]

        # 6. How Your Spends Capitalize
        cat_breakdown = []
        for cat, amt in context.monthly_spend_profile.items():
            cat_breakdown.append({
                "category": cat,
                "monthly_spend_inr": amt,
                "recommended_card": "KIWI_AXIS_RUPAY" if cat == "upispend" else "Core Card",
                "expected_earn_rate_pct": 1.5 if cat == "upispend" else 2.0,
                "annual_benefit_inr": round(amt * 12 * (0.015 if cat == "upispend" else 0.02), 2)
            })

        spends_cap = {
            "primary_spend_driver": max(context.monthly_spend_profile, key=context.monthly_spend_profile.get) if context.monthly_spend_profile else "Everyday Spends",
            "capitalization_strategy": "Direct high-frequency category spends into cards with accelerated multipliers.",
            "category_breakdown": cat_breakdown
        }

        # 7. Redemption Wisdom
        redemption_wisdom = {
            "recommended_strategy": "Transfer points to premium airline and luxury hotel partners (e.g. Accor, ITC, Singapore Airlines) for 1:2 valuation.",
            "high_value_partners": ["Accor Live Limitless", "ITC Hotels", "Club Vistara / Air India"],
            "low_value_warning": "Never redeem points for generic gift cards, statement credit, or merchandise catalogues at 1 pt = ₹0.20."
        }

        # 8. Recommended Card Mix (Mandatory RuPay UPI + Core Cards)
        # Select RuPay card
        upi_spend = context.monthly_spend_profile.get("upispend", 0.0)
        annual_upi_spend = upi_spend * 12

        if annual_upi_spend >= 150000.0 and context.monthly_income_tier in (IncomeTierEnum.TIER_2_20K_TO_50K.value, IncomeTierEnum.TIER_3_50K_TO_1L.value, IncomeTierEnum.TIER_3_50K_TO_1_5L.value):
            mandatory_rupay = {
                "card_catalog_id": "KIWI_NEON",
                "card_name": "Kiwi Neon Virtual RuPay Subscription Card",
                "issuer_bank": "Axis Bank",
                "annual_fee_inr": 999.0,
                "effective_return_rate_pct": 5.0,
                "net_roi_inr": round((annual_upi_spend * 0.05) - 999.0, 2),
                "is_rupay_upi": True,
                "justification": "Your UPI spend exceeds ₹1,50,000/yr, comfortably crossing the Kiwi Neon ₹999 breakeven threshold for 5% cashback."
            }
        else:
            mandatory_rupay = {
                "card_catalog_id": "KIWI_AXIS_RUPAY",
                "card_name": "Kiwi Axis Bank Virtual RuPay Credit Card",
                "issuer_bank": "Axis Bank",
                "annual_fee_inr": 0.0,
                "effective_return_rate_pct": 1.5,
                "net_roi_inr": round(annual_upi_spend * 0.015, 2),
                "is_rupay_upi": True,
                "justification": "Lifetime-free virtual RuPay card capturing 1.5% cashback on everyday merchant QR payments."
            }

        # Core cards based on tier
        core_cards = []
        if context.monthly_income_tier in (IncomeTierEnum.TIER_4_1L_TO_3L.value, IncomeTierEnum.TIER_4_1_5L_TO_3L.value):
            core_cards.append({
                "card_catalog_id": "AXIS_ATLAS",
                "card_name": "Axis Bank Atlas Credit Card",
                "issuer_bank": "Axis Bank",
                "annual_fee_inr": 5000.0,
                "effective_return_rate_pct": 6.5,
                "net_roi_inr": 28000.0,
                "is_rupay_upi": False,
                "justification": "Category leader for travel and hotel points-to-luxury transfers (1:2 ratio)."
            })
        elif context.monthly_income_tier == IncomeTierEnum.TIER_5_3L_PLUS.value:
            core_cards.append({
                "card_catalog_id": "HDFC_INFINIA_METAL",
                "card_name": "HDFC Bank Infinia Metal Edition Credit Card",
                "issuer_bank": "HDFC Bank",
                "annual_fee_inr": 12500.0,
                "effective_return_rate_pct": 9.9,
                "net_roi_inr": 95000.0,
                "is_rupay_upi": False,
                "justification": "Top-tier fiduciary luxury travel card with 3.3% base and up to 16.5% SmartBuy reward acceleration."
            })
        elif context.monthly_income_tier == IncomeTierEnum.TIER_1_UP_TO_20K.value:
            core_cards.append({
                "card_catalog_id": "IDFC_FIRST_WOW",
                "card_name": "IDFC FIRST WOW Credit Card (Secured FD-Backed)",
                "issuer_bank": "IDFC FIRST Bank",
                "annual_fee_inr": 0.0,
                "effective_return_rate_pct": 1.0,
                "net_roi_inr": 1200.0,
                "is_rupay_upi": False,
                "justification": "Secured FD-backed card designed to safely build credit history with 0 annual fee."
            })
        else:
            core_cards.append({
                "card_catalog_id": "HDFC_MILLENNIA",
                "card_name": "HDFC Bank Millennia Credit Card",
                "issuer_bank": "HDFC Bank",
                "annual_fee_inr": 1000.0,
                "effective_return_rate_pct": 3.8,
                "net_roi_inr": 8500.0,
                "is_rupay_upi": False,
                "justification": "Optimal 5% cashback on major online shopping and food delivery portals."
            })

        card_mix = {
            "mandatory_rupay_upi_card": mandatory_rupay,
            "core_and_luxury_cards": core_cards
        }

        # Populate aggregate ROI summary on spends_cap from deterministic category & card calculations
        unclaimed_annual = round(sum(item["annual_benefit_inr"] for item in cat_breakdown), 2)
        total_fees_with_gst = round(
            (mandatory_rupay["annual_fee_inr"] + sum(c["annual_fee_inr"] for c in core_cards)) * 1.18,
            2,
        )
        is_luxury_tier = context.monthly_income_tier in (
            IncomeTierEnum.TIER_3_50K_TO_1L.value,
            IncomeTierEnum.TIER_3_50K_TO_1_5L.value,
            IncomeTierEnum.TIER_4_1L_TO_3L.value,
            IncomeTierEnum.TIER_4_1_5L_TO_3L.value,
            IncomeTierEnum.TIER_5_3L_PLUS.value,
        )
        luxury_val = round(unclaimed_annual * (2.0 if is_luxury_tier else 1.0), 2)
        net_roi_val = round(luxury_val - total_fees_with_gst, 2)
        total_annual_spend = total_monthly_spend * 12.0
        err_pct = round((net_roi_val / total_annual_spend) * 100.0, 2) if total_annual_spend > 0 else 0.0
        spends_cap["unclaimed_annual_value_inr"] = unclaimed_annual
        spends_cap["luxury_value_inr"] = luxury_val
        spends_cap["net_roi_inr"] = net_roi_val
        spends_cap["effective_reward_rate_pct"] = max(0.0, err_pct)

        # 9. Existing Portfolio Diagnostics (Keep/Downgrade/Close Matrix)
        portfolio_matrix: List[Dict[str, Any]] = []
        for card in context.existing_cards:
            is_oldest = (card.card_id == context.oldest_card_id or card.is_anchor_oldest)
            if is_oldest:
                action = "KEEP"
                safe = False
                rationale = "Oldest anchor credit card preserving total account age and credit history length."
            elif card.credit_limit_inr > 0 and (det.total_credit_limit_inr - card.credit_limit_inr > 0):
                post_util = (det.total_outstanding_inr / (det.total_credit_limit_inr - card.credit_limit_inr)) * 100
                if post_util <= 30.0:
                    action = "CONSIDER_CLOSE"
                    safe = True
                    rationale = f"Low-reward overlap card. Post-closure utilization will remain healthy at {round(post_util, 1)}%."
                else:
                    action = "KEEP"
                    safe = False
                    rationale = f"Retain this card to maintain credit limit cushion and keep utilization below 50%."
            else:
                action = "KEEP"
                safe = False
                rationale = "Retain card to preserve available credit limit."

            portfolio_matrix.append({
                "card_id": card.card_id,
                "card_catalog_id": card.card_catalog_id,
                "card_name": card.custom_card_label or card.card_catalog_id or "Credit Card",
                "action": action,
                "rationale": rationale,
                "safe_to_close": safe
            })

        existing_diag = {
            "is_blank_portfolio": is_blank,
            "overlap_and_fee_leakage": "No annual fee leakages identified." if is_blank else "Consolidate duplicate cashback cards to avoid unnecessary annual fees.",
            "keep_downgrade_close_matrix": portfolio_matrix
        }

        return {
            "monthly_income_tier": context.monthly_income_tier,
            "headline_summary": headline,
            "credit_hygiene_audit": hygiene_audit,
            "mid_cycle_prepayment_advice": mid_cycle_advice,
            "anchor_card_protection": anchor_advice,
            "sanity_reminders": sanity_reminders,
            "how_your_spends_capitalize": spends_cap,
            "redemption_wisdom": redemption_wisdom,
            "recommended_card_mix": card_mix,
            "existing_portfolio_diagnostics": existing_diag
        }
