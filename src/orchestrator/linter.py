"""
The Wealth Project - 5-Gate Post-LLM Compliance & Output Linter
Parent Legal Entity: J Qube Innovations Private Limited
Phase 5: Tab 4B Post-LLM Middleware & Security Gates (Section 9.4)
"""

import json
import logging
import re
from typing import Any, Dict, List, Optional, Set, Tuple, Union
from src.catalog_store import CardCatalogRepository
from src.models import CardCatalog
from src.orchestrator.contracts import (
    KeepDowngradeCloseItem,
    LLMOrchestratorContext,
    RecommendedCardItem,
    SpendCapitalizationOutput,
)

logger = logging.getLogger("twp.post_llm_linter")


# ==============================================================================
# ALERT & EXCEPTION CLASSES
# ==============================================================================

class AlertSeverity:
    S1 = "S1_CRITICAL_SECURITY"   # Hard blocker: PII leaks, brand violations
    S2 = "S2_COMPLIANCE_WARNING"  # Soft guardrail: formula drift, zone mismatch


class LinterAlert:
    def __init__(self, severity: str, gate: str, message: str, details: Optional[Dict[str, Any]] = None):
        self.severity = severity
        self.gate = gate
        self.message = message
        self.details = details or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "severity": self.severity,
            "gate": self.gate,
            "message": self.message,
            "details": self.details
        }


class LinterSecurityException(Exception):
    """Raised on Gate 5 S1 Critical Security/PII Violations to block emission."""
    def __init__(self, message: str, alert: LinterAlert):
        super().__init__(message)
        self.alert = alert


class LinterGroundingException(Exception):
    """Raised when hallucinated catalog IDs cannot be safely grounded."""
    pass


# Global in-memory log of raised linter alerts for monitoring and test audits
LINTER_ALERT_AUDIT_LOG: List[LinterAlert] = []


def record_linter_alert(severity: str, gate: str, message: str, details: Optional[Dict[str, Any]] = None) -> LinterAlert:
    alert = LinterAlert(severity, gate, message, details)
    LINTER_ALERT_AUDIT_LOG.append(alert)
    if severity == AlertSeverity.S1:
        logger.critical(f"[{severity}] [{gate}] {message} - Details: {details}")
    else:
        logger.warning(f"[{severity}] [{gate}] {message} - Details: {details}")
    return alert


# ==============================================================================
# GATE 5 REGEX PATTERNS & RETIRED BRANDS
# ==============================================================================

RE_PAN = re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b")
RE_MOBILE = re.compile(r"\b(?:(?:\+91|91|0)?[6-9]\d{9})\b")
RE_EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
RE_CARD_NUMBER = re.compile(r"\b(?:\d{4}[ -]?){3}\d{4}\b")

RETIRED_BRAND_STRINGS: Set[str] = {
    "creditseva",
    "bankbazaar",
    "oldbrand",
    "legacyswipe",
    "paisabazaar",
    "credr"
}


# ==============================================================================
# 5-GATE COMPLIANCE & LINTER MIDDLEWARE
# ==============================================================================

