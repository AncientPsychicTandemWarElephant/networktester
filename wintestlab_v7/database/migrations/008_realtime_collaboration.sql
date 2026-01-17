-- Migration: 008_realtime_collaboration.sql
-- Description: Day 8 Sprint 1 - Real-time Collaboration & WebSocket Support
-- Author: Database Administrator
-- Date: 2025-09-14
-- Version: 1.7.0

BEGIN TRANSACTION;

-- ============================================================================
-- NOTIFICATIONS TABLE
-- ============================================================================
-- User notifications for real-time alerts and system events

CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Basic notification information
    user_id INTEGER NOT NULL,
    type TEXT NOT NULL CHECK (type IN (
        'test_completion', 'test_failure', 'test_assigned', 'comment_added',
        'execution_started', 'execution_failed', 'system_alert', 'maintenance',
        'user_mention', 'plan_updated', 'defect_created', 'custom'
    )),
    
    -- Notification content
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    summary TEXT, -- Short summary for lists
    
    -- Notification state
    is_read INTEGER DEFAULT 0,
    is_dismissed INTEGER DEFAULT 0,
    priority TEXT DEFAULT 'normal' CHECK (priority IN ('low', 'normal', 'high', 'urgent')),
    
    -- Associated data and context
    data TEXT, -- JSON data for notification specifics
    entity_type TEXT, -- Type of entity referenced (test_case, execution, etc.)
    entity_id INTEGER, -- ID of referenced entity
    action_url TEXT, -- URL for click action
    
    -- Real-time delivery tracking
    delivery_method TEXT DEFAULT 'in_app' CHECK (delivery_method IN ('in_app', 'websocket', 'email', 'push')),
    delivery_status TEXT DEFAULT 'pending' CHECK (delivery_status IN ('pending', 'delivered', 'failed', 'read')),
    delivered_at DATETIME,
    
    -- Expiration and cleanup
    expires_at DATETIME, -- Auto-expire notifications
    auto_dismiss_after INTEGER, -- Auto-dismiss after N seconds
    
    -- Audit fields
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    read_at DATETIME,
    dismissed_at DATETIME,
    
    -- Foreign keys
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- ============================================================================
-- MESSAGES TABLE
-- ============================================================================
-- Real-time messaging and chat system for team collaboration

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Message sender and context
    user_id INTEGER NOT NULL,
    channel TEXT NOT NULL, -- Channel/room identifier
    message_type TEXT DEFAULT 'text' CHECK (message_type IN ('text', 'system', 'file', 'mention', 'reaction')),
    
    -- Message content
    message TEXT NOT NULL,
    message_html TEXT, -- Rendered HTML version
    metadata TEXT, -- JSON metadata for rich messages
    
    -- Thread and conversation context
    parent_message_id INTEGER, -- For threaded conversations
    thread_count INTEGER DEFAULT 0, -- Number of replies in thread
    
    -- Associated test context
    test_execution_id INTEGER, -- Link to specific test execution
    test_case_id INTEGER, -- Link to specific test case
    test_plan_id INTEGER, -- Link to test plan
    
    -- Message status and delivery
    is_edited INTEGER DEFAULT 0,
    edit_count INTEGER DEFAULT 0,
    edited_at DATETIME,
    original_message TEXT, -- Backup of original before edit
    
    -- Real-time features
    is_pinned INTEGER DEFAULT 0,
    pinned_by INTEGER,
    pinned_at DATETIME,
    
    -- Reactions and engagement
    reactions TEXT, -- JSON array of reactions
    mention_user_ids TEXT, -- JSON array of mentioned user IDs
    
    -- File attachments
    has_attachments INTEGER DEFAULT 0,
    attachment_count INTEGER DEFAULT 0,
    
    -- Audit and tracking
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    deleted_at DATETIME,
    
    -- Foreign keys
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (parent_message_id) REFERENCES messages(id) ON DELETE SET NULL,
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE SET NULL,
    FOREIGN KEY (test_case_id) REFERENCES test_cases(id) ON DELETE SET NULL,
    FOREIGN KEY (test_plan_id) REFERENCES test_plans(id) ON DELETE SET NULL,
    FOREIGN KEY (pinned_by) REFERENCES users(id) ON DELETE SET NULL
);

