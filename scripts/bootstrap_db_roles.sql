-- Bootstrap Database Roles for getStarehe Multi-Tenant Architecture
-- Run once as postgres superuser during DB initialization

-- 1. Create Migration & DDL Owner Role
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'starehe_owner') THEN
        CREATE ROLE starehe_owner WITH LOGIN SUPERUSER PASSWORD 'starehe_owner_pass';
    END IF;
END $$;

-- 2. Create Application Runtime Role (Non-Owner, NOBYPASSRLS)
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'starehe_app') THEN
        CREATE ROLE starehe_app WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS PASSWORD 'starehe_app_pass';
    END IF;
END $$;

-- 3. Grant Permissions
GRANT CONNECT ON DATABASE starehe_db TO starehe_app;
GRANT USAGE ON SCHEMA public TO starehe_app;

-- Default permissions for all future tables created by owner
ALTER DEFAULT PRIVILEGES FOR ROLE starehe_owner IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO starehe_app;

ALTER DEFAULT PRIVILEGES FOR ROLE starehe_owner IN SCHEMA public
    GRANT USAGE, SELECT, UPDATE ON SEQUENCES TO starehe_app;

-- Grant permissions on existing tables/sequences
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO starehe_app;
GRANT USAGE, SELECT, UPDATE ON ALL SEQUENCES IN SCHEMA public TO starehe_app;
