
-- ======================================================================================
-- THE WEALTH PROJECT (Parent Legal Entity: J Qube Innovations Private Limited)
-- Phase 1: Foundation, Indian Data Sovereignty & PostgreSQL Partitioned Schemas
-- Modules: Profile Credit Score (CIBIL) Extension & Tab 4B: Credit Card Intelligence
-- ======================================================================================

-- Enforce Data Sovereignty and Target Availability Zone:
-- Cloud Targets: AWS ap-south-1 (Mumbai) / ap-south-2 (Hyderabad) | Azure India Central
-- Compliance: Digital Personal Data Protection Act (DPDP), RBI Master Directions & ISO 27001
-- Security Baseline: AES-256-GCM at rest, TLS 1.3 in transit, strict PII isolation

-- --------------------------------------------------------------------------------------
-- 0. EXTENSIONS & ROLE ISOLATION
-- --------------------------------------------------------------------------------------

CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Role Definitions for Strict PII Vault Isolation
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'vault_app_role') THEN
        CREATE ROLE vault_app_role WITH NOINHERIT LOGIN;
    END IF;
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'ai_analytics_role') THEN
        CREATE ROLE ai_analytics_role WITH NOINHERIT LOGIN;
    END IF;
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'credit_engine_role') THEN
        CREATE ROLE credit_engine_role WITH NOINHERIT LOGIN;
    END IF;
END $$;

-- --------------------------------------------------------------------------------------
-- 1. SCHEMA: pii_vault (Zero AI Access)
-- Dedicated encrypted vault storing sensitive PII & Bureau artifacts. Zero LLM/AI visibility.
-- --------------------------------------------------------------------------------------
CREATE SCHEMA IF NOT EXISTS pii_vault;

-- Enforce REVOKE for AI/LLM role on pii_vault
REVOKE ALL ON SCHEMA pii_vault FROM ai_analytics_role;
REVOKE ALL ON ALL TABLES IN SCHEMA pii_vault FROM ai_analytics_role;
ALTER DEFAULT PRIVILEGES IN SCHEMA pii_vault REVOKE ALL ON TABLES FROM ai_analytics_role;

