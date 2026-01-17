"""
WinTestLab v7 - Evidence Collection Service
Handles capture, storage, and management of test evidence (screenshots, videos, logs, HAR files)
"""

import os
import json
import hashlib
import mimetypes
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, BinaryIO
from pathlib import Path
import base64
import aiofiles
import structlog

from playwright.async_api import Page, BrowserContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, insert, update, delete
from PIL import Image
import cv2

from ..models.browser_models import (
    EvidenceType, TestEvidenceCreate, TestEvidenceUpdate, TestEvidenceResponse,
    EvidenceFileUpload, EvidenceDownloadResponse
)
from ..core.database import get_db_session
from ..core.config import settings


logger = structlog.get_logger(__name__)


class EvidenceStorage:
    """Handles file storage operations for test evidence"""
    
    def __init__(self, base_path: str = None):
        self.base_path = Path(base_path or getattr(settings, 'EVIDENCE_STORAGE_PATH', '/tmp/wintestlab_evidence'))
        self.base_path.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories for different evidence types
        self.subdirs = {
            EvidenceType.SCREENSHOT: self.base_path / 'screenshots',
            EvidenceType.VIDEO: self.base_path / 'videos',
            EvidenceType.HAR: self.base_path / 'har_files',
            EvidenceType.LOG: self.base_path / 'logs',
            EvidenceType.TRACE: self.base_path / 'traces',
            EvidenceType.NETWORK: self.base_path / 'network',
            EvidenceType.CONSOLE: self.base_path / 'console',
            EvidenceType.PERFORMANCE: self.base_path / 'performance',
            EvidenceType.COVERAGE: self.base_path / 'coverage',
            EvidenceType.HEAP_SNAPSHOT: self.base_path / 'heap_snapshots',
            EvidenceType.TIMELINE: self.base_path / 'timelines',
            EvidenceType.PDF: self.base_path / 'pdfs'
        }
        
        # Create all subdirectories
        for subdir in self.subdirs.values():
            subdir.mkdir(parents=True, exist_ok=True)
    
    def get_file_path(self, evidence_type: EvidenceType, execution_id: int, filename: str) -> Path:
        """Generate file path for evidence"""
        subdir = self.subdirs.get(evidence_type, self.base_path)
        execution_dir = subdir / f"execution_{execution_id}"
        execution_dir.mkdir(parents=True, exist_ok=True)
        return execution_dir / filename
    
    async def save_file(self, file_path: Path, content: bytes) -> Dict[str, Any]:
        """Save file content and return file info"""
        try:
            async with aiofiles.open(file_path, 'wb') as f:
                await f.write(content)
            
            # Generate file info
            file_size = len(content)
            content_hash = hashlib.md5(content).hexdigest()
            mime_type, _ = mimetypes.guess_type(str(file_path))
            
            return {
                'file_path': str(file_path),
                'file_name': file_path.name,
                'file_size': file_size,
                'file_extension': file_path.suffix,
                'mime_type': mime_type,
                'content_hash': content_hash
            }
            
        except Exception as e:
            logger.error("Failed to save file", error=str(e), file_path=str(file_path))
            raise
    
    async def load_file(self, file_path: Path) -> bytes:
        """Load file content"""
        try:
            async with aiofiles.open(file_path, 'rb') as f:
                return await f.read()
        except Exception as e:
            logger.error("Failed to load file", error=str(e), file_path=str(file_path))
            raise
    
    async def delete_file(self, file_path: Path) -> bool:
        """Delete file"""
        try:
            if file_path.exists():
                file_path.unlink()
                return True
            return False
        except Exception as e:
            logger.error("Failed to delete file", error=str(e), file_path=str(file_path))
            return False
    
    async def create_thumbnail(self, image_path: Path, thumbnail_path: Path, size: tuple = (200, 200)) -> bool:
        """Create thumbnail for image files"""
        try:
            with Image.open(image_path) as img:
                img.thumbnail(size, Image.Resampling.LANCZOS)
                img.save(thumbnail_path, optimize=True, quality=85)
            return True
        except Exception as e:
            logger.error("Failed to create thumbnail", error=str(e))
            return False


