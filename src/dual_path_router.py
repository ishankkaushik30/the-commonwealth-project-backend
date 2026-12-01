"""
The Wealth Project - Dual-Path Ingress Router & Pseudonymization Pipeline
Parent Legal Entity: J Qube Innovations Private Limited
Phase 2: Edge PII Scrubber, Header Scrambler & Dual-Path Routing (Sections 3.2, 5.1 & 10.1)
"""

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple, Union
from uuid import UUID, uuid4
from pydantic import BaseModel, Field

from src.crypto import IdentityTokenManager, PanHasher, VaultCryptoEngine
from src.models import (
    BureauConsentLedger,
    BureauRawArtifacts,
    BureauSourceEnum,
    ConsentPurposeEnum,
    UserIdentityExt,
    utc_now,
)
from src.pii_scrubber import EdgePiiScrubber


class DiagnosticIngestionPacket(BaseModel):
    """
    Clean, pseudonymized packet forwarded to credit_diagnostics and LLM orchestration.
    Guaranteed zero PII content.
    """
    anon_user_token: UUID
    scrubbed_diagnostics: Dict[str, Any]
    contains_zero_pii: bool = True
    routed_at: datetime = Field(default_factory=utc_now)


class VaultStoragePacket(BaseModel):
    """
    Encrypted PII payload routed strictly to pii_vault (Zero AI / LLM access).
    """
    user_identity: Optional[UserIdentityExt] = None
    consent_record: Optional[BureauConsentLedger] = None
    bureau_artifact: Optional[BureauRawArtifacts] = None


class DualPathRouter:
    """
    Orchestrates perimeter dual-path data isolation:
    1. Raw PII -> pii_vault (AES-256-GCM encrypted, Zero AI access)
    2. Scrubbed Financial Diagnostics -> credit_diagnostics & LLMs (keyed by anon_user_token)
    """

    def __init__(
        self,
        crypto_engine: Optional[VaultCryptoEngine] = None,
        pan_hasher: Optional[PanHasher] = None,
        token_manager: Optional[IdentityTokenManager] = None
    ):
        self.crypto = crypto_engine or VaultCryptoEngine()
        self.hasher = pan_hasher or PanHasher()
        self.token_manager = token_manager or IdentityTokenManager()

    def process_bureau_ingestion(
        self,
        user_id: Union[str, UUID],
        raw_bureau_payload: Union[bytes, str],
        bureau_source: Union[BureauSourceEnum, str],
        raw_pan: Optional[str] = None,
        raw_dob: Optional[str] = None,
        extracted_financial_signals: Optional[Dict[str, Any]] = None,
        retention_days: int = 365
    ) -> Tuple[VaultStoragePacket, DiagnosticIngestionPacket]:
        """
        Executes dual-path routing:
        - Path 1 (Vault): Encrypts raw bureau artifact, PAN, and DOB with AES-256-GCM.
        - Path 2 (Diagnostics): Computes anon_user_token one-way mapping, deeply scrubs
          financial signals, and purges all PII.
        """
        uid = UUID(str(user_id)) if not isinstance(user_id, UUID) else user_id
        source_enum = BureauSourceEnum(bureau_source) if isinstance(bureau_source, str) else bureau_source

        # ---------------------------------------------------------------------
        # PATH 1: pii_vault (Zero AI Access, AES-256-GCM Encrypted)
        # ---------------------------------------------------------------------
        # 1. Encrypt raw bureau payload (PDF bytes or JSON)
        payload_bytes = raw_bureau_payload.encode("utf-8") if isinstance(raw_bureau_payload, str) else raw_bureau_payload
        encrypted_raw_artifact = self.crypto.encrypt(payload_bytes)

        bureau_artifact = BureauRawArtifacts(
            artifact_id=uuid4(),
            user_id=uid,
            bureau_source=source_enum,
            raw_payload_encrypted=encrypted_raw_artifact,
            fetched_at=utc_now(),
            expires_at=utc_now() + timedelta(days=retention_days)
        )

        user_identity = None
        if raw_pan and raw_dob:
            normalized_pan = PanHasher.normalize_pan(raw_pan)
            pan_hash = self.hasher.hash_pan(normalized_pan)
            pan_enc = self.crypto.encrypt(normalized_pan)
            dob_enc = self.crypto.encrypt(raw_dob.strip())

            user_identity = UserIdentityExt(
                user_id=uid,
                pan_encrypted=pan_enc,
                pan_hash=pan_hash,
                dob_encrypted=dob_enc,
                updated_at=utc_now()
            )

        vault_packet = VaultStoragePacket(
            user_identity=user_identity,
            bureau_artifact=bureau_artifact
        )

        # ---------------------------------------------------------------------
        # PATH 2: credit_diagnostics (Pseudonymized, Scrubbed, Safe for AI)
        # ---------------------------------------------------------------------
        # 1. Deterministic one-way derivation of anon_user_token
        anon_user_token = self.token_manager.generate_anon_token(uid)

        # 2. Deep scrub of financial signals (removes names, phones, PANs, raw communication)
        scrubbed_signals = EdgePiiScrubber.scrub_dict(extracted_financial_signals or {})

        diagnostic_packet = DiagnosticIngestionPacket(
            anon_user_token=anon_user_token,
            scrubbed_diagnostics=scrubbed_signals,
            contains_zero_pii=True,
            routed_at=utc_now()
        )

        return vault_packet, diagnostic_packet
