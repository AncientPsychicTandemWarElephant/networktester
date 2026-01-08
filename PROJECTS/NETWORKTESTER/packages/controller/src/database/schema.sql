-- NetworkTester Database Schema
-- SQLite 3.x with WAL mode
-- Version: 1.0.0

-- Enable foreign keys and WAL mode
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;
PRAGMA wal_autocheckpoint = 1000;

-- Test Runs table
-- Stores all test sessions (production, load, interference, network scan)
CREATE TABLE IF NOT EXISTS test_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_type TEXT NOT NULL CHECK (test_type IN ('production', 'network_scan', 'load', 'interference')),
    started_at TEXT NOT NULL DEFAULT (datetime('now')),
    completed_at TEXT,
    status TEXT NOT NULL DEFAULT 'running' CHECK (status IN ('running', 'completed', 'failed', 'cancelled')),
    overall_result TEXT CHECK (overall_result IN ('pass', 'fail', NULL)),
    config_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_test_runs_type ON test_runs(test_type);
CREATE INDEX IF NOT EXISTS idx_test_runs_started ON test_runs(started_at);
CREATE INDEX IF NOT EXISTS idx_test_runs_status ON test_runs(status);

-- Port Results table
-- Stores per-port results for production and load tests
CREATE TABLE IF NOT EXISTS port_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_run_id INTEGER NOT NULL REFERENCES test_runs(id) ON DELETE CASCADE,
    port_name TEXT NOT NULL,
    link_status TEXT CHECK (link_status IN ('up', 'down', 'unknown')),
    speed_gbps REAL,
    throughput_mbps REAL,
    jitter_ms REAL,
    packet_loss_pct REAL,
    result TEXT NOT NULL CHECK (result IN ('pass', 'fail', 'pending', 'skipped')),
    failure_reason TEXT,
    tested_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(test_run_id, port_name)
);

CREATE INDEX IF NOT EXISTS idx_port_results_run ON port_results(test_run_id);
CREATE INDEX IF NOT EXISTS idx_port_results_result ON port_results(result);

-- Metrics Stream table
-- Time-series data during active tests (high-frequency inserts)
CREATE TABLE IF NOT EXISTS metrics_stream (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_run_id INTEGER NOT NULL REFERENCES test_runs(id) ON DELETE CASCADE,
    port_name TEXT NOT NULL,
    timestamp TEXT NOT NULL DEFAULT (datetime('now', 'subsec')),
    throughput_bps INTEGER,
    retransmits INTEGER DEFAULT 0,
    jitter_ms REAL,
    packet_loss_pct REAL
);

CREATE INDEX IF NOT EXISTS idx_metrics_run ON metrics_stream(test_run_id);
CREATE INDEX IF NOT EXISTS idx_metrics_timestamp ON metrics_stream(timestamp);

-- Device Scans table
-- Stores network scan sessions
CREATE TABLE IF NOT EXISTS device_scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scan_started_at TEXT NOT NULL DEFAULT (datetime('now')),
    scan_completed_at TEXT,
    device_count INTEGER DEFAULT 0,
    unknown_count INTEGER DEFAULT 0,
    duration_ms INTEGER
);

CREATE INDEX IF NOT EXISTS idx_scans_started ON device_scans(scan_started_at);

-- Device Status table
-- Per-scan device results
CREATE TABLE IF NOT EXISTS device_status (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scan_id INTEGER NOT NULL REFERENCES device_scans(id) ON DELETE CASCADE,
    ip_address TEXT NOT NULL,
    device_name TEXT,
    device_type TEXT,
    online INTEGER NOT NULL DEFAULT 0,
    ping_ms REAL,
    ports_json TEXT DEFAULT '[]',
    UNIQUE(scan_id, ip_address)
);

CREATE INDEX IF NOT EXISTS idx_device_status_scan ON device_status(scan_id);
CREATE INDEX IF NOT EXISTS idx_device_status_ip ON device_status(ip_address);

-- Interference Log table
-- Operator feedback during interference tests
CREATE TABLE IF NOT EXISTS interference_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_run_id INTEGER NOT NULL REFERENCES test_runs(id) ON DELETE CASCADE,
    timestamp TEXT NOT NULL DEFAULT (datetime('now')),
    level_percent REAL NOT NULL CHECK (level_percent >= 0 AND level_percent <= 100),
    operator_action TEXT CHECK (operator_action IN ('ok', 'issue', 'stop', NULL)),
    notes TEXT
);

CREATE INDEX IF NOT EXISTS idx_interference_run ON interference_log(test_run_id);

-- Settings table
-- Key-value configuration store
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Data retention tracking
-- Logs cleanup operations for audit
CREATE TABLE IF NOT EXISTS retention_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    deleted_at TEXT NOT NULL DEFAULT (datetime('now')),
    table_name TEXT NOT NULL,
    rows_deleted INTEGER NOT NULL,
    oldest_date TEXT,
    newest_date TEXT
);
