-- Quorum Database Initialization Script
-- Run: psql -U quorum -d quorum -f init_db.sql

CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- RLS functions
CREATE OR REPLACE FUNCTION quorum.set_current_org_id(org_id uuid)
RETURNS void AS $$
BEGIN
    PERFORM set_config('app.current_org_id', org_id::text, false);
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION quorum.current_org_id()
RETURNS uuid AS $$
BEGIN
    RETURN current_setting('app.current_org_id')::uuid;
EXCEPTION WHEN OTHERS THEN
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

-- Updated_at trigger (shared)
CREATE OR REPLACE FUNCTION quorum.update_updated_at_column()
RETURNS trigger AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Audit log trigger
CREATE OR REPLACE FUNCTION quorum.audit_log_trigger()
RETURNS trigger AS $$
BEGIN
    INSERT INTO audit_log (org_id, user_id, action, resource_type, resource_id, metadata_)
    VALUES (
        COALESCE(NEW.org_id, current_org_id()),
        NULL,
        TG_OP,
        TG_TABLE_NAME,
        NEW.id::text,
        '{}'::json
    );
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
