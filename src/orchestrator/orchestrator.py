"""
The Wealth Project - Spend-Capitalization LLM Orchestrator
Parent Legal Entity: J Qube Innovations Private Limited
Phase 5: Tab 4B Spend & Earn Intelligence (Sections 5.2, 9.1–9.3)
"""

import json
import logging
import os
from decimal import Decimal
from typing import Any, Callable, Dict, List, Optional, Union
from uuid import UUID

logger = logging.getLogger("twp.orchestrator")

from src.catalog_store import CardCatalogRepository
from src.engines import (
    AnnualSpendVector,
    CardRecommendationCandidate,
    CardRewardProfile,
    CardUtilizationInput,
    DevaluationAndLaunchMatcher,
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


# Mapping from user spend profile keys to (catalog earn rule key, exclusion key, display label)
_SPEND_CATEGORY_META: Dict[str, tuple] = {
    "upispend": ("upispend", "upi", "UPI & Merchant QR"),
    "upi_offline": ("upispend", "upi", "UPI & Merchant QR"),
    "online_shopping": ("online_shopping", "online_shopping", "Online Shopping"),
    "utilities_bills": ("utility_bills", "utility", "Utilities & Bills"),
    "groceries": ("groceries_supermarket", "groceries", "Groceries"),
    "dining_food_delivery": ("dining_entertainment", "dining", "Dining & Food"),
    "dining_entertainment": ("dining_entertainment", "dining", "Dining & Food"),
    "flights_hotels": ("flights_hotels", "travel", "Travel, Flights & Hotels"),
    "international": ("international_forex", "international", "Forex & International"),
    "fuel": ("fuel", "fuel", "Fuel"),
    "rent": ("rent", "rent", "Rent"),
    "government_tax": ("government", "government", "Tax & Government"),
    "wallet_reloads": ("wallet", "wallet", "Wallet Reloads"),
    "education": ("base", "education", "Education"),
    "entertainment_movies": ("dining_entertainment", "entertainment", "Entertainment"),
    "others": ("base", "others", "Everyday & Others"),
}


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
        if "upi_offline" in normalized_spends:
            upi_val = normalized_spends.pop("upi_offline")
            if "upispend" not in normalized_spends:
                normalized_spends["upispend"] = upi_val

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
        context: LLMOrchestratorContext,
        allow_external_ai_cards: Optional[bool] = None,
    ) -> SpendCapitalizationOutput:
        """
        Synthesizes the LLM response adhering strictly to the Fiduciary Coach rules,
        then validates through all 5 post-LLM linter gates.
        Falls back cleanly to deterministic catalog scoring if no external API key
        is configured or if the upstream LLM request fails.
        """
        deterministic_baseline = self._generate_structured_payload(context)
        use_external_ai = (
            allow_external_ai_cards
            if allow_external_ai_cards is not None
            else os.getenv("ALLOW_EXTERNAL_AI_CARDS", "true").strip().lower() == "true"
        )

        # If an external LLM client is provided, invoke it
        if self.llm_client:
            prompt = get_system_prompt(context.preferred_language)
            eligible_cards_summary = [
                {
                    "card_catalog_id": c.card_catalog_id,
                    "card_name": c.card_name,
                    "issuer_bank": c.issuer_bank,
                    "annual_fee_inr": float(c.annual_fee_inr),
                    "is_upi_enabled": c.is_upi_enabled,
                    "category_earn_rules": c.category_earn_rules,
                }
                for c in self.catalog_repo.search_cards(income_tier=context.monthly_income_tier)
            ]
            user_payload = json.dumps(
                {
                    "context": json.loads(context.model_dump_json()),
                    "eligible_catalog_cards": eligible_cards_summary,
                    "deterministic_baseline_totals": {
                        "credit_hygiene_audit": deterministic_baseline.get("credit_hygiene_audit"),
                        "unclaimed_annual_value_inr": deterministic_baseline.get("how_your_spends_capitalize", {}).get("unclaimed_annual_value_inr"),
                        "luxury_value_inr": deterministic_baseline.get("how_your_spends_capitalize", {}).get("luxury_value_inr"),
                        "net_roi_inr": deterministic_baseline.get("how_your_spends_capitalize", {}).get("net_roi_inr"),
                        "effective_reward_rate_pct": deterministic_baseline.get("how_your_spends_capitalize", {}).get("effective_reward_rate_pct"),
                    },
                }
            )
            try:
                raw_response = self.llm_client(prompt, user_payload)
            except Exception as exc:
                logger.warning("External LLM call failed (%s); falling back to deterministic catalog engine.", exc)
                raw_response = None

            if isinstance(raw_response, dict) and raw_response:
                # Backfill any omitted top-level or nested deterministic sections so LLM output never fails schema validation
                for top_key, det_val in deterministic_baseline.items():
                    if top_key not in raw_response or raw_response[top_key] is None:
                        raw_response[top_key] = det_val
                    elif isinstance(det_val, dict) and isinstance(raw_response[top_key], dict):
                        for nested_key, nested_val in det_val.items():
                            raw_response[top_key].setdefault(nested_key, nested_val)

                # Always enforce ground-truth deterministic hygiene numbers
                det_hygiene = deterministic_baseline["credit_hygiene_audit"]
                for k in ("utilization_pct", "utilization_zone", "total_credit_limit_inr", "total_outstanding_inr", "paydown_for_30_pct_inr", "paydown_for_50_pct_inr"):
                    raw_response["credit_hygiene_audit"][k] = det_hygiene[k]

                raw_response["recommendation_source"] = "EXTERNAL_LLM"
                raw_response["ai_external_cards_enabled"] = use_external_ai
                try:
                    return PostLLMOutputLinter.lint_and_repair(
                        raw_response,
                        context,
                        self.catalog_repo,
                        allow_external_ai_cards=use_external_ai,
                    )
                except LinterSecurityException:
                    raise
                except Exception as exc:
                    logger.warning("External LLM payload failed schema validation (%s); falling back to deterministic catalog engine.", exc)

        # In-built deterministic catalog synthesis engine
        deterministic_baseline["recommendation_source"] = "CATALOG_DETERMINISTIC"
        deterministic_baseline["ai_external_cards_enabled"] = False
        return PostLLMOutputLinter.lint_and_repair(deterministic_baseline, context, self.catalog_repo)

    @staticmethod
    def _card_rate_for_category(card: CardCatalog, spend_key: str) -> float:
        """Returns the deterministic earn rate for a user spend key on a catalog card."""
        if spend_key in ("upispend", "upi_offline") and not card.is_upi_enabled:
            return 0.0
        cat_rule_key, excl_key, _ = _SPEND_CATEGORY_META.get(spend_key, ("base", spend_key, spend_key))
        if card.exclusions.get(excl_key, False) or card.exclusions.get(spend_key, False):
            return 0.0
        rules = card.category_earn_rules or {}
        if cat_rule_key in rules:
            return float(rules[cat_rule_key])
        if cat_rule_key == "flights_hotels" and "travel_edge" in rules:
            return float(rules["travel_edge"])
        return float(rules.get("base", 0.01))

    @classmethod
    def _score_catalog_card_for_spends(
        cls,
        card: CardCatalog,
        monthly_spend_profile: Dict[str, float],
    ) -> Dict[str, Any]:
        """Scores an eligible catalog card against the user's annualized category spends."""
        annual_spends = {k: float(v or 0.0) * 12.0 for k, v in monthly_spend_profile.items() if float(v or 0.0) > 0}
        total_annual_spend = sum(annual_spends.values())
        non_upi_annual_spend = sum(amt for k, amt in annual_spends.items() if k not in ("upispend", "upi_offline"))
        waiver_eligible_spend = total_annual_spend if card.is_upi_enabled else non_upi_annual_spend

        gross_reward = 0.0
        category_gains: List[tuple] = []
        for spend_key, annual_amt in annual_spends.items():
            rate = cls._card_rate_for_category(card, spend_key)
            gain = annual_amt * rate
            gross_reward += gain
            if gain > 0:
                _, _, label = _SPEND_CATEGORY_META.get(spend_key, ("base", spend_key, spend_key))
                category_gains.append((gain, rate * 100.0, label))

        base_fee = float(card.annual_fee_inr or 0.0)
        waiver_threshold = float(card.fee_waiver_spend_inr) if card.fee_waiver_spend_inr is not None else None
        fee_waived = card.is_lifetime_free or base_fee == 0.0 or (waiver_threshold is not None and waiver_eligible_spend >= waiver_threshold)
        effective_fee = 0.0 if fee_waived else round(base_fee * 1.18, 2)
        renewal_offset = 0.0 if fee_waived else float(card.renewal_benefit_val_inr or 0.0)

        net_roi = round(gross_reward + renewal_offset - effective_fee, 2)
        err_pct = round((net_roi / total_annual_spend) * 100.0, 2) if total_annual_spend > 0 else round(float(card.category_earn_rules.get("base", 0.01)) * 100.0, 2)

        category_gains.sort(key=lambda item: item[0], reverse=True)
        top_drivers = [f"{label} ({rate:.1f}% → ₹{round(gain):,}/yr)" for gain, rate, label in category_gains[:2]]
        driver_text = " + ".join(top_drivers) if top_drivers else ", ".join(card.target_segments[:2] or ["Everyday Spends"])
        if card.is_lifetime_free or base_fee == 0.0:
            fee_note = "Lifetime Free (₹0 fee)."
        elif fee_waived and waiver_threshold is not None:
            fee_note = f"₹{int(base_fee):,} fee 100% waived (eligible spend ≥ ₹{int(waiver_threshold):,})."
        elif waiver_threshold is not None:
            gap = round(max(0.0, waiver_threshold - waiver_eligible_spend))
            fee_note = f"Net after ₹{int(base_fee):,} + 18% GST fee (₹{gap:,} away from waiver)."
        elif renewal_offset > 0:
            fee_note = f"Includes ₹{int(renewal_offset):,} renewal/stay offset vs ₹{int(base_fee):,} + 18% GST fee."
        else:
            fee_note = f"Net after ₹{int(base_fee):,} + 18% GST annual fee."

        return {
            "card_catalog_id": card.card_catalog_id,
            "card_name": card.card_name,
            "issuer_bank": card.issuer_bank,
            "annual_fee_inr": base_fee,
            "effective_return_rate_pct": max(0.0, err_pct),
            "net_roi_inr": net_roi,
            "is_rupay_upi": bool(card.is_upi_enabled),
            "justification": f"Best match for your {driver_text}. {fee_note}",
        }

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

        # 8. Recommended Card Mix (1 Mandatory RuPay UPI + Top 2 Spend-Matched Core/Luxury = 3 Cards)
        upi_spend = context.monthly_spend_profile.get("upispend", 0.0)
        annual_upi_spend = upi_spend * 12

        if annual_upi_spend >= 150000.0 and context.monthly_income_tier != IncomeTierEnum.TIER_1_UP_TO_20K.value:
            mandatory_rupay = {
                "card_catalog_id": "KIWI_NEON",
                "card_name": "Kiwi Neon Virtual RuPay Subscription Card",
                "issuer_bank": "Axis Bank",
                "annual_fee_inr": 999.0,
                "effective_return_rate_pct": 5.0,
                "net_roi_inr": round((annual_upi_spend * 0.05) - 999.0, 2),
                "is_rupay_upi": True,
                "justification": f"Your ₹{int(annual_upi_spend):,}/yr UPI spend crosses the ₹1,50,000 breakeven for 5% cashback (net after ₹999 fee)."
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

        # Score all eligible non-Kiwi cards in catalog against user's actual category spends
        eligible_cards = [
            c for c in self.catalog_repo.search_cards(income_tier=context.monthly_income_tier)
            if c.card_catalog_id not in ("KIWI_AXIS_RUPAY", "KIWI_NEON")
        ]
        existing_ids = {c.card_catalog_id or c.card_id for c in context.existing_cards}

        if context.monthly_income_tier == IncomeTierEnum.TIER_1_UP_TO_20K.value:
            idfc = self.catalog_repo.get_card("IDFC_FIRST_WOW")
            core_cards = [
                self._score_catalog_card_for_spends(idfc, context.monthly_spend_profile)
                if idfc else {
                    "card_catalog_id": "IDFC_FIRST_WOW",
                    "card_name": "IDFC FIRST WOW Credit Card (Secured FD-Backed)",
                    "issuer_bank": "IDFC FIRST Bank",
                    "annual_fee_inr": 0.0,
                    "effective_return_rate_pct": 1.0,
                    "net_roi_inr": 1200.0,
                    "is_rupay_upi": False,
                    "justification": "Secured FD-backed card designed to safely build credit history with 0 annual fee."
                }
            ]
        else:
            scored = [
                self._score_catalog_card_for_spends(c, context.monthly_spend_profile)
                for c in eligible_cards
            ]
            # Prefer unheld cards with higher net ROI so recommendations improve the user's wallet
            unheld = [s for s in scored if s["card_catalog_id"] not in existing_ids and s["net_roi_inr"] > 0]
            held_or_all = [s for s in scored if s["net_roi_inr"] > 0] or scored
            unheld.sort(key=lambda s: (s["net_roi_inr"], s["effective_return_rate_pct"]), reverse=True)
            held_or_all.sort(key=lambda s: (s["net_roi_inr"], s["effective_return_rate_pct"]), reverse=True)

            chosen: List[Dict[str, Any]] = []
            seen_ids = set()
            for candidate in unheld + held_or_all:
                if candidate["card_catalog_id"] not in seen_ids:
                    chosen.append(candidate)
                    seen_ids.add(candidate["card_catalog_id"])
                if len(chosen) >= 2:
                    break
            core_cards = chosen

        card_mix = {
            "mandatory_rupay_upi_card": mandatory_rupay,
            "core_and_luxury_cards": core_cards
        }

        # Recompute category breakdown & aggregate ROI using the actual Top-3 recommended cards
        recommended_catalog_cards: List[CardCatalog] = []
        for rec in [mandatory_rupay] + core_cards:
            c_obj = self.catalog_repo.get_card(rec["card_catalog_id"])
            if c_obj:
                recommended_catalog_cards.append(c_obj)

        optimized_breakdown = []
        for cat, amt in context.monthly_spend_profile.items():
            best_card_id = mandatory_rupay["card_catalog_id"]
            best_rate = 0.015 if cat == "upispend" else 0.01
            if recommended_catalog_cards:
                best_obj = max(recommended_catalog_cards, key=lambda c_obj: self._card_rate_for_category(c_obj, cat))
                best_rate_val = self._card_rate_for_category(best_obj, cat)
                if best_rate_val > 0:
                    best_card_id = best_obj.card_catalog_id
                    best_rate = best_rate_val
                else:
                    best_rate = 0.0
            optimized_breakdown.append({
                "category": cat,
                "monthly_spend_inr": amt,
                "recommended_card": best_card_id,
                "expected_earn_rate_pct": round(best_rate * 100.0, 2),
                "annual_benefit_inr": round(amt * 12.0 * best_rate, 2)
            })
        spends_cap["category_breakdown"] = optimized_breakdown

        # Populate aggregate ROI summary on spends_cap from deterministic category & card calculations
        unclaimed_annual = round(sum(item["annual_benefit_inr"] for item in optimized_breakdown), 2)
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
            "overlap_and_fee_leakage": "No active credit cards linked yet — let's build your first zero-fee Spend & Earn mix." if is_blank else "Consolidate duplicate cashback cards to avoid unnecessary annual fees.",
            "keep_downgrade_close_matrix": portfolio_matrix
        }

        # 10. Active Devaluation Alerts via DevaluationAndLaunchMatcher (Section 7.4 / TC-CC-010)
        held_catalog_ids = {
            c.card_catalog_id or c.card_id
            for c in context.existing_cards
        }
        card_names_map = {c.card_catalog_id: c.card_name for c in self.catalog_repo.get_all_cards()}
        matched_devals = DevaluationAndLaunchMatcher.match_devaluations(
            user_held_card_ids=held_catalog_ids,
            active_events=self.catalog_repo.get_active_devaluation_events(),
            card_names_map=card_names_map,
        )
        devaluation_alerts_out = [
            {
                "card_id": ev.card_catalog_id,
                "card_name": ev.card_name,
                "severity": ev.severity.value,
                "summary": ev.impact_summary,
                "pivot_advice": f"Fiduciary Pivot: Shift affected spends away from {ev.card_name} ({ev.new_rule}) toward higher-ROI alternatives in your tier.",
            }
            for ev in matched_devals
        ]

        # 11. First 90-Day Credit Playbook for Blank / New-to-Credit profiles (TC-CC-004)
        first_90_day_playbook = (
            [
                "Days 1–30: Activate 1 Lifetime Free RuPay UPI card + 1 LTF / Secured FD-backed card (₹0 annual fee); route only regular kirana & bills.",
                "Days 31–60: Keep combined utilization strictly ≤ 30% of limit and set auto-pay for 100% Total Amount Due (TAD) — never Minimum Amount Due.",
                "Days 61–90: Keep zero new hard inquiries for 90 days; review your growing CIBIL history before considering any rewards card upgrade."
            ]
            if is_blank
            else None
        )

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
            "existing_portfolio_diagnostics": existing_diag,
            "devaluation_alerts": devaluation_alerts_out,
            "first_90_day_playbook": first_90_day_playbook,
        }
