-- Migration: 001_initial_schema.sql
-- Description: Initial database schema for WinTestLab v7.0
-- Author: Database Administrator
-- Date: 2025-09-14
-- Version: 1.0.0

-- This migration creates the complete initial schema for WinTestLab v7.0
-- Run this migration to set up a fresh database installation

BEGIN TRANSACTION;

-- Enable SQLite optimizations
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

-- Record migration
INSERT INTO system_config (key, value, description, updated_at) 
VALUES (
    'migration_001_applied', 
    'true', 
    'Initial schema migration applied',
    CURRENT_TIMESTAMP
) ON CONFLICT(key) DO UPDATE SET 
    value = 'true',
    updated_at = CURRENT_TIMESTAMP;

-- Add schema version
INSERT INTO system_config (key, value, description, updated_at) 
VALUES (
    'schema_version', 
    '"1.0.0"', 
    'Database schema version',
    CURRENT_TIMESTAMP
) ON CONFLICT(key) DO UPDATE SET 
    value = '"1.0.0"',
    updated_at = CURRENT_TIMESTAMP;

COMMIT;

-- Note: The actual schema creation is handled by the SchemaManager class
-- This migration file serves as a record that the initial schema was applied