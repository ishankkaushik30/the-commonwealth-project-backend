"""
The Wealth Project - LLM Orchestrator & Output Linter Package
Parent Legal Entity: J Qube Innovations Private Limited
Phase 5: Tab 4B Spend & Earn Intelligence Orchestrator
"""

from src.orchestrator.contracts import (
    AnchorCardProtectionOutput,
    CardSimulationSummary,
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
)
from src.orchestrator.linter import (
    AlertSeverity,
    LINTER_ALERT_AUDIT_LOG,
    LinterAlert,
    LinterGroundingException,
    LinterSecurityException,
    PostLLMOutputLinter,
    lint_llm_output,
    record_linter_alert,
)
from src.orchestrator.llm_client import build_env_llm_client, has_configured_llm_key
from src.orchestrator.orchestrator import SpendCapitalizationOrchestrator
from src.orchestrator.system_prompt import SYSTEM_PROMPTS, get_system_prompt

__all__ = [
    # Contracts
    "AnchorCardProtectionOutput",
    "CardSimulationSummary",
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
    # Linter
    "AlertSeverity",
    "LinterAlert",
    "LinterSecurityException",
    "LinterGroundingException",
    "LINTER_ALERT_AUDIT_LOG",
    "PostLLMOutputLinter",
    "lint_llm_output",
    "record_linter_alert",
    # Orchestrator & LLM Client
    "SpendCapitalizationOrchestrator",
    "build_env_llm_client",
    "has_configured_llm_key",
    # Prompts
    "SYSTEM_PROMPTS",
    "get_system_prompt",
]
