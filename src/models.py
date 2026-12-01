"""
The Wealth Project - Pydantic Domain Models
Parent Legal Entity: J Qube Innovations Private Limited
Phase 1: Foundation, Indian Data Sovereignty & PostgreSQL Partitioned Schemas
"""

from datetime import date, datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4
from pydantic import BaseModel, Field, field_validator


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


# ==============================================================================
# ENUM DEFINITIONS
# ==============================================================================

class ConsentPurposeEnum(str, Enum):
    CIBIL_PDF_PARSE = "CIBIL_PDF_PARSE"
    BUREAU_SOFT_PULL = "BUREAU_SOFT_PULL"
    SMS_PARSE = "SMS_PARSE"
    EMAIL_PARSE = "EMAIL_PARSE"


class BureauSourceEnum(str, Enum):
    CIBIL_PDF = "CIBIL_PDF"
    CIBIL_DTC = "CIBIL_DTC"
    EXPERIAN_3PP = "EXPERIAN_3PP"
    CRIF_3PP = "CRIF_3PP"


class CardNetworkEnum(str, Enum):
    RUPAY = "RUPAY"
    VISA = "VISA"
    MASTERCARD = "MASTERCARD"
    AMEX = "AMEX"
    DINERS = "DINERS"


class IncomeTierEnum(str, Enum):
    TIER_1_UP_TO_20K = "TIER_1_UP_TO_20K"
    TIER_2_20K_TO_50K = "TIER_2_20K_TO_50K"
    TIER_3_50K_TO_1L = "TIER_3_50K_TO_1L"
    TIER_3_50K_TO_1_5L = "TIER_3_50K_TO_1_5L"
    TIER_4_1L_TO_3L = "TIER_4_1L_TO_3L"
    TIER_4_1_5L_TO_3L = "TIER_4_1_5L_TO_3L"
    TIER_5_3L_PLUS = "TIER_5_3L_PLUS"


class RewardCurrencyTypeEnum(str, Enum):
    DIRECT_CASHBACK = "DIRECT_CASHBACK"
    REWARD_POINTS = "REWARD_POINTS"
    MILES = "MILES"


