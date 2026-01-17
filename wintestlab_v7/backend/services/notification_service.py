"""
WinTestLab v7 - Notification Service
Day 8 Sprint 1 - Real-time Collaboration & WebSocket Backend Services

Handles user notifications, delivery methods, and notification preferences.
Provides real-time notification delivery through WebSocket and other channels.
"""

import json
import asyncio
from typing import Dict, List, Any, Optional, Union
from datetime import datetime, timedelta
from enum import Enum
import structlog

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, and_, or_, func
from sqlalchemy.orm import selectinload

from models.realtime import Notification, UserPresence
from models.user import User
from models.test import TestExecution, TestPlan, TestCase
from core.database import get_db_session
from services.websocket_manager import websocket_manager, MessagePriority
from services.realtime_events_service import realtime_events_service, EventType, BroadcastScope

logger = structlog.get_logger(__name__)


class NotificationType(Enum):
    """Notification types"""
    TEST_COMPLETION = "test_completion"
    TEST_FAILURE = "test_failure"
    TEST_ASSIGNED = "test_assigned"
    COMMENT_ADDED = "comment_added"
    EXECUTION_STARTED = "execution_started"
    EXECUTION_FAILED = "execution_failed"
    SYSTEM_ALERT = "system_alert"
    MAINTENANCE = "maintenance"
    USER_MENTION = "user_mention"
    PLAN_UPDATED = "plan_updated"
    DEFECT_CREATED = "defect_created"
    CUSTOM = "custom"


class NotificationPriority(Enum):
    """Notification priority levels"""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class DeliveryMethod(Enum):
    """Notification delivery methods"""
    IN_APP = "in_app"
    WEBSOCKET = "websocket"
    EMAIL = "email"
    PUSH = "push"


class DeliveryStatus(Enum):
    """Notification delivery status"""
    PENDING = "pending"
    DELIVERED = "delivered"
    FAILED = "failed"
    READ = "read"


