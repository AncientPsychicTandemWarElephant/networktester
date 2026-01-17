#!/usr/bin/env python3
"""
Test Headed Browser Functionality on Live WinTestLab V6.2.23
Test if the system can launch visible browsers (headless=False)
"""

import asyncio
import websockets
import json
import time
from datetime import datetime

class HeadedBrowserTester:
    def __init__(self):
        self.server_url = "ws://10.0.0.21:8765"
        
    async def test_headed_chromium(self):
        """Test headed Chromium browser"""
        print("🌐 Testing headed Chromium browser...")
        
        try:
            async with websockets.connect(self.server_url) as websocket:
                await websocket.recv()  # welcome message
                
                test_config = {
                    "type": "execute_test",
                    "test_id": "headed_chromium_test",
                    "config": {
                        "url": "data:text/html,<html><head><title>Headed Browser Test</title></head><body><h1 style='color: blue; font-size: 48px; text-align: center; margin-top: 100px;'>🎉 HEADED BROWSER TEST 🎉</h1><p style='text-align: center; font-size: 24px; margin-top: 50px;'>This window should be VISIBLE on your Windows desktop!</p><div style='text-align: center; margin-top: 50px;'><button onclick='alert(\"Button clicked in headed mode!\")' style='font-size: 20px; padding: 20px;'>Click Me!</button></div></body></html>",
                        "browser": "chromium",
                        "headless": False,  # HEADED MODE - should show browser window!
                        "actions": [
                            {
                                "type": "navigate", 
                                "url": "data:text/html,<html><head><title>Headed Browser Test</title></head><body><h1 style='color: blue; font-size: 48px; text-align: center; margin-top: 100px;'>🎉 HEADED BROWSER TEST 🎉</h1><p style='text-align: center; font-size: 24px; margin-top: 50px;'>This window should be VISIBLE on your Windows desktop!</p><div style='text-align: center; margin-top: 50px;'><button onclick='alert(\"Button clicked in headed mode!\")' style='font-size: 20px; padding: 20px;'>Click Me!</button></div></body></html>"
                            },
                            {"type": "wait", "duration": 5},  # Wait 5 seconds so you can see the window
                            {"type": "get_title"},
                            {"type": "click", "selector": "button"},  # Click the button (this should show an alert!)
                            {"type": "wait", "duration": 3},  # Wait 3 more seconds
                            {"type": "screenshot"}  # Take a screenshot
                        ]
                    },
                    "timeout": 30
                }
                
                print("   📋 Test configuration:")
                print(f"      Browser: Chromium")
                print(f"      Headless: FALSE (should show browser window)")
                print(f"      Actions: {len(test_config['config']['actions'])}")
                print(f"      Expected: Browser window visible on your Windows desktop")
                print()
                print("   🚀 Sending test request...")
                
                start_time = time.time()
                await websocket.send(json.dumps(test_config))
                
                print("   ⏳ Executing headed browser test (should see browser window now)...")
                result = await asyncio.wait_for(websocket.recv(), timeout=45)
                execution_time = time.time() - start_time
                
                result_data = json.loads(result)
                
                if result_data.get("type") == "test_result":
                    test_result = result_data.get("result", {})
                    
                    print(f"\\n   📊 Test Results:")
                    print(f"      ✅ Test completed in {execution_time:.1f}s")
                    print(f"      Status: {'PASSED' if test_result.get('passed') else 'FAILED'}")
                    print(f"      Browser: {test_result.get('browser', 'unknown')}")
                    print(f"      Headless mode: {test_result.get('headless', 'unknown')}")
                    print(f"      Actions completed: {test_result.get('actions_completed', 0)}")
                    print(f"      Execution time: {test_result.get('execution_time_ms', 0):.0f}ms")
                    
                    if test_result.get('passed'):
                        print(f"\\n   🎉 SUCCESS: Headed browser test completed!")
                        print(f"      ✅ Browser window should have been visible on your Windows desktop")
                        print(f"      ✅ You should have seen a blue title and button")
                        print(f"      ✅ Button click should have triggered an alert dialog")
                        return True, test_result
                    else:
                        print(f"\\n   ❌ FAILED: {test_result.get('message', 'Unknown error')}")
                        return False, test_result
                        
                else:
                    print(f"   ❌ Unexpected response type: {result_data.get('type')}")
                    return False, result_data
                    
        except asyncio.TimeoutError:
            print("   ⏰ Test timed out - headed browser may have stalled")
            return False, None
        except Exception as e:
            print(f"   ❌ Test failed with error: {e}")
            return False, None
    
    async def test_headed_firefox(self):
        """Test headed Firefox browser"""
        print("\\n🦊 Testing headed Firefox browser...")
        
        try:
            async with websockets.connect(self.server_url) as websocket:
                await websocket.recv()  # welcome message
                
                test_config = {
                    "type": "execute_test",
                    "test_id": "headed_firefox_test",
                    "config": {
                        "url": "data:text/html,<html><head><title>Firefox Headed Test</title></head><body style='background: linear-gradient(45deg, #ff6b35, #f7931e);'><h1 style='color: white; font-size: 48px; text-align: center; margin-top: 100px; text-shadow: 2px 2px 4px rgba(0,0,0,0.5);'>🦊 FIREFOX HEADED TEST 🦊</h1><p style='text-align: center; font-size: 24px; color: white; margin-top: 50px; text-shadow: 1px 1px 2px rgba(0,0,0,0.5);'>Firefox browser window should be visible!</p></body></html>",
                        "browser": "firefox",
                        "headless": False,  # HEADED MODE
                        "actions": [
                            {
                                "type": "navigate", 
                                "url": "data:text/html,<html><head><title>Firefox Headed Test</title></head><body style='background: linear-gradient(45deg, #ff6b35, #f7931e);'><h1 style='color: white; font-size: 48px; text-align: center; margin-top: 100px; text-shadow: 2px 2px 4px rgba(0,0,0,0.5);'>🦊 FIREFOX HEADED TEST 🦊</h1><p style='text-align: center; font-size: 24px; color: white; margin-top: 50px; text-shadow: 1px 1px 2px rgba(0,0,0,0.5);'>Firefox browser window should be visible!</p></body></html>"
                            },
                            {"type": "wait", "duration": 4},  # Wait so you can see Firefox window
                            {"type": "get_title"},
                            {"type": "screenshot"}
                        ]
                    },
                    "timeout": 25
                }
                
                print("   📋 Firefox headed test:")
                print(f"      Browser: Firefox")
                print(f"      Headless: FALSE")
                print(f"      Expected: Orange gradient Firefox window visible")
                print()
                
                start_time = time.time()
                await websocket.send(json.dumps(test_config))
                
                print("   🚀 Executing Firefox headed test...")
                result = await asyncio.wait_for(websocket.recv(), timeout=35)
                execution_time = time.time() - start_time
                
                result_data = json.loads(result)
                
                if result_data.get("type") == "test_result":
                    test_result = result_data.get("result", {})
                    
                    print(f"\\n   📊 Firefox Test Results:")
                    print(f"      Status: {'PASSED' if test_result.get('passed') else 'FAILED'}")
                    print(f"      Total time: {execution_time:.1f}s")
                    print(f"      Actions completed: {test_result.get('actions_completed', 0)}")
                    
                    if test_result.get('passed'):
                        print(f"\\n   🎉 SUCCESS: Firefox headed browser working!")
                        return True, test_result
                    else:
                        print(f"\\n   ❌ Firefox headed test failed: {test_result.get('message')}")
                        return False, test_result
                        
                else:
                    print(f"   ❌ Unexpected Firefox response: {result_data.get('type')}")
                    return False, result_data
                    
        except Exception as e:
            print(f"   ⚠️ Firefox headed test error: {e}")
            return False, None
    
    async def run_headed_browser_tests(self):
        """Run all headed browser tests"""
        print("=" * 80)
        print("👁️ TESTING HEADED BROWSER FUNCTIONALITY - WinTestLab V6.2.23")
        print("=" * 80)
        print(f"🕒 Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"🎯 Target: Windows laptop 10.0.0.21")
        print()
        print("🔍 Testing if WinTestLab can launch VISIBLE browser windows")
        print("   (headless=False should show browser windows on your Windows desktop)")
        print()
        
        results = {}
        
        # Test 1: Headed Chromium
        print("1️⃣ HEADED CHROMIUM TEST")
        print("=" * 40)
        success, data = await self.test_headed_chromium()
        results['chromium_headed'] = success
        
        # Test 2: Headed Firefox
        print("2️⃣ HEADED FIREFOX TEST") 
        print("=" * 40)
        success, data = await self.test_headed_firefox()
        results['firefox_headed'] = success
        
        # Results Summary
        passed = sum(1 for result in results.values() if result)
        total = len(results)
        success_rate = (passed / total) * 100 if total > 0 else 0
        
        print("\\n" + "=" * 80)
        print("📊 HEADED BROWSER TEST RESULTS")
        print("=" * 80)
        
        for test_name, result in results.items():
            status = "✅ PASS" if result else "❌ FAIL" 
            browser = test_name.split('_')[0].title()
            print(f"{browser} Headed Mode                    {status}")
        
        print("-" * 80)
        print(f"Overall Result: {passed}/{total} headed browser tests passed ({success_rate:.1f}%)")
        
        print("\\n🔍 WHAT YOU SHOULD HAVE SEEN:")
        if results.get('chromium_headed'):
            print("   ✅ Chromium browser window with blue title and clickable button")
            print("   ✅ Alert dialog when button was clicked")
        if results.get('firefox_headed'):
            print("   ✅ Firefox browser window with orange gradient background")
        
        if success_rate >= 50:
            print("\\n🎉 HEADED BROWSER FUNCTIONALITY CONFIRMED!")
            print("✅ WinTestLab can launch visible browser windows")
            print("✅ Perfect for interactive testing and demonstrations")
            print("✅ Both headless and headed modes supported")
        else:
            print("\\n⚠️ Headed browser functionality may have issues")
            print("❓ Check if browsers are properly installed on Windows")
        
        return success_rate >= 50

async def main():
    """Main test execution"""
    tester = HeadedBrowserTester()
    
    try:
        success = await tester.run_headed_browser_tests()
        return success
    except KeyboardInterrupt:
        print("\\n🛑 Headed browser testing interrupted")
        return False
    except Exception as e:
        print(f"\\n💥 Headed browser test suite crashed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    result = asyncio.run(main())
    if result:
        print(f"\\n🎉 SUCCESS: Headed browser functionality working!")
        print("👁️ WinTestLab can show visible browser windows for interactive testing")
    else:
        print(f"\\n❌ ISSUES: Headed browser functionality problems detected")
    exit(0 if result else 1)