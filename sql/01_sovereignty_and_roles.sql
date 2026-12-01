-- 01_sovereignty_and_roles.sql
-- Indian Data Sovereignty & Role Isolation Baseline
-- Parent Legal Entity: J Qube Innovations Private Limited

CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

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
