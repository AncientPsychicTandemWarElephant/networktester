"""
WinTestLab v7 - WebSocket API Endpoints
Day 8 Sprint 1 - Real-time Collaboration & WebSocket Backend Services

WebSocket endpoints for real-time collaboration features.
Integrates with all Day 8 services for comprehensive real-time functionality.
"""

import json
import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime
from fastapi import WebSocket, WebSocketDisconnect, HTTPException, Depends, Query
from fastapi.routing import APIRouter
import structlog

from core.security import authenticate_websocket
from core.database import get_db_session
from sqlalchemy.ext.asyncio import AsyncSession

from services.websocket_manager import websocket_manager, MessagePriority
from services.realtime_events_service import realtime_events_service, EventType, BroadcastScope
from services.notification_service import notification_service, NotificationType
from services.chat_service import chat_service, MessageType
from services.presence_service import presence_service, PresenceStatus, ActivityType
from services.activity_service import activity_service, ActivityAction, ActivityEntityType

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/ws", tags=["WebSocket Real-time"])


@router.websocket("/collaboration/{channel}")
async def collaboration_websocket(
    websocket: WebSocket,
    channel: str,
    token: str = Query(...),
    db: AsyncSession = Depends(get_db_session)
):
    """
    Real-time collaboration WebSocket endpoint.
    
    Handles:
    - Team chat and messaging
    - User presence tracking
    - Activity feed updates
    - Notifications delivery
    - Test execution updates
    """
    try:
        # Authenticate user
        user_id = await authenticate_websocket(websocket, token)
        
        # Connect to WebSocket manager
        connection_id = await websocket_manager.connect(
            websocket=websocket,
            user_id=str(user_id),
            session_id=f"collab_{channel}_{user_id}",
            initial_channels=[channel, "general", f"user_{user_id}"],
            metadata={"type": "collaboration", "channel": channel}
        )
        
        # Update user presence
        await presence_service.update_presence(
            user_id=user_id,
            status=PresenceStatus.ONLINE,
            current_activity="collaborating",
            current_page_url=f"/collaboration/{channel}",
            session_id=f"collab_{channel}_{user_id}",
            socket_id=connection_id
        )
        
        # Create activity
        await activity_service.create_activity(
            user_id=user_id,
            action=ActivityAction.JOINED,
            entity_type=ActivityEntityType.PROJECT,
            entity_id=0,  # Use channel as pseudo-entity
            entity_name=f"Collaboration Channel: {channel}",
            metadata={"channel": channel, "connection_type": "collaboration"}
        )
        
        # Send welcome message with current state
        await websocket_manager.send_to_user(str(user_id), {
            "type": "collaboration_welcome",
            "channel": channel,
            "connection_id": connection_id,
            "server_time": datetime.utcnow().isoformat(),
            "online_users": await presence_service.get_online_users(),
            "recent_messages": await chat_service.get_channel_messages(channel, limit=20),
            "notification_summary": await notification_service.get_notification_summary(user_id)
        })
        
        # Main message handling loop
        while True:
            try:
                # Receive client message
                data = await websocket.receive_text()
                message = json.loads(data)
                
                message_type = message.get("type")
                
                # Handle different message types
                if message_type == "chat_message":
                    await handle_chat_message(user_id, channel, message)
                
                elif message_type == "typing_status":
                    await handle_typing_status(user_id, channel, message)
                
                elif message_type == "presence_update":
                    await handle_presence_update(user_id, message)
                
                elif message_type == "activity_query":
                    await handle_activity_query(user_id, message)
                
                elif message_type == "notification_action":
                    await handle_notification_action(user_id, message)
                
                elif message_type == "subscribe_channel":
                    await handle_channel_subscription(connection_id, message)
                
                elif message_type == "unsubscribe_channel":
                    await handle_channel_unsubscription(connection_id, message)
                
                elif message_type == "ping":
                    await websocket_manager.ping_connection(connection_id)
                
                else:
                    logger.warning("Unknown message type", 
                                 message_type=message_type, 
                                 user_id=user_id)
                
            except WebSocketDisconnect:
                break
            except json.JSONDecodeError:
                await websocket_manager.send_to_user(str(user_id), {
                    "type": "error",
                    "message": "Invalid JSON message format",
                    "timestamp": datetime.utcnow().isoformat()
                })
            except Exception as e:
                logger.error("Error processing WebSocket message", 
                           user_id=user_id, 
                           error=str(e))
                await websocket_manager.send_to_user(str(user_id), {
                    "type": "error",
                    "message": f"Message processing error: {str(e)}",
                    "timestamp": datetime.utcnow().isoformat()
                })
    
    except Exception as e:
        logger.error("WebSocket connection error", error=str(e))
        await websocket.close(code=1011, reason="Internal server error")
    
    finally:
        # Clean up connection
        if 'connection_id' in locals():
            await websocket_manager.disconnect(connection_id)
        
        # Update presence to offline if no other connections
        if 'user_id' in locals():
            user_connections = websocket_manager.get_user_connections(str(user_id))
            if not user_connections:
                await presence_service.set_user_offline(user_id)
            
            # Create activity
            await activity_service.create_activity(
                user_id=user_id,
                action=ActivityAction.LEFT,
                entity_type=ActivityEntityType.PROJECT,
                entity_id=0,
                entity_name=f"Collaboration Channel: {channel}",
                metadata={"channel": channel, "connection_type": "collaboration"}
            )


