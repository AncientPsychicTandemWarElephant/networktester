#!/usr/bin/env python3
"""
Test Live WinTestLab v6.2.23 System
Test the actual running instance on Windows laptop 10.0.0.21
"""

import asyncio
import websockets
import json
import time
from datetime import datetime

class LiveSystemTester:
    def __init__(self):
        self.server_url = "ws://10.0.0.21:8765"
        self.test_results = {}
        
    async def test_connection(self):
        """Test basic WebSocket connection to live system"""
        print("🔌 Testing connection to live WinTestLab system...")
        try:
            async with websockets.connect(self.server_url) as websocket:
                # Receive welcome message
                welcome = await asyncio.wait_for(websocket.recv(), timeout=10)
                welcome_data = json.loads(welcome)
                
                print(f"✅ Connected successfully!")
                print(f"   Client ID: {welcome_data.get('client_id')}")
                print(f"   Message: {welcome_data.get('message')}")
                print(f"   Server Time: {welcome_data.get('server_time')}")
                
                return True, welcome_data
                
        except asyncio.TimeoutError:
            print("❌ Connection timeout - server may not be running")
            return False, None
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            return False, None
    
    async def test_ping_pong(self):
        """Test ping/pong functionality"""
        print("\n🏓 Testing ping/pong mechanism...")
        try:
            async with websockets.connect(self.server_url) as websocket:
                await websocket.recv()  # welcome message
                
                # Send ping
                ping_msg = {"type": "ping", "timestamp": str(int(time.time()))}
                await websocket.send(json.dumps(ping_msg))
                
                # Wait for pong
                pong = await asyncio.wait_for(websocket.recv(), timeout=5)
                pong_data = json.loads(pong)
                
                if pong_data.get("type") == "pong":
                    print("✅ Ping/pong working correctly")
                    print(f"   Response time: ~{int(time.time()) - int(ping_msg['timestamp'])}s")
                    return True, pong_data
                else:
                    print(f"❌ Unexpected pong response: {pong_data}")
                    return False, pong_data
                    
        except Exception as e:
            print(f"❌ Ping/pong failed: {e}")
            return False, None
    
    async def test_server_status(self):
        """Test server status request"""
        print("\n📊 Testing server status...")
        try:
            async with websockets.connect(self.server_url) as websocket:
                await websocket.recv()  # welcome message
                
                # Request status
                status_msg = {"type": "get_status"}
                await websocket.send(json.dumps(status_msg))
                
                # Wait for status response
                status = await asyncio.wait_for(websocket.recv(), timeout=5)
                status_data = json.loads(status)
                
                if status_data.get("type") == "status":
                    print("✅ Server status received")
                    server_info = status_data.get("server_info", {})
                    print(f"   Version: {server_info.get('version', 'unknown')}")
                    print(f"   Mode: {server_info.get('mode', 'unknown')}")
                    print(f"   Uptime: {server_info.get('uptime_seconds', 0):.1f}s")
                    
                    # Check for advanced features
                    advanced_features = status_data.get("advanced_features", {})
                    if advanced_features:
                        print("   Advanced Features:")
                        for feature, available in advanced_features.items():
                            status_icon = "✅" if available else "❌"
                            print(f"     {status_icon} {feature.replace('_', ' ').title()}")
                    
                    return True, status_data
                else:
                    print(f"❌ Unexpected status response: {status_data}")
                    return False, status_data
                    
        except Exception as e:
            print(f"❌ Status test failed: {e}")
            return False, None
    
    async def test_browser_automation(self):
        """Test basic browser automation"""
        print("\n🌐 Testing browser automation...")
        try:
            async with websockets.connect(self.server_url) as websocket:
                await websocket.recv()  # welcome message
                
                # Test browser automation
                test_config = {
                    "type": "execute_test",
                    "test_id": "live_browser_test",
                    "config": {
                        "url": "data:text/html,<html><head><title>Live Test</title></head><body><h1>Testing Live System</h1></body></html>",
                        "browser": "chromium",
                        "headless": True,
                        "actions": [
                            {"type": "navigate", "url": "data:text/html,<html><head><title>Live Test</title></head><body><h1>Testing Live System</h1></body></html>"},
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
                    if test_result.get("passed"):
                        print("✅ Browser automation working!")
                        print(f"   Browser: {test_result.get('browser', 'unknown')}")
                        print(f"   Actions completed: {test_result.get('actions_completed', 0)}")
                        print(f"   Execution time: {test_result.get('execution_time_ms', 0):.0f}ms")
                        return True, result_data
                    else:
                        print(f"❌ Browser test failed: {test_result.get('message')}")
                        return False, result_data
                else:
                    print(f"❌ Unexpected browser test response: {result_data}")
                    return False, result_data
                    
        except asyncio.TimeoutError:
            print("⏰ Browser automation test timed out")
            return False, None
        except Exception as e:
            print(f"❌ Browser automation test failed: {e}")
            return False, None
    
    async def run_live_system_tests(self):
        """Run all available tests on live system"""
        print("=" * 80)
        print("🔥 TESTING LIVE WINTESTLAB V6.2.23 ON WINDOWS LAPTOP 10.0.0.21")
        print("=" * 80)
        print(f"🕒 Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        results = {}
        
        # Test 1: Connection
        print("1️⃣ Connection Test")
        success, data = await self.test_connection()
        results["connection"] = success
        
        if not success:
            print("\n❌ CRITICAL: Cannot connect to server - stopping tests")
            return False
        
        # Test 2: Ping/Pong
        print("2️⃣ Ping/Pong Test") 
        success, data = await self.test_ping_pong()
        results["ping_pong"] = success
        
        # Test 3: Server Status
        print("3️⃣ Server Status Test")
        success, data = await self.test_server_status()
        results["server_status"] = success
        
        # Test 4: Browser Automation
        print("4️⃣ Browser Automation Test")
        success, data = await self.test_browser_automation()
        results["browser_automation"] = success
        
        # Results Summary
        print("\n" + "=" * 80)
        print("📊 LIVE SYSTEM TEST RESULTS")
        print("=" * 80)
        
        passed = 0
        total = len(results)
        
        for test_name, result in results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"{test_name.replace('_', ' ').title():<25} {status}")
            if result:
                passed += 1
        
        print("-" * 80)
        print(f"Overall Result: {passed}/{total} tests passed")
        
        if passed == total:
            print("🎉 LIVE SYSTEM FULLY FUNCTIONAL!")
            print("✅ WinTestLab v6.2.23 is working correctly on your Windows laptop")
        else:
            print(f"⚠️ {total - passed} test(s) failed - some functionality may not be available")
        
        return passed == total

async def main():
    """Main test execution"""
    tester = LiveSystemTester()
    
    try:
        success = await tester.run_live_system_tests()
        return success
    except KeyboardInterrupt:
        print("\n🛑 Testing interrupted")
        return False
    except Exception as e:
        print(f"\n💥 Test suite crashed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    result = asyncio.run(main())
    if result:
        print(f"\n✅ SUCCESS: Live WinTestLab system is functional!")
    else:
        print(f"\n❌ ISSUES: Some problems detected with live system")
    exit(0 if result else 1)