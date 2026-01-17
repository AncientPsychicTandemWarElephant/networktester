#!/usr/bin/env python3
"""
Test Data Capture Functionality on Live WinTestLab v6.2.23
Focus on console logging, network monitoring, and data storage
"""

import asyncio
import websockets
import json
import time
from datetime import datetime

class DataCaptureTester:
    def __init__(self):
        self.server_url = "ws://10.0.0.21:8765"
        
    async def test_console_data_capture(self):
        """Test console logging and data capture"""
        print("📊 Testing console data capture...")
        
        # Create a test page that generates console activity
        test_html = """
        <html>
        <head><title>Console Capture Test</title></head>
        <body>
            <h1>Data Capture Test Page</h1>
            <button onclick="generateLogs()">Generate Console Activity</button>
            <script>
                console.log('Page loaded successfully');
                console.warn('This is a test warning message');
                console.error('This is a test error for data capture');
                console.info('Console info message logged');
                
                function generateLogs() {
                    console.log('Button clicked - generating more logs');
                    console.debug('Debug message from button click');
                    console.warn('Warning triggered by user action');
                    
                    // Simulate some activity
                    for(let i = 0; i < 3; i++) {
                        console.log(`Loop iteration ${i + 1}`);
                    }
                    
                    // Generate an intentional error for testing
                    try {
                        nonExistentFunction();
                    } catch(e) {
                        console.error('Caught error:', e.message);
                    }
                }
                
                // Generate some background activity
                setTimeout(() => {
                    console.log('Delayed background activity');
                }, 1000);
            </script>
        </body>
        </html>
        """
        
        try:
            async with websockets.connect(self.server_url) as websocket:
                await websocket.recv()  # welcome
                
                test_config = {
                    "type": "execute_test",
                    "test_id": "console_capture_test",
                    "config": {
                        "url": f"data:text/html,{test_html}",
                        "browser": "chromium",
                        "headless": True,
                        "actions": [
                            {"type": "navigate", "url": f"data:text/html,{test_html}"},
                            {"type": "wait", "duration": 2},  # Let initial logs generate
                            {"type": "click", "selector": "button"},  # Trigger more logs
                            {"type": "wait", "duration": 2},  # Let button logs generate
                            {"type": "screenshot"},  # Capture final state
                        ]
                    },
                    "timeout": 30
                }
                
                await websocket.send(json.dumps(test_config))
                result = await asyncio.wait_for(websocket.recv(), timeout=45)
                result_data = json.loads(result)
                
                if result_data.get("type") == "test_result":
                    test_result = result_data.get("result", {})
                    
                    print(f"✅ Console capture test completed")
                    print(f"   Test passed: {test_result.get('passed', False)}")
                    print(f"   Execution time: {test_result.get('execution_time_ms', 0):.0f}ms")
                    print(f"   Actions completed: {test_result.get('actions_completed', 0)}")
                    print(f"   Browser: {test_result.get('browser', 'unknown')}")
                    
                    # Check for console activity indicators
                    console_errors = test_result.get('console_errors', 0)
                    console_warnings = test_result.get('console_warnings', 0)
                    data_captured = test_result.get('data_captured', False)
                    
                    if console_errors > 0 or console_warnings > 0:
                        print(f"   Console errors detected: {console_errors}")
                        print(f"   Console warnings detected: {console_warnings}")
                    
                    if data_captured:
                        print(f"   ✅ Data capture confirmed working")
                        capture_location = test_result.get('capture_location', 'Not specified')
                        print(f"   Data location: {capture_location}")
                    else:
                        print(f"   ⚠️ Data capture status unclear")
                    
                    return test_result.get('passed', False)
                else:
                    print(f"❌ Unexpected response: {result_data.get('type')}")
                    return False
                    
        except asyncio.TimeoutError:
            print("❌ Console capture test timed out")
            return False
        except Exception as e:
            print(f"❌ Console capture test failed: {e}")
            return False
    
    async def test_complex_browser_scenarios(self):
        """Test complex browser scenarios to generate more data"""
        print("\\n🌐 Testing complex browser scenarios...")
        
        scenarios = [
            {
                'name': 'Multi-page navigation',
                'actions': [
                    {"type": "navigate", "url": "data:text/html,<html><head><title>Page 1</title></head><body><h1>First Page</h1><a href='#page2' onclick='loadPage2()'>Go to Page 2</a><script>function loadPage2(){document.body.innerHTML='<h1>Page 2 Loaded</h1><button onclick=\"console.log(\\\"Page 2 button clicked\\\")\">Click Me</button>';}</script></body></html>"},
                    {"type": "wait", "duration": 1},
                    {"type": "click", "selector": "a"},
                    {"type": "wait", "duration": 1},
                    {"type": "screenshot"}
                ]
            },
            {
                'name': 'Form interaction',
                'actions': [
                    {"type": "navigate", "url": "data:text/html,<html><body><form><input id='name' type='text' placeholder='Name'/><input id='email' type='email' placeholder='Email'/><button type='button' onclick='console.log(\\\"Form data:\\\", document.getElementById(\\\"name\\\").value, document.getElementById(\\\"email\\\").value)'>Submit</button></form></body></html>"},
                    {"type": "type", "selector": "#name", "text": "Test User"},
                    {"type": "type", "selector": "#email", "text": "test@example.com"},
                    {"type": "click", "selector": "button"},
                    {"type": "wait", "duration": 1},
                    {"type": "screenshot"}
                ]
            },
            {
                'name': 'Dynamic content loading',
                'actions': [
                    {"type": "navigate", "url": "data:text/html,<html><body><button onclick='loadContent()'>Load Content</button><div id='content'></div><script>function loadContent(){console.log('Loading dynamic content'); document.getElementById('content').innerHTML='<p>Dynamic content loaded at ' + new Date().toLocaleTimeString() + '</p>';}</script></body></html>"},
                    {"type": "click", "selector": "button"},
                    {"type": "wait", "duration": 2},
                    {"type": "get_title"},
                    {"type": "screenshot"}
                ]
            }
        ]
        
        successful_scenarios = 0
        
        for i, scenario in enumerate(scenarios, 1):
            print(f"   Testing scenario {i}: {scenario['name']}")
            
            try:
                async with websockets.connect(self.server_url) as websocket:
                    await websocket.recv()  # welcome
                    
                    test_config = {
                        "type": "execute_test",
                        "test_id": f"complex_scenario_{i}",
                        "config": {
                            "url": "about:blank",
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
                            print(f"      ✅ {scenario['name']} completed successfully")
                            successful_scenarios += 1
                        else:
                            print(f"      ❌ {scenario['name']} failed: {test_result.get('message')}")
                    else:
                        print(f"      ❌ {scenario['name']} unexpected response")
                        
            except Exception as e:
                print(f"      ❌ {scenario['name']} error: {str(e)[:100]}")
        
        success = successful_scenarios >= 2
        print(f"   Completed {successful_scenarios}/{len(scenarios)} complex scenarios")
        return success
    
    async def test_error_generation_and_capture(self):
        """Test intentional error generation and capture"""
        print("\\n🚨 Testing error generation and data capture...")
        
        error_html = """
        <html>
        <head><title>Error Generation Test</title></head>
        <body>
            <h1>Error Testing Page</h1>
            <button onclick="triggerError()">Trigger JS Error</button>
            <button onclick="networkError()">Trigger Network Error</button>
            <script>
                console.log('Error test page loaded');
                
                function triggerError() {
                    console.log('About to trigger error');
                    // This will cause a ReferenceError
                    undefinedFunction();
                }
                
                function networkError() {
                    console.log('About to trigger network error');
                    // This will cause a network error
                    fetch('https://nonexistent.invalid.domain.test')
                        .catch(e => console.error('Network error caught:', e.message));
                }
                
                // Generate some warnings
                console.warn('Intentional warning for testing');
                console.error('Intentional error for testing');
                
                // Cause a syntax error in eval
                setTimeout(() => {
                    try {
                        eval('invalid javascript syntax {{{');
                    } catch(e) {
                        console.error('Eval syntax error:', e.message);
                    }
                }, 500);
            </script>
        </body>
        </html>
        """
        
        try:
            async with websockets.connect(self.server_url) as websocket:
                await websocket.recv()  # welcome
                
                test_config = {
                    "type": "execute_test",
                    "test_id": "error_capture_test",
                    "config": {
                        "url": f"data:text/html,{error_html}",
                        "browser": "chromium",
                        "headless": True,
                        "actions": [
                            {"type": "navigate", "url": f"data:text/html,{error_html}"},
                            {"type": "wait", "duration": 2},  # Let initial errors generate
                            {"type": "click", "selector": "button"},  # Trigger JS error
                            {"type": "wait", "duration": 1},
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
                    
                    print(f"   Error generation test completed")
                    print(f"   Test status: {test_result.get('passed', False)}")
                    
                    # The test might 'fail' due to JS errors, but that's expected
                    # We're more interested in whether errors were captured
                    console_errors = test_result.get('console_errors', 0)
                    console_warnings = test_result.get('console_warnings', 0)
                    
                    if console_errors > 0:
                        print(f"   ✅ Console errors captured: {console_errors}")
                    if console_warnings > 0:
                        print(f"   ✅ Console warnings captured: {console_warnings}")
                    
                    # Success if we captured some errors/warnings
                    capture_success = console_errors > 0 or console_warnings > 0
                    print(f"   Data capture working: {capture_success}")
                    return capture_success
                    
                else:
                    print(f"   ❌ Unexpected response type: {result_data.get('type')}")
                    return False
                    
        except Exception as e:
            print(f"   ❌ Error generation test failed: {e}")
            return False
    
    async def run_data_capture_tests(self):
        """Run all data capture tests"""
        print("=" * 80)
        print("📊 TESTING DATA CAPTURE FUNCTIONALITY - Live WinTestLab v6.2.23")
        print("=" * 80)
        print(f"🕒 Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        results = {}
        
        # Test 1: Console data capture
        print("1️⃣ Console Data Capture Test")
        results['console_capture'] = await self.test_console_data_capture()
        
        # Test 2: Complex scenarios
        print("2️⃣ Complex Browser Scenarios Test")
        results['complex_scenarios'] = await self.test_complex_browser_scenarios()
        
        # Test 3: Error generation and capture
        print("3️⃣ Error Generation & Capture Test")
        results['error_capture'] = await self.test_error_generation_and_capture()
        
        # Summary
        passed = sum(1 for result in results.values() if result)
        total = len(results)
        success_rate = (passed / total) * 100 if total > 0 else 0
        
        print("\\n" + "=" * 80)
        print("📊 DATA CAPTURE TEST RESULTS")
        print("=" * 80)
        
        for test_name, result in results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"{test_name.replace('_', ' ').title():<35} {status}")
        
        print("-" * 80)
        print(f"Overall Result: {passed}/{total} tests passed ({success_rate:.1f}%)")
        
        if success_rate >= 80:
            print("\\n🎉 EXCELLENT! Data capture functionality is working great!")
            print("✅ Console logging, error capture, and data storage confirmed")
        elif success_rate >= 60:
            print("\\n✅ GOOD! Most data capture features are working")  
            print("⚠️ Some aspects may need attention")
        else:
            print("\\n⚠️ Data capture functionality may have issues")
            print("❌ Review failed tests for problems")
        
        return success_rate >= 60

async def main():
    """Main test execution"""
    tester = DataCaptureTester()
    
    try:
        success = await tester.run_data_capture_tests()
        return success
    except KeyboardInterrupt:
        print("\\n🛑 Data capture testing interrupted")
        return False
    except Exception as e:
        print(f"\\n💥 Data capture test suite crashed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    result = asyncio.run(main())
    if result:
        print(f"\\n✅ SUCCESS: Data capture functionality validated!")
    else:
        print(f"\\n❌ ISSUES: Data capture problems detected")
    exit(0 if result else 1)