"""
WinTestLab v7 - Chat Service
Day 8 Sprint 1 - Real-time Collaboration & WebSocket Backend Services

Handles team messaging, chat channels, and collaborative communication.
Provides real-time chat functionality with message persistence and moderation.
"""

import json
import asyncio
import re
from typing import Dict, List, Any, Optional, Union, Set
from datetime import datetime, timedelta
from enum import Enum
import structlog

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, and_, or_, func, text
from sqlalchemy.orm import selectinload

from models.realtime import Message, UserPresence
from models.user import User
from models.test import TestExecution, TestCase, TestPlan
from core.database import get_db_session
from services.websocket_manager import websocket_manager, MessagePriority
from services.realtime_events_service import realtime_events_service, EventType, BroadcastScope
from services.notification_service import notification_service, NotificationType

logger = structlog.get_logger(__name__)


class MessageType(Enum):
    """Message types"""
    TEXT = "text"
    SYSTEM = "system"
    FILE = "file"
    MENTION = "mention"
    REACTION = "reaction"
    COMMAND = "command"


class ChannelType(Enum):
    """Channel types"""
    GENERAL = "general"
    PROJECT = "project"
    EXECUTION = "execution"
    PRIVATE = "private"
    SYSTEM = "system"


class ChatService:
    """
    Service for handling team chat and messaging in WinTestLab.
    
    Features:
    - Multi-channel messaging
    - Real-time message delivery
    - Message threading and replies
    - User mentions and notifications
    - Message reactions and interactions
    - File attachments support
    - Message search and history
    - Rate limiting and moderation
    """
    
    def __init__(self):
        # Default channels for new projects
        self.default_channels = [
            "general",
            "testing-updates",
            "bug-reports",
            "announcements"
        ]
        
        # Message rate limits (messages per minute)
        self.rate_limits = {
            "default": 60,
            "mentions": 20,
            "files": 10
        }
        
        # User message counts for rate limiting
        self.user_message_counts: Dict[str, Dict[str, int]] = {}
        
        # Active typing users per channel
        self.typing_users: Dict[str, Set[str]] = {}
        
        # Statistics
        self.stats = {
            "messages_sent": 0,
            "mentions_sent": 0,
            "reactions_added": 0,
            "files_shared": 0,
            "channels_active": 0,
            "start_time": datetime.utcnow()
        }
        
        # Background tasks
        self._cleanup_task: Optional[asyncio.Task] = None
        self._typing_cleanup_task: Optional[asyncio.Task] = None
        
        logger.info("Chat service initialized")
    
    async def start_background_tasks(self):
        """Start background maintenance tasks"""
        if not self._cleanup_task:
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
        
        if not self._typing_cleanup_task:
            self._typing_cleanup_task = asyncio.create_task(self._typing_cleanup_loop())
        
        logger.info("Chat service background tasks started")
    
    async def stop_background_tasks(self):
        """Stop background maintenance tasks"""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
            self._cleanup_task = None
        
        if self._typing_cleanup_task:
            self._typing_cleanup_task.cancel()
            try:
                await self._typing_cleanup_task
            except asyncio.CancelledError:
                pass
            self._typing_cleanup_task = None
        
        logger.info("Chat service background tasks stopped")
    
    async def send_message(
        self,
        user_id: Union[str, int],
        channel: str,
        message: str,
        message_type: MessageType = MessageType.TEXT,
        parent_message_id: Optional[int] = None,
        test_execution_id: Optional[int] = None,
        test_case_id: Optional[int] = None,
        test_plan_id: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Send a message to a channel.
        
        Args:
            user_id: Sender user ID
            channel: Target channel
            message: Message content
            message_type: Type of message
            parent_message_id: Parent message ID for threading
            test_execution_id: Associated test execution
            test_case_id: Associated test case
            test_plan_id: Associated test plan
            metadata: Additional message metadata
            
        Returns:
            dict: Message data if sent successfully
        """
        try:
            # Convert to int if string
            if isinstance(user_id, str):
                user_id = int(user_id)
            
            # Check rate limits
            if not await self._check_rate_limit(user_id, message_type):
                logger.warning("Message rate limit exceeded", user_id=user_id, channel=channel)
                return None
            
            # Validate message content
            if not self._validate_message(message, message_type):
                logger.warning("Invalid message content", user_id=user_id, channel=channel)
                return None
            
            # Process mentions
            mentioned_users = self._extract_mentions(message)
            
            # Store message in database
            message_data = await self._store_message(
                user_id=user_id,
                channel=channel,
                message=message,
                message_type=message_type.value,
                parent_message_id=parent_message_id,
                test_execution_id=test_execution_id,
                test_case_id=test_case_id,
                test_plan_id=test_plan_id,
                mentioned_users=mentioned_users,
                metadata=metadata or {}
            )
            
            if not message_data:
                return None
            
            # Broadcast message to channel
            await self._broadcast_message(message_data, channel, user_id)
            
            # Send notifications for mentions
            if mentioned_users:
                await self._notify_mentioned_users(mentioned_users, message_data, user_id)
            
            # Update statistics
            self.stats["messages_sent"] += 1
            if mentioned_users:
                self.stats["mentions_sent"] += len(mentioned_users)
            
            # Create real-time event
            await realtime_events_service.create_event(
                event_type=EventType.MESSAGE_SENT,
                user_id=str(user_id),
                data={
                    "message_id": message_data["id"],
                    "channel": channel,
                    "message_preview": message[:100],
                    "mentioned_users": mentioned_users
                },
                broadcast_scope=BroadcastScope.CHANNEL,
                target_channels=[channel]
            )
            
            logger.info("Message sent", 
                       message_id=message_data["id"],
                       user_id=user_id,
                       channel=channel,
                       mentioned_users=len(mentioned_users))
            
            return message_data
            
        except Exception as e:
            logger.error("Failed to send message", 
                        user_id=user_id,
                        channel=channel,
                        error=str(e))
            return None
    
    async def _store_message(
        self,
        user_id: int,
        channel: str,
        message: str,
        message_type: str,
        parent_message_id: Optional[int],
        test_execution_id: Optional[int],
        test_case_id: Optional[int],
        test_plan_id: Optional[int],
        mentioned_users: List[int],
        metadata: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Store message in database"""
        try:
            async with get_db_session() as db:
                # Process message content (convert to HTML, handle formatting)
                message_html = self._process_message_content(message)
                
                # Create message record
                message_record = Message(
                    user_id=user_id,
                    channel=channel,
                    message_type=message_type,
                    message=message,
                    message_html=message_html,
                    metadata=json.dumps(metadata),
                    parent_message_id=parent_message_id,
                    test_execution_id=test_execution_id,
                    test_case_id=test_case_id,
                    test_plan_id=test_plan_id,
                    mention_user_ids=json.dumps(mentioned_users) if mentioned_users else None
                )
                
                db.add(message_record)
                await db.commit()
                await db.refresh(message_record)
                
                # Get sender information
                result = await db.execute(
                    select(User).where(User.id == user_id)
                )
                sender = result.scalar_one_or_none()
                
                # Format message data for response
                message_data = {
                    "id": message_record.id,
                    "user_id": user_id,
                    "username": sender.username if sender else "Unknown",
                    "full_name": sender.full_name if sender else "Unknown User",
                    "channel": channel,
                    "message": message,
                    "message_html": message_html,
                    "message_type": message_type,
                    "parent_message_id": parent_message_id,
                    "thread_count": 0,
                    "test_execution_id": test_execution_id,
                    "test_case_id": test_case_id,
                    "test_plan_id": test_plan_id,
                    "mentioned_users": mentioned_users,
                    "reactions": [],
                    "is_edited": False,
                    "created_at": message_record.created_at.isoformat(),
                    "metadata": metadata
                }
                
                return message_data
                
        except Exception as e:
            logger.error("Failed to store message", error=str(e))
            return None
    
    async def _broadcast_message(self, message_data: Dict[str, Any], channel: str, sender_id: int):
        """Broadcast message to channel subscribers"""
        try:
            websocket_message = {
                "type": "chat_message",
                "channel": channel,
                **message_data
            }
            
            # Broadcast to channel
            await websocket_manager.broadcast_to_channel(
                channel, websocket_message, exclude_user=str(sender_id)
            )
            
            # Also send to sender for confirmation
            await websocket_manager.send_to_user(
                str(sender_id), websocket_message, MessagePriority.NORMAL
            )
            
        except Exception as e:
            logger.error("Failed to broadcast message", 
                        message_id=message_data.get("id"),
                        error=str(e))
    
    async def _notify_mentioned_users(
        self, 
        mentioned_users: List[int], 
        message_data: Dict[str, Any], 
        sender_id: int
    ):
        """Send notifications to mentioned users"""
        try:
            async with get_db_session() as db:
                # Get sender information
                result = await db.execute(
                    select(User).where(User.id == sender_id)
                )
                sender = result.scalar_one_or_none()
                sender_name = sender.full_name if sender else "Someone"
                
                # Send notification to each mentioned user
                for user_id in mentioned_users:
                    if user_id != sender_id:  # Don't notify self
                        await notification_service.create_notification(
                            user_id=user_id,
                            notification_type=NotificationType.USER_MENTION,
                            data={
                                "message_id": message_data["id"],
                                "channel": message_data["channel"],
                                "mention_author": sender_name,
                                "context": f"#{message_data['channel']}",
                                "message_preview": message_data["message"][:100]
                            },
                            entity_type="message",
                            entity_id=message_data["id"]
                        )
            
        except Exception as e:
            logger.error("Failed to notify mentioned users", error=str(e))
    
    def _extract_mentions(self, message: str) -> List[int]:
        """Extract user mentions from message content"""
        try:
            # Pattern to match @username or @user_id
            mention_pattern = r'@(\w+|#\d+)'
            matches = re.findall(mention_pattern, message)
            
            mentioned_users = []
            for match in matches:
                if match.startswith('#'):
                    # Direct user ID mention
                    try:
                        user_id = int(match[1:])
                        mentioned_users.append(user_id)
                    except ValueError:
                        pass
                else:
                    # Username mention - would need to resolve to user ID
                    # For now, skip username resolution
                    pass
            
            return mentioned_users
            
        except Exception as e:
            logger.error("Failed to extract mentions", error=str(e))
            return []
    
    def _process_message_content(self, message: str) -> str:
        """Process message content to generate HTML version"""
        try:
            # Basic processing - escape HTML and add simple formatting
            import html
            processed = html.escape(message)
            
            # Convert mentions to links
            processed = re.sub(
                r'@(\w+)',
                r'<span class="mention">@\1</span>',
                processed
            )
            
            # Convert URLs to links
            processed = re.sub(
                r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+',
                r'<a href="\g<0>" target="_blank">\g<0></a>',
                processed
            )
            
            # Convert newlines to <br>
            processed = processed.replace('\n', '<br>')
            
            return processed
            
        except Exception as e:
            logger.error("Failed to process message content", error=str(e))
            return message
    
    def _validate_message(self, message: str, message_type: MessageType) -> bool:
        """Validate message content"""
        if not message or not message.strip():
            return False
        
        if len(message) > 5000:  # Max message length
            return False
        
        if message_type == MessageType.TEXT:
            # Check for spam patterns
            if len(set(message)) < 3 and len(message) > 20:  # Repeated characters
                return False
        
        return True
    
    async def _check_rate_limit(self, user_id: int, message_type: MessageType) -> bool:
        """Check if user has exceeded rate limits"""
        try:
            now = datetime.utcnow()
            minute_key = now.strftime("%Y-%m-%d-%H-%M")
            user_key = str(user_id)
            
            # Initialize user counters if needed
            if user_key not in self.user_message_counts:
                self.user_message_counts[user_key] = {}
            
            # Get current count for this minute
            current_count = self.user_message_counts[user_key].get(minute_key, 0)
            
            # Check against rate limit
            limit = self.rate_limits.get(message_type.value, self.rate_limits["default"])
            
            if current_count >= limit:
                return False
            
            # Increment counter
            self.user_message_counts[user_key][minute_key] = current_count + 1
            
            # Clean up old entries
            cutoff_time = now - timedelta(minutes=5)
            cutoff_key = cutoff_time.strftime("%Y-%m-%d-%H-%M")
            
            keys_to_remove = [
                key for key in self.user_message_counts[user_key].keys()
                if key < cutoff_key
            ]
            
            for key in keys_to_remove:
                del self.user_message_counts[user_key][key]
            
            return True
            
        except Exception as e:
            logger.error("Failed to check rate limit", user_id=user_id, error=str(e))
            return True  # Allow on error
    
    async def add_reaction(
        self, 
        message_id: int, 
        user_id: Union[str, int], 
        reaction: str
    ) -> bool:
        """Add reaction to a message"""
        try:
            if isinstance(user_id, str):
                user_id = int(user_id)
            
            async with get_db_session() as db:
                # Get message
                result = await db.execute(
                    select(Message).where(Message.id == message_id)
                )
                message = result.scalar_one_or_none()
                
                if not message:
                    return False
                
                # Parse existing reactions
                reactions = json.loads(message.reactions) if message.reactions else []
                
                # Check if user already reacted with this reaction
                existing_reaction = None
                for r in reactions:
                    if r.get("reaction") == reaction:
                        existing_reaction = r
                        break
                
                if existing_reaction:
                    # Add user to existing reaction
                    if user_id not in existing_reaction.get("users", []):
                        existing_reaction["users"].append(user_id)
                        existing_reaction["count"] = len(existing_reaction["users"])
                else:
                    # Create new reaction
                    reactions.append({
                        "reaction": reaction,
                        "users": [user_id],
                        "count": 1,
                        "created_at": datetime.utcnow().isoformat()
                    })
                
                # Update message
                message.reactions = json.dumps(reactions)
                await db.commit()
                
                # Broadcast reaction update
                await self._broadcast_reaction_update(message_id, reactions, message.channel)
                
                self.stats["reactions_added"] += 1
                
                logger.debug("Reaction added", 
                           message_id=message_id,
                           user_id=user_id,
                           reaction=reaction)
                
                return True
                
        except Exception as e:
            logger.error("Failed to add reaction", 
                        message_id=message_id,
                        user_id=user_id,
                        error=str(e))
            return False
    
    async def _broadcast_reaction_update(self, message_id: int, reactions: List[Dict], channel: str):
        """Broadcast reaction update to channel"""
        try:
            websocket_message = {
                "type": "message_reaction_updated",
                "message_id": message_id,
                "reactions": reactions,
                "channel": channel,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            await websocket_manager.broadcast_to_channel(channel, websocket_message)
            
        except Exception as e:
            logger.error("Failed to broadcast reaction update", 
                        message_id=message_id,
                        error=str(e))
    
    async def set_typing_status(self, user_id: Union[str, int], channel: str, is_typing: bool):
        """Set user typing status in channel"""
        try:
            user_key = str(user_id)
            
            if is_typing:
                # Add user to typing list
                if channel not in self.typing_users:
                    self.typing_users[channel] = set()
                
                if user_key not in self.typing_users[channel]:
                    self.typing_users[channel].add(user_key)
                    
                    # Broadcast typing status
                    await websocket_manager.broadcast_to_channel(channel, {
                        "type": "user_typing",
                        "user_id": user_key,
                        "channel": channel,
                        "is_typing": True,
                        "timestamp": datetime.utcnow().isoformat()
                    }, exclude_user=user_key)
            else:
                # Remove user from typing list
                if channel in self.typing_users:
                    self.typing_users[channel].discard(user_key)
                    
                    if not self.typing_users[channel]:
                        del self.typing_users[channel]
                    
                    # Broadcast typing stopped
                    await websocket_manager.broadcast_to_channel(channel, {
                        "type": "user_typing",
                        "user_id": user_key,
                        "channel": channel,
                        "is_typing": False,
                        "timestamp": datetime.utcnow().isoformat()
                    }, exclude_user=user_key)
            
        except Exception as e:
            logger.error("Failed to set typing status", 
                        user_id=user_id,
                        channel=channel,
                        error=str(e))
    
    async def get_channel_messages(
        self,
        channel: str,
        limit: int = 50,
        before_message_id: Optional[int] = None,
        after_message_id: Optional[int] = None,
        include_threads: bool = False
    ) -> List[Dict[str, Any]]:
        """Get messages for a channel"""
        try:
            async with get_db_session() as db:
                query = select(Message).options(selectinload(Message.user)).where(
                    Message.channel == channel
                )
                
                if not include_threads:
                    query = query.where(Message.parent_message_id.is_(None))
                
                if before_message_id:
                    query = query.where(Message.id < before_message_id)
                
                if after_message_id:
                    query = query.where(Message.id > after_message_id)
                
                query = query.order_by(Message.created_at.desc()).limit(limit)
                
                result = await db.execute(query)
                messages = result.scalars().all()
                
                # Format messages
                formatted_messages = []
                for message in messages:
                    message_data = {
                        "id": message.id,
                        "user_id": message.user_id,
                        "username": message.user.username if message.user else "Unknown",
                        "full_name": message.user.full_name if message.user else "Unknown User",
                        "channel": message.channel,
                        "message": message.message,
                        "message_html": message.message_html,
                        "message_type": message.message_type,
                        "parent_message_id": message.parent_message_id,
                        "thread_count": message.thread_count,
                        "test_execution_id": message.test_execution_id,
                        "test_case_id": message.test_case_id,
                        "test_plan_id": message.test_plan_id,
                        "mentioned_users": json.loads(message.mention_user_ids) if message.mention_user_ids else [],
                        "reactions": json.loads(message.reactions) if message.reactions else [],
                        "is_edited": bool(message.is_edited),
                        "created_at": message.created_at.isoformat(),
                        "updated_at": message.updated_at.isoformat() if message.updated_at else None,
                        "metadata": json.loads(message.metadata) if message.metadata else {}
                    }
                    formatted_messages.append(message_data)
                
                # Reverse to get chronological order
                formatted_messages.reverse()
                
                return formatted_messages
                
        except Exception as e:
            logger.error("Failed to get channel messages", channel=channel, error=str(e))
            return []
    
    async def get_thread_messages(self, parent_message_id: int, limit: int = 100) -> List[Dict[str, Any]]:
        """Get messages in a thread"""
        try:
            async with get_db_session() as db:
                query = select(Message).options(selectinload(Message.user)).where(
                    Message.parent_message_id == parent_message_id
                ).order_by(Message.created_at.asc()).limit(limit)
                
                result = await db.execute(query)
                messages = result.scalars().all()
                
                # Format messages (same as get_channel_messages)
                formatted_messages = []
                for message in messages:
                    message_data = {
                        "id": message.id,
                        "user_id": message.user_id,
                        "username": message.user.username if message.user else "Unknown",
                        "full_name": message.user.full_name if message.user else "Unknown User",
                        "channel": message.channel,
                        "message": message.message,
                        "message_html": message.message_html,
                        "message_type": message.message_type,
                        "parent_message_id": message.parent_message_id,
                        "thread_count": message.thread_count,
                        "reactions": json.loads(message.reactions) if message.reactions else [],
                        "is_edited": bool(message.is_edited),
                        "created_at": message.created_at.isoformat(),
                        "metadata": json.loads(message.metadata) if message.metadata else {}
                    }
                    formatted_messages.append(message_data)
                
                return formatted_messages
                
        except Exception as e:
            logger.error("Failed to get thread messages", 
                        parent_message_id=parent_message_id,
                        error=str(e))
            return []
    
    async def _cleanup_loop(self):
        """Background cleanup task"""
        while True:
            try:
                await self._cleanup_old_messages()
                await self._cleanup_rate_limit_counters()
                await asyncio.sleep(3600)  # Run every hour
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Error in chat cleanup loop", error=str(e))
                await asyncio.sleep(300)  # Wait 5 minutes on error
    
    async def _typing_cleanup_loop(self):
        """Background task to clean up stale typing indicators"""
        while True:
            try:
                # Clean up typing indicators older than 10 seconds
                # (users should send typing updates every 5 seconds)
                await asyncio.sleep(10)
                
                # In a real implementation, we'd track timestamp for each typing user
                # For now, just clear all typing indicators periodically
                current_time = datetime.utcnow()
                
                # Clear typing indicators for inactive users
                # This is a simplified implementation
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Error in typing cleanup loop", error=str(e))
                await asyncio.sleep(30)
    
    async def _cleanup_old_messages(self):
        """Clean up old messages based on retention policy"""
        try:
            async with get_db_session() as db:
                # Keep messages for 90 days
                cutoff_date = datetime.utcnow() - timedelta(days=90)
                
                result = await db.execute(
                    delete(Message).where(Message.created_at < cutoff_date)
                )
                
                deleted_count = result.rowcount
                await db.commit()
                
                if deleted_count > 0:
                    logger.info("Cleaned up old messages", count=deleted_count)
                
        except Exception as e:
            logger.error("Failed to cleanup old messages", error=str(e))
    
    def _cleanup_rate_limit_counters(self):
        """Clean up old rate limit counters"""
        try:
            now = datetime.utcnow()
            cutoff_time = now - timedelta(minutes=10)
            cutoff_key = cutoff_time.strftime("%Y-%m-%d-%H-%M")
            
            for user_key in list(self.user_message_counts.keys()):
                user_counters = self.user_message_counts[user_key]
                
                # Remove old entries
                keys_to_remove = [
                    key for key in user_counters.keys()
                    if key < cutoff_key
                ]
                
                for key in keys_to_remove:
                    del user_counters[key]
                
                # Remove user if no counters left
                if not user_counters:
                    del self.user_message_counts[user_key]
            
        except Exception as e:
            logger.error("Failed to cleanup rate limit counters", error=str(e))
    
    def get_stats(self) -> Dict[str, Any]:
        """Get chat service statistics"""
        uptime = (datetime.utcnow() - self.stats["start_time"]).total_seconds()
        
        return {
            **self.stats,
            "uptime_seconds": uptime,
            "active_typing_channels": len(self.typing_users),
            "total_typing_users": sum(len(users) for users in self.typing_users.values()),
            "users_with_rate_limits": len(self.user_message_counts),
            "messages_per_minute": (
                self.stats["messages_sent"] / (uptime / 60) if uptime > 0 else 0
            )
        }


# Global chat service instance
chat_service = ChatService()