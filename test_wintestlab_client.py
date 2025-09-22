#!/usr/bin/env python3
"""
WinTestLab Test Client
Sends test requests to running WinTestLab instance
"""

import asyncio
import websockets
import json
import time
from datetime import datetime

async def send_test_to_wintestlab():
    """Send a test request to the running WinTestLab instance"""
    
    # Your WinTestLab WebSocket server
    uri = "ws://10.0.0.25:8765"  # Windows machine IP
    
    try:
        print("🔌 Connecting to WinTestLab...")
        async with websockets.connect(uri, timeout=10) as websocket:
            print("✅ Connected to WinTestLab!")
            
            # Create a test request
            test_request = {
                "type": "test_request",
                "test_id": f"test_{int(time.time())}",
                "test_config": {
                    "url": "https://www.google.com",
                    "test_type": "basic_load",
                    "browser": "chromium",
                    "timeout": 30000,
                    "screenshots": True,
                    "description": "Test sent from Claude Code validation"
                }
            }
            
            print(f"📤 Sending test request: {test_request['test_id']}")
            print(f"   Target URL: {test_request['test_config']['url']}")
            print(f"   Test Type: {test_request['test_config']['test_type']}")
            
            # Send the test request
            await websocket.send(json.dumps(test_request))
            print("✅ Test request sent!")
            
            # Wait for response
            print("⏳ Waiting for test results...")
            
            try:
                # Wait for response with timeout
                response = await asyncio.wait_for(websocket.recv(), timeout=60)
                result = json.loads(response)
                
                print("📥 Received response from WinTestLab:")
                print(f"   Response Type: {result.get('type', 'unknown')}")
                print(f"   Test ID: {result.get('test_id', 'unknown')}")
                
                if result.get('type') == 'test_result':
                    test_result = result.get('result', {})
                    print(f"   Test Status: {'✅ PASSED' if test_result.get('passed') else '❌ FAILED'}")
                    print(f"   Message: {test_result.get('message', 'No message')}")
                    
                    if 'screenshot' in test_result:
                        print(f"   Screenshot: {test_result['screenshot']}")
                    
                    if 'details' in test_result:
                        print(f"   Details: {test_result['details']}")
                else:
                    print(f"   Full Response: {json.dumps(result, indent=2)}")
                
                return True
                
            except asyncio.TimeoutError:
                print("⏰ Timeout waiting for response (60 seconds)")
                return False
                
    except websockets.exceptions.ConnectionRefused:
        print("❌ Connection refused - is WinTestLab running on port 8765?")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

async def ping_test():
    """Send a simple ping to test connectivity"""
    uri = "ws://10.0.0.25:8765"
    
    try:
        print("🏓 Sending ping test...")
        async with websockets.connect(uri, timeout=5) as websocket:
            ping_msg = {"type": "ping", "timestamp": datetime.now().isoformat()}
            await websocket.send(json.dumps(ping_msg))
            
            response = await asyncio.wait_for(websocket.recv(), timeout=10)
            result = json.loads(response)
            print(f"🏓 Ping response: {result}")
            return True
            
    except Exception as e:
        print(f"❌ Ping failed: {e}")
        return False

if __name__ == "__main__":
    print("🚀 WinTestLab Test Client Starting...")
    print("=" * 50)
    
    # First try a ping
    print("Step 1: Testing connectivity...")
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    ping_success = loop.run_until_complete(ping_test())
    
    if ping_success:
        print("\nStep 2: Sending actual test...")
        test_success = loop.run_until_complete(send_test_to_wintestlab())
        
        if test_success:
            print("\n🎉 Test completed successfully!")
        else:
            print("\n⚠️ Test had issues but connection worked")
    else:
        print("\n❌ Could not connect to WinTestLab")
        print("   Check that:")
        print("   1. WinTestLab is running")
        print("   2. WebSocket server is active on port 8765")
        print("   3. Windows firewall allows connections")
    
    loop.close()