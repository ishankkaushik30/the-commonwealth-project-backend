-- 02_pii_vault_schema.sql
-- Encrypted PII Vault (Zero AI Access)
-- Strictly isolated under Indian Data Sovereignty (ap-south-1 / Azure India Central)

CREATE SCHEMA IF NOT EXISTS pii_vault;

REVOKE ALL ON SCHEMA pii_vault FROM ai_analytics_role;
REVOKE ALL ON ALL TABLES IN SCHEMA pii_vault FROM ai_analytics_role;
ALTER DEFAULT PRIVILEGES IN SCHEMA pii_vault REVOKE ALL ON TABLES FROM ai_analytics_role;

-- 1. user_identity_ext
CREATE TABLE IF NOT EXISTS pii_vault.user_identity_ext (
    user_id UUID PRIMARY KEY,
    pan_encrypted BYTEA NOT NULL,
    pan_hash CHAR(64) NOT NULL,
    dob_encrypted BYTEA NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_user_identity_pan_hash 
    ON pii_vault.user_identity_ext (pan_hash);

-- 2. bureau_consent_ledger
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

CREATE INDEX IF NOT EXISTS idx_bureau_consent_user_purpose 
    ON pii_vault.bureau_consent_ledger (user_id, consent_purpose, granted_at DESC);

-- 3. bureau_raw_artifacts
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

CREATE INDEX IF NOT EXISTS idx_bureau_artifacts_user 
    ON pii_vault.bureau_raw_artifacts (user_id, bureau_source);

CREATE INDEX IF NOT EXISTS idx_bureau_artifacts_expiry 
    ON pii_vault.bureau_raw_artifacts (expires_at);

-- Grants
GRANT USAGE ON SCHEMA pii_vault TO vault_app_role;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA pii_vault TO vault_app_role;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA pii_vault TO vault_app_role;
