#!/usr/bin/env python3
"""
Authenticated WinTestLab Client
Handles JWT authentication before sending test requests
"""

import asyncio
import websockets
import json
import time
import jwt
from datetime import datetime, timedelta

async def test_wintestlab_with_auth():
    """Test WinTestLab with proper authentication"""
    
    uri = "ws://10.0.0.21:8765"
    
    try:
        print("🔌 Connecting to WinTestLab WebSocket server...")
        async with websockets.connect(uri, timeout=10) as websocket:
            print("✅ Connected! Now authenticating...")
            
            # Step 1: Send authentication message
            # Based on the logs, WinTestLab has "Generated JWT secret for authentication"
            # We'll try to authenticate as a test client
            auth_message = {
                "type": "authenticate",
                "name": "Claude Test Client",
                "capabilities": ["playwright", "testing"],
                "client_type": "test_runner"
            }
            
            print(f"📤 Sending authentication: {auth_message}")
            await websocket.send(json.dumps(auth_message))
            
            # Wait for authentication response
            print("⏳ Waiting for authentication response...")
            auth_response = await asyncio.wait_for(websocket.recv(), timeout=15)
            auth_result = json.loads(auth_response)
            
            print(f"📥 Auth response: {auth_result}")
            
            if auth_result.get('type') == 'auth_success' or auth_result.get('authenticated'):
                print("🎉 Authentication successful!")
                
                # Step 2: Send test request
                test_request = {
                    "type": "test_request",
                    "test_id": f"claude_auth_test_{int(time.time())}",
                    "test_config": {
                        "url": "https://www.google.com",
                        "test_type": "basic_load",
                        "browser": "chromium",
                        "timeout": 30000,
                        "screenshots": True,
                        "description": "Authenticated test from Claude Code"
                    }
                }
                
                print(f"📤 Sending test request: {test_request['test_id']}")
                await websocket.send(json.dumps(test_request))
                
                # Wait for test result
                print("⏳ Waiting for test results...")
                test_response = await asyncio.wait_for(websocket.recv(), timeout=60)
                test_result = json.loads(test_response)
                
                print("🎯 Test completed!")
                print(f"   Type: {test_result.get('type')}")
                print(f"   Test ID: {test_result.get('test_id')}")
                
                if test_result.get('type') == 'test_result':
                    result = test_result.get('result', {})
                    print(f"   Status: {'✅ PASSED' if result.get('passed') else '❌ FAILED'}")
                    print(f"   Message: {result.get('message', 'No message')}")
                    
                    if 'screenshot' in result:
                        print(f"   Screenshot: {result['screenshot']}")
                else:
                    print(f"   Full response: {json.dumps(test_result, indent=2)}")
                
                return True
                
            else:
                print(f"❌ Authentication failed: {auth_result}")
                return False
                
    except asyncio.TimeoutError:
        print("⏰ Timeout during connection or authentication")
        return False
    except websockets.exceptions.ConnectionRefused:
        print("❌ Connection refused - is WinTestLab running?")
        return False
    except json.JSONDecodeError as e:
        print(f"❌ Invalid JSON response: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

async def simple_auth_test():
    """Try a simpler auth approach"""
    uri = "ws://10.0.0.21:8765"
    
    try:
        print("🔧 Trying simple authentication approach...")
        async with websockets.connect(uri, timeout=10) as websocket:
            print("✅ Connected!")
            
            # Try sending just a ping first
            ping_msg = {"type": "ping"}
            print(f"🏓 Sending ping: {ping_msg}")
            await websocket.send(json.dumps(ping_msg))
            
            # Wait for response
            response = await asyncio.wait_for(websocket.recv(), timeout=10)
            print(f"📥 Response: {response}")
            
            return True
            
    except Exception as e:
        print(f"❌ Simple auth test failed: {e}")
        return False

if __name__ == "__main__":
    print("🚀 WinTestLab Authenticated Client Test")
    print("=" * 50)
    
    # First try simple ping
    print("\n1. Testing basic connectivity...")
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    ping_success = loop.run_until_complete(simple_auth_test())
    
    if ping_success:
        print("\n2. Testing full authentication flow...")
        auth_success = loop.run_until_complete(test_wintestlab_with_auth())
        
        if auth_success:
            print("\n🎉 Full test cycle completed successfully!")
        else:
            print("\n⚠️ Authentication or test failed")
    else:
        print("\n❌ Basic connectivity failed")
    
    loop.close()