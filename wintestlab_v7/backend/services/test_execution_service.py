"""
WinTestLab v7 - Test Execution Service
Orchestrates browser-based test execution with step tracking and real-time updates
"""

import asyncio
import json
import uuid
import traceback
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass
from enum import Enum
import structlog

from playwright.async_api import Page, BrowserContext, Error as PlaywrightError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, insert
from pydantic import ValidationError

from ..models.browser_models import (
    ExecutionStatus, StepStatus, StepType, TargetType,
    TestExecutionSessionCreate, TestExecutionSessionUpdate, TestExecutionSessionResponse,
    TestExecutionStepCreate, TestExecutionStepUpdate, TestExecutionStepResponse,
    BrowserActionRequest, BrowserActionResponse, TestExecutionProgress,
    WebSocketMessage, ExecutionStatusUpdate, StepExecutionUpdate
)
from ..services.browser_pool_service import BrowserPoolService, BrowserInstance
from ..services.evidence_service import EvidenceService
from ..core.database import get_db_session
from ..core.config import settings


logger = structlog.get_logger(__name__)


@dataclass
class TestStep:
    """Represents a test step definition"""
    step_number: int
    step_type: StepType
    step_name: str
    step_description: Optional[str] = None
    target_selector: Optional[str] = None
    target_type: Optional[TargetType] = None
    action_data: Optional[Dict[str, Any]] = None
    expected_result: Optional[str] = None
    wait_timeout_ms: int = 5000
    retry_on_failure: bool = True
    max_retries: int = 3
    screenshot_on_failure: bool = True
    metadata: Optional[Dict[str, Any]] = None


class ExecutionContext:
    """Execution context for a test session"""
    
    def __init__(
        self,
        execution_id: int,
        session_id: str,
        browser_instance: BrowserInstance,
        pool_id: int,
        test_config: Dict[str, Any],
        evidence_service: EvidenceService
    ):
        self.execution_id = execution_id
        self.session_id = session_id
        self.browser_instance = browser_instance
        self.pool_id = pool_id
        self.test_config = test_config
        self.evidence_service = evidence_service
        
        self.page: Optional[Page] = None
        self.context: Optional[BrowserContext] = None
        self.current_step: Optional[int] = None
        self.step_results: Dict[int, Dict[str, Any]] = {}
        self.execution_data: Dict[str, Any] = {}
        self.start_time = datetime.utcnow()
        self.last_activity = datetime.utcnow()
        
        # WebSocket callback for real-time updates
        self.status_callback: Optional[Callable] = None
        
    async def initialize_browser_context(self):
        """Initialize browser context and page"""
        try:
            # Create context with configuration
            context_options = self.test_config.get('context_options', {})
            self.context = await self.browser_instance.create_context(context_options)
            
            # Create page
            self.page = await self.browser_instance.create_page()
            
            # Configure page settings
            await self._configure_page()
            
            logger.info("Browser context initialized", execution_id=self.execution_id)
            
        except Exception as e:
            logger.error("Failed to initialize browser context", error=str(e), execution_id=self.execution_id)
            raise
    
    async def _configure_page(self):
        """Configure page settings"""
        if not self.page:
            return
        
        try:
            # Set viewport if specified
            viewport = self.test_config.get('viewport')
            if viewport:
                await self.page.set_viewport_size(**viewport)
            
            # Set default timeout
            timeout_ms = self.test_config.get('timeout_ms', 30000)
            self.page.set_default_timeout(timeout_ms)
            
            # Set up event listeners for evidence collection
            await self._setup_event_listeners()
            
        except Exception as e:
            logger.warning("Error configuring page", error=str(e), execution_id=self.execution_id)
    
    async def _setup_event_listeners(self):
        """Set up page event listeners for evidence collection"""
        if not self.page:
            return
        
        try:
            # Listen for console messages
            self.page.on("console", lambda msg: asyncio.create_task(self._handle_console_message(msg)))
            
            # Listen for page errors
            self.page.on("pageerror", lambda error: asyncio.create_task(self._handle_page_error(error)))
            
            # Listen for request failures
            self.page.on("requestfailed", lambda request: asyncio.create_task(self._handle_request_failed(request)))
            
        except Exception as e:
            logger.warning("Error setting up event listeners", error=str(e), execution_id=self.execution_id)
    
    async def _handle_console_message(self, msg):
        """Handle console messages for evidence collection"""
        try:
            if msg.type in ['error', 'warning']:
                await self.evidence_service.collect_console_log(
                    execution_id=self.execution_id,
                    step_id=self.current_step,
                    message=msg.text,
                    log_type=msg.type,
                    url=self.page.url if self.page else None
                )
        except Exception as e:
            logger.warning("Error handling console message", error=str(e))
    
    async def _handle_page_error(self, error):
        """Handle page errors for evidence collection"""
        try:
            await self.evidence_service.collect_error_log(
                execution_id=self.execution_id,
                step_id=self.current_step,
                error_message=str(error),
                error_type="page_error",
                url=self.page.url if self.page else None
            )
        except Exception as e:
            logger.warning("Error handling page error", error=str(e))
    
    async def _handle_request_failed(self, request):
        """Handle failed requests for evidence collection"""
        try:
            await self.evidence_service.collect_network_log(
                execution_id=self.execution_id,
                step_id=self.current_step,
                request_url=request.url,
                status_code=None,
                error_text=request.failure,
                method=request.method
            )
        except Exception as e:
            logger.warning("Error handling request failure", error=str(e))
    
    async def cleanup(self):
        """Clean up execution context"""
        try:
            if self.context:
                await self.context.close()
            self.page = None
            self.context = None
            
        except Exception as e:
            logger.warning("Error during cleanup", error=str(e), execution_id=self.execution_id)


