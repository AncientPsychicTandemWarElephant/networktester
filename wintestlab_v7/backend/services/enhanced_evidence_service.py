"""
WinTestLab v7 - Enhanced Evidence Collection Service
Comprehensive evidence collection with high-resolution capture, performance metrics,
and network shared folder integration for remote coding agent access.
"""

import os
import json
import asyncio
import base64
import hashlib
import time
import io
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, BinaryIO, Tuple, Union
import structlog
from dataclasses import dataclass, asdict

import aiofiles
from playwright.async_api import Page, BrowserContext, Request, Response
from PIL import Image, ImageEnhance, ImageFilter
import cv2
import numpy as np

from .network_storage_service import NetworkStorageService, get_network_storage_service, UploadResult
from ..models.browser_models import EvidenceType
from ..core.database import get_db_session

logger = structlog.get_logger(__name__)


@dataclass
class CaptureMetadata:
    """Comprehensive metadata for evidence capture"""
    timestamp: datetime
    execution_id: int
    step_id: Optional[int]
    page_url: str
    page_title: str
    viewport_size: Dict[str, int]
    device_info: Dict[str, Any]
    browser_context: Dict[str, Any]
    capture_trigger: str
    quality_metrics: Dict[str, float] = None
    performance_metrics: Dict[str, Any] = None


@dataclass
class ScreenshotCapture:
    """Screenshot capture result with metadata"""
    file_path: str
    network_path: Optional[str]
    file_size: int
    dimensions: Tuple[int, int]
    format: str
    quality_score: float
    metadata: CaptureMetadata
    thumbnail_path: Optional[str] = None
    checksum: str = ""


@dataclass
class VideoCapture:
    """Video capture result with metadata"""
    file_path: str
    network_path: Optional[str]
    file_size: int
    duration_ms: int
    fps: int
    resolution: Tuple[int, int]
    codec: str
    quality_score: float
    metadata: CaptureMetadata
    preview_frame: Optional[str] = None
    checksum: str = ""


@dataclass
class HARCapture:
    """HAR file capture result with analysis"""
    file_path: str
    network_path: Optional[str]
    file_size: int
    request_count: int
    response_count: int
    total_duration_ms: int
    performance_score: float
    metadata: CaptureMetadata
    analysis_summary: Dict[str, Any] = None
    checksum: str = ""


@dataclass
class LogCapture:
    """Log capture result with analysis"""
    file_path: str
    network_path: Optional[str]
    file_size: int
    log_level: str
    entry_count: int
    error_count: int
    warning_count: int
    severity_score: float
    metadata: CaptureMetadata
    summary: Dict[str, Any] = None
    checksum: str = ""


