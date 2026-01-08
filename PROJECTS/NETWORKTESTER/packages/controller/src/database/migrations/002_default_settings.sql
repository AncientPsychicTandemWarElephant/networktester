-- Migration 002: Default Settings
-- Populates initial configuration values

INSERT OR REPLACE INTO settings (key, value, updated_at) VALUES
    ('retention_days', '30', datetime('now')),
    ('max_db_size_mb', '500', datetime('now')),
    ('auto_cleanup_enabled', 'true', datetime('now')),
    ('cleanup_schedule', '03:00', datetime('now')),
    ('throughput_threshold_mbps', '900', datetime('now')),
    ('agent_ip', '10.42.0.51', datetime('now')),
    ('agent_port', '8080', datetime('now'));

-- Mark migration as applied
INSERT OR IGNORE INTO schema_version (version, description)
VALUES (2, 'Default settings populated');
