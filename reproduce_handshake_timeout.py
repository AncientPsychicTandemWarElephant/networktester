#!/usr/bin/env python3
"""
Reproduce WebSocket Handshake Timeout Issue with WinTestLab
This script specifically tests the authentication handshake flow
"""

import asyncio
import websockets
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_handshake_timeout():
    """Reproduce the exact handshake timeout issue"""
    uri = "ws://10.0.0.21:8765"
    
    print("🔍 Testing WebSocket handshake timeout issue...")
    print(f"Connecting to: {uri}")
    
    try:
        # Connect with same settings as a typical client
        async with websockets.connect(uri) as websocket:
            print("✅ WebSocket connection established")
            print("📡 Connection details:")
            print(f"   Local: {websocket.local_address}")
            print(f"   Remote: {websocket.remote_address}")
            print(f"   State: {websocket.state}")
            
            # This is where the issue occurs - server expects auth within 30s
            print("\n⏱️  Waiting for server message (this may timeout)...")
            
            try:
                # Server waits for auth message with 30s timeout
                welcome_msg = await asyncio.wait_for(websocket.recv(), timeout=35.0)
                print(f"✅ Received server message: {welcome_msg}")
                
            except asyncio.TimeoutError:
                print("❌ TIMEOUT: Server didn't send welcome message")
                print("   This suggests server is waiting for authentication")
                
                # Try sending authentication now
                print("\n🔐 Attempting authentication...")
                auth_msg = {
                    "type": "authenticate", 
                    "credentials": {
                        "token": "test-token"
                    }
                }
                
                await websocket.send(json.dumps(auth_msg))
                print("📤 Sent authentication message")
                
                try:
                    auth_response = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                    print(f"📨 Auth response: {auth_response}")
                except asyncio.TimeoutError:
                    print("❌ Timeout waiting for auth response")
                    
    except websockets.exceptions.ConnectionClosed as e:
        print(f"❌ Connection closed during handshake: {e}")
        print(f"   Close code: {e.code}")
        print(f"   Close reason: {e.reason}")
        
    except Exception as e:
        print(f"❌ Connection error: {e}")

async def test_with_immediate_auth():
    """Test sending authentication immediately after connection"""
    uri = "ws://10.0.0.21:8765"
    
    print("\n🔐 Testing immediate authentication...")
    
    try:
        async with websockets.connect(uri) as websocket:
            print("✅ Connected, sending auth immediately...")
            
            # Send auth message right away based on message_schemas.py
            auth_msg = {
                "type": "authenticate",
                "credentials": {
                    "token": "invalid-token-for-testing"
                },
                "client_info": {
                    "name": "Test Client",
                    "version": "1.0.0"
                }
            }
            
            await websocket.send(json.dumps(auth_msg))
            print("📤 Sent immediate auth message")
            
            # Wait for response
            response = await asyncio.wait_for(websocket.recv(), timeout=30.0)
            print(f"📨 Server response: {response}")
            
            # Parse response
            data = json.loads(response)
            if data.get('type') == 'auth_response':
                if data.get('success'):
                    print("✅ Authentication successful!")
                else:
                    print(f"❌ Authentication failed: {data.get('error')}")
                    print("   This is expected with invalid token")
            else:
                print(f"❓ Unexpected response type: {data.get('type')}")
                
    except asyncio.TimeoutError:
        print("❌ Timeout during immediate auth test")
    except Exception as e:
        print(f"❌ Immediate auth test error: {e}")

async def test_jwt_token_format():
    """Test with a properly formatted JWT token structure"""
    uri = "ws://10.0.0.21:8765"
    
    print("\n🎫 Testing with JWT-like token format...")
    
    # Create a fake JWT token (not signed, just for format testing)
    import base64
    
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {"user_id": "test", "permissions": ["test_execution"]}
    
    header_b64 = base64.urlsafe_b64encode(json.dumps(header).encode()).decode().rstrip('=')
    payload_b64 = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip('=')
    fake_jwt = f"{header_b64}.{payload_b64}.fake-signature"
    
    try:
        async with websockets.connect(uri) as websocket:
            print("✅ Connected, testing JWT token format...")
            
            auth_msg = {
                "type": "authenticate",
                "token": fake_jwt,
                "name": "JWT Test Client",
                "capabilities": ["playwright"]
            }
            
            await websocket.send(json.dumps(auth_msg))
            print("📤 Sent JWT auth message")
            
            response = await asyncio.wait_for(websocket.recv(), timeout=30.0)
            print(f"📨 JWT auth response: {response}")
            
    except Exception as e:
        print(f"❌ JWT auth test error: {e}")

async def main():
    """Run all handshake tests"""
    print("🚀 WinTestLab WebSocket Handshake Timeout Diagnostic")
    print("="*60)
    
    await test_handshake_timeout()
    await test_with_immediate_auth() 
    await test_jwt_token_format()
    
    print("\n" + "="*60)
    print("📋 ANALYSIS:")
    print("If you see 'TIMEOUT: Server didn't send welcome message',")
    print("it confirms the server expects authentication within 30 seconds.")
    print("\nThe server implementation shows:")
    print("1. It waits for auth message with 30s timeout")
    print("2. It expects specific message format with 'token' field") 
    print("3. It validates JWT tokens if authentication is enabled")
    print("\n🔧 SOLUTION:")
    print("Send authentication immediately after WebSocket connection:")
    print("{'type': 'authenticate', 'token': 'your-jwt-token', 'name': 'client-name'}")

if __name__ == "__main__":
    asyncio.run(main())