class PerformanceMetricsCollector:
    """Collects comprehensive performance metrics during testing"""
    
    def __init__(self):
        self.metrics = {
            'page_load_time': [],
            'resource_load_times': [],
            'network_requests': [],
            'javascript_errors': [],
            'console_messages': [],
            'memory_usage': [],
            'cpu_usage': []
        }
        self.start_time = None
        self.active_requests = {}
    
    async def start_collection(self, page: Page):
        """Start collecting performance metrics"""
        self.start_time = time.time()
        
        # Monitor network requests
        page.on('request', self._handle_request)
        page.on('response', self._handle_response)
        page.on('requestfailed', self._handle_request_failed)
        
        # Monitor console messages
        page.on('console', self._handle_console)
        page.on('pageerror', self._handle_page_error)
        
        logger.info("Performance metrics collection started")
    
    def _handle_request(self, request: Request):
        """Handle network request"""
        self.active_requests[request.url] = {
            'start_time': time.time(),
            'method': request.method,
            'url': request.url,
            'headers': dict(request.headers)
        }
        
        self.metrics['network_requests'].append({
            'timestamp': time.time(),
            'type': 'request',
            'method': request.method,
            'url': request.url,
            'resource_type': request.resource_type
        })
    
    def _handle_response(self, response: Response):
        """Handle network response"""
        request_data = self.active_requests.get(response.url)
        if request_data:
            response_time = time.time() - request_data['start_time']
            
            self.metrics['resource_load_times'].append({
                'url': response.url,
                'method': request_data['method'],
                'status': response.status,
                'response_time_ms': response_time * 1000,
                'content_length': len(response.headers.get('content-length', '0'))
            })
            
            self.metrics['network_requests'].append({
                'timestamp': time.time(),
                'type': 'response',
                'url': response.url,
                'status': response.status,
                'response_time_ms': response_time * 1000
            })
            
            del self.active_requests[response.url]
    
    def _handle_request_failed(self, request: Request):
        """Handle failed network request"""
        self.metrics['network_requests'].append({
            'timestamp': time.time(),
            'type': 'failed_request',
            'method': request.method,
            'url': request.url,
            'failure_text': request.failure
        })
        
        if request.url in self.active_requests:
            del self.active_requests[request.url]
    
    def _handle_console(self, message):
        """Handle console message"""
        self.metrics['console_messages'].append({
            'timestamp': time.time(),
            'type': message.type,
            'text': message.text,
            'location': message.location
        })
        
        if message.type == 'error':
            self.metrics['javascript_errors'].append({
                'timestamp': time.time(),
                'text': message.text,
                'location': message.location
            })
    
    def _handle_page_error(self, error):
        """Handle page error"""
        self.metrics['javascript_errors'].append({
            'timestamp': time.time(),
            'type': 'page_error',
            'message': str(error),
            'stack': getattr(error, 'stack', None)
        })
    
    async def collect_memory_metrics(self, page: Page) -> Dict[str, Any]:
        """Collect memory usage metrics"""
        try:
            # Get JavaScript heap usage
            heap_info = await page.evaluate("""() => {
                if (performance.memory) {
                    return {
                        used: performance.memory.usedJSHeapSize,
                        total: performance.memory.totalJSHeapSize,
                        limit: performance.memory.jsHeapSizeLimit
                    };
                }
                return null;
            }""")
            
            if heap_info:
                self.metrics['memory_usage'].append({
                    'timestamp': time.time(),
                    'heap_used_mb': heap_info['used'] / (1024 * 1024),
                    'heap_total_mb': heap_info['total'] / (1024 * 1024),
                    'heap_limit_mb': heap_info['limit'] / (1024 * 1024)
                })
            
            return heap_info
            
        except Exception as e:
            logger.warning("Failed to collect memory metrics", error=str(e))
            return {}
    
    async def collect_performance_timing(self, page: Page) -> Dict[str, Any]:
        """Collect page load performance timing"""
        try:
            timing_info = await page.evaluate("""() => {
                const timing = performance.timing;
                const navigation = performance.getEntriesByType('navigation')[0];
                
                return {
                    dns_lookup: timing.domainLookupEnd - timing.domainLookupStart,
                    tcp_connect: timing.connectEnd - timing.connectStart,
                    request: timing.responseStart - timing.requestStart,
                    response: timing.responseEnd - timing.responseStart,
                    dom_processing: timing.domContentLoadedEventStart - timing.responseEnd,
                    load_complete: timing.loadEventEnd - timing.navigationStart,
                    total_load_time: timing.loadEventEnd - timing.fetchStart,
                    first_paint: navigation ? navigation.responseEnd - navigation.fetchStart : null,
                    dom_interactive: timing.domInteractive - timing.navigationStart,
                    dom_complete: timing.domComplete - timing.navigationStart
                };
            }""")
            
            self.metrics['page_load_time'].append({
                'timestamp': time.time(),
                **timing_info
            })
            
            return timing_info
            
        except Exception as e:
            logger.warning("Failed to collect performance timing", error=str(e))
            return {}
    
    def get_summary(self) -> Dict[str, Any]:
        """Get performance metrics summary"""
        current_time = time.time()
        collection_duration = current_time - self.start_time if self.start_time else 0
        
        return {
            'collection_duration_ms': collection_duration * 1000,
            'total_requests': len([r for r in self.metrics['network_requests'] if r['type'] == 'request']),
            'total_responses': len([r for r in self.metrics['network_requests'] if r['type'] == 'response']),
            'failed_requests': len([r for r in self.metrics['network_requests'] if r['type'] == 'failed_request']),
            'javascript_errors': len(self.metrics['javascript_errors']),
            'console_messages': len(self.metrics['console_messages']),
            'average_response_time_ms': self._calculate_average_response_time(),
            'slowest_requests': self._get_slowest_requests(5),
            'error_rate': self._calculate_error_rate(),
            'page_load_metrics': self.metrics['page_load_time'][-1] if self.metrics['page_load_time'] else {}
        }
    
    def _calculate_average_response_time(self) -> float:
        """Calculate average response time"""
        response_times = [r['response_time_ms'] for r in self.metrics['resource_load_times']]
        return sum(response_times) / len(response_times) if response_times else 0.0
    
    def _get_slowest_requests(self, count: int) -> List[Dict]:
        """Get slowest network requests"""
        return sorted(
            self.metrics['resource_load_times'],
            key=lambda x: x['response_time_ms'],
            reverse=True
        )[:count]
    
    def _calculate_error_rate(self) -> float:
        """Calculate error rate percentage"""
        total_requests = len([r for r in self.metrics['network_requests'] if r['type'] == 'request'])
        failed_requests = len([r for r in self.metrics['network_requests'] if r['type'] == 'failed_request'])
        
        return (failed_requests / total_requests * 100) if total_requests > 0 else 0.0


