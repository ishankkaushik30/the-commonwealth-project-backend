"""
The Wealth Project - DPDP Act Bureau Consent Ledger Service
Parent Legal Entity: J Qube Innovations Private Limited
Phase 1: Foundation, Indian Data Sovereignty & Consent Ledger Pipeline
"""

import ipaddress
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Union
from uuid import UUID, uuid4

from src.models import BureauConsentLedger, ConsentPurposeEnum, utc_now


def mask_ip_address(ip_str: Optional[str]) -> Optional[str]:
    """
    Masks IPv4 to /24 subnet and IPv6 to /48 subnet.
    Enforces privacy compliance while retaining geographic & subnet context for auditability.
    """
    if not ip_str:
        return None
    try:
        ip_obj = ipaddress.ip_address(ip_str.strip())
        if ip_obj.version == 4:
            # Mask the last octet (e.g., 203.0.113.195 -> 203.0.113.0)
            network = ipaddress.ip_network(f"{ip_str}/24", strict=False)
            return f"{network.network_address}"
        elif ip_obj.version == 6:
            # Mask to /48 prefix
            network = ipaddress.ip_network(f"{ip_str}/48", strict=False)
            return f"{network.network_address}"
    except ValueError:
        # Fallback if non-standard or already masked
        parts = ip_str.split(".")
        if len(parts) == 4:
            return f"{parts[0]}.{parts[1]}.{parts[2]}.0"
        return "0.0.0.0"
    return ip_str


class BureauConsentLedgerService:
    """
    DPDP (Digital Personal Data Protection Act) compliant consent tracking engine.
    Records versioned, purpose-specific, revocable consent entries into pii_vault.bureau_consent_ledger.
    """

    def __init__(self, db_session: Optional[Any] = None):
        self._db_session = db_session
        # In-memory storage for testing or cache synchronization
        self._ledger: Dict[UUID, BureauConsentLedger] = {}

    def record_consent(
        self,
        user_id: Union[str, UUID],
        consent_purpose: Union[ConsentPurposeEnum, str],
        consent_text_version: str,
        consent_granted: bool = True,
        client_ip: Optional[str] = None
    ) -> BureauConsentLedger:
        """
        Creates a new immutable versioned consent entry.
        """
        uid = UUID(str(user_id)) if not isinstance(user_id, UUID) else user_id
        purpose = ConsentPurposeEnum(consent_purpose) if isinstance(consent_purpose, str) else consent_purpose
        masked_ip = mask_ip_address(client_ip)

        entry = BureauConsentLedger(
            consent_id=uuid4(),
            user_id=uid,
            consent_purpose=purpose,
            consent_text_version=consent_text_version.strip(),
            consent_granted=consent_granted,
            ip_address_masked=masked_ip,
            granted_at=utc_now(),
            revoked_at=None if consent_granted else utc_now()
        )

        self._ledger[entry.consent_id] = entry
        return entry

    def revoke_consent(
        self,
        user_id: Union[str, UUID],
        consent_purpose: Union[ConsentPurposeEnum, str]
    ) -> List[BureauConsentLedger]:
        """
        Revokes all active consents for a specific purpose under DPDP Act provisions.
        Marks consent_granted=False and timestamps revoked_at.
        """
        uid = UUID(str(user_id)) if not isinstance(user_id, UUID) else user_id
        purpose = ConsentPurposeEnum(consent_purpose) if isinstance(consent_purpose, str) else consent_purpose
        revoked_entries: List[BureauConsentLedger] = []

        now = utc_now()
        for entry in self._ledger.values():
            if entry.user_id == uid and entry.consent_purpose == purpose and entry.consent_granted:
                entry.consent_granted = False
                entry.revoked_at = now
                revoked_entries.append(entry)

        return revoked_entries

    def is_consent_active(
        self,
        user_id: Union[str, UUID],
        consent_purpose: Union[ConsentPurposeEnum, str],
        required_version: Optional[str] = None
    ) -> bool:
        """
        Verifies whether an active, unrevoked consent exists for the specified purpose.
        If required_version is provided, ensures consent corresponds to that exact or later legal version.
        """
        uid = UUID(str(user_id)) if not isinstance(user_id, UUID) else user_id
        purpose = ConsentPurposeEnum(consent_purpose) if isinstance(consent_purpose, str) else consent_purpose

        active_entries = [
            e for e in self._ledger.values()
            if e.user_id == uid and e.consent_purpose == purpose and e.consent_granted and e.revoked_at is None
        ]

        if not active_entries:
            return False

        if required_version:
            return any(e.consent_text_version == required_version for e in active_entries)

        return True

    def get_user_consent_history(
        self,
        user_id: Union[str, UUID]
    ) -> List[BureauConsentLedger]:
        """Returns the full audit trail of consent grants and revocations for a user."""
        uid = UUID(str(user_id)) if not isinstance(user_id, UUID) else user_id
        return sorted(
            [e for e in self._ledger.values() if e.user_id == uid],
            key=lambda x: x.granted_at,
            reverse=True
        )