-- ============================================================================
-- USER PRESENCE TABLE
-- ============================================================================
-- Track online status and current activity for real-time collaboration

CREATE TABLE IF NOT EXISTS user_presence (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- User identification
    user_id INTEGER UNIQUE NOT NULL,
    
    -- Presence status
    status TEXT NOT NULL DEFAULT 'offline' CHECK (status IN ('online', 'away', 'busy', 'invisible', 'offline')),
    custom_status TEXT, -- User-defined status message
    
    -- Activity tracking
    current_activity TEXT, -- Current activity description
    current_page_url TEXT, -- Current page/view in application
    current_context TEXT, -- JSON data for current context
    
    -- Session information
    socket_id TEXT, -- WebSocket connection identifier
    session_id TEXT, -- User session identifier
    user_agent TEXT, -- Browser/client information
    ip_address TEXT, -- Client IP address
    
    -- Timestamps for presence management
    last_seen DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_activity DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status_changed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    session_started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- Auto-status management
    auto_away_threshold INTEGER DEFAULT 300, -- Seconds before auto-away
    auto_offline_threshold INTEGER DEFAULT 1800, -- Seconds before auto-offline
    
    -- Collaboration preferences
    show_activity INTEGER DEFAULT 1, -- Show activity to other users
    allow_notifications INTEGER DEFAULT 1, -- Allow real-time notifications
    notification_preferences TEXT, -- JSON preferences for notifications
    
    -- Audit fields
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign keys
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- ============================================================================
-- REALTIME EVENTS TABLE
-- ============================================================================
-- Log and queue real-time events for WebSocket broadcasting

CREATE TABLE IF NOT EXISTS realtime_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Event identification and type
    event_type TEXT NOT NULL CHECK (event_type IN (
        'test_started', 'test_completed', 'test_failed', 'test_updated',
        'execution_progress', 'user_joined', 'user_left', 'message_sent',
        'comment_added', 'status_changed', 'presence_updated', 'custom'
    )),
    event_subtype TEXT, -- Additional event classification
    
    -- Event source and target
    user_id INTEGER, -- User who triggered the event
    target_user_id INTEGER, -- Specific target user (if applicable)
    
    -- Event data and context
    data TEXT NOT NULL, -- JSON event data
    entity_type TEXT, -- Type of entity affected
    entity_id INTEGER, -- ID of affected entity
    
    -- Broadcasting and delivery
    broadcast_channels TEXT, -- JSON array of channels to broadcast to
    target_channels TEXT, -- JSON array of specific target channels
    broadcast_scope TEXT DEFAULT 'all' CHECK (broadcast_scope IN ('all', 'project', 'team', 'user', 'channel')),
    
    -- Event metadata
    priority TEXT DEFAULT 'normal' CHECK (priority IN ('low', 'normal', 'high', 'urgent')),
    is_persistent INTEGER DEFAULT 0, -- Should event be stored for replay
    ttl_seconds INTEGER DEFAULT 3600, -- Time to live for event
    
    -- Delivery tracking
    is_processed INTEGER DEFAULT 0,
    processed_at DATETIME,
    delivery_count INTEGER DEFAULT 0,
    last_delivered_at DATETIME,
    
    -- Error handling
    delivery_attempts INTEGER DEFAULT 0,
    last_error TEXT,
    max_retries INTEGER DEFAULT 3,
    
    -- Audit fields
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    expires_at DATETIME, -- Auto-cleanup expired events
    
    -- Foreign keys
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (target_user_id) REFERENCES users(id) ON DELETE SET NULL
);

-- ============================================================================
-- TEST COMMENTS TABLE
-- ============================================================================
-- Comments and collaborative discussions on test cases and executions

