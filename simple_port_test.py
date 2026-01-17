#!/usr/bin/env python3
"""
Simple test to determine what service is running on port 8765
"""

import socket
import time

def test_tcp_connection():
    """Test raw TCP connection"""
    print("Testing TCP connection...")
    
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        result = sock.connect_ex(('10.0.0.21', 8765))
        
        if result == 0:
            print("✅ TCP connection successful")
            
            # Send minimal HTTP request
            http_request = b"GET / HTTP/1.1\r\nHost: 10.0.0.21:8765\r\n\r\n"
            sock.send(http_request)
            
            # Wait for response
            sock.settimeout(5)
            try:
                response = sock.recv(1024)
                print(f"📨 HTTP Response: {response.decode('utf-8', errors='ignore')[:200]}")
            except socket.timeout:
                print("⏱️  No HTTP response received")
                
        else:
            print(f"❌ TCP connection failed: {result}")
            
        sock.close()
        
    except Exception as e:
        print(f"❌ TCP test error: {e}")

def test_websocket_handshake():
    """Test WebSocket handshake manually"""
    print("\nTesting WebSocket handshake...")
    
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(10)
        sock.connect(('10.0.0.21', 8765))
        
        # Send WebSocket upgrade request
        websocket_request = (
            b"GET / HTTP/1.1\r\n"
            b"Host: 10.0.0.21:8765\r\n"
            b"Upgrade: websocket\r\n"
            b"Connection: Upgrade\r\n"
            b"Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n"
            b"Sec-WebSocket-Version: 13\r\n"
            b"\r\n"
        )
        
        sock.send(websocket_request)
        print("📤 Sent WebSocket upgrade request")
        
        # Wait for response
        try:
            response = sock.recv(1024)
            response_str = response.decode('utf-8', errors='ignore')
            print(f"📨 WebSocket Response: {response_str[:500]}")
            
            if "HTTP/1.1 101" in response_str:
                print("✅ WebSocket upgrade successful!")
            elif "HTTP/1.1" in response_str:
                print("❌ Server rejected WebSocket upgrade")
            else:
                print("❓ Non-HTTP response - not a WebSocket server")
                
        except socket.timeout:
            print("⏱️  No WebSocket response - connection hanging")
            
        sock.close()
        
    except Exception as e:
        print(f"❌ WebSocket handshake error: {e}")

def test_port_banner():
    """Try to get service banner"""
    print("\nTesting for service banner...")
    
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        sock.connect(('10.0.0.21', 8765))
        
        # Just connect and wait
        try:
            banner = sock.recv(1024)
            print(f"📨 Service banner: {banner.decode('utf-8', errors='ignore')}")
        except socket.timeout:
            print("⏱️  No banner received")
            
        sock.close()
        
    except Exception as e:
        print(f"❌ Banner test error: {e}")

if __name__ == "__main__":
    print("🔍 Port 8765 Service Detection")
    print("="*40)
    
    test_tcp_connection()
    test_websocket_handshake() 
    test_port_banner()
    
    print("\n📋 Analysis:")
    print("- If TCP connects but no HTTP/WebSocket response: Service is not HTTP-based")
    print("- If connection hangs: Service may be waiting for specific protocol")
    print("- If connection refused: Service not running or firewall blocking")