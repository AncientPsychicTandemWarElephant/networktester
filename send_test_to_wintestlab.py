#!/usr/bin/env python3
"""
Send test to WinTestLab running on 10.0.0.21
"""

import asyncio
import websockets
import json
import time

async def send_test():
    """Send test to WinTestLab"""
    uri = "ws://10.0.0.21:8765"
    
    test_request = {
        "type": "test_request",
        "test_id": f"claude_test_{int(time.time())}",
        "test_config": {
            "url": "https://www.google.com",
            "test_type": "basic_load", 
            "browser": "chromium",
            "timeout": 30000,
            "screenshots": True,
            "description": "Test from Claude Code - basic Google load test"
        }
    }
    
    try:
        print(f"🔌 Connecting to WinTestLab at {uri}...")
        async with websockets.connect(uri, timeout=10) as websocket:
            print("✅ Connected!")
            
            print(f"📤 Sending test: {test_request['test_id']}")
            print(f"   URL: {test_request['test_config']['url']}")
            print(f"   Type: {test_request['test_config']['test_type']}")
            
            await websocket.send(json.dumps(test_request))
            print("✅ Test sent! Waiting for results...")
            
            # Wait for response
            response = await asyncio.wait_for(websocket.recv(), timeout=60)
            result = json.loads(response)
            
            print("📥 Results received:")
            print(f"   Type: {result.get('type')}")
            print(f"   Test ID: {result.get('test_id')}")
            
            if result.get('type') == 'test_result':
                test_result = result.get('result', {})
                status = "✅ PASSED" if test_result.get('passed') else "❌ FAILED"
                print(f"   Status: {status}")
                print(f"   Message: {test_result.get('message', 'No message')}")
                
                if 'screenshot' in test_result:
                    print(f"   Screenshot: {test_result['screenshot']}")
                    
                if 'details' in test_result:
                    print(f"   Details: {test_result['details']}")
            else:
                print(f"   Response: {json.dumps(result, indent=2)}")
                
    except asyncio.TimeoutError:
        print("⏰ Timeout - test took longer than 60 seconds")
    except websockets.exceptions.ConnectionRefused:
        print("❌ Connection refused - is WinTestLab running?")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    print("🚀 Sending test to WinTestLab...")
    asyncio.run(send_test())