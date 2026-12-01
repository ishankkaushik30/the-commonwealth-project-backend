"""
The Wealth Project - Deterministic Calculation Engines Manifest
Parent Legal Entity: J Qube Innovations Private Limited
Phase 4: Deterministic Backend Calculation Engines (Sections 6.1–6.4, 7.2, 7.4)
"""

from src.engines.utilization_engine import (
    CardClosureAnalysis,
    CardUtilizationInput,
    MidCyclePrepaymentAdvice,
    UtilizationEngine,
    UtilizationMetrics,
    GUARDRAIL_UTIL_PCT,
    RECOMMENDED_UTIL_PCT,
)
from src.engines.debt_trap_calculator import (
    MADDebtTrapCalculator,
    MADDebtTrapSimulationResult,
    MADMonthlyScheduleEntry,
    DEFAULT_APR,
    DISPLAY_CAP_MONTHS,
    GST_RATE_ON_INTEREST,
    MIN_MAD_FLOOR_INR,
)
from src.engines.reward_engine import (
    AnnualSpendVector,
    CardRewardCalculationResult,
    CardRewardProfile,
    RewardEngine,
)
from src.engines.tier_routing_engine import (
    CardEvaluationResult,
    CardRecommendationCandidate,
    TierRoutingEngine,
    WaiverStatusEnum,
    KIWI_BASE_UPI_CASHBACK_RATE,
    KIWI_NEON_ANNUAL_FEE_INR,
    KIWI_NEON_INCREMENTAL_RATE,
    KIWI_NEON_MIN_UPI_SPEND_INR,
    KIWI_NEON_UPI_CASHBACK_RATE,
)
from src.engines.devaluation_matcher import (
    DevaluationAndLaunchMatcher,
    NewCardLaunchRecommendation,
    UserDevaluationAlert,
)

__all__ = [
    # Utilization & Guardrails
    "RECOMMENDED_UTIL_PCT",
    "GUARDRAIL_UTIL_PCT",
    "CardUtilizationInput",
    "UtilizationMetrics",
    "MidCyclePrepaymentAdvice",
    "CardClosureAnalysis",
    "UtilizationEngine",
    # MAD Debt-Trap Calculator
    "DEFAULT_APR",
    "GST_RATE_ON_INTEREST",
    "MIN_MAD_FLOOR_INR",
    "DISPLAY_CAP_MONTHS",
    "MADMonthlyScheduleEntry",
    "MADDebtTrapSimulationResult",
    "MADDebtTrapCalculator",
    # Reward & ERR Engine
    "AnnualSpendVector",
    "CardRewardProfile",
    "CardRewardCalculationResult",
    "RewardEngine",
    # 5-Tier Routing & Net ROI
    "WaiverStatusEnum",
    "CardRecommendationCandidate",
    "CardEvaluationResult",
    "TierRoutingEngine",
    "KIWI_NEON_ANNUAL_FEE_INR",
    "KIWI_NEON_MIN_UPI_SPEND_INR",
    "KIWI_BASE_UPI_CASHBACK_RATE",
    "KIWI_NEON_UPI_CASHBACK_RATE",
    "KIWI_NEON_INCREMENTAL_RATE",
    # Devaluation & Launches
    "UserDevaluationAlert",
    "NewCardLaunchRecommendation",
    "DevaluationAndLaunchMatcher",
]
