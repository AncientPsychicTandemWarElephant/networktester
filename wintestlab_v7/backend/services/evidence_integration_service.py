"""
WinTestLab v7 - Evidence Integration Service
Integrates enhanced evidence collection with Day 5 browser automation and existing systems.
Updates browser automation to use network shared folder storage and enhanced evidence capabilities.
"""

import asyncio
import json
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
import structlog

from playwright.async_api import Page, BrowserContext

from .enhanced_evidence_service import EnhancedEvidenceService, get_enhanced_evidence_service
from .evidence_analysis_service import EvidenceAnalysisService, get_evidence_analysis_service, AnalysisType
from .network_storage_service import NetworkStorageService, get_network_storage_service
from ..models.browser_models import EvidenceType

logger = structlog.get_logger(__name__)


class EvidenceIntegrationService:
    """Integrates enhanced evidence collection with existing browser automation"""
    
    def __init__(self):
        self.enhanced_evidence_service: Optional[EnhancedEvidenceService] = None
        self.analysis_service: Optional[EvidenceAnalysisService] = None
        self.network_storage: Optional[NetworkStorageService] = None
        self.active_sessions = {}  # Track active recording sessions
        
        logger.info("EvidenceIntegrationService initialized")
    
    async def initialize(self):
        """Initialize with service dependencies"""
        self.enhanced_evidence_service = await get_enhanced_evidence_service()
        self.analysis_service = await get_evidence_analysis_service()
        self.network_storage = await get_network_storage_service()
        
        await self.enhanced_evidence_service.initialize()
        
        logger.info("EvidenceIntegrationService fully initialized")
    
    async def start_execution_evidence_collection(
        self,
        execution_id: int,
        context: BrowserContext,
        page: Page,
        collection_options: Dict[str, Any] = None
    ) -> Dict[str, str]:
        """Start comprehensive evidence collection for test execution"""
        
        if not self.enhanced_evidence_service:
            await self.initialize()
        
        options = collection_options or {}
        
        collection_sessions = {}
        
        try:
            # Start video recording if enabled
            if options.get("record_video", True):
                video_options = {
                    "size": options.get("video_size", {"width": 1920, "height": 1080}),
                    "fps": options.get("video_fps", 30),
                    "quality": options.get("video_quality", "high")
                }
                
                recording_id = await self.enhanced_evidence_service.start_enhanced_video_recording(
                    context, execution_id, video_options
                )
                
                if recording_id:
                    collection_sessions["video_recording"] = recording_id
            
            # Start HAR collection if enabled
            if options.get("collect_har", True):
                collection_id = await self.enhanced_evidence_service.start_enhanced_har_collection(
                    page, execution_id
                )
                
                if collection_id:
                    collection_sessions["har_collection"] = collection_id
            
            # Store session info
            self.active_sessions[execution_id] = {
                "collection_sessions": collection_sessions,
                "context": context,
                "page": page,
                "options": options,
                "console_logs": [],
                "start_time": datetime.utcnow()
            }
            
            # Set up console log collection
            await self._setup_console_log_collection(page, execution_id)
            
            logger.info("Evidence collection started for execution",
                       execution_id=execution_id,
                       sessions=list(collection_sessions.keys()))
            
            return collection_sessions
            
        except Exception as e:
            logger.error("Failed to start evidence collection", 
                        execution_id=execution_id, 
                        error=str(e))
            return {}
    
    async def capture_step_evidence(
        self,
        execution_id: int,
        step_id: int,
        step_name: str,
        page: Page,
        capture_options: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Capture evidence for specific test step"""
        
        if not self.enhanced_evidence_service:
            await self.initialize()
        
        options = capture_options or {}
        evidence_captured = {}
        
        try:
            # Capture screenshot with enhanced quality
            screenshot_options = {
                "quality_level": options.get("screenshot_quality", "high"),
                "capture_type": options.get("screenshot_type", "full_page"),
                "description": f"Step {step_id}: {step_name}"
            }
            
            screenshot_result = await self.enhanced_evidence_service.capture_enhanced_screenshot(
                page, execution_id, step_id, **screenshot_options
            )
            
            if screenshot_result:
                evidence_captured["screenshot"] = {
                    "file_path": screenshot_result.file_path,
                    "network_path": screenshot_result.network_path,
                    "quality_score": screenshot_result.quality_score,
                    "file_size": screenshot_result.file_size,
                    "dimensions": screenshot_result.dimensions
                }
            
            # Capture page performance metrics if enabled
            if options.get("capture_performance", False):
                performance_data = await self._capture_step_performance_metrics(page, step_id)
                evidence_captured["performance"] = performance_data
            
            logger.info("Step evidence captured",
                       execution_id=execution_id,
                       step_id=step_id,
                       evidence_types=list(evidence_captured.keys()))
            
            return evidence_captured
            
        except Exception as e:
            logger.error("Failed to capture step evidence",
                        execution_id=execution_id,
                        step_id=step_id,
                        error=str(e))
            return {}
    
    async def finish_execution_evidence_collection(
        self,
        execution_id: int,
        analysis_options: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Finish evidence collection and trigger analysis"""
        
        if execution_id not in self.active_sessions:
            logger.warning("No active session found for execution", execution_id=execution_id)
            return {}
        
        session_info = self.active_sessions[execution_id]
        collection_sessions = session_info["collection_sessions"]
        evidence_results = {}
        
        try:
            # Stop video recording
            if "video_recording" in collection_sessions:
                video_result = await self.enhanced_evidence_service.stop_enhanced_video_recording(
                    collection_sessions["video_recording"]
                )
                
                if video_result:
                    evidence_results["video"] = {
                        "file_path": video_result.file_path,
                        "network_path": video_result.network_path,
                        "duration_ms": video_result.duration_ms,
                        "file_size": video_result.file_size,
                        "quality_score": video_result.quality_score
                    }
            
            # Stop HAR collection
            if "har_collection" in collection_sessions:
                har_result = await self.enhanced_evidence_service.stop_enhanced_har_collection(
                    collection_sessions["har_collection"]
                )
                
                if har_result:
                    evidence_results["har"] = {
                        "file_path": har_result.file_path,
                        "network_path": har_result.network_path,
                        "request_count": har_result.request_count,
                        "performance_score": har_result.performance_score,
                        "file_size": har_result.file_size
                    }
            
            # Collect and save console logs
            if session_info["console_logs"]:
                console_result = await self.enhanced_evidence_service.collect_enhanced_console_log(
                    execution_id,
                    log_entries=session_info["console_logs"],
                    analysis_enabled=True
                )
                
                if console_result:
                    evidence_results["console_logs"] = {
                        "file_path": console_result.file_path,
                        "network_path": console_result.network_path,
                        "entry_count": console_result.entry_count,
                        "error_count": console_result.error_count,
                        "severity_score": console_result.severity_score
                    }
            
            # Trigger automated analysis if enabled
            analysis_options = analysis_options or {}
            if analysis_options.get("auto_analyze", True):
                await self._trigger_automated_analysis(execution_id, evidence_results, analysis_options)
            
            # Cleanup session
            del self.active_sessions[execution_id]
            
            logger.info("Evidence collection completed for execution",
                       execution_id=execution_id,
                       evidence_count=len(evidence_results))
            
            return evidence_results
            
        except Exception as e:
            logger.error("Failed to finish evidence collection",
                        execution_id=execution_id,
                        error=str(e))
            return evidence_results
    
    async def handle_test_failure_evidence(
        self,
        execution_id: int,
        step_id: Optional[int],
        page: Page,
        error_info: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Capture comprehensive evidence when test fails"""
        
        if not self.enhanced_evidence_service:
            await self.initialize()
        
        failure_evidence = {}
        
        try:
            # Capture failure screenshot with high quality
            screenshot_result = await self.enhanced_evidence_service.capture_enhanced_screenshot(
                page, execution_id, step_id,
                quality_level="ultra",
                capture_type="full_page",
                description=f"Test failure screenshot: {error_info.get('error_message', 'Unknown error')}"
            )
            
            if screenshot_result:
                failure_evidence["failure_screenshot"] = {
                    "file_path": screenshot_result.file_path,
                    "network_path": screenshot_result.network_path,
                    "quality_score": screenshot_result.quality_score
                }
            
            # Capture page state information
            try:
                page_state = await self._capture_page_state_info(page)
                failure_evidence["page_state"] = page_state
            except Exception as e:
                logger.warning("Failed to capture page state", error=str(e))
            
            # Collect recent console logs if available
            if execution_id in self.active_sessions:
                recent_logs = self.active_sessions[execution_id]["console_logs"][-20:]  # Last 20 entries
                
                if recent_logs:
                    console_result = await self.enhanced_evidence_service.collect_enhanced_console_log(
                        execution_id, step_id,
                        log_entries=recent_logs,
                        analysis_enabled=True
                    )
                    
                    if console_result:
                        failure_evidence["failure_console_logs"] = {
                            "file_path": console_result.file_path,
                            "network_path": console_result.network_path,
                            "error_count": console_result.error_count
                        }
            
            logger.info("Failure evidence captured",
                       execution_id=execution_id,
                       step_id=step_id,
                       evidence_types=list(failure_evidence.keys()))
            
            return failure_evidence
            
        except Exception as e:
            logger.error("Failed to capture failure evidence",
                        execution_id=execution_id,
                        step_id=step_id,
                        error=str(e))
            return {}
    
    async def get_network_storage_status(self) -> Dict[str, Any]:
        """Get current network storage status for monitoring"""
        
        if not self.network_storage:
            await self.initialize()
        
        return await self.network_storage.get_storage_info()
    
    async def sync_evidence_to_network_storage(self, evidence_ids: List[int]) -> Dict[str, Any]:
        """Manually sync evidence to network storage"""
        
        if not self.network_storage:
            await self.initialize()
        
        sync_results = {
            "successful": [],
            "failed": [],
            "errors": []
        }
        
        # This would implement manual sync logic for evidence that failed initial upload
        # For now, return a placeholder response
        
        logger.info("Evidence sync to network storage requested", evidence_ids=evidence_ids)
        
        return sync_results
    
    async def _setup_console_log_collection(self, page: Page, execution_id: int):
        """Setup console log collection for the page"""
        
        def handle_console_message(message):
            if execution_id in self.active_sessions:
                log_entry = {
                    "timestamp": datetime.utcnow().isoformat(),
                    "type": message.type,
                    "text": message.text,
                    "location": message.location if hasattr(message, 'location') else {}
                }
                
                self.active_sessions[execution_id]["console_logs"].append(log_entry)
                
                # Keep only last 1000 logs to prevent memory issues
                if len(self.active_sessions[execution_id]["console_logs"]) > 1000:
                    self.active_sessions[execution_id]["console_logs"] = \
                        self.active_sessions[execution_id]["console_logs"][-900:]
        
        def handle_page_error(error):
            if execution_id in self.active_sessions:
                error_entry = {
                    "timestamp": datetime.utcnow().isoformat(),
                    "type": "error",
                    "text": str(error),
                    "location": {"url": page.url}
                }
                
                self.active_sessions[execution_id]["console_logs"].append(error_entry)
        
        page.on("console", handle_console_message)
        page.on("pageerror", handle_page_error)
    
    async def _capture_step_performance_metrics(self, page: Page, step_id: int) -> Dict[str, Any]:
        """Capture performance metrics for a specific step"""
        
        try:
            # Get performance timing data
            timing_data = await page.evaluate("""
                () => {
                    const timing = performance.timing;
                    const navigation = performance.getEntriesByType('navigation')[0];
                    
                    return {
                        load_time: timing.loadEventEnd - timing.navigationStart,
                        dom_ready: timing.domContentLoadedEventEnd - timing.navigationStart,
                        first_paint: navigation ? navigation.responseEnd - navigation.fetchStart : null,
                        resources: performance.getEntriesByType('resource').length,
                        memory: performance.memory ? {
                            used: performance.memory.usedJSHeapSize,
                            total: performance.memory.totalJSHeapSize,
                            limit: performance.memory.jsHeapSizeLimit
                        } : null
                    };
                }
            """)
            
            return {
                "step_id": step_id,
                "timestamp": datetime.utcnow().isoformat(),
                "metrics": timing_data
            }
            
        except Exception as e:
            logger.warning("Failed to capture performance metrics", step_id=step_id, error=str(e))
            return {}
    
    async def _capture_page_state_info(self, page: Page) -> Dict[str, Any]:
        """Capture current page state information"""
        
        try:
            page_info = await page.evaluate("""
                () => {
                    return {
                        url: location.href,
                        title: document.title,
                        ready_state: document.readyState,
                        visible_text_length: document.body ? document.body.innerText.length : 0,
                        element_count: document.querySelectorAll('*').length,
                        form_count: document.forms.length,
                        image_count: document.images.length,
                        link_count: document.links.length,
                        viewport: {
                            width: window.innerWidth,
                            height: window.innerHeight
                        },
                        scroll_position: {
                            x: window.scrollX,
                            y: window.scrollY
                        }
                    };
                }
            """)
            
            return page_info
            
        except Exception as e:
            logger.warning("Failed to capture page state", error=str(e))
            return {}
    
    async def _trigger_automated_analysis(
        self,
        execution_id: int,
        evidence_results: Dict[str, Any],
        analysis_options: Dict[str, Any]
    ):
        """Trigger automated analysis for collected evidence"""
        
        if not self.analysis_service:
            return
        
        analysis_tasks = []
        
        try:
            # Schedule performance analysis if HAR data available
            if "har" in evidence_results and analysis_options.get("analyze_performance", True):
                # This would get the evidence ID from database
                # For now, we'll create a placeholder task
                logger.info("Performance analysis scheduled", execution_id=execution_id)
            
            # Schedule log analysis if console logs available
            if "console_logs" in evidence_results and analysis_options.get("analyze_logs", True):
                logger.info("Log analysis scheduled", execution_id=execution_id)
            
            # Schedule visual analysis if screenshots available (would need baseline)
            if "screenshot" in evidence_results and analysis_options.get("analyze_visual", False):
                baseline_id = analysis_options.get("baseline_evidence_id")
                if baseline_id:
                    logger.info("Visual regression analysis scheduled", execution_id=execution_id)
            
            if analysis_tasks:
                logger.info("Automated analysis tasks scheduled", 
                           execution_id=execution_id,
                           task_count=len(analysis_tasks))
        
        except Exception as e:
            logger.error("Failed to trigger automated analysis", 
                        execution_id=execution_id, 
                        error=str(e))


# Global instance
evidence_integration_service = EvidenceIntegrationService()

async def get_evidence_integration_service() -> EvidenceIntegrationService:
    """Dependency to get evidence integration service"""
    return evidence_integration_service