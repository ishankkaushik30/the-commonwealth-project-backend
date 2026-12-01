-- 04_credit_diagnostics_schema.sql
-- Pseudonymized Credit Diagnostics Store (Safe for AI & Analytics)
-- Parent Legal Entity: J Qube Innovations Private Limited

CREATE SCHEMA IF NOT EXISTS credit_diagnostics;

-- 1. user_credit_profile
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

CREATE INDEX IF NOT EXISTS idx_user_credit_score 
    ON credit_diagnostics.user_credit_profile (credit_score);

-- 2. user_credit_cards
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

CREATE INDEX IF NOT EXISTS idx_user_cards_token 
    ON credit_diagnostics.user_credit_cards (anon_user_token);

CREATE INDEX IF NOT EXISTS idx_user_cards_catalog 
    ON credit_diagnostics.user_credit_cards (card_catalog_id);

CREATE INDEX IF NOT EXISTS idx_user_cards_billing_day 
    ON credit_diagnostics.user_credit_cards (billing_cycle_day);

-- 3. credit_hygiene_snapshots (Range Partitioned by month)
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

-- Range Partitions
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

-- Grants
GRANT USAGE ON SCHEMA credit_diagnostics TO ai_analytics_role;
GRANT SELECT ON ALL TABLES IN SCHEMA credit_diagnostics TO ai_analytics_role;
GRANT USAGE ON SCHEMA credit_diagnostics TO credit_engine_role;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA credit_diagnostics TO credit_engine_role;
