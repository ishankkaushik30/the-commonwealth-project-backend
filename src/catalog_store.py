"""
The Wealth Project - Canonical Card Catalog & Search Store
Parent Legal Entity: J Qube Innovations Private Limited
Phase 5: Tab 4B Catalog Grounding & Redis Caching
"""

from decimal import Decimal
from typing import Any, Dict, List, Optional, Union
from src.models import (
    CardCatalog,
    CardNetworkEnum,
    IncomeTierEnum,
    RewardCurrencyTypeEnum,
)
from src.redis_cache import CreditIntelligenceCacheManager, RedisKeyHelper

# ==============================================================================
# CANONICAL CARD CATALOG SEED DATA
# Grounded in Indian credit card market & LLD specifications
# ==============================================================================

CANONICAL_CARD_CATALOG: Dict[str, CardCatalog] = {
    "KIWI_AXIS_RUPAY": CardCatalog(
        card_catalog_id="KIWI_AXIS_RUPAY",
        issuer_bank="Axis Bank",
        card_name="Kiwi Axis Bank Virtual RuPay Credit Card",
        network=CardNetworkEnum.RUPAY,
        is_upi_enabled=True,
        is_lifetime_free=True,
        is_secured_fd_backed=False,
        is_invite_only=False,
        min_income_tier=IncomeTierEnum.TIER_1_UP_TO_20K,
        target_segments=["UPI", "Everyday Spend", "Cashback"],
        joining_fee_inr=Decimal("0.00"),
        annual_fee_inr=Decimal("0.00"),
        fee_waiver_spend_inr=None,
        relationship_waiver_rule=None,
        renewal_benefit_val_inr=Decimal("0.00"),
        reward_currency_type=RewardCurrencyTypeEnum.DIRECT_CASHBACK,
        category_earn_rules={"upispend": 0.015, "base": 0.005},
        exclusions={"fuel": True, "rent": True},
        milestone_rules=[],
        transfer_partners=[],
        lounge_access_rules={"domestic": 0, "international": 0},
        addon_card_benefits=None,
        is_active=True
    ),
    "KIWI_NEON": CardCatalog(
        card_catalog_id="KIWI_NEON",
        issuer_bank="Axis Bank",
        card_name="Kiwi Neon Virtual RuPay Subscription Card",
        network=CardNetworkEnum.RUPAY,
        is_upi_enabled=True,
        is_lifetime_free=False,
        is_secured_fd_backed=False,
        is_invite_only=False,
        min_income_tier=IncomeTierEnum.TIER_2_20K_TO_50K,
        target_segments=["UPI High Spend", "Cashback Boost"],
        joining_fee_inr=Decimal("999.00"),
        annual_fee_inr=Decimal("999.00"),
        fee_waiver_spend_inr=None,
        relationship_waiver_rule=None,
        renewal_benefit_val_inr=Decimal("0.00"),
        reward_currency_type=RewardCurrencyTypeEnum.DIRECT_CASHBACK,
        category_earn_rules={"upispend": 0.05, "base": 0.005},
        exclusions={"fuel": True, "rent": True},
        milestone_rules=[],
        transfer_partners=[],
        lounge_access_rules={"domestic": 0, "international": 0},
        addon_card_benefits=None,
        is_active=True
    ),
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
    )
}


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