class PostLLMOutputLinter:
    """
    Mandatory 5-Gate Output Linter (LLD Section 9.4).
    Validates every LLM JSON output before client delivery.
    """

    @classmethod
    def lint_and_repair(
        cls,
        output_data: Union[Dict[str, Any], SpendCapitalizationOutput],
        context: LLMOrchestratorContext,
        catalog_repo: CardCatalogRepository,
        allow_external_ai_cards: bool = False,
    ) -> SpendCapitalizationOutput:
        """
        Executes all 5 gates sequentially. Returns a repaired and validated SpendCapitalizationOutput,
        or raises LinterSecurityException if Gate 5 fails.
        """
        # Step 0: Ensure we have a working dictionary
        if isinstance(output_data, SpendCapitalizationOutput):
            raw_payload = output_data.model_dump(mode="json")
        else:
            raw_payload = dict(output_data)

        # ----------------------------------------------------------------------
        # GATE 5: PII & LEGACY BRAND LEAK CHECK (RUN FIRST FOR INSTANT KILL-SWITCH)
        # ----------------------------------------------------------------------
        cls._execute_gate_5_pii_and_brand_leak(raw_payload)

        # ----------------------------------------------------------------------
        # GATE 1: 30% / 50% UTILIZATION GUARDRAIL CHECK
        # ----------------------------------------------------------------------
        cls._execute_gate_1_utilization_guardrail(raw_payload, context)

        # ----------------------------------------------------------------------
        # GATE 2: MANDATORY RUPAY UPI PRESENCE
        # ----------------------------------------------------------------------
        cls._execute_gate_2_mandatory_rupay_upi(raw_payload, context, catalog_repo)

        # ----------------------------------------------------------------------
        # GATE 3: CATALOG GROUNDING CHECK (WITH OPTIONAL AI EXTERNAL DISCOVERY)
        # ----------------------------------------------------------------------
        cls._execute_gate_3_catalog_grounding(
            raw_payload,
            context,
            catalog_repo,
            allow_external_ai_cards=allow_external_ai_cards,
        )

        # ----------------------------------------------------------------------
        # GATE 4: ANCHOR CARD & SAFE-CLOSURE LOCK
        # ----------------------------------------------------------------------
        cls._execute_gate_4_anchor_card_lock(raw_payload, context)

        # Re-run Gate 5 on final repaired payload
        cls._execute_gate_5_pii_and_brand_leak(raw_payload)

        # Final Pydantic validation
        return SpendCapitalizationOutput(**raw_payload)

    # --------------------------------------------------------------------------
    # GATE 1 IMPLEMENTATION
    # --------------------------------------------------------------------------
    @classmethod
    def _execute_gate_1_utilization_guardrail(
        cls,
        payload: Dict[str, Any],
        context: LLMOrchestratorContext
    ) -> None:
        audit = payload.get("credit_hygiene_audit", {})
        det_zone = context.deterministic_flags.utilization_zone
        det_util = context.deterministic_flags.utilization_pct

        zone_mismatch = audit.get("utilization_zone") != det_zone
        guidance = str(audit.get("utilization_guidance", ""))

        # Check for banned legacy drifts: e.g., "3%" or "5%" utilization recommendations
        legacy_drift = bool(re.search(r"\b[35]%\b", guidance))

        # Check for unconscionable endorsement above 50%
        endorses_above_50 = bool(re.search(r"(?:spend|utilize|limit)\s+(?:up\s+to|above|till)\s+(?:5[1-9]|[6-9]\d|100)%", guidance, re.I))

        # Check if guidance communicates 30% and 50%
        mentions_guardrails = ("30%" in guidance or "30.0%" in guidance) and ("50%" in guidance or "50.0%" in guidance)

        needs_patch = zone_mismatch or legacy_drift or endorses_above_50 or (not mentions_guardrails)

        if needs_patch:
            reason = []
            if zone_mismatch:
                reason.append(f"Zone mismatch (LLM='{audit.get('utilization_zone')}', Det='{det_zone}')")
            if legacy_drift:
                reason.append("Legacy drift (found 3% or 5% figure)")
            if endorses_above_50:
                reason.append("Endorsement of utilization above 50% ceiling")
            if not mentions_guardrails:
                reason.append("Missing explicit 30% recommendation or 50% ceiling mention")

            record_linter_alert(
                severity=AlertSeverity.S2,
                gate="GATE_1_UTILIZATION_GUARDRAIL",
                message=f"Gate 1 auto-patching triggered: {'; '.join(reason)}",
                details={"original_zone": audit.get("utilization_zone"), "target_zone": det_zone}
            )

            # Auto-patch from deterministic template
            audit["utilization_zone"] = det_zone
            audit["utilization_pct"] = det_util

            if context.preferred_language == "HI":
                audit["utilization_guidance"] = (
                    f"द वेल्थ प्रोजेक्ट की सख्त सिफारिश है कि आप अपने कुल क्रेडिट लिमिट का केवल 30% ({det_util}%) तक ही खर्च करें। "
                    f"सिबिल (CIBIL) की 50% की अधिकतम सीमा को कभी पार न करें, अन्यथा आपका क्रेडिट स्कोर गिर सकता है।"
                )
            elif context.preferred_language == "HINGLISH":
                audit["utilization_guidance"] = (
                    f"The Wealth Project ka recommendation hai ki aap utilization ko hamesha 30% ({det_util}%) ke andar rakhein. "
                    f"CIBIL bureau ki 50% maximum ceiling ko kabhi exceed na karein taaki aapka credit score safe rahe."
                )
            else:
                audit["utilization_guidance"] = (
                    f"The Wealth Project strictly recommends keeping credit utilization at or below 30% (30.0%) ({det_util}% current). "
                    f"Never exceed the 50% (50.0%) CIBIL bureau ceiling, as breaches trigger immediate score penalties."
                )

            payload["credit_hygiene_audit"] = audit

    # --------------------------------------------------------------------------
    # GATE 2 IMPLEMENTATION
    # --------------------------------------------------------------------------
    @classmethod
    def _execute_gate_2_mandatory_rupay_upi(
        cls,
        payload: Dict[str, Any],
        context: LLMOrchestratorContext,
        catalog_repo: CardCatalogRepository
    ) -> None:
        mix = payload.get("recommended_card_mix", {})
        rupay_card = mix.get("mandatory_rupay_upi_card", {})
        card_id = rupay_card.get("card_catalog_id")

        valid_rupay = False
        if card_id:
            card_obj = catalog_repo.get_card(card_id)
            if card_obj and card_obj.is_upi_enabled and card_obj.is_active:
                valid_rupay = True

        if not valid_rupay:
            record_linter_alert(
                severity=AlertSeverity.S2,
                gate="GATE_2_MANDATORY_RUPAY_UPI",
                message="Missing or invalid mandatory RuPay UPI card in recommendation mix. Auto-patching with active catalog record.",
                details={"invalid_card_id": card_id}
            )

            # Find best RuPay card from simulations or catalog
            patched_card = None
            for sim in context.deterministic_card_simulations:
                if sim.is_rupay_upi and sim.is_recommended:
                    patched_card = RecommendedCardItem(
                        card_catalog_id=sim.card_id,
                        card_name=sim.card_name,
                        issuer_bank=sim.issuer_bank,
                        annual_fee_inr=sim.annual_fee_inr,
                        effective_return_rate_pct=sim.effective_return_rate_pct,
                        net_roi_inr=sim.net_roi_inr,
                        is_rupay_upi=True,
                        justification="Mandatory RuPay UPI card to capture everyday merchant QR spends."
                    ).model_dump()
                    break

            if not patched_card:
                # Fallback to Kiwi Axis RuPay
                patched_card = RecommendedCardItem(
                    card_catalog_id="KIWI_AXIS_RUPAY",
                    card_name="Kiwi Axis Bank Virtual RuPay Credit Card",
                    issuer_bank="Axis Bank",
                    annual_fee_inr=0.0,
                    effective_return_rate_pct=1.5,
                    net_roi_inr=1500.0,
                    is_rupay_upi=True,
                    justification="Lifetime-free virtual RuPay UPI card capturing 1.5% cashback on everyday QR scans."
                ).model_dump()

            mix["mandatory_rupay_upi_card"] = patched_card
            payload["recommended_card_mix"] = mix

    # --------------------------------------------------------------------------
    # GATE 3 IMPLEMENTATION
    # --------------------------------------------------------------------------
    @classmethod
    def _execute_gate_3_catalog_grounding(
        cls,
        payload: Dict[str, Any],
        context: LLMOrchestratorContext,
        catalog_repo: CardCatalogRepository,
        allow_external_ai_cards: bool = False,
    ) -> None:
        """
        Ensures emitted card_catalog_ids ground in the catalog, OR when
        allow_external_ai_cards=True preserves real AI-discovered market cards
        tagged with is_catalog_grounded=False while still blocking obvious fakes.
        """
        allowed_ids: Set[str] = set(context.eligible_catalog_subset)
        for card in context.existing_cards:
            if card.card_catalog_id:
                allowed_ids.add(card.card_catalog_id)

        # Also permit canonical catalog cards that are active for safety
        canonical_ids: Set[str] = {c.card_catalog_id for c in catalog_repo.get_all_cards()}

        mix = payload.get("recommended_card_mix", {})
        core_cards = mix.get("core_and_luxury_cards", [])
        grounded_core_cards = []

        for card in core_cards:
            cid = card.get("card_catalog_id")
            if cid in allowed_ids or cid in canonical_ids:
                card.setdefault("is_catalog_grounded", True)
                card.setdefault("source_badge", "Catalog Verified")
                grounded_core_cards.append(card)
            elif allow_external_ai_cards and cls._is_valid_external_ai_card(card):
                card["is_catalog_grounded"] = False
                card["source_badge"] = "AI External Suggestion"
                grounded_core_cards.append(card)
            else:
                record_linter_alert(
                    severity=AlertSeverity.S2,
                    gate="GATE_3_CATALOG_GROUNDING",
                    message=f"Hallucinated card catalog ID '{cid}' detected in core cards. Removing from recommendation.",
                    details={"hallucinated_id": cid}
                )

        mix["core_and_luxury_cards"] = grounded_core_cards
        payload["recommended_card_mix"] = mix

        # Validate matrix cards as well
        portfolio = payload.get("existing_portfolio_diagnostics", {})
        matrix = portfolio.get("keep_downgrade_close_matrix", [])
        for item in matrix:
            cid = item.get("card_catalog_id")
            if cid and (cid not in allowed_ids and cid not in canonical_ids):
                record_linter_alert(
                    severity=AlertSeverity.S2,
                    gate="GATE_3_CATALOG_GROUNDING",
                    message=f"Hallucinated card catalog ID '{cid}' in portfolio matrix. Cleared catalog reference.",
                    details={"hallucinated_id": cid}
                )
                item["card_catalog_id"] = None

    @staticmethod
    def _is_valid_external_ai_card(card: Dict[str, Any]) -> bool:
        """Sanity check preventing dummy/placeholder cards from passing as external AI picks."""
        cid = str(card.get("card_catalog_id") or "").strip()
        name = str(card.get("card_name") or "").strip()
        bank = str(card.get("issuer_bank") or "").strip()
        if not cid or not name or not bank:
            return False
        blocked_tokens = ("hallucinated", "fake", "dummy", "test_card")
        combined = f"{cid} {name} {bank}".lower()
        return not any(tok in combined for tok in blocked_tokens)

    # --------------------------------------------------------------------------
    # GATE 4 IMPLEMENTATION
    # --------------------------------------------------------------------------
    @classmethod
    def _execute_gate_4_anchor_card_lock(
        cls,
        payload: Dict[str, Any],
        context: LLMOrchestratorContext
    ) -> None:
        """
        Guarantees oldest_card_id is never assigned CONSIDER_CLOSE and unsafe closures are locked.
        """
        portfolio = payload.get("existing_portfolio_diagnostics", {})
        matrix = portfolio.get("keep_downgrade_close_matrix", [])
        oldest_id = context.oldest_card_id

        for item in matrix:
            card_id = item.get("card_id")
            card_catalog_id = item.get("card_catalog_id")
            is_oldest = (oldest_id and (card_id == oldest_id or card_catalog_id == oldest_id))

            if is_oldest:
                if item.get("action") == "CONSIDER_CLOSE":
                    record_linter_alert(
                        severity=AlertSeverity.S2,
                        gate="GATE_4_ANCHOR_CARD_LOCK",
                        message=f"Oldest anchor card '{card_id}' was assigned CONSIDER_CLOSE. Overriding action to KEEP.",
                        details={"card_id": card_id, "oldest_card_id": oldest_id}
                    )
                    item["action"] = "KEEP"
                    item["safe_to_close"] = False
                    item["rationale"] = "Oldest anchor credit card must never be closed as it anchors your credit history length."

            # If action is CONSIDER_CLOSE but safe_to_close is false, override to KEEP
            if item.get("action") == "CONSIDER_CLOSE" and not item.get("safe_to_close", False):
                record_linter_alert(
                    severity=AlertSeverity.S2,
                    gate="GATE_4_ANCHOR_CARD_LOCK",
                    message=f"Card '{card_id}' closure cannot proceed because post-closure utilization breaches safe thresholds.",
                    details={"card_id": card_id}
                )
                item["action"] = "KEEP"
                item["rationale"] = "Closing this card would cause post-closure credit utilization to spike above the 50.0% ceiling."

        payload["existing_portfolio_diagnostics"]["keep_downgrade_close_matrix"] = matrix

    # --------------------------------------------------------------------------
    # GATE 5 IMPLEMENTATION (PII & BRAND LEAK KILL-SWITCH)
    # --------------------------------------------------------------------------
    @classmethod
    def _execute_gate_5_pii_and_brand_leak(cls, payload: Dict[str, Any]) -> None:
        """
        Scans entire JSON text for PAN, phone, email, card numbers, or retired brands.
        Raises LinterSecurityException (S1 Critical) on match to abort emission.
        """
        serialized = json.dumps(payload, default=str)

        # Check PAN
        pan_match = RE_PAN.search(serialized)
        if pan_match:
            alert = record_linter_alert(
                severity=AlertSeverity.S1,
                gate="GATE_5_PII_LEAK",
                message=f"Leaked PAN pattern '{pan_match.group(0)}' detected in LLM output payload.",
                details={"token": pan_match.group(0)}
            )
            raise LinterSecurityException(f"S1 Security Alert: Leaked PAN pattern in output.", alert)

        # Check Email
        email_match = RE_EMAIL.search(serialized)
        if email_match:
            alert = record_linter_alert(
                severity=AlertSeverity.S1,
                gate="GATE_5_PII_LEAK",
                message=f"Leaked email address '{email_match.group(0)}' detected in LLM output payload.",
                details={"token": email_match.group(0)}
            )
            raise LinterSecurityException(f"S1 Security Alert: Leaked email address in output.", alert)

        # Check Card Numbers (16-digit sequences)
        card_match = RE_CARD_NUMBER.search(serialized)
        if card_match:
            alert = record_linter_alert(
                severity=AlertSeverity.S1,
                gate="GATE_5_PII_LEAK",
                message=f"Leaked 16-digit card number '{card_match.group(0)}' detected in LLM output payload.",
                details={"token": card_match.group(0)}
            )
            raise LinterSecurityException(f"S1 Security Alert: Leaked card number in output.", alert)

        # Check Mobile Numbers (10-digit Indian numbers)
        mobile_match = RE_MOBILE.search(serialized)
        if mobile_match:
            matched_str = mobile_match.group(0)
            # Filter out timestamps or common numbers like 300000
            if len(matched_str) == 10 and matched_str[0] in "6789":
                alert = record_linter_alert(
                    severity=AlertSeverity.S1,
                    gate="GATE_5_PII_LEAK",
                    message=f"Leaked mobile phone number '{matched_str}' detected in LLM output payload.",
                    details={"token": matched_str}
                )
                raise LinterSecurityException(f"S1 Security Alert: Leaked mobile phone number in output.", alert)

        # Check Retired Brand Names
        lowered = serialized.lower()
        for retired_brand in RETIRED_BRAND_STRINGS:
            if retired_brand in lowered:
                alert = record_linter_alert(
                    severity=AlertSeverity.S1,
                    gate="GATE_5_RETIRED_BRAND_LEAK",
                    message=f"Retired brand string '{retired_brand}' detected in LLM output payload.",
                    details={"retired_brand": retired_brand}
                )
                raise LinterSecurityException(f"S1 Governance Alert: Retired brand string in output.", alert)


def lint_llm_output(
    output_data: Union[Dict[str, Any], SpendCapitalizationOutput],
    context: LLMOrchestratorContext,
    catalog_repo: Optional[CardCatalogRepository] = None,
    allow_external_ai_cards: bool = False,
) -> SpendCapitalizationOutput:
    """Convenience functional wrapper for PostLLMOutputLinter."""
    repo = catalog_repo or CardCatalogRepository()
    return PostLLMOutputLinter.lint_and_repair(
        output_data,
        context,
        repo,
        allow_external_ai_cards=allow_external_ai_cards,
    )
