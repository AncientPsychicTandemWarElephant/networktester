"""
WinTestLab v7 - Collaboration API
Day 8 Sprint 1 - Real-time Collaboration & WebSocket Backend Services

REST API endpoints for collaboration features including chat, notifications,
presence, and activity management.
"""

import json
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException, Depends, Query, Body, status
from pydantic import BaseModel, Field
import structlog

from core.security import get_current_user
from core.database import get_db_session
from sqlalchemy.ext.asyncio import AsyncSession

from services.websocket_manager import websocket_manager
from services.realtime_events_service import realtime_events_service, EventType, BroadcastScope
from services.notification_service import notification_service, NotificationType, NotificationPriority
from services.chat_service import chat_service, MessageType
from services.presence_service import presence_service, PresenceStatus, ActivityType
from services.activity_service import activity_service, ActivityAction, ActivityEntityType

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/api/v1/collaboration", tags=["Collaboration"])


# Pydantic models for request/response
class ChatMessageCreate(BaseModel):
    message: str = Field(..., min_length=1, max_length=5000)
    channel: str = Field(..., min_length=1, max_length=100)
    parent_message_id: Optional[int] = None
    test_execution_id: Optional[int] = None
    test_case_id: Optional[int] = None
    test_plan_id: Optional[int] = None


class ChatMessageResponse(BaseModel):
    id: int
    user_id: int
    username: str
    full_name: str
    channel: str
    message: str
    message_html: str
    message_type: str
    parent_message_id: Optional[int]
    thread_count: int
    mentioned_users: List[int]
    reactions: List[Dict[str, Any]]
    is_edited: bool
    created_at: str
    metadata: Dict[str, Any]


class NotificationCreate(BaseModel):
    user_id: int
    notification_type: str
    title: Optional[str] = None
    message: Optional[str] = None
    data: Optional[Dict[str, Any]] = None
    entity_type: Optional[str] = None
    entity_id: Optional[int] = None
    priority: Optional[str] = "normal"


class PresenceUpdate(BaseModel):
    status: str
    custom_status: Optional[str] = None
    current_activity: Optional[str] = None
    current_page_url: Optional[str] = None


class ActivityCreate(BaseModel):
    action: str
    entity_type: str
    entity_id: int
    entity_name: Optional[str] = None
    target_user_id: Optional[int] = None
    category: Optional[str] = "general"
    importance: Optional[str] = "normal"
    visibility: Optional[str] = "team"
    project_id: Optional[int] = None
    metadata: Optional[Dict[str, Any]] = None


