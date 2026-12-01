"""
The Wealth Project - Core Architecture & Phase Package Manifest
Parent Legal Entity: J Qube Innovations Private Limited
"""

# Phase 1 Exports
from src.config import SECURITY_CONFIG, CloudProvider, IndianDataSovereigntyZones
from src.crypto import IdentityTokenManager, PanHasher, VaultCryptoEngine
from src.pii_scrubber import EdgePiiScrubber
from src.consent_ledger import BureauConsentLedgerService, mask_ip_address
from src.redis_cache import (
    CreditIntelligenceCacheManager,
    RedisKeyHelper,
    CATALOG_CARDS_KEY_PREFIX,
    CATALOG_CARDS_TTL_SECONDS,
    USER_CC_DIAG_KEY_PREFIX,
    USER_CC_DIAG_TTL_SECONDS,
    BUREAU_THROTTLE_KEY_PREFIX,
    BUREAU_THROTTLE_TTL_SECONDS,
)

# Phase 2 Exports
from src.auth import AuthContext, JwtTokenHelper, extract_bearer_token
from src.localization import DEFAULT_LOCALE, SUPPORTED_LOCALES, parse_accept_language
from src.guest_guard import (
    GuestWriteProtectionViolation,
    enforce_guest_zero_write_policy,
    parse_guest_session_header,
)
from src.header_scrambler import EdgeHeaderScrambler
from src.dual_path_router import (
    DiagnosticIngestionPacket,
    DualPathRouter,
    VaultStoragePacket,
)
from src.rate_limiter import (
    BureauRefreshThrottledException,
    BureauThrottleHook,
    SlidingWindowRateLimiter,
)

# Phase 3 Exports
from src.cibil_parser import (
    VolatileMemoryCibilExtractor,
    CibilDecryptionError,
    CibilParseError,
    CibilParsedReport,
    ExtractedCreditCardTradeline,
    ExtractedLoanTradeline,
)
from src.hydration_service import (
    CrossModuleHydrationService,
    ManualScoreInput,
    ProgressiveProfileInput,
    FullCrossModuleHydrationPacket,
    ProfileScreenHydration,
    Tab4BCreditCardHydration,
    Tab4ALoanDissection,
)

# Phase 4 Exports
from src.engines import (
    RECOMMENDED_UTIL_PCT,
    GUARDRAIL_UTIL_PCT,
    CardUtilizationInput,
    UtilizationMetrics,
    MidCyclePrepaymentAdvice,
    CardClosureAnalysis,
    UtilizationEngine,
    DEFAULT_APR,
    GST_RATE_ON_INTEREST,
    MIN_MAD_FLOOR_INR,
    DISPLAY_CAP_MONTHS,
    MADMonthlyScheduleEntry,
    MADDebtTrapSimulationResult,
    MADDebtTrapCalculator,
    AnnualSpendVector,
    CardRewardProfile,
    CardRewardCalculationResult,
    RewardEngine,
    WaiverStatusEnum,
    CardRecommendationCandidate,
    CardEvaluationResult,
    TierRoutingEngine,
    KIWI_NEON_ANNUAL_FEE_INR,
    KIWI_NEON_MIN_UPI_SPEND_INR,
    KIWI_BASE_UPI_CASHBACK_RATE,
    KIWI_NEON_UPI_CASHBACK_RATE,
    KIWI_NEON_INCREMENTAL_RATE,
    UserDevaluationAlert,
    NewCardLaunchRecommendation,
    DevaluationAndLaunchMatcher,
)

# Phase 5 Exports
from src.catalog_store import CardCatalogRepository, CANONICAL_CARD_CATALOG
from src.orchestrator import (
    AnchorCardProtectionOutput,
    CategoryCapitalizationItem,
    CreditHygieneAudit,
    DeterministicFlagsInput,
    ExistingCardInput,
    ExistingPortfolioDiagnostics,
    HowYourSpendsCapitalize,
    KeepDowngradeCloseItem,
    LLMOrchestratorContext,
    MidCyclePrepaymentAdviceOutput,
    RecommendedCardItem,
    RecommendedCardMix,
    RedemptionWisdom,
    SpendCapitalizationOutput,
    AlertSeverity,
    LinterAlert,
    LinterSecurityException,
    LinterGroundingException,
    LINTER_ALERT_AUDIT_LOG,
    PostLLMOutputLinter,
    lint_llm_output,
    record_linter_alert,
    SpendCapitalizationOrchestrator,
    SYSTEM_PROMPTS,
    get_system_prompt,
)

# Phase 6 Exports
from src.currency_formatter import format_inr, parse_inr
from src.bureau_service import (
    BureauAggregatorAdapter,
    BureauAuthRequiredException,
    BureauSoftPullService,
    RefreshWindowLockedException,
)
from src.institutional_etl import (
    InstitutionalCohortDataBank,
    InstitutionalDataBankETL,
    PlatformConstraintViolation,
    TierCohortMetrics,
    enforce_platform_constraints,
)
from src.gateway import create_gateway_app

