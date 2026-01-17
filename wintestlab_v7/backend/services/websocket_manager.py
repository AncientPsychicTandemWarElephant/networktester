"""
WinTestLab v7 - WebSocket Manager Service
Day 8 Sprint 1 - Real-time Collaboration & WebSocket Backend Services

Handles WebSocket connection management, broadcasting, and real-time event delivery.
Provides efficient connection pooling and message routing for collaboration features.
"""

import json
import asyncio
import logging
from typing import Dict, List, Any, Optional, Set, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from collections import defaultdict
from enum import Enum
import weakref
import structlog

from fastapi import WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, and_, or_

# Deferred imports to avoid circular dependencies
# from models.user import User
# from models.realtime import UserPresence, RealtimeEvent, Notification
from core.database import get_db_session

logger = structlog.get_logger(__name__)


class ConnectionStatus(Enum):
    """WebSocket connection status"""
    CONNECTING = "connecting"
    CONNECTED = "connected"
    DISCONNECTING = "disconnecting"
    DISCONNECTED = "disconnected"


class MessagePriority(Enum):
    """Message priority levels"""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


@dataclass
class ConnectionInfo:
    """WebSocket connection information"""
    websocket: WebSocket
    user_id: str
    session_id: str
    channels: Set[str] = field(default_factory=set)
    connected_at: datetime = field(default_factory=datetime.utcnow)
    last_ping: datetime = field(default_factory=datetime.utcnow)
    last_activity: datetime = field(default_factory=datetime.utcnow)
    status: ConnectionStatus = ConnectionStatus.CONNECTING
    metadata: Dict[str, Any] = field(default_factory=dict)
    message_count: int = 0
    error_count: int = 0


@dataclass
class QueuedMessage:
    """Queued message for delivery"""
    message: Dict[str, Any]
    priority: MessagePriority = MessagePriority.NORMAL
    created_at: datetime = field(default_factory=datetime.utcnow)
    max_retries: int = 3
    retry_count: int = 0
    target_user_id: Optional[str] = None
    target_channel: Optional[str] = None


