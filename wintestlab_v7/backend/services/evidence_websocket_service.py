"""
WinTestLab v7 - Evidence WebSocket Service
Real-time notifications for evidence upload progress, analysis results, and network storage status.
"""

import json
import asyncio
from datetime import datetime
from typing import Dict, List, Optional, Any, Set
import structlog

from fastapi import WebSocket, WebSocketDisconnect
from pydantic import BaseModel

logger = structlog.get_logger(__name__)


class EvidenceWebSocketMessage(BaseModel):
    """WebSocket message structure for evidence notifications"""
    type: str
    execution_id: Optional[int] = None
    evidence_id: Optional[int] = None
    data: Dict[str, Any] = {}
    timestamp: datetime = datetime.utcnow()


class EvidenceUploadProgress(BaseModel):
    """Evidence upload progress notification"""
    evidence_id: int
    execution_id: int
    filename: str
    upload_status: str  # 'starting', 'uploading', 'completed', 'failed'
    progress_percentage: float = 0.0
    bytes_uploaded: int = 0
    total_bytes: int = 0
    network_path: Optional[str] = None
    error_message: Optional[str] = None


class AnalysisProgress(BaseModel):
    """Analysis progress notification"""
    analysis_id: int
    evidence_id: int
    analysis_type: str
    status: str  # 'queued', 'running', 'completed', 'failed'
    progress_percentage: float = 0.0
    confidence_score: Optional[float] = None
    findings_count: Optional[int] = None
    error_message: Optional[str] = None


class NetworkStorageStatus(BaseModel):
    """Network storage status notification"""
    is_online: bool
    response_time_ms: float
    connectivity_score: float
    available_space_gb: Optional[float] = None
    error_message: Optional[str] = None
    last_check: datetime = datetime.utcnow()