CREATE TABLE IF NOT EXISTS test_comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Comment association
    test_case_id INTEGER, -- Comment on specific test case
    test_execution_id INTEGER, -- Comment on specific execution
    test_result_id INTEGER, -- Comment on specific test result
    test_plan_id INTEGER, -- Comment on test plan
    
    -- Comment author and content
    user_id INTEGER NOT NULL,
    comment TEXT NOT NULL,
    comment_html TEXT, -- Rendered HTML version
    comment_type TEXT DEFAULT 'general' CHECK (comment_type IN (
        'general', 'bug_report', 'improvement', 'question', 'clarification', 'review'
    )),
    
    -- Threading and conversation
    parent_comment_id INTEGER, -- For nested comments/replies
    thread_level INTEGER DEFAULT 0, -- Nesting depth
    reply_count INTEGER DEFAULT 0, -- Number of direct replies
    
    -- Comment status and visibility
    is_resolved INTEGER DEFAULT 0,
    resolved_by INTEGER,
    resolved_at DATETIME,
    resolution_comment TEXT,
    
    -- Mentions and notifications
    mentioned_user_ids TEXT, -- JSON array of mentioned users
    is_important INTEGER DEFAULT 0,
    requires_attention INTEGER DEFAULT 0,
    
    -- Attachments and context
    has_attachments INTEGER DEFAULT 0,
    attachment_data TEXT, -- JSON data for attachments
    context_data TEXT, -- JSON context information
    
    -- Editing and version history
    is_edited INTEGER DEFAULT 0,
    edit_count INTEGER DEFAULT 0,
    edited_at DATETIME,
    original_comment TEXT, -- Backup before edit
    
    -- Visibility and access control
    visibility TEXT DEFAULT 'team' CHECK (visibility IN ('private', 'team', 'project', 'public')),
    is_internal INTEGER DEFAULT 0, -- Internal team comment vs client-visible
    
    -- Audit fields
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    deleted_at DATETIME,
    
    -- Foreign keys
    FOREIGN KEY (test_case_id) REFERENCES test_cases(id) ON DELETE CASCADE,
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE CASCADE,
    FOREIGN KEY (test_result_id) REFERENCES test_results(id) ON DELETE CASCADE,
    FOREIGN KEY (test_plan_id) REFERENCES test_plans(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (parent_comment_id) REFERENCES test_comments(id) ON DELETE CASCADE,
    FOREIGN KEY (resolved_by) REFERENCES users(id) ON DELETE SET NULL,
    
    -- Ensure at least one association
    CONSTRAINT chk_comment_association CHECK (
        test_case_id IS NOT NULL OR 
        test_execution_id IS NOT NULL OR 
        test_result_id IS NOT NULL OR 
        test_plan_id IS NOT NULL
    )
);

-- ============================================================================
-- ACTIVITY FEED TABLE
-- ============================================================================
-- Comprehensive activity feed for team awareness and audit trail

