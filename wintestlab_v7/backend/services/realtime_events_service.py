"""
WinTestLab v7 - Real-time Events Service
Day 8 Sprint 1 - Real-time Collaboration & WebSocket Backend Services

Handles real-time event creation, broadcasting, and delivery for test lifecycle events.
Integrates with WebSocket manager for efficient event distribution.
"""

import json
import asyncio
from typing import Dict, List, Any, Optional, Union
from datetime import datetime, timedelta
from enum import Enum
import structlog

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, and_, or_
from sqlalchemy.orm import selectinload

# Deferred imports to avoid circular dependencies
# from models.realtime import RealtimeEvent, UserPresence
# from models.test import TestCase, TestExecution, TestPlan, TestResult
# from models.user import User
from core.database import get_db_session
from services.websocket_manager import websocket_manager, MessagePriority

logger = structlog.get_logger(__name__)


class EventType(Enum):
    """Real-time event types"""
    # Test lifecycle events
    TEST_STARTED = "test_started"
    TEST_COMPLETED = "test_completed"
    TEST_FAILED = "test_failed"
    TEST_UPDATED = "test_updated"
    
    # Execution events
    EXECUTION_PROGRESS = "execution_progress"
    EXECUTION_PAUSED = "execution_paused"
    EXECUTION_RESUMED = "execution_resumed"
    EXECUTION_CANCELLED = "execution_cancelled"
    
    # User events
    USER_JOINED = "user_joined"
    USER_LEFT = "user_left"
    USER_TYPING = "user_typing"
    USER_PRESENCE_CHANGED = "user_presence_changed"
    
    # Collaboration events
    MESSAGE_SENT = "message_sent"
    COMMENT_ADDED = "comment_added"
    ANNOTATION_CREATED = "annotation_created"
    
    # System events
    STATUS_CHANGED = "status_changed"
    NOTIFICATION_SENT = "notification_sent"
    SYSTEM_ALERT = "system_alert"
    
    # Custom events
    CUSTOM = "custom"


class BroadcastScope(Enum):
    """Event broadcasting scope"""
    ALL = "all"  # Broadcast to all connected users
    PROJECT = "project"  # Broadcast to project team members
    TEAM = "team"  # Broadcast to specific team
    USER = "user"  # Send to specific user
    CHANNEL = "channel"  # Send to specific channel
    EXECUTION = "execution"  # Send to execution participants


