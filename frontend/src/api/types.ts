/**
 * The Wealth Project — TypeScript Contracts & API Type Definitions
 * Parent Legal Entity: J Qube Innovations Private Limited
 */

export type SessionMode = 'guest' | 'authenticated';
export type SupportedLocale = 'en' | 'hi' | 'hinglish';

export interface ApiLogEntry {
  id: string;
  timestamp: string;
  method: string;
  url: string;
  status: number;
  durationMs: number;
  isSlaExceeded: boolean; // Flagged if > 2500ms SLA
  requestHeaders: Record<string, string>;
  requestBody?: any;
  responseHeaders: Record<string, string>;
  responseBody?: any;
}

// -----------------------------------------------------------------------------
// 1. Onboarding Gate & Sanity Pledge
// -----------------------------------------------------------------------------
export interface ConvictionTableData {
  income_tier: string;
  target_spend_profile: string;
  typical_annual_spend_inr: number;
  expected_annual_net_benefit_inr: number;
  effective_return_rate_pct: number;
  capitalization_highlights: string[];
  luxury_multiplier_examples: string[];
}

export interface OnboardingGateResponse {
  status: string;
  income_tier: string;
  conviction_table: ConvictionTableData;
  sanity_rules: string[];
  sanity_pledge_ack: boolean;
  sanity_pledge_ack_at?: string | null;
  pledge_version: 'TWP_30_50_V1';
}

export interface SanityPledgeRequest {
  acknowledged: boolean;
  pledge_version: 'TWP_30_50_V1';
}

// -----------------------------------------------------------------------------
// 2. MAD (Minimum Amount Due) Debt Trap Calculator
// -----------------------------------------------------------------------------
export interface MadDebtTrapRequest {
  statement_balance_inr: number;
  apr_pct: number;
  monthly_mad_pct?: number;
  min_mad_floor?: number;
  monthly_new_spends?: number;
}

export interface MadDebtTrapResponse {
  status: string;
  statement_balance_inr: number;
  apr_pct: number;
  monthly_mad_pct?: number;
  months_to_clear: number;
  total_interest_and_gst_lost_inr: number;
  total_interest_inr: number;
  total_gst_inr: number;
  total_cash_paid_inr: number;
  remaining_balance_at_cap_inr: number;
  capped_at_60_months?: boolean;
  is_display_capped?: boolean;
  tad_interest_cost_inr: number;
  debt_trap_multiplier?: number;
  cost_multiplier_vs_tad?: number;
  fiduciary_guidance?: string;
}

// -----------------------------------------------------------------------------
// 2b. Utilization & Card Closure Engine Models (Section 6.1 & 6.4)
// -----------------------------------------------------------------------------
export interface CardUtilizationInputItem {
  card_id: string;
  credit_limit: number;
  current_outstanding: number;
}

export interface UtilizationEngineResponse {
  status: string;
  metrics: {
    total_limit_inr: number;
    total_outstanding_inr: number;
    utilization_pct: number;
    utilization_zone: 'GREEN_OPTIMAL' | 'AMBER_WARNING' | 'RED_BREACH';
    paydown_for_30_pct_inr: number;
    paydown_for_50_pct_inr: number;
  };
  mid_cycle_prepayment: {
    prepayment_required: boolean;
    prepayment_amount_inr: number;
    threshold_30_pct_inr: number;
    recommended_payment_day: number;
    advisory_message: string;
  };
}

export interface CardClosureEngineResponse {
  status: string;
  analysis: {
    card_id: string;
    can_close: boolean;
    rejection_reason?: string | null;
    post_closure_limit_inr: number;
    post_closure_utilization_pct: number;
    post_closure_zone: 'GREEN_OPTIMAL' | 'AMBER_WARNING' | 'RED_BREACH';
    is_anchor_card: boolean;
    advisory_message: string;
  };
}

// -----------------------------------------------------------------------------
// 3. Profile Credit Score Endpoints
// -----------------------------------------------------------------------------
export interface ManualCreditScoreRequest {
  score: number;
  score_date?: string;
  dpdp_consent: boolean;
}

