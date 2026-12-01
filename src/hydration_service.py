"""
The Wealth Project - Cross-Module Hydration & Progressive Profile Service
Parent Legal Entity: J Qube Innovations Private Limited
Phase 3: Cross-Module Hydration (Profile, Tab 4B & Tab 4A)
"""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple, Union
from uuid import UUID, uuid4
from pydantic import AliasChoices, BaseModel, Field, field_validator

from src.cibil_parser import CibilParsedReport, ExtractedCreditCardTradeline, ExtractedLoanTradeline
from src.crypto import IdentityTokenManager, PanHasher, VaultCryptoEngine
from src.models import (
    BankingRelTierEnum,
    IncomeTierEnum,
    IngestionSourceEnum,
    ScoreSourceEnum,
    UserCreditCard,
    UserCreditProfile,
    UserIdentityExt,
    UtilizationZoneEnum,
    utc_now,
)
from src.pii_scrubber import PAN_PATTERN


# ==============================================================================
# PROGRESSIVE PROFILE MODELS
# ==============================================================================

class ProgressiveProfileInput(BaseModel):
    pan_number: Optional[str] = None
    date_of_birth: Optional[date] = None
    monthly_income_tier: Optional[IncomeTierEnum] = None

    @field_validator("pan_number")
    @classmethod
    def validate_pan(cls, v: Optional[str]) -> Optional[str]:
        if not v:
            return None
        norm = v.strip().upper()
        if not PAN_PATTERN.match(norm):
            raise ValueError(f"Invalid Indian PAN: '{v}'. Must match ^[A-Z]{{5}}[0-9]{{4}}[A-Z]{{1}}$.")
        return norm


class ManualScoreInput(BaseModel):
    credit_score: int = Field(ge=300, le=900, validation_alias=AliasChoices("credit_score", "score"))
    pan_number: Optional[str] = None
    date_of_birth: Optional[date] = None
    monthly_income_tier: Optional[IncomeTierEnum] = Field(default=IncomeTierEnum.TIER_3_50K_TO_1L)

    @field_validator("pan_number")
    @classmethod
    def validate_pan(cls, v: Optional[str]) -> Optional[str]:
        if not v:
            return None
        norm = v.strip().upper()
        if not PAN_PATTERN.match(norm):
            raise ValueError(f"Invalid Indian PAN: '{v}'. Must match ^[A-Z]{{5}}[0-9]{{4}}[A-Z]{{1}}$.")
        return norm


# ==============================================================================
# CROSS-MODULE HYDRATION RESPONSE PACKETS
# ==============================================================================

class ProfileScreenHydration(BaseModel):
    credit_score: int
    score_source: ScoreSourceEnum
    rating_band: str  # 'EXCELLENT' | 'GOOD' | 'FAIR' | 'POOR'
    score_fetched_at: datetime
    next_api_refresh_at: datetime
    recent_hard_inquiries_6m: int
    dob_display: Optional[str] = None  # DD-MM-YYYY format for UI display
    pan_masked: Optional[str] = None


class Tab4BCreditCardHydration(BaseModel):
    user_credit_profile: UserCreditProfile
    user_credit_cards: List[UserCreditCard]
    oldest_card_id: Optional[UUID] = None
    total_credit_limit_inr: Decimal
    total_outstanding_inr: Decimal
    utilization_pct: Decimal
    utilization_zone: UtilizationZoneEnum


class Tab4ALoanDissection(BaseModel):
    total_active_loans: int
    total_loan_outstanding_inr: Decimal
    total_monthly_emi_inr: Decimal
    home_loans: List[ExtractedLoanTradeline]
    personal_loans: List[ExtractedLoanTradeline]
    other_loans: List[ExtractedLoanTradeline]


class FullCrossModuleHydrationPacket(BaseModel):
    anon_user_token: UUID
    profile_screen: ProfileScreenHydration
    tab4b_credit_cards: Tab4BCreditCardHydration
    tab4a_loans: Tab4ALoanDissection
    is_guest_simulation: bool = False


# ==============================================================================
# CROSS-MODULE HYDRATION SERVICE
# ==============================================================================