async def handle_chat_message(user_id: int, channel: str, message: Dict[str, Any]):
    """Handle chat message from user"""
    try:
        message_content = message.get("message", "").strip()
        parent_message_id = message.get("parent_message_id")
        
        if not message_content:
            return
        
        # Send message through chat service
        sent_message = await chat_service.send_message(
            user_id=user_id,
            channel=channel,
            message=message_content,
            message_type=MessageType.TEXT,
            parent_message_id=parent_message_id,
            metadata={"source": "websocket"}
        )
        
        if sent_message:
            # Update user activity
            await presence_service.update_activity(
                user_id=user_id,
                activity_type=ActivityType.VIEWING,
                activity_data={"action": "chatting", "channel": channel}
            )
        
    except Exception as e:
        logger.error("Failed to handle chat message", user_id=user_id, error=str(e))


async def handle_typing_status(user_id: int, channel: str, message: Dict[str, Any]):
    """Handle typing status update"""
    try:
        is_typing = message.get("is_typing", False)
        
        await chat_service.set_typing_status(user_id, channel, is_typing)
        
        # Update presence activity
        if is_typing:
            await presence_service.update_activity(
                user_id=user_id,
                activity_type=ActivityType.EDITING,
                activity_data={"action": "typing", "channel": channel}
            )
        
    except Exception as e:
        logger.error("Failed to handle typing status", user_id=user_id, error=str(e))


async def handle_presence_update(user_id: int, message: Dict[str, Any]):
    """Handle presence status update"""
    try:
        status = message.get("status", "online")
        custom_status = message.get("custom_status")
        current_activity = message.get("current_activity")
        
        await presence_service.update_presence(
            user_id=user_id,
            status=status,
            custom_status=custom_status,
            current_activity=current_activity
        )
        
    except Exception as e:
        logger.error("Failed to handle presence update", user_id=user_id, error=str(e))