-- 1.1 user_identity_ext
CREATE TABLE IF NOT EXISTS pii_vault.user_identity_ext (
    user_id UUID PRIMARY KEY,
    pan_encrypted BYTEA NOT NULL,
    pan_hash CHAR(64) NOT NULL,
    dob_encrypted BYTEA NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE pii_vault.user_identity_ext IS 
'Encrypted identity store. Zero AI/LLM access. Stores AES-256-GCM encrypted PAN (^[A-Z]{5}[0-9]{4}[A-Z]{1}$) and DOB with salted SHA-256 PAN hash for deduplication.';

COMMENT ON COLUMN pii_vault.user_identity_ext.pan_encrypted IS 'AES-256-GCM encrypted Indian Income Tax Permanent Account Number (PAN).';
COMMENT ON COLUMN pii_vault.user_identity_ext.pan_hash IS 'Salted SHA-256 hash of normalized PAN for O(1) deduplication lookup without decryption.';
COMMENT ON COLUMN pii_vault.user_identity_ext.dob_encrypted IS 'AES-256-GCM encrypted Date of Birth in YYYY-MM-DD format.';

CREATE UNIQUE INDEX IF NOT EXISTS idx_user_identity_pan_hash 
    ON pii_vault.user_identity_ext (pan_hash);

-- 1.2 bureau_consent_ledger
CREATE TABLE IF NOT EXISTS pii_vault.bureau_consent_ledger (
    consent_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    consent_purpose VARCHAR(32) NOT NULL,
    consent_text_version VARCHAR(64) NOT NULL,
    consent_granted BOOLEAN NOT NULL,
    ip_address_masked VARCHAR(45),
    granted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    revoked_at TIMESTAMPTZ,
    CONSTRAINT chk_consent_purpose CHECK (
        consent_purpose IN ('CIBIL_PDF_PARSE', 'BUREAU_SOFT_PULL', 'SMS_PARSE', 'EMAIL_PARSE')
    )
);

COMMENT ON TABLE pii_vault.bureau_consent_ledger IS 
'DPDP Act compliant immutable audit ledger of bureau and communication parsing consent grants and revocations.';

CREATE INDEX IF NOT EXISTS idx_bureau_consent_user_purpose 
    ON pii_vault.bureau_consent_ledger (user_id, consent_purpose, granted_at DESC);

-- 1.3 bureau_raw_artifacts
CREATE TABLE IF NOT EXISTS pii_vault.bureau_raw_artifacts (
    artifact_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    bureau_source VARCHAR(32) NOT NULL,
    raw_payload_encrypted BYTEA NOT NULL,
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT chk_bureau_source CHECK (
        bureau_source IN ('CIBIL_PDF', 'CIBIL_DTC', 'EXPERIAN_3PP', 'CRIF_3PP')
    )
);

COMMENT ON TABLE pii_vault.bureau_raw_artifacts IS 
'Raw encrypted bureau responses (PDFs, JSON, XML payloads) stored with TTL for statutory DPDP compliance. Zero AI access.';

CREATE INDEX IF NOT EXISTS idx_bureau_artifacts_user 
    ON pii_vault.bureau_raw_artifacts (user_id, bureau_source);

CREATE INDEX IF NOT EXISTS idx_bureau_artifacts_expiry 
    ON pii_vault.bureau_raw_artifacts (expires_at);


-- --------------------------------------------------------------------------------------
-- 2. SCHEMA: credit_catalog
-- Canonical Indian Credit Card Catalog, Devaluation Tracker & New Launches
-- --------------------------------------------------------------------------------------
CREATE SCHEMA IF NOT EXISTS credit_catalog;

-- 2.1 card_catalog
CREATE TABLE IF NOT EXISTS credit_catalog.card_catalog (
    card_catalog_id VARCHAR(64) PRIMARY KEY,
    issuer_bank VARCHAR(64) NOT NULL,
    card_name VARCHAR(128) NOT NULL,
    network VARCHAR(16) NOT NULL,
    is_upi_enabled BOOLEAN NOT NULL DEFAULT FALSE,
    is_lifetime_free BOOLEAN NOT NULL DEFAULT FALSE,
    is_secured_fd_backed BOOLEAN NOT NULL DEFAULT FALSE,
    is_invite_only BOOLEAN NOT NULL DEFAULT FALSE,
    min_income_tier VARCHAR(32) NOT NULL,
    target_segments TEXT[] NOT NULL DEFAULT '{}',
    joining_fee_inr NUMERIC(10,2) NOT NULL DEFAULT 0.00,
    annual_fee_inr NUMERIC(10,2) NOT NULL DEFAULT 0.00,
    fee_waiver_spend_inr NUMERIC(12,2),
    relationship_waiver_rule TEXT,
    renewal_benefit_val_inr NUMERIC(10,2),
    reward_currency_type VARCHAR(32) NOT NULL,
    category_earn_rules JSONB NOT NULL DEFAULT '{}'::jsonb,
    exclusions JSONB NOT NULL DEFAULT '{}'::jsonb,
    milestone_rules JSONB NOT NULL DEFAULT '[]'::jsonb,
    transfer_partners JSONB NOT NULL DEFAULT '[]'::jsonb,
    lounge_access_rules JSONB NOT NULL DEFAULT '{}'::jsonb,
    addon_card_benefits TEXT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    last_verified_at TIMESTAMPTZ,
    CONSTRAINT chk_network CHECK (
        network IN ('RUPAY', 'VISA', 'MASTERCARD', 'AMEX', 'DINERS')
    ),
    CONSTRAINT chk_min_income_tier CHECK (
        min_income_tier IN (
            'TIER_1_UP_TO_20K',
            'TIER_2_20K_TO_50K',
            'TIER_3_50K_TO_1L',
            'TIER_4_1L_TO_3L',
            'TIER_5_3L_PLUS'
        )
    ),
    CONSTRAINT chk_reward_currency_type CHECK (
        reward_currency_type IN ('DIRECT_CASHBACK', 'REWARD_POINTS', 'MILES')
    )
);

COMMENT ON TABLE credit_catalog.card_catalog IS 
'Master catalog of Indian credit cards featuring reward rates, milestones, lounges, fee waivers, and UPI enablement.';

CREATE INDEX IF NOT EXISTS idx_card_catalog_issuer 
    ON credit_catalog.card_catalog (issuer_bank);

CREATE INDEX IF NOT EXISTS idx_card_catalog_network 
    ON credit_catalog.card_catalog (network);

CREATE INDEX IF NOT EXISTS idx_card_catalog_upi 
    ON credit_catalog.card_catalog (is_upi_enabled) WHERE is_upi_enabled = TRUE;

-- 2.2 card_devaluation_events
CREATE TABLE IF NOT EXISTS credit_catalog.card_devaluation_events (
    event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    card_catalog_id VARCHAR(64) NOT NULL REFERENCES credit_catalog.card_catalog(card_catalog_id) ON DELETE CASCADE,
    effective_date DATE NOT NULL,
    severity VARCHAR(16) NOT NULL,
    change_type VARCHAR(32) NOT NULL,
    old_rule TEXT NOT NULL,
    new_rule TEXT NOT NULL,
    impact_summary TEXT NOT NULL,
    is_active_alert BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_devaluation_severity CHECK (
        severity IN ('HIGH', 'MEDIUM', 'LOW')
    ),
    CONSTRAINT chk_devaluation_change_type CHECK (
        change_type IN ('REWARD_CAP', 'TRANSFER_RATIO_CUT', 'LOUNGE_SPEND_GATE', 'EXCLUSION_ADDED', 'FEE_HIKE')
    )
);

COMMENT ON TABLE credit_catalog.card_devaluation_events IS 
'Devaluation and terms alteration tracker alerting users to cuts in reward rates, lounge gates, or exclusions.';

CREATE INDEX IF NOT EXISTS idx_devaluation_events_card 
    ON credit_catalog.card_devaluation_events (card_catalog_id, effective_date DESC);

CREATE INDEX IF NOT EXISTS idx_devaluation_events_active 
    ON credit_catalog.card_devaluation_events (is_active_alert) WHERE is_active_alert = TRUE;

-- 2.3 new_card_launches
CREATE TABLE IF NOT EXISTS credit_catalog.new_card_launches (
    launch_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    card_catalog_id VARCHAR(64) NOT NULL REFERENCES credit_catalog.card_catalog(card_catalog_id) ON DELETE CASCADE,
    launch_date DATE NOT NULL,
    early_bird_perks TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE credit_catalog.new_card_launches IS 
'Registry of newly launched credit cards and promotional early-bird welcome benefits.';

CREATE INDEX IF NOT EXISTS idx_new_launches_card_date 
    ON credit_catalog.new_card_launches (card_catalog_id, launch_date DESC);


-- --------------------------------------------------------------------------------------
-- 3. SCHEMA: credit_diagnostics (Pseudonymized Store — Safe for AI & Analytics)
-- Pseudonymized operational store. Safe for AI recommendation engines & Tab 4B intelligence.
-- --------------------------------------------------------------------------------------
CREATE SCHEMA IF NOT EXISTS credit_diagnostics;

-- 3.1 user_credit_profile
CREATE TABLE IF NOT EXISTS credit_diagnostics.user_credit_profile (
    anon_user_token UUID PRIMARY KEY,
    monthly_income_tier VARCHAR(32) NOT NULL,
    banking_rel_tier VARCHAR(32) NOT NULL DEFAULT 'STANDARD',
    credit_score SMALLINT,
    score_source VARCHAR(32),
    score_fetched_at TIMESTAMPTZ,
    next_api_refresh_at TIMESTAMPTZ,
    recent_hard_inquiries_6m SMALLINT NOT NULL DEFAULT 0,
    has_no_credit_cards BOOLEAN NOT NULL DEFAULT FALSE,
    sanity_pledge_ack BOOLEAN NOT NULL DEFAULT FALSE,
    sanity_pledge_ack_at TIMESTAMPTZ,
    monthly_spend_profile JSONB NOT NULL DEFAULT '{}'::jsonb,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_banking_rel_tier CHECK (
        banking_rel_tier IN ('STANDARD', 'PREMIER', 'BURGUNDY', 'PRIVATE_WEALTH')
    ),
    CONSTRAINT chk_credit_score_range CHECK (
        credit_score IS NULL OR (credit_score >= 300 AND credit_score <= 900)
    ),
    CONSTRAINT chk_score_source CHECK (
        score_source IS NULL OR score_source IN (
            'CIBIL_PDF', 'CIBIL_DTC', 'EXPERIAN_3PP', 'CRIF_3PP', 'UNVERIFIED_SELF_DECLARED'
        )
    ),
    CONSTRAINT chk_hard_inquiries_non_negative CHECK (
        recent_hard_inquiries_6m >= 0
    )
);

COMMENT ON TABLE credit_diagnostics.user_credit_profile IS 
'Pseudonymized user credit diagnostic profile. anon_user_token is a one-way salt-hashed token. Safe for LLM analytics.';

CREATE INDEX IF NOT EXISTS idx_user_credit_score 
    ON credit_diagnostics.user_credit_profile (credit_score);

-- 3.2 user_credit_cards
CREATE TABLE IF NOT EXISTS credit_diagnostics.user_credit_cards (
    user_card_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    anon_user_token UUID NOT NULL REFERENCES credit_diagnostics.user_credit_profile(anon_user_token) ON DELETE CASCADE,
    card_catalog_id VARCHAR(64) REFERENCES credit_catalog.card_catalog(card_catalog_id) ON DELETE SET NULL,
    custom_card_label VARCHAR(128),
    ingestion_source VARCHAR(32) NOT NULL,
    credit_limit_inr NUMERIC(12,2) NOT NULL,
    current_outstanding_inr NUMERIC(12,2) NOT NULL DEFAULT 0.00,
    billing_cycle_day SMALLINT,
    opened_month_year DATE NOT NULL,
    actual_annual_fee_inr NUMERIC(10,2) NOT NULL DEFAULT 0.00,
    reward_points_balance INTEGER NOT NULL DEFAULT 0,
    is_anchor_oldest BOOLEAN NOT NULL DEFAULT FALSE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_ingestion_source CHECK (
        ingestion_source IN ('BUREAU_TRADELINE', 'CIBIL_PDF', 'SMS', 'EMAIL', 'MANUAL')
    ),
    CONSTRAINT chk_credit_limit_positive CHECK (
        credit_limit_inr > 0
    ),
    CONSTRAINT chk_outstanding_non_negative CHECK (
        current_outstanding_inr >= 0
    ),
    CONSTRAINT chk_billing_cycle_day CHECK (
        billing_cycle_day IS NULL OR (billing_cycle_day >= 1 AND billing_cycle_day <= 31)
    ),
    CONSTRAINT chk_reward_points_non_negative CHECK (
        reward_points_balance >= 0
    )
);

COMMENT ON TABLE credit_diagnostics.user_credit_cards IS 
'Active and historic credit cards linked to the pseudonymized user profile for Tab 4B Spend & Earn intelligence.';

CREATE INDEX IF NOT EXISTS idx_user_cards_token 
    ON credit_diagnostics.user_credit_cards (anon_user_token);

CREATE INDEX IF NOT EXISTS idx_user_cards_catalog 
    ON credit_diagnostics.user_credit_cards (card_catalog_id);

CREATE INDEX IF NOT EXISTS idx_user_cards_billing_day 
    ON credit_diagnostics.user_credit_cards (billing_cycle_day);

-- 3.3 credit_hygiene_snapshots (RANGE Partitioned by snapshot_month)
CREATE TABLE IF NOT EXISTS credit_diagnostics.credit_hygiene_snapshots (
    snapshot_id UUID NOT NULL DEFAULT gen_random_uuid(),
    anon_user_token UUID NOT NULL,
    snapshot_month DATE NOT NULL,
    monthly_income_tier VARCHAR(32) NOT NULL,
    total_limit_inr NUMERIC(14,2) NOT NULL,
    total_outstanding_inr NUMERIC(14,2) NOT NULL,
    utilization_pct NUMERIC(5,2) NOT NULL,
    utilization_zone VARCHAR(16) NOT NULL,
    active_card_count SMALLINT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT pk_credit_hygiene_snapshots PRIMARY KEY (snapshot_id, snapshot_month),
    CONSTRAINT chk_utilization_zone CHECK (
        utilization_zone IN ('GREEN_OPTIMAL', 'AMBER_WARNING', 'RED_BREACH')
    ),
    CONSTRAINT chk_active_cards_non_negative CHECK (
        active_card_count >= 0
    ),
    CONSTRAINT chk_snapshot_month_day CHECK (
        snapshot_month = DATE_TRUNC('month', snapshot_month)::DATE
    )
) PARTITION BY RANGE (snapshot_month);

COMMENT ON TABLE credit_diagnostics.credit_hygiene_snapshots IS 
'Monthly partitioned credit utilization snapshots tracking hygiene trends (Green <=30%, Amber 30-50%, Red >50%).';

-- Partitions for 2026 (Local time aligned with 2026-11)
CREATE TABLE IF NOT EXISTS credit_diagnostics.credit_hygiene_snapshots_hist 
    PARTITION OF credit_diagnostics.credit_hygiene_snapshots 
    FOR VALUES FROM (MINVALUE) TO ('2026-01-01');

CREATE TABLE IF NOT EXISTS credit_diagnostics.credit_hygiene_snapshots_2026_q1 
    PARTITION OF credit_diagnostics.credit_hygiene_snapshots 
    FOR VALUES FROM ('2026-01-01') TO ('2026-04-01');

CREATE TABLE IF NOT EXISTS credit_diagnostics.credit_hygiene_snapshots_2026_q2 
    PARTITION OF credit_diagnostics.credit_hygiene_snapshots 
    FOR VALUES FROM ('2026-04-01') TO ('2026-07-01');

CREATE TABLE IF NOT EXISTS credit_diagnostics.credit_hygiene_snapshots_2026_q3 
    PARTITION OF credit_diagnostics.credit_hygiene_snapshots 
    FOR VALUES FROM ('2026-07-01') TO ('2026-10-01');

CREATE TABLE IF NOT EXISTS credit_diagnostics.credit_hygiene_snapshots_2026_q4 
    PARTITION OF credit_diagnostics.credit_hygiene_snapshots 
    FOR VALUES FROM ('2026-10-01') TO ('2027-01-01');

CREATE TABLE IF NOT EXISTS credit_diagnostics.credit_hygiene_snapshots_future 
    PARTITION OF credit_diagnostics.credit_hygiene_snapshots 
    FOR VALUES FROM ('2027-01-01') TO (MAXVALUE);

CREATE INDEX IF NOT EXISTS idx_snapshots_token_month 
    ON credit_diagnostics.credit_hygiene_snapshots (anon_user_token, snapshot_month DESC);

-- --------------------------------------------------------------------------------------
-- 4. GRANTS & ACCESS CONTROL POLICIES
-- --------------------------------------------------------------------------------------
-- vault_app_role: Exclusive full CRUD on pii_vault
GRANT USAGE ON SCHEMA pii_vault TO vault_app_role;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA pii_vault TO vault_app_role;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA pii_vault TO vault_app_role;

-- ai_analytics_role: Read-only on credit_catalog and credit_diagnostics, ZERO access to pii_vault
GRANT USAGE ON SCHEMA credit_catalog TO ai_analytics_role;
GRANT SELECT ON ALL TABLES IN SCHEMA credit_catalog TO ai_analytics_role;
GRANT USAGE ON SCHEMA credit_diagnostics TO ai_analytics_role;
GRANT SELECT ON ALL TABLES IN SCHEMA credit_diagnostics TO ai_analytics_role;

-- credit_engine_role: Operational access to credit_catalog and credit_diagnostics
GRANT USAGE ON SCHEMA credit_catalog TO credit_engine_role;
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA credit_catalog TO credit_engine_role;
GRANT USAGE ON SCHEMA credit_diagnostics TO credit_engine_role;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA credit_diagnostics TO credit_engine_role;
