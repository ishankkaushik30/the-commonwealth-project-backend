"""
The Wealth Project - Canonical Card Catalog & Search Store
Parent Legal Entity: J Qube Innovations Private Limited
Phase 5: Tab 4B Catalog Grounding & Redis Caching
"""

from datetime import date
from decimal import Decimal
from typing import Any, Dict, List, Optional, Union
from src.models import (
    CardCatalog,
    CardDevaluationEvent,
    CardNetworkEnum,
    DevaluationChangeTypeEnum,
    DevaluationSeverityEnum,
    IncomeTierEnum,
    RewardCurrencyTypeEnum,
)
from src.redis_cache import CreditIntelligenceCacheManager, RedisKeyHelper

# ==============================================================================
# CANONICAL CARD CATALOG SEED DATA
# Grounded in Indian credit card market & LLD specifications
# ==============================================================================

CANONICAL_CARD_CATALOG: Dict[str, CardCatalog] = {

    "HDFC_TATA_NEU_INFINITY": CardCatalog(
        card_catalog_id="HDFC_TATA_NEU_INFINITY",
        issuer_bank="HDFC Bank",
        card_name="Tata Neu Infinity HDFC Bank Credit Card",
        network=CardNetworkEnum.RUPAY,
        is_upi_enabled=True,
        is_lifetime_free=False,
        is_secured_fd_backed=False,
        is_invite_only=False,
        min_income_tier=IncomeTierEnum.TIER_3_50K_TO_1L,
        target_segments=["UPI", "Tata Ecosystem", "Groceries", "Shopping"],
        joining_fee_inr=Decimal("1499.00"),
        annual_fee_inr=Decimal("1499.00"),
        fee_waiver_spend_inr=Decimal("300000.00"),
        relationship_waiver_rule="SALARY_ACCOUNT_WAIVER",
        renewal_benefit_val_inr=Decimal("1499.00"),
        reward_currency_type=RewardCurrencyTypeEnum.REWARD_POINTS,
        category_earn_rules={"upispend": 0.015, "groceries_supermarket": 0.05, "online_shopping": 0.05, "base": 0.015},
        exclusions={"rent": True, "wallet": True},
        milestone_rules=[{"annual_spend": 300000, "bonus_inr": 1499}],
        transfer_partners=[],
        lounge_access_rules={"domestic": 8, "international": 4},
        addon_card_benefits="Free addon card",
        is_active=True
    ),
    "ICICI_AMAZON_PAY": CardCatalog(
        card_catalog_id="ICICI_AMAZON_PAY",
        issuer_bank="ICICI Bank",
        card_name="Amazon Pay ICICI Bank Credit Card",
        network=CardNetworkEnum.VISA,
        is_upi_enabled=False,
        is_lifetime_free=True,
        is_secured_fd_backed=False,
        is_invite_only=False,
        min_income_tier=IncomeTierEnum.TIER_2_20K_TO_50K,
        target_segments=["Shopping", "Amazon Prime", "Utility Bills"],
        joining_fee_inr=Decimal("0.00"),
        annual_fee_inr=Decimal("0.00"),
        fee_waiver_spend_inr=None,
        relationship_waiver_rule=None,
        renewal_benefit_val_inr=Decimal("0.00"),
        reward_currency_type=RewardCurrencyTypeEnum.DIRECT_CASHBACK,
        category_earn_rules={"online_shopping": 0.05, "utility_bills": 0.02, "dining_entertainment": 0.01, "base": 0.01},
        exclusions={"rent": True, "fuel": True},
        milestone_rules=[],
        transfer_partners=[],
        lounge_access_rules={"domestic": 0, "international": 0},
        addon_card_benefits="Free addon card",
        is_active=True
    ),
    "AXIS_AIRTEL": CardCatalog(
        card_catalog_id="AXIS_AIRTEL",
        issuer_bank="Axis Bank",
        card_name="Airtel Axis Bank Credit Card",
        network=CardNetworkEnum.MASTERCARD,
        is_upi_enabled=False,
        is_lifetime_free=False,
        is_secured_fd_backed=False,
        is_invite_only=False,
        min_income_tier=IncomeTierEnum.TIER_2_20K_TO_50K,
        target_segments=["Telecom", "Utility Bills", "Food Delivery"],
        joining_fee_inr=Decimal("500.00"),
        annual_fee_inr=Decimal("500.00"),
        fee_waiver_spend_inr=Decimal("200000.00"),
        relationship_waiver_rule=None,
        renewal_benefit_val_inr=Decimal("500.00"),
        reward_currency_type=RewardCurrencyTypeEnum.DIRECT_CASHBACK,
        category_earn_rules={"utility_bills": 0.25, "dining_entertainment": 0.10, "groceries_supermarket": 0.10, "base": 0.01},
        exclusions={"rent": True, "wallet": True, "fuel": True},
        milestone_rules=[],
        transfer_partners=[],
        lounge_access_rules={"domestic": 4, "international": 0},
        addon_card_benefits=None,
        is_active=True
    ),
    "HDFC_MILLENNIA": CardCatalog(
        card_catalog_id="HDFC_MILLENNIA",
        issuer_bank="HDFC Bank",
        card_name="HDFC Bank Millennia Credit Card",
        network=CardNetworkEnum.VISA,
        is_upi_enabled=False,
        is_lifetime_free=False,
        is_secured_fd_backed=False,
        is_invite_only=False,
        min_income_tier=IncomeTierEnum.TIER_3_50K_TO_1L,
        target_segments=["Cashback", "E-Commerce", "Dining"],
        joining_fee_inr=Decimal("1000.00"),
        annual_fee_inr=Decimal("1000.00"),
        fee_waiver_spend_inr=Decimal("100000.00"),
        relationship_waiver_rule="SALARY_ACCOUNT_WAIVER",
        renewal_benefit_val_inr=Decimal("1000.00"),
        reward_currency_type=RewardCurrencyTypeEnum.DIRECT_CASHBACK,
        category_earn_rules={"online_shopping": 0.05, "dining_entertainment": 0.05, "base": 0.01},
        exclusions={"fuel": True, "rent": True, "government": True},
        milestone_rules=[{"quarterly_spend": 100000, "voucher_inr": 1000}],
        transfer_partners=[],
        lounge_access_rules={"domestic": 4, "international": 0},
        addon_card_benefits="Free addon card",
        is_active=True
    ),
    "HDFC_REGALIA_GOLD": CardCatalog(
        card_catalog_id="HDFC_REGALIA_GOLD",
        issuer_bank="HDFC Bank",
        card_name="HDFC Bank Regalia Gold Credit Card",
        network=CardNetworkEnum.VISA,
        is_upi_enabled=False,
        is_lifetime_free=False,
        is_secured_fd_backed=False,
        is_invite_only=False,
        min_income_tier=IncomeTierEnum.TIER_3_50K_TO_1L,
        target_segments=["Travel", "Lifestyle", "Lounge Access"],
        joining_fee_inr=Decimal("2500.00"),
        annual_fee_inr=Decimal("2500.00"),
        fee_waiver_spend_inr=Decimal("400000.00"),
        relationship_waiver_rule="PREMIER_BANKING_WAIVER",
        renewal_benefit_val_inr=Decimal("2500.00"),
        reward_currency_type=RewardCurrencyTypeEnum.REWARD_POINTS,
        category_earn_rules={"flights_hotels": 0.066, "dining_entertainment": 0.033, "base": 0.013},
        exclusions={"rent": True, "fuel": True, "utility": False},
        milestone_rules=[{"annual_spend": 500000, "bonus_points": 5000}],
        transfer_partners=[{"partner": "Club Vistara", "ratio": "1:1"}, {"partner": "InterMiles", "ratio": "1:1"}],
        lounge_access_rules={"domestic": 12, "international": 6},
        addon_card_benefits="Free addon card with lounge",
        is_active=True
    ),
    "AXIS_ATLAS": CardCatalog(
        card_catalog_id="AXIS_ATLAS",
        issuer_bank="Axis Bank",
        card_name="Axis Bank Atlas Credit Card",
        network=CardNetworkEnum.VISA,
        is_upi_enabled=False,
        is_lifetime_free=False,
        is_secured_fd_backed=False,
        is_invite_only=False,
        min_income_tier=IncomeTierEnum.TIER_4_1L_TO_3L,
        target_segments=["Aviation Miles", "Hotel Stays", "Luxury Travel"],
        joining_fee_inr=Decimal("5000.00"),
        annual_fee_inr=Decimal("5000.00"),
        fee_waiver_spend_inr=None,
        relationship_waiver_rule="BURGUNDY_WAIVER",
        renewal_benefit_val_inr=Decimal("5000.00"),
        reward_currency_type=RewardCurrencyTypeEnum.MILES,
        category_earn_rules={"flights_hotels": 0.10, "international_forex": 0.04, "base": 0.02},
        exclusions={"fuel": True, "rent": True, "wallet": True},
        milestone_rules=[{"tier_spend": 750000, "bonus_miles": 5000}],
        transfer_partners=[{"partner": "Accor ALL", "ratio": "1:2"}, {"partner": "Singapore Airlines", "ratio": "1:2"}, {"partner": "ITC Hotels", "ratio": "1:2"}],
        lounge_access_rules={"domestic": 18, "international": 12},
        addon_card_benefits="Free addon card",
        is_active=True
    ),
    "HDFC_INFINIA_METAL": CardCatalog(
        card_catalog_id="HDFC_INFINIA_METAL",
        issuer_bank="HDFC Bank",
        card_name="HDFC Bank Infinia Metal Edition Credit Card",
        network=CardNetworkEnum.VISA,
        is_upi_enabled=False,
        is_lifetime_free=False,
        is_secured_fd_backed=False,
        is_invite_only=True,
        min_income_tier=IncomeTierEnum.TIER_5_3L_PLUS,
        target_segments=["Ultra High Net Worth", "Luxury Travel", "Concierge"],
        joining_fee_inr=Decimal("12500.00"),
        annual_fee_inr=Decimal("12500.00"),
        fee_waiver_spend_inr=Decimal("1000000.00"),
        relationship_waiver_rule="PRIVATE_BANKING_WAIVER",
        renewal_benefit_val_inr=Decimal("12500.00"),
        reward_currency_type=RewardCurrencyTypeEnum.REWARD_POINTS,
        category_earn_rules={"flights_hotels": 0.165, "dining_entertainment": 0.099, "international_forex": 0.033, "base": 0.033},
        exclusions={"fuel": True, "rent": True, "government": True},
        milestone_rules=[],
        transfer_partners=[{"partner": "SmartBuy Flight Booking", "ratio": "1:1"}, {"partner": "Apple Store SmartBuy", "ratio": "1:1"}],
        lounge_access_rules={"domestic": 999, "international": 999},
        addon_card_benefits="Unlimited free addon cards with priority pass",
        is_active=True
    ),
    "AXIS_MAGNUS": CardCatalog(
        card_catalog_id="AXIS_MAGNUS",
        issuer_bank="Axis Bank",
        card_name="Axis Bank Magnus Credit Card",
        network=CardNetworkEnum.MASTERCARD,
        is_upi_enabled=False,
        is_lifetime_free=False,
        is_secured_fd_backed=False,
        is_invite_only=False,
        min_income_tier=IncomeTierEnum.TIER_5_3L_PLUS,
        target_segments=["Premium Dining", "Airport Concierge", "International Travel"],
        joining_fee_inr=Decimal("12500.00"),
        annual_fee_inr=Decimal("12500.00"),
        fee_waiver_spend_inr=Decimal("2500000.00"),
        relationship_waiver_rule="BURGUNDY_PRIVATE_WAIVER",
        renewal_benefit_val_inr=Decimal("12500.00"),
        reward_currency_type=RewardCurrencyTypeEnum.REWARD_POINTS,
        category_earn_rules={"travel_edge": 0.12, "dining_entertainment": 0.06, "base": 0.024},
        exclusions={"fuel": True, "rent": True, "government": True},
        milestone_rules=[],
        transfer_partners=[{"partner": "ITC Hotels", "ratio": "5:2"}, {"partner": "Accor Live Limitless", "ratio": "5:2"}],
        lounge_access_rules={"domestic": 999, "international": 999},
        addon_card_benefits="Free addon card",
        is_active=True
    ),
    "IDFC_FIRST_WOW": CardCatalog(
        card_catalog_id="IDFC_FIRST_WOW",
        issuer_bank="IDFC FIRST Bank",
        card_name="IDFC FIRST WOW Credit Card (Secured FD-Backed)",
        network=CardNetworkEnum.VISA,
        is_upi_enabled=False,
        is_lifetime_free=True,
        is_secured_fd_backed=True,
        is_invite_only=False,
        min_income_tier=IncomeTierEnum.TIER_1_UP_TO_20K,
        target_segments=["Credit Builder", "Students", "New to Credit"],
        joining_fee_inr=Decimal("0.00"),
        annual_fee_inr=Decimal("0.00"),
        fee_waiver_spend_inr=None,
        relationship_waiver_rule=None,
        renewal_benefit_val_inr=Decimal("0.00"),
        reward_currency_type=RewardCurrencyTypeEnum.REWARD_POINTS,
        category_earn_rules={"online_shopping": 0.02, "base": 0.01},
        exclusions={"fuel": True},
        milestone_rules=[],
        transfer_partners=[],
        lounge_access_rules={"domestic": 0, "international": 0},
        addon_card_benefits=None,
        is_active=True
    ),
    "SBI_CASHBACK": CardCatalog(
        card_catalog_id="SBI_CASHBACK",
        issuer_bank="SBI Card",
        card_name="Cashback SBI Credit Card",
        network=CardNetworkEnum.VISA,
        is_upi_enabled=False,
        is_lifetime_free=False,
        is_secured_fd_backed=False,
        is_invite_only=False,
        min_income_tier=IncomeTierEnum.TIER_2_20K_TO_50K,
        target_segments=["Online Shopping", "E-Commerce", "Cashback"],
        joining_fee_inr=Decimal("999.00"),
        annual_fee_inr=Decimal("999.00"),
        fee_waiver_spend_inr=Decimal("200000.00"),
        relationship_waiver_rule=None,
        renewal_benefit_val_inr=Decimal("0.00"),
        reward_currency_type=RewardCurrencyTypeEnum.DIRECT_CASHBACK,
        category_earn_rules={"online_shopping": 0.05, "base": 0.01},
        exclusions={"fuel": True, "rent": True, "utility": True, "government": True, "wallet": True},
        milestone_rules=[],
        transfer_partners=[],
        lounge_access_rules={"domestic": 0, "international": 0},
        addon_card_benefits="Free addon card",
        is_active=True
    ),
    "HDFC_SWIGGY": CardCatalog(
        card_catalog_id="HDFC_SWIGGY",
        issuer_bank="HDFC Bank",
        card_name="Swiggy HDFC Bank Credit Card",
        network=CardNetworkEnum.MASTERCARD,
        is_upi_enabled=False,
        is_lifetime_free=False,
        is_secured_fd_backed=False,
        is_invite_only=False,
        min_income_tier=IncomeTierEnum.TIER_2_20K_TO_50K,
        target_segments=["Dining", "Food Delivery", "Groceries", "Online Shopping"],
        joining_fee_inr=Decimal("500.00"),
        annual_fee_inr=Decimal("500.00"),
        fee_waiver_spend_inr=Decimal("200000.00"),
        relationship_waiver_rule=None,
        renewal_benefit_val_inr=Decimal("0.00"),
        reward_currency_type=RewardCurrencyTypeEnum.DIRECT_CASHBACK,
        category_earn_rules={"dining_entertainment": 0.10, "groceries_supermarket": 0.10, "online_shopping": 0.05, "base": 0.01},
        exclusions={"fuel": True, "rent": True, "government": True, "wallet": True},
        milestone_rules=[],
        transfer_partners=[],
        lounge_access_rules={"domestic": 0, "international": 0},
        addon_card_benefits=None,
        is_active=True
    ),
    "AXIS_ACE": CardCatalog(
        card_catalog_id="AXIS_ACE",
        issuer_bank="Axis Bank",
        card_name="Axis Bank ACE Credit Card",
        network=CardNetworkEnum.VISA,
        is_upi_enabled=False,
        is_lifetime_free=False,
        is_secured_fd_backed=False,
        is_invite_only=False,
        min_income_tier=IncomeTierEnum.TIER_2_20K_TO_50K,
        target_segments=["Utilities", "Offline Cashback", "Dining"],
        joining_fee_inr=Decimal("499.00"),
        annual_fee_inr=Decimal("499.00"),
        fee_waiver_spend_inr=Decimal("200000.00"),
        relationship_waiver_rule=None,
        renewal_benefit_val_inr=Decimal("0.00"),
        reward_currency_type=RewardCurrencyTypeEnum.DIRECT_CASHBACK,
        category_earn_rules={"utility_bills": 0.05, "dining_entertainment": 0.04, "base": 0.015},
        exclusions={"fuel": True, "rent": True, "government": True, "wallet": True},
        milestone_rules=[],
        transfer_partners=[],
        lounge_access_rules={"domestic": 4, "international": 0},
        addon_card_benefits=None,
        is_active=True
    ),
    "HSBC_LIVE_PLUS": CardCatalog(
        card_catalog_id="HSBC_LIVE_PLUS",
        issuer_bank="HSBC India",
        card_name="HSBC Live+ Credit Card",
        network=CardNetworkEnum.VISA,
        is_upi_enabled=False,
        is_lifetime_free=False,
        is_secured_fd_backed=False,
        is_invite_only=False,
        min_income_tier=IncomeTierEnum.TIER_2_20K_TO_50K,
        target_segments=["Groceries", "Dining", "Food Delivery", "Offline"],
        joining_fee_inr=Decimal("999.00"),
        annual_fee_inr=Decimal("999.00"),
        fee_waiver_spend_inr=Decimal("200000.00"),
        relationship_waiver_rule=None,
        renewal_benefit_val_inr=Decimal("0.00"),
        reward_currency_type=RewardCurrencyTypeEnum.DIRECT_CASHBACK,
        category_earn_rules={"groceries_supermarket": 0.10, "dining_entertainment": 0.10, "base": 0.015},
        exclusions={"fuel": True, "rent": True, "government": True, "wallet": True},
        milestone_rules=[],
        transfer_partners=[],
        lounge_access_rules={"domestic": 4, "international": 0},
        addon_card_benefits="Free addon card",
        is_active=True
    ),
    "SCAPIA_FEDERAL": CardCatalog(
        card_catalog_id="SCAPIA_FEDERAL",
        issuer_bank="Federal Bank",
        card_name="Scapia Federal Bank Credit Card",
        network=CardNetworkEnum.VISA,
        is_upi_enabled=False,
        is_lifetime_free=True,
        is_secured_fd_backed=False,
        is_invite_only=False,
        min_income_tier=IncomeTierEnum.TIER_2_20K_TO_50K,
        target_segments=["Zero Forex", "Travel", "LTF", "Lounges"],
        joining_fee_inr=Decimal("0.00"),
        annual_fee_inr=Decimal("0.00"),
        fee_waiver_spend_inr=None,
        relationship_waiver_rule=None,
        renewal_benefit_val_inr=Decimal("0.00"),
        reward_currency_type=RewardCurrencyTypeEnum.REWARD_POINTS,
        category_earn_rules={"flights_hotels": 0.04, "international_forex": 0.035, "base": 0.02},
        exclusions={"fuel": True, "rent": True, "government": True},
        milestone_rules=[],
        transfer_partners=[],
        lounge_access_rules={"domestic": 12, "international": 0},
        addon_card_benefits=None,
        is_active=True
    ),
    "AU_IXIGO_RUPAY": CardCatalog(
        card_catalog_id="AU_IXIGO_RUPAY",
        issuer_bank="AU Small Finance Bank",
        card_name="AU ixigo RuPay Travel Credit Card",
        network=CardNetworkEnum.RUPAY,
        is_upi_enabled=True,
        is_lifetime_free=True,
        is_secured_fd_backed=False,
        is_invite_only=False,
        min_income_tier=IncomeTierEnum.TIER_2_20K_TO_50K,
        target_segments=["RuPay UPI", "Zero Forex", "Trains & Flights", "LTF"],
        joining_fee_inr=Decimal("0.00"),
        annual_fee_inr=Decimal("0.00"),
        fee_waiver_spend_inr=None,
        relationship_waiver_rule=None,
        renewal_benefit_val_inr=Decimal("0.00"),
        reward_currency_type=RewardCurrencyTypeEnum.REWARD_POINTS,
        category_earn_rules={"upispend": 0.015, "international_forex": 0.035, "flights_hotels": 0.025, "base": 0.0125},
        exclusions={"fuel": True, "rent": True},
        milestone_rules=[],
        transfer_partners=[],
        lounge_access_rules={"domestic": 8, "international": 1},
        addon_card_benefits=None,
        is_active=True
    ),
    "HSBC_TRAVEL_ONE": CardCatalog(
        card_catalog_id="HSBC_TRAVEL_ONE",
        issuer_bank="HSBC India",
        card_name="HSBC TravelOne Credit Card",
        network=CardNetworkEnum.MASTERCARD,
        is_upi_enabled=False,
        is_lifetime_free=False,
        is_secured_fd_backed=False,
        is_invite_only=False,
        min_income_tier=IncomeTierEnum.TIER_3_50K_TO_1L,
        target_segments=["Travel", "Airline Miles", "Hotel Transfers"],
        joining_fee_inr=Decimal("4999.00"),
        annual_fee_inr=Decimal("4999.00"),
        fee_waiver_spend_inr=Decimal("800000.00"),
        relationship_waiver_rule=None,
        renewal_benefit_val_inr=Decimal("3000.00"),
        reward_currency_type=RewardCurrencyTypeEnum.MILES,
        category_earn_rules={"flights_hotels": 0.08, "international_forex": 0.04, "base": 0.02},
        exclusions={"fuel": True, "rent": True, "government": True},
        milestone_rules=[{"annual_spend": 1200000, "bonus_points": 10000}],
        transfer_partners=[{"partner": "Accor ALL", "ratio": "1:1"}, {"partner": "Air India", "ratio": "1:1"}],
        lounge_access_rules={"domestic": 6, "international": 4},
        addon_card_benefits="Free addon card",
        is_active=True
    ),
    "AMEX_PLAT_TRAVEL": CardCatalog(
        card_catalog_id="AMEX_PLAT_TRAVEL",
        issuer_bank="American Express",
        card_name="American Express Platinum Travel Credit Card",
        network=CardNetworkEnum.AMEX,
        is_upi_enabled=False,
        is_lifetime_free=False,
        is_secured_fd_backed=False,
        is_invite_only=False,
        min_income_tier=IncomeTierEnum.TIER_3_50K_TO_1L,
        target_segments=["Milestones", "Marriott Bonvoy", "Taj Vouchers"],
        joining_fee_inr=Decimal("5000.00"),
        annual_fee_inr=Decimal("5000.00"),
        fee_waiver_spend_inr=None,
        relationship_waiver_rule=None,
        renewal_benefit_val_inr=Decimal("10000.00"),
        reward_currency_type=RewardCurrencyTypeEnum.REWARD_POINTS,
        category_earn_rules={"flights_hotels": 0.07, "international_forex": 0.04, "base": 0.05},
        exclusions={"fuel": True, "rent": True},
        milestone_rules=[{"annual_spend": 400000, "bonus_points": 40000}],
        transfer_partners=[{"partner": "Marriott Bonvoy", "ratio": "1:1"}, {"partner": "Taj Hotels", "ratio": "1:1"}],
        lounge_access_rules={"domestic": 8, "international": 0},
        addon_card_benefits="Up to 2 free supplementary cards",
        is_active=True
    ),
    "HDFC_DCB_METAL": CardCatalog(
        card_catalog_id="HDFC_DCB_METAL",
        issuer_bank="HDFC Bank",
        card_name="HDFC Diners Club Black Metal Edition",
        network=CardNetworkEnum.DINERS,
        is_upi_enabled=False,
        is_lifetime_free=False,
        is_secured_fd_backed=False,
        is_invite_only=False,
        min_income_tier=IncomeTierEnum.TIER_4_1L_TO_3L,
        target_segments=["Luxury Travel", "SmartBuy 10x", "Unlimited Lounges"],
        joining_fee_inr=Decimal("10000.00"),
        annual_fee_inr=Decimal("10000.00"),
        fee_waiver_spend_inr=Decimal("800000.00"),
        relationship_waiver_rule="PREMIER_BANKING_WAIVER",
        renewal_benefit_val_inr=Decimal("5000.00"),
        reward_currency_type=RewardCurrencyTypeEnum.REWARD_POINTS,
        category_earn_rules={"flights_hotels": 0.165, "dining_entertainment": 0.066, "base": 0.033},
        exclusions={"fuel": True, "rent": True, "government": True},
        milestone_rules=[{"quarterly_spend": 400000, "bonus_points": 10000}],
        transfer_partners=[{"partner": "SmartBuy Flights/Hotels", "ratio": "1:1"}, {"partner": "Singapore Airlines", "ratio": "1:1"}],
        lounge_access_rules={"domestic": 999, "international": 999},
        addon_card_benefits="Unlimited lounge for addon holders",
        is_active=True
    ),
    "ICICI_SAPPHIRO": CardCatalog(
        card_catalog_id="ICICI_SAPPHIRO",
        issuer_bank="ICICI Bank",
        card_name="ICICI Bank Sapphiro Credit Card",
        network=CardNetworkEnum.VISA,
        is_upi_enabled=False,
        is_lifetime_free=False,
        is_secured_fd_backed=False,
        is_invite_only=False,
        min_income_tier=IncomeTierEnum.TIER_4_1L_TO_3L,
        target_segments=["Entertainment", "International Travel", "Lounges"],
        joining_fee_inr=Decimal("6500.00"),
        annual_fee_inr=Decimal("3500.00"),
        fee_waiver_spend_inr=Decimal("600000.00"),
        relationship_waiver_rule="ALUMNI_LTF_OFFER",
        renewal_benefit_val_inr=Decimal("3000.00"),
        reward_currency_type=RewardCurrencyTypeEnum.REWARD_POINTS,
        category_earn_rules={"international_forex": 0.04, "flights_hotels": 0.03, "dining_entertainment": 0.02, "base": 0.015},
        exclusions={"fuel": True, "rent": True},
        milestone_rules=[],
        transfer_partners=[],
        lounge_access_rules={"domestic": 16, "international": 2},
        addon_card_benefits="Free addon card",
        is_active=True
    ),
    "AXIS_HORIZON": CardCatalog(
        card_catalog_id="AXIS_HORIZON",
        issuer_bank="Axis Bank",
        card_name="Axis Bank Horizon Credit Card",
        network=CardNetworkEnum.VISA,
        is_upi_enabled=False,
        is_lifetime_free=False,
        is_secured_fd_backed=False,
        is_invite_only=False,
        min_income_tier=IncomeTierEnum.TIER_3_50K_TO_1L,
        target_segments=["Airline Miles", "Travel", "Mid-Tier Luxury"],
        joining_fee_inr=Decimal("3000.00"),
        annual_fee_inr=Decimal("3000.00"),
        fee_waiver_spend_inr=Decimal("800000.00"),
        relationship_waiver_rule=None,
        renewal_benefit_val_inr=Decimal("3000.00"),
        reward_currency_type=RewardCurrencyTypeEnum.MILES,
        category_earn_rules={"flights_hotels": 0.05, "international_forex": 0.03, "base": 0.02},
        exclusions={"fuel": True, "rent": True, "wallet": True},
        milestone_rules=[{"annual_spend": 800000, "bonus_miles": 5000}],
        transfer_partners=[{"partner": "Air India", "ratio": "1:1"}, {"partner": "Accor ALL", "ratio": "1:1"}],
        lounge_access_rules={"domestic": 8, "international": 2},
        addon_card_benefits="Free addon card",
        is_active=True
    ),
    "ICICI_EMERALDE_PRIVATE_METAL": CardCatalog(
        card_catalog_id="ICICI_EMERALDE_PRIVATE_METAL",
        issuer_bank="ICICI Bank",
        card_name="ICICI Bank Emeralde Private Metal Credit Card",
        network=CardNetworkEnum.MASTERCARD,
        is_upi_enabled=False,
        is_lifetime_free=False,
        is_secured_fd_backed=False,
        is_invite_only=True,
        min_income_tier=IncomeTierEnum.TIER_4_1L_TO_3L,
        target_segments=["HNI Luxury", "Private Banking", "Unlimited Lounges"],
        joining_fee_inr=Decimal("12499.00"),
        annual_fee_inr=Decimal("12499.00"),
        fee_waiver_spend_inr=Decimal("1000000.00"),
        relationship_waiver_rule="PRIVATE_BANKING_WAIVER",
        renewal_benefit_val_inr=Decimal("12500.00"),
        reward_currency_type=RewardCurrencyTypeEnum.REWARD_POINTS,
        category_earn_rules={"flights_hotels": 0.12, "international_forex": 0.06, "dining_entertainment": 0.06, "base": 0.03},
        exclusions={"fuel": True, "rent": True, "government": True},
        milestone_rules=[{"annual_spend": 800000, "voucher_inr": 6000}],
        transfer_partners=[{"partner": "iShop Travel", "ratio": "1:1"}],
        lounge_access_rules={"domestic": 999, "international": 999},
        addon_card_benefits="Unlimited Priority Pass for addon holders",
        is_active=True
    ),
    "HSBC_PREMIER": CardCatalog(
        card_catalog_id="HSBC_PREMIER",
        issuer_bank="HSBC India",
        card_name="HSBC Premier Metal Credit Card",
        network=CardNetworkEnum.MASTERCARD,
        is_upi_enabled=False,
        is_lifetime_free=False,
        is_secured_fd_backed=False,
        is_invite_only=True,
        min_income_tier=IncomeTierEnum.TIER_4_1L_TO_3L,
        target_segments=["Premier Banking", "Luxury Travel", "Zero Markup"],
        joining_fee_inr=Decimal("12000.00"),
        annual_fee_inr=Decimal("20000.00"),
        fee_waiver_spend_inr=None,
        relationship_waiver_rule="HSBC_PREMIER_TRV_WAIVER",
        renewal_benefit_val_inr=Decimal("12000.00"),
        reward_currency_type=RewardCurrencyTypeEnum.MILES,
        category_earn_rules={"flights_hotels": 0.10, "international_forex": 0.05, "base": 0.03},
        exclusions={"fuel": True, "rent": True},
        milestone_rules=[],
        transfer_partners=[{"partner": "Singapore Airlines", "ratio": "1:1"}, {"partner": "British Airways", "ratio": "1:1"}],
        lounge_access_rules={"domestic": 999, "international": 999},
        addon_card_benefits="Unlimited lounge for up to 3 addon cards",
        is_active=True
    ),
    "HSBC_TAJ": CardCatalog(
        card_catalog_id="HSBC_TAJ",
        issuer_bank="HSBC India",
        card_name="HSBC Taj Credit Card",
        network=CardNetworkEnum.VISA,
        is_upi_enabled=False,
        is_lifetime_free=False,
        is_secured_fd_backed=False,
        is_invite_only=True,
        min_income_tier=IncomeTierEnum.TIER_5_3L_PLUS,
        target_segments=["UHNI", "Taj InnerCircle", "Luxury Hospitality", "Super-Premium"],
        joining_fee_inr=Decimal("110000.00"),
        annual_fee_inr=Decimal("12000.00"),
        fee_waiver_spend_inr=None,
        relationship_waiver_rule="PRIVATE_BANKING_WAIVER",
        renewal_benefit_val_inr=Decimal("22000.00"),
        reward_currency_type=RewardCurrencyTypeEnum.REWARD_POINTS,
        category_earn_rules={"flights_hotels": 0.08, "dining_entertainment": 0.06, "international_forex": 0.04, "base": 0.025},
        exclusions={"fuel": True, "rent": True},
        milestone_rules=[{"annual_spend": 1200000, "voucher_inr": 12000}],
        transfer_partners=[{"partner": "Taj NeuCoins", "ratio": "1:1"}],
        lounge_access_rules={"domestic": 999, "international": 999},
        addon_card_benefits="Taj Chamber & Encalm Prive lounge access",
        is_active=True
    ),
    "AMEX_PLAT_CHARGE": CardCatalog(
        card_catalog_id="AMEX_PLAT_CHARGE",
        issuer_bank="American Express",
        card_name="American Express Platinum Charge Card",
        network=CardNetworkEnum.AMEX,
        is_upi_enabled=False,
        is_lifetime_free=False,
        is_secured_fd_backed=False,
        is_invite_only=False,
        min_income_tier=IncomeTierEnum.TIER_5_3L_PLUS,
        target_segments=["UHNI", "Fine Hotels & Resorts", "Centurion Lounge", "Concierge"],
        joining_fee_inr=Decimal("66000.00"),
        annual_fee_inr=Decimal("66000.00"),
        fee_waiver_spend_inr=None,
        relationship_waiver_rule=None,
        renewal_benefit_val_inr=Decimal("65000.00"),
        reward_currency_type=RewardCurrencyTypeEnum.REWARD_POINTS,
        category_earn_rules={"flights_hotels": 0.125, "international_forex": 0.075, "dining_entertainment": 0.05, "base": 0.025},
        exclusions={"fuel": True, "rent": True},
        milestone_rules=[],
        transfer_partners=[{"partner": "Marriott Bonvoy", "ratio": "1:1"}, {"partner": "Taj Hotels", "ratio": "1:1"}, {"partner": "Singapore Airlines", "ratio": "2:1"}],
        lounge_access_rules={"domestic": 999, "international": 999},
        addon_card_benefits="Centurion, Priority Pass & hotel Gold elite statuses",
        is_active=True
    )
}