async def handle_activity_query(user_id: int, message: Dict[str, Any]):
    """Handle activity feed query"""
    try:
        query_type = message.get("query_type", "recent")
        limit = min(message.get("limit", 50), 100)  # Max 100 items
        
        if query_type == "recent":
            activities = await activity_service.get_user_recent_activities(user_id, limit)
        elif query_type == "feed":
            category = message.get("category")
            project_id = message.get("project_id")
            activities = await activity_service.get_activity_feed(
                category=category,
                project_id=project_id,
                limit=limit
            )
        else:
            activities = []
        
        # Send response
        await websocket_manager.send_to_user(str(user_id), {
            "type": "activity_query_response",
            "query_type": query_type,
            "activities": activities,
            "timestamp": datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        logger.error("Failed to handle activity query", user_id=user_id, error=str(e))


async def handle_notification_action(user_id: int, message: Dict[str, Any]):
    """Handle notification action (mark read, dismiss)"""
    try:
        action = message.get("action")
        notification_id = message.get("notification_id")
        
        if not notification_id:
            return
        
        success = False
        if action == "mark_read":
            success = await notification_service.mark_notification_read(notification_id, user_id)
        elif action == "dismiss":
            success = await notification_service.dismiss_notification(notification_id, user_id)
        
        # Send confirmation
        await websocket_manager.send_to_user(str(user_id), {
            "type": "notification_action_response",
            "action": action,
            "notification_id": notification_id,
            "success": success,
            "timestamp": datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        logger.error("Failed to handle notification action", user_id=user_id, error=str(e))


async def handle_channel_subscription(connection_id: str, message: Dict[str, Any]):
    """Handle channel subscription"""
    try:
        channel = message.get("channel")
        
        if channel:
            success = await websocket_manager.subscribe_to_channel(connection_id, channel)
            
            if success:
                logger.debug("Channel subscription added", 
                           connection_id=connection_id, 
                           channel=channel)
        
    except Exception as e:
        logger.error("Failed to handle channel subscription", 
                   connection_id=connection_id, 
                   error=str(e))


async def handle_channel_unsubscription(connection_id: str, message: Dict[str, Any]):
    """Handle channel unsubscription"""
    try:
        channel = message.get("channel")
        
        if channel:
            success = await websocket_manager.unsubscribe_from_channel(connection_id, channel)
            
            if success:
                logger.debug("Channel subscription removed", 
                           connection_id=connection_id, 
                           channel=channel)
        
    except Exception as e:
        logger.error("Failed to handle channel unsubscription", 
                   connection_id=connection_id, 
                   error=str(e))


@router.websocket("/test_execution/{execution_id}")
async def test_execution_websocket(
    websocket: WebSocket,
    execution_id: int,
    token: str = Query(...),
    db: AsyncSession = Depends(get_db_session)
):
    """
    WebSocket endpoint for real-time test execution monitoring.
    
    Provides live updates for:
    - Test execution progress
    - Test results
    - Status changes
    - Error notifications
    """
    try:
        # Authenticate user
        user_id = await authenticate_websocket(websocket, token)
        
        # Connect to WebSocket manager
        connection_id = await websocket_manager.connect(
            websocket=websocket,
            user_id=str(user_id),
            session_id=f"execution_{execution_id}_{user_id}",
            initial_channels=[f"execution_{execution_id}", "test_updates"],
            metadata={"type": "test_execution", "execution_id": execution_id}
        )
        
        # Update user presence
        await presence_service.update_presence(
            user_id=user_id,
            status=PresenceStatus.ONLINE,
            current_activity="monitoring_test",
            current_page_url=f"/executions/{execution_id}",
            session_id=f"execution_{execution_id}_{user_id}",
            socket_id=connection_id,
            context_data={"execution_id": execution_id}
        )
        
        # Send initial execution status
        await websocket_manager.send_to_user(str(user_id), {
            "type": "execution_status",
            "execution_id": execution_id,
            "connection_id": connection_id,
            "monitoring_started": datetime.utcnow().isoformat(),
            "message": f"Monitoring test execution #{execution_id}"
        })
        
        # Message handling loop
        while True:
            try:
                data = await websocket.receive_text()
                message = json.loads(data)
                
                message_type = message.get("type")
                
                if message_type == "subscribe_updates":
                    # Subscribe to specific update types
                    update_types = message.get("update_types", [])
                    await websocket_manager.send_to_user(str(user_id), {
                        "type": "subscription_confirmed",
                        "update_types": update_types,
                        "execution_id": execution_id,
                        "timestamp": datetime.utcnow().isoformat()
                    })
                
                elif message_type == "request_status":
                    # Send current execution status
                    # This would typically fetch from database
                    await websocket_manager.send_to_user(str(user_id), {
                        "type": "execution_status_response",
                        "execution_id": execution_id,
                        "status": "running",  # Would be fetched from DB
                        "progress": 45,  # Would be calculated
                        "timestamp": datetime.utcnow().isoformat()
                    })
                
                elif message_type == "ping":
                    await websocket_manager.ping_connection(connection_id)
                
            except WebSocketDisconnect:
                break
            except json.JSONDecodeError:
                await websocket_manager.send_to_user(str(user_id), {
                    "type": "error",
                    "message": "Invalid JSON format",
                    "timestamp": datetime.utcnow().isoformat()
                })
            except Exception as e:
                logger.error("Error in test execution WebSocket", error=str(e))
    
    except Exception as e:
        logger.error("Test execution WebSocket error", error=str(e))
        await websocket.close(code=1011, reason="Internal server error")
    
    finally:
        if 'connection_id' in locals():
            await websocket_manager.disconnect(connection_id)
        
        if 'user_id' in locals():
            user_connections = websocket_manager.get_user_connections(str(user_id))
            if not user_connections:
                await presence_service.set_user_offline(user_id)


@router.websocket("/notifications/{user_id}")
async def notifications_websocket(
    websocket: WebSocket,
    user_id: int,
    token: str = Query(...),
    db: AsyncSession = Depends(get_db_session)
):
    """
    WebSocket endpoint for real-time notifications.
    
    Provides:
    - Instant notification delivery
    - Notification status updates
    - Bulk notification management
    """
    try:
        # Authenticate user
        authenticated_user_id = await authenticate_websocket(websocket, token)
        
        # Verify user can access these notifications
        if authenticated_user_id != user_id:
            await websocket.close(code=1008, reason="Unauthorized")
            return
        
        # Connect to WebSocket manager
        connection_id = await websocket_manager.connect(
            websocket=websocket,
            user_id=str(user_id),
            session_id=f"notifications_{user_id}",
            initial_channels=[f"user_{user_id}", "notifications"],
            metadata={"type": "notifications", "user_id": user_id}
        )
        
        # Send current notification summary
        summary = await notification_service.get_notification_summary(user_id)
        recent_notifications = await notification_service.get_user_notifications(
            user_id, limit=10, include_read=False
        )
        
        await websocket_manager.send_to_user(str(user_id), {
            "type": "notifications_state",
            "summary": summary,
            "recent_notifications": recent_notifications,
            "connection_id": connection_id,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        # Message handling loop
        while True:
            try:
                data = await websocket.receive_text()
                message = json.loads(data)
                
                message_type = message.get("type")
                
                if message_type == "mark_all_read":
                    # Mark all notifications as read
                    notifications = await notification_service.get_user_notifications(
                        user_id, include_read=False
                    )
                    
                    for notification in notifications:
                        await notification_service.mark_notification_read(
                            notification["id"], user_id
                        )
                    
                    await websocket_manager.send_to_user(str(user_id), {
                        "type": "bulk_action_complete",
                        "action": "mark_all_read",
                        "affected_count": len(notifications),
                        "timestamp": datetime.utcnow().isoformat()
                    })
                
                elif message_type == "get_notifications":
                    # Get notifications with filtering
                    limit = min(message.get("limit", 50), 100)
                    include_read = message.get("include_read", True)
                    notification_types = message.get("types")
                    
                    notifications = await notification_service.get_user_notifications(
                        user_id, limit, include_read, notification_types
                    )
                    
                    await websocket_manager.send_to_user(str(user_id), {
                        "type": "notifications_response",
                        "notifications": notifications,
                        "timestamp": datetime.utcnow().isoformat()
                    })
                
                elif message_type == "ping":
                    await websocket_manager.ping_connection(connection_id)
                
            except WebSocketDisconnect:
                break
            except Exception as e:
                logger.error("Error in notifications WebSocket", error=str(e))
    
    except Exception as e:
        logger.error("Notifications WebSocket error", error=str(e))
        await websocket.close(code=1011, reason="Internal server error")
    
    finally:
        if 'connection_id' in locals():
            await websocket_manager.disconnect(connection_id)


# Helper functions for broadcasting real-time updates
async def broadcast_test_execution_update(execution_id: int, update_data: Dict[str, Any]):
    """Broadcast test execution update to subscribers"""
    try:
        channel = f"execution_{execution_id}"
        message = {
            "type": "execution_update",
            "execution_id": execution_id,
            "update_data": update_data,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        await websocket_manager.broadcast_to_channel(channel, message)
        
        # Also create real-time event
        await realtime_events_service.create_event(
            event_type=EventType.EXECUTION_PROGRESS,
            data={
                "execution_id": execution_id,
                **update_data
            },
            broadcast_scope=BroadcastScope.EXECUTION,
            target_channels=[channel]
        )
        
    except Exception as e:
        logger.error("Failed to broadcast execution update", 
                   execution_id=execution_id, 
                   error=str(e))


async def broadcast_notification_to_user(user_id: int, notification_data: Dict[str, Any]):
    """Broadcast notification to specific user"""
    try:
        message = {
            "type": "new_notification",
            "notification": notification_data,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        await websocket_manager.send_to_user(str(user_id), message, MessagePriority.HIGH)
        
    except Exception as e:
        logger.error("Failed to broadcast notification", 
                   user_id=user_id, 
                   error=str(e))


async def broadcast_activity_update(activity_data: Dict[str, Any]):
    """Broadcast activity update to relevant channels"""
    try:
        message = {
            "type": "activity_update",
            "activity": activity_data,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # Broadcast to general activity channel
        await websocket_manager.broadcast_to_channel("activity", message)
        
        # Also broadcast to project-specific channel if applicable
        if activity_data.get("project_id"):
            project_channel = f"project_{activity_data['project_id']}"
            await websocket_manager.broadcast_to_channel(project_channel, message)
        
    except Exception as e:
        logger.error("Failed to broadcast activity update", error=str(e))


async def get_websocket_stats() -> Dict[str, Any]:
    """Get comprehensive WebSocket statistics"""
    try:
        ws_stats = websocket_manager.get_stats()
        presence_stats = presence_service.get_stats()
        chat_stats = chat_service.get_stats()
        activity_stats = activity_service.get_stats()
        notification_stats = notification_service.get_stats()
        
        return {
            "websocket_manager": ws_stats,
            "presence_service": presence_stats,
            "chat_service": chat_stats,
            "activity_service": activity_stats,
            "notification_service": notification_stats,
            "combined_stats": {
                "total_active_connections": ws_stats.get("active_connections", 0),
                "total_online_users": presence_stats.get("online_users", 0),
                "total_messages_sent": chat_stats.get("messages_sent", 0),
                "total_activities_created": activity_stats.get("activities_created", 0),
                "total_notifications_delivered": notification_stats.get("notifications_delivered", 0)
            }
        }
        
    except Exception as e:
        logger.error("Failed to get WebSocket stats", error=str(e))
        return {
            "error": "Failed to retrieve statistics",
            "message": str(e)
        }