class NotificationService:
    """
    Service for handling user notifications in WinTestLab.
    
    Features:
    - Multiple delivery methods (WebSocket, email, push)
    - Priority-based notification handling
    - User preference management
    - Notification aggregation and batching
    - Real-time delivery through WebSocket
    - Retry mechanism for failed deliveries
    """
    
    def __init__(self):
        # Default notification preferences
        self.default_preferences = {
            "test_completion": True,
            "test_failure": True,
            "comment_added": True,
            "user_mention": True,
            "system_alert": True,
            "email_notifications": False,
            "push_notifications": True,
            "batch_notifications": False,
            "quiet_hours_enabled": False,
            "quiet_hours_start": "22:00",
            "quiet_hours_end": "08:00"
        }
        
        # Notification templates
        self.templates = {
            "test_completion": {
                "title": "Test Completed",
                "message": "Test execution '{execution_name}' has completed successfully",
                "priority": NotificationPriority.NORMAL
            },
            "test_failure": {
                "title": "Test Failed",
                "message": "Test execution '{execution_name}' has failed",
                "priority": NotificationPriority.HIGH
            },
            "test_assigned": {
                "title": "Test Assigned",
                "message": "You have been assigned to test '{test_name}'",
                "priority": NotificationPriority.NORMAL
            },
            "comment_added": {
                "title": "New Comment",
                "message": "{commenter_name} added a comment to '{entity_name}'",
                "priority": NotificationPriority.NORMAL
            },
            "user_mention": {
                "title": "You were mentioned",
                "message": "{mention_author} mentioned you in '{context}'",
                "priority": NotificationPriority.HIGH
            },
            "system_alert": {
                "title": "System Alert",
                "message": "{alert_message}",
                "priority": NotificationPriority.URGENT
            }
        }
        
        # Statistics
        self.stats = {
            "notifications_created": 0,
            "notifications_delivered": 0,
            "notifications_failed": 0,
            "websocket_deliveries": 0,
            "email_deliveries": 0,
            "start_time": datetime.utcnow()
        }
        
        # Background task for processing notifications
        self._processor_task: Optional[asyncio.Task] = None
        
        logger.info("Notification service initialized")
    
    async def start_background_tasks(self):
        """Start background notification processing"""
        if not self._processor_task:
            self._processor_task = asyncio.create_task(self._process_notifications_loop())
            logger.info("Notification processor started")
    
    async def stop_background_tasks(self):
        """Stop background notification processing"""
        if self._processor_task:
            self._processor_task.cancel()
            try:
                await self._processor_task
            except asyncio.CancelledError:
                pass
            self._processor_task = None
            logger.info("Notification processor stopped")
    
    async def create_notification(
        self,
        user_id: Union[str, int],
        notification_type: Union[NotificationType, str],
        title: Optional[str] = None,
        message: Optional[str] = None,
        data: Optional[Dict[str, Any]] = None,
        entity_type: Optional[str] = None,
        entity_id: Optional[int] = None,
        priority: Optional[NotificationPriority] = None,
        delivery_methods: Optional[List[DeliveryMethod]] = None,
        expires_at: Optional[datetime] = None,
        auto_dismiss_after: Optional[int] = None
    ) -> Optional[int]:
        """
        Create a new notification for a user.
        
        Args:
            user_id: Target user ID
            notification_type: Type of notification
            title: Notification title (auto-generated if not provided)
            message: Notification message (auto-generated if not provided)
            data: Additional notification data
            entity_type: Type of related entity
            entity_id: ID of related entity
            priority: Notification priority
            delivery_methods: Preferred delivery methods
            expires_at: Expiration timestamp
            auto_dismiss_after: Auto-dismiss after N seconds
            
        Returns:
            int: Notification ID if created successfully
        """
        try:
            # Convert to int if string
            if isinstance(user_id, str):
                user_id = int(user_id)
            
            # Convert enum to string
            if isinstance(notification_type, NotificationType):
                notification_type_str = notification_type.value
            else:
                notification_type_str = notification_type
            
            # Get user preferences
            user_prefs = await self._get_user_preferences(user_id)
            
            # Check if user wants this notification type
            if not user_prefs.get(notification_type_str, True):
                logger.debug("Notification skipped due to user preferences", 
                           user_id=user_id, 
                           notification_type=notification_type_str)
                return None
            
            # Check quiet hours
            if await self._is_quiet_hours(user_id):
                logger.debug("Notification deferred due to quiet hours", 
                           user_id=user_id)
                # TODO: Implement quiet hours deferral
            
            # Generate title and message from template if not provided
            if not title or not message:
                template_data = await self._get_template_data(
                    notification_type_str, entity_type, entity_id, data or {}
                )
                
                template = self.templates.get(notification_type_str, {})
                title = title or template.get("title", "Notification").format(**template_data)
                message = message or template.get("message", "You have a new notification").format(**template_data)
                priority = priority or template.get("priority", NotificationPriority.NORMAL)
            
            # Set default priority
            if not priority:
                priority = NotificationPriority.NORMAL
            
            # Set default delivery methods
            if not delivery_methods:
                delivery_methods = [DeliveryMethod.WEBSOCKET]
                if user_prefs.get("email_notifications", False):
                    delivery_methods.append(DeliveryMethod.EMAIL)
                if user_prefs.get("push_notifications", True):
                    delivery_methods.append(DeliveryMethod.PUSH)
            
            # Store notification in database
            notification_id = await self._store_notification(
                user_id=user_id,
                notification_type=notification_type_str,
                title=title,
                message=message,
                data=data or {},
                entity_type=entity_type,
                entity_id=entity_id,
                priority=priority.value if isinstance(priority, NotificationPriority) else priority,
                delivery_methods=delivery_methods,
                expires_at=expires_at,
                auto_dismiss_after=auto_dismiss_after
            )
            
            if notification_id:
                # Trigger immediate delivery for real-time notifications
                await self._deliver_notification(notification_id)
                
                self.stats["notifications_created"] += 1
                
                logger.info("Notification created", 
                           notification_id=notification_id,
                           user_id=user_id,
                           type=notification_type_str,
                           priority=priority.value if isinstance(priority, NotificationPriority) else priority)
            
            return notification_id
            
        except Exception as e:
            self.stats["notifications_failed"] += 1
            logger.error("Failed to create notification", 
                        user_id=user_id,
                        notification_type=notification_type_str,
                        error=str(e))
            return None
    
    async def _store_notification(
        self,
        user_id: int,
        notification_type: str,
        title: str,
        message: str,
        data: Dict[str, Any],
        entity_type: Optional[str],
        entity_id: Optional[int],
        priority: str,
        delivery_methods: List[DeliveryMethod],
        expires_at: Optional[datetime],
        auto_dismiss_after: Optional[int]
    ) -> Optional[int]:
        """Store notification in database"""
        try:
            async with get_db_session() as db:
                # Create summary from message
                summary = message[:100] + "..." if len(message) > 100 else message
                
                notification = Notification(
                    user_id=user_id,
                    type=notification_type,
                    title=title,
                    message=message,
                    summary=summary,
                    priority=priority,
                    data=json.dumps(data),
                    entity_type=entity_type,
                    entity_id=entity_id,
                    delivery_method=delivery_methods[0].value if delivery_methods else "websocket",
                    expires_at=expires_at,
                    auto_dismiss_after=auto_dismiss_after
                )
                
                db.add(notification)
                await db.commit()
                await db.refresh(notification)
                
                return notification.id
                
        except Exception as e:
            logger.error("Failed to store notification", error=str(e))
            return None
    
    async def _deliver_notification(self, notification_id: int):
        """Deliver notification through configured methods"""
        try:
            async with get_db_session() as db:
                result = await db.execute(
                    select(Notification).where(Notification.id == notification_id)
                )
                notification = result.scalar_one_or_none()
                
                if not notification:
                    return
                
                # Check if already delivered
                if notification.delivery_status == DeliveryStatus.DELIVERED.value:
                    return
                
                # Deliver via WebSocket (real-time)
                websocket_delivered = await self._deliver_websocket(notification)
                
                # Deliver via other methods if configured
                email_delivered = await self._deliver_email(notification)
                push_delivered = await self._deliver_push(notification)
                
                # Update delivery status
                if websocket_delivered or email_delivered or push_delivered:
                    notification.delivery_status = DeliveryStatus.DELIVERED.value
                    notification.delivered_at = datetime.utcnow()
                    self.stats["notifications_delivered"] += 1
                else:
                    notification.delivery_status = DeliveryStatus.FAILED.value
                    self.stats["notifications_failed"] += 1
                
                await db.commit()
                
        except Exception as e:
            logger.error("Failed to deliver notification", 
                        notification_id=notification_id, 
                        error=str(e))
    
    async def _deliver_websocket(self, notification: Notification) -> bool:
        """Deliver notification via WebSocket"""
        try:
            message = {
                "type": "notification",
                "notification_id": notification.id,
                "notification_type": notification.type,
                "title": notification.title,
                "message": notification.message,
                "summary": notification.summary,
                "priority": notification.priority,
                "data": json.loads(notification.data) if notification.data else {},
                "entity_type": notification.entity_type,
                "entity_id": notification.entity_id,
                "created_at": notification.created_at.isoformat(),
                "expires_at": notification.expires_at.isoformat() if notification.expires_at else None,
                "action_url": notification.action_url
            }
            
            # Determine message priority for WebSocket
            ws_priority = MessagePriority.NORMAL
            if notification.priority == NotificationPriority.URGENT.value:
                ws_priority = MessagePriority.URGENT
            elif notification.priority == NotificationPriority.HIGH.value:
                ws_priority = MessagePriority.HIGH
            elif notification.priority == NotificationPriority.LOW.value:
                ws_priority = MessagePriority.LOW
            
            # Send to user
            sent_count = await websocket_manager.send_to_user(
                str(notification.user_id), message, ws_priority
            )
            
            if sent_count > 0:
                self.stats["websocket_deliveries"] += 1
                
                # Also broadcast as real-time event
                await realtime_events_service.create_event(
                    event_type=EventType.NOTIFICATION_SENT,
                    user_id=str(notification.user_id),
                    data={
                        "notification_id": notification.id,
                        "notification_type": notification.type,
                        "title": notification.title,
                        "priority": notification.priority
                    },
                    broadcast_scope=BroadcastScope.USER,
                    target_channels=[f"user_{notification.user_id}"]
                )
                
                return True
            
        except Exception as e:
            logger.error("Failed to deliver notification via WebSocket", 
                        notification_id=notification.id, 
                        error=str(e))
        
        return False
    
    async def _deliver_email(self, notification: Notification) -> bool:
        """Deliver notification via email (placeholder)"""
        # TODO: Implement email delivery
        logger.debug("Email delivery not implemented", notification_id=notification.id)
        return False
    
    async def _deliver_push(self, notification: Notification) -> bool:
        """Deliver notification via push notification (placeholder)"""
        # TODO: Implement push notification delivery
        logger.debug("Push notification delivery not implemented", notification_id=notification.id)
        return False
    
    async def _get_user_preferences(self, user_id: int) -> Dict[str, Any]:
        """Get user notification preferences"""
        try:
            async with get_db_session() as db:
                result = await db.execute(
                    select(UserPresence.notification_preferences)
                    .where(UserPresence.user_id == user_id)
                )
                prefs_json = result.scalar_one_or_none()
                
                if prefs_json:
                    return {**self.default_preferences, **json.loads(prefs_json)}
                
        except Exception as e:
            logger.warning("Failed to get user preferences", user_id=user_id, error=str(e))
        
        return self.default_preferences
    
    async def _is_quiet_hours(self, user_id: int) -> bool:
        """Check if user is in quiet hours"""
        try:
            prefs = await self._get_user_preferences(user_id)
            
            if not prefs.get("quiet_hours_enabled", False):
                return False
            
            now = datetime.utcnow().time()
            start_time = datetime.strptime(prefs.get("quiet_hours_start", "22:00"), "%H:%M").time()
            end_time = datetime.strptime(prefs.get("quiet_hours_end", "08:00"), "%H:%M").time()
            
            if start_time <= end_time:
                return start_time <= now <= end_time
            else:
                return now >= start_time or now <= end_time
            
        except Exception as e:
            logger.warning("Failed to check quiet hours", user_id=user_id, error=str(e))
        
        return False
    
    async def _get_template_data(
        self, 
        notification_type: str, 
        entity_type: Optional[str], 
        entity_id: Optional[int],
        data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Get template data for notification formatting"""
        template_data = {**data}
        
        try:
            if entity_type and entity_id:
                async with get_db_session() as db:
                    if entity_type == "test_execution":
                        result = await db.execute(
                            select(TestExecution)
                            .options(selectinload(TestExecution.test_plan))
                            .where(TestExecution.id == entity_id)
                        )
                        execution = result.scalar_one_or_none()
                        if execution:
                            template_data.update({
                                "execution_name": f"Execution #{execution.id}",
                                "test_plan_name": execution.test_plan.name if execution.test_plan else "Unknown",
                                "entity_name": f"Execution #{execution.id}"
                            })
                    
                    elif entity_type == "test_case":
                        result = await db.execute(
                            select(TestCase).where(TestCase.id == entity_id)
                        )
                        test_case = result.scalar_one_or_none()
                        if test_case:
                            template_data.update({
                                "test_name": test_case.name,
                                "entity_name": test_case.name
                            })
                    
                    elif entity_type == "test_plan":
                        result = await db.execute(
                            select(TestPlan).where(TestPlan.id == entity_id)
                        )
                        test_plan = result.scalar_one_or_none()
                        if test_plan:
                            template_data.update({
                                "plan_name": test_plan.name,
                                "entity_name": test_plan.name
                            })
            
        except Exception as e:
            logger.warning("Failed to get template data", error=str(e))
        
        return template_data
    
    async def _process_notifications_loop(self):
        """Background task to process pending notifications"""
        while True:
            try:
                await self._process_pending_notifications()
                await self._cleanup_old_notifications()
                await asyncio.sleep(30)  # Process every 30 seconds
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Error in notification processing loop", error=str(e))
                await asyncio.sleep(60)
    
    async def _process_pending_notifications(self):
        """Process pending notifications"""
        try:
            async with get_db_session() as db:
                result = await db.execute(
                    select(Notification)
                    .where(Notification.delivery_status == DeliveryStatus.PENDING.value)
                    .order_by(Notification.priority.desc(), Notification.created_at.asc())
                    .limit(50)
                )
                notifications = result.scalars().all()
                
                for notification in notifications:
                    await self._deliver_notification(notification.id)
                    await asyncio.sleep(0.1)  # Small delay to prevent overwhelming
                
        except Exception as e:
            logger.error("Failed to process pending notifications", error=str(e))
    
    async def _cleanup_old_notifications(self):
        """Clean up old and expired notifications"""
        try:
            async with get_db_session() as db:
                now = datetime.utcnow()
                
                # Delete expired notifications
                result = await db.execute(
                    delete(Notification)
                    .where(
                        and_(
                            Notification.expires_at.isnot(None),
                            Notification.expires_at < now
                        )
                    )
                )
                
                expired_count = result.rowcount
                
                # Delete old read notifications (older than 30 days)
                cutoff = now - timedelta(days=30)
                result = await db.execute(
                    delete(Notification)
                    .where(
                        and_(
                            Notification.is_read == 1,
                            Notification.created_at < cutoff
                        )
                    )
                )
                
                old_count = result.rowcount
                await db.commit()
                
                if expired_count > 0 or old_count > 0:
                    logger.info("Cleaned up notifications", 
                               expired=expired_count, 
                               old_read=old_count)
                
        except Exception as e:
            logger.error("Failed to cleanup old notifications", error=str(e))
    
    async def mark_notification_read(self, notification_id: int, user_id: int) -> bool:
        """Mark notification as read"""
        try:
            async with get_db_session() as db:
                result = await db.execute(
                    update(Notification)
                    .where(
                        and_(
                            Notification.id == notification_id,
                            Notification.user_id == user_id
                        )
                    )
                    .values(
                        is_read=1,
                        read_at=datetime.utcnow(),
                        delivery_status=DeliveryStatus.READ.value
                    )
                )
                
                await db.commit()
                return result.rowcount > 0
                
        except Exception as e:
            logger.error("Failed to mark notification as read", 
                        notification_id=notification_id, 
                        error=str(e))
            return False
    
    async def dismiss_notification(self, notification_id: int, user_id: int) -> bool:
        """Dismiss notification"""
        try:
            async with get_db_session() as db:
                result = await db.execute(
                    update(Notification)
                    .where(
                        and_(
                            Notification.id == notification_id,
                            Notification.user_id == user_id
                        )
                    )
                    .values(
                        is_dismissed=1,
                        dismissed_at=datetime.utcnow()
                    )
                )
                
                await db.commit()
                return result.rowcount > 0
                
        except Exception as e:
            logger.error("Failed to dismiss notification", 
                        notification_id=notification_id, 
                        error=str(e))
            return False
    
    async def get_user_notifications(
        self, 
        user_id: int, 
        limit: int = 50, 
        include_read: bool = True,
        notification_types: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """Get notifications for a user"""
        try:
            async with get_db_session() as db:
                query = select(Notification).where(Notification.user_id == user_id)
                
                if not include_read:
                    query = query.where(Notification.is_read == 0)
                
                if notification_types:
                    query = query.where(Notification.type.in_(notification_types))
                
                query = query.where(Notification.is_dismissed == 0)
                query = query.order_by(Notification.created_at.desc()).limit(limit)
                
                result = await db.execute(query)
                notifications = result.scalars().all()
                
                return [
                    {
                        "id": notif.id,
                        "type": notif.type,
                        "title": notif.title,
                        "message": notif.message,
                        "summary": notif.summary,
                        "priority": notif.priority,
                        "is_read": bool(notif.is_read),
                        "data": json.loads(notif.data) if notif.data else {},
                        "entity_type": notif.entity_type,
                        "entity_id": notif.entity_id,
                        "action_url": notif.action_url,
                        "created_at": notif.created_at.isoformat(),
                        "read_at": notif.read_at.isoformat() if notif.read_at else None,
                        "expires_at": notif.expires_at.isoformat() if notif.expires_at else None
                    }
                    for notif in notifications
                ]
                
        except Exception as e:
            logger.error("Failed to get user notifications", user_id=user_id, error=str(e))
            return []
    
    async def get_notification_summary(self, user_id: int) -> Dict[str, Any]:
        """Get notification summary for user"""
        try:
            async with get_db_session() as db:
                result = await db.execute(
                    select(
                        func.count(Notification.id).label("total"),
                        func.sum(func.case((Notification.is_read == 0, 1), else_=0)).label("unread"),
                        func.sum(func.case((and_(Notification.is_read == 0, Notification.priority == "urgent"), 1), else_=0)).label("urgent"),
                        func.sum(func.case((and_(Notification.is_read == 0, Notification.priority == "high"), 1), else_=0)).label("high")
                    )
                    .where(
                        and_(
                            Notification.user_id == user_id,
                            Notification.is_dismissed == 0,
                            or_(
                                Notification.expires_at.is_(None),
                                Notification.expires_at > datetime.utcnow()
                            )
                        )
                    )
                )
                
                summary = result.first()
                
                return {
                    "total_notifications": summary.total or 0,
                    "unread_count": summary.unread or 0,
                    "urgent_unread": summary.urgent or 0,
                    "high_unread": summary.high or 0,
                    "has_notifications": (summary.unread or 0) > 0
                }
                
        except Exception as e:
            logger.error("Failed to get notification summary", user_id=user_id, error=str(e))
            return {
                "total_notifications": 0,
                "unread_count": 0,
                "urgent_unread": 0,
                "high_unread": 0,
                "has_notifications": False
            }
    
    def get_stats(self) -> Dict[str, Any]:
        """Get service statistics"""
        uptime = (datetime.utcnow() - self.stats["start_time"]).total_seconds()
        
        return {
            **self.stats,
            "uptime_seconds": uptime,
            "delivery_success_rate": (
                self.stats["notifications_delivered"] / 
                (self.stats["notifications_delivered"] + self.stats["notifications_failed"])
                if (self.stats["notifications_delivered"] + self.stats["notifications_failed"]) > 0 else 1
            ),
            "websocket_delivery_rate": (
                self.stats["websocket_deliveries"] / self.stats["notifications_delivered"]
                if self.stats["notifications_delivered"] > 0 else 0
            )
        }


# Global notification service instance
notification_service = NotificationService()