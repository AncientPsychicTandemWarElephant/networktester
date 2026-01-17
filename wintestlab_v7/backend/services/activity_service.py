"""
WinTestLab v7 - Activity Service
Day 8 Sprint 1 - Real-time Collaboration & WebSocket Backend Services

Handles activity feed management, team awareness, and audit trail.
Provides real-time activity updates and comprehensive team collaboration tracking.
"""

import json
import asyncio
from typing import Dict, List, Any, Optional, Union
from datetime import datetime, timedelta
from enum import Enum
import structlog

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, and_, or_, func, desc
from sqlalchemy.orm import selectinload

from models.realtime import ActivityFeed
from models.user import User
from models.test import TestCase, TestExecution, TestPlan, TestResult
from core.database import get_db_session
from services.websocket_manager import websocket_manager, MessagePriority
from services.realtime_events_service import realtime_events_service, EventType, BroadcastScope

logger = structlog.get_logger(__name__)


class ActivityAction(Enum):
    """Activity actions"""
    CREATED = "created"
    UPDATED = "updated"
    DELETED = "deleted"
    EXECUTED = "executed"
    COMPLETED = "completed"
    FAILED = "failed"
    COMMENTED = "commented"
    ASSIGNED = "assigned"
    UNASSIGNED = "unassigned"
    APPROVED = "approved"
    REJECTED = "rejected"
    STARTED = "started"
    PAUSED = "paused"
    RESUMED = "resumed"
    CANCELLED = "cancelled"
    ARCHIVED = "archived"
    JOINED = "joined"
    LEFT = "left"
    INVITED = "invited"
    PROMOTED = "promoted"
    DEMOTED = "demoted"


class ActivityEntityType(Enum):
    """Activity entity types"""
    TEST_CASE = "test_case"
    TEST_PLAN = "test_plan"
    TEST_EXECUTION = "test_execution"
    TEST_RESULT = "test_result"
    COMMENT = "comment"
    MESSAGE = "message"
    USER = "user"
    NOTIFICATION = "notification"
    PROJECT = "project"
    ENVIRONMENT = "environment"
    ARTIFACT = "artifact"
    DEFECT = "defect"


class ActivityCategory(Enum):
    """Activity categories"""
    GENERAL = "general"
    TESTING = "testing"
    COLLABORATION = "collaboration"
    ADMINISTRATION = "administration"
    SYSTEM = "system"


class ActivityImportance(Enum):
    """Activity importance levels"""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"


class ActivityVisibility(Enum):
    """Activity visibility levels"""
    PRIVATE = "private"
    TEAM = "team"
    PROJECT = "project"
    PUBLIC = "public"