class StepExecutor:
    """Handles execution of individual test steps"""
    
    def __init__(self, context: ExecutionContext, evidence_service: EvidenceService):
        self.context = context
        self.evidence_service = evidence_service
        
    async def execute_step(self, step: TestStep) -> Dict[str, Any]:
        """Execute a single test step"""
        step_result = {
            'step_number': step.step_number,
            'status': StepStatus.PENDING,
            'started_at': datetime.utcnow(),
            'error_message': None,
            'screenshot_path': None,
            'element_found': False,
            'element_visible': False,
            'element_enabled': False,
            'actual_result': None,
            'retry_attempt': 0
        }
        
        try:
            self.context.current_step = step.step_number
            step_result['status'] = StepStatus.RUNNING
            
            # Update step status in database
            await self._update_step_status(step.step_number, StepStatus.RUNNING, step_result)
            
            # Send real-time update
            await self._send_step_update(step, StepStatus.RUNNING)
            
            # Execute the step based on type
            result = await self._execute_step_by_type(step, step_result)
            step_result.update(result)
            
            # Determine final status
            if step_result.get('error_message'):
                step_result['status'] = StepStatus.FAILED
            else:
                step_result['status'] = StepStatus.PASSED
            
        except Exception as e:
            step_result['status'] = StepStatus.ERROR
            step_result['error_message'] = str(e)
            step_result['error_stack'] = traceback.format_exc()
            
            logger.error(
                "Step execution failed",
                step_number=step.step_number,
                error=str(e),
                execution_id=self.context.execution_id
            )
        
        finally:
            step_result['completed_at'] = datetime.utcnow()
            step_result['duration_ms'] = int(
                (step_result['completed_at'] - step_result['started_at']).total_seconds() * 1000
            )
            
            # Take screenshot on failure if enabled
            if step_result['status'] in [StepStatus.FAILED, StepStatus.ERROR] and step.screenshot_on_failure:
                try:
                    screenshot_path = await self.evidence_service.capture_screenshot(
                        execution_id=self.context.execution_id,
                        step_id=step.step_number,
                        screenshot_type='failure',
                        page=self.context.page
                    )
                    step_result['screenshot_path'] = screenshot_path
                except Exception as e:
                    logger.warning("Failed to capture failure screenshot", error=str(e))
            
            # Update final step status
            await self._update_step_status(step.step_number, step_result['status'], step_result)
            
            # Send final step update
            await self._send_step_update(step, step_result['status'], step_result)
            
        return step_result
    
    async def _execute_step_by_type(self, step: TestStep, step_result: Dict[str, Any]) -> Dict[str, Any]:
        """Execute step based on its type"""
        result = {}
        
        try:
            if step.step_type == StepType.NAVIGATE:
                result = await self._execute_navigate(step)
            elif step.step_type == StepType.CLICK:
                result = await self._execute_click(step)
            elif step.step_type == StepType.TYPE:
                result = await self._execute_type(step)
            elif step.step_type == StepType.WAIT:
                result = await self._execute_wait(step)
            elif step.step_type == StepType.ASSERT:
                result = await self._execute_assert(step)
            elif step.step_type == StepType.EXTRACT:
                result = await self._execute_extract(step)
            elif step.step_type == StepType.SCREENSHOT:
                result = await self._execute_screenshot(step)
            elif step.step_type == StepType.SCROLL:
                result = await self._execute_scroll(step)
            elif step.step_type == StepType.HOVER:
                result = await self._execute_hover(step)
            elif step.step_type == StepType.SELECT:
                result = await self._execute_select(step)
            else:
                result = {'error_message': f'Unsupported step type: {step.step_type}'}
                
        except PlaywrightError as e:
            result = {'error_message': f'Playwright error: {str(e)}'}
        except Exception as e:
            result = {'error_message': f'Execution error: {str(e)}'}
        
        return result
    
    async def _execute_navigate(self, step: TestStep) -> Dict[str, Any]:
        """Execute navigation step"""
        url = step.action_data.get('url') if step.action_data else step.target_selector
        if not url:
            return {'error_message': 'No URL provided for navigation'}
        
        try:
            response = await self.context.page.goto(url, timeout=step.wait_timeout_ms)
            return {
                'actual_result': f'Navigated to {url}',
                'page_url': self.context.page.url,
                'status_code': response.status if response else None
            }
        except Exception as e:
            return {'error_message': f'Navigation failed: {str(e)}'}
    
    async def _execute_click(self, step: TestStep) -> Dict[str, Any]:
        """Execute click step"""
        if not step.target_selector:
            return {'error_message': 'No target selector provided for click'}
        
        try:
            # Wait for element and check visibility
            element = await self.context.page.wait_for_selector(
                step.target_selector, 
                timeout=step.wait_timeout_ms
            )
            
            element_info = await self._get_element_info(element)
            
            # Click the element
            await element.click()
            
            return {
                'element_found': True,
                'element_visible': element_info['visible'],
                'element_enabled': element_info['enabled'],
                'element_text': element_info['text'],
                'actual_result': f'Clicked element: {step.target_selector}'
            }
            
        except Exception as e:
            return {'error_message': f'Click failed: {str(e)}'}
    
    async def _execute_type(self, step: TestStep) -> Dict[str, Any]:
        """Execute type step"""
        if not step.target_selector:
            return {'error_message': 'No target selector provided for type'}
        
        text = step.action_data.get('text', '') if step.action_data else ''
        if not text:
            return {'error_message': 'No text provided for type'}
        
        try:
            # Wait for element
            element = await self.context.page.wait_for_selector(
                step.target_selector,
                timeout=step.wait_timeout_ms
            )
            
            element_info = await self._get_element_info(element)
            
            # Clear existing text if specified
            if step.action_data and step.action_data.get('clear_first', True):
                await element.clear()
            
            # Type text
            await element.type(text)
            
            return {
                'element_found': True,
                'element_visible': element_info['visible'],
                'element_enabled': element_info['enabled'],
                'actual_result': f'Typed text into {step.target_selector}: {text[:50]}...'
            }
            
        except Exception as e:
            return {'error_message': f'Type failed: {str(e)}'}
    
    async def _execute_wait(self, step: TestStep) -> Dict[str, Any]:
        """Execute wait step"""
        wait_type = step.action_data.get('wait_type', 'timeout') if step.action_data else 'timeout'
        
        try:
            if wait_type == 'timeout':
                wait_ms = step.action_data.get('duration_ms', step.wait_timeout_ms) if step.action_data else step.wait_timeout_ms
                await asyncio.sleep(wait_ms / 1000)
                return {'actual_result': f'Waited {wait_ms}ms'}
                
            elif wait_type == 'selector':
                if not step.target_selector:
                    return {'error_message': 'No target selector provided for wait'}
                
                await self.context.page.wait_for_selector(step.target_selector, timeout=step.wait_timeout_ms)
                return {'actual_result': f'Waited for selector: {step.target_selector}', 'element_found': True}
                
            elif wait_type == 'navigation':
                await self.context.page.wait_for_load_state('networkidle', timeout=step.wait_timeout_ms)
                return {'actual_result': 'Waited for navigation to complete'}
                
            else:
                return {'error_message': f'Unsupported wait type: {wait_type}'}
                
        except Exception as e:
            return {'error_message': f'Wait failed: {str(e)}'}
    
    async def _execute_assert(self, step: TestStep) -> Dict[str, Any]:
        """Execute assertion step"""
        assert_type = step.action_data.get('assert_type', 'text') if step.action_data else 'text'
        expected = step.expected_result or (step.action_data.get('expected') if step.action_data else None)
        
        if not expected:
            return {'error_message': 'No expected value provided for assertion'}
        
        try:
            if assert_type == 'text':
                if not step.target_selector:
                    return {'error_message': 'No target selector provided for text assertion'}
                
                element = await self.context.page.wait_for_selector(step.target_selector, timeout=step.wait_timeout_ms)
                actual_text = await element.inner_text()
                
                if expected in actual_text:
                    return {
                        'element_found': True,
                        'actual_result': f'Text assertion passed. Expected: "{expected}", Actual: "{actual_text}"'
                    }
                else:
                    return {
                        'element_found': True,
                        'error_message': f'Text assertion failed. Expected: "{expected}", Actual: "{actual_text}"'
                    }
                    
            elif assert_type == 'url':
                current_url = self.context.page.url
                if expected in current_url:
                    return {'actual_result': f'URL assertion passed. Expected: "{expected}", Actual: "{current_url}"'}
                else:
                    return {'error_message': f'URL assertion failed. Expected: "{expected}", Actual: "{current_url}"'}
                    
            elif assert_type == 'title':
                title = await self.context.page.title()
                if expected in title:
                    return {'actual_result': f'Title assertion passed. Expected: "{expected}", Actual: "{title}"'}
                else:
                    return {'error_message': f'Title assertion failed. Expected: "{expected}", Actual: "{title}"'}
                    
            else:
                return {'error_message': f'Unsupported assertion type: {assert_type}'}
                
        except Exception as e:
            return {'error_message': f'Assertion failed: {str(e)}'}
    
    async def _execute_extract(self, step: TestStep) -> Dict[str, Any]:
        """Execute data extraction step"""
        if not step.target_selector:
            return {'error_message': 'No target selector provided for extraction'}
        
        extract_type = step.action_data.get('extract_type', 'text') if step.action_data else 'text'
        
        try:
            element = await self.context.page.wait_for_selector(step.target_selector, timeout=step.wait_timeout_ms)
            
            if extract_type == 'text':
                extracted = await element.inner_text()
            elif extract_type == 'html':
                extracted = await element.inner_html()
            elif extract_type == 'attribute':
                attr_name = step.action_data.get('attribute_name', 'value') if step.action_data else 'value'
                extracted = await element.get_attribute(attr_name)
            else:
                return {'error_message': f'Unsupported extraction type: {extract_type}'}
            
            # Store extracted data in execution context
            variable_name = step.action_data.get('variable_name', f'extracted_{step.step_number}') if step.action_data else f'extracted_{step.step_number}'
            self.context.execution_data[variable_name] = extracted
            
            return {
                'element_found': True,
                'actual_result': f'Extracted {extract_type} from {step.target_selector}: {str(extracted)[:100]}...',
                'extracted_data': {variable_name: extracted}
            }
            
        except Exception as e:
            return {'error_message': f'Extraction failed: {str(e)}'}
    
    async def _execute_screenshot(self, step: TestStep) -> Dict[str, Any]:
        """Execute screenshot step"""
        try:
            screenshot_type = step.action_data.get('screenshot_type', 'full_page') if step.action_data else 'full_page'
            
            screenshot_path = await self.evidence_service.capture_screenshot(
                execution_id=self.context.execution_id,
                step_id=step.step_number,
                screenshot_type=screenshot_type,
                page=self.context.page,
                element_selector=step.target_selector if screenshot_type == 'element' else None
            )
            
            return {
                'actual_result': f'Screenshot captured: {screenshot_type}',
                'screenshot_path': screenshot_path
            }
            
        except Exception as e:
            return {'error_message': f'Screenshot failed: {str(e)}'}
    
    async def _execute_scroll(self, step: TestStep) -> Dict[str, Any]:
        """Execute scroll step"""
        try:
            scroll_type = step.action_data.get('scroll_type', 'to_element') if step.action_data else 'to_element'
            
            if scroll_type == 'to_element' and step.target_selector:
                element = await self.context.page.wait_for_selector(step.target_selector, timeout=step.wait_timeout_ms)
                await element.scroll_into_view_if_needed()
                return {
                    'element_found': True,
                    'actual_result': f'Scrolled to element: {step.target_selector}'
                }
                
            elif scroll_type == 'by_amount':
                x = step.action_data.get('x', 0) if step.action_data else 0
                y = step.action_data.get('y', 0) if step.action_data else 0
                await self.context.page.mouse.wheel(x, y)
                return {'actual_result': f'Scrolled by x:{x}, y:{y}'}
                
            else:
                return {'error_message': f'Unsupported scroll type: {scroll_type}'}
                
        except Exception as e:
            return {'error_message': f'Scroll failed: {str(e)}'}
    
    async def _execute_hover(self, step: TestStep) -> Dict[str, Any]:
        """Execute hover step"""
        if not step.target_selector:
            return {'error_message': 'No target selector provided for hover'}
        
        try:
            element = await self.context.page.wait_for_selector(step.target_selector, timeout=step.wait_timeout_ms)
            await element.hover()
            
            return {
                'element_found': True,
                'actual_result': f'Hovered over element: {step.target_selector}'
            }
            
        except Exception as e:
            return {'error_message': f'Hover failed: {str(e)}'}
    
    async def _execute_select(self, step: TestStep) -> Dict[str, Any]:
        """Execute select step"""
        if not step.target_selector:
            return {'error_message': 'No target selector provided for select'}
        
        value = step.action_data.get('value') if step.action_data else None
        if value is None:
            return {'error_message': 'No value provided for select'}
        
        try:
            await self.context.page.select_option(step.target_selector, value)
            
            return {
                'element_found': True,
                'actual_result': f'Selected option "{value}" in {step.target_selector}'
            }
            
        except Exception as e:
            return {'error_message': f'Select failed: {str(e)}'}
    
    async def _get_element_info(self, element) -> Dict[str, Any]:
        """Get information about an element"""
        try:
            return {
                'visible': await element.is_visible(),
                'enabled': await element.is_enabled(),
                'text': await element.inner_text() if element else None
            }
        except:
            return {
                'visible': False,
                'enabled': False,
                'text': None
            }
    
    async def _update_step_status(self, step_number: int, status: StepStatus, step_result: Dict[str, Any]):
        """Update step status in database"""
        try:
            async with get_db_session() as db:
                # Update step in database (simplified - would use actual SQLAlchemy models)
                logger.info("Step status updated", 
                           execution_id=self.context.execution_id, 
                           step_number=step_number, 
                           status=status.value)
        except Exception as e:
            logger.error("Failed to update step status", error=str(e))
    
    async def _send_step_update(self, step: TestStep, status: StepStatus, step_result: Dict[str, Any] = None):
        """Send step update via WebSocket"""
        try:
            if self.context.status_callback:
                update = StepExecutionUpdate(
                    execution_id=self.context.execution_id,
                    step_id=step.step_number,
                    step_number=step.step_number,
                    step_name=step.step_name,
                    status=status,
                    duration_ms=step_result.get('duration_ms') if step_result else None,
                    error_message=step_result.get('error_message') if step_result else None,
                    screenshot_path=step_result.get('screenshot_path') if step_result else None
                )
                
                await self.context.status_callback('step_update', update.dict())
                
        except Exception as e:
            logger.warning("Failed to send step update", error=str(e))


