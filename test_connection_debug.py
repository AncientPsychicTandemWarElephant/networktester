#!/usr/bin/env python3
"""
Debug connection to WinTestLab with multiple IP attempts
"""

import asyncio
import websockets
import json
import socket

# Possible IP addresses for your Windows machine
possible_ips = [
    "10.0.0.25",  # Most likely
    "localhost", 
    "127.0.0.1",
    "10.0.0.24",  # Linux VM IP
    "192.168.1.100",  # Common home network
    "192.168.0.100"   # Common home network
]

async def test_connection(ip, port=8765):
    """Test WebSocket connection to specific IP"""
    uri = f"ws://{ip}:{port}"
    
    try:
        print(f"🔌 Trying {uri}...")
        async with websockets.connect(uri, timeout=3) as websocket:
            # Send simple ping
            await websocket.send('{"type":"ping"}')
            response = await asyncio.wait_for(websocket.recv(), timeout=5)
            print(f"✅ SUCCESS on {uri} - Response: {response[:100]}...")
            return True
    except asyncio.TimeoutError:
        print(f"⏰ Timeout on {uri}")
    except websockets.exceptions.ConnectionRefused:
        print(f"❌ Connection refused on {uri}")
    except Exception as e:
        print(f"❌ Error on {uri}: {type(e).__name__}")
    
    return False

def test_tcp_port(ip, port=8765):
    """Test if TCP port is open"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        result = sock.connect_ex((ip, port))
        sock.close()
        
        if result == 0:
            print(f"✅ TCP port {port} is open on {ip}")
            return True
        else:
            print(f"❌ TCP port {port} is closed on {ip}")
            return False
    except Exception as e:
        print(f"❌ Cannot test TCP on {ip}:{port} - {e}")
        return False

async def main():
    print("🔍 WinTestLab Connection Debug Tool")
    print("=" * 50)
    
    print("\n1. Testing TCP connectivity first...")
    open_ports = []
    for ip in possible_ips:
        if test_tcp_port(ip):
            open_ports.append(ip)
    
    if not open_ports:
        print("\n❌ No open ports found on any IP address")
        print("   WinTestLab WebSocket server may not be running")
        return
    
    print(f"\n2. Found open ports on: {open_ports}")
    print("   Testing WebSocket connections...")
    
    for ip in open_ports:
        success = await test_connection(ip)
        if success:
            print(f"\n🎉 Found working WinTestLab at: ws://{ip}:8765")
            
            # Try sending a real test
            try:
                uri = f"ws://{ip}:8765"
                async with websockets.connect(uri) as websocket:
                    test_msg = {
                        "type": "test_request",
                        "test_id": "debug_test_001",
                        "test_config": {
                            "url": "https://www.google.com",
                            "test_type": "basic_load",
                            "browser": "chromium"
                        }
                    }
                    
                    print(f"📤 Sending test request...")
                    await websocket.send(json.dumps(test_msg))
                    
                    response = await asyncio.wait_for(websocket.recv(), timeout=30)
                    print(f"📥 Response received: {response[:200]}...")
                    
            except Exception as e:
                print(f"⚠️ Test request failed: {e}")
            
            return
    
    print("\n❌ No working WebSocket connections found")

if __name__ == "__main__":
    asyncio.run(main())