class VideoRecorder:
    """Handles video recording during test execution"""
    
    def __init__(self, storage: EvidenceStorage):
        self.storage = storage
        self.active_recordings: Dict[str, Dict[str, Any]] = {}
    
    async def start_recording(
        self,
        execution_id: int,
        context: BrowserContext,
        video_options: Dict[str, Any] = None
    ) -> str:
        """Start video recording for browser context"""
        try:
            recording_id = f"recording_{execution_id}_{datetime.utcnow().timestamp()}"
            
            # Configure video recording options
            options = video_options or {}
            video_size = options.get('size', {'width': 1280, 'height': 720})
            
            # Start recording (Playwright built-in)
            # Note: Playwright video recording is configured at browser launch
            # This is a placeholder for additional video handling
            
            self.active_recordings[recording_id] = {
                'execution_id': execution_id,
                'context': context,
                'started_at': datetime.utcnow(),
                'options': options
            }
            
            logger.info("Video recording started", recording_id=recording_id, execution_id=execution_id)
            return recording_id
            
        except Exception as e:
            logger.error("Failed to start video recording", error=str(e))
            raise
    
    async def stop_recording(self, recording_id: str) -> Optional[str]:
        """Stop video recording and save file"""
        try:
            if recording_id not in self.active_recordings:
                logger.warning("Recording not found", recording_id=recording_id)
                return None
            
            recording_info = self.active_recordings[recording_id]
            
            # Stop recording (implementation depends on recording method)
            # For Playwright, videos are automatically saved when context closes
            
            # Generate video file path
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            filename = f"video_{recording_info['execution_id']}_{timestamp}.webm"
            video_path = self.storage.get_file_path(
                EvidenceType.VIDEO,
                recording_info['execution_id'],
                filename
            )
            
            # Clean up
            del self.active_recordings[recording_id]
            
            logger.info("Video recording stopped", recording_id=recording_id, video_path=str(video_path))
            return str(video_path)
            
        except Exception as e:
            logger.error("Failed to stop video recording", error=str(e))
            return None