CANONICAL_DEVALUATION_EVENTS: List[CardDevaluationEvent] = [
    CardDevaluationEvent(
        card_catalog_id="AXIS_MAGNUS",
        effective_date=date(2026, 4, 1),
        severity=DevaluationSeverityEnum.HIGH,
        change_type=DevaluationChangeTypeEnum.TRANSFER_RATIO_CUT,
        old_rule="5:4 edge reward points transfer ratio to partner airlines/hotels",
        new_rule="5:2 transfer ratio on standard Magnus (5:4 restricted to Burgundy tier)",
        impact_summary="60% cut in partner miles valuation unless upgraded to Magnus for Burgundy.",
        is_active_alert=True,
    ),
    CardDevaluationEvent(
        card_catalog_id="HDFC_REGALIA_GOLD",
        effective_date=date(2026, 5, 1),
        severity=DevaluationSeverityEnum.MEDIUM,
        change_type=DevaluationChangeTypeEnum.LOUNGE_SPEND_GATE,
        old_rule="Unconditional complimentary domestic airport lounge access",
        new_rule="Requires ₹50,000+ quarterly spend to unlock lounge vouchers",
        impact_summary="Domestic lounge entry gated behind ₹50,000/quarter spend threshold.",
        is_active_alert=True,
    ),
    CardDevaluationEvent(
        card_catalog_id="AXIS_ATLAS",
        effective_date=date(2026, 6, 1),
        severity=DevaluationSeverityEnum.MEDIUM,
        change_type=DevaluationChangeTypeEnum.REWARD_CAP,
        old_rule="Uncapped Group A partner transfers at 1:2 ratio",
        new_rule="30,000 annual Edge Miles cap on Group A partner transfers (Accor/Singapore Airlines)",
        impact_summary="High-spend travelers hitting >30k Group A miles should split overflow to HSBC TravelOne or Infinia.",
        is_active_alert=True,
    ),
]


