"""
WinTestLab v7 - WebSocket Endpoints
Real-time communication endpoints with JWT authentication
"""

import json
import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime
from fastapi import WebSocket, WebSocketDisconnect, HTTPException, status, Depends, Query
from fastapi.routing import APIRouter

from core.security import authenticate_websocket, rate_limiter
from core.database import get_db_session
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/ws", tags=["WebSocket"])


class ConnectionManager:
    """WebSocket connection manager with authentication and room support"""
    
    def __init__(self):
        # {room_id: {user_id: websocket}}
        self.active_connections: Dict[str, Dict[str, WebSocket]] = {}
        # {user_id: [room_ids]}
        self.user_rooms: Dict[str, List[str]] = {}
        # Connection metadata
        self.connection_metadata: Dict[str, Dict[str, Any]] = {}
    
    async def connect(self, websocket: WebSocket, user_id: str, room_id: str, metadata: Optional[Dict] = None):
        """Accept WebSocket connection and add to room"""
        await websocket.accept()
        
        # Initialize room if it doesn't exist
        if room_id not in self.active_connections:
            self.active_connections[room_id] = {}
        
        # Add connection to room
        self.active_connections[room_id][user_id] = websocket
        
        # Track user rooms
        if user_id not in self.user_rooms:
            self.user_rooms[user_id] = []
        if room_id not in self.user_rooms[user_id]:
            self.user_rooms[user_id].append(room_id)
        
        # Store metadata
        connection_key = f"{user_id}:{room_id}"
        self.connection_metadata[connection_key] = {
            "connected_at": datetime.utcnow(),
            "user_id": user_id,
            "room_id": room_id,
            "metadata": metadata or {}
        }
        
        # Notify room about new connection
        await self.broadcast_to_room(
            room_id,
            {
                "type": "user_joined",
                "user_id": user_id,
                "timestamp": datetime.utcnow().isoformat(),
                "room_id": room_id
            },
            exclude_user=user_id
        )
    
    def disconnect(self, user_id: str, room_id: str):
        """Remove WebSocket connection from room"""
        if room_id in self.active_connections and user_id in self.active_connections[room_id]:
            del self.active_connections[room_id][user_id]
            
            # Remove empty room
            if not self.active_connections[room_id]:
                del self.active_connections[room_id]
        
        # Update user rooms
        if user_id in self.user_rooms and room_id in self.user_rooms[user_id]:
            self.user_rooms[user_id].remove(room_id)
            if not self.user_rooms[user_id]:
                del self.user_rooms[user_id]
        
        # Clean up metadata
        connection_key = f"{user_id}:{room_id}"
        if connection_key in self.connection_metadata:
            del self.connection_metadata[connection_key]
    
    async def send_to_user(self, user_id: str, room_id: str, message: dict):
        """Send message to specific user in room"""
        if (
            room_id in self.active_connections and 
            user_id in self.active_connections[room_id]
        ):
            websocket = self.active_connections[room_id][user_id]
            try:
                await websocket.send_text(json.dumps(message))
            except Exception:
                # Connection is dead, clean up
                self.disconnect(user_id, room_id)
    
    async def broadcast_to_room(self, room_id: str, message: dict, exclude_user: Optional[str] = None):
        """Broadcast message to all users in room"""
        if room_id not in self.active_connections:
            return
        
        disconnected_users = []
        for user_id, websocket in self.active_connections[room_id].items():
            if exclude_user and user_id == exclude_user:
                continue
            
            try:
                await websocket.send_text(json.dumps(message))
            except Exception:
                # Mark for cleanup
                disconnected_users.append(user_id)
        
        # Clean up disconnected users
        for user_id in disconnected_users:
            self.disconnect(user_id, room_id)
    
    def get_room_users(self, room_id: str) -> List[str]:
        """Get list of users in room"""
        if room_id in self.active_connections:
            return list(self.active_connections[room_id].keys())
        return []
    
    def get_user_rooms(self, user_id: str) -> List[str]:
        """Get list of rooms user is connected to"""
        return self.user_rooms.get(user_id, [])
    
    def get_stats(self) -> Dict[str, Any]:
        """Get connection statistics"""
        total_connections = sum(len(users) for users in self.active_connections.values())
        return {
            "total_rooms": len(self.active_connections),
            "total_connections": total_connections,
            "total_users": len(self.user_rooms),
            "rooms": {
                room_id: len(users) for room_id, users in self.active_connections.items()
            }
        }


