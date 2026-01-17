"""
WinTestLab v7 - Presence Service
Day 8 Sprint 1 - Real-time Collaboration & WebSocket Backend Services

Handles user presence tracking, online status, and activity monitoring.
Provides real-time presence updates and collaboration awareness.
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

from models.realtime import UserPresence
from models.user import User
from core.database import get_db_session
from services.websocket_manager import websocket_manager, MessagePriority
from services.realtime_events_service import realtime_events_service, EventType, BroadcastScope

logger = structlog.get_logger(__name__)


class PresenceStatus(Enum):
    """User presence status"""
    ONLINE = "online"
    AWAY = "away"
    BUSY = "busy"
    INVISIBLE = "invisible"
    OFFLINE = "offline"


class ActivityType(Enum):
    """User activity types"""
    VIEWING = "viewing"
    EDITING = "editing"
    TESTING = "testing"
    REVIEWING = "reviewing"
    DEBUGGING = "debugging"
    IDLE = "idle"


class PresenceService:
    """
    Service for tracking user presence and activity in WinTestLab.
    
    Features:
    - Real-time presence status tracking
    - Activity monitoring and broadcasting
    - Auto-away and auto-offline functionality
    - Collaboration awareness
    - Presence-based notifications
    - Session management
    """
    
    def __init__(self):
        # Presence status cache: {user_id: presence_data}
        self.presence_cache: Dict[str, Dict[str, Any]] = {}
        
        # User activity tracking: {user_id: activity_data}
        self.user_activities: Dict[str, Dict[str, Any]] = {}
        
        # Session tracking: {session_id: user_id}
        self.session_to_user: Dict[str, str] = {}
        
        # Configuration
        self.auto_away_threshold = 300  # 5 minutes
        self.auto_offline_threshold = 1800  # 30 minutes
        self.heartbeat_interval = 60  # 1 minute
        
        # Statistics
        self.stats = {
            "total_users_tracked": 0,
            "online_users": 0,
            "away_users": 0,
            "busy_users": 0,
            "presence_updates": 0,
            "activity_updates": 0,
            "start_time": datetime.utcnow()
        }
        
        # Background tasks
        self._heartbeat_task: Optional[asyncio.Task] = None
        self._cleanup_task: Optional[asyncio.Task] = None
        
        logger.info("Presence service initialized")
    
    async def start_background_tasks(self):
        """Start background maintenance tasks"""
        if not self._heartbeat_task:
            self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())
        
        if not self._cleanup_task:
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
        
        logger.info("Presence service background tasks started")
    
    async def stop_background_tasks(self):
        """Stop background maintenance tasks"""
        if self._heartbeat_task:
            self._heartbeat_task.cancel()
            try:
                await self._heartbeat_task
            except asyncio.CancelledError:
                pass
            self._heartbeat_task = None
        
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
            self._cleanup_task = None
        
        logger.info("Presence service background tasks stopped")
    
    async def update_presence(
        self,
        user_id: Union[str, int],
        status: Union[PresenceStatus, str],
        custom_status: Optional[str] = None,
        current_activity: Optional[str] = None,
        current_page_url: Optional[str] = None,
        session_id: Optional[str] = None,
        socket_id: Optional[str] = None,
        context_data: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Update user presence information.
        
        Args:
            user_id: User ID
            status: Presence status
            custom_status: Custom status message
            current_activity: Current activity description
            current_page_url: Current page/view in application
            session_id: Session identifier
            socket_id: WebSocket connection identifier
            context_data: Additional context information
            
        Returns:
            bool: True if update successful
        """
        try:
            # Convert to appropriate types
            if isinstance(user_id, str):
                user_id = int(user_id)
            
            if isinstance(status, PresenceStatus):
                status_str = status.value
            else:
                status_str = status
            
            user_key = str(user_id)
            
            # Get current presence data
            current_presence = await self._get_presence_from_db(user_id)
            
            # Check if status actually changed
            status_changed = (
                not current_presence or 
                current_presence.get("status") != status_str
            )
            
            # Update presence in database
            success = await self._update_presence_in_db(
                user_id=user_id,
                status=status_str,
                custom_status=custom_status,
                current_activity=current_activity,
                current_page_url=current_page_url,
                session_id=session_id,
                socket_id=socket_id,
                context_data=context_data or {}
            )
            
            if success:
                # Update cache
                presence_data = {
                    "user_id": user_id,
                    "status": status_str,
                    "custom_status": custom_status,
                    "current_activity": current_activity,
                    "current_page_url": current_page_url,
                    "session_id": session_id,
                    "socket_id": socket_id,
                    "context_data": context_data or {},
                    "last_activity": datetime.utcnow(),
                    "updated_at": datetime.utcnow()
                }
                
                self.presence_cache[user_key] = presence_data
                
                # Track session mapping
                if session_id:
                    self.session_to_user[session_id] = user_key
                
                # Update statistics
                self.stats["presence_updates"] += 1
                self._update_presence_stats()
                
                # Broadcast presence update if status changed
                if status_changed:
                    await self._broadcast_presence_update(presence_data)
                
                # Create real-time event for significant status changes
                if status_changed and status_str in ["online", "offline", "away"]:
                    await realtime_events_service.create_event(
                        event_type=EventType.USER_PRESENCE_CHANGED,
                        user_id=str(user_id),
                        data={
                            "old_status": current_presence.get("status") if current_presence else "offline",
                            "new_status": status_str,
                            "custom_status": custom_status,
                            "activity": current_activity
                        },
                        broadcast_scope=BroadcastScope.ALL
                    )
                
                logger.debug("Presence updated", 
                           user_id=user_id,
                           status=status_str,
                           status_changed=status_changed)
                
                return True
                
        except Exception as e:
            logger.error("Failed to update presence", user_id=user_id, error=str(e))
            return False
    
    async def _update_presence_in_db(
        self,
        user_id: int,
        status: str,
        custom_status: Optional[str],
        current_activity: Optional[str],
        current_page_url: Optional[str],
        session_id: Optional[str],
        socket_id: Optional[str],
        context_data: Dict[str, Any]
    ) -> bool:
        """Update presence in database"""
        try:
            async with get_db_session() as db:
                # Check if presence record exists
                result = await db.execute(
                    select(UserPresence).where(UserPresence.user_id == user_id)
                )
                presence = result.scalar_one_or_none()
                
                now = datetime.utcnow()
                
                if presence:
                    # Update existing record
                    presence.status = status
                    presence.custom_status = custom_status
                    presence.current_activity = current_activity
                    presence.current_page_url = current_page_url
                    presence.session_id = session_id
                    presence.socket_id = socket_id
                    presence.current_context = json.dumps(context_data) if context_data else None
                    presence.last_activity = now
                    presence.updated_at = now
                    
                    # Update status changed timestamp if status actually changed
                    if presence.status != status:
                        presence.status_changed_at = now
                else:
                    # Create new record
                    presence = UserPresence(
                        user_id=user_id,
                        status=status,
                        custom_status=custom_status,
                        current_activity=current_activity,
                        current_page_url=current_page_url,
                        session_id=session_id,
                        socket_id=socket_id,
                        current_context=json.dumps(context_data) if context_data else None,
                        last_activity=now,
                        last_seen=now,
                        status_changed_at=now,
                        session_started_at=now
                    )
                    db.add(presence)
                
                await db.commit()
                return True
                
        except Exception as e:
            logger.error("Failed to update presence in database", error=str(e))
            return False
    
    async def _get_presence_from_db(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get presence data from database"""
        try:
            async with get_db_session() as db:
                result = await db.execute(
                    select(UserPresence).where(UserPresence.user_id == user_id)
                )
                presence = result.scalar_one_or_none()
                
                if presence:
                    return {
                        "user_id": presence.user_id,
                        "status": presence.status,
                        "custom_status": presence.custom_status,
                        "current_activity": presence.current_activity,
                        "current_page_url": presence.current_page_url,
                        "session_id": presence.session_id,
                        "socket_id": presence.socket_id,
                        "context_data": json.loads(presence.current_context) if presence.current_context else {},
                        "last_activity": presence.last_activity,
                        "last_seen": presence.last_seen,
                        "status_changed_at": presence.status_changed_at
                    }
                
        except Exception as e:
            logger.error("Failed to get presence from database", error=str(e))
        
        return None
    
    async def _broadcast_presence_update(self, presence_data: Dict[str, Any]):
        """Broadcast presence update to all connected users"""
        try:
            # Get user information
            user_info = await self._get_user_info(presence_data["user_id"])
            
            message = {
                "type": "presence_update",
                "user_id": presence_data["user_id"],
                "username": user_info.get("username", "Unknown"),
                "full_name": user_info.get("full_name", "Unknown User"),
                "status": presence_data["status"],
                "custom_status": presence_data.get("custom_status"),
                "current_activity": presence_data.get("current_activity"),
                "last_activity": presence_data["last_activity"].isoformat(),
                "timestamp": datetime.utcnow().isoformat()
            }
            
            # Broadcast to all users
            await websocket_manager.broadcast_to_all(message, MessagePriority.LOW)
            
        except Exception as e:
            logger.error("Failed to broadcast presence update", error=str(e))
    
    async def _get_user_info(self, user_id: int) -> Dict[str, Any]:
        """Get user information"""
        try:
            async with get_db_session() as db:
                result = await db.execute(
                    select(User).where(User.id == user_id)
                )
                user = result.scalar_one_or_none()
                
                if user:
                    return {
                        "username": user.username,
                        "full_name": user.full_name,
                        "email": user.email
                    }
                
        except Exception as e:
            logger.error("Failed to get user info", error=str(e))
        
        return {"username": "Unknown", "full_name": "Unknown User", "email": ""}
    
    async def update_activity(
        self,
        user_id: Union[str, int],
        activity_type: Union[ActivityType, str],
        activity_data: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Update user activity information.
        
        Args:
            user_id: User ID
            activity_type: Type of activity
            activity_data: Additional activity data
            
        Returns:
            bool: True if update successful
        """
        try:
            if isinstance(user_id, str):
                user_id = int(user_id)
            
            if isinstance(activity_type, ActivityType):
                activity_type_str = activity_type.value
            else:
                activity_type_str = activity_type
            
            user_key = str(user_id)
            
            # Update activity tracking
            self.user_activities[user_key] = {
                "activity_type": activity_type_str,
                "activity_data": activity_data or {},
                "timestamp": datetime.utcnow()
            }
            
            # Update presence with activity
            await self.update_presence(
                user_id=user_id,
                status=PresenceStatus.ONLINE,  # Activity implies online
                current_activity=activity_type_str,
                context_data=activity_data
            )
            
            # Update statistics
            self.stats["activity_updates"] += 1
            
            logger.debug("Activity updated", 
                       user_id=user_id,
                       activity_type=activity_type_str)
            
            return True
            
        except Exception as e:
            logger.error("Failed to update activity", user_id=user_id, error=str(e))
            return False
    
    async def get_online_users(self, include_away: bool = True) -> List[Dict[str, Any]]:
        """Get list of online users"""
        try:
            async with get_db_session() as db:
                query = select(UserPresence).options(selectinload(UserPresence.user))
                
                if include_away:
                    query = query.where(UserPresence.status.in_(["online", "away", "busy"]))
                else:
                    query = query.where(UserPresence.status == "online")
                
                # Only include users active in the last hour
                cutoff_time = datetime.utcnow() - timedelta(hours=1)
                query = query.where(UserPresence.last_activity > cutoff_time)
                
                result = await db.execute(query)
                presences = result.scalars().all()
                
                online_users = []
                for presence in presences:
                    if presence.user:  # Ensure user exists
                        user_data = {
                            "user_id": presence.user_id,
                            "username": presence.user.username,
                            "full_name": presence.user.full_name,
                            "status": presence.status,
                            "custom_status": presence.custom_status,
                            "current_activity": presence.current_activity,
                            "last_activity": presence.last_activity.isoformat(),
                            "session_started_at": presence.session_started_at.isoformat() if presence.session_started_at else None,
                            "is_connected": presence.socket_id is not None
                        }
                        online_users.append(user_data)
                
                return online_users
                
        except Exception as e:
            logger.error("Failed to get online users", error=str(e))
            return []
    
    async def get_user_presence(self, user_id: Union[str, int]) -> Optional[Dict[str, Any]]:
        """Get presence data for specific user"""
        try:
            if isinstance(user_id, str):
                user_id = int(user_id)
            
            user_key = str(user_id)
            
            # Check cache first
            if user_key in self.presence_cache:
                cached_data = self.presence_cache[user_key]
                
                # Check if cache is recent (within 5 minutes)
                if (datetime.utcnow() - cached_data["updated_at"]).total_seconds() < 300:
                    return {
                        **cached_data,
                        "last_activity": cached_data["last_activity"].isoformat(),
                        "updated_at": cached_data["updated_at"].isoformat()
                    }
            
            # Get from database
            presence_data = await self._get_presence_from_db(user_id)
            
            if presence_data:
                # Update cache
                self.presence_cache[user_key] = {
                    **presence_data,
                    "updated_at": datetime.utcnow()
                }
                
                # Format for response
                return {
                    **presence_data,
                    "last_activity": presence_data["last_activity"].isoformat(),
                    "last_seen": presence_data["last_seen"].isoformat(),
                    "status_changed_at": presence_data["status_changed_at"].isoformat()
                }
            
        except Exception as e:
            logger.error("Failed to get user presence", user_id=user_id, error=str(e))
        
        return None
    
    async def set_user_offline(self, user_id: Union[str, int], session_id: Optional[str] = None):
        """Set user offline"""
        try:
            await self.update_presence(
                user_id=user_id,
                status=PresenceStatus.OFFLINE,
                current_activity=None,
                socket_id=None,
                session_id=session_id
            )
            
            user_key = str(user_id)
            
            # Remove from cache
            if user_key in self.presence_cache:
                del self.presence_cache[user_key]
            
            # Remove from activity tracking
            if user_key in self.user_activities:
                del self.user_activities[user_key]
            
            # Remove session mapping
            if session_id and session_id in self.session_to_user:
                del self.session_to_user[session_id]
            
            logger.debug("User set offline", user_id=user_id)
            
        except Exception as e:
            logger.error("Failed to set user offline", user_id=user_id, error=str(e))
    
    async def _heartbeat_loop(self):
        """Background heartbeat task to manage auto-away and auto-offline"""
        while True:
            try:
                await self._process_auto_status_updates()
                await asyncio.sleep(self.heartbeat_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Error in presence heartbeat loop", error=str(e))
                await asyncio.sleep(60)
    
    async def _process_auto_status_updates(self):
        """Process automatic status updates (away, offline)"""
        try:
            now = datetime.utcnow()
            away_threshold = now - timedelta(seconds=self.auto_away_threshold)
            offline_threshold = now - timedelta(seconds=self.auto_offline_threshold)
            
            async with get_db_session() as db:
                # Find users who should be marked as away
                result = await db.execute(
                    select(UserPresence).where(
                        and_(
                            UserPresence.status == "online",
                            UserPresence.last_activity < away_threshold,
                            UserPresence.last_activity > offline_threshold
                        )
                    )
                )
                
                away_users = result.scalars().all()
                
                for presence in away_users:
                    await self.update_presence(
                        user_id=presence.user_id,
                        status=PresenceStatus.AWAY,
                        current_activity="idle"
                    )
                
                # Find users who should be marked as offline
                result = await db.execute(
                    select(UserPresence).where(
                        and_(
                            UserPresence.status.in_(["online", "away", "busy"]),
                            UserPresence.last_activity < offline_threshold
                        )
                    )
                )
                
                offline_users = result.scalars().all()
                
                for presence in offline_users:
                    await self.set_user_offline(presence.user_id, presence.session_id)
                
                if away_users or offline_users:
                    logger.info("Auto-updated user statuses", 
                               away_count=len(away_users),
                               offline_count=len(offline_users))
                
        except Exception as e:
            logger.error("Failed to process auto status updates", error=str(e))
    
    async def _cleanup_loop(self):
        """Background cleanup task"""
        while True:
            try:
                await self._cleanup_stale_presence_data()
                await self._cleanup_old_activities()
                await asyncio.sleep(3600)  # Run every hour
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Error in presence cleanup loop", error=str(e))
                await asyncio.sleep(300)
    
    async def _cleanup_stale_presence_data(self):
        """Clean up stale presence data"""
        try:
            # Clean up cache entries older than 1 hour
            now = datetime.utcnow()
            stale_threshold = now - timedelta(hours=1)
            
            stale_users = []
            for user_key, presence_data in self.presence_cache.items():
                if presence_data["updated_at"] < stale_threshold:
                    stale_users.append(user_key)
            
            for user_key in stale_users:
                del self.presence_cache[user_key]
            
            if stale_users:
                logger.debug("Cleaned up stale presence cache entries", count=len(stale_users))
            
        except Exception as e:
            logger.error("Failed to cleanup stale presence data", error=str(e))
    
    def _cleanup_old_activities(self):
        """Clean up old activity tracking data"""
        try:
            # Clean up activities older than 1 hour
            now = datetime.utcnow()
            cutoff_time = now - timedelta(hours=1)
            
            stale_activities = []
            for user_key, activity_data in self.user_activities.items():
                if activity_data["timestamp"] < cutoff_time:
                    stale_activities.append(user_key)
            
            for user_key in stale_activities:
                del self.user_activities[user_key]
            
            if stale_activities:
                logger.debug("Cleaned up old activity data", count=len(stale_activities))
            
        except Exception as e:
            logger.error("Failed to cleanup old activities", error=str(e))
    
    def _update_presence_stats(self):
        """Update presence statistics"""
        try:
            status_counts = {}
            for presence_data in self.presence_cache.values():
                status = presence_data["status"]
                status_counts[status] = status_counts.get(status, 0) + 1
            
            self.stats.update({
                "total_users_tracked": len(self.presence_cache),
                "online_users": status_counts.get("online", 0),
                "away_users": status_counts.get("away", 0),
                "busy_users": status_counts.get("busy", 0)
            })
            
        except Exception as e:
            logger.error("Failed to update presence stats", error=str(e))
    
    async def get_presence_summary(self) -> Dict[str, Any]:
        """Get presence summary for all users"""
        try:
            online_users = await self.get_online_users()
            
            summary = {
                "total_online": len(online_users),
                "by_status": {},
                "recent_activity": [],
                "top_activities": {}
            }
            
            # Count by status
            for user in online_users:
                status = user["status"]
                summary["by_status"][status] = summary["by_status"].get(status, 0) + 1
            
            # Get recent activity
            recent_activities = []
            for user_key, activity in self.user_activities.items():
                if (datetime.utcnow() - activity["timestamp"]).total_seconds() < 300:  # Last 5 minutes
                    recent_activities.append({
                        "user_id": user_key,
                        "activity_type": activity["activity_type"],
                        "timestamp": activity["timestamp"].isoformat()
                    })
            
            summary["recent_activity"] = sorted(
                recent_activities, 
                key=lambda x: x["timestamp"], 
                reverse=True
            )[:10]
            
            # Count top activities
            activity_counts = {}
            for activity in self.user_activities.values():
                activity_type = activity["activity_type"]
                activity_counts[activity_type] = activity_counts.get(activity_type, 0) + 1
            
            summary["top_activities"] = dict(
                sorted(activity_counts.items(), key=lambda x: x[1], reverse=True)[:5]
            )
            
            return summary
            
        except Exception as e:
            logger.error("Failed to get presence summary", error=str(e))
            return {
                "total_online": 0,
                "by_status": {},
                "recent_activity": [],
                "top_activities": {}
            }
    
    def get_stats(self) -> Dict[str, Any]:
        """Get presence service statistics"""
        uptime = (datetime.utcnow() - self.stats["start_time"]).total_seconds()
        
        return {
            **self.stats,
            "uptime_seconds": uptime,
            "cached_presence_records": len(self.presence_cache),
            "active_sessions": len(self.session_to_user),
            "tracked_activities": len(self.user_activities),
            "updates_per_minute": (
                self.stats["presence_updates"] / (uptime / 60) if uptime > 0 else 0
            )
        }


# Global presence service instance
presence_service = PresenceService()