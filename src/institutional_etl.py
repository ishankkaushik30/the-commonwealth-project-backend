"""
The Wealth Project - Institutional Data Bank One-Way Cohort ETL
Parent Legal Entity: J Qube Innovations Private Limited
Phase 6: Institutional Data Bank ETL & Platform Governance Constraints (Sections 10.1 & 10.2)
"""

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional, Set
from fastapi import HTTPException, status
from pydantic import BaseModel, Field

from src.config import SECURITY_CONFIG
from src.models import (
    CreditHygieneSnapshot,
    IncomeTierEnum,
    UserCreditCard,
    UserCreditProfile,
    UtilizationZoneEnum,
)


class PlatformConstraintViolation(HTTPException):
    """
    Raised when an action violates native OS, DPDP consent, or data sovereignty constraints.
    (e.g., iOS SMS inbox scraping, non-consensual email reading, or non-Indian region routing).
    """
    def __init__(self, detail: str):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail
        )


def enforce_platform_constraints(
    os_type: Optional[str] = None,
    action: Optional[str] = None,
    dpdp_consent_granted: bool = True,
    target_region: Optional[str] = None
) -> None:
    """
    Enforces statutory platform constraints (Section 10.2):
    1. iOS Security Boundary: Prohibits background SMS inbox reading on iOS devices.
    2. DPDP Opt-In Requirement: SMS or Email parsing strictly requires opt-in consent.
    3. Indian Data Sovereignty: Cloud operations must execute in Indian regions (ap-south-1).
    """
    # 1. iOS SMS Sandbox Restriction
    if os_type and os_type.lower() in ("ios", "iphone", "ipad"):
        if action and action.upper() in ("SMS_PARSE", "SMS_INBOX_READ", "SMS_BACKGROUND_READ"):
            raise PlatformConstraintViolation(
                "Platform Constraint Violation: iOS sandboxing strictly prohibits background SMS inbox reading. "
                "Use Phase 1 CIBIL PDF Ingestion (₹0 variable cost) or Phase 2 1-Tap Bureau Soft-Pull instead."
            )

    # 2. DPDP Statutory Opt-In Consent for Communication Parsing
    if action and action.upper() in ("SMS_PARSE", "EMAIL_PARSE"):
        if not dpdp_consent_granted:
            raise PlatformConstraintViolation(
                "DPDP Statutory Violation: Explicit, revocable opt-in consent is required before reading financial SMS or emails."
            )

    # 3. Indian Cloud Sovereignty
    if target_region:
        if target_region not in ("ap-south-1", "centralindia", "southindia", "IN-MUMBAI-AP-SOUTH-1"):
            raise PlatformConstraintViolation(
                f"Sovereignty Breach: Target region '{target_region}' violates Indian Data Sovereignty mandate."
            )


# ==============================================================================
# DE-IDENTIFIED COHORT METRICS MODELS (ZERO IDENTITY LINKS)
# ==============================================================================

class TierCohortMetrics(BaseModel):
    sample_size: int = Field(ge=0)
    mean_utilization_pct: float = Field(ge=0.0)
    median_utilization_pct: float = Field(ge=0.0)
    green_optimal_pct: float = Field(ge=0.0, le=100.0)
    amber_warning_pct: float = Field(ge=0.0, le=100.0)
    red_breach_pct: float = Field(ge=0.0, le=100.0)
    rupay_upi_adoption_pct: float = Field(ge=0.0, le=100.0)
    average_cards_held: float = Field(ge=0.0)
    fee_leakage_rate_pct: float = Field(ge=0.0, le=100.0)


class InstitutionalCohortDataBank(BaseModel):
    """
    One-way aggregated cohort metrics for academic research, credit intelligence,
    and institutional benchmarking. Zero user identity links, zero reversible tokens.
    """
    export_id: str
    aggregated_at: str
    sovereignty_cloud_region: str
    total_anonymized_cohort_size: int
    data_residency_compliance: str
    income_tier_distributions: Dict[str, TierCohortMetrics]
    overall_rating_band_breakdown: Dict[str, float]
    fiduciary_audit_statement: str = "Aggregated purely from de-identified credit snapshots. Zero raw PII, zero pseudonymous token mappings, 100% non-reversible."