class ActivityService:
    """
    Service for managing activity feeds and team awareness in WinTestLab.
    
    Features:
    - Comprehensive activity tracking
    - Real-time activity broadcasting
    - Activity aggregation and summarization
    - Team awareness and collaboration insights
    - Activity filtering and search
    - Audit trail and compliance
    """
    
    def __init__(self):
        # Activity aggregation cache: {aggregation_key: activity_data}
        self.aggregation_cache: Dict[str, Dict[str, Any]] = {}
        
        # Recent activities for quick access: {user_id: [recent_activities]}
        self.recent_activities: Dict[str, List[Dict[str, Any]]] = {}
        
        # Activity rate limiting: {user_id: activity_count}
        self.activity_counts: Dict[str, int] = {}
        
        # Configuration
        self.max_activities_per_user_per_minute = 30
        self.aggregation_window_minutes = 5
        self.recent_activities_limit = 100
        
        # Statistics
        self.stats = {
            "activities_created": 0,
            "activities_aggregated": 0,
            "activities_broadcast": 0,
            "real_time_activities": 0,
            "start_time": datetime.utcnow()
        }
        
        # Background tasks
        self._aggregation_task: Optional[asyncio.Task] = None
        self._cleanup_task: Optional[asyncio.Task] = None
        
        logger.info("Activity service initialized")
    
    async def start_background_tasks(self):
        """Start background maintenance tasks"""
        if not self._aggregation_task:
            self._aggregation_task = asyncio.create_task(self._aggregation_loop())
        
        if not self._cleanup_task:
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
        
        logger.info("Activity service background tasks started")
    
    async def stop_background_tasks(self):
        """Stop background maintenance tasks"""
        if self._aggregation_task:
            self._aggregation_task.cancel()
            try:
                await self._aggregation_task
            except asyncio.CancelledError:
                pass
            self._aggregation_task = None
        
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
            self._cleanup_task = None
        
        logger.info("Activity service background tasks stopped")
    
    async def create_activity(
        self,
        user_id: Union[str, int],
        action: Union[ActivityAction, str],
        entity_type: Union[ActivityEntityType, str],
        entity_id: int,
        entity_name: Optional[str] = None,
        target_user_id: Optional[Union[str, int]] = None,
        category: ActivityCategory = ActivityCategory.GENERAL,
        importance: ActivityImportance = ActivityImportance.NORMAL,
        visibility: ActivityVisibility = ActivityVisibility.TEAM,
        project_id: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None,
        previous_values: Optional[Dict[str, Any]] = None,
        new_values: Optional[Dict[str, Any]] = None,
        is_real_time: bool = True,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> Optional[int]:
        """
        Create a new activity entry.
        
        Args:
            user_id: User performing the action
            action: Action performed
            entity_type: Type of entity affected
            entity_id: ID of affected entity
            entity_name: Display name of entity
            target_user_id: User affected by the action
            category: Activity category
            importance: Activity importance
            visibility: Activity visibility
            project_id: Associated project
            metadata: Additional activity metadata
            previous_values: Previous values for updates
            new_values: New values for updates
            is_real_time: Should appear in real-time feeds
            ip_address: IP address of action performer
            user_agent: User agent of action performer
            
        Returns:
            int: Activity ID if created successfully
        """
        try:
            # Convert types
            if isinstance(user_id, str):
                user_id = int(user_id)
            
            if target_user_id and isinstance(target_user_id, str):
                target_user_id = int(target_user_id)
            
            if isinstance(action, ActivityAction):
                action_str = action.value
            else:
                action_str = action
            
            if isinstance(entity_type, ActivityEntityType):
                entity_type_str = entity_type.value
            else:
                entity_type_str = entity_type
            
            # Check rate limiting
            if not await self._check_activity_rate_limit(user_id):
                logger.warning("Activity rate limit exceeded", user_id=user_id)
                return None
            
            # Generate aggregation key for similar activities
            aggregation_key = self._generate_aggregation_key(
                user_id, action_str, entity_type_str, category.value
            )
            
            # Check if this activity should be aggregated
            should_aggregate = await self._should_aggregate_activity(
                aggregation_key, entity_id, metadata or {}
            )
            
            if should_aggregate:
                return await self._aggregate_activity(
                    aggregation_key, user_id, action_str, entity_type_str,
                    entity_id, entity_name, category, importance
                )
            
            # Get entity name if not provided
            if not entity_name:
                entity_name = await self._get_entity_display_name(entity_type_str, entity_id)
            
            # Generate human-readable action display
            action_display = self._generate_action_display(action_str, entity_type_str, entity_name)
            
            # Store activity in database
            activity_id = await self._store_activity(
                user_id=user_id,
                action=action_str,
                action_display=action_display,
                entity_type=entity_type_str,
                entity_id=entity_id,
                entity_name=entity_name,
                target_user_id=target_user_id,
                category=category.value,
                importance=importance.value,
                visibility=visibility.value,
                project_id=project_id,
                metadata=metadata or {},
                previous_values=previous_values or {},
                new_values=new_values or {},
                is_real_time=is_real_time,
                ip_address=ip_address,
                user_agent=user_agent
            )
            
            if activity_id:
                # Update cache and recent activities
                await self._update_activity_cache(activity_id, user_id)
                
                # Broadcast activity if real-time
                if is_real_time:
                    await self._broadcast_activity(activity_id, visibility)
                
                # Update statistics
                self.stats["activities_created"] += 1
                if is_real_time:
                    self.stats["real_time_activities"] += 1
                
                logger.debug("Activity created", 
                           activity_id=activity_id,
                           user_id=user_id,
                           action=action_str,
                           entity_type=entity_type_str,
                           entity_id=entity_id)
            
            return activity_id
            
        except Exception as e:
            logger.error("Failed to create activity", 
                        user_id=user_id,
                        action=action_str,
                        entity_type=entity_type_str,
                        error=str(e))
            return None
    
    async def _store_activity(
        self,
        user_id: int,
        action: str,
        action_display: str,
        entity_type: str,
        entity_id: int,
        entity_name: str,
        target_user_id: Optional[int],
        category: str,
        importance: str,
        visibility: str,
        project_id: Optional[int],
        metadata: Dict[str, Any],
        previous_values: Dict[str, Any],
        new_values: Dict[str, Any],
        is_real_time: bool,
        ip_address: Optional[str],
        user_agent: Optional[str]
    ) -> Optional[int]:
        """Store activity in database"""
        try:
            async with get_db_session() as db:
                activity = ActivityFeed(
                    user_id=user_id,
                    target_user_id=target_user_id,
                    action=action,
                    action_display=action_display,
                    entity_type=entity_type,
                    entity_id=entity_id,
                    entity_name=entity_name,
                    metadata=json.dumps(metadata),
                    previous_values=json.dumps(previous_values),
                    new_values=json.dumps(new_values),
                    category=category,
                    importance=importance,
                    visibility=visibility,
                    project_id=project_id,
                    is_real_time=1 if is_real_time else 0,
                    ip_address=ip_address,
                    user_agent=user_agent
                )
                
                db.add(activity)
                await db.commit()
                await db.refresh(activity)
                
                return activity.id
                
        except Exception as e:
            logger.error("Failed to store activity", error=str(e))
            return None
    
    async def _get_entity_display_name(self, entity_type: str, entity_id: int) -> str:
        """Get display name for entity"""
        try:
            async with get_db_session() as db:
                if entity_type == "test_case":
                    result = await db.execute(
                        select(TestCase.name).where(TestCase.id == entity_id)
                    )
                    name = result.scalar_one_or_none()
                    return name or f"Test Case #{entity_id}"
                
                elif entity_type == "test_plan":
                    result = await db.execute(
                        select(TestPlan.name).where(TestPlan.id == entity_id)
                    )
                    name = result.scalar_one_or_none()
                    return name or f"Test Plan #{entity_id}"
                
                elif entity_type == "test_execution":
                    result = await db.execute(
                        select(TestExecution)
                        .options(selectinload(TestExecution.test_plan))
                        .where(TestExecution.id == entity_id)
                    )
                    execution = result.scalar_one_or_none()
                    if execution and execution.test_plan:
                        return f"Execution #{entity_id} - {execution.test_plan.name}"
                    return f"Test Execution #{entity_id}"
                
                elif entity_type == "user":
                    result = await db.execute(
                        select(User.full_name).where(User.id == entity_id)
                    )
                    name = result.scalar_one_or_none()
                    return name or f"User #{entity_id}"
                
        except Exception as e:
            logger.error("Failed to get entity display name", error=str(e))
        
        return f"{entity_type.replace('_', ' ').title()} #{entity_id}"
    
    def _generate_action_display(self, action: str, entity_type: str, entity_name: str) -> str:
        """Generate human-readable action display"""
        try:
            action_map = {
                "created": "created",
                "updated": "updated",
                "deleted": "deleted",
                "executed": "executed",
                "completed": "completed",
                "failed": "failed during execution",
                "commented": "commented on",
                "assigned": "was assigned to",
                "unassigned": "was unassigned from",
                "started": "started",
                "paused": "paused",
                "resumed": "resumed",
                "cancelled": "cancelled"
            }
            
            action_verb = action_map.get(action, action)
            entity_display = entity_type.replace("_", " ")
            
            return f"{action_verb} {entity_display} '{entity_name}'"
            
        except Exception as e:
            logger.error("Failed to generate action display", error=str(e))
            return f"{action} {entity_type} {entity_name}"
    
    def _generate_aggregation_key(
        self, 
        user_id: int, 
        action: str, 
        entity_type: str, 
        category: str
    ) -> str:
        """Generate aggregation key for similar activities"""
        # Include time window in key for time-based aggregation
        now = datetime.utcnow()
        time_window = now.strftime("%Y-%m-%d-%H-%M")[:-1] + "0"  # 10-minute windows
        
        return f"{user_id}:{action}:{entity_type}:{category}:{time_window}"
    
    async def _should_aggregate_activity(
        self, 
        aggregation_key: str, 
        entity_id: int, 
        metadata: Dict[str, Any]
    ) -> bool:
        """Determine if activity should be aggregated"""
        try:
            # Don't aggregate critical activities
            if metadata.get("importance") == "critical":
                return False
            
            # Check if we have recent similar activities
            if aggregation_key in self.aggregation_cache:
                cache_entry = self.aggregation_cache[aggregation_key]
                
                # Check if within aggregation window
                time_diff = datetime.utcnow() - cache_entry["last_updated"]
                if time_diff.total_seconds() < self.aggregation_window_minutes * 60:
                    return True
            
            return False
            
        except Exception as e:
            logger.error("Failed to check aggregation", error=str(e))
            return False
    
    async def _aggregate_activity(
        self,
        aggregation_key: str,
        user_id: int,
        action: str,
        entity_type: str,
        entity_id: int,
        entity_name: str,
        category: ActivityCategory,
        importance: ActivityImportance
    ) -> Optional[int]:
        """Aggregate similar activity"""
        try:
            if aggregation_key in self.aggregation_cache:
                # Update existing aggregation
                cache_entry = self.aggregation_cache[aggregation_key]
                cache_entry["count"] += 1
                cache_entry["entity_ids"].add(entity_id)
                cache_entry["last_updated"] = datetime.utcnow()
                
                # Update database record
                async with get_db_session() as db:
                    result = await db.execute(
                        update(ActivityFeed)
                        .where(ActivityFeed.id == cache_entry["activity_id"])
                        .values(
                            aggregation_count=cache_entry["count"],
                            metadata=json.dumps({
                                "entity_ids": list(cache_entry["entity_ids"]),
                                "latest_entity_name": entity_name
                            })
                        )
                    )
                    await db.commit()
                
                self.stats["activities_aggregated"] += 1
                
                return cache_entry["activity_id"]
            else:
                # Create new aggregated activity
                activity_id = await self._store_activity(
                    user_id=user_id,
                    action=action,
                    action_display=f"{action} multiple {entity_type.replace('_', ' ')}s",
                    entity_type=entity_type,
                    entity_id=entity_id,
                    entity_name=f"{entity_name} and others",
                    target_user_id=None,
                    category=category.value,
                    importance=importance.value,
                    visibility="team",
                    project_id=None,
                    metadata={"entity_ids": [entity_id], "latest_entity_name": entity_name},
                    previous_values={},
                    new_values={},
                    is_real_time=True,
                    ip_address=None,
                    user_agent=None
                )
                
                if activity_id:
                    # Cache aggregation info
                    self.aggregation_cache[aggregation_key] = {
                        "activity_id": activity_id,
                        "count": 1,
                        "entity_ids": {entity_id},
                        "last_updated": datetime.utcnow()
                    }
                
                return activity_id
                
        except Exception as e:
            logger.error("Failed to aggregate activity", error=str(e))
            return None
    
    async def _check_activity_rate_limit(self, user_id: int) -> bool:
        """Check if user has exceeded activity rate limits"""
        try:
            user_key = str(user_id)
            now = datetime.utcnow()
            minute_key = now.strftime("%Y-%m-%d-%H-%M")
            
            current_count = self.activity_counts.get(f"{user_key}:{minute_key}", 0)
            
            if current_count >= self.max_activities_per_user_per_minute:
                return False
            
            self.activity_counts[f"{user_key}:{minute_key}"] = current_count + 1
            
            # Clean up old entries
            cutoff_time = now - timedelta(minutes=5)
            cutoff_key = cutoff_time.strftime("%Y-%m-%d-%H-%M")
            
            keys_to_remove = [
                key for key in self.activity_counts.keys()
                if key.split(":")[-1] < cutoff_key
            ]
            
            for key in keys_to_remove:
                del self.activity_counts[key]
            
            return True
            
        except Exception as e:
            logger.error("Failed to check activity rate limit", error=str(e))
            return True  # Allow on error
    
    async def _update_activity_cache(self, activity_id: int, user_id: int):
        """Update activity cache and recent activities"""
        try:
            user_key = str(user_id)
            
            # Get activity data
            activity_data = await self._get_activity_by_id(activity_id)
            
            if activity_data:
                # Update recent activities for user
                if user_key not in self.recent_activities:
                    self.recent_activities[user_key] = []
                
                self.recent_activities[user_key].insert(0, activity_data)
                
                # Limit recent activities
                if len(self.recent_activities[user_key]) > self.recent_activities_limit:
                    self.recent_activities[user_key] = self.recent_activities[user_key][:self.recent_activities_limit]
            
        except Exception as e:
            logger.error("Failed to update activity cache", error=str(e))
    
    async def _get_activity_by_id(self, activity_id: int) -> Optional[Dict[str, Any]]:
        """Get activity data by ID"""
        try:
            async with get_db_session() as db:
                result = await db.execute(
                    select(ActivityFeed)
                    .options(selectinload(ActivityFeed.user))
                    .where(ActivityFeed.id == activity_id)
                )
                activity = result.scalar_one_or_none()
                
                if activity:
                    return {
                        "id": activity.id,
                        "user_id": activity.user_id,
                        "username": activity.user.username if activity.user else "Unknown",
                        "full_name": activity.user.full_name if activity.user else "Unknown User",
                        "action": activity.action,
                        "action_display": activity.action_display,
                        "entity_type": activity.entity_type,
                        "entity_id": activity.entity_id,
                        "entity_name": activity.entity_name,
                        "category": activity.category,
                        "importance": activity.importance,
                        "visibility": activity.visibility,
                        "metadata": json.loads(activity.metadata) if activity.metadata else {},
                        "aggregation_count": activity.aggregation_count,
                        "created_at": activity.created_at.isoformat(),
                        "is_real_time": bool(activity.is_real_time)
                    }
                
        except Exception as e:
            logger.error("Failed to get activity by ID", error=str(e))
        
        return None
    
    async def _broadcast_activity(self, activity_id: int, visibility: ActivityVisibility):
        """Broadcast activity to appropriate audiences"""
        try:
            activity_data = await self._get_activity_by_id(activity_id)
            
            if not activity_data:
                return
            
            message = {
                "type": "activity_update",
                **activity_data
            }
            
            # Determine broadcast scope based on visibility
            if visibility == ActivityVisibility.PUBLIC:
                await websocket_manager.broadcast_to_all(message, MessagePriority.LOW)
            elif visibility == ActivityVisibility.TEAM:
                # Broadcast to team channels
                await websocket_manager.broadcast_to_channel("team", message)
            elif visibility == ActivityVisibility.PROJECT and activity_data.get("project_id"):
                # Broadcast to project-specific channels
                project_channel = f"project_{activity_data['project_id']}"
                await websocket_manager.broadcast_to_channel(project_channel, message)
            
            self.stats["activities_broadcast"] += 1
            
        except Exception as e:
            logger.error("Failed to broadcast activity", activity_id=activity_id, error=str(e))
    
    async def get_activity_feed(
        self,
        user_id: Optional[int] = None,
        category: Optional[str] = None,
        entity_type: Optional[str] = None,
        project_id: Optional[int] = None,
        limit: int = 50,
        offset: int = 0,
        since: Optional[datetime] = None,
        include_aggregated: bool = True
    ) -> List[Dict[str, Any]]:
        """Get activity feed with filtering options"""
        try:
            async with get_db_session() as db:
                query = select(ActivityFeed).options(selectinload(ActivityFeed.user))
                
                # Apply filters
                conditions = []
                
                if user_id:
                    conditions.append(ActivityFeed.user_id == user_id)
                
                if category:
                    conditions.append(ActivityFeed.category == category)
                
                if entity_type:
                    conditions.append(ActivityFeed.entity_type == entity_type)
                
                if project_id:
                    conditions.append(ActivityFeed.project_id == project_id)
                
                if since:
                    conditions.append(ActivityFeed.created_at >= since)
                
                if not include_aggregated:
                    conditions.append(ActivityFeed.is_aggregated == 0)
                
                # Only show real-time activities by default
                conditions.append(ActivityFeed.is_real_time == 1)
                
                if conditions:
                    query = query.where(and_(*conditions))
                
                query = query.order_by(desc(ActivityFeed.created_at)).offset(offset).limit(limit)
                
                result = await db.execute(query)
                activities = result.scalars().all()
                
                # Format activities
                formatted_activities = []
                for activity in activities:
                    activity_data = {
                        "id": activity.id,
                        "user_id": activity.user_id,
                        "username": activity.user.username if activity.user else "Unknown",
                        "full_name": activity.user.full_name if activity.user else "Unknown User",
                        "target_user_id": activity.target_user_id,
                        "action": activity.action,
                        "action_display": activity.action_display,
                        "entity_type": activity.entity_type,
                        "entity_id": activity.entity_id,
                        "entity_name": activity.entity_name,
                        "category": activity.category,
                        "importance": activity.importance,
                        "visibility": activity.visibility,
                        "project_id": activity.project_id,
                        "metadata": json.loads(activity.metadata) if activity.metadata else {},
                        "previous_values": json.loads(activity.previous_values) if activity.previous_values else {},
                        "new_values": json.loads(activity.new_values) if activity.new_values else {},
                        "is_aggregated": bool(activity.is_aggregated),
                        "aggregation_count": activity.aggregation_count,
                        "created_at": activity.created_at.isoformat(),
                        "is_real_time": bool(activity.is_real_time)
                    }
                    formatted_activities.append(activity_data)
                
                return formatted_activities
                
        except Exception as e:
            logger.error("Failed to get activity feed", error=str(e))
            return []
    
    async def get_user_recent_activities(self, user_id: int, limit: int = 20) -> List[Dict[str, Any]]:
        """Get recent activities for a specific user"""
        try:
            user_key = str(user_id)
            
            # Check cache first
            if user_key in self.recent_activities:
                cached_activities = self.recent_activities[user_key][:limit]
                if cached_activities:
                    return cached_activities
            
            # Get from database
            return await self.get_activity_feed(user_id=user_id, limit=limit)
            
        except Exception as e:
            logger.error("Failed to get user recent activities", user_id=user_id, error=str(e))
            return []
    
    async def get_activity_summary(
        self,
        project_id: Optional[int] = None,
        since: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Get activity summary and statistics"""
        try:
            if not since:
                since = datetime.utcnow() - timedelta(days=7)  # Last 7 days
            
            async with get_db_session() as db:
                query = select(ActivityFeed).where(ActivityFeed.created_at >= since)
                
                if project_id:
                    query = query.where(ActivityFeed.project_id == project_id)
                
                result = await db.execute(query)
                activities = result.scalars().all()
                
                # Generate summary statistics
                summary = {
                    "total_activities": len(activities),
                    "by_category": {},
                    "by_action": {},
                    "by_user": {},
                    "by_importance": {},
                    "by_day": {},
                    "most_active_users": [],
                    "trending_entities": []
                }
                
                # Count activities by various dimensions
                for activity in activities:
                    # By category
                    category = activity.category
                    summary["by_category"][category] = summary["by_category"].get(category, 0) + 1
                    
                    # By action
                    action = activity.action
                    summary["by_action"][action] = summary["by_action"].get(action, 0) + 1
                    
                    # By user
                    user_id = str(activity.user_id)
                    summary["by_user"][user_id] = summary["by_user"].get(user_id, 0) + 1
                    
                    # By importance
                    importance = activity.importance
                    summary["by_importance"][importance] = summary["by_importance"].get(importance, 0) + 1
                    
                    # By day
                    day = activity.created_at.strftime("%Y-%m-%d")
                    summary["by_day"][day] = summary["by_day"].get(day, 0) + 1
                
                # Get most active users
                summary["most_active_users"] = sorted(
                    summary["by_user"].items(),
                    key=lambda x: x[1],
                    reverse=True
                )[:10]
                
                return summary
                
        except Exception as e:
            logger.error("Failed to get activity summary", error=str(e))
            return {
                "total_activities": 0,
                "by_category": {},
                "by_action": {},
                "by_user": {},
                "by_importance": {},
                "by_day": {},
                "most_active_users": [],
                "trending_entities": []
            }
    
    async def _aggregation_loop(self):
        """Background task for activity aggregation processing"""
        while True:
            try:
                await self._process_aggregations()
                await asyncio.sleep(300)  # Process every 5 minutes
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Error in aggregation loop", error=str(e))
                await asyncio.sleep(60)
    
    async def _process_aggregations(self):
        """Process and finalize activity aggregations"""
        try:
            now = datetime.utcnow()
            expired_keys = []
            
            for key, cache_entry in self.aggregation_cache.items():
                # Check if aggregation window has expired
                time_diff = now - cache_entry["last_updated"]
                if time_diff.total_seconds() > self.aggregation_window_minutes * 60:
                    expired_keys.append(key)
            
            # Remove expired aggregations
            for key in expired_keys:
                del self.aggregation_cache[key]
            
            if expired_keys:
                logger.debug("Cleaned up expired aggregations", count=len(expired_keys))
            
        except Exception as e:
            logger.error("Failed to process aggregations", error=str(e))
    
    async def _cleanup_loop(self):
        """Background cleanup task"""
        while True:
            try:
                await self._cleanup_old_activities()
                await self._cleanup_activity_cache()
                await asyncio.sleep(3600)  # Run every hour
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Error in activity cleanup loop", error=str(e))
                await asyncio.sleep(300)
    
    async def _cleanup_old_activities(self):
        """Clean up old activities based on retention policy"""
        try:
            async with get_db_session() as db:
                # Keep activities for 180 days (6 months)
                cutoff_date = datetime.utcnow() - timedelta(days=180)
                
                result = await db.execute(
                    delete(ActivityFeed).where(ActivityFeed.created_at < cutoff_date)
                )
                
                deleted_count = result.rowcount
                await db.commit()
                
                if deleted_count > 0:
                    logger.info("Cleaned up old activities", count=deleted_count)
                
        except Exception as e:
            logger.error("Failed to cleanup old activities", error=str(e))
    
    def _cleanup_activity_cache(self):
        """Clean up activity cache"""
        try:
            # Clean up recent activities older than 24 hours
            cutoff_time = datetime.utcnow() - timedelta(hours=24)
            
            for user_key in list(self.recent_activities.keys()):
                activities = self.recent_activities[user_key]
                
                # Filter out old activities
                filtered_activities = [
                    activity for activity in activities
                    if datetime.fromisoformat(activity["created_at"]) > cutoff_time
                ]
                
                if filtered_activities:
                    self.recent_activities[user_key] = filtered_activities
                else:
                    del self.recent_activities[user_key]
            
        except Exception as e:
            logger.error("Failed to cleanup activity cache", error=str(e))
    
    def get_stats(self) -> Dict[str, Any]:
        """Get activity service statistics"""
        uptime = (datetime.utcnow() - self.stats["start_time"]).total_seconds()
        
        return {
            **self.stats,
            "uptime_seconds": uptime,
            "cached_aggregations": len(self.aggregation_cache),
            "cached_recent_activities": sum(len(activities) for activities in self.recent_activities.values()),
            "users_with_cached_activities": len(self.recent_activities),
            "activities_per_minute": (
                self.stats["activities_created"] / (uptime / 60) if uptime > 0 else 0
            ),
            "aggregation_rate": (
                self.stats["activities_aggregated"] / self.stats["activities_created"]
                if self.stats["activities_created"] > 0 else 0
            )
        }


# Global activity service instance
activity_service = ActivityService()