export interface SoftPullInitiateRequest {
  pan_number: string;
  date_of_birth: string; // YYYY-MM-DD
  dpdp_consent_version: string;
  consent_granted: boolean;
}

export interface SoftPullInitiateResponse {
  status: string;
  reference_id: string;
  message: string;
  otp_sent_to_masked_mobile: string;
  expires_in_seconds: number;
}

export interface SoftPullVerifyRequest {
  reference_id: string;
  otp_code: string;
  bureau_session_id?: string;
  otp?: string;
}

export interface SoftPullVerifyResponse {
  status: string;
  user_id: string;
  credit_score: number;
  active_cards_count: number;
  active_loans_count: number;
  total_credit_limit: number;
  total_outstanding: number;
  utilization_pct: number;
  next_api_refresh_at: string;
}

// -----------------------------------------------------------------------------
// 4. Card Catalog
// -----------------------------------------------------------------------------
export interface CardCatalogItem {
  card_id: string;
  card_name: string;
  bank_name: string;
  card_network: string;
  income_tier_min: string;
  annual_fee_inr: number;
  reward_currency_type: string;
  base_reward_rate_pct: number;
  is_rupay_upi: boolean;
  domestic_lounges_per_year: number;
  intl_lounges_per_year: number;
  is_active: boolean;
}

// -----------------------------------------------------------------------------
// 5. Holdings & User Spend Profile
// -----------------------------------------------------------------------------
export interface SpendCategoryVector {
  groceries: number;
  dining_food_delivery: number;
  flights_hotels: number;
  upi_offline: number;
  utilities_bills: number;
  online_shopping: number;
  fuel: number;
  entertainment_movies: number;
  rent: number;
  education: number;
  government_tax: number;
  wallet_reloads: number;
  international: number;
  others: number;
}

export interface UserHoldingsCardInput {
  card_id: string;
  credit_limit: number;
  current_outstanding: number;
  is_oldest_card?: boolean;
  opened_month_year?: string;
}

export interface UserHoldingsPayload {
  has_no_credit_cards: boolean;
  monthly_income: number;
  monthly_spends: SpendCategoryVector;
  existing_cards: UserHoldingsCardInput[];
  recent_hard_inquiries_6m?: number;
}

// -----------------------------------------------------------------------------
// 6. Portfolio Analyze (LLM Orchestration + Deterministic Guardrails)
// -----------------------------------------------------------------------------
export interface AnalyzePortfolioRequest {
  monthly_income: number;
  monthly_spends: SpendCategoryVector;
  existing_cards: UserHoldingsCardInput[];
  recent_hard_inquiries_6m?: number;
  preferred_language?: 'EN' | 'HI' | 'HINGLISH';
}

export interface RecommendedCardItem {
  card_id?: string;
  card_catalog_id?: string;
  card_name: string;
  bank_name?: string;
  issuer_bank?: string;
  role?: string;
  why_recommended?: string;
  justification?: string;
  projected_net_value_inr?: number;
  net_roi_inr?: number;
  annual_fee_inr?: number;
  effective_return_rate_pct?: number;
  err_pct?: number;
  reward_currency?: string;
  is_rupay_upi?: boolean;
  luxury_value_inr?: number;
  fee_waived?: boolean;
  waiver_reason?: string;
}

export interface CategoryCapitalizationItem {
  category: string;
  monthly_spend_inr: number;
  recommended_card: string;
  expected_earn_rate_pct: number;
  annual_benefit_inr: number;
}

export interface HowYourSpendsCapitalizeData {
  primary_spend_driver?: string;
  capitalization_strategy?: string;
  category_breakdown?: CategoryCapitalizationItem[];
  unclaimed_annual_value_inr?: number;
  cash_debit_baseline_inr?: number;
  luxury_value_inr?: number;
  net_roi_inr?: number;
  effective_reward_rate_pct?: number;
}

export interface RedemptionWisdomData {
  recommended_strategy: string;
  high_value_partners?: string[];
  low_value_warning?: string;
}