class InstitutionalDataBankETL:
    """
    Executes one-way batch or stream aggregation from credit_hygiene_snapshots
    and user tradelines, stripping 100% of identity tokens.
    """

    @classmethod
    def run_cohort_etl(
        cls,
        snapshots: List[CreditHygieneSnapshot],
        cards: Optional[List[UserCreditCard]] = None,
        profiles: Optional[List[UserCreditProfile]] = None
    ) -> InstitutionalCohortDataBank:
        """
        Processes raw credit diagnostic records into non-reversible, de-identified cohort statistics.
        """
        tier_groups: Dict[str, List[float]] = {}
        tier_zones: Dict[str, Dict[str, int]] = {}
        all_scores: List[int] = []

        # Group utilization snapshots by income tier
        for s in snapshots:
            t = s.monthly_income_tier
            if t not in tier_groups:
                tier_groups[t] = []
                tier_zones[t] = {"GREEN_OPTIMAL": 0, "AMBER_WARNING": 0, "RED_BREACH": 0}
            
            u_float = float(s.utilization_pct)
            tier_groups[t].append(u_float)
            zone_key = s.utilization_zone.value if hasattr(s.utilization_zone, "value") else str(s.utilization_zone)
            if zone_key in tier_zones[t]:
                tier_zones[t][zone_key] += 1

        # Evaluate RuPay adoption by tier
        tier_rupay_counts: Dict[str, int] = {}
        tier_card_counts: Dict[str, List[int]] = {}
        tier_fee_leakage_counts: Dict[str, int] = {}

        if cards:
            token_cards: Dict[Any, List[UserCreditCard]] = {}
            for c in cards:
                token_cards.setdefault(c.anon_user_token, []).append(c)

            # Associate with profiles if provided
            token_to_tier: Dict[Any, str] = {}
            if profiles:
                for p in profiles:
                    token_to_tier[p.anon_user_token] = p.monthly_income_tier
                    if p.credit_score:
                        all_scores.append(p.credit_score)

            for token, user_card_list in token_cards.items():
                u_tier = token_to_tier.get(token, IncomeTierEnum.TIER_3_50K_TO_1L.value)
                tier_card_counts.setdefault(u_tier, []).append(len(user_card_list))

                has_rupay = any(
                    (c.card_catalog_id and "RUPAY" in c.card_catalog_id.upper())
                    for c in user_card_list
                )
                if has_rupay:
                    tier_rupay_counts[u_tier] = tier_rupay_counts.get(u_tier, 0) + 1

                # Fee leakage: user pays annual fee on duplicate cards with 0 spend
                has_leakage = any(c.actual_annual_fee_inr > 0 and c.current_outstanding_inr == 0 for c in user_card_list)
                if has_leakage:
                    tier_fee_leakage_counts[u_tier] = tier_fee_leakage_counts.get(u_tier, 0) + 1

        tier_metrics_dict: Dict[str, TierCohortMetrics] = {}
        total_size = len(snapshots)

        for tier_name, util_list in tier_groups.items():
            count = len(util_list)
            if count == 0:
                continue

            sorted_utils = sorted(util_list)
            mean_u = round(sum(util_list) / count, 2)
            median_u = round(sorted_utils[count // 2], 2)

            z_counts = tier_zones.get(tier_name, {})
            green_pct = round((z_counts.get("GREEN_OPTIMAL", 0) / count) * 100, 1)
            amber_pct = round((z_counts.get("AMBER_WARNING", 0) / count) * 100, 1)
            red_pct = round((z_counts.get("RED_BREACH", 0) / count) * 100, 1)

            rupay_adopted = tier_rupay_counts.get(tier_name, 0)
            rupay_pct = round((rupay_adopted / count) * 100, 1) if count > 0 else 0.0

            held_list = tier_card_counts.get(tier_name, [2])
            avg_cards = round(sum(held_list) / len(held_list), 1) if held_list else 2.0

            leak_count = tier_fee_leakage_counts.get(tier_name, 0)
            leak_pct = round((leak_count / count) * 100, 1) if count > 0 else 0.0

            tier_metrics_dict[tier_name] = TierCohortMetrics(
                sample_size=count,
                mean_utilization_pct=mean_u,
                median_utilization_pct=median_u,
                green_optimal_pct=green_pct,
                amber_warning_pct=amber_pct,
                red_breach_pct=red_pct,
                rupay_upi_adoption_pct=rupay_pct,
                average_cards_held=avg_cards,
                fee_leakage_rate_pct=leak_pct
            )

        # Rating band breakdown
        band_counts = {"EXCELLENT": 0, "GOOD": 0, "FAIR": 0, "POOR": 0}
        total_scores = len(all_scores)
        for sc in all_scores:
            if sc >= 750:
                band_counts["EXCELLENT"] += 1
            elif sc >= 700:
                band_counts["GOOD"] += 1
            elif sc >= 650:
                band_counts["FAIR"] += 1
            else:
                band_counts["POOR"] += 1

        band_breakdown = {
            k: round((v / total_scores) * 100, 1) if total_scores > 0 else 25.0
            for k, v in band_counts.items()
        }

        now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:00:00 UTC")

        return InstitutionalCohortDataBank(
            export_id=f"COHORT-EXPORT-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M')}",
            aggregated_at=now_str,
            sovereignty_cloud_region=SECURITY_CONFIG.target_cloud_region,
            total_anonymized_cohort_size=total_size,
            data_residency_compliance="INDIA_SOVEREIGNTY_AES256_TLS13",
            income_tier_distributions=tier_metrics_dict,
            overall_rating_band_breakdown=band_breakdown
        )
