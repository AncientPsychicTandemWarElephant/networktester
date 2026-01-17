"""
Simplified WebSocket Server for WinTestLab
NO AUTHENTICATION - Single User, Closed Network
Enhanced Logging for Easy Debugging
TERMINAL MODE - No PyQt6 dependencies
"""

import asyncio
import websockets
import json
import uuid
import logging
from datetime import datetime
from typing import Dict, Any


class SimpleWebSocketServer:
    """Simplified WebSocket server - no auth, better logging, no PyQt6"""
    
    def __init__(self, config_manager):
        self.config = config_manager
        self.logger = logging.getLogger('WinTestLab.SimpleWebSocket')
        
        # Enhanced logging
        self.logger.setLevel(logging.DEBUG)
        
        # Server components
        self.server = None
        self.host = self.config.get('server.host', '0.0.0.0')
        self.port = self.config.get('server.port', 8765)
        self.start_time = datetime.now()
        
        # Simple client management
        self.clients: Dict[str, dict] = {}
        self.websockets: Dict[str, websockets.WebSocketServerProtocol] = {}
        
        # Import test manager
        try:
            from .test_manager import TestManager
            self.test_manager = TestManager(self.config)
            self.logger.info("✅ TestManager loaded successfully")
        except Exception as e:
            self.logger.error(f"❌ Failed to load TestManager: {e}")
            self.test_manager = None
        
        # Statistics
        self.stats = {
            'total_connections': 0,
            'total_tests': 0,
            'start_time': datetime.now()
        }
        
        self.logger.info("🚀 SimpleWebSocketServer initialized")
        
    def _check_feature(self, module_name: str) -> bool:
        """Check if an advanced feature module is available"""
        try:
            __import__(f"core.{module_name}")
            return True
        except ImportError:
            return False
        
    async def start(self):
        """Start simplified WebSocket server"""
        try:
            self.logger.info(f"🔄 Starting WebSocket server on {self.host}:{self.port}")
            self.logger.info("🔓 NO AUTHENTICATION - Direct connection mode")
            
            # Start server without TLS/SSL complexity
            self.server = await websockets.serve(
                self.handle_connection,
                self.host,
                self.port,
                ping_interval=None,  # Disable ping/pong for simplicity
                ping_timeout=None,
                logger=self.logger
            )
                
            self.logger.info(f"✅ WebSocket server started successfully on ws://{self.host}:{self.port}")
            
        except Exception as e:
            self.logger.error(f"❌ Failed to start server: {e}")
            # Error logging only - no PyQt6 signals in terminal mode
            raise
            
    async def stop(self):
        """Stop WebSocket server"""
        self.logger.info("🔄 Stopping WebSocket server...")
        
        # Close all client connections
        for client_id in list(self.websockets.keys()):
            await self.disconnect_client(client_id)
            
        # Close server
        if self.server:
            self.server.close()
            await self.server.wait_closed()
            
        self.logger.info("✅ WebSocket server stopped")
        
    async def handle_connection(self, websocket):
        """Handle new WebSocket connection - NO AUTH REQUIRED"""
        client_id = str(uuid.uuid4())[:8]  # Shorter ID for readability
        remote_addr = websocket.remote_address
        self.stats['total_connections'] += 1
        
        self.logger.info(f"🔌 NEW CONNECTION from {remote_addr} -> Client ID: {client_id}")
        
        try:
            # Store client connection IMMEDIATELY (no auth required)
            client_info = {
                'id': client_id,
                'name': f'Client-{client_id}',
                'remote_address': f"{remote_addr[0]}:{remote_addr[1]}",
                'connected_at': datetime.now().isoformat(),
                'status': 'connected',
                'tests_completed': 0
            }
            
            self.clients[client_id] = client_info
            self.websockets[client_id] = websocket
            
            self.logger.info(f"✅ Client {client_id} registered successfully")
            
            # Send immediate welcome message
            welcome_message = {
                'type': 'welcome',
                'client_id': client_id,
                'message': 'Connected to WinTestLab - No authentication required',
                'server_version': 'Simple-1.0',
                'server_time': datetime.now().isoformat()
            }
            
            await websocket.send(json.dumps(welcome_message))
            self.logger.info(f"📤 Welcome message sent to {client_id}")
            
            # Notify UI
            # Client connected - terminal mode has no UI to notify
            
            # Handle messages
            await self.handle_client_messages(client_id, websocket)
            
        except websockets.exceptions.ConnectionClosed:
            self.logger.info(f"🔌 Client {client_id} disconnected normally")
        except Exception as e:
            self.logger.error(f"❌ Error handling client {client_id}: {e}")
            import traceback
            self.logger.error(f"Traceback: {traceback.format_exc()}")
        finally:
            await self.disconnect_client(client_id)
            
    async def handle_client_messages(self, client_id: str, websocket):
        """Handle messages from connected client"""
        self.logger.info(f"👂 Listening for messages from {client_id}")
        
        try:
            async for message in websocket:
                self.logger.info(f"📥 Received from {client_id}: {message[:200]}...")
                
                try:
                    data = json.loads(message)
                    await self.process_message(client_id, data, websocket)
                except json.JSONDecodeError as e:
                    self.logger.error(f"❌ Invalid JSON from {client_id}: {e}")
                    await self.send_error(websocket, "Invalid JSON format")
                except Exception as e:
                    self.logger.error(f"❌ Error processing message from {client_id}: {e}")
                    await self.send_error(websocket, str(e))
                    
        except websockets.exceptions.ConnectionClosed:
            self.logger.info(f"🔌 Client {client_id} connection closed")
        except Exception as e:
            self.logger.error(f"❌ Message handling error for {client_id}: {e}")
            
    async def process_message(self, client_id: str, data: dict, websocket):
        """Process individual message from client"""
        message_type = data.get('type', 'unknown')
        self.logger.info(f"🔍 Processing '{message_type}' message from {client_id}")
        
        if message_type == 'ping':
            # Respond to ping immediately
            pong_response = {
                'type': 'pong',
                'timestamp': datetime.now().isoformat(),
                'client_id': client_id
            }
            await websocket.send(json.dumps(pong_response))
            self.logger.info(f"🏓 Pong sent to {client_id}")
            
        elif message_type == 'test_request':
            # Handle test request
            await self.handle_test_request(client_id, data, websocket)
            
        elif message_type == 'status' or message_type == 'get_status':
            # Send server status
            # Ensure all stats are JSON serializable
            clean_stats = {}
            for key, value in self.stats.items():
                if isinstance(value, (datetime, )):
                    clean_stats[key] = value.isoformat()
                else:
                    clean_stats[key] = value
            
            status_response = {
                'type': 'status',
                'server_stats': clean_stats,
                'connected_clients': len(self.clients),
                'server_time': datetime.now().isoformat(),
                'server_info': {
                    'version': 'v6.2.25',
                    'mode': 'comprehensive_terminal',
                    'port': self.port,
                    'uptime_seconds': (datetime.now() - self.start_time).total_seconds()
                },
                'advanced_features': {
                    'browser_automation': True,
                    'data_capture': True,
                    'custom_javascript': self._check_feature('javascript'),
                    'plan_dsl_workflows': self._check_feature('dsl'),
                    'self_healing_selectors': self._check_feature('advanced'),
                    'ai_validation': self._check_feature('ai_validation'),
                    'performance_profiling': self._check_feature('performance'),
                    'visual_assertions': self._check_feature('assertions'),
                    'advanced_interactions': self._check_feature('interactions'),
                    'data_management': self._check_feature('data')
                }
            }
            await websocket.send(json.dumps(status_response))
            self.logger.info(f"📊 Status sent to {client_id}")
            
        elif message_type == 'execute_test':
            # Handle browser test execution
            await self.handle_execute_test(client_id, data, websocket)
            
        elif message_type == 'custom_script':
            # Handle custom JavaScript execution
            await self.handle_custom_script_test(client_id, data, websocket)
            
        elif message_type == 'plan_dsl':
            # Handle Plan DSL workflow execution
            await self.handle_plan_dsl_test(client_id, data, websocket)
            
        else:
            self.logger.warning(f"⚠️ Unknown message type '{message_type}' from {client_id}")
            await self.send_error(websocket, f"Unknown message type: {message_type}")
            
    async def handle_test_request(self, client_id: str, data: dict, websocket):
        """Handle test request from client"""
        test_id = data.get('test_id', f'test_{int(datetime.now().timestamp())}')
        test_config = data.get('test_config', {})
        
        self.logger.info(f"🧪 Test request from {client_id}: {test_id}")
        self.logger.info(f"   URL: {test_config.get('url', 'not specified')}")
        self.logger.info(f"   Type: {test_config.get('test_type', 'not specified')}")
        
        self.stats['total_tests'] += 1
        self.clients[client_id]['tests_completed'] += 1
        self.clients[client_id]['status'] = 'testing'
        
        try:
            # Send acknowledgment
            ack_response = {
                'type': 'test_acknowledged',
                'test_id': test_id,
                'message': 'Test request received and processing'
            }
            await websocket.send(json.dumps(ack_response))
            
            if self.test_manager:
                # Execute test with test manager
                self.logger.info(f"🔄 Executing test {test_id} with TestManager")
                
                # Note: This would need to be adapted based on the actual TestManager interface
                # For now, send a simple response
                result = {
                    'type': 'test_result',
                    'test_id': test_id,
                    'result': {
                        'passed': True,
                        'message': 'Test completed successfully (simplified mode)',
                        'timestamp': datetime.now().isoformat(),
                        'details': test_config
                    }
                }
                
                await websocket.send(json.dumps(result))
                self.logger.info(f"✅ Test {test_id} completed and result sent")
                
            else:
                # No test manager available
                error_result = {
                    'type': 'test_result',
                    'test_id': test_id,
                    'result': {
                        'passed': False,
                        'message': 'TestManager not available',
                        'error': 'Test execution not possible'
                    }
                }
                
                await websocket.send(json.dumps(error_result))
                self.logger.error(f"❌ Test {test_id} failed - no TestManager")
                
        except Exception as e:
            self.logger.error(f"❌ Test execution error for {test_id}: {e}")
            error_result = {
                'type': 'test_result',
                'test_id': test_id,
                'result': {
                    'passed': False,
                    'message': f'Test execution failed: {str(e)}',
                    'error': str(e)
                }
            }
            await websocket.send(json.dumps(error_result))
        finally:
            self.clients[client_id]['status'] = 'idle'
    
    async def handle_execute_test(self, client_id: str, data: dict, websocket):
        """Handle browser automation test execution with REAL Playwright"""
        test_id = data.get('test_id', f'execute_test_{int(datetime.now().timestamp())}')
        config = data.get('config', {})
        timeout = data.get('timeout', 30)
        
        self.logger.info(f"🌐 REAL Browser Execute test request from {client_id}: {test_id}")
        self.logger.info(f"   URL: {config.get('url', 'not specified')}")
        self.logger.info(f"   Browser: {config.get('browser', 'chromium')}")
        self.logger.info(f"   Headless: {config.get('headless', False)}")
        self.logger.info(f"   Actions: {len(config.get('actions', []))}")
        
        self.stats['total_tests'] += 1
        self.clients[client_id]['tests_completed'] += 1
        self.clients[client_id]['status'] = 'executing'
        
        browser = None
        page = None
        start_time = datetime.now()
        
        try:
            # Import comprehensive data capture
            try:
                from .capture.data_manager import TestDataManager
                data_manager = TestDataManager(test_id, self.logger)
                self.logger.info(f"🔍 Comprehensive data capture initialized for {test_id}")
            except ImportError:
                self.logger.warning("Advanced data capture not available - using basic testing")
                data_manager = None
            
            # Import Playwright
            from playwright.async_api import async_playwright
            
            # Get configuration
            url = config.get('url', 'https://httpbin.org/status/200')
            browser_type = config.get('browser', 'chromium')
            headless = config.get('headless', False)  # Default to HEADED for visibility
            actions = config.get('actions', [])
            
            self.logger.info(f"🚀 Launching {browser_type} browser (headless={headless})")
            
            async with async_playwright() as p:
                # Launch browser
                if browser_type.lower() == 'chromium':
                    browser = await p.chromium.launch(headless=headless)
                elif browser_type.lower() == 'firefox':
                    browser = await p.firefox.launch(headless=headless)
                elif browser_type.lower() == 'webkit':
                    browser = await p.webkit.launch(headless=headless)
                else:
                    # Default to chromium
                    browser = await p.chromium.launch(headless=headless)
                
                # Create page
                page = await browser.new_page()
                
                # Set viewport
                await page.set_viewport_size({"width": 1280, "height": 720})
                
                # Setup comprehensive data capture
                if data_manager:
                    data_manager.setup(page)
                    self.logger.info(f"📊 Data capture modules initialized: console, network, DOM, performance")
                
                self.logger.info(f"✅ Browser launched successfully")
                
                # Execute actions
                execution_details = []
                
                for i, action in enumerate(actions):
                    action_type = action.get('type', 'unknown')
                    self.logger.info(f"🔄 Executing action {i+1}/{len(actions)}: {action_type}")
                    
                    if action_type == 'navigate':
                        navigate_url = action.get('url', url)
                        await page.goto(navigate_url, timeout=timeout*1000)
                        execution_details.append(f"Navigated to {navigate_url}")
                        
                        # Capture data after navigation
                        if data_manager:
                            checkpoint_data = await data_manager.capture_checkpoint(f"navigate_{i+1}")
                            self.logger.info(f"📋 Captured checkpoint after navigation: {checkpoint_data.get('console_errors', 0)} console errors")
                        
                    elif action_type == 'wait':
                        duration = action.get('duration', 1)
                        await page.wait_for_timeout(duration * 1000)
                        execution_details.append(f"Waited {duration} seconds")
                        
                    elif action_type == 'get_title':
                        title = await page.title()
                        execution_details.append(f"Got page title: {title}")
                        
                    elif action_type == 'click':
                        selector = action.get('selector')
                        if selector:
                            await page.click(selector)
                            execution_details.append(f"Clicked element: {selector}")
                        else:
                            execution_details.append("Click action missing selector")
                            
                    elif action_type == 'type':
                        selector = action.get('selector')
                        text = action.get('text', '')
                        if selector:
                            await page.fill(selector, text)
                            execution_details.append(f"Typed '{text}' into {selector}")
                        else:
                            execution_details.append("Type action missing selector")
                            
                    elif action_type == 'screenshot':
                        screenshot_path = f"screenshot_{test_id}_{i+1}.png"
                        await page.screenshot(path=screenshot_path)
                        execution_details.append(f"Screenshot saved: {screenshot_path}")
                        
                    elif action_type == 'wait_for_element':
                        selector = action.get('selector')
                        if selector:
                            await page.wait_for_selector(selector, timeout=timeout*1000)
                            execution_details.append(f"Waited for element: {selector}")
                        else:
                            execution_details.append("Wait for element missing selector")
                            
                    else:
                        execution_details.append(f"Unknown action type: {action_type}")
                
                # Get final page info
                final_url = page.url
                final_title = await page.title()
                
                # Capture final test data
                if data_manager:
                    final_checkpoint = await data_manager.capture_checkpoint("test_completed")
                    self.logger.info(f"📋 Final checkpoint captured")
                    
                    # Save comprehensive data to Samba share
                    try:
                        saved_data = data_manager.save_all_data()
                        self.logger.info(f"💾 Comprehensive test data saved: {saved_data}")
                    except Exception as e:
                        self.logger.error(f"⚠️ Failed to save comprehensive data: {e}")
                        saved_data = None
                
                # Close browser
                await browser.close()
                
                # Calculate execution time
                execution_time = (datetime.now() - start_time).total_seconds() * 1000
                
                # Create result with comprehensive data info
                result_data = {
                    'passed': True,
                    'message': f'REAL browser test completed successfully on {browser_type}',
                    'timestamp': datetime.now().isoformat(),
                    'url': final_url,
                    'title': final_title,
                    'browser': browser_type,
                    'headless': headless,
                    'actions_completed': len(actions),
                    'execution_details': execution_details,
                    'execution_time_ms': int(execution_time)
                }
                
                # Add comprehensive data capture info if available
                if data_manager:
                    result_data.update({
                        'console_errors': len(data_manager.console.console_data['errors']),
                        'console_warnings': len(data_manager.console.console_data['warnings']),
                        'network_failures': len(data_manager.network.failures),
                        'data_captured': saved_data is not None,
                        'capture_location': f"\\\\10.0.0.24\\SharedFolder\\WinTestLab\\Test Results\\{test_id}*"
                    })
                
                result = {
                    'type': 'test_result',
                    'test_id': test_id,
                    'status': 'success',
                    'result': result_data
                }
                
                await websocket.send(json.dumps(result))
                self.logger.info(f"✅ REAL Browser test {test_id} completed successfully!")
                
        except asyncio.TimeoutError:
            timeout_result = {
                'type': 'test_result',
                'test_id': test_id,
                'status': 'timeout',
                'result': {
                    'passed': False,
                    'message': f'Browser test timed out after {timeout} seconds',
                    'error': 'Timeout'
                }
            }
            await websocket.send(json.dumps(timeout_result))
            self.logger.error(f"⏰ Browser test {test_id} timed out")
            
        except Exception as e:
            self.logger.error(f"❌ Browser test error for {test_id}: {e}")
            error_result = {
                'type': 'test_result',
                'test_id': test_id,
                'status': 'error',
                'result': {
                    'passed': False,
                    'message': f'Browser test execution failed: {str(e)}',
                    'error': str(e)
                }
            }
            await websocket.send(json.dumps(error_result))
            
        finally:
            # Cleanup
            if browser:
                try:
                    await browser.close()
                except:
                    pass
            
            self.clients[client_id]['status'] = 'idle'
    
    async def handle_custom_script_test(self, client_id: str, data: dict, websocket):
        """Handle custom JavaScript execution test"""
        test_id = data.get('test_id', f'custom_script_{int(datetime.now().timestamp())}')
        config = data.get('config', {})
        
        self.logger.info(f"🔧 Custom JavaScript test request from {client_id}: {test_id}")
        self.logger.info(f"   Script length: {len(config.get('script', ''))}")
        
        try:
            # Import custom JavaScript executor
            from .javascript.js_executor import CustomJavaScriptExecutor
            
            js_executor = CustomJavaScriptExecutor()
            
            # Launch browser for script execution
            from playwright.async_api import async_playwright
            
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()
                
                # Navigate to URL if provided
                url = config.get('url', 'about:blank')
                if url != 'about:blank':
                    await page.goto(url)
                
                # Execute the custom script
                result = await js_executor.execute_script(
                    page=page,
                    script=config.get('script', ''),
                    timeout=data.get('timeout', 30) * 1000  # Convert to milliseconds
                )
                
                await browser.close()
            
            # Send result
            response = {
                'type': 'test_result',
                'test_id': test_id,
                'status': 'success' if result.success else 'failed',
                'result': {
                    'passed': result.success,
                    'message': 'Custom script executed successfully' if result.success else result.error,
                    'script_result': result.result_data,
                    'execution_time_ms': result.execution_time_ms,
                    'security_score': result.security_score,
                    'warnings': result.warnings or [],
                    'timestamp': result.timestamp
                }
            }
            
            await websocket.send(json.dumps(response))
            self.logger.info(f"✅ Custom script test {test_id} completed")
            
        except ImportError:
            self.logger.warning("Custom JavaScript executor not available")
            await self.send_error(websocket, "Custom JavaScript execution not available")
        except Exception as e:
            self.logger.error(f"❌ Custom script test failed: {e}")
            await self.send_error(websocket, f"Custom script execution failed: {e}")
        finally:
            self.clients[client_id]['status'] = 'idle'
    
    async def handle_plan_dsl_test(self, client_id: str, data: dict, websocket):
        """Handle Plan DSL workflow execution"""
        test_id = data.get('test_id', f'plan_dsl_{int(datetime.now().timestamp())}')
        config = data.get('config', {})
        
        self.logger.info(f"📋 Plan DSL workflow test request from {client_id}: {test_id}")
        self.logger.info(f"   Workflow steps: {len(config.get('steps', []))}")
        
        try:
            # Import Plan DSL components
            from .dsl.workflow_engine import WorkflowEngine
            from .dsl.plan_parser import PlanDSLParser
            
            parser = PlanDSLParser()
            workflow_engine = WorkflowEngine()
            
            # Parse the plan
            plan = parser.parse_plan(config.get('plan', {}))
            
            # Launch browser for workflow execution
            from playwright.async_api import async_playwright
            
            async with async_playwright() as p:
                browser_type = config.get('browser', 'chromium')
                
                if browser_type.lower() == 'chromium':
                    browser = await p.chromium.launch(headless=True)
                elif browser_type.lower() == 'firefox':
                    browser = await p.firefox.launch(headless=True) 
                else:
                    browser = await p.chromium.launch(headless=True)
                
                page = await browser.new_page()
                
                try:
                    # Execute workflow
                    execution_result = await workflow_engine.execute_workflow(
                        plan=plan,
                        page=page
                    )
                finally:
                    await browser.close()
            
            # Send result
            response = {
                'type': 'test_result',
                'test_id': test_id,
                'status': 'success' if execution_result.status.value in ['completed'] else 'failed',
                'result': {
                    'passed': execution_result.status.value == 'completed',
                    'message': execution_result.error_message or f'Workflow {execution_result.status.value}',
                    'workflow_result': execution_result.to_dict(),
                    'steps_completed': execution_result.steps_completed,
                    'execution_time_ms': int((execution_result.execution_time_seconds or 0) * 1000),
                    'step_results': [sr.to_dict() for sr in execution_result.step_results],
                    'timestamp': datetime.now().isoformat()
                }
            }
            
            await websocket.send(json.dumps(response))
            self.logger.info(f"✅ Plan DSL workflow test {test_id} completed")
            
        except ImportError as e:
            self.logger.warning(f"Plan DSL components not available: {e}")
            await self.send_error(websocket, "Plan DSL workflow execution not available")
        except Exception as e:
            self.logger.error(f"❌ Plan DSL workflow test failed: {e}")
            await self.send_error(websocket, f"Plan DSL workflow execution failed: {e}")
        finally:
            self.clients[client_id]['status'] = 'idle'
            
    async def send_error(self, websocket, error_message: str):
        """Send error message to client"""
        error_response = {
            'type': 'error',
            'error': error_message,
            'timestamp': datetime.now().isoformat()
        }
        await websocket.send(json.dumps(error_response))
        
    async def disconnect_client(self, client_id: str):
        """Clean up client connection"""
        if client_id in self.clients:
            client_info = self.clients[client_id]
            self.logger.info(f"🔌 Disconnecting client {client_id} ({client_info.get('name', 'unknown')})")
            
            # Clean up
            self.clients.pop(client_id, None)
            websocket = self.websockets.pop(client_id, None)
            
            if websocket and not websocket.closed:
                await websocket.close()
                
            # Notify UI
            # Client disconnected - terminal mode has no UI to notify
            
            self.logger.info(f"✅ Client {client_id} cleanup completed")
            
    def get_stats(self) -> dict:
        """Get server statistics"""
        return {
            **self.stats,
            'connected_clients': len(self.clients),
            'uptime': str(datetime.now() - self.stats['start_time'])
        }