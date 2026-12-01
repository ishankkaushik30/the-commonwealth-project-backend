"""
Unit tests for Domain Models, PostgreSQL Constraints, and Sovereignty Validation.
Phase 1: Foundation, Indian Data Sovereignty & Models
Parent Legal Entity: J Qube Innovations Private Limited
"""

import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
import pytest
from pydantic import ValidationError

from src.config import IndianDataSovereigntyZones, CloudProvider, SecurityBaselineConfig
from src.models import (
    CardCatalog,
    CardNetworkEnum,
    IncomeTierEnum,
    RewardCurrencyTypeEnum,
    UserCreditProfile,
    BankingRelTierEnum,
    ScoreSourceEnum,
    UserCreditCard,
    IngestionSourceEnum,
    CreditHygieneSnapshot,
    UtilizationZoneEnum,
    BureauConsentLedger,
    ConsentPurposeEnum,
    utc_now,
)


def test_indian_data_sovereignty_region_validation():
    # Valid Indian regions
    assert IndianDataSovereigntyZones.validate_region(CloudProvider.AWS, "ap-south-1") is True
    assert IndianDataSovereigntyZones.validate_region(CloudProvider.AWS, "ap-south-2") is True
    assert IndianDataSovereigntyZones.validate_region(CloudProvider.AZURE, "centralindia") is True
    assert IndianDataSovereigntyZones.validate_region(CloudProvider.AZURE, "southindia") is True
    
    # Foreign / non-sovereign regions must fail
    assert IndianDataSovereigntyZones.validate_region(CloudProvider.AWS, "us-east-1") is False
    assert IndianDataSovereigntyZones.validate_region(CloudProvider.AWS, "eu-west-1") is False
    assert IndianDataSovereigntyZones.validate_region(CloudProvider.AZURE, "eastus") is False
    
    # Instantiating SecurityBaselineConfig with foreign region must raise ValueError
    with pytest.raises(ValueError, match="Sovereignty Violation"):
        SecurityBaselineConfig(
            target_cloud_provider=CloudProvider.AWS,
            target_cloud_region="us-east-1"
        )


def test_card_catalog_model_valid():
    card = CardCatalog(
        card_catalog_id="HDFC_INFINIA_METAL",
        issuer_bank="HDFC Bank",
        card_name="Infinia Metal Edition",
        network=CardNetworkEnum.VISA,
        is_upi_enabled=False,
        is_lifetime_free=False,
        is_secured_fd_backed=False,
        is_invite_only=True,
        min_income_tier=IncomeTierEnum.TIER_5_3L_PLUS,
        target_segments=["SUPER_PREMIUM", "LUXURY_TRAVEL"],
        joining_fee_inr=Decimal("12500.00"),
        annual_fee_inr=Decimal("12500.00"),
        fee_waiver_spend_inr=Decimal("1000000.00"),
        relationship_waiver_rule="Complimentary for Private Banking Imperia with AUM > 50L",
        renewal_benefit_val_inr=Decimal("12500.00"),
        reward_currency_type=RewardCurrencyTypeEnum.REWARD_POINTS,
        category_earn_rules={"smartbuy_flights": 16.6, "smartbuy_hotels": 33.3, "base": 3.33},
        exclusions={"fuel": True, "wallet_load": True, "rent": True},
        milestone_rules=[{"spend_inr": 1000000, "benefit": "Annual fee waived"}],
        transfer_partners=[{"partner": "Krisflyer", "ratio": "1:1"}],
        lounge_access_rules={"domestic": "UNLIMITED", "international": "UNLIMITED_PRIORITY_PASS"},
        addon_card_benefits="Free addon cards with lounge access",
        is_active=True
    )
    assert card.card_catalog_id == "HDFC_INFINIA_METAL"
    assert card.joining_fee_inr == Decimal("12500.00")
    assert card.min_income_tier == IncomeTierEnum.TIER_5_3L_PLUS


def test_user_credit_profile_validation():
    anon_token = uuid.uuid4()
    
    # Valid credit score within 300..900
    profile = UserCreditProfile(
        anon_user_token=anon_token,
        monthly_income_tier="TIER_4_1L_TO_3L",
        banking_rel_tier=BankingRelTierEnum.BURGUNDY,
        credit_score=785,
        score_source=ScoreSourceEnum.CIBIL_PDF,
        score_fetched_at=utc_now(),
        recent_hard_inquiries_6m=1,
        has_no_credit_cards=False,
        sanity_pledge_ack=True,
        sanity_pledge_ack_at=utc_now(),
        monthly_spend_profile={"dining": 15000, "groceries": 20000}
    )
    assert profile.credit_score == 785
    assert profile.banking_rel_tier == BankingRelTierEnum.BURGUNDY
    
    # Invalid credit score (< 300 or > 900)
    with pytest.raises(ValidationError):
        UserCreditProfile(
            anon_user_token=anon_token,
            monthly_income_tier="TIER_1_UP_TO_20K",
            credit_score=250  # Must be >= 300
        )

    with pytest.raises(ValidationError):
        UserCreditProfile(
            anon_user_token=anon_token,
            monthly_income_tier="TIER_1_UP_TO_20K",
            credit_score=950  # Must be <= 900
        )


def test_user_credit_card_constraints():
    anon_token = uuid.uuid4()
    
    card = UserCreditCard(
        user_card_id=uuid.uuid4(),
        anon_user_token=anon_token,
        card_catalog_id="HDFC_TATA_NEU_INFINITY",
        custom_card_label="Primary UPI RuPay Card",
        ingestion_source=IngestionSourceEnum.BUREAU_TRADELINE,
        credit_limit_inr=Decimal("250000.00"),
        current_outstanding_inr=Decimal("12500.00"),
        billing_cycle_day=15,
        opened_month_year=date(2023, 6, 1),
        actual_annual_fee_inr=Decimal("1499.00"),
        reward_points_balance=3500,
        is_anchor_oldest=False,
        is_active=True
    )
    assert card.credit_limit_inr == Decimal("250000.00")
    assert card.billing_cycle_day == 15
    
    # Non-positive credit limit must fail
    with pytest.raises(ValidationError):
        UserCreditCard(
            anon_user_token=anon_token,
            ingestion_source=IngestionSourceEnum.MANUAL,
            credit_limit_inr=Decimal("0.00"),  # Must be > 0
            opened_month_year=date(2023, 1, 1)
        )


def test_credit_hygiene_snapshot_and_zones():
    anon_token = uuid.uuid4()
    
    snapshot = CreditHygieneSnapshot(
        snapshot_id=uuid.uuid4(),
        anon_user_token=anon_token,
        snapshot_month=date(2026, 11, 15),  # Validator should truncate to 2026-11-01
        monthly_income_tier="TIER_3_50K_TO_1L",
        total_limit_inr=Decimal("500000.00"),
        total_outstanding_inr=Decimal("75000.00"),
        utilization_pct=Decimal("15.00"),
        utilization_zone=UtilizationZoneEnum.GREEN_OPTIMAL,
        active_card_count=3
    )
    assert snapshot.snapshot_month == date(2026, 11, 1)
    assert snapshot.utilization_zone == UtilizationZoneEnum.GREEN_OPTIMAL
