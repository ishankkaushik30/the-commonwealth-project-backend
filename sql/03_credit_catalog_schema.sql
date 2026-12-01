-- 03_credit_catalog_schema.sql
-- Credit Card Master Catalog, Devaluations & Launches
-- Parent Legal Entity: J Qube Innovations Private Limited

CREATE SCHEMA IF NOT EXISTS credit_catalog;

-- 1. card_catalog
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

CREATE INDEX IF NOT EXISTS idx_card_catalog_issuer 
    ON credit_catalog.card_catalog (issuer_bank);

CREATE INDEX IF NOT EXISTS idx_card_catalog_network 
    ON credit_catalog.card_catalog (network);

CREATE INDEX IF NOT EXISTS idx_card_catalog_upi 
    ON credit_catalog.card_catalog (is_upi_enabled) WHERE is_upi_enabled = TRUE;

-- 2. card_devaluation_events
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

CREATE INDEX IF NOT EXISTS idx_devaluation_events_card 
    ON credit_catalog.card_devaluation_events (card_catalog_id, effective_date DESC);

CREATE INDEX IF NOT EXISTS idx_devaluation_events_active 
    ON credit_catalog.card_devaluation_events (is_active_alert) WHERE is_active_alert = TRUE;

-- 3. new_card_launches
CREATE TABLE IF NOT EXISTS credit_catalog.new_card_launches (
    launch_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    card_catalog_id VARCHAR(64) NOT NULL REFERENCES credit_catalog.card_catalog(card_catalog_id) ON DELETE CASCADE,
    launch_date DATE NOT NULL,
    early_bird_perks TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_new_launches_card_date 
    ON credit_catalog.new_card_launches (card_catalog_id, launch_date DESC);

-- Grants
GRANT USAGE ON SCHEMA credit_catalog TO ai_analytics_role;
GRANT SELECT ON ALL TABLES IN SCHEMA credit_catalog TO ai_analytics_role;
GRANT USAGE ON SCHEMA credit_catalog TO credit_engine_role;
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA credit_catalog TO credit_engine_role;