class RealtimeEventsService:
    """
    Service for handling real-time events in WinTestLab.
    
    Features:
    - Event creation and validation
    - Intelligent broadcasting based on scope
    - Event persistence and replay
    - Integration with WebSocket manager
    - Performance optimization for high-volume events
    """
    
    def __init__(self):
        self.event_processors = {}
        self.event_filters = {}
        self._register_default_processors()
        
        # Statistics
        self.stats = {
            "events_created": 0,
            "events_broadcast": 0,
            "events_failed": 0,
            "start_time": datetime.utcnow()
        }
        
        logger.info("Real-time events service initialized")
    
    def _register_default_processors(self):
        """Register default event processors"""
        self.event_processors[EventType.TEST_STARTED] = self._process_test_started
        self.event_processors[EventType.TEST_COMPLETED] = self._process_test_completed
        self.event_processors[EventType.TEST_FAILED] = self._process_test_failed
        self.event_processors[EventType.EXECUTION_PROGRESS] = self._process_execution_progress
        self.event_processors[EventType.USER_JOINED] = self._process_user_joined
        self.event_processors[EventType.USER_LEFT] = self._process_user_left
        self.event_processors[EventType.MESSAGE_SENT] = self._process_message_sent
        self.event_processors[EventType.COMMENT_ADDED] = self._process_comment_added
    
    async def create_event(
        self,
        event_type: Union[EventType, str],
        user_id: Optional[str] = None,
        data: Optional[Dict[str, Any]] = None,
        entity_type: Optional[str] = None,
        entity_id: Optional[int] = None,
        broadcast_scope: BroadcastScope = BroadcastScope.ALL,
        target_channels: Optional[List[str]] = None,
        priority: MessagePriority = MessagePriority.NORMAL,
        is_persistent: bool = False,
        ttl_seconds: int = 3600
    ) -> Optional[int]:
        """
        Create and broadcast a real-time event.
        
        Args:
            event_type: Type of event
            user_id: User who triggered the event
            data: Event data payload
            entity_type: Type of entity affected (test_case, execution, etc.)
            entity_id: ID of affected entity
            broadcast_scope: Broadcasting scope
            target_channels: Specific channels to broadcast to
            priority: Event priority
            is_persistent: Whether to store event for replay
            ttl_seconds: Time to live for the event
            
        Returns:
            int: Event ID if created successfully
        """
        try:
            # Convert enum to string
            if isinstance(event_type, EventType):
                event_type_str = event_type.value
            else:
                event_type_str = event_type
            
            # Validate event data
            if not self._validate_event_data(event_type_str, data):
                logger.warning("Invalid event data", event_type=event_type_str)
                return None
            
            # Create event in database if persistent
            event_id = None
            if is_persistent:
                event_id = await self._store_event(
                    event_type=event_type_str,
                    user_id=user_id,
                    data=data or {},
                    entity_type=entity_type,
                    entity_id=entity_id,
                    broadcast_scope=broadcast_scope.value,
                    target_channels=target_channels or [],
                    priority=priority.value,
                    ttl_seconds=ttl_seconds
                )
            
            # Process event through registered processors
            processed_data = await self._process_event(event_type_str, data or {}, user_id)
            
            # Create WebSocket message
            message = {
                "type": "realtime_event",
                "event_id": event_id,
                "event_type": event_type_str,
                "user_id": user_id,
                "data": processed_data,
                "entity_type": entity_type,
                "entity_id": entity_id,
                "timestamp": datetime.utcnow().isoformat(),
                "priority": priority.value
            }
            
            # Broadcast event
            broadcast_count = await self._broadcast_event(
                message, broadcast_scope, target_channels, user_id
            )
            
            # Update statistics
            self.stats["events_created"] += 1
            if broadcast_count > 0:
                self.stats["events_broadcast"] += 1
            
            logger.info("Real-time event created", 
                       event_type=event_type_str, 
                       event_id=event_id,
                       broadcast_count=broadcast_count,
                       user_id=user_id)
            
            return event_id
            
        except Exception as e:
            self.stats["events_failed"] += 1
            logger.error("Failed to create real-time event", 
                        event_type=event_type_str, 
                        error=str(e))
            return None
    
    async def _store_event(
        self,
        event_type: str,
        user_id: Optional[str],
        data: Dict[str, Any],
        entity_type: Optional[str],
        entity_id: Optional[int],
        broadcast_scope: str,
        target_channels: List[str],
        priority: str,
        ttl_seconds: int
    ) -> Optional[int]:
        """Store event in database"""
        try:
            async with get_db_session() as db:
                event = RealtimeEvent(
                    event_type=event_type,
                    user_id=int(user_id) if user_id else None,
                    data=json.dumps(data),
                    entity_type=entity_type,
                    entity_id=entity_id,
                    broadcast_scope=broadcast_scope,
                    target_channels=json.dumps(target_channels),
                    priority=priority,
                    is_persistent=1,
                    ttl_seconds=ttl_seconds,
                    expires_at=datetime.utcnow() + timedelta(seconds=ttl_seconds)
                )
                
                db.add(event)
                await db.commit()
                await db.refresh(event)
                
                return event.id
                
        except Exception as e:
            logger.error("Failed to store event", error=str(e))
            return None
    
    async def _broadcast_event(
        self,
        message: Dict[str, Any],
        broadcast_scope: BroadcastScope,
        target_channels: Optional[List[str]],
        exclude_user: Optional[str] = None
    ) -> int:
        """Broadcast event through WebSocket manager"""
        broadcast_count = 0
        
        try:
            if broadcast_scope == BroadcastScope.ALL:
                # Broadcast to all connected users
                broadcast_count = await websocket_manager.broadcast_to_all(
                    message, MessagePriority.NORMAL
                )
            
            elif broadcast_scope == BroadcastScope.CHANNEL and target_channels:
                # Broadcast to specific channels
                for channel in target_channels:
                    count = await websocket_manager.broadcast_to_channel(
                        channel, message, exclude_user, MessagePriority.NORMAL
                    )
                    broadcast_count += count
            
            elif broadcast_scope == BroadcastScope.USER and exclude_user:
                # Send to specific user (inverse logic - exclude_user is actually target)
                count = await websocket_manager.send_to_user(
                    exclude_user, message, MessagePriority.NORMAL
                )
                broadcast_count = count
            
            elif broadcast_scope == BroadcastScope.PROJECT:
                # Broadcast to project channels
                if message.get("entity_type") == "test_execution" and message.get("entity_id"):
                    # Get project-specific channels
                    project_channels = await self._get_project_channels(message["entity_id"])
                    for channel in project_channels:
                        count = await websocket_manager.broadcast_to_channel(
                            channel, message, exclude_user, MessagePriority.NORMAL
                        )
                        broadcast_count += count
            
            elif broadcast_scope == BroadcastScope.EXECUTION:
                # Broadcast to execution-specific channel
                if message.get("entity_type") == "test_execution" and message.get("entity_id"):
                    execution_channel = f"execution_{message['entity_id']}"
                    broadcast_count = await websocket_manager.broadcast_to_channel(
                        execution_channel, message, exclude_user, MessagePriority.NORMAL
                    )
            
        except Exception as e:
            logger.error("Failed to broadcast event", error=str(e))
        
        return broadcast_count
    
    async def _get_project_channels(self, execution_id: int) -> List[str]:
        """Get project-specific channels for an execution"""
        try:
            async with get_db_session() as db:
                result = await db.execute(
                    select(TestExecution.test_plan_id)
                    .where(TestExecution.id == execution_id)
                )
                test_plan_id = result.scalar_one_or_none()
                
                if test_plan_id:
                    return [
                        f"project_{test_plan_id}",
                        f"execution_{execution_id}",
                        "general"
                    ]
                
        except Exception as e:
            logger.error("Failed to get project channels", error=str(e))
        
        return ["general"]
    
    async def _process_event(
        self, 
        event_type: str, 
        data: Dict[str, Any], 
        user_id: Optional[str]
    ) -> Dict[str, Any]:
        """Process event through registered processors"""
        try:
            event_enum = EventType(event_type)
            if event_enum in self.event_processors:
                processor = self.event_processors[event_enum]
                return await processor(data, user_id)
        except (ValueError, KeyError):
            pass
        
        # Return original data if no processor found
        return data
    
    async def _process_test_started(self, data: Dict[str, Any], user_id: Optional[str]) -> Dict[str, Any]:
        """Process test started event"""
        try:
            execution_id = data.get("execution_id")
            if execution_id:
                async with get_db_session() as db:
                    result = await db.execute(
                        select(TestExecution)
                        .options(selectinload(TestExecution.test_plan))
                        .where(TestExecution.id == execution_id)
                    )
                    execution = result.scalar_one_or_none()
                    
                    if execution:
                        data.update({
                            "test_plan_name": execution.test_plan.name if execution.test_plan else "Unknown",
                            "execution_name": f"Execution #{execution.id}",
                            "started_at": execution.started_at.isoformat() if execution.started_at else None,
                            "estimated_duration": execution.estimated_duration_ms
                        })
        except Exception as e:
            logger.error("Failed to process test started event", error=str(e))
        
        return data
    
    async def _process_test_completed(self, data: Dict[str, Any], user_id: Optional[str]) -> Dict[str, Any]:
        """Process test completed event"""
        try:
            execution_id = data.get("execution_id")
            if execution_id:
                async with get_db_session() as db:
                    result = await db.execute(
                        select(TestExecution)
                        .options(selectinload(TestExecution.test_plan))
                        .where(TestExecution.id == execution_id)
                    )
                    execution = result.scalar_one_or_none()
                    
                    if execution:
                        data.update({
                            "test_plan_name": execution.test_plan.name if execution.test_plan else "Unknown",
                            "execution_name": f"Execution #{execution.id}",
                            "completed_at": execution.completed_at.isoformat() if execution.completed_at else None,
                            "duration_ms": execution.duration_ms,
                            "status": execution.status,
                            "success_rate": self._calculate_success_rate(execution_id)
                        })
        except Exception as e:
            logger.error("Failed to process test completed event", error=str(e))
        
        return data
    
    async def _process_test_failed(self, data: Dict[str, Any], user_id: Optional[str]) -> Dict[str, Any]:
        """Process test failed event"""
        try:
            execution_id = data.get("execution_id")
            if execution_id:
                async with get_db_session() as db:
                    result = await db.execute(
                        select(TestExecution)
                        .options(selectinload(TestExecution.test_plan))
                        .where(TestExecution.id == execution_id)
                    )
                    execution = result.scalar_one_or_none()
                    
                    if execution:
                        data.update({
                            "test_plan_name": execution.test_plan.name if execution.test_plan else "Unknown",
                            "execution_name": f"Execution #{execution.id}",
                            "failed_at": execution.completed_at.isoformat() if execution.completed_at else None,
                            "error_message": execution.error_message,
                            "failure_reason": data.get("failure_reason", "Unknown error")
                        })
        except Exception as e:
            logger.error("Failed to process test failed event", error=str(e))
        
        return data
    
    async def _process_execution_progress(self, data: Dict[str, Any], user_id: Optional[str]) -> Dict[str, Any]:
        """Process execution progress event"""
        try:
            execution_id = data.get("execution_id")
            progress = data.get("progress", 0)
            
            data.update({
                "progress_percentage": min(100, max(0, progress)),
                "execution_channel": f"execution_{execution_id}",
                "estimated_completion": self._estimate_completion_time(execution_id, progress)
            })
        except Exception as e:
            logger.error("Failed to process execution progress event", error=str(e))
        
        return data
    
    async def _process_user_joined(self, data: Dict[str, Any], user_id: Optional[str]) -> Dict[str, Any]:
        """Process user joined event"""
        try:
            if user_id:
                async with get_db_session() as db:
                    result = await db.execute(
                        select(User).where(User.id == int(user_id))
                    )
                    user = result.scalar_one_or_none()
                    
                    if user:
                        data.update({
                            "username": user.username,
                            "full_name": user.full_name,
                            "joined_at": datetime.utcnow().isoformat()
                        })
        except Exception as e:
            logger.error("Failed to process user joined event", error=str(e))
        
        return data
    
    async def _process_user_left(self, data: Dict[str, Any], user_id: Optional[str]) -> Dict[str, Any]:
        """Process user left event"""
        try:
            if user_id:
                async with get_db_session() as db:
                    result = await db.execute(
                        select(User).where(User.id == int(user_id))
                    )
                    user = result.scalar_one_or_none()
                    
                    if user:
                        data.update({
                            "username": user.username,
                            "full_name": user.full_name,
                            "left_at": datetime.utcnow().isoformat()
                        })
        except Exception as e:
            logger.error("Failed to process user left event", error=str(e))
        
        return data
    
    async def _process_message_sent(self, data: Dict[str, Any], user_id: Optional[str]) -> Dict[str, Any]:
        """Process message sent event"""
        try:
            if user_id:
                async with get_db_session() as db:
                    result = await db.execute(
                        select(User).where(User.id == int(user_id))
                    )
                    user = result.scalar_one_or_none()
                    
                    if user:
                        data.update({
                            "sender_username": user.username,
                            "sender_name": user.full_name,
                            "message_id": data.get("message_id"),
                            "channel": data.get("channel", "general")
                        })
        except Exception as e:
            logger.error("Failed to process message sent event", error=str(e))
        
        return data
    
    async def _process_comment_added(self, data: Dict[str, Any], user_id: Optional[str]) -> Dict[str, Any]:
        """Process comment added event"""
        try:
            if user_id:
                async with get_db_session() as db:
                    result = await db.execute(
                        select(User).where(User.id == int(user_id))
                    )
                    user = result.scalar_one_or_none()
                    
                    if user:
                        data.update({
                            "commenter_username": user.username,
                            "commenter_name": user.full_name,
                            "comment_id": data.get("comment_id"),
                            "comment_preview": data.get("comment", "")[:100]
                        })
        except Exception as e:
            logger.error("Failed to process comment added event", error=str(e))
        
        return data
    
    def _calculate_success_rate(self, execution_id: int) -> float:
        """Calculate success rate for execution (mock implementation)"""
        # TODO: Implement actual success rate calculation
        return 85.5
    
    def _estimate_completion_time(self, execution_id: int, progress: float) -> Optional[str]:
        """Estimate completion time based on progress"""
        # TODO: Implement actual completion time estimation
        if progress > 0:
            # Simple linear estimation
            remaining_minutes = int((100 - progress) * 0.5)  # 0.5 minutes per percent
            completion_time = datetime.utcnow() + timedelta(minutes=remaining_minutes)
            return completion_time.isoformat()
        return None
    
    def _validate_event_data(self, event_type: str, data: Optional[Dict[str, Any]]) -> bool:
        """Validate event data based on event type"""
        if not data:
            return True  # Empty data is valid for some events
        
        required_fields = {
            "test_started": ["execution_id"],
            "test_completed": ["execution_id"],
            "test_failed": ["execution_id"],
            "execution_progress": ["execution_id", "progress"],
            "message_sent": ["message", "channel"],
            "comment_added": ["comment"]
        }
        
        if event_type in required_fields:
            return all(field in data for field in required_fields[event_type])
        
        return True  # Unknown event types are valid
    
    async def get_recent_events(
        self, 
        limit: int = 50, 
        event_types: Optional[List[str]] = None,
        user_id: Optional[str] = None,
        since: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """Get recent events for replay or history"""
        try:
            async with get_db_session() as db:
                query = select(RealtimeEvent).where(RealtimeEvent.is_persistent == 1)
                
                if event_types:
                    query = query.where(RealtimeEvent.event_type.in_(event_types))
                
                if user_id:
                    query = query.where(RealtimeEvent.user_id == int(user_id))
                
                if since:
                    query = query.where(RealtimeEvent.created_at >= since)
                
                query = query.order_by(RealtimeEvent.created_at.desc()).limit(limit)
                
                result = await db.execute(query)
                events = result.scalars().all()
                
                return [
                    {
                        "id": event.id,
                        "event_type": event.event_type,
                        "user_id": event.user_id,
                        "data": json.loads(event.data) if event.data else {},
                        "entity_type": event.entity_type,
                        "entity_id": event.entity_id,
                        "created_at": event.created_at.isoformat(),
                        "priority": event.priority
                    }
                    for event in events
                ]
                
        except Exception as e:
            logger.error("Failed to get recent events", error=str(e))
            return []
    
    async def cleanup_expired_events(self):
        """Clean up expired events"""
        try:
            async with get_db_session() as db:
                # Delete expired events
                result = await db.execute(
                    delete(RealtimeEvent)
                    .where(
                        and_(
                            RealtimeEvent.expires_at.isnot(None),
                            RealtimeEvent.expires_at < datetime.utcnow()
                        )
                    )
                )
                
                deleted_count = result.rowcount
                await db.commit()
                
                if deleted_count > 0:
                    logger.info("Cleaned up expired events", count=deleted_count)
                
                return deleted_count
                
        except Exception as e:
            logger.error("Failed to cleanup expired events", error=str(e))
            return 0
    
    def register_event_processor(self, event_type: EventType, processor: callable):
        """Register custom event processor"""
        self.event_processors[event_type] = processor
    
    def get_stats(self) -> Dict[str, Any]:
        """Get service statistics"""
        uptime = (datetime.utcnow() - self.stats["start_time"]).total_seconds()
        
        return {
            **self.stats,
            "uptime_seconds": uptime,
            "registered_processors": len(self.event_processors),
            "success_rate": (
                self.stats["events_created"] / 
                (self.stats["events_created"] + self.stats["events_failed"])
                if (self.stats["events_created"] + self.stats["events_failed"]) > 0 else 1
            )
        }


# Global real-time events service instance
realtime_events_service = RealtimeEventsService()