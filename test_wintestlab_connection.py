#!/usr/bin/env python3
"""
Test WebSocket Connection to WinTestLab
This script reproduces the handshake timeout issue and tests the authentication flow.
"""

import asyncio
import websockets
import json
import sys
import logging
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_connection_basic(host="10.0.0.21", port=8765):
    """Test basic WebSocket connection without authentication"""
    uri = f"ws://{host}:{port}"
    
    print(f"=== Basic Connection Test to {uri} ===")
    logger.info(f"Attempting basic connection to {uri}")
    
    try:
        # Try connecting with various timeout settings
        logger.info("Creating WebSocket connection...")
        async with websockets.connect(
            uri,
            timeout=30,  # Connection timeout
            ping_interval=None,  # Disable automatic pings for testing
            close_timeout=10
        ) as websocket:
            logger.info("WebSocket connection established successfully!")
            print("✅ Connection successful")
            
            # Test if server is waiting for authentication
            logger.info("Waiting for server welcome message or auth request...")
            try:
                # Wait for initial message from server
                message = await asyncio.wait_for(websocket.recv(), timeout=30.0)
                logger.info(f"Received initial message: {message}")
                print(f"📨 Server message: {message}")
                
                # Try parsing as JSON
                try:
                    data = json.loads(message)
                    msg_type = data.get('type', 'unknown')
                    print(f"📋 Message type: {msg_type}")
                    
                    if msg_type == 'welcome':
                        print("✅ Server sent welcome message - no auth required")
                        return True, "no_auth"
                    elif msg_type == 'auth_required':
                        print("🔐 Server requires authentication")
                        return True, "auth_required"
                    else:
                        print(f"❓ Unknown message type: {msg_type}")
                        return True, "unknown_message"
                        
                except json.JSONDecodeError:
                    print("⚠️  Server sent non-JSON message")
                    return True, "non_json"
                    
            except asyncio.TimeoutError:
                logger.warning("Timeout waiting for server message - server may be waiting for auth")
                print("⏱️  Timeout waiting for server message (server may be waiting for authentication)")
                return True, "no_initial_message"
                
    except asyncio.TimeoutError:
        logger.error(f"Connection timeout to {uri}")
        print("❌ Connection timeout - server may not be running or firewall blocking")
        return False, "connection_timeout"
        
    except websockets.exceptions.ConnectionClosed as e:
        logger.error(f"Connection closed: {e}")
        print(f"❌ Connection closed: {e}")
        return False, "connection_closed"
        
    except Exception as e:
        logger.error(f"Connection error: {e}")
        print(f"❌ Connection error: {e}")
        return False, str(e)

async def test_authentication_flow(host="10.0.0.21", port=8765):
    """Test WebSocket connection with proper authentication flow"""
    uri = f"ws://{host}:{port}"
    
    print(f"\n=== Authentication Flow Test to {uri} ===")
    logger.info(f"Testing authentication flow to {uri}")
    
    try:
        async with websockets.connect(uri, timeout=30) as websocket:
            logger.info("WebSocket connection established for auth test")
            
            # Send authentication message based on WinTestLab protocol
            auth_message = {
                "type": "authenticate",
                "token": "test-token-123",  # This should fail
                "name": "Test Client",
                "capabilities": ["playwright"]
            }
            
            logger.info("Sending authentication message...")
            await websocket.send(json.dumps(auth_message))
            print(f"📤 Sent auth: {auth_message}")
            
            # Wait for response
            try:
                response = await asyncio.wait_for(websocket.recv(), timeout=30.0)
                logger.info(f"Auth response: {response}")
                print(f"📨 Auth response: {response}")
                
                try:
                    data = json.loads(response)
                    if data.get('type') == 'error' and 'Authentication failed' in data.get('error', ''):
                        print("✅ Server properly rejected invalid authentication")
                        return True, "auth_rejected_correctly"
                    elif data.get('type') == 'welcome':
                        print("⚠️  Server accepted invalid token - security issue!")
                        return True, "auth_bypassed"
                    else:
                        print(f"❓ Unexpected auth response: {data}")
                        return True, "unexpected_response"
                        
                except json.JSONDecodeError:
                    print("⚠️  Non-JSON auth response")
                    return True, "non_json_response"
                    
            except asyncio.TimeoutError:
                print("⏱️  Timeout waiting for auth response")
                return False, "auth_timeout"
                
    except Exception as e:
        logger.error(f"Auth flow error: {e}")
        print(f"❌ Auth flow error: {e}")
        return False, str(e)

async def test_no_auth_message_send(host="10.0.0.21", port=8765):
    """Test sending messages without authentication"""
    uri = f"ws://{host}:{port}"
    
    print(f"\n=== No-Auth Message Test to {uri} ===")
    logger.info(f"Testing message sending without auth to {uri}")
    
    try:
        async with websockets.connect(uri, timeout=30) as websocket:
            logger.info("WebSocket connection established for no-auth test")
            
            # Try sending a test request immediately without auth
            test_message = {
                "type": "test_request",
                "test_config": {
                    "url": "https://www.example.com",
                    "test_type": "position_fix",
                    "browser": "chromium"
                }
            }
            
            logger.info("Sending test message without authentication...")
            await websocket.send(json.dumps(test_message))
            print(f"📤 Sent test message: {test_message}")
            
            # Wait for response
            try:
                response = await asyncio.wait_for(websocket.recv(), timeout=30.0)
                logger.info(f"Response: {response}")
                print(f"📨 Response: {response}")
                
                try:
                    data = json.loads(response)
                    if data.get('type') == 'error':
                        print("✅ Server properly rejected unauthenticated request")
                        return True, "properly_rejected"
                    else:
                        print("⚠️  Server processed unauthenticated request - security issue!")
                        return True, "security_issue"
                        
                except json.JSONDecodeError:
                    print("⚠️  Non-JSON response to test message")
                    return True, "non_json_response"
                    
            except asyncio.TimeoutError:
                print("⏱️  Timeout waiting for test message response")
                return False, "response_timeout"
                
    except Exception as e:
        logger.error(f"No-auth message test error: {e}")
        print(f"❌ No-auth message test error: {e}")
        return False, str(e)

