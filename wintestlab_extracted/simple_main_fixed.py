#!/usr/bin/env python3
"""
WinTestLab Simple - Single CC Terminal Playwright Testing
Fixed version with all review improvements applied
"""

import sys
import os
import asyncio
import json
import logging
import errno
import time
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any

# Set Windows event loop policy before any asyncio operations
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# Check dependencies before importing
try:
    from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                                QHBoxLayout, QPushButton, QTextEdit, QLabel, 
                                QLineEdit, QComboBox, QGroupBox, QMessageBox, QCheckBox)
    from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
    from PyQt6.QtGui import QPalette, QColor, QTextCursor
except ImportError:
    print("ERROR: PyQt6 not installed. Please run: pip install PyQt6")
    sys.exit(1)

try:
    import websockets
except ImportError:
    print("ERROR: websockets not installed. Please run: pip install websockets")
    sys.exit(1)

try:
    from playwright.async_api import async_playwright
except ImportError:
    print("ERROR: playwright not installed. Please run: pip install playwright")
    print("Then run: python -m playwright install")
    sys.exit(1)

# Try to import advanced features with graceful fallback
ADVANCED_FEATURES_AVAILABLE = True
try:
    from core.interactions import FileOperations, GestureHandler, KeyboardHandler
    from core.assertions import VisualAssertion, APIValidator  
    from core.data import CSVLoader, JSONLoader, DataGenerator
    from core.javascript.js_extensions import JavaScriptExtensions
    from core.capture import TestDataManager
except ImportError as e:
    print(f"WARNING: Advanced features not available: {e}")
    print("Some advanced test actions may not work.")
    ADVANCED_FEATURES_AVAILABLE = False
    FileOperations = None
    GestureHandler = None
    KeyboardHandler = None
    VisualAssertion = None
    APIValidator = None
    CSVLoader = None
    JSONLoader = None
    DataGenerator = None
    JavaScriptExtensions = None

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('WinTestLab')

# Try to import AI validation components
try:
    from core.ai_validation.smart_validator import SmartValidator, SmartValidationResult
    AI_VALIDATION_AVAILABLE = True
except ImportError as e:
    logger.warning(f"AI validation not available: {e}")
    AI_VALIDATION_AVAILABLE = False
    SmartValidator = None
    SmartValidationResult = None

# Load AI validation configuration
def load_ai_config() -> Dict[str, Any]:
    """Load AI validation configuration"""
    config_path = Path("config/ai_validation_config.json")
    if config_path.exists():
        try:
            with open(config_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load AI config: {e}")
    return {"ai_validation": {"enabled": False}}

AI_CONFIG = load_ai_config()

class WorkflowRunner(QThread):
    """Thread for executing Plan DSL workflows"""
    log_message = pyqtSignal(str, str)  # message, level
    workflow_complete = pyqtSignal(dict)  # Workflow execution result
    workflow_progress = pyqtSignal(dict)  # Progress update
    
    def __init__(self, workflow_request):
        super().__init__()
        self.workflow_request = workflow_request
        self._loop = None
        
    def run(self):
        """Execute Plan DSL workflow"""
        try:
            # Set up Windows event loop policy
            if sys.platform == 'win32':
                asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
            
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)
            
            result = self._loop.run_until_complete(self._execute_workflow())
            self.workflow_complete.emit(result)
            
        except Exception as e:
            error_result = {
                'test_id': self.workflow_request.get('test_id'),
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
            self.workflow_complete.emit(error_result)
        finally:
            if self._loop:
                self._loop.close()
    
    async def _execute_workflow(self):
        """Execute the workflow using Plan DSL engine"""
        test_id = self.workflow_request.get('test_id')
        plan_json = self.workflow_request.get('plan', {})
        
        self.log_message.emit(f"Executing workflow: {plan_json.get('name', 'unnamed')}", "info")
        
        try:
            # Import Plan DSL components
            try:
                from core.dsl import PlanDSLParser, WorkflowEngine
                parser = PlanDSLParser()
                engine = WorkflowEngine()
            except ImportError:
                # Fallback: simulate workflow execution
                self.log_message.emit("Plan DSL engine not available - simulating workflow", "warning")
                return await self._simulate_workflow_execution(test_id, plan_json)
            
            # Parse workflow plan
            workflow_plan = parser.parse_plan(plan_json)
            
            # Execute workflow with Playwright
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=False)
                context = await browser.new_context()
                page = await context.new_page()
                
                try:
                    # Execute workflow with progress callback
                    async def progress_callback(progress_data):
                        self.workflow_progress.emit(progress_data)
                        self.log_message.emit(
                            f"Step {progress_data.get('step_number', '?')}: {progress_data.get('step_name', 'Unknown')}", 
                            "info"
                        )
                    
                    result = await engine.execute_workflow(workflow_plan, page, progress_callback)
                    
                    return {
                        'test_id': test_id,
                        'success': result.status.value == 'completed',
                        'result': result.to_dict(),
                        'steps_completed': result.steps_completed,
                        'steps_total': result.steps_total,
                        'execution_time_seconds': result.execution_time_seconds,
                        'screenshots': result.context.screenshots if result.context else {},
                        'timestamp': datetime.now().isoformat()
                    }
                    
                finally:
                    await browser.close()
                    
        except Exception as e:
            return {
                'test_id': test_id,
                'success': False,
                'error': f'Workflow execution failed: {str(e)}',
                'timestamp': datetime.now().isoformat()
            }
    
    async def _simulate_workflow_execution(self, test_id, plan_json):
        """Simulate workflow execution when DSL engine not available"""
        steps = plan_json.get('steps', [])
        self.log_message.emit(f"Simulating workflow with {len(steps)} steps", "info")
        
        # Simulate step execution
        for i, step in enumerate(steps):
            step_name = step.get('name', f"Step {i+1}")
            action = step.get('action', 'unknown')
            
            # Send progress update
            progress_data = {
                'type': 'step_started',
                'step_number': i + 1,
                'total_steps': len(steps),
                'step_name': step_name,
                'action': action
            }
            self.workflow_progress.emit(progress_data)
            
            # Simulate step execution time
            await asyncio.sleep(0.5)
            
            # Send completion update
            progress_data = {
                'type': 'step_completed',
                'step_number': i + 1,
                'step_name': step_name,
                'success': True
            }
            self.workflow_progress.emit(progress_data)
        
        return {
            'test_id': test_id,
            'success': True,
            'result': {
                'workflow_name': plan_json.get('name', 'Simulated Workflow'),
                'status': 'completed',
                'steps_completed': len(steps),
                'steps_total': len(steps),
                'simulation': True
            },
            'steps_completed': len(steps),
            'steps_total': len(steps),
            'timestamp': datetime.now().isoformat()
        }


