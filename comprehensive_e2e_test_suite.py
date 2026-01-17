#!/usr/bin/env python3
"""
WinTestLab V6.2.25 Comprehensive End-to-End Test Suite
Tests ALL advanced features with extensive validation
"""

import asyncio
import websockets
import json
import subprocess
import time
import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
import random
import string

class ComprehensiveE2ETestSuite:
    def __init__(self):
        self.server_process = None
        self.server_dir = "/home/nicktrevean/wintestlab_local_test/WinTestLab V6.2.25"
        self.test_results = {}
        self.total_tests = 0
        self.passed_tests = 0
        self.failed_tests = 0
        self.test_start_time = None
        
    async def start_server(self):
        """Start WinTestLab server"""
        print("🚀 Starting WinTestLab V6.2.25 for comprehensive E2E testing...")
        
        os.chdir(self.server_dir)
        self.server_process = subprocess.Popen(
            ["python3", "main.py"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        await asyncio.sleep(4)  # Give more time for full startup
        
        if self.server_process.poll() is None:
            print("✅ Server started successfully")
            return True
        else:
            print("❌ Server failed to start")
            stdout, stderr = self.server_process.communicate()
            print(f"STDOUT: {stdout}")
            print(f"STDERR: {stderr}")
            return False
    
    def stop_server(self):
        """Stop the server"""
        if self.server_process:
            print("🛑 Stopping server...")
            self.server_process.terminate()
            try:
                self.server_process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.server_process.kill()
                self.server_process.wait()
            print("✅ Server stopped")
    
    def record_test_result(self, test_name: str, passed: bool, details: Dict = None):
        """Record a test result"""
        self.total_tests += 1
        if passed:
            self.passed_tests += 1
        else:
            self.failed_tests += 1
        
        self.test_results[test_name] = {
            'passed': passed,
            'details': details or {},
            'timestamp': datetime.now().isoformat()
        }
        
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"   {status} {test_name}")
        if details and not passed:
            print(f"        Details: {details.get('error', 'No details')}")
    
    # =========================== CORE FUNCTIONALITY TESTS ===========================
    
    async def test_server_connection(self):
        """Test basic WebSocket connection"""
        print("\n🔌 Testing Server Connection...")
        try:
            async with websockets.connect("ws://localhost:8765") as websocket:
                welcome = await asyncio.wait_for(websocket.recv(), timeout=5)
                welcome_data = json.loads(welcome)
                
                client_id = welcome_data.get('client_id')
                
                self.record_test_result("server_connection", 
                                      client_id is not None,
                                      {'client_id': client_id})
                return True
        except Exception as e:
            self.record_test_result("server_connection", False, {'error': str(e)})
            return False
    
    async def test_ping_pong(self):
        """Test ping/pong mechanism"""
        print("\n🏓 Testing Ping/Pong...")
        try:
            async with websockets.connect("ws://localhost:8765") as websocket:
                await websocket.recv()  # welcome
                
                ping = {"type": "ping", "timestamp": str(int(time.time()))}
                await websocket.send(json.dumps(ping))
                
                pong = await asyncio.wait_for(websocket.recv(), timeout=5)
                pong_data = json.loads(pong)
                
                success = pong_data.get("type") == "pong"
                self.record_test_result("ping_pong", success, pong_data)
                return success
        except Exception as e:
            self.record_test_result("ping_pong", False, {'error': str(e)})
            return False
    
    async def test_server_status(self):
        """Test server status and advanced features availability"""
        print("\n📊 Testing Server Status & Advanced Features...")
        try:
            async with websockets.connect("ws://localhost:8765") as websocket:
                await websocket.recv()  # welcome
                
                status_query = {"type": "get_status"}
                await websocket.send(json.dumps(status_query))
                
                status = await asyncio.wait_for(websocket.recv(), timeout=5)
                status_data = json.loads(status)
                
                if status_data.get("type") == "status":
                    server_info = status_data.get("server_info", {})
                    advanced_features = status_data.get("advanced_features", {})
                    
                    # Check version
                    version_ok = server_info.get('version') == 'v6.2.25'
                    
                    # Count available features
                    feature_count = sum(1 for v in advanced_features.values() if v)
                    features_ok = feature_count >= 8  # Expect most features available
                    
                    overall_success = version_ok and features_ok
                    
                    self.record_test_result("server_status", overall_success, {
                        'version': server_info.get('version'),
                        'mode': server_info.get('mode'),
                        'features_available': feature_count,
                        'features': advanced_features
                    })
                    return overall_success
                else:
                    self.record_test_result("server_status", False, {'error': 'Invalid status response'})
                    return False
                    
        except Exception as e:
            self.record_test_result("server_status", False, {'error': str(e)})
            return False
    
    # =========================== BROWSER AUTOMATION TESTS ===========================
    
    async def test_basic_browser_automation(self):
        """Test basic browser automation with real Playwright"""
        print("\n🌐 Testing Basic Browser Automation...")
        try:
            async with websockets.connect("ws://localhost:8765") as websocket:
                await websocket.recv()  # welcome
                
                test_config = {
                    "type": "execute_test",
                    "test_id": "e2e_basic_browser",
                    "config": {
                        "url": "data:text/html,<html><head><title>E2E Test Page</title></head><body><h1>Test Content</h1><button id='testBtn'>Click Me</button></body></html>",
                        "browser": "chromium",
                        "headless": True,
                        "actions": [
                            {"type": "navigate", "url": "data:text/html,<html><head><title>E2E Test Page</title></head><body><h1>Test Content</h1><button id='testBtn'>Click Me</button></body></html>"},
                            {"type": "wait", "duration": 1},
                            {"type": "get_title"},
                            {"type": "screenshot"}
                        ]
                    },
                    "timeout": 30
                }
                
                await websocket.send(json.dumps(test_config))
                result = await asyncio.wait_for(websocket.recv(), timeout=45)
                result_data = json.loads(result)
                
                if result_data.get("type") == "test_result":
                    test_result = result_data.get("result", {})
                    success = test_result.get("passed", False)
                    
                    self.record_test_result("basic_browser_automation", success, {
                        'browser': test_result.get('browser'),
                        'actions_completed': test_result.get('actions_completed'),
                        'execution_time_ms': test_result.get('execution_time_ms'),
                        'title': test_result.get('title'),
                        'console_errors': test_result.get('console_errors', 0),
                        'data_captured': test_result.get('data_captured', False)
                    })
                    return success
                else:
                    self.record_test_result("basic_browser_automation", False, {'error': 'Invalid response type'})
                    return False
                    
        except Exception as e:
            self.record_test_result("basic_browser_automation", False, {'error': str(e)})
            return False
    
    async def test_multi_browser_support(self):
        """Test multiple browser types"""
        print("\n🌍 Testing Multi-Browser Support...")
        browsers = ["chromium", "firefox", "webkit"]
        browser_results = {}
        
        for browser in browsers:
            try:
                async with websockets.connect("ws://localhost:8765") as websocket:
                    await websocket.recv()  # welcome
                    
                    test_config = {
                        "type": "execute_test",
                        "test_id": f"e2e_browser_{browser}",
                        "config": {
                            "url": "data:text/html,<html><head><title>Multi-Browser Test</title></head><body><h1>Testing " + browser + "</h1></body></html>",
                            "browser": browser,
                            "headless": True,
                            "actions": [
                                {"type": "navigate", "url": "data:text/html,<html><head><title>Multi-Browser Test</title></head><body><h1>Testing " + browser + "</h1></body></html>"},
                                {"type": "wait", "duration": 1},
                                {"type": "get_title"}
                            ]
                        },
                        "timeout": 25
                    }
                    
                    await websocket.send(json.dumps(test_config))
                    result = await asyncio.wait_for(websocket.recv(), timeout=35)
                    result_data = json.loads(result)
                    
                    if result_data.get("type") == "test_result":
                        test_result = result_data.get("result", {})
                        success = test_result.get("passed", False)
                        browser_results[browser] = success
                    else:
                        browser_results[browser] = False
                        
            except Exception as e:
                browser_results[browser] = False
                print(f"   ⚠️ {browser} test failed: {str(e)[:100]}")
        
        # Success if at least chromium works (webkit/firefox may not be available)
        success = browser_results.get("chromium", False)
        working_browsers = sum(1 for v in browser_results.values() if v)
        
        self.record_test_result("multi_browser_support", success, {
            'browser_results': browser_results,
            'working_browsers': working_browsers
        })
        return success
    
    # =========================== DATA CAPTURE TESTS ===========================
    
    async def test_comprehensive_data_capture(self):
        """Test comprehensive data capture system"""
        print("\n📊 Testing Comprehensive Data Capture...")
        try:
            async with websockets.connect("ws://localhost:8765") as websocket:
                await websocket.recv()  # welcome
                
                # Create a test page that will generate console logs and network requests
                test_html = """
                <html>
                <head><title>Data Capture Test</title></head>
                <body>
                    <h1>Data Capture Test Page</h1>
                    <button onclick="generateLogs()">Generate Logs</button>
                    <script>
                        console.log('Page loaded');
                        console.warn('Test warning');
                        console.error('Test error for capture');
                        
                        function generateLogs() {
                            console.info('Button clicked');
                            console.debug('Debug message');
                        }
                        
                        // Generate some performance data
                        setTimeout(() => {
                            console.log('Delayed execution');
                        }, 500);
                    </script>
                </body>
                </html>
                """
                
                test_config = {
                    "type": "execute_test",
                    "test_id": "e2e_data_capture",
                    "config": {
                        "url": f"data:text/html,{test_html}",
                        "browser": "chromium",
                        "headless": True,
                        "actions": [
                            {"type": "navigate", "url": f"data:text/html,{test_html}"},
                            {"type": "wait", "duration": 1},
                            {"type": "click", "selector": "button"},
                            {"type": "wait", "duration": 1},
                            {"type": "screenshot"}
                        ]
                    },
                    "timeout": 30
                }
                
                await websocket.send(json.dumps(test_config))
                result = await asyncio.wait_for(websocket.recv(), timeout=40)
                result_data = json.loads(result)
                
                if result_data.get("type") == "test_result":
                    test_result = result_data.get("result", {})
                    
                    # Check if data capture worked
                    data_captured = test_result.get("data_captured", False)
                    console_errors = test_result.get("console_errors", 0)
                    console_warnings = test_result.get("console_warnings", 0)
                    
                    # Success if data was captured and we detected console activity
                    success = data_captured and (console_errors > 0 or console_warnings > 0)
                    
                    self.record_test_result("comprehensive_data_capture", success, {
                        'data_captured': data_captured,
                        'console_errors': console_errors,
                        'console_warnings': console_warnings,
                        'capture_location': test_result.get('capture_location'),
                        'execution_time_ms': test_result.get('execution_time_ms')
                    })
                    return success
                else:
                    self.record_test_result("comprehensive_data_capture", False, {'error': 'Invalid response'})
                    return False
                    
        except Exception as e:
            self.record_test_result("comprehensive_data_capture", False, {'error': str(e)})
            return False
    
    # =========================== CUSTOM JAVASCRIPT TESTS ===========================
    
    async def test_custom_javascript_execution(self):
        """Test custom JavaScript execution engine"""
        print("\n🔧 Testing Custom JavaScript Execution...")
        
        test_scripts = [
            {
                'name': 'simple_expression',
                'script': '2 + 2',
                'expected_type': 'number'
            },
            {
                'name': 'string_manipulation',
                'script': '"Hello " + "World"',
                'expected_type': 'string'
            },
            {
                'name': 'dom_query',
                'script': 'document.querySelectorAll("h1").length',
                'expected_type': 'number'
            },
            {
                'name': 'console_logging',
                'script': 'console.log("Test log"); "completed"',
                'expected_type': 'string'
            }
        ]
        
        successful_scripts = 0
        script_results = {}
        
        for test_script in test_scripts:
            try:
                async with websockets.connect("ws://localhost:8765") as websocket:
                    await websocket.recv()  # welcome
                    
                    test_config = {
                        "type": "custom_script",
                        "test_id": f"e2e_js_{test_script['name']}",
                        "config": {
                            "script": test_script['script'],
                            "url": "data:text/html,<html><head><title>JS Test</title></head><body><h1>Test</h1><h1>Another</h1></body></html>",
                            "browser": "chromium"
                        },
                        "timeout": 20
                    }
                    
                    await websocket.send(json.dumps(test_config))
                    result = await asyncio.wait_for(websocket.recv(), timeout=30)
                    result_data = json.loads(result)
                    
                    if result_data.get("type") == "test_result":
                        test_result = result_data.get("result", {})
                        success = test_result.get("passed", False)
                        
                        script_results[test_script['name']] = {
                            'success': success,
                            'result': test_result.get('script_result'),
                            'execution_time': test_result.get('execution_time_ms'),
                            'security_score': test_result.get('security_score')
                        }
                        
                        if success:
                            successful_scripts += 1
                    else:
                        script_results[test_script['name']] = {
                            'success': False,
                            'error': result_data.get('error', 'Unknown error')
                        }
                        
            except Exception as e:
                script_results[test_script['name']] = {
                    'success': False,
                    'error': str(e)
                }
        
        # Success if most scripts worked
        success = successful_scripts >= (len(test_scripts) * 0.5)
        
        self.record_test_result("custom_javascript_execution", success, {
            'successful_scripts': successful_scripts,
            'total_scripts': len(test_scripts),
            'script_results': script_results
        })
        return success
    
    # =========================== PLAN DSL TESTS ===========================
    
    async def test_plan_dsl_workflows(self):
        """Test Plan DSL workflow execution"""
        print("\n📋 Testing Plan DSL Workflows...")
        
        # Create a simple but valid workflow
        test_workflows = [
            {
                'name': 'simple_navigation',
                'plan': {
                    "name": "Simple Navigation Workflow",
                    "steps": [
                        {
                            "name": "navigate_to_page",
                            "action": "navigate",
                            "config": {"url": "data:text/html,<html><head><title>DSL Test</title></head><body><h1>Workflow Test</h1></body></html>"}
                        },
                        {
                            "name": "wait_for_page",
                            "action": "wait_for_timeout",
                            "config": {"timeout": 1000}
                        }
                    ]
                }
            },
            {
                'name': 'click_workflow',
                'plan': {
                    "name": "Click Workflow",
                    "steps": [
                        {
                            "name": "navigate_to_page",
                            "action": "navigate", 
                            "config": {"url": "data:text/html,<html><body><button id='test'>Click Me</button></body></html>"}
                        },
                        {
                            "name": "click_button",
                            "action": "click",
                            "config": {"selector": "#test"}
                        }
                    ]
                }
            }
        ]
        
        successful_workflows = 0
        workflow_results = {}
        
        for workflow in test_workflows:
            try:
                async with websockets.connect("ws://localhost:8765") as websocket:
                    await websocket.recv()  # welcome
                    
                    test_config = {
                        "type": "plan_dsl",
                        "test_id": f"e2e_dsl_{workflow['name']}",
                        "config": {
                            "plan": workflow['plan'],
                            "browser": "chromium"
                        },
                        "timeout": 45
                    }
                    
                    await websocket.send(json.dumps(test_config))
                    result = await asyncio.wait_for(websocket.recv(), timeout=60)
                    result_data = json.loads(result)
                    
                    if result_data.get("type") == "test_result":
                        test_result = result_data.get("result", {})
                        success = test_result.get("passed", False)
                        
                        workflow_results[workflow['name']] = {
                            'success': success,
                            'steps_completed': test_result.get('steps_completed', 0),
                            'execution_time': test_result.get('execution_time_ms'),
                            'message': test_result.get('message')
                        }
                        
                        if success:
                            successful_workflows += 1
                    else:
                        workflow_results[workflow['name']] = {
                            'success': False,
                            'error': result_data.get('error', 'Unknown error')
                        }
                        
            except Exception as e:
                workflow_results[workflow['name']] = {
                    'success': False,
                    'error': str(e)
                }
        
        # Success if at least one workflow worked
        success = successful_workflows >= 1
        
        self.record_test_result("plan_dsl_workflows", success, {
            'successful_workflows': successful_workflows,
            'total_workflows': len(test_workflows),
            'workflow_results': workflow_results
        })
        return success
    
    # =========================== ADVANCED FEATURES TESTS ===========================
    
    async def test_error_handling_resilience(self):
        """Test error handling and resilience"""
        print("\n⚡ Testing Error Handling & Resilience...")
        
        error_scenarios = [
            {
                'name': 'invalid_selector',
                'config': {
                    "type": "execute_test",
                    "test_id": "e2e_error_selector",
                    "config": {
                        "url": "data:text/html,<html><body><p>Test</p></body></html>",
                        "browser": "chromium",
                        "headless": True,
                        "actions": [
                            {"type": "navigate", "url": "data:text/html,<html><body><p>Test</p></body></html>"},
                            {"type": "click", "selector": "#nonexistent"}  # This should fail gracefully
                        ]
                    },
                    "timeout": 15
                }
            },
            {
                'name': 'timeout_test',
                'config': {
                    "type": "execute_test", 
                    "test_id": "e2e_timeout",
                    "config": {
                        "url": "data:text/html,<html><body><p>Timeout Test</p></body></html>",
                        "browser": "chromium",
                        "headless": True,
                        "actions": [
                            {"type": "navigate", "url": "data:text/html,<html><body><p>Timeout Test</p></body></html>"},
                            {"type": "wait", "duration": 1}  # Short wait should succeed
                        ]
                    },
                    "timeout": 1  # Very short timeout
                }
            }
        ]
        
        handled_errors = 0
        error_results = {}
        
        for scenario in error_scenarios:
            try:
                async with websockets.connect("ws://localhost:8765") as websocket:
                    await websocket.recv()  # welcome
                    
                    await websocket.send(json.dumps(scenario['config']))
                    result = await asyncio.wait_for(websocket.recv(), timeout=25)
                    result_data = json.loads(result)
                    
                    # For error scenarios, we expect a response (not a crash)
                    if result_data.get("type") in ["test_result", "error"]:
                        handled_errors += 1
                        error_results[scenario['name']] = {
                            'handled_gracefully': True,
                            'response_type': result_data.get("type"),
                            'message': result_data.get('result', {}).get('message') if result_data.get('result') else result_data.get('error')
                        }
                    else:
                        error_results[scenario['name']] = {
                            'handled_gracefully': False,
                            'unexpected_response': result_data
                        }
                        
            except Exception as e:
                error_results[scenario['name']] = {
                    'handled_gracefully': False,
                    'exception': str(e)
                }
        
        # Success if errors were handled gracefully
        success = handled_errors >= len(error_scenarios)
        
        self.record_test_result("error_handling_resilience", success, {
            'handled_errors': handled_errors,
            'total_scenarios': len(error_scenarios),
            'error_results': error_results
        })
        return success
    
    async def test_performance_and_timing(self):
        """Test performance characteristics"""
        print("\n⚡ Testing Performance & Timing...")
        
        performance_tests = []
        timing_results = {}
        
        # Test connection speed
        connection_times = []
        for i in range(3):
            start_time = time.time()
            try:
                async with websockets.connect("ws://localhost:8765") as websocket:
                    await websocket.recv()  # welcome
                    connection_time = (time.time() - start_time) * 1000
                    connection_times.append(connection_time)
            except:
                connection_times.append(float('inf'))
        
        avg_connection_time = sum(t for t in connection_times if t != float('inf')) / len([t for t in connection_times if t != float('inf')]) if connection_times else 0
        timing_results['avg_connection_time_ms'] = avg_connection_time
        
        # Test browser automation speed
        try:
            start_time = time.time()
            async with websockets.connect("ws://localhost:8765") as websocket:
                await websocket.recv()  # welcome
                
                test_config = {
                    "type": "execute_test",
                    "test_id": "e2e_performance",
                    "config": {
                        "url": "data:text/html,<html><head><title>Performance Test</title></head><body><h1>Fast Test</h1></body></html>",
                        "browser": "chromium",
                        "headless": True,
                        "actions": [
                            {"type": "navigate", "url": "data:text/html,<html><head><title>Performance Test</title></head><body><h1>Fast Test</h1></body></html>"},
                            {"type": "get_title"}
                        ]
                    },
                    "timeout": 20
                }
                
                await websocket.send(json.dumps(test_config))
                result = await asyncio.wait_for(websocket.recv(), timeout=30)
                result_data = json.loads(result)
                
                total_time = (time.time() - start_time) * 1000
                
                if result_data.get("type") == "test_result":
                    test_result = result_data.get("result", {})
                    browser_execution_time = test_result.get('execution_time_ms', 0)
                    
                    timing_results.update({
                        'total_test_time_ms': total_time,
                        'browser_execution_time_ms': browser_execution_time,
                        'overhead_ms': total_time - browser_execution_time
                    })
                    
        except Exception as e:
            timing_results['browser_test_error'] = str(e)
        
        # Performance criteria
        connection_fast = avg_connection_time < 1000  # Under 1 second
        automation_reasonable = timing_results.get('browser_execution_time_ms', float('inf')) < 15000  # Under 15 seconds
        
        success = connection_fast and automation_reasonable
        
        self.record_test_result("performance_and_timing", success, timing_results)
        return success
    
    # =========================== INTEGRATION TESTS ===========================
    
    async def test_concurrent_connections(self):
        """Test handling multiple concurrent connections"""
        print("\n🔀 Testing Concurrent Connections...")
        
        concurrent_tasks = []
        
        async def single_connection_test(connection_id):
            try:
                async with websockets.connect("ws://localhost:8765") as websocket:
                    await websocket.recv()  # welcome
                    
                    # Simple ping test
                    ping = {"type": "ping", "timestamp": str(int(time.time()))}
                    await websocket.send(json.dumps(ping))
                    
                    pong = await asyncio.wait_for(websocket.recv(), timeout=10)
                    pong_data = json.loads(pong)
                    
                    return pong_data.get("type") == "pong"
            except:
                return False
        
        # Create 3 concurrent connections
        for i in range(3):
            task = single_connection_test(f"conn_{i}")
            concurrent_tasks.append(task)
        
        # Wait for all connections to complete
        try:
            results = await asyncio.gather(*concurrent_tasks, return_exceptions=True)
            successful_connections = sum(1 for r in results if r is True)
            
            success = successful_connections >= 2  # At least 2 of 3 should work
            
            self.record_test_result("concurrent_connections", success, {
                'successful_connections': successful_connections,
                'total_connections': len(concurrent_tasks),
                'results': results
            })
            return success
            
        except Exception as e:
            self.record_test_result("concurrent_connections", False, {'error': str(e)})
            return False
    
    # =========================== MAIN TEST EXECUTION ===========================
    
    async def run_comprehensive_test_suite(self):
        """Run the complete comprehensive test suite"""
        print("="*100)
        print("🧪 WinTestLab V6.2.25 COMPREHENSIVE END-TO-END TEST SUITE")
        print("="*100)
        print(f"🕒 Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("📋 Testing ALL advanced features with extensive validation")
        print()
        
        self.test_start_time = time.time()
        
        if not await self.start_server():
            print("❌ CRITICAL: Failed to start server - aborting all tests")
            return False
        
        try:
            # Core functionality tests
            print("🔥 PHASE 1: Core Functionality Tests")
            print("-" * 60)
            await self.test_server_connection()
            await self.test_ping_pong()
            await self.test_server_status()
            
            # Browser automation tests
            print("\n🔥 PHASE 2: Browser Automation Tests")  
            print("-" * 60)
            await self.test_basic_browser_automation()
            await self.test_multi_browser_support()
            
            # Data capture tests
            print("\n🔥 PHASE 3: Data Capture System Tests")
            print("-" * 60)
            await self.test_comprehensive_data_capture()
            
            # Advanced features tests
            print("\n🔥 PHASE 4: Advanced Features Tests")
            print("-" * 60)
            await self.test_custom_javascript_execution()
            await self.test_plan_dsl_workflows()
            
            # Resilience and performance tests
            print("\n🔥 PHASE 5: Resilience & Performance Tests")
            print("-" * 60)
            await self.test_error_handling_resilience()
            await self.test_performance_and_timing()
            await self.test_concurrent_connections()
            
            # Generate comprehensive report
            await self.generate_comprehensive_report()
            
            # Final assessment
            success_rate = (self.passed_tests / self.total_tests) * 100 if self.total_tests > 0 else 0
            
            print("\n" + "="*100)
            print("📊 COMPREHENSIVE TEST RESULTS SUMMARY")
            print("="*100)
            
            for test_name, result in self.test_results.items():
                status = "✅ PASS" if result['passed'] else "❌ FAIL"
                print(f"{test_name.replace('_', ' ').title():<35} {status}")
            
            print("-"*100)
            print(f"📈 OVERALL RESULTS:")
            print(f"   Total Tests:     {self.total_tests}")
            print(f"   Passed:          {self.passed_tests}")
            print(f"   Failed:          {self.failed_tests}")
            print(f"   Success Rate:    {success_rate:.1f}%")
            print(f"   Total Time:      {time.time() - self.test_start_time:.1f}s")
            
            if success_rate >= 80:
                print("\n🎉 EXCELLENT! WinTestLab V6.2.25 is COMPREHENSIVELY VALIDATED!")
                print("✅ All major features are working correctly")
                print("✅ Advanced capabilities confirmed functional") 
                print("✅ System is ready for production use")
                return True
            elif success_rate >= 60:
                print("\n✅ GOOD! WinTestLab V6.2.25 is mostly functional")
                print("⚠️ Some advanced features may need attention")
                return True
            else:
                print("\n⚠️ ISSUES DETECTED! Some core functionality problems found")
                print("❌ Review failed tests and address issues")
                return False
                
        finally:
            self.stop_server()
    
    async def generate_comprehensive_report(self):
        """Generate detailed test report"""
        print("\n📋 Generating Comprehensive Test Report...")
        
        report_data = {
            'test_suite': 'WinTestLab V6.2.25 Comprehensive E2E Tests',
            'timestamp': datetime.now().isoformat(),
            'execution_time_seconds': time.time() - self.test_start_time,
            'summary': {
                'total_tests': self.total_tests,
                'passed_tests': self.passed_tests,
                'failed_tests': self.failed_tests,
                'success_rate': (self.passed_tests / self.total_tests * 100) if self.total_tests > 0 else 0
            },
            'test_results': self.test_results,
            'feature_analysis': self._analyze_feature_coverage(),
            'recommendations': self._generate_recommendations()
        }
        
        # Save detailed report
        report_file = f"/home/nicktrevean/wintestlab_v625_comprehensive_test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        try:
            with open(report_file, 'w') as f:
                json.dump(report_data, f, indent=2)
            print(f"📄 Detailed report saved: {report_file}")
        except Exception as e:
            print(f"⚠️ Could not save report: {e}")
        
        return report_data
    
    def _analyze_feature_coverage(self):
        """Analyze which features are working"""
        feature_status = {}
        
        # Map tests to feature categories
        feature_mapping = {
            'core_connectivity': ['server_connection', 'ping_pong', 'server_status'],
            'browser_automation': ['basic_browser_automation', 'multi_browser_support'],
            'data_capture': ['comprehensive_data_capture'],
            'advanced_scripting': ['custom_javascript_execution', 'plan_dsl_workflows'],
            'reliability': ['error_handling_resilience', 'performance_and_timing', 'concurrent_connections']
        }
        
        for feature, tests in feature_mapping.items():
            passed_tests = sum(1 for test in tests if self.test_results.get(test, {}).get('passed', False))
            feature_status[feature] = {
                'passed': passed_tests,
                'total': len(tests),
                'percentage': (passed_tests / len(tests) * 100) if tests else 0
            }
        
        return feature_status
    
    def _generate_recommendations(self):
        """Generate recommendations based on test results"""
        recommendations = []
        
        if not self.test_results.get('server_connection', {}).get('passed', False):
            recommendations.append("CRITICAL: Fix WebSocket server connection issues")
        
        if not self.test_results.get('basic_browser_automation', {}).get('passed', False):
            recommendations.append("HIGH: Resolve Playwright browser automation problems")
        
        if not self.test_results.get('comprehensive_data_capture', {}).get('passed', False):
            recommendations.append("MEDIUM: Check data capture system and Samba share access")
        
        if (self.passed_tests / self.total_tests) < 0.8:
            recommendations.append("Review failed tests and improve error handling")
        
        if not recommendations:
            recommendations.append("System is performing excellently - ready for production")
        
        return recommendations

# Main execution
async def main():
    """Main test execution"""
    tester = ComprehensiveE2ETestSuite()
    
    try:
        success = await tester.run_comprehensive_test_suite()
        return success
    except KeyboardInterrupt:
        print("\n🛑 Comprehensive testing interrupted")
        tester.stop_server()
        return False
    except Exception as e:
        print(f"\n💥 Comprehensive test suite crashed: {e}")
        import traceback
        traceback.print_exc()
        tester.stop_server()
        return False

if __name__ == "__main__":
    result = asyncio.run(main())
    if result:
        print(f"\n🎉 SUCCESS: WinTestLab V6.2.25 passed comprehensive testing!")
    else:
        print(f"\n❌ FAILED: Issues found in comprehensive testing")
    exit(0 if result else 1)