async def test_port_scan(host="10.0.0.21", ports=[8765, 8766, 8767, 9090]):
    """Scan common WebSocket ports to find the actual service"""
    print(f"\n=== Port Scan on {host} ===")
    logger.info(f"Scanning ports {ports} on {host}")
    
    results = {}
    for port in ports:
        uri = f"ws://{host}:{port}"
        try:
            logger.info(f"Testing port {port}...")
            async with websockets.connect(uri, timeout=10) as websocket:
                print(f"✅ Port {port}: WebSocket service responding")
                
                # Try to get a response
                try:
                    # Send a simple ping
                    await websocket.send('{"type":"ping"}')
                    response = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                    print(f"   📨 Response: {response[:100]}...")
                    results[port] = "websocket_service"
                except asyncio.TimeoutError:
                    print(f"   ⏱️  Port {port}: Connected but no response to ping")
                    results[port] = "websocket_no_response"
                    
        except asyncio.TimeoutError:
            print(f"❌ Port {port}: Connection timeout")
            results[port] = "timeout"
        except websockets.exceptions.InvalidStatusCode as e:
            print(f"⚠️  Port {port}: Invalid WebSocket response (HTTP service?) - {e}")
            results[port] = "http_service"
        except Exception as e:
            print(f"❌ Port {port}: {e}")
            results[port] = str(e)
    
    return results

def print_diagnosis(basic_result, auth_result, no_auth_result, scan_results):
    """Print diagnosis of the connection issues"""
    print("\n" + "="*60)
    print("🔍 CONNECTION DIAGNOSIS")
    print("="*60)
    
    basic_success, basic_status = basic_result
    auth_success, auth_status = auth_result
    no_auth_success, no_auth_status = no_auth_result
    
    if not basic_success:
        if basic_status == "connection_timeout":
            print("❌ MAIN ISSUE: Cannot establish WebSocket connection")
            print("   Possible causes:")
            print("   1. WinTestLab server is not running")
            print("   2. Firewall is blocking the connection")
            print("   3. Wrong IP address or port")
            print("   4. Network connectivity issue")
        else:
            print(f"❌ MAIN ISSUE: Connection failed - {basic_status}")
        
        # Check scan results
        active_ports = [port for port, status in scan_results.items() if "websocket" in status]
        if active_ports:
            print(f"   ℹ️  Found WebSocket services on ports: {active_ports}")
            print("   Try connecting to these ports instead")
        else:
            print("   ℹ️  No WebSocket services found on common ports")
            
        return
    
    if basic_status == "no_initial_message":
        print("🔍 IDENTIFIED ISSUE: WebSocket Handshake Timeout")
        print("   The server connects but doesn't send a welcome message")
        print("   This suggests the server is waiting for authentication")
        
        if auth_status == "auth_rejected_correctly":
            print("   ✅ Server has proper authentication - you need a valid token")
            print("   SOLUTION: Get a valid JWT token from the WinTestLab server")
        elif auth_status == "auth_timeout":
            print("   ❌ Server doesn't respond to authentication attempts")
            print("   This indicates a protocol mismatch or server issue")
        elif auth_status == "auth_bypassed":
            print("   ⚠️  Server accepted invalid token - security misconfiguration")
            
    elif basic_status == "no_auth":
        print("✅ Server doesn't require authentication")
        if no_auth_status == "properly_rejected":
            print("   But it properly validates message format")
        elif no_auth_status == "security_issue":
            print("   ⚠️  Server processes any message without validation")
            
    print("\n📋 RECOMMENDED ACTIONS:")
    if basic_status == "no_initial_message":
        print("1. Check WinTestLab server logs for authentication requirements")
        print("2. Look for JWT token configuration in WinTestLab")
        print("3. Check if server requires specific message format for handshake")
        print("4. Verify the WebSocket protocol version compatibility")
    elif not basic_success:
        print("1. Verify WinTestLab server is running on 10.0.0.21:8765")
        print("2. Check Windows Firewall settings on the server")
        print("3. Test network connectivity with 'telnet 10.0.0.21 8765'")
        print("4. Try other common ports if service is on different port")

async def main():
    """Run all connection tests"""
    print("🚀 WinTestLab WebSocket Connection Diagnostic Tool")
    print("="*60)
    
    host = "10.0.0.21"
    port = 8765
    
    if len(sys.argv) > 1:
        host = sys.argv[1]
    if len(sys.argv) > 2:
        port = int(sys.argv[2])
    
    print(f"Target: {host}:{port}")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Run all tests
    basic_result = await test_connection_basic(host, port)
    auth_result = await test_authentication_flow(host, port)
    no_auth_result = await test_no_auth_message_send(host, port)
    scan_results = await test_port_scan(host)
    
    # Print diagnosis
    print_diagnosis(basic_result, auth_result, no_auth_result, scan_results)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n⏹️  Test interrupted by user")
    except Exception as e:
        print(f"\n❌ Test error: {e}")
        import traceback
        traceback.print_exc()