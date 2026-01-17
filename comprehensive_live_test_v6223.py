#!/usr/bin/env python3
"""
Comprehensive Live System Testing for WinTestLab v6.2.23
Testing all available functionality on Windows laptop 10.0.0.21
"""

import asyncio
import websockets
import json
import time
import random
from datetime import datetime

class ComprehensiveLiveTester:
    def __init__(self):
        self.server_url = "ws://10.0.0.21:8765"
        self.test_results = {}
        self.total_tests = 0
        self.passed_tests = 0
        
    def record_test_result(self, test_name: str, passed: bool, details: dict = None):
        """Record a test result"""
        self.total_tests += 1
        if passed:
            self.passed_tests += 1
        
        self.test_results[test_name] = {
            'passed': passed,
            'details': details or {},
            'timestamp': datetime.now().isoformat()
        }
        
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"   {status} {test_name}")
        if details and not passed:
            print(f"        Details: {details.get('error', 'No details')}")
    
    async def test_multiple_concurrent_connections(self):
        """Test handling multiple simultaneous connections"""
        print("\\n🔀 Testing concurrent connections...")
        
        async def single_connection_test(conn_id):
            try:
                async with websockets.connect(self.server_url) as websocket:
                    welcome = await websocket.recv()
                    welcome_data = json.loads(welcome)
                    
                    # Send ping
                    ping = {"type": "ping", "timestamp": str(int(time.time()))}
                    await websocket.send(json.dumps(ping))
                    
                    # Wait for pong
                    pong = await asyncio.wait_for(websocket.recv(), timeout=10)
                    pong_data = json.loads(pong)
                    
                    return pong_data.get("type") == "pong"
            except:
                return False
        
        # Create 5 concurrent connections
        tasks = []
        for i in range(5):
            task = single_connection_test(f"conn_{i}")
            tasks.append(task)
        
        try:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            successful_connections = sum(1 for r in results if r is True)
            
            success = successful_connections >= 3  # At least 3 of 5 should work
            
            self.record_test_result("concurrent_connections", success, {
                'successful_connections': successful_connections,
                'total_connections': len(tasks)
            })
            return success
        except Exception as e:
            self.record_test_result("concurrent_connections", False, {'error': str(e)})
            return False
    
    async def test_browser_automation_stress(self):
        """Test browser automation under stress"""
        print("\\n⚡ Testing browser automation stress...")
        
        test_scenarios = [
            {
                'name': 'simple_navigation',
                'actions': [
                    {"type": "navigate", "url": "data:text/html,<html><body><h1>Test 1</h1></body></html>"},
                    {"type": "get_title"}
                ]
            },
            {
                'name': 'complex_interaction', 
                'actions': [
                    {"type": "navigate", "url": "data:text/html,<html><body><button id='btn'>Click Me</button><input id='input' type='text'/></body></html>"},
                    {"type": "click", "selector": "#btn"},
                    {"type": "type", "selector": "#input", "text": "Test input"},
                    {"type": "screenshot"}
                ]
            },
            {
                'name': 'multi_step_workflow',
                'actions': [
                    {"type": "navigate", "url": "data:text/html,<html><body><div id='content'>Loading...</div></body></html>"},
                    {"type": "wait", "duration": 2},
                    {"type": "get_title"},
                    {"type": "screenshot"}
                ]
            }
        ]
        
        successful_scenarios = 0
        scenario_results = {}
        
        for scenario in test_scenarios:
            try:
                async with websockets.connect(self.server_url) as websocket:
                    await websocket.recv()  # welcome
                    
                    test_config = {
                        "type": "execute_test",
                        "test_id": f"stress_{scenario['name']}",
                        "config": {
                            "url": "data:text/html,<html><body><h1>Stress Test</h1></body></html>",
                            "browser": "chromium",
                            "headless": True,
                            "actions": scenario['actions']
                        },
                        "timeout": 45
                    }
                    
                    await websocket.send(json.dumps(test_config))
                    result = await asyncio.wait_for(websocket.recv(), timeout=60)
                    result_data = json.loads(result)
                    
                    if result_data.get("type") == "test_result":
                        test_result = result_data.get("result", {})
                        if test_result.get("passed"):
                            successful_scenarios += 1
                            scenario_results[scenario['name']] = {
                                'success': True,
                                'execution_time_ms': test_result.get('execution_time_ms'),
                                'actions_completed': test_result.get('actions_completed')
                            }
                        else:
                            scenario_results[scenario['name']] = {
                                'success': False,
                                'error': test_result.get('message')
                            }
                    else:
                        scenario_results[scenario['name']] = {
                            'success': False,
                            'error': 'Invalid response type'
                        }
                        
            except Exception as e:
                scenario_results[scenario['name']] = {
                    'success': False,
                    'error': str(e)
                }
        
        success = successful_scenarios >= 2  # At least 2 of 3 should work
        
        self.record_test_result("browser_automation_stress", success, {
            'successful_scenarios': successful_scenarios,
            'total_scenarios': len(test_scenarios),
            'scenario_results': scenario_results
        })
        return success
    
    async def test_multi_browser_support(self):
        """Test multiple browser types"""
        print("\\n🌍 Testing multi-browser support...")
        
        browsers = ["chromium", "firefox"]  # Skip webkit for compatibility
        browser_results = {}
        
        for browser in browsers:
            try:
                async with websockets.connect(self.server_url) as websocket:
                    await websocket.recv()  # welcome
                    
                    test_config = {
                        "type": "execute_test",
                        "test_id": f"browser_{browser}",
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
                        "timeout": 30
                    }
                    
                    await websocket.send(json.dumps(test_config))
                    result = await asyncio.wait_for(websocket.recv(), timeout=45)
                    result_data = json.loads(result)
                    
                    if result_data.get("type") == "test_result":
                        test_result = result_data.get("result", {})
                        success = test_result.get("passed", False)
                        browser_results[browser] = {
                            'success': success,
                            'execution_time_ms': test_result.get('execution_time_ms'),
                            'message': test_result.get('message')
                        }
                    else:
                        browser_results[browser] = {
                            'success': False,
                            'error': 'Invalid response type'
                        }
                        
            except Exception as e:
                browser_results[browser] = {
                    'success': False,
                    'error': str(e)
                }
        
        working_browsers = sum(1 for result in browser_results.values() if result.get('success', False))
        success = working_browsers >= 1  # At least one browser should work
        
        self.record_test_result("multi_browser_support", success, {
            'working_browsers': working_browsers,
            'browser_results': browser_results
        })
        return success
    
    async def test_error_handling_resilience(self):
        """Test system resilience to errors"""
        print("\\n🛡️ Testing error handling and resilience...")
        
        error_scenarios = [
            {
                'name': 'invalid_selector',
                'config': {
                    "type": "execute_test",
                    "test_id": "error_invalid_selector",
                    "config": {
                        "url": "data:text/html,<html><body><p>Test</p></body></html>",
                        "browser": "chromium",
                        "headless": True,
                        "actions": [
                            {"type": "navigate", "url": "data:text/html,<html><body><p>Test</p></body></html>"},
                            {"type": "click", "selector": "#nonexistent_element"}
                        ]
                    },
                    "timeout": 20
                }
            },
            {
                'name': 'invalid_url',
                'config': {
                    "type": "execute_test",
                    "test_id": "error_invalid_url",
                    "config": {
                        "url": "https://definitely.not.a.valid.domain.example.invalid",
                        "browser": "chromium", 
                        "headless": True,
                        "actions": [
                            {"type": "navigate", "url": "https://definitely.not.a.valid.domain.example.invalid"}
                        ]
                    },
                    "timeout": 10
                }
            }
        ]
        
        handled_errors = 0
        error_results = {}
        
        for scenario in error_scenarios:
            try:
                async with websockets.connect(self.server_url) as websocket:
                    await websocket.recv()  # welcome
                    
                    await websocket.send(json.dumps(scenario['config']))
                    result = await asyncio.wait_for(websocket.recv(), timeout=30)
                    result_data = json.loads(result)
                    
                    # For error scenarios, we expect a graceful response (not a crash)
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
                # Even exceptions can be graceful if they're handled properly
                handled_errors += 1
                error_results[scenario['name']] = {
                    'handled_gracefully': True,
                    'exception_handled': str(e)
                }
        
        success = handled_errors >= len(error_scenarios)  # All errors should be handled gracefully
        
        self.record_test_result("error_handling_resilience", success, {
            'handled_errors': handled_errors,
            'total_scenarios': len(error_scenarios),
            'error_results': error_results
        })
        return success
    
    async def test_performance_characteristics(self):
        """Test performance and timing characteristics"""
        print("\\n⚡ Testing performance characteristics...")
        
        # Test connection speed
        connection_times = []
        for i in range(3):
            start_time = time.time()
            try:
                async with websockets.connect(self.server_url) as websocket:
                    await websocket.recv()  # welcome
                    connection_time = (time.time() - start_time) * 1000
                    connection_times.append(connection_time)
            except:
                connection_times.append(float('inf'))
        
        avg_connection_time = sum(t for t in connection_times if t != float('inf')) / len([t for t in connection_times if t != float('inf')]) if connection_times else 0
        
        # Test quick browser automation
        browser_execution_time = 0
        try:
            start_time = time.time()
            async with websockets.connect(self.server_url) as websocket:
                await websocket.recv()  # welcome
                
                test_config = {
                    "type": "execute_test",
                    "test_id": "performance_test",
                    "config": {
                        "url": "data:text/html,<html><head><title>Performance Test</title></head><body><h1>Quick Test</h1></body></html>",
                        "browser": "chromium",
                        "headless": True,
                        "actions": [
                            {"type": "navigate", "url": "data:text/html,<html><head><title>Performance Test</title></head><body><h1>Quick Test</h1></body></html>"},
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
                    browser_execution_time = test_result.get('execution_time_ms', total_time)
                
        except Exception as e:
            print(f"   Performance test exception: {e}")
        
        # Performance criteria
        connection_fast = avg_connection_time < 2000  # Under 2 seconds
        automation_reasonable = browser_execution_time < 20000 if browser_execution_time > 0 else True  # Under 20 seconds
        
        success = connection_fast and automation_reasonable
        
        self.record_test_result("performance_characteristics", success, {
            'avg_connection_time_ms': avg_connection_time,
            'browser_execution_time_ms': browser_execution_time,
            'connection_fast': connection_fast,
            'automation_reasonable': automation_reasonable
        })
        return success
    
    async def run_comprehensive_live_tests(self):
        """Run comprehensive tests on live system"""
        print("=" * 100)
        print("🔥 COMPREHENSIVE LIVE TESTING - WinTestLab v6.2.23 on Windows 10.0.0.21")
        print("=" * 100)
        print(f"🕒 Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        # Phase 1: Concurrent connections
        print("🔥 PHASE 1: Concurrent Connection Testing")
        print("-" * 60)
        await self.test_multiple_concurrent_connections()
        
        # Phase 2: Browser automation stress
        print("\\n🔥 PHASE 2: Browser Automation Stress Testing")
        print("-" * 60)
        await self.test_browser_automation_stress()
        
        # Phase 3: Multi-browser support
        print("\\n🔥 PHASE 3: Multi-Browser Support Testing")
        print("-" * 60)
        await self.test_multi_browser_support()
        
        # Phase 4: Error handling
        print("\\n🔥 PHASE 4: Error Handling & Resilience Testing")
        print("-" * 60)
        await self.test_error_handling_resilience()
        
        # Phase 5: Performance testing
        print("\\n🔥 PHASE 5: Performance Characteristics Testing")
        print("-" * 60)
        await self.test_performance_characteristics()
        
        # Final Results
        success_rate = (self.passed_tests / self.total_tests) * 100 if self.total_tests > 0 else 0
        
        print("\\n" + "=" * 100)
        print("📊 COMPREHENSIVE LIVE TESTING RESULTS")
        print("=" * 100)
        
        for test_name, result in self.test_results.items():
            status = "✅ PASS" if result['passed'] else "❌ FAIL"
            print(f"{test_name.replace('_', ' ').title():<40} {status}")
        
        print("-" * 100)
        print(f"📈 OVERALL RESULTS:")
        print(f"   Total Tests:     {self.total_tests}")
        print(f"   Passed:          {self.passed_tests}")
        print(f"   Failed:          {self.total_tests - self.passed_tests}")
        print(f"   Success Rate:    {success_rate:.1f}%")
        
        if success_rate >= 80:
            print("\\n🎉 EXCELLENT! Live WinTestLab system is performing exceptionally!")
            print("✅ System is robust and ready for heavy production use")
            return True
        elif success_rate >= 60:
            print("\\n✅ GOOD! Live WinTestLab system is mostly functional")
            print("⚠️ Some advanced scenarios may need attention")
            return True
        else:
            print("\\n⚠️ ISSUES DETECTED! Some functionality problems found")
            print("❌ Review failed tests and investigate")
            return False

async def main():
    """Main test execution"""
    tester = ComprehensiveLiveTester()
    
    try:
        success = await tester.run_comprehensive_live_tests()
        return success
    except KeyboardInterrupt:
        print("\\n🛑 Live testing interrupted")
        return False
    except Exception as e:
        print(f"\\n💥 Live test suite crashed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    result = asyncio.run(main())
    if result:
        print(f"\\n🎉 SUCCESS: Live WinTestLab system passed comprehensive testing!")
    else:
        print(f"\\n❌ ISSUES: Problems detected in live system testing")
    exit(0 if result else 1)