class TestExecutionService:
    """Main test execution orchestration service"""
    
    def __init__(
        self,
        browser_pool_service: BrowserPoolService,
        evidence_service: EvidenceService
    ):
        self.browser_pool_service = browser_pool_service
        self.evidence_service = evidence_service
        self.active_executions: Dict[str, ExecutionContext] = {}
        self.execution_lock = asyncio.Lock()
        
        logger.info("TestExecutionService initialized")
    
    async def start_execution(
        self,
        execution_request: Dict[str, Any],
        status_callback: Optional[Callable] = None
    ) -> Tuple[int, str]:
        """Start a new test execution"""
        try:
            # Generate unique session ID
            session_id = str(uuid.uuid4())
            
            # Get browser instance
            browser_instance, pool_id = await self.browser_pool_service.get_browser_instance(
                browser_type=execution_request.get('browser_type'),
                session_id=session_id
            )
            
            if not browser_instance:
                raise Exception("No browser instance available")
            
            # Create execution record in database (simplified)
            execution_id = await self._create_execution_record(execution_request, session_id)
            
            # Create execution context
            context = ExecutionContext(
                execution_id=execution_id,
                session_id=session_id,
                browser_instance=browser_instance,
                pool_id=pool_id,
                test_config=execution_request.get('test_config', {}),
                evidence_service=self.evidence_service
            )
            context.status_callback = status_callback
            
            # Store active execution
            async with self.execution_lock:
                self.active_executions[session_id] = context
            
            # Start execution in background
            asyncio.create_task(self._execute_test(context, execution_request))
            
            logger.info("Test execution started", execution_id=execution_id, session_id=session_id)
            return execution_id, session_id
            
        except Exception as e:
            logger.error("Failed to start test execution", error=str(e))
            raise
    
    async def _execute_test(self, context: ExecutionContext, execution_request: Dict[str, Any]):
        """Execute the test case"""
        try:
            # Update status to running
            await self._update_execution_status(context.execution_id, ExecutionStatus.RUNNING)
            await self._send_execution_update(context, ExecutionStatus.RUNNING)
            
            # Initialize browser context
            await context.initialize_browser_context()
            
            # Get test steps (would normally load from database)
            test_steps = await self._load_test_steps(execution_request['test_case_id'])
            
            # Execute steps
            step_executor = StepExecutor(context, self.evidence_service)
            failed_steps = 0
            
            for step_definition in test_steps:
                step = TestStep(**step_definition)
                
                # Execute step with retries
                step_result = await self._execute_step_with_retries(step_executor, step)
                context.step_results[step.step_number] = step_result
                
                if step_result['status'] in [StepStatus.FAILED, StepStatus.ERROR]:
                    failed_steps += 1
                    
                    # Check if execution should continue
                    if not execution_request.get('continue_on_failure', True):
                        break
                
                # Send progress update
                await self._send_progress_update(context, len(test_steps), failed_steps)
            
            # Determine final execution status
            if failed_steps == 0:
                final_status = ExecutionStatus.PASSED
            else:
                final_status = ExecutionStatus.FAILED
            
            await self._complete_execution(context, final_status)
            
        except Exception as e:
            logger.error("Test execution failed", error=str(e), execution_id=context.execution_id)
            await self._complete_execution(context, ExecutionStatus.ERROR, str(e))
        
        finally:
            # Clean up
            await self._cleanup_execution(context)
    
    async def _execute_step_with_retries(self, step_executor: StepExecutor, step: TestStep) -> Dict[str, Any]:
        """Execute a step with retry logic"""
        last_result = None
        
        for retry_attempt in range(step.max_retries + 1):
            try:
                result = await step_executor.execute_step(step)
                result['retry_attempt'] = retry_attempt
                
                if result['status'] == StepStatus.PASSED:
                    return result
                
                last_result = result
                
                if retry_attempt < step.max_retries and step.retry_on_failure:
                    logger.info(
                        "Retrying failed step",
                        step_number=step.step_number,
                        retry_attempt=retry_attempt + 1,
                        max_retries=step.max_retries
                    )
                    await asyncio.sleep(1)  # Wait before retry
                else:
                    break
                    
            except Exception as e:
                last_result = {
                    'step_number': step.step_number,
                    'status': StepStatus.ERROR,
                    'error_message': str(e),
                    'retry_attempt': retry_attempt
                }
                
                if retry_attempt >= step.max_retries or not step.retry_on_failure:
                    break
        
        return last_result or {
            'step_number': step.step_number,
            'status': StepStatus.ERROR,
            'error_message': 'Step execution failed'
        }
    
    async def _load_test_steps(self, test_case_id: int) -> List[Dict[str, Any]]:
        """Load test steps from database or test definition"""
        # This is a simplified implementation
        # In reality, you would load test steps from your test management system
        
        return [
            {
                'step_number': 1,
                'step_type': StepType.NAVIGATE,
                'step_name': 'Navigate to test page',
                'target_selector': 'https://example.com',
                'action_data': {'url': 'https://example.com'},
                'wait_timeout_ms': 10000
            },
            {
                'step_number': 2,
                'step_type': StepType.SCREENSHOT,
                'step_name': 'Take initial screenshot',
                'action_data': {'screenshot_type': 'full_page'}
            }
        ]
    
    async def _create_execution_record(self, execution_request: Dict[str, Any], session_id: str) -> int:
        """Create execution record in database"""
        # Simplified implementation - would use actual SQLAlchemy models
        execution_id = hash(session_id) % 1000000  # Simplified ID generation
        
        logger.info("Execution record created", execution_id=execution_id, session_id=session_id)
        return execution_id
    
    async def _update_execution_status(self, execution_id: int, status: ExecutionStatus, error_message: str = None):
        """Update execution status in database"""
        try:
            async with get_db_session() as db:
                # Update execution record (simplified)
                logger.info("Execution status updated", execution_id=execution_id, status=status.value)
        except Exception as e:
            logger.error("Failed to update execution status", error=str(e))
    
    async def _send_execution_update(self, context: ExecutionContext, status: ExecutionStatus, error_message: str = None):
        """Send execution update via WebSocket"""
        try:
            if context.status_callback:
                progress = await self._calculate_progress(context)
                
                update = ExecutionStatusUpdate(
                    execution_id=context.execution_id,
                    session_id=context.session_id,
                    status=status,
                    progress=progress
                )
                
                await context.status_callback('execution_status', update.dict())
                
        except Exception as e:
            logger.warning("Failed to send execution update", error=str(e))
    
    async def _send_progress_update(self, context: ExecutionContext, total_steps: int, failed_steps: int):
        """Send progress update"""
        try:
            if context.status_callback:
                completed_steps = len(context.step_results)
                progress_percentage = (completed_steps / total_steps) * 100 if total_steps > 0 else 0
                
                progress_data = {
                    'execution_id': context.execution_id,
                    'session_id': context.session_id,
                    'total_steps': total_steps,
                    'completed_steps': completed_steps,
                    'failed_steps': failed_steps,
                    'progress_percentage': progress_percentage,
                    'current_step': context.current_step
                }
                
                await context.status_callback('progress_update', progress_data)
                
        except Exception as e:
            logger.warning("Failed to send progress update", error=str(e))
    
    async def _calculate_progress(self, context: ExecutionContext) -> TestExecutionProgress:
        """Calculate execution progress"""
        total_steps = len(context.step_results)
        completed_steps = sum(1 for r in context.step_results.values() if r.get('status') != StepStatus.PENDING)
        failed_steps = sum(1 for r in context.step_results.values() if r.get('status') in [StepStatus.FAILED, StepStatus.ERROR])
        
        return TestExecutionProgress(
            execution_id=context.execution_id,
            session_id=context.session_id,
            status=ExecutionStatus.RUNNING,
            total_steps=total_steps,
            completed_steps=completed_steps,
            failed_steps=failed_steps,
            progress_percentage=(completed_steps / max(total_steps, 1)) * 100,
            started_at=context.start_time,
            updated_at=datetime.utcnow()
        )
    
    async def _complete_execution(self, context: ExecutionContext, status: ExecutionStatus, error_message: str = None):
        """Complete the execution"""
        try:
            # Update final status
            await self._update_execution_status(context.execution_id, status, error_message)
            
            # Send final update
            await self._send_execution_update(context, status, error_message)
            
            logger.info(
                "Test execution completed",
                execution_id=context.execution_id,
                status=status.value,
                duration_ms=(datetime.utcnow() - context.start_time).total_seconds() * 1000
            )
            
        except Exception as e:
            logger.error("Error completing execution", error=str(e))
    
    async def _cleanup_execution(self, context: ExecutionContext):
        """Clean up execution resources"""
        try:
            # Clean up execution context
            await context.cleanup()
            
            # Release browser instance
            if context.pool_id and context.browser_instance:
                await self.browser_pool_service.release_browser_instance(
                    context.pool_id, 
                    context.browser_instance.instance_id
                )
            
            # Remove from active executions
            async with self.execution_lock:
                if context.session_id in self.active_executions:
                    del self.active_executions[context.session_id]
            
            logger.info("Execution cleanup completed", session_id=context.session_id)
            
        except Exception as e:
            logger.error("Error during execution cleanup", error=str(e))
    
    async def stop_execution(self, session_id: str) -> bool:
        """Stop a running execution"""
        try:
            async with self.execution_lock:
                if session_id not in self.active_executions:
                    return False
                
                context = self.active_executions[session_id]
            
            await self._complete_execution(context, ExecutionStatus.CANCELLED, "Execution cancelled by user")
            await self._cleanup_execution(context)
            
            return True
            
        except Exception as e:
            logger.error("Failed to stop execution", error=str(e), session_id=session_id)
            return False
    
    async def get_execution_status(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get current execution status"""
        try:
            async with self.execution_lock:
                if session_id not in self.active_executions:
                    return None
                
                context = self.active_executions[session_id]
            
            progress = await self._calculate_progress(context)
            
            return {
                'execution_id': context.execution_id,
                'session_id': context.session_id,
                'status': 'running',
                'progress': progress.dict(),
                'started_at': context.start_time,
                'current_step': context.current_step,
                'step_results': context.step_results
            }
            
        except Exception as e:
            logger.error("Failed to get execution status", error=str(e))
            return None


# Dependency injection
async def get_test_execution_service(
    browser_pool_service: BrowserPoolService = None,
    evidence_service: EvidenceService = None
) -> TestExecutionService:
    """Dependency to get test execution service"""
    if not browser_pool_service:
        from .browser_pool_service import get_browser_pool_service
        browser_pool_service = await get_browser_pool_service()
    
    if not evidence_service:
        from .evidence_service import get_evidence_service
        evidence_service = await get_evidence_service()
    
    return TestExecutionService(browser_pool_service, evidence_service)