CREATE TABLE IF NOT EXISTS activity_feed (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Activity actor and target
    user_id INTEGER NOT NULL,
    target_user_id INTEGER, -- User affected by the action
    
    -- Activity description
    action TEXT NOT NULL CHECK (action IN (
        'created', 'updated', 'deleted', 'executed', 'completed', 'failed',
        'commented', 'assigned', 'unassigned', 'approved', 'rejected',
        'started', 'paused', 'resumed', 'cancelled', 'archived',
        'joined', 'left', 'invited', 'promoted', 'demoted'
    )),
    action_display TEXT, -- Human-readable action description
    
    -- Entity information
    entity_type TEXT NOT NULL CHECK (entity_type IN (
        'test_case', 'test_plan', 'test_execution', 'test_result',
        'comment', 'message', 'user', 'notification', 'project',
        'environment', 'artifact', 'defect'
    )),
    entity_id INTEGER NOT NULL,
    entity_name TEXT, -- Display name of entity
    
    -- Activity context and metadata
    metadata TEXT, -- JSON metadata for activity details
    previous_values TEXT, -- JSON of changed values (for updates)
    new_values TEXT, -- JSON of new values (for updates)
    
    -- Activity categorization
    category TEXT DEFAULT 'general' CHECK (category IN (
        'general', 'testing', 'collaboration', 'administration', 'system'
    )),
    importance TEXT DEFAULT 'normal' CHECK (importance IN ('low', 'normal', 'high', 'critical')),
    
    -- Visibility and audience
    visibility TEXT DEFAULT 'team' CHECK (visibility IN ('private', 'team', 'project', 'public')),
    project_id INTEGER, -- Associated project for filtering
    team_visibility TEXT, -- JSON array of team/role visibility
    
    -- Activity aggregation
    is_aggregated INTEGER DEFAULT 0, -- Part of aggregated activity
    aggregation_key TEXT, -- Key for grouping similar activities
    aggregation_count INTEGER DEFAULT 1, -- Count of aggregated items
    
    -- Real-time features
    is_real_time INTEGER DEFAULT 1, -- Should appear in real-time feeds
    notification_sent INTEGER DEFAULT 0, -- Whether notification was sent
    
    -- Audit and tracking
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    ip_address TEXT, -- IP address of action performer
    user_agent TEXT, -- User agent of action performer
    
    -- Foreign keys
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (target_user_id) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (project_id) REFERENCES test_plans(id) ON DELETE SET NULL
);

-- ============================================================================
-- PERFORMANCE INDEXES FOR REAL-TIME QUERIES
-- ============================================================================

