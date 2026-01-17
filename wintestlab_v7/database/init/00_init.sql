-- WinTestLab v7 Database Initialization Script
-- This script sets up the database with required extensions and initial configuration

\echo 'Initializing WinTestLab v7 database...'

-- Create database extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";
CREATE EXTENSION IF NOT EXISTS "pg_cron";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Set timezone
SET timezone = 'UTC';

-- Create application schemas
CREATE SCHEMA IF NOT EXISTS wintestlab;
CREATE SCHEMA IF NOT EXISTS archive;
CREATE SCHEMA IF NOT EXISTS audit;

-- Set search path
ALTER DATABASE wintestlab_v7 SET search_path = wintestlab, public;

-- Create application user roles (if not exists)
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'wintestlab_app') THEN
        CREATE ROLE wintestlab_app LOGIN;
    END IF;
    
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'wintestlab_readonly') THEN
        CREATE ROLE wintestlab_readonly LOGIN;
    END IF;
END$$;

-- Grant permissions
GRANT USAGE ON SCHEMA wintestlab TO wintestlab_app;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA wintestlab TO wintestlab_app;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA wintestlab TO wintestlab_app;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA wintestlab TO wintestlab_app;

-- Grant read-only permissions
GRANT USAGE ON SCHEMA wintestlab TO wintestlab_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA wintestlab TO wintestlab_readonly;

-- Set default privileges for future objects
ALTER DEFAULT PRIVILEGES IN SCHEMA wintestlab GRANT ALL ON TABLES TO wintestlab_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA wintestlab GRANT ALL ON SEQUENCES TO wintestlab_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA wintestlab GRANT EXECUTE ON FUNCTIONS TO wintestlab_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA wintestlab GRANT SELECT ON TABLES TO wintestlab_readonly;

\echo 'Database initialization complete.'