class WebSocketManager:
    """
    Advanced WebSocket connection manager for real-time collaboration.
    
    Features:
    - Connection pooling with automatic cleanup
    - Channel-based broadcasting
    - Message queuing with priority
    - Connection recovery and reconnection handling
    - Presence tracking integration
    - Rate limiting and error handling
    """
    
    def __init__(self, max_connections: int = 1000, cleanup_interval: int = 300):
        # Connection storage: {connection_id: ConnectionInfo}
        self.connections: Dict[str, ConnectionInfo] = {}
        
        # User connections: {user_id: {connection_id}}
        self.user_connections: Dict[str, Set[str]] = defaultdict(set)
        
        # Channel subscriptions: {channel: {user_id}}
        self.channel_subscriptions: Dict[str, Set[str]] = defaultdict(set)
        
        # Message queues: {user_id: [QueuedMessage]}
        self.message_queues: Dict[str, List[QueuedMessage]] = defaultdict(list)
        
        # Configuration
        self.max_connections = max_connections
        self.cleanup_interval = cleanup_interval
        
        # Statistics
        self.stats = {
            "total_connections": 0,
            "active_connections": 0,
            "messages_sent": 0,
            "messages_failed": 0,
            "channels_active": 0,
            "start_time": datetime.utcnow()
        }
        
        # Background tasks
        self._cleanup_task: Optional[asyncio.Task] = None
        self._queue_processor_task: Optional[asyncio.Task] = None
        
        # Event callbacks
        self.event_callbacks: Dict[str, List[Callable]] = defaultdict(list)
        
        logger.info("WebSocket manager initialized", 
                   max_connections=max_connections, 
                   cleanup_interval=cleanup_interval)
    
    async def start_background_tasks(self):
        """Start background maintenance tasks"""
        if not self._cleanup_task:
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
        
        if not self._queue_processor_task:
            self._queue_processor_task = asyncio.create_task(self._process_message_queues())
        
        logger.info("WebSocket manager background tasks started")
    
    async def stop_background_tasks(self):
        """Stop background maintenance tasks"""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
            self._cleanup_task = None
        
        if self._queue_processor_task:
            self._queue_processor_task.cancel()
            try:
                await self._queue_processor_task
            except asyncio.CancelledError:
                pass
            self._queue_processor_task = None
        
        logger.info("WebSocket manager background tasks stopped")
    
    def _generate_connection_id(self, user_id: str, session_id: str) -> str:
        """Generate unique connection ID"""
        timestamp = int(datetime.utcnow().timestamp() * 1000)
        return f"{user_id}:{session_id}:{timestamp}"
    
    async def connect(
        self, 
        websocket: WebSocket, 
        user_id: str, 
        session_id: str,
        initial_channels: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Accept new WebSocket connection and register it.
        
        Args:
            websocket: FastAPI WebSocket instance
            user_id: Authenticated user ID
            session_id: Client session ID
            initial_channels: List of channels to subscribe to initially
            metadata: Additional connection metadata
            
        Returns:
            connection_id: Unique connection identifier
        """
        # Check connection limits
        if len(self.connections) >= self.max_connections:
            await websocket.close(code=1013, reason="Server overloaded")
            raise Exception("Maximum connections exceeded")
        
        # Generate connection ID
        connection_id = self._generate_connection_id(user_id, session_id)
        
        # Accept connection
        await websocket.accept()
        
        # Create connection info
        connection_info = ConnectionInfo(
            websocket=websocket,
            user_id=user_id,
            session_id=session_id,
            channels=set(initial_channels or []),
            metadata=metadata or {},
            status=ConnectionStatus.CONNECTED
        )
        
        # Store connection
        self.connections[connection_id] = connection_info
        self.user_connections[user_id].add(connection_id)
        
        # Subscribe to channels
        for channel in connection_info.channels:
            self.channel_subscriptions[channel].add(user_id)
        
        # Update statistics
        self.stats["total_connections"] += 1
        self.stats["active_connections"] = len(self.connections)
        self.stats["channels_active"] = len([c for c in self.channel_subscriptions.values() if c])
        
        # Update user presence
        await self._update_user_presence(user_id, "online", {
            "socket_id": connection_id,
            "session_id": session_id,
            "connected_at": connection_info.connected_at.isoformat()
        })
        
        # Send connection confirmation
        await self._send_to_connection(connection_id, {
            "type": "connection_established",
            "connection_id": connection_id,
            "user_id": user_id,
            "session_id": session_id,
            "channels": list(connection_info.channels),
            "server_time": datetime.utcnow().isoformat(),
            "features": ["chat", "notifications", "presence", "collaboration"]
        })
        
        # Trigger event callbacks
        await self._trigger_event("user_connected", {
            "user_id": user_id,
            "connection_id": connection_id,
            "session_id": session_id,
            "channels": list(connection_info.channels)
        })
        
        # Process any queued messages
        await self._process_user_queue(user_id)
        
        logger.info("WebSocket connection established", 
                   connection_id=connection_id, 
                   user_id=user_id, 
                   session_id=session_id,
                   channels=list(connection_info.channels))
        
        return connection_id
    
    async def disconnect(self, connection_id: str):
        """
        Disconnect and cleanup WebSocket connection.
        
        Args:
            connection_id: Connection identifier to disconnect
        """
        if connection_id not in self.connections:
            return
        
        connection_info = self.connections[connection_id]
        user_id = connection_info.user_id
        
        # Update connection status
        connection_info.status = ConnectionStatus.DISCONNECTING
        
        # Remove from user connections
        self.user_connections[user_id].discard(connection_id)
        if not self.user_connections[user_id]:
            del self.user_connections[user_id]
        
        # Remove from channel subscriptions
        for channel in connection_info.channels:
            self.channel_subscriptions[channel].discard(user_id)
            if not self.channel_subscriptions[channel]:
                del self.channel_subscriptions[channel]
        
        # Close WebSocket
        try:
            if connection_info.websocket.client_state.name != "DISCONNECTED":
                await connection_info.websocket.close()
        except Exception as e:
            logger.warning("Error closing WebSocket", error=str(e), connection_id=connection_id)
        
        # Remove connection
        del self.connections[connection_id]
        
        # Update statistics
        self.stats["active_connections"] = len(self.connections)
        self.stats["channels_active"] = len([c for c in self.channel_subscriptions.values() if c])
        
        # Update user presence if no more connections
        if user_id not in self.user_connections:
            await self._update_user_presence(user_id, "offline", {
                "disconnected_at": datetime.utcnow().isoformat()
            })
        
        # Trigger event callbacks
        await self._trigger_event("user_disconnected", {
            "user_id": user_id,
            "connection_id": connection_id,
            "session_id": connection_info.session_id,
            "was_connected_for": (datetime.utcnow() - connection_info.connected_at).total_seconds()
        })
        
        logger.info("WebSocket connection disconnected", 
                   connection_id=connection_id, 
                   user_id=user_id, 
                   duration=(datetime.utcnow() - connection_info.connected_at).total_seconds())
    
    async def subscribe_to_channel(self, connection_id: str, channel: str) -> bool:
        """
        Subscribe connection to a channel.
        
        Args:
            connection_id: Connection identifier
            channel: Channel name to subscribe to
            
        Returns:
            bool: True if subscription successful
        """
        if connection_id not in self.connections:
            return False
        
        connection_info = self.connections[connection_id]
        user_id = connection_info.user_id
        
        # Add to connection channels
        connection_info.channels.add(channel)
        
        # Add to channel subscriptions
        self.channel_subscriptions[channel].add(user_id)
        
        # Update statistics
        self.stats["channels_active"] = len([c for c in self.channel_subscriptions.values() if c])
        
        # Send confirmation
        await self._send_to_connection(connection_id, {
            "type": "channel_subscribed",
            "channel": channel,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        logger.debug("Channel subscription added", 
                    connection_id=connection_id, 
                    user_id=user_id, 
                    channel=channel)
        
        return True
    
    async def unsubscribe_from_channel(self, connection_id: str, channel: str) -> bool:
        """
        Unsubscribe connection from a channel.
        
        Args:
            connection_id: Connection identifier
            channel: Channel name to unsubscribe from
            
        Returns:
            bool: True if unsubscription successful
        """
        if connection_id not in self.connections:
            return False
        
        connection_info = self.connections[connection_id]
        user_id = connection_info.user_id
        
        # Remove from connection channels
        connection_info.channels.discard(channel)
        
        # Remove from channel subscriptions
        self.channel_subscriptions[channel].discard(user_id)
        if not self.channel_subscriptions[channel]:
            del self.channel_subscriptions[channel]
        
        # Update statistics
        self.stats["channels_active"] = len([c for c in self.channel_subscriptions.values() if c])
        
        # Send confirmation
        await self._send_to_connection(connection_id, {
            "type": "channel_unsubscribed",
            "channel": channel,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        logger.debug("Channel subscription removed", 
                    connection_id=connection_id, 
                    user_id=user_id, 
                    channel=channel)
        
        return True
    
    async def send_to_user(
        self, 
        user_id: str, 
        message: Dict[str, Any], 
        priority: MessagePriority = MessagePriority.NORMAL,
        queue_if_offline: bool = True
    ) -> int:
        """
        Send message to all connections of a specific user.
        
        Args:
            user_id: Target user ID
            message: Message to send
            priority: Message priority level
            queue_if_offline: Whether to queue message if user is offline
            
        Returns:
            int: Number of connections message was sent to
        """
        if user_id not in self.user_connections:
            if queue_if_offline:
                await self._queue_message(user_id, message, priority)
                logger.debug("Message queued for offline user", user_id=user_id)
                return 0
            else:
                logger.debug("User not connected and queuing disabled", user_id=user_id)
                return 0
        
        sent_count = 0
        failed_connections = []
        
        for connection_id in self.user_connections[user_id].copy():
            try:
                await self._send_to_connection(connection_id, message)
                sent_count += 1
            except Exception as e:
                logger.warning("Failed to send message to connection", 
                             connection_id=connection_id, 
                             user_id=user_id, 
                             error=str(e))
                failed_connections.append(connection_id)
        
        # Clean up failed connections
        for connection_id in failed_connections:
            await self.disconnect(connection_id)
        
        # Update statistics
        self.stats["messages_sent"] += sent_count
        self.stats["messages_failed"] += len(failed_connections)
        
        return sent_count
    
    async def broadcast_to_channel(
        self, 
        channel: str, 
        message: Dict[str, Any], 
        exclude_user: Optional[str] = None,
        priority: MessagePriority = MessagePriority.NORMAL
    ) -> int:
        """
        Broadcast message to all users subscribed to a channel.
        
        Args:
            channel: Channel name
            message: Message to broadcast
            exclude_user: User ID to exclude from broadcast
            priority: Message priority level
            
        Returns:
            int: Number of users message was sent to
        """
        if channel not in self.channel_subscriptions:
            logger.debug("Channel not found", channel=channel)
            return 0
        
        sent_count = 0
        
        for user_id in self.channel_subscriptions[channel].copy():
            if exclude_user and user_id == exclude_user:
                continue
            
            user_sent = await self.send_to_user(user_id, message, priority, queue_if_offline=False)
            if user_sent > 0:
                sent_count += 1
        
        logger.debug("Message broadcast to channel", 
                    channel=channel, 
                    sent_to_users=sent_count, 
                    exclude_user=exclude_user)
        
        return sent_count
    
    async def broadcast_to_all(
        self, 
        message: Dict[str, Any], 
        priority: MessagePriority = MessagePriority.NORMAL
    ) -> int:
        """
        Broadcast message to all connected users.
        
        Args:
            message: Message to broadcast
            priority: Message priority level
            
        Returns:
            int: Number of users message was sent to
        """
        sent_count = 0
        
        for user_id in self.user_connections.keys():
            user_sent = await self.send_to_user(user_id, message, priority, queue_if_offline=False)
            if user_sent > 0:
                sent_count += 1
        
        logger.info("Message broadcast to all users", sent_to_users=sent_count)
        
        return sent_count
    
    async def _send_to_connection(self, connection_id: str, message: Dict[str, Any]):
        """Send message to specific connection"""
        if connection_id not in self.connections:
            raise Exception(f"Connection {connection_id} not found")
        
        connection_info = self.connections[connection_id]
        
        # Add timestamp if not present
        if "timestamp" not in message:
            message["timestamp"] = datetime.utcnow().isoformat()
        
        try:
            await connection_info.websocket.send_text(json.dumps(message))
            connection_info.message_count += 1
            connection_info.last_activity = datetime.utcnow()
        except Exception as e:
            connection_info.error_count += 1
            logger.error("Failed to send message to connection", 
                        connection_id=connection_id, 
                        error=str(e))
            raise
    
    async def _queue_message(
        self, 
        user_id: str, 
        message: Dict[str, Any], 
        priority: MessagePriority = MessagePriority.NORMAL
    ):
        """Queue message for offline user"""
        queued_message = QueuedMessage(
            message=message,
            priority=priority,
            target_user_id=user_id
        )
        
        # Insert by priority (urgent first)
        queue = self.message_queues[user_id]
        if priority == MessagePriority.URGENT:
            queue.insert(0, queued_message)
        elif priority == MessagePriority.HIGH:
            # Insert after other urgent messages
            insert_pos = 0
            for i, msg in enumerate(queue):
                if msg.priority != MessagePriority.URGENT:
                    insert_pos = i
                    break
            queue.insert(insert_pos, queued_message)
        else:
            queue.append(queued_message)
        
        # Limit queue size
        if len(queue) > 100:
            queue.pop()  # Remove oldest normal priority message
    
    async def _process_user_queue(self, user_id: str):
        """Process queued messages for user"""
        if user_id not in self.message_queues:
            return
        
        queue = self.message_queues[user_id]
        processed_messages = []
        
        for message in queue[:10]:  # Process up to 10 messages at once
            try:
                sent_count = await self.send_to_user(
                    user_id, 
                    message.message, 
                    message.priority, 
                    queue_if_offline=False
                )
                if sent_count > 0:
                    processed_messages.append(message)
                else:
                    # User disconnected while processing
                    break
            except Exception as e:
                logger.error("Failed to process queued message", 
                           user_id=user_id, 
                           error=str(e))
                message.retry_count += 1
                if message.retry_count >= message.max_retries:
                    processed_messages.append(message)
        
        # Remove processed messages
        for message in processed_messages:
            queue.remove(message)
        
        if not queue:
            del self.message_queues[user_id]
    
    async def _process_message_queues(self):
        """Background task to process message queues"""
        while True:
            try:
                # Process queues for users that came online
                for user_id in list(self.user_connections.keys()):
                    if user_id in self.message_queues:
                        await self._process_user_queue(user_id)
                
                await asyncio.sleep(5)  # Check every 5 seconds
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Error in message queue processor", error=str(e))
                await asyncio.sleep(10)
    
    async def _cleanup_loop(self):
        """Background cleanup task"""
        while True:
            try:
                await self._cleanup_stale_connections()
                await self._cleanup_old_queued_messages()
                await asyncio.sleep(self.cleanup_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Error in cleanup loop", error=str(e))
                await asyncio.sleep(60)
    
    async def _cleanup_stale_connections(self):
        """Clean up stale or inactive connections"""
        now = datetime.utcnow()
        stale_connections = []
        
        for connection_id, connection_info in self.connections.items():
            # Check for ping timeout (5 minutes)
            if (now - connection_info.last_ping).total_seconds() > 300:
                stale_connections.append(connection_id)
                continue
            
            # Check for activity timeout (30 minutes)
            if (now - connection_info.last_activity).total_seconds() > 1800:
                stale_connections.append(connection_id)
                continue
        
        for connection_id in stale_connections:
            logger.info("Cleaning up stale connection", connection_id=connection_id)
            await self.disconnect(connection_id)
    
    async def _cleanup_old_queued_messages(self):
        """Clean up old queued messages"""
        now = datetime.utcnow()
        cutoff = now - timedelta(hours=24)  # Remove messages older than 24 hours
        
        for user_id, queue in list(self.message_queues.items()):
            queue[:] = [msg for msg in queue if msg.created_at > cutoff]
            if not queue:
                del self.message_queues[user_id]
    
    async def _update_user_presence(self, user_id: str, status: str, metadata: Dict[str, Any]):
        """Update user presence in database"""
        try:
            async with get_db_session() as db:
                # Update or create user presence
                result = await db.execute(
                    select(UserPresence).where(UserPresence.user_id == user_id)
                )
                presence = result.scalar_one_or_none()
                
                if presence:
                    presence.status = status
                    presence.last_activity = datetime.utcnow()
                    presence.socket_id = metadata.get("socket_id")
                    presence.session_id = metadata.get("session_id")
                    if status == "offline":
                        presence.socket_id = None
                else:
                    presence = UserPresence(
                        user_id=user_id,
                        status=status,
                        socket_id=metadata.get("socket_id"),
                        session_id=metadata.get("session_id"),
                        last_activity=datetime.utcnow()
                    )
                    db.add(presence)
                
                await db.commit()
        except Exception as e:
            logger.error("Failed to update user presence", user_id=user_id, error=str(e))
    
    async def _trigger_event(self, event_type: str, event_data: Dict[str, Any]):
        """Trigger registered event callbacks"""
        for callback in self.event_callbacks[event_type]:
            try:
                await callback(event_data)
            except Exception as e:
                logger.error("Error in event callback", 
                           event_type=event_type, 
                           callback=callback.__name__, 
                           error=str(e))
    
    def register_event_callback(self, event_type: str, callback: Callable):
        """Register callback for WebSocket events"""
        self.event_callbacks[event_type].append(callback)
    
    async def ping_connection(self, connection_id: str) -> bool:
        """Send ping to connection and update last_ping timestamp"""
        if connection_id not in self.connections:
            return False
        
        try:
            await self._send_to_connection(connection_id, {
                "type": "ping",
                "timestamp": datetime.utcnow().isoformat()
            })
            self.connections[connection_id].last_ping = datetime.utcnow()
            return True
        except Exception:
            return False
    
    def get_connection_info(self, connection_id: str) -> Optional[Dict[str, Any]]:
        """Get connection information"""
        if connection_id not in self.connections:
            return None
        
        connection_info = self.connections[connection_id]
        return {
            "connection_id": connection_id,
            "user_id": connection_info.user_id,
            "session_id": connection_info.session_id,
            "channels": list(connection_info.channels),
            "connected_at": connection_info.connected_at.isoformat(),
            "last_ping": connection_info.last_ping.isoformat(),
            "last_activity": connection_info.last_activity.isoformat(),
            "status": connection_info.status.value,
            "message_count": connection_info.message_count,
            "error_count": connection_info.error_count,
            "metadata": connection_info.metadata
        }
    
    def get_user_connections(self, user_id: str) -> List[str]:
        """Get all connection IDs for a user"""
        return list(self.user_connections.get(user_id, set()))
    
    def get_channel_users(self, channel: str) -> List[str]:
        """Get all user IDs subscribed to a channel"""
        return list(self.channel_subscriptions.get(channel, set()))
    
    def get_stats(self) -> Dict[str, Any]:
        """Get comprehensive WebSocket manager statistics"""
        uptime = (datetime.utcnow() - self.stats["start_time"]).total_seconds()
        
        return {
            **self.stats,
            "uptime_seconds": uptime,
            "queued_messages": sum(len(queue) for queue in self.message_queues.values()),
            "unique_users_connected": len(self.user_connections),
            "active_channels": len([c for c in self.channel_subscriptions.values() if c]),
            "average_connections_per_user": (
                len(self.connections) / len(self.user_connections) if self.user_connections else 0
            ),
            "message_success_rate": (
                self.stats["messages_sent"] / 
                (self.stats["messages_sent"] + self.stats["messages_failed"])
                if (self.stats["messages_sent"] + self.stats["messages_failed"]) > 0 else 1
            )
        }


# Global WebSocket manager instance
websocket_manager = WebSocketManager()