class CardCatalogRepository:
    """
    In-memory and Redis-backed Card Catalog Store with 6-Hour TTL.
    """

    def __init__(self, cache_manager: Optional[CreditIntelligenceCacheManager] = None):
        self.cache = cache_manager or CreditIntelligenceCacheManager()
        self._cards: Dict[str, CardCatalog] = dict(CANONICAL_CARD_CATALOG)
        self._ensure_cache_seeded()

    def _ensure_cache_seeded(self, version: int = 1) -> None:
        cached = self.cache.get_card_catalog(version=version)
        if not cached:
            payload = {
                "version": version,
                "cards": [c.model_dump(mode="json") for c in self._cards.values()]
            }
            self.cache.set_card_catalog(payload, version=version)

    def get_card(self, card_catalog_id: str) -> Optional[CardCatalog]:
        return self._cards.get(card_catalog_id)

    def get_all_cards(self) -> List[CardCatalog]:
        return list(self._cards.values())

    def get_active_devaluation_events(self) -> List[CardDevaluationEvent]:
        return [ev for ev in CANONICAL_DEVALUATION_EVENTS if ev.is_active_alert]

    def search_cards(
        self,
        query: Optional[str] = None,
        income_tier: Optional[Union[str, IncomeTierEnum]] = None,
        network: Optional[Union[str, CardNetworkEnum]] = None,
        is_upi_only: Optional[bool] = None
    ) -> List[CardCatalog]:
        """
        Fast search and autocomplete filtering over canonical catalog.
        """
        results: List[CardCatalog] = []
        normalized_q = query.strip().lower() if query else None

        tier_rank = {
            IncomeTierEnum.TIER_1_UP_TO_20K: 1,
            IncomeTierEnum.TIER_2_20K_TO_50K: 2,
            IncomeTierEnum.TIER_3_50K_TO_1L: 3,
            IncomeTierEnum.TIER_3_50K_TO_1_5L: 3,
            IncomeTierEnum.TIER_4_1L_TO_3L: 4,
            IncomeTierEnum.TIER_4_1_5L_TO_3L: 4,
            IncomeTierEnum.TIER_5_3L_PLUS: 5,
        }

        user_rank = 5
        if income_tier:
            tier_enum = IncomeTierEnum(income_tier) if isinstance(income_tier, str) else income_tier
            user_rank = tier_rank.get(tier_enum, 5)

        for card in self._cards.values():
            if not card.is_active:
                continue

            # Query filter (matches ID, card name, or issuer bank)
            if normalized_q:
                card_text = f"{card.card_catalog_id} {card.card_name} {card.issuer_bank} {' '.join(card.target_segments)}".lower()
                if normalized_q not in card_text:
                    continue

            # Network filter
            if network:
                req_net = network.value if isinstance(network, CardNetworkEnum) else str(network).upper()
                if card.network.value != req_net:
                    continue

            # UPI filter
            if is_upi_only is not None and card.is_upi_enabled != is_upi_only:
                continue

            # Tier ceiling filter (a user cannot qualify for cards requiring higher tier)
            card_tier_rank = tier_rank.get(card.min_income_tier, 1)
            if card_tier_rank > user_rank:
                continue

            results.append(card)

        return results

    def get_eligible_catalog_ids(self, income_tier: Optional[Union[str, IncomeTierEnum]] = None) -> List[str]:
        """
        Returns all card catalog IDs accessible for the given tier.
        """
        cards = self.search_cards(income_tier=income_tier)
        return [c.card_catalog_id for c in cards]
