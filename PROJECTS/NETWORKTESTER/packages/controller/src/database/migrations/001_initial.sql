-- Migration 001: Initial Schema
-- Creates all base tables for NetworkTester

-- This migration is idempotent (uses IF NOT EXISTS)

-- See schema.sql for full table definitions
-- This file applies the same schema for fresh installations

PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;
PRAGMA wal_autocheckpoint = 1000;

-- Schema version tracking
CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL DEFAULT (datetime('now')),
    description TEXT
);

-- Mark this migration as applied
INSERT OR IGNORE INTO schema_version (version, description)
VALUES (1, 'Initial schema with test_runs, port_results, metrics_stream, device_scans, device_status, interference_log, settings, retention_log');
