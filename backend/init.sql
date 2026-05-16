-- Quorum PostgreSQL initialization script
-- Run on first database setup

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- RLS function for org-level data isolation
CREATE OR REPLACE FUNCTION app.current_org_id() RETURNS UUID AS $$
  SELECT NULLIF(current_setting('app.current_org_id', true), '')::UUID;
$$ LANGUAGE SQL STABLE;

-- Grant permissions
GRANT USAGE ON SCHEMA public TO quorum;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO quorum;
