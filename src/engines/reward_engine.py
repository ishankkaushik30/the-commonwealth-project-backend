"""
The Wealth Project - Points-to-Luxury & Effective Return Rate (ERR) Engine
Parent Legal Entity: J Qube Innovations Private Limited
Phase 4: Deterministic Backend Calculation Engines (Section 6.3)
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class AnnualSpendVector(BaseModel):
    upi_daily: float = Field(default=0.0, ge=0)
    travel_flights_hotels: float = Field(default=0.0, ge=0)
    online_shopping: float = Field(default=0.0, ge=0)
    utilities_bills: float = Field(default=0.0, ge=0)
    groceries_dining: float = Field(default=0.0, ge=0)
    forex_international: float = Field(default=0.0, ge=0)
    tax_insurance_other: float = Field(default=0.0, ge=0)

    @property
    def total_annual_spend(self) -> float:
        return (
            self.upi_daily
            + self.travel_flights_hotels
            + self.online_shopping
            + self.utilities_bills
            + self.groceries_dining
            + self.forex_international
            + self.tax_insurance_other
        )

    def to_category_dict(self) -> Dict[str, float]:
        return {
            "upi_daily": self.upi_daily,
            "travel_flights_hotels": self.travel_flights_hotels,
            "online_shopping": self.online_shopping,
            "utilities_bills": self.utilities_bills,
            "groceries_dining": self.groceries_dining,
            "forex_international": self.forex_international,
            "tax_insurance_other": self.tax_insurance_other
        }


class CardRewardProfile(BaseModel):
    card_id: str
    card_name: str
    issuer_bank: str
    reward_currency_name: str = "Reward Points"
    # Earn rate per rupee spent (e.g., 0.0333 for 3.33% or 5 points per Rs 150)
    category_earn_rates: Dict[str, float] = Field(default_factory=dict)
    # Annual points cap per category (inf if uncapped)
    category_caps: Dict[str, float] = Field(default_factory=dict)
    # Milestone bonuses: list of {"spend_threshold": float, "bonus_points": float}
    milestones: List[Dict[str, float]] = Field(default_factory=list)
    # Points to Luxury: Transfer partner conversion multiplier
    best_transfer_ratio: float = Field(default=1.0, gt=0)  # e.g., 1.0 (1:1), 0.5 (2:1), 0.8 (5:4)
    partner_inr_per_unit: float = Field(default=1.0, gt=0) # e.g., ₹1.00 for Accor/Singapore Krisflyer/Mariott Bonvoy
    # Exclusions: categories with 0 reward points (e.g. {"tax_insurance_other": True, "utilities_bills": True})
    exclusions: Dict[str, bool] = Field(default_factory=dict)


class CardRewardCalculationResult(BaseModel):
    card_id: str
    card_name: str
    total_annual_spend_inr: float
    base_points_earned: float
    milestone_bonus_points: float
    total_points_annual: float
    best_transfer_ratio: float
    partner_inr_per_unit: float
    luxury_value_inr: float
    effective_return_rate_pct: float  # ERR% = (LuxuryValue / TotalSpend) * 100
    category_breakdown: Dict[str, Dict[str, float]]


class RewardEngine:
    """
    Deterministic Points-to-Luxury Multiplier and ERR calculation engine.
    Computes exact point accrual, milestone unlocking, partner valuation, and return rates.
    """

    @classmethod
    def calculate_card_returns(
        cls,
        card: CardRewardProfile,
        spends: AnnualSpendVector
    ) -> CardRewardCalculationResult:
        """
        Calculates:
        - Points_annual(c) = sum_j min(Cap_j(c), S_j * EarnRate_j(c)) + MilestoneBonus(c, S_eligible)
        - LuxuryValue_INR(c) = Points_annual(c) * BestTransferRatio(c) * PartnerINRPerUnit(c)
        - ERR_pct(c) = (LuxuryValue_INR(c) / sum_j S_j) * 100
        """
        total_spend = spends.total_annual_spend
        category_spends = spends.to_category_dict()

        base_points_total = 0.0
        breakdown: Dict[str, Dict[str, float]] = {}

        # Default fallback earn rate if category not explicitly listed
        default_base_rate = card.category_earn_rates.get("base", 0.01)

        for cat_name, spend_amt in category_spends.items():
            if spend_amt <= 0:
                continue

            # Check if category is excluded
            if card.exclusions.get(cat_name, False):
                breakdown[cat_name] = {
                    "spend_inr": spend_amt,
                    "earn_rate": 0.0,
                    "points_earned": 0.0,
                    "is_excluded": 1.0
                }
                continue

            earn_rate = card.category_earn_rates.get(cat_name, default_base_rate)
            raw_points = spend_amt * earn_rate
            cap = card.category_caps.get(cat_name, float("inf"))
            capped_points = min(raw_points, cap)

            base_points_total += capped_points
            breakdown[cat_name] = {
                "spend_inr": round(spend_amt, 2),
                "earn_rate": round(earn_rate, 4),
                "points_earned": round(capped_points, 2),
                "is_excluded": 0.0
            }

        # Milestone bonuses evaluation
        milestone_bonus = 0.0
        for ms in card.milestones:
            threshold = ms.get("spend_threshold", 0.0)
            bonus = ms.get("bonus_points", 0.0)
            if total_spend >= threshold:
                milestone_bonus += bonus

        total_points = round(base_points_total + milestone_bonus, 2)

        # Points to Luxury Multiplier: Points * Transfer Ratio * Partner INR Per Unit
        # e.g., 50,000 points * 1.0 (1:1 transfer) * ₹1.00 (Accor / Krisflyer valuation) = ₹50,000
        luxury_value = round(
            total_points * card.best_transfer_ratio * card.partner_inr_per_unit,
            2
        )

        if total_spend > 0:
            err_pct = round((luxury_value / total_spend) * 100.0, 2)
        else:
            err_pct = 0.0

        return CardRewardCalculationResult(
            card_id=card.card_id,
            card_name=card.card_name,
            total_annual_spend_inr=round(total_spend, 2),
            base_points_earned=round(base_points_total, 2),
            milestone_bonus_points=round(milestone_bonus, 2),
            total_points_annual=total_points,
            best_transfer_ratio=card.best_transfer_ratio,
            partner_inr_per_unit=card.partner_inr_per_unit,
            luxury_value_inr=luxury_value,
            effective_return_rate_pct=err_pct,
            category_breakdown=breakdown
        )