class AdvancedScreenshotCapture:
    """Advanced screenshot capture with quality optimization"""
    
    def __init__(self, network_storage: NetworkStorageService):
        self.network_storage = network_storage
        self.temp_path = Path("./temp_screenshots")
        self.temp_path.mkdir(exist_ok=True)
    
    async def capture_high_resolution_screenshot(
        self,
        page: Page,
        execution_id: int,
        step_id: Optional[int] = None,
        capture_type: str = "full_page",
        quality_level: str = "high",
        element_selector: Optional[str] = None,
        description: Optional[str] = None
    ) -> ScreenshotCapture:
        """Capture high-resolution screenshot with quality optimization"""
        
        try:
            timestamp = datetime.utcnow()
            
            # Generate metadata
            metadata = await self._generate_capture_metadata(page, execution_id, step_id, "screenshot")
            
            # Configure screenshot options based on quality level
            screenshot_options = self._get_screenshot_options(quality_level, capture_type)
            
            # Capture screenshot
            screenshot_bytes = await self._capture_screenshot_bytes(
                page, screenshot_options, element_selector
            )
            
            # Process and optimize image
            processed_bytes, dimensions, quality_score = await self._process_screenshot(
                screenshot_bytes, quality_level
            )
            
            # Save temporary file
            temp_filename = f"screenshot_{execution_id}_{timestamp.strftime('%Y%m%d_%H%M%S_%f')}.png"
            temp_file_path = self.temp_path / temp_filename
            
            async with aiofiles.open(temp_file_path, 'wb') as f:
                await f.write(processed_bytes)
            
            # Calculate checksum
            checksum = hashlib.sha256(processed_bytes).hexdigest()
            
            # Upload to network storage
            upload_result = await self.network_storage.upload_file(
                str(temp_file_path),
                execution_id,
                "screenshot",
                temp_filename,
                metadata=asdict(metadata)
            )
            
            # Generate thumbnail
            thumbnail_path = await self._generate_thumbnail(temp_file_path)
            
            # Create result
            result = ScreenshotCapture(
                file_path=str(temp_file_path),
                network_path=upload_result.network_path if upload_result.success else None,
                file_size=len(processed_bytes),
                dimensions=dimensions,
                format="PNG",
                quality_score=quality_score,
                metadata=metadata,
                thumbnail_path=thumbnail_path,
                checksum=checksum
            )
            
            # Cleanup temp file after upload
            try:
                temp_file_path.unlink()
            except:
                pass
            
            logger.info("High-resolution screenshot captured",
                       execution_id=execution_id,
                       file_size=len(processed_bytes),
                       dimensions=dimensions,
                       quality_score=quality_score,
                       network_uploaded=upload_result.success)
            
            return result
            
        except Exception as e:
            logger.error("Failed to capture screenshot", error=str(e))
            raise
    
    def _get_screenshot_options(self, quality_level: str, capture_type: str) -> Dict[str, Any]:
        """Get screenshot options based on quality level"""
        base_options = {
            "type": "png",
            "omit_background": False
        }
        
        if quality_level == "ultra":
            base_options.update({
                "quality": 100,
                "scale": "device"
            })
        elif quality_level == "high":
            base_options.update({
                "quality": 90,
                "scale": "device"
            })
        else:  # standard
            base_options.update({
                "quality": 80
            })
        
        if capture_type == "full_page":
            base_options["full_page"] = True
        elif capture_type == "viewport":
            base_options["full_page"] = False
        
        return base_options
    
    async def _capture_screenshot_bytes(
        self, 
        page: Page, 
        options: Dict[str, Any], 
        element_selector: Optional[str] = None
    ) -> bytes:
        """Capture screenshot bytes with options"""
        if element_selector:
            element = await page.wait_for_selector(element_selector, timeout=5000)
            return await element.screenshot(**options)
        else:
            return await page.screenshot(**options)
    
    async def _process_screenshot(
        self, 
        screenshot_bytes: bytes, 
        quality_level: str
    ) -> Tuple[bytes, Tuple[int, int], float]:
        """Process and optimize screenshot"""
        
        # Load image
        image = Image.open(io.BytesIO(screenshot_bytes))
        width, height = image.size
        
        # Apply quality enhancements based on level
        if quality_level == "ultra":
            # Apply sharpening and contrast enhancement
            image = image.filter(ImageFilter.SHARPEN)
            enhancer = ImageEnhance.Contrast(image)
            image = enhancer.enhance(1.1)
        elif quality_level == "high":
            # Light sharpening
            image = image.filter(ImageFilter.SHARPEN)
        
        # Calculate quality score based on image properties
        quality_score = self._calculate_image_quality_score(image)
        
        # Save optimized image
        import io
        output_buffer = io.BytesIO()
        
        save_options = {"format": "PNG", "optimize": True}
        if quality_level == "ultra":
            save_options["compress_level"] = 1  # Minimal compression
        elif quality_level == "high":
            save_options["compress_level"] = 3
        else:
            save_options["compress_level"] = 6
        
        image.save(output_buffer, **save_options)
        processed_bytes = output_buffer.getvalue()
        
        return processed_bytes, (width, height), quality_score
    
    def _calculate_image_quality_score(self, image: Image.Image) -> float:
        """Calculate quality score for image"""
        try:
            # Convert to numpy array for analysis
            img_array = np.array(image)
            
            # Calculate various quality metrics
            sharpness = self._calculate_sharpness(img_array)
            contrast = self._calculate_contrast(img_array)
            brightness = self._calculate_brightness(img_array)
            
            # Combine metrics into overall score
            quality_score = (sharpness * 0.4 + contrast * 0.3 + brightness * 0.3)
            return min(max(quality_score, 0.0), 1.0)
            
        except Exception as e:
            logger.warning("Failed to calculate image quality score", error=str(e))
            return 0.8  # Default score
    
    def _calculate_sharpness(self, img_array: np.ndarray) -> float:
        """Calculate image sharpness using Laplacian variance"""
        try:
            gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY) if len(img_array.shape) == 3 else img_array
            laplacian = cv2.Laplacian(gray, cv2.CV_64F)
            variance = laplacian.var()
            return min(variance / 1000, 1.0)  # Normalize
        except:
            return 0.5
    
    def _calculate_contrast(self, img_array: np.ndarray) -> float:
        """Calculate image contrast"""
        try:
            gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY) if len(img_array.shape) == 3 else img_array
            contrast = gray.std()
            return min(contrast / 128, 1.0)  # Normalize
        except:
            return 0.5
    
    def _calculate_brightness(self, img_array: np.ndarray) -> float:
        """Calculate image brightness distribution"""
        try:
            gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY) if len(img_array.shape) == 3 else img_array
            brightness = gray.mean()
            # Penalize images that are too dark or too bright
            optimal_brightness = 128
            brightness_score = 1.0 - abs(brightness - optimal_brightness) / optimal_brightness
            return max(brightness_score, 0.0)
        except:
            return 0.5
    
    async def _generate_thumbnail(self, image_path: Path) -> Optional[str]:
        """Generate thumbnail for screenshot"""
        try:
            thumbnail_path = image_path.with_suffix('.thumb.jpg')
            
            with Image.open(image_path) as img:
                img.thumbnail((300, 300), Image.Resampling.LANCZOS)
                img.save(thumbnail_path, "JPEG", quality=85, optimize=True)
            
            return str(thumbnail_path)
            
        except Exception as e:
            logger.warning("Failed to generate thumbnail", error=str(e))
            return None
    
    async def _generate_capture_metadata(
        self, 
        page: Page, 
        execution_id: int, 
        step_id: Optional[int], 
        evidence_type: str
    ) -> CaptureMetadata:
        """Generate comprehensive capture metadata"""
        
        # Get page information
        page_url = page.url
        page_title = await page.title()
        viewport_size = page.viewport_size
        
        # Get browser context information
        browser_context = {
            "user_agent": await page.evaluate("navigator.userAgent"),
            "platform": await page.evaluate("navigator.platform"),
            "language": await page.evaluate("navigator.language"),
            "cookie_enabled": await page.evaluate("navigator.cookieEnabled"),
            "online": await page.evaluate("navigator.onLine")
        }
        
        # Get device information
        device_info = {
            "screen_resolution": await page.evaluate("({width: screen.width, height: screen.height})"),
            "color_depth": await page.evaluate("screen.colorDepth"),
            "pixel_ratio": await page.evaluate("window.devicePixelRatio"),
            "timezone": await page.evaluate("Intl.DateTimeFormat().resolvedOptions().timeZone")
        }
        
        return CaptureMetadata(
            timestamp=datetime.utcnow(),
            execution_id=execution_id,
            step_id=step_id,
            page_url=page_url,
            page_title=page_title,
            viewport_size=viewport_size,
            device_info=device_info,
            browser_context=browser_context,
            capture_trigger="enhanced_capture"
        )