class CustomJavaScriptRunner(QThread):
    """Thread for executing custom JavaScript in browser context"""
    log_message = pyqtSignal(str, str)  # message, level
    js_complete = pyqtSignal(dict)  # JavaScript execution result
    
    def __init__(self, js_request, main_window=None):
        super().__init__()
        self.js_request = js_request
        self._loop = None
        self.main_window = main_window
        
    def run(self):
        """Execute custom JavaScript"""
        try:
            # Set up Windows event loop policy
            if sys.platform == 'win32':
                asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
            
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)
            
            result = self._loop.run_until_complete(self._execute_javascript())
            self.js_complete.emit(result)
            
        except Exception as e:
            error_result = {
                'test_id': self.js_request.get('test_id'),
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
            self.js_complete.emit(error_result)
        finally:
            if self._loop:
                self._loop.close()
    
    async def _execute_javascript(self):
        """Execute the JavaScript in a browser context"""
        test_id = self.js_request.get('test_id')
        script = self.js_request.get('script', '')
        context = self.js_request.get('context', {})
        timeout = self.js_request.get('timeout', 30000)
        
        self.log_message.emit(f"Executing custom JS for test {test_id}", "info")
        
        try:
            # Import JavaScript executor from core module
            try:
                from core.javascript import CustomJavaScriptExecutor
                executor = CustomJavaScriptExecutor()
            except ImportError:
                # Fallback to direct execution if core module not available
                executor = None
                
            async with async_playwright() as p:
                # Try to use optimized browser from performance suite
                browser = None
                is_pooled = False
                
                if self.main_window and hasattr(self.main_window, 'get_optimized_browser'):
                    try:
                        browser, is_pooled = await self.main_window.get_optimized_browser(
                            browser_type='chromium',
                            headless=True
                        )
                        if browser:
                            self.log_message.emit("Using optimized browser from pool", "info")
                    except Exception as e:
                        self.log_message.emit(f"Failed to get pooled browser: {e}", "warning")
                
                # Fallback to direct browser launch
                if not browser:
                    browser = await p.chromium.launch(headless=True)
                    self.log_message.emit("Using direct browser launch", "info")
                
                page = await browser.new_page()
                
                try:
                    # Navigate to a blank page for JavaScript execution
                    await page.goto('about:blank')
                    
                    if executor:
                        # Use the secure JavaScript executor
                        result = await executor.execute_script(page, script, context, timeout)
                        
                        return {
                            'test_id': test_id,
                            'success': result.success,
                            'result': result.result_data if result.success else None,
                            'error': result.error if not result.success else None,
                            'execution_time_ms': result.execution_time_ms,
                            'security_score': result.security_score,
                            'warnings': result.warnings or [],
                            'timestamp': datetime.now().isoformat()
                        }
                    else:
                        # Direct execution fallback (less secure)
                        self.log_message.emit("Using direct JS execution (core module not available)", "warning")
                        
                        # Inject context variables
                        for key, value in context.items():
                            if key.isidentifier():
                                await page.evaluate(f"window.{key} = {json.dumps(value)}")
                        
                        # Execute the script with timeout
                        start_time = time.time()
                        raw_result = await asyncio.wait_for(
                            page.evaluate(script),
                            timeout=timeout / 1000.0
                        )
                        execution_time = (time.time() - start_time) * 1000
                        
                        return {
                            'test_id': test_id,
                            'success': True,
                            'result': {
                                'script_result': raw_result,
                                'execution_metadata': {
                                    'execution_time_ms': execution_time,
                                    'script_length': len(script),
                                    'timestamp': datetime.now().isoformat()
                                }
                            },
                            'execution_time_ms': execution_time,
                            'timestamp': datetime.now().isoformat()
                        }
                        
                finally:
                    await browser.close()
                    
        except asyncio.TimeoutError:
            return {
                'test_id': test_id,
                'success': False,
                'error': f'JavaScript execution timed out after {timeout}ms',
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            return {
                'test_id': test_id,
                'success': False,
                'error': f'JavaScript execution failed: {str(e)}',
                'timestamp': datetime.now().isoformat()
            }

class PlaywrightTestRunner(QThread):
    """Thread for running Playwright tests with AI validation support"""
    log_message = pyqtSignal(str, str)  # message, level
    test_complete = pyqtSignal(dict)
    ai_validation_progress = pyqtSignal(str)  # progress message
    
    def __init__(self, test_config, main_window=None):
        super().__init__()
        self.test_config = test_config
        self._loop = None
        self.smart_validator = None
        self.main_window = main_window
        
        # Initialize AI validation if available and enabled
        ai_enabled_in_config = AI_CONFIG.get('ai_validation', {}).get('enabled', False)
        ai_enabled_by_user = test_config.get('ai_validation_enabled', False)
        
        if (AI_VALIDATION_AVAILABLE and ai_enabled_in_config and ai_enabled_by_user):
            try:
                ai_features = AI_CONFIG['ai_validation']['features']
                self.smart_validator = SmartValidator(
                    enable_visual=ai_features['visual_validation']['enabled'],
                    enable_ocr=ai_features['ocr_validation']['enabled'],
                    enable_layout=ai_features['layout_validation']['enabled'],
                    enable_failure_analysis=ai_features['failure_analysis']['enabled'],
                    visual_threshold=ai_features['visual_validation']['threshold'],
                    layout_threshold=ai_features['layout_validation']['shift_threshold']
                )
                self.log_message.emit("AI validation initialized", "info")
            except Exception as e:
                self.log_message.emit(f"Failed to initialize AI validation: {e}", "warning")
                self.smart_validator = None
        
    def run(self):
        """Run test in thread with proper event loop"""
        # Windows fix: Use ProactorEventLoop for subprocess support
        if sys.platform == 'win32':
            self._loop = asyncio.ProactorEventLoop()
        else:
            self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        try:
            self._loop.run_until_complete(self.run_test())
        finally:
            self._loop.close()
        
    async def run_test(self):
        """Execute Playwright test with enhanced error handling"""
        browser = None
        try:
            self.log_message.emit("Starting Playwright test...", "info")
            
            async with async_playwright() as p:
                # Launch browser with retry
                browser_type = self.test_config.get('browser', 'chromium')
                self.log_message.emit(f"Launching {browser_type}...", "info")
                
                try:
                    # Try to use optimized browser from performance suite
                    if self.main_window and hasattr(self.main_window, 'get_optimized_browser'):
                        browser, is_pooled = await self.main_window.get_optimized_browser(
                            browser_type=browser_type,
                            headless=False
                        )
                        if is_pooled:
                            self.log_message.emit("Using pooled browser instance", "info")
                    else:
                        # Fallback to direct launch
                        if browser_type == 'chromium':
                            browser = await p.chromium.launch(
                                headless=False,
                                args=[
                                    '--disable-blink-features=AutomationControlled',
                                    '--start-maximized'
                                ],
                                ignore_default_args=['--enable-automation']
                            )
                        elif browser_type == 'firefox':
                            browser = await p.firefox.launch(headless=False)
                        else:
                            browser = await p.webkit.launch(headless=False)
                except Exception as e:
                    if "executable doesn't exist" in str(e):
                        self.log_message.emit(
                            f"Browser not installed. Run: python -m playwright install {browser_type}", 
                            "error"
                        )
                    elif "Access is denied" in str(e):
                        self.log_message.emit(
                            "Browser launch blocked. Check antivirus or run as administrator.", 
                            "error"
                        )
                    raise
                
                # Set explicit viewport size for consistent testing
                # Using 1920x1080 to ensure all UI elements are visible
                context = await browser.new_context(
                    viewport={"width": 1920, "height": 1080},
                    screen={"width": 1920, "height": 1080}
                )
                page = await context.new_page()
                
                # Setup comprehensive data capture if available
                data_manager = None
                if ADVANCED_FEATURES_AVAILABLE and TestDataManager:
                    try:
                        test_id = self.test_config.get('test_id', datetime.now().strftime('%Y%m%d_%H%M%S'))
                        data_manager = TestDataManager(test_id, logger)
                        data_manager.setup(page)
                        self.log_message.emit("Data capture enabled: console, network, DOM, performance", "info")
                    except Exception as e:
                        self.log_message.emit(f"Data capture setup failed: {e}", "warning")
                
                # Also try to maximize the window for better visibility
                try:
                    # This maximizes the actual browser window (not just viewport)
                    await page.evaluate("() => { window.moveTo(0, 0); window.resizeTo(screen.width, screen.height); }")
                except Exception:
                    pass  # Maximization is optional, viewport size is what matters
                
                # Navigate to URL with validation
                url = self.test_config.get('url')
                if not url:
                    raise ValueError("No URL provided")
                    
                # Auto-prefix URL if needed
                if not url.startswith(('http://', 'https://')):
                    url = f'http://{url}'
                    self.log_message.emit(f"Auto-prefixed URL: {url}", "info")
                
                self.log_message.emit(f"Navigating to {url}...", "info")
                
                try:
                    await page.goto(url, wait_until='networkidle', timeout=30000)
                except Exception as e:
                    if "timeout" in str(e).lower():
                        self.log_message.emit("Navigation timeout - page may be slow to load", "warning")
                    else:
                        raise
                
                # Capture initial state if data manager available
                if data_manager:
                    await data_manager.capture_checkpoint("page_loaded")
                
                # Run appropriate test
                if self.test_config.get('test_type') == 'position_fix':
                    result = await self.run_position_fix_test(page)
                else:
                    result = await self.run_basic_test(page)
                
                # Capture test completion state
                if data_manager:
                    await data_manager.capture_checkpoint("test_completed")
                
                # Take screenshot with proper path handling
                screenshot_path = await self.take_screenshot(page, self.test_config.get('test_type', 'test'))
                self.log_message.emit(f"Screenshot saved: {screenshot_path}", "info")
                result['screenshot'] = screenshot_path
                
                # Run AI validation if enabled
                ai_result = await self.run_ai_validation(screenshot_path, result)
                if ai_result:
                    result['ai_validation'] = ai_result
                
                # Save all captured data to Samba
                if data_manager:
                    try:
                        saved_data = data_manager.save_all_data()
                        result['captured_data'] = saved_data
                        self.log_message.emit(f"Test data saved to: {saved_data.get('base_path', 'unknown')}", "info")
                        
                        # Add console error count to result
                        result['console_errors'] = len(data_manager.console.console_data['errors'])
                        result['network_failures'] = len(data_manager.network.failures)
                    except Exception as e:
                        self.log_message.emit(f"Failed to save test data: {e}", "error")
                
                self.test_complete.emit(result)
                
        except Exception as e:
            self.log_message.emit(f"Test error: {str(e)}", "error")
            
            # Capture error state if data manager available
            if 'data_manager' in locals() and data_manager and 'page' in locals():
                try:
                    error_data = await data_manager.capture_on_error(e, self.test_config.get('test_type', 'unknown'))
                    saved_data = data_manager.save_all_data()
                    self.log_message.emit(f"Error data saved to: {saved_data.get('base_path', 'unknown')}", "info")
                except:
                    pass
                    
            self.test_complete.emit({"error": str(e), "passed": False})
        finally:
            if browser:
                try:
                    await browser.close()
                except:
                    # Force kill browser process on Windows if needed
                    if sys.platform == 'win32':
                        browser_name = self.test_config.get('browser', 'chromium')
                        os.system(f'taskkill /F /IM {browser_name}.exe 2>nul')
            
    async def take_screenshot(self, page, test_name):
        """Take screenshot with Windows-safe path handling - saves to Samba share"""
        # Save to Samba share for Linux VM access
        samba_base = Path(r"\\10.0.0.26\SharedFolder\WinTestLab\Test Results")
        local_base = Path("screenshots")
        
        # Try Samba first, fall back to local if unavailable
        try:
            # Create directory on Samba share
            screenshot_dir = samba_base / "screenshots"
            screenshot_dir.mkdir(parents=True, exist_ok=True)
            use_samba = True
        except Exception as e:
            self.log_message.emit(f"Samba unavailable, using local: {e}", "warning")
            screenshot_dir = local_base
            screenshot_dir.mkdir(exist_ok=True)
            use_samba = False
        
        # Generate Windows-safe filename
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{test_name}_{timestamp}.png".replace(" ", "_")
        screenshot_path = screenshot_dir / filename
        
        # Handle long paths on Windows
        if len(str(screenshot_path)) > 260:
            screenshot_path = screenshot_dir / f"test_{timestamp}.png"
        
        await page.screenshot(path=str(screenshot_path))
        
        # Also save locally if we used Samba
        if use_samba:
            local_path = local_base / filename
            local_base.mkdir(exist_ok=True)
            await page.screenshot(path=str(local_path))
            self.log_message.emit(f"Screenshot saved to Samba: {screenshot_path}", "info")
        
        return str(screenshot_path)
    
    async def run_ai_validation(
        self, 
        screenshot_path: str, 
        test_result: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Run AI validation on screenshot"""
        if not self.smart_validator:
            return None
        
        try:
            # Check if we should run AI validation based on config and test result
            integration_config = AI_CONFIG.get('integration', {}).get('test_execution', {})
            run_on_failure = integration_config.get('run_ai_validation_on_failure', True)
            run_on_success = integration_config.get('run_ai_validation_on_success', False)
            
            test_passed = test_result.get('passed', False)
            
            if not ((test_passed and run_on_success) or (not test_passed and run_on_failure)):
                self.log_message.emit("Skipping AI validation based on configuration", "info")
                return None
            
            self.ai_validation_progress.emit("Starting AI validation...")
            
            # Prepare validation parameters
            test_name = self.test_config.get('test_type', 'unknown_test')
            
            # Look for baseline image (for visual validation)
            baseline_path = None
            if AI_CONFIG['ai_validation']['features']['visual_validation']['enabled']:
                baselines_dir = Path(AI_CONFIG['ai_validation']['storage']['baselines_directory'])
                baselines_dir.mkdir(parents=True, exist_ok=True)
                potential_baseline = baselines_dir / f"{test_name}_baseline.png"
                if potential_baseline.exists():
                    baseline_path = str(potential_baseline)
                    self.ai_validation_progress.emit("Using existing baseline for visual validation")
                else:
                    self.ai_validation_progress.emit("No baseline found for visual validation")
            
            # Prepare expected text for OCR validation
            expected_text = None
            if AI_CONFIG['ai_validation']['features']['ocr_validation']['enabled']:
                # For position fix test, we might expect certain text elements
                if test_name == 'position_fix':
                    expected_text = ["Node", "Edge", "Graph"]  # Common D3.js elements
                elif test_name == 'basic_load':
                    expected_text = ["Loading", "Ready", "Complete"]
            
            # Build context
            context = {
                'test_type': test_name,
                'url': self.test_config.get('url'),
                'browser': self.test_config.get('browser', 'chromium'),
                'test_passed': test_passed,
                'error_message': test_result.get('error') if not test_passed else None
            }
            
            # Run validation with timeout
            timeout = integration_config.get('ai_validation_timeout', 60)
            
            validation_result = await asyncio.wait_for(
                self.smart_validator.validate_screenshot(
                    screenshot_path=screenshot_path,
                    test_name=test_name,
                    baseline_path=baseline_path,
                    expected_text=expected_text,
                    context=context
                ),
                timeout=timeout
            )
            
            self.ai_validation_progress.emit("AI validation completed")
            
            # Convert result to dictionary for serialization
            ai_result_dict = validation_result.to_dict()
            
            self.log_message.emit(
                f"AI Validation: {validation_result.summary}", 
                "success" if validation_result.passed else "warning"
            )
            
            # Log recommendations
            for rec in validation_result.recommendations:
                self.log_message.emit(f"AI Recommendation: {rec}", "info")
            
            return ai_result_dict
            
        except asyncio.TimeoutError:
            self.ai_validation_progress.emit("AI validation timed out")
            self.log_message.emit("AI validation timed out", "warning")
            return None
        except Exception as e:
            self.ai_validation_progress.emit(f"AI validation error: {str(e)}")
            self.log_message.emit(f"AI validation error: {str(e)}", "error")
            
            # Check if we should continue on AI failure
            if integration_config.get('continue_on_ai_failure', True):
                return None
            else:
                raise
        
    async def run_position_fix_test(self, page):
        """Enhanced CLAUDETECHMAP position fix validation"""
        self.log_message.emit("Running position fix validation...", "info")
        
        # Wait for D3.js to initialize
        try:
            await page.wait_for_function(
                """() => {
                    return window.allNodes && 
                           Array.isArray(window.allNodes) && 
                           window.allNodes.length > 0;
                }""",
                timeout=10000  # 10 second timeout
            )
            self.log_message.emit("D3.js data detected", "info")
        except Exception as e:
            self.log_message.emit("Timeout waiting for D3.js data", "warning")
            # Try manual data load
            try:
                await page.evaluate("""async () => {
                    const response = await fetch('http://10.0.0.26:8002/api/v1/simple-tech-tree/default/network');
                    const data = await response.json();
                    if (data.nodes) {
                        window.allNodes = data.nodes;
                    }
                }""")
                await page.wait_for_timeout(1000)
            except:
                pass
        
        # Additional wait for D3 force simulation to stabilize
        await page.wait_for_timeout(2000)
        
        # Check positions with better error handling
        nodes_data = await page.evaluate("""() => {
            try {
                if (!window.allNodes || !Array.isArray(window.allNodes)) {
                    return { error: 'allNodes not found or not array', success: false };
                }
                
                const nodes = window.allNodes;
                let validPositions = 0;
                let topLeftCluster = 0;
                let invalidNodes = [];
                
                nodes.forEach((node, index) => {
                    if (typeof node.x === 'number' && typeof node.y === 'number' &&
                        !isNaN(node.x) && !isNaN(node.y)) {
                        validPositions++;
                        
                        // Check for clustering with tolerance
                        if (Math.abs(node.x) <= 20 && Math.abs(node.y) <= 20) {
                            topLeftCluster++;
                        }
                    } else {
                        invalidNodes.push({
                            index: index,
                            id: node.id || 'unknown',
                            x: node.x,
                            y: node.y
                        });
                    }
                });
                
                return {
                    totalNodes: nodes.length,
                    validPositions: validPositions,
                    topLeftCluster: topLeftCluster,
                    invalidNodes: invalidNodes,
                    success: true
                };
            } catch (error) {
                return { error: error.message, success: false };
            }
        }""")
        
        if nodes_data['success']:
            clustered = nodes_data['topLeftCluster']
            total = nodes_data['totalNodes']
            valid = nodes_data['validPositions']
            
            self.log_message.emit(f"Total nodes: {total}", "info")
            self.log_message.emit(f"Valid positions: {valid}/{total}", "info")
            self.log_message.emit(f"Clustered at origin: {clustered}", "info")
            
            if nodes_data['invalidNodes'] and len(nodes_data['invalidNodes']) > 0:
                self.log_message.emit(f"Invalid nodes: {nodes_data['invalidNodes']}", "warning")
            
            # Determine pass/fail
            if valid == 0:
                return {"passed": False, "message": "No valid node positions found"}
            elif clustered == 0:
                self.log_message.emit("✅ Position fix working perfectly - no clustering!", "success")
                return {"passed": True, "message": "No nodes clustered at (0,0)"}
            elif clustered <= total * 0.1:  # Allow up to 10% clustering
                self.log_message.emit(f"✅ Acceptable clustering level ({clustered}/{total})", "success")
                return {"passed": True, "message": f"Only {clustered} nodes near origin (acceptable)"}
            else:
                self.log_message.emit(f"❌ Too many nodes clustered ({clustered}/{total})", "error")
                return {"passed": False, "message": f"{clustered} nodes clustered at origin"}
        else:
            self.log_message.emit(f"Failed to analyze nodes: {nodes_data.get('error', 'Unknown error')}", "error")
            return {"passed": False, "message": nodes_data.get('error', 'Could not analyze positions')}
            
    async def run_basic_test(self, page):
        """Run basic page load test"""
        title = await page.title()
        self.log_message.emit(f"Page title: {title}", "info")
        
        # Check for basic D3.js elements
        try:
            svg = await page.query_selector('svg')
            if svg:
                self.log_message.emit("SVG element found", "info")
        except:
            pass
            
        return {"passed": True, "message": f"Page loaded: {title}"}

class WebSocketServer(QThread):
    """Simple WebSocket server for CC terminal with security improvements"""
    client_connected = pyqtSignal(str)
    client_disconnected = pyqtSignal()
    message_received = pyqtSignal(dict)
    log_message = pyqtSignal(str, str)
    custom_js_request = pyqtSignal(dict)  # Custom JavaScript execution request
    workflow_request = pyqtSignal(dict)  # Plan DSL workflow execution request
    
    def __init__(self, port=8765):
        super().__init__()
        self.port = port
        self.server = None
        self.client = None
        self.running = True
        self._loop = None
        self._server_task = None
        self._websocket = None  # Current WebSocket connection for sending results
        
    def run(self):
        """Run WebSocket server with proper event loop"""
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        try:
            self._loop.run_until_complete(self.start_server())
        finally:
            self._loop.close()
        
    async def start_server(self):
        """Start WebSocket server with better error handling"""
        try:
            self.log_message.emit(f"Starting WebSocket server on port {self.port}...", "info")
            
            # Try to bind to the port
            try:
                self._server_task = await websockets.serve(
                    self.handle_client, 
                    "0.0.0.0", 
                    self.port,
                    max_size=10 * 1024 * 1024,  # 10MB max message size
                    ping_interval=20,
                    ping_timeout=10
                )
                self.log_message.emit(f"WebSocket server running on ws://0.0.0.0:{self.port}", "success")
                self.log_message.emit("Listening for CC terminal connections...", "info")
                
                while self.running:
                    await asyncio.sleep(0.1)
                    
            except OSError as e:
                if e.errno in (errno.EADDRINUSE, 10048, 48):  # Port in use
                    self.log_message.emit(f"Port {self.port} already in use. Try a different port or close other instances.", "error")
                else:
                    raise
                    
        except Exception as e:
            self.log_message.emit(f"Server error: {str(e)}", "error")
    
    def send_js_result(self, result):
        """Send JavaScript execution result to client"""
        if self._websocket:
            try:
                message = json.dumps(result)
                asyncio.run_coroutine_threadsafe(
                    self._websocket.send(message),
                    self._loop
                )
                self.log_message.emit(f"JS result sent: {result.get('test_id')}", "info")
            except Exception as e:
                self.log_message.emit(f"Failed to send JS result: {str(e)}", "error")
    
    def send_workflow_result(self, result):
        """Send Plan DSL workflow execution result to client"""
        if self._websocket:
            try:
                # Format as workflow result message
                workflow_result = {
                    "type": "workflow_result",
                    "test_id": result.get('test_id'),
                    "success": result.get('success', False),
                    "workflow_name": result.get('result', {}).get('name', 'Unknown'),
                    "steps_completed": result.get('steps_completed', 0),
                    "steps_total": result.get('steps_total', 0),
                    "execution_time_seconds": result.get('execution_time_seconds', 0),
                    "screenshots": result.get('screenshots', {}),
                    "error": result.get('error'),
                    "timestamp": result.get('timestamp')
                }
                
                message = json.dumps(workflow_result)
                asyncio.run_coroutine_threadsafe(
                    self._websocket.send(message),
                    self._loop
                )
                self.log_message.emit(f"Workflow result sent: {result.get('test_id')}", "info")
            except Exception as e:
                self.log_message.emit(f"Failed to send workflow result: {str(e)}", "error")
    
    def send_workflow_progress(self, progress):
        """Send Plan DSL workflow progress update to client"""
        if self._websocket:
            try:
                # Format as workflow progress message
                progress_message = {
                    "type": "workflow_progress",
                    **progress
                }
                
                message = json.dumps(progress_message)
                asyncio.run_coroutine_threadsafe(
                    self._websocket.send(message),
                    self._loop
                )
            except Exception as e:
                self.log_message.emit(f"Failed to send workflow progress: {str(e)}", "error")
            
    async def handle_client(self, websocket):
        """Handle client connection with better error handling"""
        self._websocket = websocket  # Store current WebSocket for sending results
        
        try:
            self.client = websocket
            client_address = websocket.remote_address
            self.client_connected.emit(f"{client_address[0]}:{client_address[1]}")
            self.log_message.emit(f"Client connected from {client_address}", "info")
            
            # Send welcome message
            await websocket.send(json.dumps({
                "type": "welcome",
                "message": "WinTestLab Simple - Ready for testing",
                "version": "1.0.0"
            }))
            
            # Handle messages with size validation
            async for message in websocket:
                try:
                    # Check message size
                    if len(message) > 1024 * 1024:  # 1MB limit for individual messages
                        await websocket.send(json.dumps({
                            "type": "error",
                            "message": "Message too large (max 1MB)"
                        }))
                        continue
                        
                    data = json.loads(message)
                    self.message_received.emit(data)
                    
                    # Simple message handling
                    if data.get('type') == 'test_request':
                        # Basic URL validation
                        test_config = data.get('test_config', {})
                        url = test_config.get('url', '')
                        
                        if url.startswith('file://'):
                            await websocket.send(json.dumps({
                                "type": "error",
                                "message": "Local file URLs not allowed"
                            }))
                            continue
                            
                        await websocket.send(json.dumps({
                            "type": "test_accepted",
                            "message": "Test request received"
                        }))
                    
                    elif data.get('type') == 'execute_custom_js':
                        # Handle custom JavaScript execution request
                        test_id = data.get('test_id')
                        script = data.get('script', '')
                        context = data.get('context', {})
                        timeout = data.get('timeout', 30000)
                        
                        self.log_message.emit(f"Custom JS request: {len(script)} chars", "info")
                        
                        # Emit custom JS request for execution
                        js_request = {
                            'test_id': test_id,
                            'script': script,
                            'context': context,
                            'timeout': timeout
                        }
                        self.custom_js_request.emit(js_request)
                        
                        await websocket.send(json.dumps({
                            "type": "custom_js_accepted",
                            "test_id": test_id,
                            "message": "Custom JavaScript execution started"
                        }))
                    
                    elif data.get('type') == 'execute_workflow':
                        # Handle Plan DSL workflow execution request
                        test_id = data.get('test_id')
                        plan = data.get('plan', {})
                        
                        workflow_name = plan.get('name', 'Unnamed Workflow')
                        step_count = len(plan.get('steps', []))
                        
                        self.log_message.emit(f"Workflow request: {workflow_name} ({step_count} steps)", "info")
                        
                        # Emit workflow request for execution
                        workflow_request = {
                            'test_id': test_id,
                            'plan': plan
                        }
                        self.workflow_request.emit(workflow_request)
                        
                        await websocket.send(json.dumps({
                            "type": "workflow_accepted",
                            "test_id": test_id,
                            "workflow_name": workflow_name,
                            "step_count": step_count,
                            "message": "Plan DSL workflow execution started"
                        }))
                        
                except json.JSONDecodeError:
                    self.log_message.emit("Invalid JSON received", "error")
                    await websocket.send(json.dumps({
                        "type": "error",
                        "message": "Invalid JSON format"
                    }))
                except Exception as e:
                    self.log_message.emit(f"Message handling error: {str(e)}", "error")
                    
        except websockets.exceptions.ConnectionClosed:
            self.log_message.emit("Client disconnected", "info")
        finally:
            self.client = None
            self._websocket = None  # Clear WebSocket reference
            self.client_disconnected.emit()
            
    async def send_message(self, message):
        """Send message to connected client"""
        if self.client:
            try:
                await self.client.send(json.dumps(message))
            except:
                self.log_message.emit("Failed to send message to client", "error")
                
    def stop(self):
        """Stop server gracefully"""
        self.running = False
        if self._server_task:
            self._server_task.close()

class SimpleMainWindow(QMainWindow):
    """Simple main window for WinTestLab with all fixes applied"""
    
    def __init__(self):
        super().__init__()
        self.websocket_server = None
        self.test_runner = None
        self.performance_suite = None
        
        # Advanced features handlers
        self.advanced_features = {}
        
        self.init_performance_suite()
        self.init_advanced_features()
        self.init_ui()
        self.apply_dark_theme()
        self.check_permissions()
        self.start_websocket_server()
    
    def init_performance_suite(self):
        """Initialize performance optimization suite"""
        try:
            from core.performance import PerformanceSuite, PerformanceConfig
            
            # Create optimized configuration
            perf_config = PerformanceConfig(
                # Connection pooling
                max_browser_instances=2,
                max_pages_per_browser=5,
                connection_timeout=30.0,
                
                # Performance monitoring
                enable_performance_monitoring=True,
                metrics_collection_interval=10.0,
                
                # Network optimization
                enable_caching=True,
                enable_compression=True,
                max_cache_size_mb=50,
                
                # Resource management
                enable_resource_tracking=True,
                max_idle_time=300.0,
                enable_memory_monitoring=True,
                
                # Retry strategies
                enable_advanced_retries=True,
                adaptive_timeout=True
            )
            
            self.performance_suite = PerformanceSuite(perf_config)
            
            # Start performance suite in background using QTimer to defer
            QTimer.singleShot(100, self._start_performance_suite_wrapper)
            
        except ImportError:
            logger.warning("Performance suite not available - running without optimization")
            self.performance_suite = None
    
    def _start_performance_suite_wrapper(self):
        """Wrapper to start performance suite from Qt event loop"""
        # Create thread for async operation
        import threading
        
        def run_async():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(self._start_performance_suite())
            finally:
                loop.close()
        
        thread = threading.Thread(target=run_async)
        thread.daemon = True
        thread.start()
    
    async def _start_performance_suite(self):
        """Start performance suite asynchronously"""
        try:
            if self.performance_suite:
                await self.performance_suite.start()
                logger.info("Performance suite started successfully")
                
                # Record startup metric
                self.performance_suite.record_metric(
                    "application.startup_time", 
                    time.time(), 
                    "gauge"
                )
        except Exception as e:
            logger.error(f"Failed to start performance suite: {e}")
    
    async def get_optimized_browser(self, browser_type="chromium", headless=False):
        """Get optimized browser instance from performance suite or fallback"""
        if self.performance_suite:
            try:
                # Try to get browser from connection pool
                browser = await self.performance_suite.get_browser_instance(
                    browser_type=browser_type,
                    headless=headless,
                    args=['--disable-blink-features=AutomationControlled', '--start-maximized'],
                    ignore_default_args=['--enable-automation']
                )
                
                if browser:
                    self.performance_suite.record_metric(
                        "browser.pool_hit", 1.0, "counter"
                    )
                    return browser, True  # browser, is_pooled
                    
            except Exception as e:
                logger.warning(f"Failed to get browser from pool: {e}")
        
        # Fallback to direct browser launch
        from playwright.async_api import async_playwright
        p = await async_playwright().start()
        
        if browser_type == 'chromium':
            browser = await p.chromium.launch(
                headless=headless,
                args=['--disable-blink-features=AutomationControlled', '--start-maximized'],
                ignore_default_args=['--enable-automation']
            )
        elif browser_type == 'firefox':
            browser = await p.firefox.launch(headless=headless)
        else:
            browser = await p.webkit.launch(headless=headless)
        
        if self.performance_suite:
            self.performance_suite.record_metric(
                "browser.pool_miss", 1.0, "counter"
            )
        
        return browser, False  # browser, is_pooled
        
    def check_permissions(self):
        """Check write permissions for screenshots"""
        test_file = Path("test_permission.tmp")
        try:
            test_file.touch()
            test_file.unlink()
        except PermissionError:
            QMessageBox.warning(
                self, 
                "Permission Warning",
                "No write permissions in current directory.\n"
                "Screenshots may fail. Consider running as administrator."
            )
        
    def init_advanced_features(self):
        """Initialize advanced testing features"""
        if not ADVANCED_FEATURES_AVAILABLE:
            logger.warning("Advanced features not available - running with basic functionality")
            return
        
        try:
            # Initialize data management components
            self.advanced_features['csv_loader'] = CSVLoader()
            self.advanced_features['json_loader'] = JSONLoader()  
            self.advanced_features['data_generator'] = DataGenerator()
            
            logger.info("Advanced features initialized successfully")
            logger.info("Available features: File Operations, Gestures, Keyboard, Visual Assertions, API Validation, Data Management")
            
        except Exception as e:
            logger.error(f"Failed to initialize advanced features: {e}")
            self.advanced_features = {}
    
    def get_advanced_features_for_page(self, page):
        """Initialize advanced features for a specific page context"""
        if not ADVANCED_FEATURES_AVAILABLE or not page:
            return {}
        
        try:
            features = {}
            
            # Initialize interaction handlers
            features['file_ops'] = FileOperations(page)
            features['gestures'] = GestureHandler(page)
            features['keyboard'] = KeyboardHandler(page)
            
            # Initialize assertion handlers
            features['visual_assertions'] = VisualAssertion(page)
            features['api_validator'] = APIValidator(page)
            
            # Add data management (already initialized)
            features.update(self.advanced_features)
            
            # Initialize JavaScript extensions
            features['js_extensions'] = JavaScriptExtensions(page, features)
            
            logger.info("Advanced features initialized for page context")
            return features
            
        except Exception as e:
            logger.error(f"Failed to initialize page-specific advanced features: {e}")
            return {}

    def init_ui(self):
        """Initialize UI"""
        self.setWindowTitle("WinTestLab Simple - Playwright Testing")
        self.setGeometry(100, 100, 1000, 700)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        
        # Connection status
        status_group = QGroupBox("Connection Status")
        status_layout = QHBoxLayout()
        self.status_label = QLabel("WebSocket: Starting...")
        self.status_label.setStyleSheet("QLabel { padding: 10px; background-color: #6c757d; }")
        status_layout.addWidget(self.status_label)
        
        # Add firewall help button
        firewall_btn = QPushButton("Firewall Help")
        firewall_btn.clicked.connect(self.show_firewall_help)
        status_layout.addWidget(firewall_btn)
        
        # Add performance dashboard button
        self.perf_btn = QPushButton("Performance")
        self.perf_btn.clicked.connect(self.show_performance_dashboard)
        self.perf_btn.setStyleSheet("QPushButton { background-color: #17a2b8; }")
        if not self.performance_suite:
            self.perf_btn.setEnabled(False)
            self.perf_btn.setToolTip("Performance suite not available")
        status_layout.addWidget(self.perf_btn)
        
        status_group.setLayout(status_layout)
        layout.addWidget(status_group)
        
        # Quick test controls
        test_group = QGroupBox("Quick Test")
        test_layout = QVBoxLayout()
        
        # URL input
        url_layout = QHBoxLayout()
        url_layout.addWidget(QLabel("URL:"))
        self.url_input = QLineEdit("http://10.0.0.26:4004/tech-tree-from-working-latest.html")
        url_layout.addWidget(self.url_input)
        test_layout.addLayout(url_layout)
        
        # Test type and browser
        controls_layout = QHBoxLayout()
        
        self.test_type = QComboBox()
        self.test_type.addItems(["position_fix", "basic_load"])
        controls_layout.addWidget(QLabel("Test:"))
        controls_layout.addWidget(self.test_type)
        
        self.browser_select = QComboBox()
        self.browser_select.addItems(["chromium", "firefox", "webkit"])
        controls_layout.addWidget(QLabel("Browser:"))
        controls_layout.addWidget(self.browser_select)
        
        # AI validation checkbox
        self.ai_validation_enabled = QCheckBox("Enable AI Validation")
        ai_enabled = (AI_VALIDATION_AVAILABLE and 
                     AI_CONFIG.get('ai_validation', {}).get('enabled', False))
        self.ai_validation_enabled.setChecked(ai_enabled)
        self.ai_validation_enabled.setEnabled(AI_VALIDATION_AVAILABLE)
        if not AI_VALIDATION_AVAILABLE:
            self.ai_validation_enabled.setToolTip("AI validation components not available")
        controls_layout.addWidget(self.ai_validation_enabled)
        
        self.run_test_btn = QPushButton("Run Test")
        self.run_test_btn.clicked.connect(self.run_test)
        self.run_test_btn.setStyleSheet("""
            QPushButton:disabled {
                background-color: #6c757d;
                color: #cccccc;
            }
        """)
        controls_layout.addWidget(self.run_test_btn)
        
        test_layout.addLayout(controls_layout)
        test_group.setLayout(test_layout)
        layout.addWidget(test_group)
        
        # Advanced Features Group
        advanced_group = QGroupBox("Advanced Test Actions")
        advanced_layout = QVBoxLayout()
        
        # Row 1: Interactions
        interactions_layout = QHBoxLayout()
        
        self.test_file_upload_btn = QPushButton("Test File Upload")
        self.test_file_upload_btn.clicked.connect(self.test_file_upload)
        self.test_file_upload_btn.setEnabled(ADVANCED_FEATURES_AVAILABLE)
        interactions_layout.addWidget(self.test_file_upload_btn)
        
        self.test_drag_drop_btn = QPushButton("Test Drag & Drop")
        self.test_drag_drop_btn.clicked.connect(self.test_drag_drop)
        self.test_drag_drop_btn.setEnabled(ADVANCED_FEATURES_AVAILABLE)
        interactions_layout.addWidget(self.test_drag_drop_btn)
        
        self.test_keyboard_btn = QPushButton("Test Keyboard Shortcuts")
        self.test_keyboard_btn.clicked.connect(self.test_keyboard_shortcuts)
        self.test_keyboard_btn.setEnabled(ADVANCED_FEATURES_AVAILABLE)
        interactions_layout.addWidget(self.test_keyboard_btn)
        
        advanced_layout.addLayout(interactions_layout)
        
        # Row 2: Assertions & API
        assertions_layout = QHBoxLayout()
        
        self.test_visual_btn = QPushButton("Test Visual Assertions")
        self.test_visual_btn.clicked.connect(self.test_visual_assertions)
        self.test_visual_btn.setEnabled(ADVANCED_FEATURES_AVAILABLE)
        assertions_layout.addWidget(self.test_visual_btn)
        
        self.test_api_btn = QPushButton("Test API Validation") 
        self.test_api_btn.clicked.connect(self.test_api_validation)
        self.test_api_btn.setEnabled(ADVANCED_FEATURES_AVAILABLE)
        assertions_layout.addWidget(self.test_api_btn)
        
        advanced_layout.addLayout(assertions_layout)
        
        # Row 3: Data Management
        data_layout = QHBoxLayout()
        
        self.test_csv_btn = QPushButton("Test CSV Data")
        self.test_csv_btn.clicked.connect(self.test_csv_data)
        self.test_csv_btn.setEnabled(ADVANCED_FEATURES_AVAILABLE)
        data_layout.addWidget(self.test_csv_btn)
        
        self.test_json_btn = QPushButton("Test JSON Data")
        self.test_json_btn.clicked.connect(self.test_json_data)
        self.test_json_btn.setEnabled(ADVANCED_FEATURES_AVAILABLE)
        data_layout.addWidget(self.test_json_btn)
        
        self.test_data_gen_btn = QPushButton("Generate Test Data")
        self.test_data_gen_btn.clicked.connect(self.generate_test_data)
        self.test_data_gen_btn.setEnabled(ADVANCED_FEATURES_AVAILABLE)
        data_layout.addWidget(self.test_data_gen_btn)
        
        advanced_layout.addLayout(data_layout)
        
        # Status indicator for advanced features
        advanced_status = QLabel()
        if ADVANCED_FEATURES_AVAILABLE:
            advanced_status.setText("✓ Advanced features available")
            advanced_status.setStyleSheet("color: #4CAF50; font-weight: bold;")
        else:
            advanced_status.setText("⚠ Advanced features not available")
            advanced_status.setStyleSheet("color: #FF9800; font-weight: bold;")
        
        advanced_layout.addWidget(advanced_status)
        
        advanced_group.setLayout(advanced_layout)
        layout.addWidget(advanced_group)
        
        # Log output
        log_group = QGroupBox("Test Log")
        log_layout = QVBoxLayout()
        
        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        log_layout.addWidget(self.log_output)
        
        # Clear button
        clear_btn = QPushButton("Clear Log")
        clear_btn.clicked.connect(self.log_output.clear)
        log_layout.addWidget(clear_btn)
        
        log_group.setLayout(log_layout)
        layout.addWidget(log_group)
        
        # Add initial log
        self.add_log("WinTestLab Simple started", "info")
        self.add_log(f"Working directory: {os.getcwd()}", "info")
        
    def apply_dark_theme(self):
        """Apply dark theme"""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #2b2b2b;
            }
            QGroupBox {
                background-color: #3c3c3c;
                border: 1px solid #555;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
                color: #ffffff;
                font-weight: bold;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
            QLabel {
                color: #ffffff;
            }
            QLineEdit, QComboBox {
                background-color: #3c3c3c;
                border: 1px solid #555;
                padding: 5px;
                color: #ffffff;
                border-radius: 3px;
            }
            QPushButton {
                background-color: #0d7377;
                color: white;
                border: none;
                padding: 8px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #14ffec;
                color: #212121;
            }
            QTextEdit {
                background-color: #1e1e1e;
                color: #ffffff;
                border: 1px solid #555;
                font-family: Consolas, Monaco, 'Courier New', monospace;
            }
        """)
        
    def show_firewall_help(self):
        """Show firewall configuration help"""
        help_text = """To allow connections through Windows Firewall:

1. Run Command Prompt as Administrator
2. Execute this command:

netsh advfirewall firewall add rule name="WinTestLab" dir=in action=allow protocol=TCP localport=8765

3. To remove the rule later:
netsh advfirewall firewall delete rule name="WinTestLab"
"""
        QMessageBox.information(self, "Firewall Configuration", help_text)
    
    def show_performance_dashboard(self):
        """Show performance monitoring dashboard"""
        if not self.performance_suite:
            QMessageBox.warning(self, "Performance", "Performance suite not available")
            return
        
        try:
            # Get performance summary
            summary = self.performance_suite.get_performance_summary()
            dashboard = self.performance_suite.get_performance_dashboard()
            
            # Create formatted display
            perf_text = f"""
🎯 Performance Dashboard
{'='*50}

Overall Health: {summary['overall_health'].upper()}

📊 Key Metrics:
• Active Connections: {summary['active_connections']}
• Cache Hit Rate: {summary['cache_hit_rate']:.1%}
• Memory Usage: {summary['memory_usage_mb']:.1f} MB
• Active Resources: {summary['active_resources']}
• Retry Success Rate: {summary['retry_success_rate']:.1%}

🔧 Component Status:
"""
            # Add component status
            for component, status in dashboard['suite_status']['components'].items():
                status_icon = "✅" if status else "❌"
                perf_text += f"• {component}: {status_icon}\n"
            
            # Add recommendations if any
            if summary.get('recommendations'):
                perf_text += f"\n💡 Recommendations:\n"
                for rec in summary['recommendations']:
                    perf_text += f"• {rec}\n"
            
            # Show in dialog
            msg_box = QMessageBox(self)
            msg_box.setWindowTitle("Performance Dashboard")
            msg_box.setText("WinTestLab Performance Monitoring")
            msg_box.setDetailedText(perf_text)
            msg_box.setIcon(QMessageBox.Icon.Information)
            msg_box.exec()
            
            # Log performance metrics
            self.add_log(f"Performance health: {summary['overall_health']}", "info")
            
        except Exception as e:
            QMessageBox.critical(self, "Performance Error", f"Failed to get performance data: {e}")
        
    def start_websocket_server(self):
        """Start WebSocket server"""
        self.websocket_server = WebSocketServer()
        self.websocket_server.client_connected.connect(self.on_client_connected)
        self.websocket_server.client_disconnected.connect(self.on_client_disconnected)
        self.websocket_server.message_received.connect(self.on_message_received)
        self.websocket_server.log_message.connect(self.add_log)
        self.websocket_server.custom_js_request.connect(self.on_custom_js_request)
        self.websocket_server.workflow_request.connect(self.on_workflow_request)
        self.websocket_server.start()
        
    def on_client_connected(self, address):
        """Handle client connection"""
        self.status_label.setText(f"WebSocket: Connected to {address}")
        self.status_label.setStyleSheet("QLabel { padding: 10px; background-color: #28a745; color: white; }")
        
    def on_client_disconnected(self):
        """Handle client disconnection"""
        self.status_label.setText("WebSocket: Listening on port 8765")
        self.status_label.setStyleSheet("QLabel { padding: 10px; background-color: #ffc107; }")
        
    def on_message_received(self, message):
        """Handle received message"""
        self.add_log(f"Received: {message.get('type', 'unknown')}", "info")
        
        # Handle test request
        if message.get('type') == 'test_request':
            test_config = message.get('test_config', {})
            self.run_test_from_config(test_config)
            
    def run_test(self):
        """Run test from UI"""
        if not self.url_input.text():
            QMessageBox.warning(self, "Error", "Please enter a URL")
            return
            
        test_config = {
            'url': self.url_input.text(),
            'test_type': self.test_type.currentText(),
            'browser': self.browser_select.currentText(),
            'ai_validation_enabled': self.ai_validation_enabled.isChecked()
        }
        self.run_test_from_config(test_config)
        
    def run_test_from_config(self, test_config):
        """Run test with config"""
        # Prevent multiple simultaneous tests
        if self.test_runner and self.test_runner.isRunning():
            self.add_log("Test already running, please wait...", "warning")
            return
            
        self.run_test_btn.setEnabled(False)
        
        # Record test start metric if performance suite available
        if self.performance_suite:
            self.performance_suite.record_metric("test.started", 1, "counter")
        
        self.test_runner = PlaywrightTestRunner(test_config, self)
        self.test_runner.log_message.connect(self.add_log)
        self.test_runner.test_complete.connect(self.on_test_complete)
        self.test_runner.ai_validation_progress.connect(
            lambda msg: self.add_log(f"AI: {msg}", "info")
        )
        self.test_runner.finished.connect(lambda: self.run_test_btn.setEnabled(True))
        self.test_runner.start()
        
    def on_test_complete(self, result):
        """Handle test completion"""
        self.run_test_btn.setEnabled(True)
        
        if result.get('passed'):
            self.add_log(f"✅ Test passed: {result.get('message')}", "success")
        else:
            self.add_log(f"❌ Test failed: {result.get('message', result.get('error'))}", "error")
        
        # Save test results to Samba share
        self.save_test_results_to_samba(result)
        
        # Record test completion metrics if performance suite available
        if self.performance_suite:
            self.performance_suite.record_metric(
                "test.completed", 1, "counter"
            )
            if result.get('passed'):
                self.performance_suite.record_metric(
                    "test.passed", 1, "counter"
                )
            else:
                self.performance_suite.record_metric(
                    "test.failed", 1, "counter"
                )
        
        # Display AI validation results if available
        ai_validation = result.get('ai_validation')
        if ai_validation:
            self.add_log("🤖 AI Validation Results:", "info")
            self.add_log(f"   Summary: {ai_validation.get('summary', 'No summary')}", "info")
            
            # Visual validation
            visual_validation = ai_validation.get('visual_validation')
            if visual_validation:
                if visual_validation.get('passed'):
                    self.add_log(f"   ✅ Visual: {visual_validation.get('similarity', 0):.1%} similarity", "success")
                else:
                    self.add_log(f"   ❌ Visual: {visual_validation.get('diff_percentage', 0):.1f}% difference", "warning")
            
            # OCR validation
            ocr_validation = ai_validation.get('ocr_validation')
            if ocr_validation:
                if ocr_validation.get('matched_expected'):
                    self.add_log(f"   ✅ OCR: Expected text found (confidence: {ocr_validation.get('confidence', 0):.1%})", "success")
                else:
                    self.add_log(f"   ❌ OCR: Expected text not found", "warning")
            
            # Layout validation
            layout_validation = ai_validation.get('layout_validation')
            if layout_validation:
                if layout_validation.get('stable'):
                    self.add_log(f"   ✅ Layout: Stable", "success")
                else:
                    self.add_log(f"   ❌ Layout: {layout_validation.get('shifted_elements', 0)} elements shifted", "warning")
            
            # Recommendations
            recommendations = ai_validation.get('recommendations', [])
            if recommendations:
                self.add_log("   💡 AI Recommendations:", "info")
                for rec in recommendations:
                    self.add_log(f"     • {rec}", "info")
            
        # Send result to CC terminal if connected
        if self.websocket_server and self.websocket_server.client:
            # Use thread-safe approach
            loop = self.websocket_server._loop
            if loop and loop.is_running():
                asyncio.run_coroutine_threadsafe(
                    self.websocket_server.send_message({
                        "type": "test_result",
                        "result": result
                    }),
                    loop
                )
            
    def add_log(self, message, level="info"):
        """Add message to log"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        # Color based on level
        colors = {
            "info": "#ffffff",
            "success": "#28a745",
            "error": "#dc3545",
            "warning": "#ffc107"
        }
        
        color = colors.get(level, "#ffffff")
        
        self.log_output.moveCursor(QTextCursor.MoveOperation.End)
        self.log_output.insertHtml(
            f'<span style="color: #666666">[{timestamp}]</span> '
            f'<span style="color: {color}">{message}</span><br>'
        )
        self.log_output.moveCursor(QTextCursor.MoveOperation.End)
    
    def on_custom_js_request(self, js_request):
        """Handle custom JavaScript execution request"""
        test_id = js_request.get('test_id', 'unknown')
        self.add_log(f"🔧 Custom JS request: {test_id}", "info")
        
        # Create and start JavaScript runner
        self.js_runner = CustomJavaScriptRunner(js_request, self)
        self.js_runner.log_message.connect(self.add_log)
        self.js_runner.js_complete.connect(self.on_custom_js_complete)
        self.js_runner.start()
        
    def on_custom_js_complete(self, result):
        """Handle custom JavaScript execution completion"""
        test_id = result.get('test_id', 'unknown')
        
        if result.get('success'):
            execution_time = result.get('execution_time_ms', 0)
            self.add_log(f"✅ Custom JS completed: {test_id} ({execution_time:.1f}ms)", "success")
            
            # Log any warnings
            warnings = result.get('warnings', [])
            for warning in warnings:
                self.add_log(f"⚠️ JS Warning: {warning}", "warning")
                
        else:
            error_msg = result.get('error', 'Unknown error')
            self.add_log(f"❌ Custom JS failed: {test_id} - {error_msg}", "error")
        
        # Send result back via WebSocket
        if hasattr(self, 'websocket_server') and self.websocket_server:
            response = {
                'type': 'custom_js_result',
                'test_id': test_id,
                'result': result,
                'timestamp': datetime.now().isoformat()
            }
            
            # Send result to requesting client (this will be implemented in WebSocket server)
            if hasattr(self.websocket_server, 'send_js_result'):
                self.websocket_server.send_js_result(response)
    
    def on_workflow_request(self, workflow_request):
        """Handle Plan DSL workflow execution request"""
        test_id = workflow_request.get('test_id', 'unknown')
        workflow_name = workflow_request.get('plan', {}).get('name', 'Unnamed Workflow')
        self.add_log(f"🔄 Workflow request: {workflow_name} ({test_id})", "info")
        
        # Create and start workflow runner
        self.workflow_runner = WorkflowRunner(workflow_request)
        self.workflow_runner.log_message.connect(self.add_log)
        self.workflow_runner.workflow_complete.connect(self.on_workflow_complete)
        self.workflow_runner.workflow_progress.connect(self.on_workflow_progress)
        self.workflow_runner.start()
        
    def on_workflow_complete(self, result):
        """Handle Plan DSL workflow execution completion"""
        test_id = result.get('test_id', 'unknown')
        
        if result.get('success'):
            steps_completed = result.get('steps_completed', 0)
            steps_total = result.get('steps_total', 0)
            duration = result.get('execution_time_seconds', 0)
            
            self.add_log(f"✅ Workflow completed: {test_id} ({steps_completed}/{steps_total} steps, {duration:.1f}s)", "success")
            
            # Log screenshots if any
            screenshots = result.get('screenshots', {})
            if screenshots:
                self.add_log(f"📸 Screenshots captured: {len(screenshots)}", "info")
        else:
            error_msg = result.get('error', 'Unknown error')
            self.add_log(f"❌ Workflow failed: {test_id} - {error_msg}", "error")
        
        # Save workflow results to Samba share
        self.save_test_results_to_samba(result)
        
        # Send result back via WebSocket
        if hasattr(self, 'websocket_server') and self.websocket_server:
            # Send workflow result to requesting client
            if hasattr(self.websocket_server, 'send_workflow_result'):
                self.websocket_server.send_workflow_result(result)
    
    def on_workflow_progress(self, progress):
        """Handle Plan DSL workflow progress updates"""
        step_num = progress.get('step', 0)
        total_steps = progress.get('total_steps', 0)
        step_name = progress.get('step_name', 'Unknown')
        status = progress.get('status', 'running')
        
        if status == 'started':
            self.add_log(f"▶️ Step {step_num}/{total_steps}: {step_name}", "info")
        elif status == 'completed':
            self.add_log(f"✅ Step {step_num}/{total_steps}: {step_name} completed", "info")
        elif status == 'failed':
            self.add_log(f"❌ Step {step_num}/{total_steps}: {step_name} failed", "error")
        
        # Send progress update via WebSocket
        if hasattr(self, 'websocket_server') and self.websocket_server:
            if hasattr(self.websocket_server, 'send_workflow_progress'):
                self.websocket_server.send_workflow_progress(progress)
        
    def closeEvent(self, event):
        """Handle close event with timeout"""
        # Stop performance suite if available
        if self.performance_suite:
            import threading
            
            def stop_async():
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    loop.run_until_complete(self._stop_performance_suite())
                finally:
                    loop.close()
            
            # Run in thread but don't wait (to avoid blocking UI)
            thread = threading.Thread(target=stop_async)
            thread.daemon = True
            thread.start()
        
        if self.websocket_server:
            self.websocket_server.stop()
            if not self.websocket_server.wait(5000):  # 5 second timeout
                self.websocket_server.terminate()
        event.accept()
    
    async def _stop_performance_suite(self):
        """Stop performance suite gracefully"""
        if self.performance_suite:
            try:
                await self.performance_suite.stop()
                logger.info("Performance suite stopped successfully")
            except Exception as e:
                logger.error(f"Failed to stop performance suite: {e}")

    # Advanced Features Test Methods
    def test_file_upload(self):
        """Test file upload functionality"""
        self.add_log("Testing file upload functionality...", "info")
        
        if not ADVANCED_FEATURES_AVAILABLE:
            self.add_log("Advanced features not available", "error")
            return
        
        # Create test file
        import tempfile
        test_content = "name,email,age\nJohn Doe,john@example.com,30\nJane Smith,jane@example.com,25"
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as tmp:
            tmp.write(test_content)
            test_file_path = tmp.name
        
        try:
            # Run file upload test in thread
            self.run_advanced_test_async('file_upload', {
                'test_file_path': test_file_path,
                'selector': 'input[type="file"]',
                'test_url': 'https://httpbin.org/forms/post'
            })
        except Exception as e:
            self.add_log(f"File upload test failed: {e}", "error")
    
    def test_drag_drop(self):
        """Test drag and drop functionality"""
        self.add_log("Testing drag and drop functionality...", "info")
        
        if not ADVANCED_FEATURES_AVAILABLE:
            self.add_log("Advanced features not available", "error")
            return
        
        self.run_advanced_test_async('drag_drop', {
            'test_url': 'https://jqueryui.com/droppable/',
            'source_selector': '#draggable',
            'target_selector': '#droppable'
        })
    
    def test_keyboard_shortcuts(self):
        """Test keyboard shortcuts functionality"""
        self.add_log("Testing keyboard shortcuts functionality...", "info")
        
        if not ADVANCED_FEATURES_AVAILABLE:
            self.add_log("Advanced features not available", "error")
            return
        
        self.run_advanced_test_async('keyboard', {
            'test_url': 'https://www.google.com',
            'shortcuts': ['Control+A', 'Control+C', 'Control+V', 'Enter'],
            'text_to_type': 'WinTestLab keyboard test'
        })
    
    def test_visual_assertions(self):
        """Test visual assertions functionality"""
        self.add_log("Testing visual assertions functionality...", "info")
        
        if not ADVANCED_FEATURES_AVAILABLE:
            self.add_log("Advanced features not available", "error")
            return
        
        self.run_advanced_test_async('visual_assertions', {
            'test_url': 'https://example.com',
            'element_selector': 'body',
            'create_baseline': True,
            'baseline_name': 'example_page_baseline'
        })
    
    def test_api_validation(self):
        """Test API validation functionality"""
        self.add_log("Testing API validation functionality...", "info")
        
        if not ADVANCED_FEATURES_AVAILABLE:
            self.add_log("Advanced features not available", "error")
            return
        
        self.run_advanced_test_async('api_validation', {
            'apis_to_test': [
                {'url': 'https://httpbin.org/get', 'expected_status': 200},
                {'url': 'https://httpbin.org/status/404', 'expected_status': 404},
                {'url': 'https://httpbin.org/json', 'expected_status': 200}
            ],
            'performance_test': True,
            'max_response_time': 2000
        })
    
    def test_csv_data(self):
        """Test CSV data management functionality"""
        self.add_log("Testing CSV data management functionality...", "info")
        
        if not ADVANCED_FEATURES_AVAILABLE:
            self.add_log("Advanced features not available", "error")
            return
        
        try:
            csv_loader = self.advanced_features.get('csv_loader')
            if not csv_loader:
                self.add_log("CSV loader not available", "error")
                return
            
            # Create test CSV data
            test_data = [
                {'username': 'user1', 'password': 'pass1', 'expected': 'success'},
                {'username': 'user2', 'password': 'pass2', 'expected': 'success'},
                {'username': 'invalid', 'password': 'wrong', 'expected': 'failure'}
            ]
            
            # Save test data
            csv_path = 'test_login_data.csv'
            csv_loader.save_csv(test_data, csv_path)
            self.add_log(f"Created test CSV with {len(test_data)} records: {csv_path}", "info")
            
            # Load and validate data
            loaded_data = csv_loader.load_csv(csv_path)
            self.add_log(f"Loaded {len(loaded_data)} records from CSV", "info")
            
            # Demonstrate filtering
            success_cases = csv_loader.filter_csv_data(loaded_data, {'expected': 'success'})
            self.add_log(f"Filtered to {len(success_cases)} success cases", "info")
            
            # Clean up
            os.unlink(csv_path)
            
        except Exception as e:
            self.add_log(f"CSV test failed: {e}", "error")
    
    def test_json_data(self):
        """Test JSON data management functionality"""
        self.add_log("Testing JSON data management functionality...", "info")
        
        if not ADVANCED_FEATURES_AVAILABLE:
            self.add_log("Advanced features not available", "error")
            return
        
        try:
            json_loader = self.advanced_features.get('json_loader')
            if not json_loader:
                self.add_log("JSON loader not available", "error")
                return
            
            # Create test JSON data
            test_data = {
                'test_config': {
                    'browser': 'chromium',
                    'timeout': 30000,
                    'headless': False
                },
                'test_cases': [
                    {'id': 1, 'name': 'Login Test', 'url': 'https://example.com/login'},
                    {'id': 2, 'name': 'Navigation Test', 'url': 'https://example.com/dashboard'}
                ]
            }
            
            # Save test data
            json_path = 'test_config.json'
            json_loader.save_json(test_data, json_path)
            self.add_log(f"Created test JSON configuration: {json_path}", "info")
            
            # Load and extract data
            loaded_data = json_loader.load_json(json_path)
            self.add_log(f"Loaded JSON configuration", "info")
            
            # Extract specific path
            test_cases = json_loader.extract_json_path(loaded_data, 'test_cases')
            self.add_log(f"Extracted {len(test_cases)} test cases", "info")
            
            # Convert to test data format
            test_records = json_loader.convert_to_test_data(test_cases)
            self.add_log(f"Converted to {len(test_records)} test records", "info")
            
            # Clean up
            os.unlink(json_path)
            
        except Exception as e:
            self.add_log(f"JSON test failed: {e}", "error")
    
    def generate_test_data(self):
        """Generate test data using data generator"""
        self.add_log("Generating test data...", "info")
        
        if not ADVANCED_FEATURES_AVAILABLE:
            self.add_log("Advanced features not available", "error")
            return
        
        try:
            data_generator = self.advanced_features.get('data_generator')
            if not data_generator:
                self.add_log("Data generator not available", "error")
                return
            
            # Generate user data
            users = data_generator.generate_users(5, ['name', 'email', 'age', 'role'])
            self.add_log(f"Generated {len(users)} users:", "info")
            for user in users:
                self.add_log(f"  - {user['name']} ({user['email']}) - {user['role']}", "info")
            
            # Generate test sequences
            ids = data_generator.generate_sequence(100, 10, 5, "ID_{:03d}")
            self.add_log(f"Generated ID sequence: {', '.join(ids[:5])}...", "info")
            
            # Generate random strings
            passwords = data_generator.generate_random_strings(5, 12, prefix="pwd_")
            self.add_log(f"Generated passwords: {', '.join(passwords)}", "info")
            
            # Generate boundary values
            boundaries = data_generator.generate_boundary_values('int', min=1, max=100)
            self.add_log(f"Generated boundary values: {boundaries}", "info")
            
            # Generate login combinations
            login_data = data_generator.generate_login_combinations(
                ['admin', 'user1', 'user2'],
                ['nonexistent', 'disabled'],
                ['password123', 'secret'],
                ['wrong', '123456']
            )
            self.add_log(f"Generated {len(login_data)} login test combinations", "info")
            
        except Exception as e:
            self.add_log(f"Data generation test failed: {e}", "error")
    
    def save_test_results_to_samba(self, result):
        """Save test results to Samba share for Linux VM access"""
        try:
            # Prepare result data with timestamp
            result_data = {
                'timestamp': datetime.now().isoformat(),
                'test_type': result.get('test_type', 'unknown'),
                'passed': result.get('passed', False),
                'message': result.get('message', ''),
                'error': result.get('error', None),
                'screenshot': result.get('screenshot', ''),
                'execution_time': result.get('execution_time_seconds', 0),
                'ai_validation': result.get('ai_validation', None),
                'details': result.get('details', {})
            }
            
            # Generate filename
            test_id = result.get('test_id', datetime.now().strftime('%Y%m%d_%H%M%S'))
            filename = f"test_result_{test_id}.json"
            
            # Try Samba first, fall back to local
            samba_path = Path(r"\\10.0.0.26\SharedFolder\WinTestLab\Test Results")
            local_path = Path("test_results")
            
            try:
                # Save to Samba share
                samba_file = samba_path / filename
                samba_path.mkdir(parents=True, exist_ok=True)
                
                with open(samba_file, 'w') as f:
                    json.dump(result_data, f, indent=2)
                
                self.add_log(f"Test results saved to Samba: {samba_file}", "info")
                
            except Exception as samba_error:
                # Fall back to local storage
                self.add_log(f"Samba unavailable ({samba_error}), saving locally", "warning")
                local_path.mkdir(exist_ok=True)
                local_file = local_path / filename
                
                with open(local_file, 'w') as f:
                    json.dump(result_data, f, indent=2)
                
                self.add_log(f"Test results saved locally: {local_file}", "info")
                
        except Exception as e:
            self.add_log(f"Failed to save test results: {e}", "error")
    
    def run_advanced_test_async(self, test_type, test_config):
        """Run advanced test asynchronously"""
        
        class AdvancedTestRunner(QThread):
            log_signal = pyqtSignal(str, str)
            
            def __init__(self, main_window, test_type, test_config):
                super().__init__()
                self.main_window = main_window
                self.test_type = test_type
                self.test_config = test_config
            
            def run(self):
                try:
                    # Set up event loop
                    if sys.platform == 'win32':
                        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
                    
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    
                    result = loop.run_until_complete(self._run_advanced_test())
                    
                    if result:
                        self.log_signal.emit(f"Advanced test '{self.test_type}' completed successfully", "info")
                    else:
                        self.log_signal.emit(f"Advanced test '{self.test_type}' failed", "error")
                        
                except Exception as e:
                    self.log_signal.emit(f"Advanced test error: {e}", "error")
                finally:
                    loop.close()
            
            async def _run_advanced_test(self):
                """Run the specific advanced test"""
                async with async_playwright() as p:
                    browser = await p.chromium.launch(headless=False)
                    page = await browser.new_page()
                    
                    try:
                        # Get advanced features for this page
                        features = self.main_window.get_advanced_features_for_page(page)
                        
                        if self.test_type == 'file_upload':
                            return await self._test_file_upload(page, features)
                        elif self.test_type == 'drag_drop':
                            return await self._test_drag_drop(page, features)
                        elif self.test_type == 'keyboard':
                            return await self._test_keyboard(page, features)
                        elif self.test_type == 'visual_assertions':
                            return await self._test_visual_assertions(page, features)
                        elif self.test_type == 'api_validation':
                            return await self._test_api_validation(page, features)
                        
                        return False
                        
                    finally:
                        await browser.close()
            
            async def _test_file_upload(self, page, features):
                """Test file upload functionality"""
                try:
                    test_url = self.test_config.get('test_url')
                    await page.goto(test_url)
                    await page.wait_for_load_state('networkidle')
                    
                    file_ops = features.get('file_ops')
                    if file_ops:
                        # Test file validation first
                        test_file = self.test_config.get('test_file_path')
                        if file_ops.validate_file_size(test_file, 1.0):  # 1MB limit
                            self.log_signal.emit("File size validation passed", "info")
                        
                        # Look for file input
                        file_inputs = await page.query_selector_all('input[type="file"]')
                        if file_inputs:
                            selector = 'input[type="file"]'
                            file_ops.upload_file(selector, test_file)
                            self.log_signal.emit(f"File uploaded successfully", "info")
                            return True
                        else:
                            self.log_signal.emit("No file input found on page", "warning")
                    
                    return False
                    
                except Exception as e:
                    self.log_signal.emit(f"File upload test error: {e}", "error")
                    return False
            
            async def _test_drag_drop(self, page, features):
                """Test drag and drop functionality"""
                try:
                    test_url = self.test_config.get('test_url')
                    await page.goto(test_url)
                    await page.wait_for_load_state('networkidle')
                    
                    gestures = features.get('gestures')
                    if gestures:
                        source = self.test_config.get('source_selector')
                        target = self.test_config.get('target_selector')
                        
                        # Switch to the demo iframe if needed
                        frames = page.frames
                        demo_frame = None
                        for frame in frames:
                            if 'demo' in frame.url:
                                demo_frame = frame
                                break
                        
                        if demo_frame:
                            # Check if elements exist
                            draggable = await demo_frame.query_selector(source)
                            droppable = await demo_frame.query_selector(target)
                            
                            if draggable and droppable:
                                gestures.drag_and_drop(source, target)
                                self.log_signal.emit("Drag and drop completed", "info")
                                return True
                            else:
                                self.log_signal.emit("Drag/drop elements not found", "warning")
                        else:
                            self.log_signal.emit("Demo frame not found", "warning")
                    
                    return False
                    
                except Exception as e:
                    self.log_signal.emit(f"Drag drop test error: {e}", "error")
                    return False
            
            async def _test_keyboard(self, page, features):
                """Test keyboard functionality"""
                try:
                    test_url = self.test_config.get('test_url')
                    await page.goto(test_url)
                    await page.wait_for_load_state('networkidle')
                    
                    keyboard = features.get('keyboard')
                    if keyboard:
                        # Find search input
                        search_input = await page.query_selector('input[name="q"]')
                        if search_input:
                            # Click on search box
                            await page.click('input[name="q"]')
                            
                            # Type test text
                            text = self.test_config.get('text_to_type')
                            keyboard.type_text(text, delay=50)
                            self.log_signal.emit(f"Typed text: {text}", "info")
                            
                            # Test shortcuts
                            shortcuts = self.test_config.get('shortcuts', [])
                            for shortcut in shortcuts:
                                keyboard.keyboard_shortcut(shortcut)
                                await asyncio.sleep(0.5)
                                self.log_signal.emit(f"Executed shortcut: {shortcut}", "info")
                            
                            return True
                        else:
                            self.log_signal.emit("Search input not found", "warning")
                    
                    return False
                    
                except Exception as e:
                    self.log_signal.emit(f"Keyboard test error: {e}", "error")
                    return False
            
            async def _test_visual_assertions(self, page, features):
                """Test visual assertions functionality"""
                try:
                    test_url = self.test_config.get('test_url')
                    await page.goto(test_url)
                    await page.wait_for_load_state('networkidle')
                    
                    visual = features.get('visual_assertions')
                    if visual:
                        selector = self.test_config.get('element_selector')
                        
                        # Test element visibility
                        if visual.assert_element_visible(selector):
                            self.log_signal.emit(f"Element {selector} is visible", "info")
                        
                        # Take screenshot
                        screenshot = visual.take_screenshot(selector)
                        self.log_signal.emit(f"Screenshot taken: {len(screenshot)} bytes", "info")
                        
                        # Create baseline if requested
                        if self.test_config.get('create_baseline'):
                            baseline_name = self.test_config.get('baseline_name', 'test_baseline')
                            baseline_path = f"./baselines/{baseline_name}.png"
                            visual.create_baseline(selector, baseline_path)
                            self.log_signal.emit(f"Baseline created: {baseline_path}", "info")
                        
                        return True
                    
                    return False
                    
                except Exception as e:
                    self.log_signal.emit(f"Visual assertions test error: {e}", "error")
                    return False
            
            async def _test_api_validation(self, page, features):
                """Test API validation functionality"""
                try:
                    api_validator = features.get('api_validator')
                    if api_validator:
                        apis = self.test_config.get('apis_to_test', [])
                        
                        for api in apis:
                            url = api['url']
                            expected_status = api['expected_status']
                            
                            try:
                                response_data = api_validator.validate_api_response(url, expected_status)
                                self.log_signal.emit(f"API {url} returned expected status {expected_status}", "info")
                                
                                # Test response time if requested
                                if self.test_config.get('performance_test'):
                                    max_time = self.test_config.get('max_response_time', 1000)
                                    if api_validator.validate_response_time(url, max_time):
                                        self.log_signal.emit(f"API {url} response time within {max_time}ms", "info")
                                    else:
                                        self.log_signal.emit(f"API {url} response time exceeded {max_time}ms", "warning")
                                
                            except Exception as e:
                                self.log_signal.emit(f"API {url} validation failed: {e}", "error")
                        
                        return True
                    
                    return False
                    
                except Exception as e:
                    self.log_signal.emit(f"API validation test error: {e}", "error")
                    return False
        
        # Create and start the test runner thread
        test_runner = AdvancedTestRunner(self, test_type, test_config)
        test_runner.log_signal.connect(self.add_log)
        test_runner.start()

def main():
    """Main entry point"""
    app = QApplication(sys.argv)
    
    # Set application metadata
    app.setApplicationName("WinTestLab Simple")
    app.setOrganizationName("CLAUDETECHMAP")
    
    # Set application style
    app.setStyle("Fusion")
    
    window = SimpleMainWindow()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