class CrossModuleHydrationService:
    """
    Coordinates simultaneous hydration of:
    1. Profile Screen (Credit score, source, refresh window, rating band)
    2. Tab 4B Spend & Earn (Tradelines, anchor oldest card, utilization metrics)
    3. Tab 4A Loans (Home & personal loans, EMI dissection)
    """

    def __init__(
        self,
        token_manager: Optional[IdentityTokenManager] = None,
        crypto_engine: Optional[VaultCryptoEngine] = None,
        pan_hasher: Optional[PanHasher] = None
    ):
        self.token_manager = token_manager or IdentityTokenManager()
        self.crypto = crypto_engine or VaultCryptoEngine()
        self.hasher = pan_hasher or PanHasher()

    @staticmethod
    def compute_rating_band(score: int) -> str:
        if score >= 750:
            return "EXCELLENT"
        elif score >= 700:
            return "GOOD"
        elif score >= 650:
            return "FAIR"
        return "POOR"

    @staticmethod
    def compute_utilization_zone(utilization_pct: Decimal) -> UtilizationZoneEnum:
        if utilization_pct <= Decimal("30.00"):
            return UtilizationZoneEnum.GREEN_OPTIMAL
        elif utilization_pct <= Decimal("50.00"):
            return UtilizationZoneEnum.AMBER_WARNING
        return UtilizationZoneEnum.RED_BREACH

    def hydrate_from_cibil_report(
        self,
        user_id: Union[str, UUID],
        cibil_report: CibilParsedReport,
        income_tier: IncomeTierEnum = IncomeTierEnum.TIER_3_50K_TO_1L,
        is_guest: bool = False
    ) -> FullCrossModuleHydrationPacket:
        """
        Hydrates Profile Screen, Tab 4B, and Tab 4A from a parsed CIBIL report.
        """
        uid = UUID(str(user_id)) if not isinstance(user_id, UUID) else user_id
        anon_user_token = self.token_manager.generate_anon_token(uid)
        now = utc_now()
        next_refresh = now + timedelta(days=90)  # 90-day statutory bureau window

        # ---------------------------------------------------------------------
        # 1. PROFILE SCREEN HYDRATION
        # ---------------------------------------------------------------------
        dob_display = cibil_report.dob.strftime("%d-%m-%Y") if cibil_report.dob else None
        pan_masked = f"{cibil_report.pan[:2]}XXXXX{cibil_report.pan[-2:]}" if cibil_report.pan and len(cibil_report.pan) == 10 else None

        profile_hydration = ProfileScreenHydration(
            credit_score=cibil_report.credit_score,
            score_source=ScoreSourceEnum.CIBIL_PDF,
            rating_band=self.compute_rating_band(cibil_report.credit_score),
            score_fetched_at=now,
            next_api_refresh_at=next_refresh,
            recent_hard_inquiries_6m=cibil_report.recent_hard_inquiries_6m,
            dob_display=dob_display,
            pan_masked=pan_masked
        )

        # ---------------------------------------------------------------------
        # 2. TAB 4B: CREDIT CARDS HYDRATION
        # ---------------------------------------------------------------------
        user_cards: List[UserCreditCard] = []
        oldest_card_id: Optional[UUID] = None

        total_limit = Decimal("0.00")
        total_outstanding = Decimal("0.00")

        for card in cibil_report.credit_cards:
            total_limit += card.credit_limit_inr
            total_outstanding += card.current_outstanding_inr

            user_card = UserCreditCard(
                user_card_id=card.card_tradeline_id,
                anon_user_token=anon_user_token,
                card_catalog_id=None,
                custom_card_label=card.card_label,
                ingestion_source=IngestionSourceEnum.CIBIL_PDF,
                credit_limit_inr=card.credit_limit_inr,
                current_outstanding_inr=card.current_outstanding_inr,
                billing_cycle_day=15,  # Estimated default or parsed
                opened_month_year=card.opened_month_year,
                actual_annual_fee_inr=Decimal("0.00"),
                reward_points_balance=0,
                is_anchor_oldest=card.is_anchor_oldest,
                is_active=card.is_active,
                updated_at=now
            )
            if card.is_anchor_oldest:
                oldest_card_id = user_card.user_card_id
            user_cards.append(user_card)

        # If no cards in report
        has_no_cards = len(user_cards) == 0
        if total_limit > 0:
            utilization_pct = round((total_outstanding / total_limit) * Decimal("100.00"), 2)
        else:
            utilization_pct = Decimal("0.00")

        utilization_zone = self.compute_utilization_zone(utilization_pct)

        user_credit_profile = UserCreditProfile(
            anon_user_token=anon_user_token,
            monthly_income_tier=income_tier.value,
            banking_rel_tier=BankingRelTierEnum.STANDARD,
            credit_score=cibil_report.credit_score,
            score_source=ScoreSourceEnum.CIBIL_PDF,
            score_fetched_at=now,
            next_api_refresh_at=next_refresh,
            recent_hard_inquiries_6m=cibil_report.recent_hard_inquiries_6m,
            has_no_credit_cards=has_no_cards,
            sanity_pledge_ack=True,
            sanity_pledge_ack_at=now,
            monthly_spend_profile={},
            updated_at=now
        )

        tab4b_hydration = Tab4BCreditCardHydration(
            user_credit_profile=user_credit_profile,
            user_credit_cards=user_cards,
            oldest_card_id=oldest_card_id,
            total_credit_limit_inr=total_limit,
            total_outstanding_inr=total_outstanding,
            utilization_pct=utilization_pct,
            utilization_zone=utilization_zone
        )

        # ---------------------------------------------------------------------
        # 3. TAB 4A: LOANS & EMI DISSECTION HYDRATION
        # ---------------------------------------------------------------------
        home_loans = [l for l in cibil_report.loans if l.loan_type == "HOME_LOAN"]
        personal_loans = [l for l in cibil_report.loans if l.loan_type == "PERSONAL_LOAN"]
        other_loans = [l for l in cibil_report.loans if l.loan_type not in ("HOME_LOAN", "PERSONAL_LOAN")]

        total_loan_outstanding = sum((l.current_balance_inr for l in cibil_report.loans), Decimal("0.00"))
        total_monthly_emi = sum((l.monthly_emi_inr for l in cibil_report.loans), Decimal("0.00"))

        tab4a_hydration = Tab4ALoanDissection(
            total_active_loans=len(cibil_report.loans),
            total_loan_outstanding_inr=total_loan_outstanding,
            total_monthly_emi_inr=total_monthly_emi,
            home_loans=home_loans,
            personal_loans=personal_loans,
            other_loans=other_loans
        )

        return FullCrossModuleHydrationPacket(
            anon_user_token=anon_user_token,
            profile_screen=profile_hydration,
            tab4b_credit_cards=tab4b_hydration,
            tab4a_loans=tab4a_hydration,
            is_guest_simulation=is_guest
        )

    def hydrate_manual_score(
        self,
        user_id: Union[str, UUID],
        manual_input: ManualScoreInput,
        is_guest: bool = False
    ) -> FullCrossModuleHydrationPacket:
        """
        Hydrates surfaces from a manual self-declared credit score.
        Tags score_source as 'UNVERIFIED_SELF_DECLARED'.
        Enforces zero persistent writes when is_guest is True.
        """
        uid = UUID(str(user_id)) if not isinstance(user_id, UUID) else user_id
        anon_user_token = self.token_manager.generate_anon_token(uid)
        now = utc_now()

        dob_display = manual_input.date_of_birth.strftime("%d-%m-%Y") if manual_input.date_of_birth else None
        pan_masked = f"{manual_input.pan_number[:2]}XXXXX{manual_input.pan_number[-2:]}" if manual_input.pan_number else None

        profile_hydration = ProfileScreenHydration(
            credit_score=manual_input.credit_score,
            score_source=ScoreSourceEnum.UNVERIFIED_SELF_DECLARED,
            rating_band=self.compute_rating_band(manual_input.credit_score),
            score_fetched_at=now,
            next_api_refresh_at=now + timedelta(days=30),  # 30 days for manual re-check
            recent_hard_inquiries_6m=0,
            dob_display=dob_display,
            pan_masked=pan_masked
        )

        user_credit_profile = UserCreditProfile(
            anon_user_token=anon_user_token,
            monthly_income_tier=manual_input.monthly_income_tier.value if manual_input.monthly_income_tier else IncomeTierEnum.TIER_3_50K_TO_1L.value,
            banking_rel_tier=BankingRelTierEnum.STANDARD,
            credit_score=manual_input.credit_score,
            score_source=ScoreSourceEnum.UNVERIFIED_SELF_DECLARED,
            score_fetched_at=now,
            next_api_refresh_at=now + timedelta(days=30),
            recent_hard_inquiries_6m=0,
            has_no_credit_cards=True,
            sanity_pledge_ack=False,
            sanity_pledge_ack_at=None,
            monthly_spend_profile={},
            updated_at=now
        )

        tab4b_hydration = Tab4BCreditCardHydration(
            user_credit_profile=user_credit_profile,
            user_credit_cards=[],
            oldest_card_id=None,
            total_credit_limit_inr=Decimal("0.00"),
            total_outstanding_inr=Decimal("0.00"),
            utilization_pct=Decimal("0.00"),
            utilization_zone=UtilizationZoneEnum.GREEN_OPTIMAL
        )

        tab4a_hydration = Tab4ALoanDissection(
            total_active_loans=0,
            total_loan_outstanding_inr=Decimal("0.00"),
            total_monthly_emi_inr=Decimal("0.00"),
            home_loans=[],
            personal_loans=[],
            other_loans=[]
        )

        return FullCrossModuleHydrationPacket(
            anon_user_token=anon_user_token,
            profile_screen=profile_hydration,
            tab4b_credit_cards=tab4b_hydration,
            tab4a_loans=tab4a_hydration,
            is_guest_simulation=is_guest
        )
