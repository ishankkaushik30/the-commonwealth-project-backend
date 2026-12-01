"""
The Wealth Project - Devaluation & New-Launch Matcher Engine
Parent Legal Entity: J Qube Innovations Private Limited
Phase 4: Deterministic Backend Calculation Engines (Section 7.4)
"""

from datetime import date
from typing import Any, Dict, List, Optional, Set
from pydantic import BaseModel, Field

from src.engines.reward_engine import AnnualSpendVector
from src.engines.tier_routing_engine import (
    CardEvaluationResult,
    CardRecommendationCandidate,
    TierRoutingEngine,
)
from src.models import (
    BankingRelTierEnum,
    CardDevaluationEvent,
    DevaluationChangeTypeEnum,
    DevaluationSeverityEnum,
    NewCardLaunch,
)
from src.redis_cache import (
    CATALOG_CARDS_TTL_SECONDS,
    CreditIntelligenceCacheManager,
    RedisKeyHelper,
)


class UserDevaluationAlert(BaseModel):
    event_id: str
    card_catalog_id: str
    card_name: str
    severity: DevaluationSeverityEnum
    change_type: DevaluationChangeTypeEnum
    effective_date: date
    impact_summary: str
    old_rule: str
    new_rule: str
    is_active_alert: bool = True


class NewCardLaunchRecommendation(BaseModel):
    launch_id: str
    card_catalog_id: str
    card_name: str
    launch_date: date
    early_bird_perks: Optional[str] = None
    net_roi_inr: float
    effective_return_rate_pct: float
    is_eligible: bool
    eligibility_reason: str


class DevaluationAndLaunchMatcher:
    """
    Matches active card devaluations against user-held cards and filters new card launches
    subject to inquiry guardrails (recent_hard_inquiries_6m < 2) and positive Net ROI.
    """

    def __init__(self, cache_manager: Optional[CreditIntelligenceCacheManager] = None):
        self.cache = cache_manager or CreditIntelligenceCacheManager()

    def get_cached_catalog_data(self, version: int = 1) -> Optional[Dict[str, Any]]:
        """Retrieves cached catalog from Redis (TTL: 6 Hours / 21,600s)."""
        return self.cache.get_card_catalog(version=version)

    def cache_catalog_data(
        self,
        catalog_payload: Dict[str, Any],
        version: int = 1
    ) -> str:
        """Caches catalog data in Redis with 6-hour TTL."""
        return self.cache.set_card_catalog(
            catalog_payload=catalog_payload,
            version=version,
            ttl_seconds=CATALOG_CARDS_TTL_SECONDS
        )

    @classmethod
    def match_devaluations(
        cls,
        user_held_card_ids: Set[str],
        active_events: List[CardDevaluationEvent],
        card_names_map: Optional[Dict[str, str]] = None
    ) -> List[UserDevaluationAlert]:
        """
        Matches active devaluation events against the user's held card catalog IDs.
        Sorts alerts by severity (HIGH > MEDIUM > LOW) and effective date descending.
        """
        card_names = card_names_map or {}
        alerts: List[UserDevaluationAlert] = []

        severity_rank = {
            DevaluationSeverityEnum.HIGH: 3,
            DevaluationSeverityEnum.MEDIUM: 2,
            DevaluationSeverityEnum.LOW: 1
        }

        for ev in active_events:
            if not ev.is_active_alert:
                continue

            # Check if user holds this card
            if ev.card_catalog_id in user_held_card_ids:
                alerts.append(
                    UserDevaluationAlert(
                        event_id=str(ev.event_id),
                        card_catalog_id=ev.card_catalog_id,
                        card_name=card_names.get(ev.card_catalog_id, ev.card_catalog_id),
                        severity=ev.severity,
                        change_type=ev.change_type,
                        effective_date=ev.effective_date,
                        impact_summary=ev.impact_summary,
                        old_rule=ev.old_rule,
                        new_rule=ev.new_rule,
                        is_active_alert=True
                    )
                )

        # Sort by severity descending, then effective date descending
        alerts.sort(
            key=lambda a: (severity_rank.get(a.severity, 0), a.effective_date),
            reverse=True
        )
        return alerts

    @classmethod
    def filter_new_card_launches(
        cls,
        launches: List[NewCardLaunch],
        candidates_map: Dict[str, CardRecommendationCandidate],
        spends: AnnualSpendVector,
        recent_hard_inquiries_6m: int,
        user_banking_tier: BankingRelTierEnum = BankingRelTierEnum.STANDARD
    ) -> List[NewCardLaunchRecommendation]:
        """
        Filter new card launches:
        Surfaces newly launched cards ONLY when:
        1. recent_hard_inquiries_6m < 2 (bureau inquiry guardrail)
        2. NetROI > 0 on user's spend profile
        """
        recommendations: List[NewCardLaunchRecommendation] = []

        # Bureau inquiry guardrail: inquiries >= 2 blocks new card acquisition proposals
        is_inquiry_safe = recent_hard_inquiries_6m < 2

        for launch in launches:
            card_id = launch.card_catalog_id
            candidate = candidates_map.get(card_id)
            if not candidate:
                continue

            # Evaluate Net ROI deterministically
            eval_res = TierRoutingEngine.evaluate_card(
                candidate=candidate,
                spends=spends,
                user_banking_tier=user_banking_tier
            )

            is_positive_roi = eval_res.net_roi_inr > 0

            is_eligible = is_inquiry_safe and is_positive_roi
            if not is_inquiry_safe:
                reason = f"Suppressed: Recent hard inquiries ({recent_hard_inquiries_6m}) >= 2. Applying new cards risks CIBIL score hit."
            elif not is_positive_roi:
                reason = f"Suppressed: Projected Net ROI is non-positive (₹{eval_res.net_roi_inr:,.2f} <= ₹0)."
            else:
                reason = f"Eligible: Clean bureau inquiry profile and positive projected Net ROI of ₹{eval_res.net_roi_inr:,.2f}."

            if is_eligible:
                recommendations.append(
                    NewCardLaunchRecommendation(
                        launch_id=str(launch.launch_id),
                        card_catalog_id=card_id,
                        card_name=candidate.card_name,
                        launch_date=launch.launch_date,
                        early_bird_perks=launch.early_bird_perks,
                        net_roi_inr=eval_res.net_roi_inr,
                        effective_return_rate_pct=eval_res.effective_return_rate_pct,
                        is_eligible=True,
                        eligibility_reason=reason
                    )
                )

        recommendations.sort(key=lambda r: r.net_roi_inr, reverse=True)
        return recommendations