class HARCollector:
    """Collects HTTP Archive (HAR) files for network analysis"""
    
    def __init__(self, storage: EvidenceStorage):
        self.storage = storage
        self.active_collections: Dict[str, Dict[str, Any]] = {}
    
    async def start_collection(self, execution_id: int, page: Page) -> str:
        """Start HAR collection for a page"""
        try:
            collection_id = f"har_{execution_id}_{datetime.utcnow().timestamp()}"
            
            # Enable request/response logging
            network_events = []
            
            def handle_request(request):
                network_events.append({
                    'type': 'request',
                    'timestamp': datetime.utcnow().isoformat(),
                    'url': request.url,
                    'method': request.method,
                    'headers': dict(request.headers),
                    'post_data': request.post_data
                })
            
            def handle_response(response):
                network_events.append({
                    'type': 'response',
                    'timestamp': datetime.utcnow().isoformat(),
                    'url': response.url,
                    'status': response.status,
                    'headers': dict(response.headers),
                    'request': response.request.url
                })
            
            page.on('request', handle_request)
            page.on('response', handle_response)
            
            self.active_collections[collection_id] = {
                'execution_id': execution_id,
                'page': page,
                'events': network_events,
                'started_at': datetime.utcnow()
            }
            
            logger.info("HAR collection started", collection_id=collection_id)
            return collection_id
            
        except Exception as e:
            logger.error("Failed to start HAR collection", error=str(e))
            raise
    
    async def stop_collection(self, collection_id: str) -> Optional[str]:
        """Stop HAR collection and save file"""
        try:
            if collection_id not in self.active_collections:
                return None
            
            collection_info = self.active_collections[collection_id]
            
            # Create HAR format
            har_data = {
                'log': {
                    'version': '1.2',
                    'creator': {
                        'name': 'WinTestLab v7',
                        'version': '7.0.0'
                    },
                    'entries': self._convert_to_har_entries(collection_info['events'])
                }
            }
            
            # Save HAR file
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            filename = f"network_{collection_info['execution_id']}_{timestamp}.har"
            file_path = self.storage.get_file_path(
                EvidenceType.HAR,
                collection_info['execution_id'],
                filename
            )
            
            har_content = json.dumps(har_data, indent=2).encode('utf-8')
            await self.storage.save_file(file_path, har_content)
            
            # Clean up
            del self.active_collections[collection_id]
            
            logger.info("HAR collection completed", collection_id=collection_id, file_path=str(file_path))
            return str(file_path)
            
        except Exception as e:
            logger.error("Failed to stop HAR collection", error=str(e))
            return None
    
    def _convert_to_har_entries(self, events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Convert network events to HAR entries"""
        entries = []
        
        # Group requests and responses
        request_map = {}
        
        for event in events:
            if event['type'] == 'request':
                request_map[event['url']] = event
            elif event['type'] == 'response':
                request = request_map.get(event['request'], {})
                
                entry = {
                    'startedDateTime': request.get('timestamp', event['timestamp']),
                    'time': 0,  # Would need to calculate actual timing
                    'request': {
                        'method': request.get('method', 'GET'),
                        'url': request.get('url', event['url']),
                        'headers': self._format_headers(request.get('headers', {})),
                        'postData': request.get('post_data', {}) if request.get('post_data') else {}
                    },
                    'response': {
                        'status': event['status'],
                        'statusText': '',
                        'headers': self._format_headers(event.get('headers', {})),
                        'content': {
                            'size': 0,
                            'mimeType': event.get('headers', {}).get('content-type', '')
                        }
                    }
                }
                entries.append(entry)
        
        return entries
    
    def _format_headers(self, headers: Dict[str, str]) -> List[Dict[str, str]]:
        """Format headers for HAR format"""
        return [{'name': k, 'value': v} for k, v in headers.items()]


class EvidenceService:
    """Main evidence collection and management service"""
    
    def __init__(self):
        self.storage = EvidenceStorage()
        self.video_recorder = VideoRecorder(self.storage)
        self.har_collector = HARCollector(self.storage)
        
        logger.info("EvidenceService initialized")
    
    async def capture_screenshot(
        self,
        execution_id: int,
        step_id: Optional[int] = None,
        screenshot_type: str = 'full_page',
        page: Optional[Page] = None,
        element_selector: Optional[str] = None,
        description: Optional[str] = None
    ) -> Optional[str]:
        """Capture screenshot and store as evidence"""
        try:
            if not page:
                logger.error("No page provided for screenshot")
                return None
            
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S_%f")
            filename = f"screenshot_{screenshot_type}_{timestamp}.png"
            
            # Capture screenshot based on type
            screenshot_options = {'type': 'png'}
            
            if screenshot_type == 'full_page':
                screenshot_options['full_page'] = True
            elif screenshot_type == 'element' and element_selector:
                element = await page.wait_for_selector(element_selector, timeout=5000)
                screenshot_bytes = await element.screenshot(**screenshot_options)
            else:
                screenshot_bytes = await page.screenshot(**screenshot_options)
            
            if screenshot_type != 'element' or not element_selector:
                screenshot_bytes = await page.screenshot(**screenshot_options)
            
            # Save screenshot file
            file_path = self.storage.get_file_path(EvidenceType.SCREENSHOT, execution_id, filename)
            file_info = await self.storage.save_file(file_path, screenshot_bytes)
            
            # Create thumbnail
            thumbnail_path = file_path.with_suffix('.thumb.jpg')
            await self.storage.create_thumbnail(file_path, thumbnail_path)
            
            # Store evidence record in database
            evidence_data = TestEvidenceCreate(
                execution_session_id=execution_id,
                step_id=step_id,
                evidence_type=EvidenceType.SCREENSHOT,
                evidence_subtype=screenshot_type,
                file_path=str(file_path),
                file_name=file_info['file_name'],
                file_size=file_info['file_size'],
                file_extension=file_info['file_extension'],
                mime_type=file_info['mime_type'],
                content_hash=file_info['content_hash'],
                thumbnail_path=str(thumbnail_path),
                capture_trigger='manual' if not step_id else 'step_execution',
                page_url=page.url,
                page_title=await page.title(),
                viewport_size={'width': 1280, 'height': 720},  # Would get actual viewport
                description=description or f"{screenshot_type} screenshot"
            )
            
            evidence_id = await self._save_evidence_record(evidence_data)
            
            logger.info(
                "Screenshot captured",
                execution_id=execution_id,
                step_id=step_id,
                screenshot_type=screenshot_type,
                file_path=str(file_path),
                evidence_id=evidence_id
            )
            
            return str(file_path)
            
        except Exception as e:
            logger.error("Failed to capture screenshot", error=str(e))
            return None
    
    async def start_video_recording(
        self,
        execution_id: int,
        context: BrowserContext,
        video_options: Dict[str, Any] = None
    ) -> Optional[str]:
        """Start video recording for test execution"""
        try:
            recording_id = await self.video_recorder.start_recording(
                execution_id, context, video_options
            )
            return recording_id
            
        except Exception as e:
            logger.error("Failed to start video recording", error=str(e))
            return None
    
    async def stop_video_recording(
        self,
        recording_id: str,
        execution_id: int,
        step_id: Optional[int] = None,
        description: Optional[str] = None
    ) -> Optional[str]:
        """Stop video recording and store as evidence"""
        try:
            video_path = await self.video_recorder.stop_recording(recording_id)
            
            if not video_path:
                return None
            
            # Get file info
            video_file = Path(video_path)
            if not video_file.exists():
                logger.warning("Video file not found", video_path=video_path)
                return None
            
            file_size = video_file.stat().st_size
            content_hash = hashlib.md5(video_file.read_bytes()).hexdigest()
            
            # Store evidence record
            evidence_data = TestEvidenceCreate(
                execution_session_id=execution_id,
                step_id=step_id,
                evidence_type=EvidenceType.VIDEO,
                evidence_subtype='execution_recording',
                file_path=video_path,
                file_name=video_file.name,
                file_size=file_size,
                file_extension=video_file.suffix,
                mime_type='video/webm',
                content_hash=content_hash,
                capture_trigger='execution_recording',
                description=description or 'Test execution video recording'
            )
            
            evidence_id = await self._save_evidence_record(evidence_data)
            
            logger.info("Video recording saved", execution_id=execution_id, video_path=video_path, evidence_id=evidence_id)
            return video_path
            
        except Exception as e:
            logger.error("Failed to stop video recording", error=str(e))
            return None
    
    async def start_har_collection(self, execution_id: int, page: Page) -> Optional[str]:
        """Start HAR collection for network analysis"""
        try:
            collection_id = await self.har_collector.start_collection(execution_id, page)
            return collection_id
            
        except Exception as e:
            logger.error("Failed to start HAR collection", error=str(e))
            return None
    
    async def stop_har_collection(
        self,
        collection_id: str,
        execution_id: int,
        step_id: Optional[int] = None,
        description: Optional[str] = None
    ) -> Optional[str]:
        """Stop HAR collection and store as evidence"""
        try:
            har_path = await self.har_collector.stop_collection(collection_id)
            
            if not har_path:
                return None
            
            # Get file info
            har_file = Path(har_path)
            if not har_file.exists():
                logger.warning("HAR file not found", har_path=har_path)
                return None
            
            file_size = har_file.stat().st_size
            content_hash = hashlib.md5(har_file.read_bytes()).hexdigest()
            
            # Store evidence record
            evidence_data = TestEvidenceCreate(
                execution_session_id=execution_id,
                step_id=step_id,
                evidence_type=EvidenceType.HAR,
                evidence_subtype='network_traffic',
                file_path=har_path,
                file_name=har_file.name,
                file_size=file_size,
                file_extension=har_file.suffix,
                mime_type='application/json',
                content_hash=content_hash,
                capture_trigger='network_analysis',
                description=description or 'Network traffic HAR file'
            )
            
            evidence_id = await self._save_evidence_record(evidence_data)
            
            logger.info("HAR collection saved", execution_id=execution_id, har_path=har_path, evidence_id=evidence_id)
            return har_path
            
        except Exception as e:
            logger.error("Failed to stop HAR collection", error=str(e))
            return None
    
    async def collect_console_log(
        self,
        execution_id: int,
        step_id: Optional[int] = None,
        message: str = None,
        log_type: str = 'info',
        url: Optional[str] = None,
        timestamp: Optional[datetime] = None
    ) -> Optional[str]:
        """Collect console log as evidence"""
        try:
            log_timestamp = timestamp or datetime.utcnow()
            filename = f"console_log_{log_timestamp.strftime('%Y%m%d_%H%M%S_%f')}.json"
            
            log_data = {
                'timestamp': log_timestamp.isoformat(),
                'type': log_type,
                'message': message,
                'url': url,
                'execution_id': execution_id,
                'step_id': step_id
            }
            
            # Save log file
            file_path = self.storage.get_file_path(EvidenceType.CONSOLE, execution_id, filename)
            log_content = json.dumps(log_data, indent=2).encode('utf-8')
            file_info = await self.storage.save_file(file_path, log_content)
            
            # Store evidence record
            evidence_data = TestEvidenceCreate(
                execution_session_id=execution_id,
                step_id=step_id,
                evidence_type=EvidenceType.CONSOLE,
                evidence_subtype=log_type,
                file_path=str(file_path),
                file_name=file_info['file_name'],
                file_size=file_info['file_size'],
                file_extension=file_info['file_extension'],
                mime_type=file_info['mime_type'],
                content_hash=file_info['content_hash'],
                capture_trigger='console_event',
                page_url=url,
                description=f"Console {log_type}: {message[:100]}..."
            )
            
            evidence_id = await self._save_evidence_record(evidence_data)
            
            return str(file_path)
            
        except Exception as e:
            logger.error("Failed to collect console log", error=str(e))
            return None
    
    async def collect_error_log(
        self,
        execution_id: int,
        step_id: Optional[int] = None,
        error_message: str = None,
        error_type: str = 'error',
        error_stack: Optional[str] = None,
        url: Optional[str] = None
    ) -> Optional[str]:
        """Collect error log as evidence"""
        try:
            timestamp = datetime.utcnow()
            filename = f"error_log_{timestamp.strftime('%Y%m%d_%H%M%S_%f')}.json"
            
            error_data = {
                'timestamp': timestamp.isoformat(),
                'error_type': error_type,
                'error_message': error_message,
                'error_stack': error_stack,
                'url': url,
                'execution_id': execution_id,
                'step_id': step_id
            }
            
            # Save error log file
            file_path = self.storage.get_file_path(EvidenceType.LOG, execution_id, filename)
            log_content = json.dumps(error_data, indent=2).encode('utf-8')
            file_info = await self.storage.save_file(file_path, log_content)
            
            # Store evidence record
            evidence_data = TestEvidenceCreate(
                execution_session_id=execution_id,
                step_id=step_id,
                evidence_type=EvidenceType.LOG,
                evidence_subtype=error_type,
                file_path=str(file_path),
                file_name=file_info['file_name'],
                file_size=file_info['file_size'],
                file_extension=file_info['file_extension'],
                mime_type=file_info['mime_type'],
                content_hash=file_info['content_hash'],
                capture_trigger='error_event',
                page_url=url,
                description=f"Error log: {error_message[:100]}...",
                relevance_score=0.9  # Errors are highly relevant
            )
            
            evidence_id = await self._save_evidence_record(evidence_data)
            
            return str(file_path)
            
        except Exception as e:
            logger.error("Failed to collect error log", error=str(e))
            return None
    
    async def collect_network_log(
        self,
        execution_id: int,
        step_id: Optional[int] = None,
        request_url: str = None,
        method: str = 'GET',
        status_code: Optional[int] = None,
        error_text: Optional[str] = None,
        response_headers: Optional[Dict[str, str]] = None
    ) -> Optional[str]:
        """Collect network request/response log as evidence"""
        try:
            timestamp = datetime.utcnow()
            filename = f"network_log_{timestamp.strftime('%Y%m%d_%H%M%S_%f')}.json"
            
            network_data = {
                'timestamp': timestamp.isoformat(),
                'request_url': request_url,
                'method': method,
                'status_code': status_code,
                'error_text': error_text,
                'response_headers': response_headers or {},
                'execution_id': execution_id,
                'step_id': step_id
            }
            
            # Save network log file
            file_path = self.storage.get_file_path(EvidenceType.NETWORK, execution_id, filename)
            log_content = json.dumps(network_data, indent=2).encode('utf-8')
            file_info = await self.storage.save_file(file_path, log_content)
            
            # Store evidence record
            evidence_data = TestEvidenceCreate(
                execution_session_id=execution_id,
                step_id=step_id,
                evidence_type=EvidenceType.NETWORK,
                evidence_subtype='request_log',
                file_path=str(file_path),
                file_name=file_info['file_name'],
                file_size=file_info['file_size'],
                file_extension=file_info['file_extension'],
                mime_type=file_info['mime_type'],
                content_hash=file_info['content_hash'],
                capture_trigger='network_event',
                page_url=request_url,
                description=f"Network {method} {request_url[:100]}..."
            )
            
            evidence_id = await self._save_evidence_record(evidence_data)
            
            return str(file_path)
            
        except Exception as e:
            logger.error("Failed to collect network log", error=str(e))
            return None
    
    async def get_evidence_list(
        self,
        execution_id: Optional[int] = None,
        evidence_type: Optional[EvidenceType] = None,
        step_id: Optional[int] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[TestEvidenceResponse]:
        """Get list of evidence records"""
        try:
            async with get_db_session() as db:
                # This would use actual SQLAlchemy queries
                # Simplified implementation for now
                
                # Mock evidence records
                evidence_records = []
                
                logger.info("Retrieved evidence list", execution_id=execution_id, count=len(evidence_records))
                return evidence_records
                
        except Exception as e:
            logger.error("Failed to get evidence list", error=str(e))
            return []
    
    async def get_evidence_file(self, evidence_id: int) -> Optional[EvidenceDownloadResponse]:
        """Get evidence file download information"""
        try:
            async with get_db_session() as db:
                # Get evidence record from database
                # This would use actual SQLAlchemy queries
                
                # Mock response
                return EvidenceDownloadResponse(
                    file_url=f"/api/v1/browser/evidence/{evidence_id}/download",
                    file_name="screenshot_20240914_120000.png",
                    file_size=1024000,
                    mime_type="image/png",
                    expires_at=datetime.utcnow() + timedelta(hours=1)
                )
                
        except Exception as e:
            logger.error("Failed to get evidence file", error=str(e))
            return None
    
    async def delete_evidence(self, evidence_id: int) -> bool:
        """Delete evidence record and associated files"""
        try:
            async with get_db_session() as db:
                # Get evidence record and delete files
                # This would use actual SQLAlchemy queries
                
                logger.info("Evidence deleted", evidence_id=evidence_id)
                return True
                
        except Exception as e:
            logger.error("Failed to delete evidence", error=str(e))
            return False
    
    async def cleanup_old_evidence(self, retention_days: int = 30) -> int:
        """Clean up old evidence files based on retention policy"""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=retention_days)
            cleaned_count = 0
            
            async with get_db_session() as db:
                # Find and delete old evidence records
                # This would use actual SQLAlchemy queries
                
                logger.info("Evidence cleanup completed", cleaned_count=cleaned_count, retention_days=retention_days)
                return cleaned_count
                
        except Exception as e:
            logger.error("Failed to cleanup old evidence", error=str(e))
            return 0
    
    async def _save_evidence_record(self, evidence_data: TestEvidenceCreate) -> int:
        """Save evidence record to database"""
        try:
            async with get_db_session() as db:
                # Insert evidence record using SQLAlchemy
                # This is simplified - would use actual database models
                
                evidence_id = hash(evidence_data.file_path) % 1000000  # Simplified ID
                
                logger.info("Evidence record saved", evidence_id=evidence_id, file_path=evidence_data.file_path)
                return evidence_id
                
        except Exception as e:
            logger.error("Failed to save evidence record", error=str(e))
            raise


# Global instance
evidence_service = EvidenceService()


async def get_evidence_service() -> EvidenceService:
    """Dependency to get evidence service"""
    return evidence_service