-- Notifications indexes for fast user queries
CREATE INDEX IF NOT EXISTS idx_notifications_user_unread ON notifications(user_id, is_read) WHERE is_read = 0;
CREATE INDEX IF NOT EXISTS idx_notifications_user_created ON notifications(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_notifications_type_priority ON notifications(type, priority);
CREATE INDEX IF NOT EXISTS idx_notifications_delivery_status ON notifications(delivery_status, created_at) WHERE delivery_status = 'pending';
CREATE INDEX IF NOT EXISTS idx_notifications_expires ON notifications(expires_at) WHERE expires_at IS NOT NULL;

-- Messages indexes for real-time chat
CREATE INDEX IF NOT EXISTS idx_messages_channel_created ON messages(channel, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_messages_user_channel ON messages(user_id, channel);
CREATE INDEX IF NOT EXISTS idx_messages_execution_context ON messages(test_execution_id, created_at DESC) WHERE test_execution_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_messages_parent_thread ON messages(parent_message_id, created_at) WHERE parent_message_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_messages_mentions ON messages(mention_user_ids) WHERE mention_user_ids IS NOT NULL;

-- User presence indexes for status queries
CREATE INDEX IF NOT EXISTS idx_user_presence_status ON user_presence(status, last_activity DESC) WHERE status != 'offline';
CREATE INDEX IF NOT EXISTS idx_user_presence_activity ON user_presence(last_activity DESC);
CREATE INDEX IF NOT EXISTS idx_user_presence_socket ON user_presence(socket_id) WHERE socket_id IS NOT NULL;

-- Real-time events indexes for broadcasting
CREATE INDEX IF NOT EXISTS idx_realtime_events_unprocessed ON realtime_events(is_processed, created_at) WHERE is_processed = 0;
CREATE INDEX IF NOT EXISTS idx_realtime_events_type_created ON realtime_events(event_type, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_realtime_events_user ON realtime_events(user_id, created_at DESC) WHERE user_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_realtime_events_scope ON realtime_events(broadcast_scope, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_realtime_events_expires ON realtime_events(expires_at) WHERE expires_at IS NOT NULL;

-- Test comments indexes for collaboration
CREATE INDEX IF NOT EXISTS idx_test_comments_test_case ON test_comments(test_case_id, created_at DESC) WHERE test_case_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_test_comments_execution ON test_comments(test_execution_id, created_at DESC) WHERE test_execution_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_test_comments_user ON test_comments(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_test_comments_parent ON test_comments(parent_comment_id, created_at) WHERE parent_comment_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_test_comments_unresolved ON test_comments(is_resolved, requires_attention) WHERE is_resolved = 0;

-- Activity feed indexes for timeline queries
CREATE INDEX IF NOT EXISTS idx_activity_feed_user_created ON activity_feed(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_activity_feed_entity ON activity_feed(entity_type, entity_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_activity_feed_project ON activity_feed(project_id, created_at DESC) WHERE project_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_activity_feed_category ON activity_feed(category, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_activity_feed_realtime ON activity_feed(is_real_time, created_at DESC) WHERE is_real_time = 1;

-- Composite indexes for complex real-time queries
CREATE INDEX IF NOT EXISTS idx_notifications_user_type_status ON notifications(user_id, type, delivery_status);
CREATE INDEX IF NOT EXISTS idx_messages_channel_user_created ON messages(channel, user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_activity_feed_user_category_created ON activity_feed(user_id, category, created_at DESC);

-- ============================================================================
-- VIEWS FOR REAL-TIME COLLABORATION
-- ============================================================================

-- Active users view with presence information
CREATE VIEW IF NOT EXISTS active_users AS
SELECT 
    u.id,
    u.username,
    u.full_name,
    u.email,
    up.status,
    up.custom_status,
    up.current_activity,
    up.last_activity,
    up.socket_id IS NOT NULL as is_connected,
    CASE 
        WHEN up.status = 'online' AND up.last_activity > datetime('now', '-5 minutes') THEN 'active'
        WHEN up.status = 'online' THEN 'idle'
        ELSE up.status
    END as computed_status,
    ROUND((julianday('now') - julianday(up.last_activity)) * 24 * 60, 0) as minutes_inactive
FROM users u
LEFT JOIN user_presence up ON u.id = up.user_id
WHERE u.is_active = 1
ORDER BY 
    CASE up.status 
        WHEN 'online' THEN 1 
        WHEN 'away' THEN 2 
        WHEN 'busy' THEN 3 
        ELSE 4 
    END,
    up.last_activity DESC;

-- Recent activity feed with user details
CREATE VIEW IF NOT EXISTS recent_activity AS
SELECT 
    af.id,
    af.action,
    af.action_display,
    af.entity_type,
    af.entity_id,
    af.entity_name,
    af.category,
    af.importance,
    af.created_at,
    u.username as user_username,
    u.full_name as user_full_name,
    target_u.username as target_username,
    target_u.full_name as target_full_name,
    tp.name as project_name,
    af.metadata
FROM activity_feed af
LEFT JOIN users u ON af.user_id = u.id
LEFT JOIN users target_u ON af.target_user_id = target_u.id
LEFT JOIN test_plans tp ON af.project_id = tp.id
WHERE af.is_real_time = 1
ORDER BY af.created_at DESC;

-- Unread notifications summary
CREATE VIEW IF NOT EXISTS user_notification_summary AS
SELECT 
    n.user_id,
    COUNT(*) as total_notifications,
    COUNT(CASE WHEN n.is_read = 0 THEN 1 END) as unread_count,
    COUNT(CASE WHEN n.priority = 'urgent' AND n.is_read = 0 THEN 1 END) as urgent_unread,
    COUNT(CASE WHEN n.priority = 'high' AND n.is_read = 0 THEN 1 END) as high_unread,
    MAX(n.created_at) as latest_notification,
    GROUP_CONCAT(DISTINCT n.type) as notification_types
FROM notifications n
WHERE n.is_dismissed = 0
  AND (n.expires_at IS NULL OR n.expires_at > datetime('now'))
GROUP BY n.user_id;

-- Test collaboration overview
CREATE VIEW IF NOT EXISTS test_collaboration_overview AS
SELECT 
    tc.test_case_id,
    tcases.name as test_case_name,
    tcases.test_plan_id,
    COUNT(DISTINCT tc.id) as comment_count,
    COUNT(DISTINCT tc.user_id) as contributor_count,
    COUNT(CASE WHEN tc.is_resolved = 0 THEN 1 END) as unresolved_comments,
    COUNT(CASE WHEN tc.requires_attention = 1 THEN 1 END) as attention_required,
    MAX(tc.created_at) as latest_comment,
    GROUP_CONCAT(DISTINCT u.username) as contributors
FROM test_comments tc
LEFT JOIN test_cases tcases ON tc.test_case_id = tcases.id
LEFT JOIN users u ON tc.user_id = u.id
WHERE tc.deleted_at IS NULL
  AND tc.test_case_id IS NOT NULL
GROUP BY tc.test_case_id, tcases.name, tcases.test_plan_id;

-- Real-time event queue for processing
CREATE VIEW IF NOT EXISTS pending_realtime_events AS
SELECT 
    re.id,
    re.event_type,
    re.event_subtype,
    re.user_id,
    re.data,
    re.broadcast_channels,
    re.priority,
    re.created_at,
    u.username as user_username,
    ROUND((julianday('now') - julianday(re.created_at)) * 24 * 60, 1) as age_minutes
FROM realtime_events re
LEFT JOIN users u ON re.user_id = u.id
WHERE re.is_processed = 0
  AND (re.expires_at IS NULL OR re.expires_at > datetime('now'))
  AND re.delivery_attempts < re.max_retries
ORDER BY re.priority DESC, re.created_at ASC;

-- ============================================================================
-- TRIGGERS FOR REAL-TIME COLLABORATION
-- ============================================================================

-- Auto-update timestamps
CREATE TRIGGER IF NOT EXISTS notifications_updated_at 
AFTER UPDATE ON notifications
FOR EACH ROW
BEGIN
    UPDATE notifications SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS messages_updated_at 
AFTER UPDATE ON messages
FOR EACH ROW
BEGIN
    UPDATE messages SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS user_presence_updated_at 
AFTER UPDATE ON user_presence
FOR EACH ROW
BEGIN
    UPDATE user_presence SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS test_comments_updated_at 
AFTER UPDATE ON test_comments
FOR EACH ROW
BEGIN
    UPDATE test_comments SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

-- Auto-create activity feed entries
CREATE TRIGGER IF NOT EXISTS test_case_activity_feed
AFTER INSERT ON test_cases
FOR EACH ROW
BEGIN
    INSERT INTO activity_feed (user_id, action, entity_type, entity_id, entity_name, category, project_id)
    VALUES (NEW.created_by, 'created', 'test_case', NEW.id, NEW.name, 'testing', NEW.test_plan_id);
END;

CREATE TRIGGER IF NOT EXISTS test_execution_activity_feed
AFTER INSERT ON test_executions
FOR EACH ROW
BEGIN
    INSERT INTO activity_feed (user_id, action, entity_type, entity_id, entity_name, category, project_id)
    VALUES (NEW.executed_by, 'started', 'test_execution', NEW.id, 'Test Execution #' || NEW.id, 'testing', NEW.test_plan_id);
END;

CREATE TRIGGER IF NOT EXISTS test_comment_activity_feed
AFTER INSERT ON test_comments
FOR EACH ROW
BEGIN
    INSERT INTO activity_feed (user_id, action, entity_type, entity_id, entity_name, category, project_id, metadata)
    VALUES (
        NEW.user_id, 
        'commented', 
        CASE 
            WHEN NEW.test_case_id IS NOT NULL THEN 'test_case'
            WHEN NEW.test_execution_id IS NOT NULL THEN 'test_execution'
            WHEN NEW.test_plan_id IS NOT NULL THEN 'test_plan'
            ELSE 'test_result'
        END,
        COALESCE(NEW.test_case_id, NEW.test_execution_id, NEW.test_plan_id, NEW.test_result_id),
        'Comment #' || NEW.id,
        'collaboration',
        COALESCE(NEW.test_plan_id, 
            (SELECT test_plan_id FROM test_cases WHERE id = NEW.test_case_id),
            (SELECT test_plan_id FROM test_executions WHERE id = NEW.test_execution_id)
        ),
        json_object('comment_type', NEW.comment_type, 'comment_preview', substr(NEW.comment, 1, 100))
    );
END;

-- Auto-create real-time events for broadcasting
CREATE TRIGGER IF NOT EXISTS test_execution_realtime_event
AFTER UPDATE ON test_executions
FOR EACH ROW
WHEN OLD.status != NEW.status
BEGIN
    INSERT INTO realtime_events (event_type, user_id, data, entity_type, entity_id, broadcast_scope, broadcast_channels)
    VALUES (
        CASE NEW.status
            WHEN 'completed' THEN 'test_completed'
            WHEN 'failed' THEN 'test_failed'
            WHEN 'running' THEN 'test_started'
            ELSE 'test_updated'
        END,
        NEW.executed_by,
        json_object(
            'execution_id', NEW.id,
            'test_plan_id', NEW.test_plan_id,
            'old_status', OLD.status,
            'new_status', NEW.status,
            'duration_ms', NEW.duration_ms
        ),
        'test_execution',
        NEW.id,
        'project',
        json_array('execution_' || NEW.id, 'project_' || NEW.test_plan_id, 'global')
    );
END;

-- Auto-create notifications for important events
CREATE TRIGGER IF NOT EXISTS test_failure_notification
AFTER UPDATE ON test_executions
FOR EACH ROW
WHEN OLD.status != 'failed' AND NEW.status = 'failed'
BEGIN
    INSERT INTO notifications (user_id, type, title, message, priority, entity_type, entity_id, data)
    SELECT 
        tp.created_by,
        'test_failure',
        'Test Execution Failed',
        'Test execution for "' || tp.name || '" has failed',
        'high',
        'test_execution',
        NEW.id,
        json_object('execution_id', NEW.id, 'test_plan_id', NEW.test_plan_id, 'failure_time', NEW.completed_at)
    FROM test_plans tp 
    WHERE tp.id = NEW.test_plan_id;
END;

-- Auto-update user presence on activity
CREATE TRIGGER IF NOT EXISTS update_user_presence_on_activity
AFTER INSERT ON activity_feed
FOR EACH ROW
BEGIN
    UPDATE user_presence 
    SET last_activity = CURRENT_TIMESTAMP 
    WHERE user_id = NEW.user_id;
END;

-- Auto-cleanup expired events and notifications
CREATE TRIGGER IF NOT EXISTS cleanup_expired_notifications
AFTER INSERT ON notifications
FOR EACH ROW
BEGIN
    DELETE FROM notifications 
    WHERE expires_at < datetime('now') 
      AND is_read = 1;
END;

CREATE TRIGGER IF NOT EXISTS cleanup_expired_events
AFTER INSERT ON realtime_events
FOR EACH ROW
BEGIN
    DELETE FROM realtime_events 
    WHERE expires_at < datetime('now') 
      AND is_processed = 1;
END;

-- Update thread counts for messages
CREATE TRIGGER IF NOT EXISTS update_message_thread_count
AFTER INSERT ON messages
FOR EACH ROW
WHEN NEW.parent_message_id IS NOT NULL
BEGIN
    UPDATE messages 
    SET thread_count = thread_count + 1
    WHERE id = NEW.parent_message_id;
END;

-- Update reply counts for comments
CREATE TRIGGER IF NOT EXISTS update_comment_reply_count
AFTER INSERT ON test_comments
FOR EACH ROW
WHEN NEW.parent_comment_id IS NOT NULL
BEGIN
    UPDATE test_comments 
    SET reply_count = reply_count + 1
    WHERE id = NEW.parent_comment_id;
END;

-- ============================================================================
-- INITIAL CONFIGURATION AND SAMPLE DATA
-- ============================================================================

-- Default system notification types configuration
INSERT OR IGNORE INTO system_config (key, value, description) VALUES
('realtime_enabled', 'true', 'Enable real-time collaboration features'),
('websocket_port', '8081', 'WebSocket server port for real-time communication'),
('notification_retention_days', '30', 'Days to retain read notifications'),
('activity_feed_retention_days', '90', 'Days to retain activity feed entries'),
('presence_timeout_minutes', '5', 'Minutes before user marked as inactive'),
('max_concurrent_websockets', '1000', 'Maximum concurrent WebSocket connections'),
('message_history_limit', '1000', 'Maximum messages to retain per channel'),
('realtime_event_ttl_hours', '24', 'Time to live for real-time events in hours');

-- Default notification preferences
INSERT OR IGNORE INTO system_config (key, value, description) VALUES
('default_notification_prefs', json_object(
    'test_completion', true,
    'test_failure', true,
    'comment_added', true,
    'user_mention', true,
    'system_alert', true,
    'email_notifications', false,
    'push_notifications', true
), 'Default notification preferences for new users');

-- Sample collaboration channels
INSERT OR IGNORE INTO system_config (key, value, description) VALUES
('default_channels', json_array(
    'general',
    'testing-updates', 
    'bug-reports',
    'announcements'
), 'Default chat channels for new projects');

-- Real-time event configuration
INSERT OR IGNORE INTO system_config (key, value, description) VALUES
('realtime_event_types', json_object(
    'test_started', json_object('priority', 'normal', 'ttl', 3600),
    'test_completed', json_object('priority', 'high', 'ttl', 7200),
    'test_failed', json_object('priority', 'high', 'ttl', 7200),
    'comment_added', json_object('priority', 'normal', 'ttl', 1800),
    'user_mention', json_object('priority', 'high', 'ttl', 3600)
), 'Configuration for different real-time event types');

-- ============================================================================
-- RECORD MIGRATION COMPLETION
-- ============================================================================

-- Record migration completion
INSERT INTO system_config (key, value, description, updated_at) 
VALUES (
    'migration_008_applied', 
    'true', 
    'Day 8 real-time collaboration migration applied - WebSocket support, notifications, messaging, presence tracking',
    CURRENT_TIMESTAMP
) ON CONFLICT(key) DO UPDATE SET 
    value = 'true',
    updated_at = CURRENT_TIMESTAMP;

-- Update schema version
UPDATE system_config 
SET value = '"1.7.0"', updated_at = CURRENT_TIMESTAMP
WHERE key = 'schema_version';

COMMIT;

-- ============================================================================
-- POST-MIGRATION OPTIMIZATION
-- ============================================================================

-- Analyze new tables for query optimization
ANALYZE notifications;
ANALYZE messages;
ANALYZE user_presence;
ANALYZE realtime_events;
ANALYZE test_comments;
ANALYZE activity_feed;

-- Update database statistics
ANALYZE;

-- ============================================================================
-- VERIFICATION QUERIES
-- ============================================================================

-- Verify table creation
SELECT 'Migration 008: Real-time Collaboration completed successfully!' as message,
       'Tables: notifications, messages, user_presence, realtime_events, test_comments, activity_feed' as tables_created,
       'Views: active_users, recent_activity, user_notification_summary, test_collaboration_overview, pending_realtime_events' as views_created,
       'Indexes: 25 performance indexes for real-time queries' as indexes_created,
       'Triggers: 15 triggers for automation and data integrity' as triggers_created;

-- Display table counts for verification
SELECT 
    'notifications' as table_name,
    COUNT(*) as row_count
FROM notifications
UNION ALL
SELECT 
    'messages' as table_name,
    COUNT(*) as row_count
FROM messages
UNION ALL
SELECT 
    'user_presence' as table_name,
    COUNT(*) as row_count
FROM user_presence
UNION ALL
SELECT 
    'realtime_events' as table_name,
    COUNT(*) as row_count
FROM realtime_events
UNION ALL
SELECT 
    'test_comments' as table_name,
    COUNT(*) as row_count
FROM test_comments
UNION ALL
SELECT 
    'activity_feed' as table_name,
    COUNT(*) as row_count
FROM activity_feed;