class DevaluationSeverityEnum(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class DevaluationChangeTypeEnum(str, Enum):
    REWARD_CAP = "REWARD_CAP"
    TRANSFER_RATIO_CUT = "TRANSFER_RATIO_CUT"
    LOUNGE_SPEND_GATE = "LOUNGE_SPEND_GATE"
    EXCLUSION_ADDED = "EXCLUSION_ADDED"
    FEE_HIKE = "FEE_HIKE"


class BankingRelTierEnum(str, Enum):
    STANDARD = "STANDARD"
    PREMIER = "PREMIER"
    BURGUNDY = "BURGUNDY"
    PRIVATE_WEALTH = "PRIVATE_WEALTH"


class ScoreSourceEnum(str, Enum):
    CIBIL_PDF = "CIBIL_PDF"
    CIBIL_DTC = "CIBIL_DTC"
    EXPERIAN_3PP = "EXPERIAN_3PP"
    CRIF_3PP = "CRIF_3PP"
    UNVERIFIED_SELF_DECLARED = "UNVERIFIED_SELF_DECLARED"


class IngestionSourceEnum(str, Enum):
    BUREAU_TRADELINE = "BUREAU_TRADELINE"
    CIBIL_PDF = "CIBIL_PDF"
    SMS = "SMS"
    EMAIL = "EMAIL"
    MANUAL = "MANUAL"


class UtilizationZoneEnum(str, Enum):
    GREEN_OPTIMAL = "GREEN_OPTIMAL"  # <= 30%
    AMBER_WARNING = "AMBER_WARNING"  # 30% - 50%
    RED_BREACH = "RED_BREACH"        # > 50%


# ==============================================================================
# 1. pii_vault SCHEMAS (ZERO AI / LLM ACCESS)
# ==============================================================================

class UserIdentityExt(BaseModel):
    """
    pii_vault.user_identity_ext
    Zero AI access. Contains AES-256-GCM encrypted PAN and DOB.
    """
    user_id: UUID
    pan_encrypted: bytes
    pan_hash: str = Field(min_length=64, max_length=64)
    dob_encrypted: bytes
    updated_at: datetime = Field(default_factory=utc_now)


class BureauConsentLedger(BaseModel):
    """
    pii_vault.bureau_consent_ledger
    DPDP Act versioned, purpose-specific revocable consent entry.
    """
    consent_id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    consent_purpose: ConsentPurposeEnum
    consent_text_version: str = Field(max_length=64)
    consent_granted: bool
    ip_address_masked: Optional[str] = Field(default=None, max_length=45)
    granted_at: datetime = Field(default_factory=utc_now)
    revoked_at: Optional[datetime] = None


class BureauRawArtifacts(BaseModel):
    """
    pii_vault.bureau_raw_artifacts
    Raw bureau encrypted payload with retention expiry.
    """
    artifact_id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    bureau_source: BureauSourceEnum
    raw_payload_encrypted: bytes
    fetched_at: datetime = Field(default_factory=utc_now)
    expires_at: datetime


# ==============================================================================
# 2. credit_catalog SCHEMAS (MASTER CARDS & INTEL)
# ==============================================================================

class CardCatalog(BaseModel):
    """
    credit_catalog.card_catalog
    Canonical card catalog for Tab 4B Spend & Earn intelligence.
    """
    card_catalog_id: str = Field(max_length=64)
    issuer_bank: str = Field(max_length=64)
    card_name: str = Field(max_length=128)
    network: CardNetworkEnum
    is_upi_enabled: bool = False
    is_lifetime_free: bool = False
    is_secured_fd_backed: bool = False
    is_invite_only: bool = False
    min_income_tier: IncomeTierEnum
    target_segments: List[str] = Field(default_factory=list)
    joining_fee_inr: Decimal = Field(default=Decimal("0.00"), ge=0)
    annual_fee_inr: Decimal = Field(default=Decimal("0.00"), ge=0)
    fee_waiver_spend_inr: Optional[Decimal] = Field(default=None, ge=0)
    relationship_waiver_rule: Optional[str] = None
    renewal_benefit_val_inr: Optional[Decimal] = Field(default=None, ge=0)
    reward_currency_type: RewardCurrencyTypeEnum
    category_earn_rules: Dict[str, Any] = Field(default_factory=dict)
    exclusions: Dict[str, Any] = Field(default_factory=dict)
    milestone_rules: List[Dict[str, Any]] = Field(default_factory=list)
    transfer_partners: List[Dict[str, Any]] = Field(default_factory=list)
    lounge_access_rules: Dict[str, Any] = Field(default_factory=dict)
    addon_card_benefits: Optional[str] = None
    is_active: bool = True
    last_verified_at: Optional[datetime] = None


class CardDevaluationEvent(BaseModel):
    """
    credit_catalog.card_devaluation_events
    Alerts on reward cuts, lounge gates, or exclusions.
    """
    event_id: UUID = Field(default_factory=uuid4)
    card_catalog_id: str = Field(max_length=64)
    effective_date: date
    severity: DevaluationSeverityEnum
    change_type: DevaluationChangeTypeEnum
    old_rule: str
    new_rule: str
    impact_summary: str
    is_active_alert: bool = True
    created_at: datetime = Field(default_factory=utc_now)


class NewCardLaunch(BaseModel):
    """
    credit_catalog.new_card_launches
    """
    launch_id: UUID = Field(default_factory=uuid4)
    card_catalog_id: str = Field(max_length=64)
    launch_date: date
    early_bird_perks: Optional[str] = None
    created_at: datetime = Field(default_factory=utc_now)


# ==============================================================================
# 3. credit_diagnostics SCHEMAS (PSEUDONYMOUS STORE — SAFE FOR AI & ANALYTICS)
# ==============================================================================

class UserCreditProfile(BaseModel):
    """
    credit_diagnostics.user_credit_profile
    Pseudonymized user credit diagnostic profile. Safe for AI recommendation engines.
    """
    anon_user_token: UUID
    monthly_income_tier: str = Field(max_length=32)
    banking_rel_tier: BankingRelTierEnum = BankingRelTierEnum.STANDARD
    credit_score: Optional[int] = Field(default=None, ge=300, le=900)
    score_source: Optional[ScoreSourceEnum] = None
    score_fetched_at: Optional[datetime] = None
    next_api_refresh_at: Optional[datetime] = None
    recent_hard_inquiries_6m: int = Field(default=0, ge=0)
    has_no_credit_cards: bool = False
    sanity_pledge_ack: bool = False
    sanity_pledge_ack_at: Optional[datetime] = None
    monthly_spend_profile: Dict[str, Any] = Field(default_factory=dict)
    updated_at: datetime = Field(default_factory=utc_now)


class UserCreditCard(BaseModel):
    """
    credit_diagnostics.user_credit_cards
    Active or historical user cards linked to pseudonymous profile.
    """
    user_card_id: UUID = Field(default_factory=uuid4)
    anon_user_token: UUID
    card_catalog_id: Optional[str] = Field(default=None, max_length=64)
    custom_card_label: Optional[str] = Field(default=None, max_length=128)
    ingestion_source: IngestionSourceEnum
    credit_limit_inr: Decimal = Field(gt=0)
    current_outstanding_inr: Decimal = Field(default=Decimal("0.00"), ge=0)
    billing_cycle_day: Optional[int] = Field(default=None, ge=1, le=31)
    opened_month_year: date
    actual_annual_fee_inr: Decimal = Field(default=Decimal("0.00"), ge=0)
    reward_points_balance: int = Field(default=0, ge=0)
    is_anchor_oldest: bool = False
    is_active: bool = True
    updated_at: datetime = Field(default_factory=utc_now)


class CreditHygieneSnapshot(BaseModel):
    """
    credit_diagnostics.credit_hygiene_snapshots
    Range partitioned monthly utilization snapshot.
    """
    snapshot_id: UUID = Field(default_factory=uuid4)
    anon_user_token: UUID
    snapshot_month: date
    monthly_income_tier: str = Field(max_length=32)
    total_limit_inr: Decimal = Field(gt=0)
    total_outstanding_inr: Decimal = Field(ge=0)
    utilization_pct: Decimal = Field(ge=0)
    utilization_zone: UtilizationZoneEnum
    active_card_count: int = Field(ge=0)
    created_at: datetime = Field(default_factory=utc_now)

    @field_validator("snapshot_month")
    @classmethod
    def validate_first_of_month(cls, v: date) -> date:
        if v.day != 1:
            return v.replace(day=1)
        return v