__all__ = [
    # Phase 1
    "SECURITY_CONFIG",
    "CloudProvider",
    "IndianDataSovereigntyZones",
    "VaultCryptoEngine",
    "PanHasher",
    "IdentityTokenManager",
    "EdgePiiScrubber",
    "BureauConsentLedgerService",
    "mask_ip_address",
    "CreditIntelligenceCacheManager",
    "RedisKeyHelper",
    "CATALOG_CARDS_KEY_PREFIX",
    "CATALOG_CARDS_TTL_SECONDS",
    "USER_CC_DIAG_KEY_PREFIX",
    "USER_CC_DIAG_TTL_SECONDS",
    "BUREAU_THROTTLE_KEY_PREFIX",
    "BUREAU_THROTTLE_TTL_SECONDS",
    # Phase 2
    "AuthContext",
    "JwtTokenHelper",
    "extract_bearer_token",
    "DEFAULT_LOCALE",
    "SUPPORTED_LOCALES",
    "parse_accept_language",
    "GuestWriteProtectionViolation",
    "enforce_guest_zero_write_policy",
    "parse_guest_session_header",
    "EdgeHeaderScrambler",
    "DiagnosticIngestionPacket",
    "DualPathRouter",
    "VaultStoragePacket",
    "BureauRefreshThrottledException",
    "BureauThrottleHook",
    "SlidingWindowRateLimiter",
    # Phase 3
    "VolatileMemoryCibilExtractor",
    "CibilDecryptionError",
    "CibilParseError",
    "CibilParsedReport",
    "ExtractedCreditCardTradeline",
    "ExtractedLoanTradeline",
    "CrossModuleHydrationService",
    "ManualScoreInput",
    "ProgressiveProfileInput",
    "FullCrossModuleHydrationPacket",
    "ProfileScreenHydration",
    "Tab4BCreditCardHydration",
    "Tab4ALoanDissection",
    "create_gateway_app",
    # Phase 4
    "RECOMMENDED_UTIL_PCT",
    "GUARDRAIL_UTIL_PCT",
    "CardUtilizationInput",
    "UtilizationMetrics",
    "MidCyclePrepaymentAdvice",
    "CardClosureAnalysis",
    "UtilizationEngine",
    "DEFAULT_APR",
    "GST_RATE_ON_INTEREST",
    "MIN_MAD_FLOOR_INR",
    "DISPLAY_CAP_MONTHS",
    "MADMonthlyScheduleEntry",
    "MADDebtTrapSimulationResult",
    "MADDebtTrapCalculator",
    "AnnualSpendVector",
    "CardRewardProfile",
    "CardRewardCalculationResult",
    "RewardEngine",
    "WaiverStatusEnum",
    "CardRecommendationCandidate",
    "CardEvaluationResult",
    "TierRoutingEngine",
    "KIWI_NEON_ANNUAL_FEE_INR",
    "KIWI_NEON_MIN_UPI_SPEND_INR",
    "KIWI_BASE_UPI_CASHBACK_RATE",
    "KIWI_NEON_UPI_CASHBACK_RATE",
    "KIWI_NEON_INCREMENTAL_RATE",
    "UserDevaluationAlert",
    "NewCardLaunchRecommendation",
    "DevaluationAndLaunchMatcher",
    # Phase 5
    "CardCatalogRepository",
    "CANONICAL_CARD_CATALOG",
    "AnchorCardProtectionOutput",
    "CategoryCapitalizationItem",
    "CreditHygieneAudit",
    "DeterministicFlagsInput",
    "ExistingCardInput",
    "ExistingPortfolioDiagnostics",
    "HowYourSpendsCapitalize",
    "KeepDowngradeCloseItem",
    "LLMOrchestratorContext",
    "MidCyclePrepaymentAdviceOutput",
    "RecommendedCardItem",
    "RecommendedCardMix",
    "RedemptionWisdom",
    "SpendCapitalizationOutput",
    "AlertSeverity",
    "LinterAlert",
    "LinterSecurityException",
    "LinterGroundingException",
    "LINTER_ALERT_AUDIT_LOG",
    "PostLLMOutputLinter",
    "lint_llm_output",
    "record_linter_alert",
    "SpendCapitalizationOrchestrator",
    "SYSTEM_PROMPTS",
    "get_system_prompt",
    # Phase 6
    "format_inr",
    "parse_inr",
    "BureauAggregatorAdapter",
    "BureauAuthRequiredException",
    "BureauSoftPullService",
    "RefreshWindowLockedException",
    "InstitutionalCohortDataBank",
    "InstitutionalDataBankETL",
    "PlatformConstraintViolation",
    "TierCohortMetrics",
    "enforce_platform_constraints",
    "create_gateway_app",
]
