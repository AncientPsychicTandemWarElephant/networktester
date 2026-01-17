#!/usr/bin/env python3
"""
WinTestLab E2E Test Client
Tests the WinTestLab instance running on 10.0.0.21:8765
"""

import asyncio
import websockets
import json
import time
import sys
from datetime import datetime

class WinTestLabE2ETest:
    def __init__(self, host="10.0.0.21", port=8765):
        self.host = host
        self.port = port
        self.uri = f"ws://{host}:{port}"
        self.client_id = None
        
    async def test_connection(self):
        """Test basic WebSocket connection"""
        try:
            print(f"🔌 Connecting to WinTestLab at {self.uri}")
            async with websockets.connect(self.uri) as websocket:
                print("✅ Connection established")
                
                # Wait for welcome message
                welcome_msg = await websocket.recv()
                welcome_data = json.loads(welcome_msg)
                
                if welcome_data.get("type") == "welcome":
                    self.client_id = welcome_data.get("client_id")
                    print(f"✅ Received welcome message, Client ID: {self.client_id}")
                    return True
                else:
                    print(f"❌ Unexpected welcome message: {welcome_data}")
                    return False
                    
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            return False
    
    async def test_ping_pong(self):
        """Test ping/pong functionality"""
        try:
            print(f"🏓 Testing ping/pong functionality")
            async with websockets.connect(self.uri) as websocket:
                # Wait for welcome
                await websocket.recv()
                
                # Send ping
                ping_msg = {
                    "type": "ping",
                    "timestamp": str(int(time.time())),
                    "message": "E2E Test from Linux VM"
                }
                
                await websocket.send(json.dumps(ping_msg))
                print(f"📤 Sent ping: {ping_msg}")
                
                # Wait for pong
                response = await websocket.recv()
                pong_data = json.loads(response)
                
                if pong_data.get("type") == "pong":
                    print(f"📥 Received pong: {pong_data}")
                    return True
                else:
                    print(f"❌ Expected pong, got: {pong_data}")
                    return False
                    
        except Exception as e:
            print(f"❌ Ping/pong test failed: {e}")
            return False
    
    async def test_browser_command(self):
        """Test browser automation command"""
        try:
            print(f"🌐 Testing browser automation command")
            async with websockets.connect(self.uri) as websocket:
                # Wait for welcome
                await websocket.recv()
                
                # Send browser test command
                test_cmd = {
                    "type": "execute_test",
                    "test_id": "e2e_browser_test",
                    "config": {
                        "browser": "chrome",
                        "headless": True,
                        "url": "https://httpbin.org/status/200",
                        "actions": [
                            {"type": "navigate", "url": "https://httpbin.org/status/200"},
                            {"type": "wait", "duration": 2},
                            {"type": "get_title"}
                        ]
                    },
                    "timeout": 30
                }
                
                await websocket.send(json.dumps(test_cmd))
                print(f"📤 Sent browser test command")
                
                # Wait for response (with timeout)
                try:
                    response = await asyncio.wait_for(websocket.recv(), timeout=35)
                    result_data = json.loads(response)
                    print(f"📥 Received test result: {result_data}")
                    
                    if result_data.get("type") == "test_result":
                        return result_data.get("status") == "success"
                    else:
                        print(f"❌ Expected test_result, got: {result_data.get('type')}")
                        return False
                        
                except asyncio.TimeoutError:
                    print(f"⏰ Test command timed out")
                    return False
                    
        except Exception as e:
            print(f"❌ Browser command test failed: {e}")
            return False
    
    async def test_status_query(self):
        """Test status query functionality"""
        try:
            print(f"📊 Testing status query")
            async with websockets.connect(self.uri) as websocket:
                # Wait for welcome
                await websocket.recv()
                
                # Send status query
                status_cmd = {
                    "type": "get_status",
                    "timestamp": str(int(time.time()))
                }
                
                await websocket.send(json.dumps(status_cmd))
                print(f"📤 Sent status query")
                
                # Wait for response
                response = await websocket.recv()
                status_data = json.loads(response)
                
                if status_data.get("type") == "status":
                    print(f"📥 Received status: {status_data}")
                    return True
                else:
                    print(f"❌ Expected status, got: {status_data}")
                    return False
                    
        except Exception as e:
            print(f"❌ Status query test failed: {e}")
            return False
    
    async def run_all_tests(self):
        """Run all E2E tests"""
        print("=" * 60)
        print("🧪 WinTestLab E2E Test Suite Starting")
        print(f"🎯 Target: {self.uri}")
        print(f"🕒 Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 60)
        
        results = {}
        
        # Test 1: Basic Connection
        print("\n1️⃣ Testing basic connection...")
        results["connection"] = await self.test_connection()
        
        # Test 2: Ping/Pong
        print("\n2️⃣ Testing ping/pong...")
        results["ping_pong"] = await self.test_ping_pong()
        
        # Test 3: Status Query
        print("\n3️⃣ Testing status query...")
        results["status_query"] = await self.test_status_query()
        
        # Test 4: Browser Command (may not be fully implemented)
        print("\n4️⃣ Testing browser automation...")
        results["browser_command"] = await self.test_browser_command()
        
        # Results Summary
        print("\n" + "=" * 60)
        print("📊 E2E Test Results Summary")
        print("=" * 60)
        
        passed = 0
        total = len(results)
        
        for test_name, result in results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"{test_name.replace('_', ' ').title():<20} {status}")
            if result:
                passed += 1
        
        print("-" * 60)
        print(f"Overall Result: {passed}/{total} tests passed")
        
        if passed == total:
            print("🎉 All tests PASSED! WinTestLab is working correctly.")
            return True
        else:
            print("⚠️  Some tests FAILED. Check the logs above.")
            return False

async def main():
    """Main test execution"""
    tester = WinTestLabE2ETest()
    
    try:
        success = await tester.run_all_tests()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n🛑 Test interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Test suite crashed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())