# Global connection managers
execution_manager = ConnectionManager()
browser_manager = ConnectionManager()
collaboration_manager = ConnectionManager()


@router.websocket("/executions/{execution_id}")
async def execution_websocket(
    websocket: WebSocket,
    execution_id: str,
    token: str = Query(...),
    db: AsyncSession = Depends(get_db_session)
):
    """
    WebSocket endpoint for real-time test execution updates.
    
    Provides real-time streaming of:
    - Test progress updates
    - Live logs
    - Result notifications
    - Status changes
    """
    user_id = await authenticate_websocket(websocket, token)
    
    # Rate limiting for WebSocket connections
    if not rate_limiter.is_allowed(user_id, limit=5, window=60):  # 5 connections per minute
        await websocket.close(code=1008, reason="Rate limit exceeded")
        return
    
    await execution_manager.connect(websocket, user_id, execution_id, {
        "type": "execution",
        "execution_id": execution_id
    })
    
    try:
        # Send initial connection confirmation
        await execution_manager.send_to_user(user_id, execution_id, {
            "type": "connected",
            "execution_id": execution_id,
            "timestamp": datetime.utcnow().isoformat(),
            "message": "Connected to execution stream"
        })
        
        while True:
            try:
                # Receive client messages
                data = await websocket.receive_text()
                message = json.loads(data)
                
                # Handle different message types
                message_type = message.get("type")
                
                if message_type == "subscribe":
                    # Subscribe to specific events
                    events = message.get("events", [])
                    await execution_manager.send_to_user(user_id, execution_id, {
                        "type": "subscription_confirmed",
                        "events": events,
                        "timestamp": datetime.utcnow().isoformat()
                    })
                
                elif message_type == "unsubscribe":
                    # Unsubscribe from events
                    events = message.get("events", [])
                    await execution_manager.send_to_user(user_id, execution_id, {
                        "type": "unsubscription_confirmed",
                        "events": events,
                        "timestamp": datetime.utcnow().isoformat()
                    })
                
                elif message_type == "ping":
                    # Respond to ping
                    await execution_manager.send_to_user(user_id, execution_id, {
                        "type": "pong",
                        "timestamp": datetime.utcnow().isoformat()
                    })
                
                # Rate limit messages
                if not rate_limiter.is_allowed(f"ws:{user_id}", limit=100, window=60):  # 100 messages per minute
                    await websocket.send_text(json.dumps({
                        "type": "rate_limit_warning",
                        "message": "Message rate limit exceeded",
                        "timestamp": datetime.utcnow().isoformat()
                    }))
                    continue
                    
            except WebSocketDisconnect:
                break
            except json.JSONDecodeError:
                await execution_manager.send_to_user(user_id, execution_id, {
                    "type": "error",
                    "message": "Invalid JSON message",
                    "timestamp": datetime.utcnow().isoformat()
                })
            except Exception as e:
                await execution_manager.send_to_user(user_id, execution_id, {
                    "type": "error",
                    "message": f"Message processing error: {str(e)}",
                    "timestamp": datetime.utcnow().isoformat()
                })
                
    except WebSocketDisconnect:
        pass
    finally:
        execution_manager.disconnect(user_id, execution_id)
        await execution_manager.broadcast_to_room(execution_id, {
            "type": "user_left",
            "user_id": user_id,
            "timestamp": datetime.utcnow().isoformat()
        })


