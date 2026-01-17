"""
WinTestLab v7 - Real-time Collaboration Models
Day 8 Sprint 1 - Real-time Collaboration & WebSocket Backend Services

SQLAlchemy models for real-time collaboration features.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.ext.declarative import declarative_base

from core.database import Base


class Notification(Base):
    """User notifications model"""
    __tablename__ = "notifications"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Basic notification information
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    type = Column(String(50), nullable=False, index=True)
    
    # Notification content
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    summary = Column(String(255))
    
    # Notification state
    is_read = Column(Boolean, default=False, index=True)
    is_dismissed = Column(Boolean, default=False)
    priority = Column(String(20), default="normal", index=True)
    
    # Associated data and context
    data = Column(Text)  # JSON data
    entity_type = Column(String(50))
    entity_id = Column(Integer)
    action_url = Column(String(500))
    
    # Real-time delivery tracking
    delivery_method = Column(String(20), default="in_app")
    delivery_status = Column(String(20), default="pending", index=True)
    delivered_at = Column(DateTime)
    
    # Expiration and cleanup
    expires_at = Column(DateTime, index=True)
    auto_dismiss_after = Column(Integer)
    
    # Audit fields
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    read_at = Column(DateTime)
    dismissed_at = Column(DateTime)
    
    # Relationships
    user = relationship("User", back_populates="notifications")


class Message(Base):
    """Real-time messaging and chat model"""
    __tablename__ = "messages"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Message sender and context
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    channel = Column(String(100), nullable=False, index=True)
    message_type = Column(String(20), default="text")
    
    # Message content
    message = Column(Text, nullable=False)
    message_html = Column(Text)
    msg_metadata = Column(Text)  # JSON metadata
    
    # Thread and conversation context
    parent_message_id = Column(Integer, ForeignKey("messages.id", ondelete="SET NULL"), index=True)
    thread_count = Column(Integer, default=0)
    
    # Associated test context
    test_execution_id = Column(Integer, ForeignKey("test_executions.id", ondelete="SET NULL"))
    test_case_id = Column(Integer, ForeignKey("test_cases.id", ondelete="SET NULL"))
    test_plan_id = Column(Integer, ForeignKey("test_plans.id", ondelete="SET NULL"))
    
    # Message status and delivery
    is_edited = Column(Boolean, default=False)
    edit_count = Column(Integer, default=0)
    edited_at = Column(DateTime)
    original_message = Column(Text)
    
    # Real-time features
    is_pinned = Column(Boolean, default=False)
    pinned_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"))
    pinned_at = Column(DateTime)
    
    # Reactions and engagement
    reactions = Column(Text)  # JSON array
    mention_user_ids = Column(Text)  # JSON array
    
    # File attachments
    has_attachments = Column(Boolean, default=False)
    attachment_count = Column(Integer, default=0)
    
    # Audit and tracking
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    deleted_at = Column(DateTime)
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id], back_populates="messages")
    parent_message = relationship("Message", remote_side=[id], back_populates="replies")
    replies = relationship("Message", back_populates="parent_message", cascade="all, delete-orphan")
    pinner = relationship("User", foreign_keys=[pinned_by])


class UserPresence(Base):
    """User presence tracking model"""
    __tablename__ = "user_presence"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # User identification
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    
    # Presence status
    status = Column(String(20), nullable=False, default="offline", index=True)
    custom_status = Column(String(255))
    
    # Activity tracking
    current_activity = Column(String(255))
    current_page_url = Column(String(500))
    current_context = Column(Text)  # JSON data
    
    # Session information
    socket_id = Column(String(255), index=True)
    session_id = Column(String(255), index=True)
    user_agent = Column(String(500))
    ip_address = Column(String(45))
    
    # Timestamps for presence management
    last_seen = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    last_activity = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    status_changed_at = Column(DateTime, default=datetime.utcnow)
    session_started_at = Column(DateTime, default=datetime.utcnow)
    
    # Auto-status management
    auto_away_threshold = Column(Integer, default=300)
    auto_offline_threshold = Column(Integer, default=1800)
    
    # Collaboration preferences
    show_activity = Column(Boolean, default=True)
    allow_notifications = Column(Boolean, default=True)
    notification_preferences = Column(Text)  # JSON preferences
    
    # Audit fields
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="presence")


class RealtimeEvent(Base):
    """Real-time events for WebSocket broadcasting"""
    __tablename__ = "realtime_events"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Event identification and type
    event_type = Column(String(50), nullable=False, index=True)
    event_subtype = Column(String(50))
    
    # Event source and target
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), index=True)
    target_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    
    # Event data and context
    data = Column(Text, nullable=False)  # JSON event data
    entity_type = Column(String(50))
    entity_id = Column(Integer)
    
    # Broadcasting and delivery
    broadcast_channels = Column(Text)  # JSON array
    target_channels = Column(Text)  # JSON array
    broadcast_scope = Column(String(20), default="all")
    
    # Event metadata
    priority = Column(String(20), default="normal", index=True)
    is_persistent = Column(Boolean, default=False)
    ttl_seconds = Column(Integer, default=3600)
    
    # Delivery tracking
    is_processed = Column(Boolean, default=False, index=True)
    processed_at = Column(DateTime)
    delivery_count = Column(Integer, default=0)
    last_delivered_at = Column(DateTime)
    
    # Error handling
    delivery_attempts = Column(Integer, default=0)
    last_error = Column(Text)
    max_retries = Column(Integer, default=3)
    
    # Audit fields
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    expires_at = Column(DateTime, index=True)
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id])
    target_user = relationship("User", foreign_keys=[target_user_id])


class TestComment(Base):
    """Comments and collaborative discussions on tests"""
    __tablename__ = "test_comments"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Comment association
    test_case_id = Column(Integer, ForeignKey("test_cases.id", ondelete="CASCADE"))
    test_execution_id = Column(Integer, ForeignKey("test_executions.id", ondelete="CASCADE"))
    test_result_id = Column(Integer, ForeignKey("test_results.id", ondelete="CASCADE"))
    test_plan_id = Column(Integer, ForeignKey("test_plans.id", ondelete="CASCADE"))
    
    # Comment author and content
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    comment = Column(Text, nullable=False)
    comment_html = Column(Text)
    comment_type = Column(String(20), default="general")
    
    # Threading and conversation
    parent_comment_id = Column(Integer, ForeignKey("test_comments.id", ondelete="CASCADE"))
    thread_level = Column(Integer, default=0)
    reply_count = Column(Integer, default=0)
    
    # Comment status and visibility
    is_resolved = Column(Boolean, default=False, index=True)
    resolved_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"))
    resolved_at = Column(DateTime)
    resolution_comment = Column(Text)
    
    # Mentions and notifications
    mentioned_user_ids = Column(Text)  # JSON array
    is_important = Column(Boolean, default=False)
    requires_attention = Column(Boolean, default=False, index=True)
    
    # Attachments and context
    has_attachments = Column(Boolean, default=False)
    attachment_data = Column(Text)  # JSON data
    context_data = Column(Text)  # JSON context
    
    # Editing and version history
    is_edited = Column(Boolean, default=False)
    edit_count = Column(Integer, default=0)
    edited_at = Column(DateTime)
    original_comment = Column(Text)
    
    # Visibility and access control
    visibility = Column(String(20), default="team")
    is_internal = Column(Boolean, default=False)
    
    # Audit fields
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    deleted_at = Column(DateTime)
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id], back_populates="test_comments")
    resolver = relationship("User", foreign_keys=[resolved_by])
    parent_comment = relationship("TestComment", remote_side=[id], back_populates="replies")
    replies = relationship("TestComment", back_populates="parent_comment", cascade="all, delete-orphan")


class ActivityFeed(Base):
    """Comprehensive activity feed for team awareness"""
    __tablename__ = "activity_feed"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Activity actor and target
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    target_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    
    # Activity description
    action = Column(String(50), nullable=False, index=True)
    action_display = Column(String(255))
    
    # Entity information
    entity_type = Column(String(50), nullable=False, index=True)
    entity_id = Column(Integer, nullable=False, index=True)
    entity_name = Column(String(255))
    
    # Activity context and metadata
    activity_metadata = Column(Text)  # JSON metadata
    previous_values = Column(Text)  # JSON of changed values
    new_values = Column(Text)  # JSON of new values
    
    # Activity categorization
    category = Column(String(50), default="general", index=True)
    importance = Column(String(20), default="normal", index=True)
    
    # Visibility and audience
    visibility = Column(String(20), default="team")
    project_id = Column(Integer, ForeignKey("test_plans.id", ondelete="SET NULL"), index=True)
    team_visibility = Column(Text)  # JSON array
    
    # Activity aggregation
    is_aggregated = Column(Boolean, default=False)
    aggregation_key = Column(String(255), index=True)
    aggregation_count = Column(Integer, default=1)
    
    # Real-time features
    is_real_time = Column(Boolean, default=True, index=True)
    notification_sent = Column(Boolean, default=False)
    
    # Audit and tracking
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    ip_address = Column(String(45))
    user_agent = Column(String(500))
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id], back_populates="activities")
    target_user = relationship("User", foreign_keys=[target_user_id])
    project = relationship("TestPlan", foreign_keys=[project_id])


# Update User model relationships (to be added to existing user.py)
def add_user_relationships():
    """
    These relationships should be added to the existing User model in user.py
    """
    relationships_to_add = """
    # Real-time collaboration relationships
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")
    messages = relationship("Message", foreign_keys="Message.user_id", back_populates="user", cascade="all, delete-orphan")
    presence = relationship("UserPresence", back_populates="user", uselist=False, cascade="all, delete-orphan")
    test_comments = relationship("TestComment", foreign_keys="TestComment.user_id", back_populates="user", cascade="all, delete-orphan")
    activities = relationship("ActivityFeed", foreign_keys="ActivityFeed.user_id", back_populates="user", cascade="all, delete-orphan")
    """
    return relationships_to_add


# Update TestPlan, TestCase, TestExecution models relationships (to be added to existing models)
def add_test_model_relationships():
    """
    These relationships should be added to existing test models
    """
    relationships_to_add = """
    # For TestPlan model:
    activities = relationship("ActivityFeed", foreign_keys="ActivityFeed.project_id", back_populates="project")
    comments = relationship("TestComment", foreign_keys="TestComment.test_plan_id", cascade="all, delete-orphan")
    messages = relationship("Message", foreign_keys="Message.test_plan_id", cascade="all, delete-orphan")
    
    # For TestCase model:
    comments = relationship("TestComment", foreign_keys="TestComment.test_case_id", cascade="all, delete-orphan")
    messages = relationship("Message", foreign_keys="Message.test_case_id", cascade="all, delete-orphan")
    
    # For TestExecution model:
    comments = relationship("TestComment", foreign_keys="TestComment.test_execution_id", cascade="all, delete-orphan")
    messages = relationship("Message", foreign_keys="Message.test_execution_id", cascade="all, delete-orphan")
    
    # For TestResult model:
    comments = relationship("TestComment", foreign_keys="TestComment.test_result_id", cascade="all, delete-orphan")
    """
    return relationships_to_add