"""
The Wealth Project - Minimum Amount Due (MAD) Debt-Trap Calculator
Parent Legal Entity: J Qube Innovations Private Limited
Phase 4: Deterministic Backend Calculation Engines (Section 6.2)
"""

from typing import List, Optional
from pydantic import BaseModel, Field

DEFAULT_APR: float = 0.42      # 42% per annum standard Indian revolving APR
GST_RATE_ON_INTEREST: float = 0.18  # 18% GST on credit card interest
MIN_MAD_FLOOR_INR: float = 200.0    # RBI mandate / issuer standard minimum floor
DISPLAY_CAP_MONTHS: int = 60        # 60-month standard visualization ceiling


class MADMonthlyScheduleEntry(BaseModel):
    month: int
    opening_balance_inr: float
    interest_charged_inr: float
    gst_on_interest_inr: float
    mad_payment_inr: float
    closing_balance_inr: float


class MADDebtTrapSimulationResult(BaseModel):
    initial_statement_balance_inr: float
    apr: float
    monthly_interest_rate: float
    monthly_mad_pct: float = 5.0
    total_months_to_clear: int
    reaches_60m_cap: bool
    remaining_balance_at_60m_inr: float
    total_interest_lost_inr: float
    total_gst_lost_inr: float
    total_interest_and_gst_lost_inr: float
    total_amount_paid_inr: float
    extra_cost_multiplier: float  # (total_amount_paid / initial_balance) vs paying 100% TAD
    schedule: List[MADMonthlyScheduleEntry]
    summary_warning: str


class MADDebtTrapCalculator:
    """
    Deterministic compounding simulation demonstrating the severe financial cost
    of paying only Minimum Amount Due (MAD) vs paying Total Amount Due (TAD).
    """

    @classmethod
    def simulate_mad_payoff(
        cls,
        statement_balance_inr: float,
        apr: float = DEFAULT_APR,
        display_cap_months: int = DISPLAY_CAP_MONTHS,
        monthly_mad_pct: float = 5.0
    ) -> MADDebtTrapSimulationResult:
        """
        Simulates month-by-month compounding until balance reaches zero or cap:
        - r = APR / 12
        - Interest_t = B_{t-1} * r
        - GST_t = 0.18 * Interest_t
        - Payment_t = min(B_{t-1} + Interest_t + GST_t, max(200, (monthly_mad_pct / 100.0) * B_{t-1}))
        - B_t = B_{t-1} + Interest_t + GST_t - Payment_t
        """
        mad_factor = (monthly_mad_pct / 100.0) if monthly_mad_pct > 1.0 else (monthly_mad_pct if monthly_mad_pct > 0 else 0.05)

        if statement_balance_inr <= 0:
            return MADDebtTrapSimulationResult(
                initial_statement_balance_inr=0.0,
                apr=apr,
                monthly_interest_rate=round(apr / 12.0, 4),
                monthly_mad_pct=monthly_mad_pct,
                total_months_to_clear=0,
                reaches_60m_cap=False,
                remaining_balance_at_60m_inr=0.0,
                total_interest_lost_inr=0.0,
                total_gst_lost_inr=0.0,
                total_interest_and_gst_lost_inr=0.0,
                total_amount_paid_inr=0.0,
                extra_cost_multiplier=1.0,
                schedule=[],
                summary_warning="Zero balance. No interest or debt trap applicable."
            )

        monthly_r = apr / 12.0
        current_b = statement_balance_inr
        schedule: List[MADMonthlyScheduleEntry] = []

        total_interest = 0.0
        total_gst = 0.0
        total_paid = 0.0

        month = 0
        while current_b > 0.01 and month < display_cap_months:
            month += 1
            opening_b = current_b
            interest_t = round(opening_b * monthly_r, 2)
            gst_t = round(interest_t * GST_RATE_ON_INTEREST, 2)

            total_due_t = opening_b + interest_t + gst_t
            # MAD is monthly_mad_pct% of opening balance, minimum ₹200
            target_mad = max(MIN_MAD_FLOOR_INR, round(mad_factor * opening_b, 2))
            payment_t = min(total_due_t, target_mad)

            closing_b = round(max(0.0, total_due_t - payment_t), 2)

            total_interest += interest_t
            total_gst += gst_t
            total_paid += payment_t

            schedule.append(
                MADMonthlyScheduleEntry(
                    month=month,
                    opening_balance_inr=opening_b,
                    interest_charged_inr=interest_t,
                    gst_on_interest_inr=gst_t,
                    mad_payment_inr=payment_t,
                    closing_balance_inr=closing_b
                )
            )

            current_b = closing_b

        total_interest_and_gst = round(total_interest + total_gst, 2)
        multiplier = round((statement_balance_inr + total_interest_and_gst) / statement_balance_inr, 2)

        reaches_cap = current_b > 0.01

        warning_text = (
            f"DEBT TRAP ALERT: Paying only Minimum Amount Due ({monthly_mad_pct:.1f}% MAD) on ₹{statement_balance_inr:,.2f} "
            f"results in ₹{total_interest_and_gst:,.2f} lost to compounding interest and 18% GST ({multiplier:.2f}x cost multiplier). "
            f"{'Balance remains unpaid after 60 months with ₹' + f'{current_b:,.2f}' + ' outstanding.' if reaches_cap else f'Takes {month} months to clear.'} "
            f"Paying 100% Total Amount Due (TAD) eliminates 100% of this interest cost."
        )

        return MADDebtTrapSimulationResult(
            initial_statement_balance_inr=round(statement_balance_inr, 2),
            apr=apr,
            monthly_interest_rate=round(monthly_r, 4),
            monthly_mad_pct=monthly_mad_pct,
            total_months_to_clear=month,
            reaches_60m_cap=reaches_cap,
            remaining_balance_at_60m_inr=round(current_b, 2),
            total_interest_lost_inr=round(total_interest, 2),
            total_gst_lost_inr=round(total_gst, 2),
            total_interest_and_gst_lost_inr=total_interest_and_gst,
            total_amount_paid_inr=round(total_paid, 2),
            extra_cost_multiplier=multiplier,
            schedule=schedule,
            summary_warning=warning_text
        )
