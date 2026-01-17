"""
WebSocket Server for WinTestLab
Handles multiple CC terminal connections with load balancing
"""

import asyncio
import websockets
import json
import uuid
import logging
from datetime import datetime
from typing import Dict, Set, Optional, Any
from PyQt6.QtCore import QObject, pyqtSignal
import jwt
from collections import defaultdict

from .security import SecurityManager
from .test_manager import TestManager
from .message_schemas import validate_message, MessageType
from .performance import LoadBalancer
from .javascript import CustomJavaScriptExecutor
from .dsl import PlanDSLParser, WorkflowEngine

class WebSocketServer(QObject):
    """WebSocket server managing CC terminal connections"""
    
    # Qt signals for UI updates
    client_connected = pyqtSignal(str, dict)  # client_id, client_info
    client_disconnected = pyqtSignal(str)  # client_id
    test_progress = pyqtSignal(str, dict)  # test_id, progress_data
    server_error = pyqtSignal(str)  # error_message
    
    def __init__(self, config_manager):
        super().__init__()
        self.config = config_manager
        self.logger = logging.getLogger('WinTestLab.WebSocket')
        
        # Server components
        self.server = None
        self.host = self.config.get('server.host', '0.0.0.0')
        self.port = self.config.get('server.port', 8765)
        
        # Client management
        self.clients: Dict[str, dict] = {}  # client_id -> client_info
        self.websockets: Dict[str, websockets.WebSocketServerProtocol] = {}  # client_id -> websocket
        self.client_capabilities: Dict[str, Set[str]] = defaultdict(set)  # client_id -> capabilities
        
        # Components
        self.security_manager = SecurityManager(self.config)
        self.test_manager = TestManager(self.config)
        self.load_balancer = LoadBalancer()
        self.js_executor = CustomJavaScriptExecutor(self.config.get('javascript', {}))
        self.plan_parser = PlanDSLParser(self.config.get('plan_dsl', {}))
        self.workflow_engine = WorkflowEngine(self.config.get('workflow_engine', {}))
        
        # Rate limiting
        self.rate_limits = defaultdict(lambda: {'count': 0, 'reset_time': datetime.now()})
        self.max_requests_per_minute = self.config.get('server.rate_limit', 60)
        
        # Statistics
        self.stats = {
            'total_connections': 0,
            'total_tests': 0,
            'total_messages': 0,
            'start_time': datetime.now()
        }
        
    async def start(self):
        """Start WebSocket server"""
        try:
            self.logger.info(f"Starting WebSocket server on {self.host}:{self.port}")
            
            # Start server with TLS if configured
            if self.config.get('server.use_tls', False):
                ssl_context = self.security_manager.get_ssl_context()
                self.server = await websockets.serve(
                    self.handle_connection,
                    self.host,
                    self.port,
                    ssl=ssl_context
                )
            else:
                self.server = await websockets.serve(
                    self.handle_connection,
                    self.host,
                    self.port
                )
                
            self.logger.info(f"WebSocket server started successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to start server: {e}")
            self.server_error.emit(str(e))
            raise
            
    async def stop(self):
        """Stop WebSocket server"""
        self.logger.info("Stopping WebSocket server...")
        
        # Close all client connections
        for client_id in list(self.websockets.keys()):
            await self.disconnect_client(client_id)
            
        # Close server
        if self.server:
            self.server.close()
            await self.server.wait_closed()
            
        self.logger.info("WebSocket server stopped")
        
    async def handle_connection(self, websocket, path):
        """Handle new WebSocket connection"""
        client_id = str(uuid.uuid4())
        self.stats['total_connections'] += 1
        
        try:
            # Wait for authentication message
            auth_message = await asyncio.wait_for(
                websocket.recv(),
                timeout=30.0  # 30 second timeout for auth
            )
            
            # Validate authentication
            auth_data = json.loads(auth_message)
            if not await self.authenticate_client(client_id, auth_data):
                await websocket.send(json.dumps({
                    'type': 'error',
                    'error': 'Authentication failed'
                }))
                return
                
            # Store client connection
            client_info = {
                'id': client_id,
                'name': auth_data.get('name', f'Client-{client_id[:8]}'),
                'connected_at': datetime.now().isoformat(),
                'capabilities': auth_data.get('capabilities', ['playwright']),
                'status': 'idle',
                'tests_completed': 0
            }
            
            self.clients[client_id] = client_info
            self.websockets[client_id] = websocket
            self.client_capabilities[client_id] = set(client_info['capabilities'])
            
            # Send welcome message
            await websocket.send(json.dumps({
                'type': 'welcome',
                'client_id': client_id,
                'server_version': '1.0.0'
            }))
            
            # Notify UI
            self.client_connected.emit(client_id, client_info)
            
            # Add to load balancer
            self.load_balancer.add_worker(client_id, client_info['capabilities'])
            
            # Handle messages
            await self.handle_client_messages(client_id, websocket)
            
        except asyncio.TimeoutError:
            self.logger.warning(f"Client {client_id} authentication timeout")
        except websockets.exceptions.ConnectionClosed:
            self.logger.info(f"Client {client_id} disconnected")
        except Exception as e:
            self.logger.error(f"Error handling client {client_id}: {e}")
        finally:
            await self.disconnect_client(client_id)
            
    async def authenticate_client(self, client_id: str, auth_data: dict) -> bool:
        """Authenticate client connection"""
        try:
            # Check rate limiting
            if not self.check_rate_limit(client_id):
                self.logger.warning(f"Rate limit exceeded for {client_id}")
                return False
                
            # Validate token
            token = auth_data.get('token')
            if not token:
                self.logger.warning(f"No token provided by {client_id}")
                return False
                
            # Verify JWT token
            payload = self.security_manager.verify_token(token)
            if not payload:
                self.logger.warning(f"Invalid token from {client_id}")
                return False
                
            self.logger.info(f"Client {client_id} authenticated successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Authentication error for {client_id}: {e}")
            return False
            
    async def handle_client_messages(self, client_id: str, websocket):
        """Handle messages from connected client"""
        try:
            async for message in websocket:
                self.stats['total_messages'] += 1
                
                # Check rate limiting
                if not self.check_rate_limit(client_id):
                    await websocket.send(json.dumps({
                        'type': 'error',
                        'error': 'Rate limit exceeded'
                    }))
                    continue
                    
                try:
                    data = json.loads(message)
                    
                    # Validate message schema
                    if not validate_message(data):
                        await websocket.send(json.dumps({
                            'type': 'error',
                            'error': 'Invalid message format'
                        }))
                        continue
                        
                    # Handle message by type
                    await self.handle_message(client_id, data)
                    
                except json.JSONDecodeError:
                    await websocket.send(json.dumps({
                        'type': 'error',
                        'error': 'Invalid JSON'
                    }))
                except Exception as e:
                    self.logger.error(f"Error handling message from {client_id}: {e}")
                    await websocket.send(json.dumps({
                        'type': 'error',
                        'error': str(e)
                    }))
                    
        except websockets.exceptions.ConnectionClosed:
            pass  # Normal disconnect
        except Exception as e:
            self.logger.error(f"Error in message handler for {client_id}: {e}")
            
    async def handle_message(self, client_id: str, message: dict):
        """Route message to appropriate handler"""
        msg_type = message.get('type')
        
        if msg_type == MessageType.HEARTBEAT:
            await self.handle_heartbeat(client_id, message)
        elif msg_type == MessageType.TEST_REQUEST:
            await self.handle_test_request(client_id, message)
        elif msg_type == MessageType.TEST_RESULT:
            await self.handle_test_result(client_id, message)
        elif msg_type == MessageType.STATUS_UPDATE:
            await self.handle_status_update(client_id, message)
        elif msg_type == MessageType.CAPABILITY_UPDATE:
            await self.handle_capability_update(client_id, message)
        elif msg_type == 'custom_js':
            await self.handle_custom_js_request(client_id, message)
        elif msg_type == 'plan_dsl_request':
            await self.handle_plan_dsl_request(client_id, message)
        elif msg_type == 'validate_plan':
            await self.handle_plan_validation_request(client_id, message)
        else:
            self.logger.warning(f"Unknown message type from {client_id}: {msg_type}")
            
    async def handle_heartbeat(self, client_id: str, message: dict):
        """Handle heartbeat message"""
        # Update client last seen
        if client_id in self.clients:
            self.clients[client_id]['last_heartbeat'] = datetime.now().isoformat()
            
        # Send heartbeat response
        websocket = self.websockets.get(client_id)
        if websocket:
            await websocket.send(json.dumps({
                'type': 'heartbeat_response',
                'timestamp': datetime.now().isoformat()
            }))
            
    async def handle_test_request(self, client_id: str, message: dict):
        """Handle test execution request"""
        try:
            test_config = message.get('test_config', {})
            test_id = str(uuid.uuid4())
            
            # Select optimal worker for test
            worker_id = self.load_balancer.select_worker(
                test_config.get('framework', 'playwright'),
                test_config.get('priority', 'normal')
            )
            
            if not worker_id:
                # No available workers
                await self.send_to_client(client_id, {
                    'type': 'test_response',
                    'test_id': test_id,
                    'status': 'rejected',
                    'error': 'No available workers'
                })
                return
                
            # Create test job
            job = {
                'id': test_id,
                'client_id': client_id,
                'worker_id': worker_id,
                'config': test_config,
                'status': 'queued',
                'created_at': datetime.now().isoformat()
            }
            
            # Queue test
            await self.test_manager.queue_test(job)
            self.stats['total_tests'] += 1
            
            # Send confirmation
            await self.send_to_client(client_id, {
                'type': 'test_response',
                'test_id': test_id,
                'status': 'queued',
                'worker_id': worker_id
            })
            
            # Notify UI
            self.test_progress.emit(test_id, {
                'status': 'queued',
                'test_config': test_config
            })
            
            # Send test to worker
            await self.send_to_client(worker_id, {
                'type': 'execute_test',
                'test_id': test_id,
                'test_config': test_config
            })
            
            # Update worker status
            self.load_balancer.update_worker_load(worker_id, 1)
            if worker_id in self.clients:
                self.clients[worker_id]['status'] = 'testing'
                
        except Exception as e:
            self.logger.error(f"Error handling test request: {e}")
            await self.send_to_client(client_id, {
                'type': 'test_response',
                'status': 'error',
                'error': str(e)
            })
            
    async def handle_test_result(self, client_id: str, message: dict):
        """Handle test result from worker"""
        test_id = message.get('test_id')
        result = message.get('result')
        
        # Update test status
        await self.test_manager.update_test_result(test_id, result)
        
        # Update worker status
        self.load_balancer.update_worker_load(client_id, -1)
        if client_id in self.clients:
            self.clients[client_id]['status'] = 'idle'
            self.clients[client_id]['tests_completed'] += 1
            
        # Notify UI
        self.test_progress.emit(test_id, {
            'status': 'completed',
            'result': result
        })
        
        # Forward result to requesting client
        job = await self.test_manager.get_test_job(test_id)
        if job and job['client_id'] in self.websockets:
            # Enhance result with AI validation data if available
            enhanced_result = await self._enhance_result_with_ai_data(result)
            
            await self.send_to_client(job['client_id'], {
                'type': 'test_complete',
                'test_id': test_id,
                'result': enhanced_result
            })
            
    async def handle_status_update(self, client_id: str, message: dict):
        """Handle status update from client"""
        status = message.get('status', {})
        
        if client_id in self.clients:
            self.clients[client_id]['status'] = status.get('state', 'idle')
            self.clients[client_id]['system_stats'] = status.get('system', {})
            
        # Update load balancer
        self.load_balancer.update_worker_health(
            client_id,
            status.get('system', {})
        )
        
    async def handle_capability_update(self, client_id: str, message: dict):
        """Handle capability update from client"""
        capabilities = message.get('capabilities', [])
        
        if client_id in self.clients:
            self.clients[client_id]['capabilities'] = capabilities
            self.client_capabilities[client_id] = set(capabilities)
            
        # Update load balancer
        self.load_balancer.update_worker_capabilities(client_id, capabilities)
        
    async def send_to_client(self, client_id: str, message: dict):
        """Send message to specific client"""
        websocket = self.websockets.get(client_id)
        if websocket:
            try:
                await websocket.send(json.dumps(message))
            except Exception as e:
                self.logger.error(f"Error sending to {client_id}: {e}")
                await self.disconnect_client(client_id)
                
    async def broadcast_to_clients(self, message: dict, filter_func=None):
        """Broadcast message to multiple clients"""
        tasks = []
        for client_id, websocket in self.websockets.items():
            if filter_func and not filter_func(client_id, self.clients.get(client_id)):
                continue
            tasks.append(self.send_to_client(client_id, message))
        
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
            
    async def disconnect_client(self, client_id: str):
        """Disconnect and cleanup client"""
        if client_id in self.websockets:
            websocket = self.websockets.pop(client_id)
            await websocket.close()
            
        if client_id in self.clients:
            self.clients.pop(client_id)
            self.client_capabilities.pop(client_id, None)
            
        # Remove from load balancer
        self.load_balancer.remove_worker(client_id)
        
        # Notify UI
        self.client_disconnected.emit(client_id)
        
        # Cancel any pending tests for this client
        await self.test_manager.cancel_client_tests(client_id)
        
    def check_rate_limit(self, client_id: str) -> bool:
        """Check if client has exceeded rate limit"""
        now = datetime.now()
        limits = self.rate_limits[client_id]
        
        # Reset counter if time window passed
        if (now - limits['reset_time']).total_seconds() > 60:
            limits['count'] = 0
            limits['reset_time'] = now
            
        limits['count'] += 1
        
        return limits['count'] <= self.max_requests_per_minute
    
    async def _enhance_result_with_ai_data(self, result: dict) -> dict:
        """Enhance test result with AI validation data if available"""
        # Check if AI data should be included
        include_ai_data = self.config.get('integration', {}).get('websocket', {}).get('include_ai_data', True)
        
        if not include_ai_data:
            return result
        
        # Create enhanced result
        enhanced_result = result.copy()
        
        # Check if AI validation data exists
        ai_validation = result.get('ai_validation')
        if ai_validation:
            # Optionally compress AI data
            compress_ai_data = self.config.get('integration', {}).get('websocket', {}).get('compress_ai_data', False)
            
            if compress_ai_data:
                # Create a compressed version with only essential info
                enhanced_result['ai_validation_summary'] = {
                    'enabled': True,
                    'passed': ai_validation.get('passed', False),
                    'summary': ai_validation.get('summary', ''),
                    'has_recommendations': len(ai_validation.get('recommendations', [])) > 0,
                    'validation_types': []
                }
                
                # Add validation type summaries
                if 'visual_validation' in ai_validation:
                    enhanced_result['ai_validation_summary']['validation_types'].append({
                        'type': 'visual',
                        'passed': ai_validation['visual_validation'].get('passed', False),
                        'score': ai_validation['visual_validation'].get('similarity', 0)
                    })
                
                if 'ocr_validation' in ai_validation:
                    enhanced_result['ai_validation_summary']['validation_types'].append({
                        'type': 'ocr',
                        'passed': ai_validation['ocr_validation'].get('matched_expected', False),
                        'confidence': ai_validation['ocr_validation'].get('confidence', 0)
                    })
                
                if 'layout_validation' in ai_validation:
                    enhanced_result['ai_validation_summary']['validation_types'].append({
                        'type': 'layout',
                        'passed': ai_validation['layout_validation'].get('stable', False),
                        'shifted_elements': ai_validation['layout_validation'].get('shifted_elements', 0)
                    })
                
                # Remove full AI data to save bandwidth
                if 'ai_validation' in enhanced_result:
                    del enhanced_result['ai_validation']
            else:
                # Keep full AI validation data
                enhanced_result['ai_validation'] = ai_validation
        else:
            # Indicate that AI validation was not performed
            enhanced_result['ai_validation_summary'] = {
                'enabled': False,
                'reason': 'AI validation not configured or not available'
            }
        
        return enhanced_result
    
    async def handle_custom_js_request(self, client_id: str, message: dict):
        """Handle custom JavaScript execution request"""
        try:
            test_id = message.get('test_id', str(uuid.uuid4()))
            script = message.get('script', '')
            context = message.get('context', {})
            timeout = message.get('timeout', 30000)
            
            self.logger.info(f"Custom JS request from {client_id}: {len(script)} chars")
            
            # Find available worker with JS execution capability
            js_workers = [
                worker_id for worker_id, caps in self.client_capabilities.items()
                if 'javascript' in caps and worker_id != client_id
            ]
            
            if not js_workers:
                await self.send_to_client(client_id, {
                    'type': 'custom_js_response',
                    'test_id': test_id,
                    'status': 'rejected',
                    'error': 'No workers with JavaScript execution capability available'
                })
                return
            
            # Select worker (for now, just use the first available)
            worker_id = js_workers[0]
            
            # Create JavaScript execution job
            js_job = {
                'id': test_id,
                'type': 'custom_js',
                'client_id': client_id,
                'worker_id': worker_id,
                'script': script,
                'context': context,
                'timeout': timeout,
                'created_at': datetime.now().isoformat()
            }
            
            # Send JavaScript execution request to worker
            await self.send_to_client(worker_id, {
                'type': 'execute_custom_js',
                'test_id': test_id,
                'script': script,
                'context': context,
                'timeout': timeout
            })
            
            # Send acknowledgment to requesting client
            await self.send_to_client(client_id, {
                'type': 'custom_js_response',
                'test_id': test_id,
                'status': 'queued',
                'worker_id': worker_id
            })
            
            self.logger.info(f"Custom JS job {test_id} sent to worker {worker_id}")
            
        except Exception as e:
            self.logger.error(f"Error handling custom JS request: {e}")
            await self.send_to_client(client_id, {
                'type': 'custom_js_response',
                'status': 'error',
                'error': str(e)
            })
    
    async def handle_plan_dsl_request(self, client_id: str, message: dict):
        """Handle Plan DSL workflow execution request"""
        try:
            test_id = message.get('test_id', str(uuid.uuid4()))
            plan_json = message.get('plan', {})
            
            self.logger.info(f"Plan DSL request from {client_id}: {plan_json.get('name', 'unnamed')}")
            
            # Find available worker with workflow capability
            workflow_workers = [
                worker_id for worker_id, caps in self.client_capabilities.items()
                if 'workflow' in caps and worker_id != client_id
            ]
            
            if not workflow_workers:
                await self.send_to_client(client_id, {
                    'type': 'workflow_response',
                    'test_id': test_id,
                    'status': 'rejected',
                    'error': 'No workers with workflow execution capability available'
                })
                return
            
            # Select worker (for now, just use the first available)
            worker_id = workflow_workers[0]
            
            # Create workflow execution job
            workflow_job = {
                'id': test_id,
                'type': 'workflow',
                'client_id': client_id,
                'worker_id': worker_id,
                'plan': plan_json,
                'created_at': datetime.now().isoformat()
            }
            
            # Send workflow execution request to worker
            await self.send_to_client(worker_id, {
                'type': 'execute_workflow',
                'test_id': test_id,
                'plan': plan_json
            })
            
            # Send acknowledgment to requesting client
            await self.send_to_client(client_id, {
                'type': 'workflow_response',
                'test_id': test_id,
                'status': 'queued',
                'worker_id': worker_id,
                'plan_name': plan_json.get('name', 'Unnamed Workflow')
            })
            
            self.logger.info(f"Workflow job {test_id} sent to worker {worker_id}")
            
        except Exception as e:
            self.logger.error(f"Error handling Plan DSL request: {e}")
            await self.send_to_client(client_id, {
                'type': 'workflow_response',
                'status': 'error',
                'error': str(e)
            })
    
    async def handle_plan_validation_request(self, client_id: str, message: dict):
        """Handle Plan DSL validation request"""
        try:
            plan_json = message.get('plan', {})
            
            self.logger.info(f"Plan validation request from {client_id}")
            
            # Validate plan using parser
            validation_result = self.plan_parser.validate_plan_json(plan_json)
            
            # Send validation result back to client
            await self.send_to_client(client_id, {
                'type': 'plan_validation_result',
                'valid': validation_result['valid'],
                'error': validation_result.get('error'),
                'warnings': validation_result.get('warnings', []),
                'step_count': validation_result.get('step_count', 0),
                'estimated_duration_minutes': validation_result.get('estimated_duration_minutes', 0)
            })
            
            self.logger.info(f"Plan validation completed: valid={validation_result['valid']}")
            
        except Exception as e:
            self.logger.error(f"Error handling plan validation request: {e}")
            await self.send_to_client(client_id, {
                'type': 'plan_validation_result',
                'valid': False,
                'error': str(e)
            })
        
    def get_server_stats(self) -> dict:
        """Get server statistics"""
        uptime = (datetime.now() - self.stats['start_time']).total_seconds()
        
        return {
            'uptime_seconds': uptime,
            'total_connections': self.stats['total_connections'],
            'active_connections': len(self.clients),
            'total_tests': self.stats['total_tests'],
            'total_messages': self.stats['total_messages'],
            'clients': [
                {
                    'id': client_id,
                    'name': info['name'],
                    'status': info['status'],
                    'tests_completed': info['tests_completed']
                }
                for client_id, info in self.clients.items()
            ]
        }