class EvidenceWebSocketManager:
    """Manages WebSocket connections for evidence notifications"""
    
    def __init__(self):
        # Store active connections by execution ID and connection type
        self.execution_connections: Dict[int, Set[WebSocket]] = {}
        self.global_connections: Set[WebSocket] = set()
        self.evidence_connections: Dict[int, Set[WebSocket]] = {}
        
        # Message queues for different notification types
        self.upload_progress_queue = asyncio.Queue()
        self.analysis_progress_queue = asyncio.Queue()
        self.network_status_queue = asyncio.Queue()
        
        self._running = False
        self._worker_tasks = []
        
        logger.info("EvidenceWebSocketManager initialized")
    
    async def start_workers(self):
        """Start background workers for processing message queues"""
        
        if self._running:
            return
        
        self._running = True
        
        # Start worker tasks
        self._worker_tasks = [
            asyncio.create_task(self._process_upload_progress()),
            asyncio.create_task(self._process_analysis_progress()),
            asyncio.create_task(self._process_network_status())
        ]
        
        logger.info("Evidence WebSocket workers started")
    
    async def stop_workers(self):
        """Stop background workers"""
        
        self._running = False
        
        # Cancel all worker tasks
        for task in self._worker_tasks:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        
        self._worker_tasks = []
        
        logger.info("Evidence WebSocket workers stopped")
    
    async def connect_to_execution(self, websocket: WebSocket, execution_id: int):
        """Connect WebSocket to specific execution notifications"""
        
        await websocket.accept()
        
        if execution_id not in self.execution_connections:
            self.execution_connections[execution_id] = set()
        
        self.execution_connections[execution_id].add(websocket)
        
        # Send initial connection confirmation
        await self._send_to_websocket(websocket, EvidenceWebSocketMessage(
            type="connection_established",
            execution_id=execution_id,
            data={"message": f"Connected to execution {execution_id} evidence notifications"}
        ))
        
        logger.info("WebSocket connected to execution", execution_id=execution_id)
        
        try:
            while True:
                # Keep connection alive and handle client messages if needed
                await websocket.receive_text()
        except WebSocketDisconnect:
            await self.disconnect_from_execution(websocket, execution_id)
    
    async def connect_global(self, websocket: WebSocket):
        """Connect WebSocket to global evidence notifications"""
        
        await websocket.accept()
        self.global_connections.add(websocket)
        
        # Send initial connection confirmation
        await self._send_to_websocket(websocket, EvidenceWebSocketMessage(
            type="global_connection_established",
            data={"message": "Connected to global evidence notifications"}
        ))
        
        logger.info("WebSocket connected globally")
        
        try:
            while True:
                # Keep connection alive
                await websocket.receive_text()
        except WebSocketDisconnect:
            await self.disconnect_global(websocket)
    
    async def connect_to_evidence(self, websocket: WebSocket, evidence_id: int):
        """Connect WebSocket to specific evidence notifications"""
        
        await websocket.accept()
        
        if evidence_id not in self.evidence_connections:
            self.evidence_connections[evidence_id] = set()
        
        self.evidence_connections[evidence_id].add(websocket)
        
        # Send initial connection confirmation
        await self._send_to_websocket(websocket, EvidenceWebSocketMessage(
            type="evidence_connection_established",
            evidence_id=evidence_id,
            data={"message": f"Connected to evidence {evidence_id} notifications"}
        ))
        
        logger.info("WebSocket connected to evidence", evidence_id=evidence_id)
        
        try:
            while True:
                await websocket.receive_text()
        except WebSocketDisconnect:
            await self.disconnect_from_evidence(websocket, evidence_id)
    
    async def disconnect_from_execution(self, websocket: WebSocket, execution_id: int):
        """Disconnect WebSocket from execution notifications"""
        
        if execution_id in self.execution_connections:
            self.execution_connections[execution_id].discard(websocket)
            
            if not self.execution_connections[execution_id]:
                del self.execution_connections[execution_id]
        
        logger.info("WebSocket disconnected from execution", execution_id=execution_id)
    
    async def disconnect_global(self, websocket: WebSocket):
        """Disconnect WebSocket from global notifications"""
        
        self.global_connections.discard(websocket)
        logger.info("WebSocket disconnected globally")
    
    async def disconnect_from_evidence(self, websocket: WebSocket, evidence_id: int):
        """Disconnect WebSocket from evidence notifications"""
        
        if evidence_id in self.evidence_connections:
            self.evidence_connections[evidence_id].discard(websocket)
            
            if not self.evidence_connections[evidence_id]:
                del self.evidence_connections[evidence_id]
        
        logger.info("WebSocket disconnected from evidence", evidence_id=evidence_id)
    
    async def notify_upload_progress(self, progress: EvidenceUploadProgress):
        """Queue upload progress notification"""
        
        await self.upload_progress_queue.put(progress)
    
    async def notify_analysis_progress(self, progress: AnalysisProgress):
        """Queue analysis progress notification"""
        
        await self.analysis_progress_queue.put(progress)
    
    async def notify_network_status(self, status: NetworkStorageStatus):
        """Queue network storage status notification"""
        
        await self.network_status_queue.put(status)
    
    async def _process_upload_progress(self):
        """Process upload progress notifications"""
        
        while self._running:
            try:
                progress = await self.upload_progress_queue.get()
                
                message = EvidenceWebSocketMessage(
                    type="upload_progress",
                    execution_id=progress.execution_id,
                    evidence_id=progress.evidence_id,
                    data={
                        "filename": progress.filename,
                        "upload_status": progress.upload_status,
                        "progress_percentage": progress.progress_percentage,
                        "bytes_uploaded": progress.bytes_uploaded,
                        "total_bytes": progress.total_bytes,
                        "network_path": progress.network_path,
                        "error_message": progress.error_message
                    }
                )
                
                # Send to execution-specific connections
                await self._broadcast_to_execution(progress.execution_id, message)
                
                # Send to evidence-specific connections
                if progress.evidence_id:
                    await self._broadcast_to_evidence(progress.evidence_id, message)
                
                # Send to global connections
                await self._broadcast_global(message)
                
                logger.debug("Upload progress notification sent",
                            evidence_id=progress.evidence_id,
                            execution_id=progress.execution_id,
                            status=progress.upload_status)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Error processing upload progress notification", error=str(e))
    
    async def _process_analysis_progress(self):
        """Process analysis progress notifications"""
        
        while self._running:
            try:
                progress = await self.analysis_progress_queue.get()
                
                message = EvidenceWebSocketMessage(
                    type="analysis_progress",
                    evidence_id=progress.evidence_id,
                    data={
                        "analysis_id": progress.analysis_id,
                        "analysis_type": progress.analysis_type,
                        "status": progress.status,
                        "progress_percentage": progress.progress_percentage,
                        "confidence_score": progress.confidence_score,
                        "findings_count": progress.findings_count,
                        "error_message": progress.error_message
                    }
                )
                
                # Send to evidence-specific connections
                await self._broadcast_to_evidence(progress.evidence_id, message)
                
                # Send to global connections
                await self._broadcast_global(message)
                
                logger.debug("Analysis progress notification sent",
                            analysis_id=progress.analysis_id,
                            evidence_id=progress.evidence_id,
                            status=progress.status)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Error processing analysis progress notification", error=str(e))
    
    async def _process_network_status(self):
        """Process network storage status notifications"""
        
        while self._running:
            try:
                status = await self.network_status_queue.get()
                
                message = EvidenceWebSocketMessage(
                    type="network_storage_status",
                    data={
                        "is_online": status.is_online,
                        "response_time_ms": status.response_time_ms,
                        "connectivity_score": status.connectivity_score,
                        "available_space_gb": status.available_space_gb,
                        "error_message": status.error_message,
                        "last_check": status.last_check.isoformat()
                    }
                )
                
                # Send to all connections (this is system-wide status)
                await self._broadcast_global(message)
                
                for execution_connections in self.execution_connections.values():
                    for websocket in execution_connections.copy():
                        await self._send_to_websocket(websocket, message)
                
                logger.debug("Network status notification sent",
                            is_online=status.is_online,
                            response_time_ms=status.response_time_ms)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Error processing network status notification", error=str(e))
    
    async def _broadcast_to_execution(self, execution_id: int, message: EvidenceWebSocketMessage):
        """Broadcast message to all connections for specific execution"""
        
        if execution_id not in self.execution_connections:
            return
        
        connections = self.execution_connections[execution_id].copy()
        
        for websocket in connections:
            await self._send_to_websocket(websocket, message)
    
    async def _broadcast_to_evidence(self, evidence_id: int, message: EvidenceWebSocketMessage):
        """Broadcast message to all connections for specific evidence"""
        
        if evidence_id not in self.evidence_connections:
            return
        
        connections = self.evidence_connections[evidence_id].copy()
        
        for websocket in connections:
            await self._send_to_websocket(websocket, message)
    
    async def _broadcast_global(self, message: EvidenceWebSocketMessage):
        """Broadcast message to all global connections"""
        
        connections = self.global_connections.copy()
        
        for websocket in connections:
            await self._send_to_websocket(websocket, message)
    
    async def _send_to_websocket(self, websocket: WebSocket, message: EvidenceWebSocketMessage):
        """Send message to specific WebSocket connection"""
        
        try:
            message_json = message.model_dump(mode='json')
            # Convert datetime to ISO string for JSON serialization
            if 'timestamp' in message_json:
                message_json['timestamp'] = message.timestamp.isoformat()
            
            await websocket.send_text(json.dumps(message_json))
            
        except WebSocketDisconnect:
            # Connection was closed, clean up
            self.global_connections.discard(websocket)
            
            # Remove from execution connections
            for execution_id, connections in self.execution_connections.items():
                connections.discard(websocket)
            
            # Remove from evidence connections
            for evidence_id, connections in self.evidence_connections.items():
                connections.discard(websocket)
                
        except Exception as e:
            logger.warning("Failed to send WebSocket message", error=str(e))
    
    def get_connection_stats(self) -> Dict[str, Any]:
        """Get connection statistics"""
        
        return {
            "global_connections": len(self.global_connections),
            "execution_connections": {
                execution_id: len(connections)
                for execution_id, connections in self.execution_connections.items()
            },
            "evidence_connections": {
                evidence_id: len(connections)
                for evidence_id, connections in self.evidence_connections.items()
            },
            "total_connections": (
                len(self.global_connections) +
                sum(len(connections) for connections in self.execution_connections.values()) +
                sum(len(connections) for connections in self.evidence_connections.values())
            ),
            "workers_running": self._running
        }


# Global instance
evidence_websocket_manager = EvidenceWebSocketManager()

async def get_evidence_websocket_manager() -> EvidenceWebSocketManager:
    """Dependency to get evidence WebSocket manager"""
    return evidence_websocket_manager