class AdvancedVideoRecorder:
    """Advanced video recording with compression and quality options"""
    
    def __init__(self, network_storage: NetworkStorageService):
        self.network_storage = network_storage
        self.active_recordings = {}
        self.temp_path = Path("./temp_videos")
        self.temp_path.mkdir(exist_ok=True)
    
    async def start_recording(
        self,
        context: BrowserContext,
        execution_id: int,
        recording_options: Dict[str, Any] = None
    ) -> str:
        """Start high-quality video recording"""
        
        recording_id = f"video_{execution_id}_{int(time.time() * 1000)}"
        
        options = recording_options or {}
        video_settings = {
            "size": options.get("size", {"width": 1920, "height": 1080}),
            "fps": options.get("fps", 30),
            "quality": options.get("quality", "high"),
            "format": options.get("format", "webm")
        }
        
        # Store recording info
        self.active_recordings[recording_id] = {
            "execution_id": execution_id,
            "context": context,
            "settings": video_settings,
            "start_time": datetime.utcnow(),
            "status": "recording"
        }
        
        logger.info("Advanced video recording started",
                   recording_id=recording_id,
                   execution_id=execution_id,
                   settings=video_settings)
        
        return recording_id
    
    async def stop_recording(self, recording_id: str) -> Optional[VideoCapture]:
        """Stop recording and process video"""
        
        if recording_id not in self.active_recordings:
            return None
        
        recording_info = self.active_recordings[recording_id]
        execution_id = recording_info["execution_id"]
        
        try:
            # Close context to finalize video
            await recording_info["context"].close()
            
            # Get video path from context (Playwright saves video automatically)
            video_files = list(self.temp_path.glob(f"video_{execution_id}_*.webm"))
            
            if not video_files:
                logger.warning("No video file found after recording", recording_id=recording_id)
                return None
            
            video_file = video_files[0]
            
            # Process and optimize video
            processed_video = await self._process_video(video_file, recording_info["settings"])
            
            # Generate metadata
            metadata = CaptureMetadata(
                timestamp=datetime.utcnow(),
                execution_id=execution_id,
                step_id=None,
                page_url="",
                page_title="Video Recording",
                viewport_size=recording_info["settings"]["size"],
                device_info={},
                browser_context={},
                capture_trigger="video_recording"
            )
            
            # Upload to network storage
            upload_result = await self.network_storage.upload_file(
                str(processed_video["path"]),
                execution_id,
                "video",
                processed_video["path"].name,
                metadata=asdict(metadata)
            )
            
            # Generate preview frame
            preview_frame = await self._extract_preview_frame(processed_video["path"])
            
            result = VideoCapture(
                file_path=str(processed_video["path"]),
                network_path=upload_result.network_path if upload_result.success else None,
                file_size=processed_video["file_size"],
                duration_ms=processed_video["duration_ms"],
                fps=processed_video["fps"],
                resolution=processed_video["resolution"],
                codec=processed_video["codec"],
                quality_score=processed_video["quality_score"],
                metadata=metadata,
                preview_frame=preview_frame,
                checksum=processed_video["checksum"]
            )
            
            # Cleanup
            del self.active_recordings[recording_id]
            
            logger.info("Video recording completed",
                       recording_id=recording_id,
                       file_size=processed_video["file_size"],
                       duration_ms=processed_video["duration_ms"])
            
            return result
            
        except Exception as e:
            logger.error("Failed to stop video recording", recording_id=recording_id, error=str(e))
            return None
    
    async def _process_video(self, video_file: Path, settings: Dict[str, Any]) -> Dict[str, Any]:
        """Process and optimize video file"""
        try:
            # Get video information using cv2
            cap = cv2.VideoCapture(str(video_file))
            
            fps = int(cap.get(cv2.CAP_PROP_FPS))
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            duration_ms = int((frame_count / fps) * 1000) if fps > 0 else 0
            
            cap.release()
            
            # Calculate quality score
            quality_score = self._calculate_video_quality_score(fps, (width, height), video_file.stat().st_size)
            
            # Calculate checksum
            checksum = hashlib.sha256(video_file.read_bytes()).hexdigest()
            
            return {
                "path": video_file,
                "file_size": video_file.stat().st_size,
                "duration_ms": duration_ms,
                "fps": fps,
                "resolution": (width, height),
                "codec": "vp8",  # Default for webm
                "quality_score": quality_score,
                "checksum": checksum
            }
            
        except Exception as e:
            logger.error("Failed to process video", error=str(e))
            return {
                "path": video_file,
                "file_size": video_file.stat().st_size,
                "duration_ms": 0,
                "fps": 30,
                "resolution": (1920, 1080),
                "codec": "unknown",
                "quality_score": 0.5,
                "checksum": ""
            }
    
    def _calculate_video_quality_score(self, fps: int, resolution: Tuple[int, int], file_size: int) -> float:
        """Calculate video quality score"""
        # Base score on FPS
        fps_score = min(fps / 30, 1.0)  # Normalize to 30 FPS
        
        # Base score on resolution
        width, height = resolution
        pixel_count = width * height
        resolution_score = min(pixel_count / (1920 * 1080), 1.0)  # Normalize to 1080p
        
        # Base score on bitrate (estimated from file size)
        estimated_bitrate = file_size * 8 / 1000000  # Mbps estimate
        bitrate_score = min(estimated_bitrate / 5.0, 1.0)  # Target 5 Mbps
        
        # Combine scores
        quality_score = (fps_score * 0.3 + resolution_score * 0.4 + bitrate_score * 0.3)
        return min(max(quality_score, 0.0), 1.0)
    
    async def _extract_preview_frame(self, video_file: Path) -> Optional[str]:
        """Extract preview frame from video"""
        try:
            cap = cv2.VideoCapture(str(video_file))
            
            # Get frame from middle of video
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            middle_frame = frame_count // 2
            
            cap.set(cv2.CAP_PROP_POS_FRAMES, middle_frame)
            ret, frame = cap.read()
            
            if ret:
                preview_path = video_file.with_suffix('.preview.jpg')
                cv2.imwrite(str(preview_path), frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
                cap.release()
                return str(preview_path)
            
            cap.release()
            return None
            
        except Exception as e:
            logger.warning("Failed to extract preview frame", error=str(e))
            return None


class AdvancedHARCollector:
    """Advanced HAR collection with performance analysis"""
    
    def __init__(self, network_storage: NetworkStorageService):
        self.network_storage = network_storage
        self.active_collections = {}
        self.temp_path = Path("./temp_har")
        self.temp_path.mkdir(exist_ok=True)
    
    async def start_collection(self, page: Page, execution_id: int) -> str:
        """Start comprehensive HAR collection"""
        
        collection_id = f"har_{execution_id}_{int(time.time() * 1000)}"
        
        # Initialize performance collector
        performance_collector = PerformanceMetricsCollector()
        await performance_collector.start_collection(page)
        
        self.active_collections[collection_id] = {
            "execution_id": execution_id,
            "page": page,
            "start_time": datetime.utcnow(),
            "performance_collector": performance_collector,
            "requests": [],
            "responses": [],
            "status": "collecting"
        }
        
        # Set up HAR collection handlers
        await self._setup_har_handlers(collection_id, page)
        
        logger.info("HAR collection started", collection_id=collection_id, execution_id=execution_id)
        return collection_id
    
    async def _setup_har_handlers(self, collection_id: str, page: Page):
        """Set up handlers for HAR data collection"""
        
        collection = self.active_collections[collection_id]
        
        def handle_request(request: Request):
            collection["requests"].append({
                "timestamp": datetime.utcnow().isoformat(),
                "url": request.url,
                "method": request.method,
                "headers": dict(request.headers),
                "post_data": request.post_data,
                "resource_type": request.resource_type
            })
        
        def handle_response(response: Response):
            collection["responses"].append({
                "timestamp": datetime.utcnow().isoformat(),
                "url": response.url,
                "status": response.status,
                "status_text": response.status_text,
                "headers": dict(response.headers),
                "request": {
                    "url": response.request.url,
                    "method": response.request.method
                }
            })
        
        page.on("request", handle_request)
        page.on("response", handle_response)
    
    async def stop_collection(self, collection_id: str) -> Optional[HARCapture]:
        """Stop HAR collection and generate analysis"""
        
        if collection_id not in self.active_collections:
            return None
        
        collection = self.active_collections[collection_id]
        execution_id = collection["execution_id"]
        
        try:
            # Get performance summary
            performance_summary = collection["performance_collector"].get_summary()
            
            # Generate HAR data
            har_data = await self._generate_har_data(collection, performance_summary)
            
            # Save HAR file
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            har_filename = f"network_traffic_{execution_id}_{timestamp}.har"
            har_file_path = self.temp_path / har_filename
            
            async with aiofiles.open(har_file_path, 'w') as f:
                await f.write(json.dumps(har_data, indent=2))
            
            # Calculate analysis metrics
            analysis_summary = await self._analyze_har_data(har_data)
            
            # Calculate checksum
            checksum = hashlib.sha256(json.dumps(har_data).encode()).hexdigest()
            
            # Generate metadata
            metadata = CaptureMetadata(
                timestamp=datetime.utcnow(),
                execution_id=execution_id,
                step_id=None,
                page_url=collection["page"].url,
                page_title=await collection["page"].title(),
                viewport_size=collection["page"].viewport_size,
                device_info={},
                browser_context={},
                capture_trigger="har_collection",
                performance_metrics=performance_summary
            )
            
            # Upload to network storage
            upload_result = await self.network_storage.upload_file(
                str(har_file_path),
                execution_id,
                "har_file",
                har_filename,
                metadata=asdict(metadata)
            )
            
            result = HARCapture(
                file_path=str(har_file_path),
                network_path=upload_result.network_path if upload_result.success else None,
                file_size=har_file_path.stat().st_size,
                request_count=len(collection["requests"]),
                response_count=len(collection["responses"]),
                total_duration_ms=int((datetime.utcnow() - collection["start_time"]).total_seconds() * 1000),
                performance_score=analysis_summary["performance_score"],
                metadata=metadata,
                analysis_summary=analysis_summary,
                checksum=checksum
            )
            
            # Cleanup
            del self.active_collections[collection_id]
            
            logger.info("HAR collection completed",
                       collection_id=collection_id,
                       request_count=len(collection["requests"]),
                       response_count=len(collection["responses"]))
            
            return result
            
        except Exception as e:
            logger.error("Failed to stop HAR collection", collection_id=collection_id, error=str(e))
            return None
    
    async def _generate_har_data(self, collection: Dict, performance_summary: Dict) -> Dict[str, Any]:
        """Generate HAR format data"""
        
        har_entries = []
        
        # Match requests with responses
        for request in collection["requests"]:
            matching_responses = [r for r in collection["responses"] if r["url"] == request["url"]]
            response = matching_responses[0] if matching_responses else None
            
            entry = {
                "startedDateTime": request["timestamp"],
                "time": 0,  # Would calculate actual timing in production
                "request": {
                    "method": request["method"],
                    "url": request["url"],
                    "httpVersion": "HTTP/1.1",
                    "headers": [{"name": k, "value": v} for k, v in request["headers"].items()],
                    "queryString": [],
                    "postData": {
                        "mimeType": "application/x-www-form-urlencoded",
                        "text": request["post_data"] or ""
                    } if request["post_data"] else {},
                    "headersSize": -1,
                    "bodySize": len(request["post_data"] or "")
                },
                "response": {
                    "status": response["status"] if response else 0,
                    "statusText": response["status_text"] if response else "",
                    "httpVersion": "HTTP/1.1",
                    "headers": [{"name": k, "value": v} for k, v in (response["headers"] if response else {}).items()],
                    "content": {
                        "size": 0,
                        "mimeType": response["headers"].get("content-type", "") if response else ""
                    },
                    "redirectURL": "",
                    "headersSize": -1,
                    "bodySize": 0
                } if response else {},
                "cache": {},
                "timings": {
                    "send": 0,
                    "wait": 0,
                    "receive": 0
                }
            }
            
            har_entries.append(entry)
        
        return {
            "log": {
                "version": "1.2",
                "creator": {
                    "name": "WinTestLab v7 Enhanced Evidence Collector",
                    "version": "7.0.0"
                },
                "entries": har_entries,
                "pages": [{
                    "startedDateTime": collection["start_time"].isoformat(),
                    "id": f"page_{collection['execution_id']}",
                    "title": "Test Execution Page",
                    "pageTimings": {
                        "onContentLoad": -1,
                        "onLoad": -1
                    }
                }],
                "comment": f"Generated by WinTestLab v7 for execution {collection['execution_id']}",
                "performanceMetrics": performance_summary
            }
        }
    
    async def _analyze_har_data(self, har_data: Dict) -> Dict[str, Any]:
        """Analyze HAR data for performance insights"""
        
        entries = har_data["log"]["entries"]
        
        # Calculate metrics
        total_requests = len(entries)
        failed_requests = len([e for e in entries if e["response"].get("status", 0) >= 400])
        
        # Content type analysis
        content_types = {}
        for entry in entries:
            content_type = entry["response"].get("content", {}).get("mimeType", "unknown")
            content_types[content_type] = content_types.get(content_type, 0) + 1
        
        # Status code analysis
        status_codes = {}
        for entry in entries:
            status = entry["response"].get("status", 0)
            status_codes[str(status)] = status_codes.get(str(status), 0) + 1
        
        # Calculate performance score
        error_rate = (failed_requests / total_requests) if total_requests > 0 else 0
        performance_score = max(0.0, 1.0 - error_rate)
        
        return {
            "total_requests": total_requests,
            "failed_requests": failed_requests,
            "error_rate": error_rate,
            "performance_score": performance_score,
            "content_types": content_types,
            "status_codes": status_codes,
            "insights": {
                "has_errors": failed_requests > 0,
                "error_threshold_exceeded": error_rate > 0.05,
                "request_volume": "high" if total_requests > 50 else "normal",
                "primary_content_type": max(content_types.items(), key=lambda x: x[1])[0] if content_types else "unknown"
            }
        }


class EnhancedEvidenceService:
    """Main enhanced evidence service with network storage integration"""
    
    def __init__(self):
        self.network_storage = None
        self.screenshot_capture = None
        self.video_recorder = None
        self.har_collector = None
        self.temp_path = Path("./temp_evidence")
        self.temp_path.mkdir(exist_ok=True)
        
        logger.info("EnhancedEvidenceService initialized")
    
    async def initialize(self):
        """Initialize service with dependencies"""
        self.network_storage = await get_network_storage_service()
        self.screenshot_capture = AdvancedScreenshotCapture(self.network_storage)
        self.video_recorder = AdvancedVideoRecorder(self.network_storage)
        self.har_collector = AdvancedHARCollector(self.network_storage)
        
        # Start network health monitoring
        await self.network_storage.start_health_monitoring()
        
        logger.info("EnhancedEvidenceService fully initialized with network storage")
    
    async def capture_enhanced_screenshot(
        self,
        page: Page,
        execution_id: int,
        step_id: Optional[int] = None,
        quality_level: str = "high",
        capture_type: str = "full_page",
        element_selector: Optional[str] = None,
        description: Optional[str] = None
    ) -> Optional[ScreenshotCapture]:
        """Capture enhanced screenshot with network storage"""
        
        if not self.screenshot_capture:
            await self.initialize()
        
        try:
            result = await self.screenshot_capture.capture_high_resolution_screenshot(
                page, execution_id, step_id, capture_type, quality_level, element_selector, description
            )
            
            # Store evidence record in database
            await self._store_evidence_record(result, "screenshot")
            
            return result
            
        except Exception as e:
            logger.error("Failed to capture enhanced screenshot", error=str(e))
            return None
    
    async def start_enhanced_video_recording(
        self,
        context: BrowserContext,
        execution_id: int,
        recording_options: Dict[str, Any] = None
    ) -> Optional[str]:
        """Start enhanced video recording"""
        
        if not self.video_recorder:
            await self.initialize()
        
        try:
            recording_id = await self.video_recorder.start_recording(
                context, execution_id, recording_options
            )
            return recording_id
            
        except Exception as e:
            logger.error("Failed to start enhanced video recording", error=str(e))
            return None
    
    async def stop_enhanced_video_recording(self, recording_id: str) -> Optional[VideoCapture]:
        """Stop enhanced video recording"""
        
        if not self.video_recorder:
            return None
        
        try:
            result = await self.video_recorder.stop_recording(recording_id)
            
            if result:
                # Store evidence record in database
                await self._store_evidence_record(result, "video")
            
            return result
            
        except Exception as e:
            logger.error("Failed to stop enhanced video recording", error=str(e))
            return None
    
    async def start_enhanced_har_collection(
        self,
        page: Page,
        execution_id: int
    ) -> Optional[str]:
        """Start enhanced HAR collection"""
        
        if not self.har_collector:
            await self.initialize()
        
        try:
            collection_id = await self.har_collector.start_collection(page, execution_id)
            return collection_id
            
        except Exception as e:
            logger.error("Failed to start enhanced HAR collection", error=str(e))
            return None
    
    async def stop_enhanced_har_collection(self, collection_id: str) -> Optional[HARCapture]:
        """Stop enhanced HAR collection"""
        
        if not self.har_collector:
            return None
        
        try:
            result = await self.har_collector.stop_collection(collection_id)
            
            if result:
                # Store evidence record in database
                await self._store_evidence_record(result, "har_file")
            
            return result
            
        except Exception as e:
            logger.error("Failed to stop enhanced HAR collection", error=str(e))
            return None
    
    async def collect_enhanced_console_log(
        self,
        execution_id: int,
        step_id: Optional[int] = None,
        log_entries: List[Dict[str, Any]] = None,
        analysis_enabled: bool = True
    ) -> Optional[LogCapture]:
        """Collect and analyze console logs"""
        
        try:
            timestamp = datetime.utcnow()
            filename = f"console_log_{execution_id}_{timestamp.strftime('%Y%m%d_%H%M%S_%f')}.json"
            temp_file_path = self.temp_path / filename
            
            # Analyze log entries
            analysis_result = self._analyze_console_logs(log_entries) if analysis_enabled else {}
            
            # Create comprehensive log data
            log_data = {
                "timestamp": timestamp.isoformat(),
                "execution_id": execution_id,
                "step_id": step_id,
                "log_entries": log_entries or [],
                "analysis": analysis_result,
                "metadata": {
                    "collector": "EnhancedEvidenceService",
                    "version": "7.0.0",
                    "analysis_enabled": analysis_enabled
                }
            }
            
            # Save log file
            async with aiofiles.open(temp_file_path, 'w') as f:
                await f.write(json.dumps(log_data, indent=2))
            
            # Calculate checksum
            checksum = hashlib.sha256(json.dumps(log_data).encode()).hexdigest()
            
            # Upload to network storage
            upload_result = await self.network_storage.upload_file(
                str(temp_file_path),
                execution_id,
                "console_log",
                filename,
                metadata=log_data["metadata"]
            )
            
            result = LogCapture(
                file_path=str(temp_file_path),
                network_path=upload_result.network_path if upload_result.success else None,
                file_size=temp_file_path.stat().st_size,
                log_level=analysis_result.get("primary_level", "info"),
                entry_count=len(log_entries or []),
                error_count=analysis_result.get("error_count", 0),
                warning_count=analysis_result.get("warning_count", 0),
                severity_score=analysis_result.get("severity_score", 0.0),
                metadata=CaptureMetadata(
                    timestamp=timestamp,
                    execution_id=execution_id,
                    step_id=step_id,
                    page_url="",
                    page_title="Console Log",
                    viewport_size={},
                    device_info={},
                    browser_context={},
                    capture_trigger="console_log_collection"
                ),
                summary=analysis_result,
                checksum=checksum
            )
            
            # Store evidence record
            await self._store_evidence_record(result, "console_log")
            
            # Cleanup temp file
            try:
                temp_file_path.unlink()
            except:
                pass
            
            return result
            
        except Exception as e:
            logger.error("Failed to collect enhanced console log", error=str(e))
            return None
    
    def _analyze_console_logs(self, log_entries: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze console log entries for insights"""
        
        if not log_entries:
            return {}
        
        # Count by log level
        level_counts = {}
        for entry in log_entries:
            level = entry.get("type", "info")
            level_counts[level] = level_counts.get(level, 0) + 1
        
        error_count = level_counts.get("error", 0)
        warning_count = level_counts.get("warning", 0)
        info_count = level_counts.get("info", 0)
        
        # Calculate severity score
        total_entries = len(log_entries)
        severity_score = (error_count * 1.0 + warning_count * 0.5) / total_entries if total_entries > 0 else 0.0
        
        # Extract error patterns
        error_patterns = {}
        for entry in log_entries:
            if entry.get("type") == "error":
                message = entry.get("text", "")
                # Simple pattern extraction (would be more sophisticated in production)
                if "TypeError" in message:
                    error_patterns["TypeError"] = error_patterns.get("TypeError", 0) + 1
                elif "ReferenceError" in message:
                    error_patterns["ReferenceError"] = error_patterns.get("ReferenceError", 0) + 1
                elif "SyntaxError" in message:
                    error_patterns["SyntaxError"] = error_patterns.get("SyntaxError", 0) + 1
                else:
                    error_patterns["Other"] = error_patterns.get("Other", 0) + 1
        
        return {
            "total_entries": total_entries,
            "error_count": error_count,
            "warning_count": warning_count,
            "info_count": info_count,
            "severity_score": severity_score,
            "primary_level": max(level_counts.items(), key=lambda x: x[1])[0] if level_counts else "info",
            "error_patterns": error_patterns,
            "level_distribution": level_counts,
            "insights": {
                "has_critical_errors": error_count > 0,
                "error_prone": severity_score > 0.3,
                "mostly_errors": error_count > (warning_count + info_count),
                "verbose_logging": total_entries > 100
            }
        }
    
    async def _store_evidence_record(self, capture_result: Union[ScreenshotCapture, VideoCapture, HARCapture, LogCapture], evidence_type: str):
        """Store evidence record in database"""
        
        try:
            async with get_db_session() as db:
                
                # Insert evidence storage record
                insert_query = """
                INSERT INTO evidence_storage (
                    test_execution_id, evidence_type, local_path, network_path,
                    relative_path, original_filename, file_size, file_extension,
                    mime_type, hash_checksum, status, captured_at,
                    metadata_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """
                
                # Extract common fields
                execution_id = capture_result.metadata.execution_id
                file_path = capture_result.file_path
                network_path = capture_result.network_path
                file_size = capture_result.file_size
                checksum = capture_result.checksum
                
                # Get file extension and MIME type
                file_ext = Path(file_path).suffix
                mime_type = self._get_mime_type(evidence_type, file_ext)
                
                # Prepare metadata
                metadata_json = json.dumps(asdict(capture_result.metadata))
                
                await db.execute(insert_query, (
                    execution_id,
                    evidence_type,
                    file_path,
                    network_path,
                    "",  # relative_path
                    Path(file_path).name,
                    file_size,
                    file_ext,
                    mime_type,
                    checksum,
                    "stored" if network_path else "local_only",
                    capture_result.metadata.timestamp,
                    metadata_json,
                    datetime.utcnow()
                ))
                
                await db.commit()
                
                logger.info("Evidence record stored in database",
                           execution_id=execution_id,
                           evidence_type=evidence_type,
                           file_size=file_size)
                
        except Exception as e:
            logger.error("Failed to store evidence record", error=str(e))
    
    def _get_mime_type(self, evidence_type: str, file_ext: str) -> str:
        """Get MIME type for evidence type"""
        
        mime_types = {
            "screenshot": "image/png",
            "video": "video/webm",
            "har_file": "application/json",
            "console_log": "application/json",
            "log_file": "text/plain"
        }
        
        return mime_types.get(evidence_type, "application/octet-stream")
    
    async def get_network_storage_status(self) -> Dict[str, Any]:
        """Get network storage status information"""
        
        if not self.network_storage:
            return {"status": "not_initialized"}
        
        return await self.network_storage.get_storage_info()
    
    async def cleanup(self):
        """Cleanup service resources"""
        
        try:
            if self.network_storage:
                await self.network_storage.stop_health_monitoring()
            
            # Cleanup temp directories
            import shutil
            if self.temp_path.exists():
                shutil.rmtree(self.temp_path, ignore_errors=True)
            
            logger.info("EnhancedEvidenceService cleanup completed")
            
        except Exception as e:
            logger.error("Error during service cleanup", error=str(e))


# Global instance
enhanced_evidence_service = EnhancedEvidenceService()

async def get_enhanced_evidence_service() -> EnhancedEvidenceService:
    """Dependency to get enhanced evidence service"""
    return enhanced_evidence_service