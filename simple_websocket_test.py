#!/usr/bin/env python3

import socket
import base64
import hashlib
import json

def create_websocket_handshake():
    """Create a WebSocket handshake request"""
    key = base64.b64encode(b"test_key_12345678").decode()
    
    request = (
        f"GET / HTTP/1.1\r\n"
        f"Host: 10.0.0.21:8765\r\n"
        f"Upgrade: websocket\r\n"
        f"Connection: Upgrade\r\n"
        f"Sec-WebSocket-Key: {key}\r\n"
        f"Sec-WebSocket-Version: 13\r\n"
        f"\r\n"
    )
    return request.encode()

def test_raw_websocket():
    """Test WebSocket connection with raw socket"""
    try:
        print("🔌 Creating raw socket connection...")
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(10)
        
        print("📡 Connecting to 10.0.0.21:8765...")
        sock.connect(("10.0.0.21", 8765))
        print("✅ TCP connection established")
        
        print("🤝 Sending WebSocket handshake...")
        handshake = create_websocket_handshake()
        print(f"Handshake request:\n{handshake.decode()}")
        
        sock.send(handshake)
        
        print("📥 Waiting for handshake response...")
        response = sock.recv(4096)
        print(f"Response received ({len(response)} bytes):")
        print(response.decode('utf-8', errors='ignore'))
        
        if b"101 Switching Protocols" in response:
            print("🎉 WebSocket handshake successful!")
            
            # Try sending a ping frame
            print("🏓 Sending ping frame...")
            ping_frame = b'\x89\x00'  # Ping frame with no payload
            sock.send(ping_frame)
            
            # Wait for pong
            pong_response = sock.recv(1024)
            print(f"Pong response: {pong_response.hex()}")
            
        else:
            print("❌ WebSocket handshake failed")
            
        sock.close()
        return True
        
    except Exception as e:
        print(f"❌ Raw socket test failed: {e}")
        return False

if __name__ == "__main__":
    print("🔧 Raw WebSocket Protocol Test")
    print("=" * 40)
    test_raw_websocket()