export interface KeepDowngradeCloseItem {
  card_id: string;
  card_catalog_id?: string | null;
  card_name: string;
  action: 'KEEP' | 'DOWNGRADE' | 'CONSIDER_CLOSE' | 'KEEP_ANCHOR' | 'KEEP_OPTIMIZE' | 'REQUEST_LTF_DOWNGRADE';
  rationale: string;
  safe_to_close?: boolean;
}

export interface ExistingPortfolioDiagnosticsData {
  is_blank_portfolio: boolean;
  active_card_count?: number;
  overlap_and_fee_leakage?: string | string[];
  cards_flagged_for_closure?: string[];
  keep_downgrade_close_matrix?: KeepDowngradeCloseItem[];
}

export interface CreditHygieneAuditData {
  utilization_pct: number;
  combined_utilization_pct?: number;
  utilization_zone: 'GREEN_OPTIMAL' | 'AMBER_WARNING' | 'RED_BREACH';
  utilization_guidance?: string;
  score_assessment?: string;
  recent_inquiries_assessment?: string;
  aggregate_credit_limit_inr?: number;
  total_credit_limit_inr?: number;
  aggregate_outstanding_inr?: number;
  total_outstanding_inr?: number;
  paydown_for_30_pct_inr?: number;
  paydown_for_50_pct_inr?: number;
}

export interface MidCyclePrepaymentAdviceData {
  is_triggered?: boolean;
  recommended_prepayment_date?: string | null;
  recommended_payment_day?: number;
  prepayment_amount_inr?: number;
  guidance?: string;
  advisory_message?: string;
}

export interface AnchorCardProtectionData {
  oldest_card_id?: string | null;
  guidance?: string;
  never_close_warning?: string;
  account_age_years?: number;
  opened_month_year?: string;
  activity_reminder?: string;
}

export interface DevaluationAlertItem {
  card_id?: string;
  card_name?: string;
  severity?: 'HIGH' | 'MEDIUM' | 'LOW';
  summary?: string;
  pivot_advice?: string;
}

export interface ComplianceVerificationData {
  zero_pii_leaks: boolean;
  catalog_grounded_ids: boolean;
  utilization_guardrail_compliant: boolean;
  linter_warnings?: string[];
  audit_timestamp?: string;
}

export interface SpendCapitalizationOutput {
  monthly_income_tier: string;
  headline_summary: string;
  credit_hygiene_audit: CreditHygieneAuditData;
  mid_cycle_prepayment_advice?: MidCyclePrepaymentAdviceData | string;
  anchor_card_protection?: AnchorCardProtectionData | string;
  sanity_reminders?: string[];
  how_your_spends_capitalize?: HowYourSpendsCapitalizeData | string[];
  redemption_wisdom?: RedemptionWisdomData | string;
  recommended_card_mix: {
    mandatory_rupay_upi_card: RecommendedCardItem;
    core_and_luxury_cards: RecommendedCardItem[];
  };
  existing_portfolio_diagnostics: ExistingPortfolioDiagnosticsData;
  devaluation_alerts?: DevaluationAlertItem[];
  compliance_verification?: ComplianceVerificationData;
  deterministic_flags?: {
    utilization_pct: number;
    utilization_zone: string;
    prepayment_required: boolean;
    prepayment_amount_inr: number;
    inquiry_cooldown_active: boolean;
  };
}

export interface AnalyzePortfolioResponse {
  status?: string;
  analysis?: SpendCapitalizationOutput;
  // If returned top-level:
  monthly_income_tier?: string;
  headline_summary?: string;
  credit_hygiene_audit?: CreditHygieneAuditData;
  mid_cycle_prepayment_advice?: MidCyclePrepaymentAdviceData | string;
  anchor_card_protection?: AnchorCardProtectionData | string;
  sanity_reminders?: string[];
  how_your_spends_capitalize?: HowYourSpendsCapitalizeData | string[];
  redemption_wisdom?: RedemptionWisdomData | string;
  recommended_card_mix?: {
    mandatory_rupay_upi_card: RecommendedCardItem;
    core_and_luxury_cards: RecommendedCardItem[];
  };
  existing_portfolio_diagnostics?: ExistingPortfolioDiagnosticsData;
}