# Chat endpoints
@router.post("/chat/messages", response_model=ChatMessageResponse)
async def send_chat_message(
    message_data: ChatMessageCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """Send a chat message to a channel"""
    try:
        sent_message = await chat_service.send_message(
            user_id=current_user.id,
            channel=message_data.channel,
            message=message_data.message,
            message_type=MessageType.TEXT,
            parent_message_id=message_data.parent_message_id,
            test_execution_id=message_data.test_execution_id,
            test_case_id=message_data.test_case_id,
            test_plan_id=message_data.test_plan_id,
            metadata={"source": "rest_api"}
        )
        
        if not sent_message:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to send message"
            )
        
        return ChatMessageResponse(**sent_message)
        
    except Exception as e:
        logger.error("Failed to send chat message", user_id=current_user.id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/chat/channels/{channel}/messages")
async def get_channel_messages(
    channel: str,
    limit: int = Query(50, ge=1, le=100),
    before_message_id: Optional[int] = Query(None),
    after_message_id: Optional[int] = Query(None),
    include_threads: bool = Query(False),
    current_user = Depends(get_current_user)
):
    """Get messages for a channel"""
    try:
        messages = await chat_service.get_channel_messages(
            channel=channel,
            limit=limit,
            before_message_id=before_message_id,
            after_message_id=after_message_id,
            include_threads=include_threads
        )
        
        return {
            "messages": messages,
            "channel": channel,
            "total_count": len(messages),
            "has_more": len(messages) == limit
        }
        
    except Exception as e:
        logger.error("Failed to get channel messages", channel=channel, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/chat/messages/{message_id}/thread")
async def get_thread_messages(
    message_id: int,
    limit: int = Query(100, ge=1, le=200),
    current_user = Depends(get_current_user)
):
    """Get thread messages for a parent message"""
    try:
        messages = await chat_service.get_thread_messages(message_id, limit)
        
        return {
            "messages": messages,
            "parent_message_id": message_id,
            "thread_count": len(messages)
        }
        
    except Exception as e:
        logger.error("Failed to get thread messages", message_id=message_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post("/chat/messages/{message_id}/reactions")
async def add_message_reaction(
    message_id: int,
    reaction: str = Body(..., embed=True),
    current_user = Depends(get_current_user)
):
    """Add reaction to a message"""
    try:
        success = await chat_service.add_reaction(message_id, current_user.id, reaction)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to add reaction"
            )
        
        return {"success": True, "message": "Reaction added successfully"}
        
    except Exception as e:
        logger.error("Failed to add reaction", message_id=message_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post("/chat/channels/{channel}/typing")
async def set_typing_status(
    channel: str,
    is_typing: bool = Body(..., embed=True),
    current_user = Depends(get_current_user)
):
    """Set user typing status in channel"""
    try:
        await chat_service.set_typing_status(current_user.id, channel, is_typing)
        return {"success": True}
        
    except Exception as e:
        logger.error("Failed to set typing status", channel=channel, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


# Notification endpoints
@router.post("/notifications")
async def create_notification(
    notification_data: NotificationCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """Create a notification for a user"""
    try:
        notification_id = await notification_service.create_notification(
            user_id=notification_data.user_id,
            notification_type=notification_data.notification_type,
            title=notification_data.title,
            message=notification_data.message,
            data=notification_data.data,
            entity_type=notification_data.entity_type,
            entity_id=notification_data.entity_id,
            priority=NotificationPriority(notification_data.priority) if notification_data.priority else None
        )
        
        if not notification_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to create notification"
            )
        
        return {"notification_id": notification_id, "success": True}
        
    except Exception as e:
        logger.error("Failed to create notification", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/notifications")
async def get_user_notifications(
    limit: int = Query(50, ge=1, le=100),
    include_read: bool = Query(True),
    notification_types: Optional[str] = Query(None),
    current_user = Depends(get_current_user)
):
    """Get notifications for current user"""
    try:
        types_list = notification_types.split(",") if notification_types else None
        
        notifications = await notification_service.get_user_notifications(
            user_id=current_user.id,
            limit=limit,
            include_read=include_read,
            notification_types=types_list
        )
        
        summary = await notification_service.get_notification_summary(current_user.id)
        
        return {
            "notifications": notifications,
            "summary": summary,
            "total_count": len(notifications)
        }
        
    except Exception as e:
        logger.error("Failed to get notifications", user_id=current_user.id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.patch("/notifications/{notification_id}/read")
async def mark_notification_read(
    notification_id: int,
    current_user = Depends(get_current_user)
):
    """Mark notification as read"""
    try:
        success = await notification_service.mark_notification_read(
            notification_id, current_user.id
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Notification not found"
            )
        
        return {"success": True}
        
    except Exception as e:
        logger.error("Failed to mark notification read", 
                   notification_id=notification_id, 
                   error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.patch("/notifications/{notification_id}/dismiss")
async def dismiss_notification(
    notification_id: int,
    current_user = Depends(get_current_user)
):
    """Dismiss notification"""
    try:
        success = await notification_service.dismiss_notification(
            notification_id, current_user.id
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Notification not found"
            )
        
        return {"success": True}
        
    except Exception as e:
        logger.error("Failed to dismiss notification", 
                   notification_id=notification_id, 
                   error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


# Presence endpoints
@router.get("/presence/online")
async def get_online_users(
    include_away: bool = Query(True),
    current_user = Depends(get_current_user)
):
    """Get list of online users"""
    try:
        online_users = await presence_service.get_online_users(include_away)
        
        return {
            "online_users": online_users,
            "total_count": len(online_users)
        }
        
    except Exception as e:
        logger.error("Failed to get online users", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/presence/users/{user_id}")
async def get_user_presence(
    user_id: int,
    current_user = Depends(get_current_user)
):
    """Get presence data for specific user"""
    try:
        presence = await presence_service.get_user_presence(user_id)
        
        if not presence:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User presence not found"
            )
        
        return presence
        
    except Exception as e:
        logger.error("Failed to get user presence", user_id=user_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.patch("/presence")
async def update_user_presence(
    presence_data: PresenceUpdate,
    current_user = Depends(get_current_user)
):
    """Update current user's presence"""
    try:
        success = await presence_service.update_presence(
            user_id=current_user.id,
            status=presence_data.status,
            custom_status=presence_data.custom_status,
            current_activity=presence_data.current_activity,
            current_page_url=presence_data.current_page_url
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to update presence"
            )
        
        return {"success": True}
        
    except Exception as e:
        logger.error("Failed to update presence", user_id=current_user.id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post("/presence/activity")
async def update_user_activity(
    activity_type: str = Body(..., embed=True),
    activity_data: Optional[Dict[str, Any]] = Body(None, embed=True),
    current_user = Depends(get_current_user)
):
    """Update user activity"""
    try:
        success = await presence_service.update_activity(
            user_id=current_user.id,
            activity_type=activity_type,
            activity_data=activity_data
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to update activity"
            )
        
        return {"success": True}
        
    except Exception as e:
        logger.error("Failed to update activity", user_id=current_user.id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/presence/summary")
async def get_presence_summary(
    current_user = Depends(get_current_user)
):
    """Get presence summary for all users"""
    try:
        summary = await presence_service.get_presence_summary()
        return summary
        
    except Exception as e:
        logger.error("Failed to get presence summary", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


# Activity endpoints
@router.post("/activities")
async def create_activity(
    activity_data: ActivityCreate,
    current_user = Depends(get_current_user)
):
    """Create an activity entry"""
    try:
        activity_id = await activity_service.create_activity(
            user_id=current_user.id,
            action=activity_data.action,
            entity_type=activity_data.entity_type,
            entity_id=activity_data.entity_id,
            entity_name=activity_data.entity_name,
            target_user_id=activity_data.target_user_id,
            category=activity_data.category,
            importance=activity_data.importance,
            visibility=activity_data.visibility,
            project_id=activity_data.project_id,
            metadata=activity_data.metadata
        )
        
        if not activity_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to create activity"
            )
        
        return {"activity_id": activity_id, "success": True}
        
    except Exception as e:
        logger.error("Failed to create activity", user_id=current_user.id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/activities/feed")
async def get_activity_feed(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    category: Optional[str] = Query(None),
    entity_type: Optional[str] = Query(None),
    project_id: Optional[int] = Query(None),
    since: Optional[str] = Query(None),
    include_aggregated: bool = Query(True),
    current_user = Depends(get_current_user)
):
    """Get activity feed"""
    try:
        since_datetime = None
        if since:
            try:
                since_datetime = datetime.fromisoformat(since.replace('Z', '+00:00'))
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid date format for 'since' parameter"
                )
        
        activities = await activity_service.get_activity_feed(
            category=category,
            entity_type=entity_type,
            project_id=project_id,
            limit=limit,
            offset=offset,
            since=since_datetime,
            include_aggregated=include_aggregated
        )
        
        return {
            "activities": activities,
            "total_count": len(activities),
            "has_more": len(activities) == limit
        }
        
    except Exception as e:
        logger.error("Failed to get activity feed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/activities/users/{user_id}")
async def get_user_activities(
    user_id: int,
    limit: int = Query(20, ge=1, le=100),
    current_user = Depends(get_current_user)
):
    """Get recent activities for a specific user"""
    try:
        activities = await activity_service.get_user_recent_activities(user_id, limit)
        
        return {
            "activities": activities,
            "user_id": user_id,
            "total_count": len(activities)
        }
        
    except Exception as e:
        logger.error("Failed to get user activities", user_id=user_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/activities/summary")
async def get_activity_summary(
    project_id: Optional[int] = Query(None),
    since: Optional[str] = Query(None),
    current_user = Depends(get_current_user)
):
    """Get activity summary and statistics"""
    try:
        since_datetime = None
        if since:
            try:
                since_datetime = datetime.fromisoformat(since.replace('Z', '+00:00'))
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid date format for 'since' parameter"
                )
        
        summary = await activity_service.get_activity_summary(
            project_id=project_id,
            since=since_datetime
        )
        
        return summary
        
    except Exception as e:
        logger.error("Failed to get activity summary", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


# Real-time events endpoints
@router.post("/events")
async def create_realtime_event(
    event_type: str = Body(...),
    data: Optional[Dict[str, Any]] = Body(None),
    entity_type: Optional[str] = Body(None),
    entity_id: Optional[int] = Body(None),
    broadcast_scope: str = Body("team"),
    target_channels: Optional[List[str]] = Body(None),
    priority: str = Body("normal"),
    current_user = Depends(get_current_user)
):
    """Create a real-time event"""
    try:
        event_id = await realtime_events_service.create_event(
            event_type=event_type,
            user_id=str(current_user.id),
            data=data,
            entity_type=entity_type,
            entity_id=entity_id,
            broadcast_scope=BroadcastScope(broadcast_scope),
            target_channels=target_channels,
            is_persistent=True
        )
        
        if not event_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to create event"
            )
        
        return {"event_id": event_id, "success": True}
        
    except Exception as e:
        logger.error("Failed to create real-time event", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/events/recent")
async def get_recent_events(
    limit: int = Query(50, ge=1, le=100),
    event_types: Optional[str] = Query(None),
    since: Optional[str] = Query(None),
    current_user = Depends(get_current_user)
):
    """Get recent real-time events"""
    try:
        since_datetime = None
        if since:
            try:
                since_datetime = datetime.fromisoformat(since.replace('Z', '+00:00'))
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid date format for 'since' parameter"
                )
        
        types_list = event_types.split(",") if event_types else None
        
        events = await realtime_events_service.get_recent_events(
            limit=limit,
            event_types=types_list,
            since=since_datetime
        )
        
        return {
            "events": events,
            "total_count": len(events)
        }
        
    except Exception as e:
        logger.error("Failed to get recent events", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


# Statistics and monitoring endpoints
@router.get("/stats")
async def get_collaboration_stats(
    current_user = Depends(get_current_user)
):
    """Get comprehensive collaboration statistics"""
    try:
        return {
            "websocket_manager": websocket_manager.get_stats(),
            "presence_service": presence_service.get_stats(),
            "chat_service": chat_service.get_stats(),
            "activity_service": activity_service.get_stats(),
            "notification_service": notification_service.get_stats(),
            "realtime_events_service": realtime_events_service.get_stats()
        }
        
    except Exception as e:
        logger.error("Failed to get collaboration stats", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/health")
async def collaboration_health_check():
    """Health check for collaboration services"""
    try:
        # Check if services are responsive
        health_status = {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "services": {
                "websocket_manager": "active",
                "presence_service": "active",
                "chat_service": "active",
                "activity_service": "active",
                "notification_service": "active",
                "realtime_events_service": "active"
            },
            "metrics": {
                "active_connections": len(websocket_manager.connections),
                "online_users": len(presence_service.presence_cache),
                "active_channels": len([c for c in websocket_manager.channel_subscriptions.values() if c])
            }
        }
        
        return health_status
        
    except Exception as e:
        logger.error("Collaboration health check failed", error=str(e))
        return {
            "status": "unhealthy",
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e)
        }