@router.websocket("/browser/{session_id}")
async def browser_websocket(
    websocket: WebSocket,
    session_id: str,
    token: str = Query(...),
    db: AsyncSession = Depends(get_db_session)
):
    """
    WebSocket endpoint for browser session control.
    
    Provides real-time browser automation:
    - Command execution
    - Screenshot streaming
    - Console log streaming
    - Network activity monitoring
    """
    user_id = await authenticate_websocket(websocket, token)
    
    await browser_manager.connect(websocket, user_id, session_id, {
        "type": "browser",
        "session_id": session_id
    })
    
    try:
        # Send initial session info
        await browser_manager.send_to_user(user_id, session_id, {
            "type": "session_ready",
            "session_id": session_id,
            "timestamp": datetime.utcnow().isoformat(),
            "capabilities": ["navigate", "click", "type", "screenshot", "console_logs"]
        })
        
        while True:
            try:
                data = await websocket.receive_text()
                message = json.loads(data)
                
                message_type = message.get("type")
                
                if message_type == "command":
                    # Execute browser command
                    command = message.get("action")
                    params = message.get("params", {})
                    
                    # Mock command execution
                    await asyncio.sleep(0.1)  # Simulate command time
                    
                    await browser_manager.send_to_user(user_id, session_id, {
                        "type": "command_result",
                        "command": command,
                        "success": True,
                        "result": {"message": f"Command {command} executed successfully"},
                        "timestamp": datetime.utcnow().isoformat()
                    })
                
                elif message_type == "screenshot":
                    # Take screenshot
                    await browser_manager.send_to_user(user_id, session_id, {
                        "type": "screenshot_result",
                        "screenshot_url": f"/artifacts/screenshots/{session_id}_latest.png",
                        "timestamp": datetime.utcnow().isoformat()
                    })
                
            except WebSocketDisconnect:
                break
            except Exception as e:
                await browser_manager.send_to_user(user_id, session_id, {
                    "type": "error",
                    "message": str(e),
                    "timestamp": datetime.utcnow().isoformat()
                })
                
    except WebSocketDisconnect:
        pass
    finally:
        browser_manager.disconnect(user_id, session_id)


@router.websocket("/collaborate/{session_id}")
async def collaboration_websocket(
    websocket: WebSocket,
    session_id: str,
    token: str = Query(...),
    db: AsyncSession = Depends(get_db_session)
):
    """
    WebSocket endpoint for collaborative sessions.
    
    Enables real-time collaboration:
    - Cursor position sharing
    - Screen sharing coordination
    - Chat messages
    - Annotation sharing
    """
    user_id = await authenticate_websocket(websocket, token)
    
    await collaboration_manager.connect(websocket, user_id, session_id, {
        "type": "collaboration",
        "session_id": session_id
    })
    
    try:
        # Notify others about new participant
        current_users = collaboration_manager.get_room_users(session_id)
        
        await collaboration_manager.send_to_user(user_id, session_id, {
            "type": "session_joined",
            "session_id": session_id,
            "participants": current_users,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        while True:
            try:
                data = await websocket.receive_text()
                message = json.loads(data)
                
                message_type = message.get("type")
                
                if message_type == "cursor":
                    # Broadcast cursor position
                    await collaboration_manager.broadcast_to_room(session_id, {
                        "type": "participant_cursor",
                        "user_id": user_id,
                        "position": message.get("position"),
                        "timestamp": datetime.utcnow().isoformat()
                    }, exclude_user=user_id)
                
                elif message_type == "chat":
                    # Broadcast chat message
                    await collaboration_manager.broadcast_to_room(session_id, {
                        "type": "chat_message",
                        "user_id": user_id,
                        "message": message.get("message"),
                        "timestamp": datetime.utcnow().isoformat()
                    })
                
                elif message_type == "annotation":
                    # Broadcast annotation
                    await collaboration_manager.broadcast_to_room(session_id, {
                        "type": "new_annotation",
                        "user_id": user_id,
                        "annotation": message.get("annotation"),
                        "timestamp": datetime.utcnow().isoformat()
                    })
                
            except WebSocketDisconnect:
                break
            except Exception as e:
                await collaboration_manager.send_to_user(user_id, session_id, {
                    "type": "error",
                    "message": str(e),
                    "timestamp": datetime.utcnow().isoformat()
                })
                
    except WebSocketDisconnect:
        pass
    finally:
        collaboration_manager.disconnect(user_id, session_id)
        
        # Notify remaining participants
        await collaboration_manager.broadcast_to_room(session_id, {
            "type": "participant_left",
            "user_id": user_id,
            "timestamp": datetime.utcnow().isoformat()
        })


# Helper endpoint to broadcast messages to WebSocket rooms (for internal use)
async def broadcast_execution_update(execution_id: str, message: dict):
    """Broadcast execution update to all connected clients"""
    await execution_manager.broadcast_to_room(execution_id, message)


async def broadcast_browser_update(session_id: str, message: dict):
    """Broadcast browser update to all connected clients"""
    await browser_manager.broadcast_to_room(session_id, message)


async def get_websocket_stats() -> Dict[str, Any]:
    """Get WebSocket connection statistics"""
    return {
        "execution_connections": execution_manager.get_stats(),
        "browser_connections": browser_manager.get_stats(),
        "collaboration_connections": collaboration_manager.get_stats()
    }
