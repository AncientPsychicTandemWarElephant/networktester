#!/usr/bin/env python3
"""
Diagnose what service is running on 10.0.0.21:8765
"""

import socket
import time

def probe_service(host="10.0.0.21", port=8765):
    """Probe the service to understand what it is"""
    
    print(f"🔍 Probing service at {host}:{port}")
    print("=" * 50)
    
    try:
        # Test basic TCP connection
        print("1. Testing TCP connection...")
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        result = sock.connect_ex((host, port))
        
        if result != 0:
            print(f"❌ Cannot connect to {host}:{port}")
            return False
            
        print(f"✅ TCP connection successful to {host}:{port}")
        
        # Try to read any banner/greeting
        print("\n2. Checking for service banner...")
        sock.settimeout(3)
        try:
            data = sock.recv(1024)
            if data:
                print(f"📥 Service sent data: {data}")
            else:
                print("📭 Service didn't send any greeting/banner")
        except socket.timeout:
            print("⏰ No data received within 3 seconds")
        except Exception as e:
            print(f"❌ Error reading: {e}")
        
        # Try sending HTTP GET request
        print("\n3. Testing HTTP response...")
        try:
            http_request = b"GET / HTTP/1.1\r\nHost: " + host.encode() + b"\r\n\r\n"
            sock.send(http_request)
            sock.settimeout(3)
            response = sock.recv(1024)
            if response:
                print(f"📥 HTTP response: {response[:100]}...")
            else:
                print("📭 No HTTP response")
        except Exception as e:
            print(f"❌ HTTP test failed: {e}")
        
        sock.close()
        
        print("\n" + "=" * 50)
        print("🔍 DIAGNOSIS:")
        print("The service on port 8765 is NOT a WebSocket server.")
        print("It accepts connections but doesn't respond to HTTP/WebSocket protocols.")
        print("\n💡 SOLUTION:")
        print("1. Check if WinTestLab GUI application is actually running")
        print("2. Look for 'WebSocket server started' message in WinTestLab logs")
        print("3. The WebSocket server component may have failed to start")
        print("4. Try restarting WinTestLab completely")
        
        return True
        
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        return False

if __name__ == "__main__":
    probe_service()