#!/usr/bin/env python3
"""
Simple WinTestLab connection test
"""

import asyncio
import websockets
import json

async def test_wintestlab():
    try:
        print("🔌 Testing WinTestLab at 10.0.0.21:8765...")
        
        async with websockets.connect(
            "ws://10.0.0.21:8765",
            timeout=10
        ) as websocket:
            print("✅ Connected!")
            
            # Wait for welcome
            welcome = await asyncio.wait_for(websocket.recv(), timeout=5)
            print(f"📥 Welcome: {welcome}")
            
            # Test ping
            await websocket.send('{"type": "ping"}')
            pong = await asyncio.wait_for(websocket.recv(), timeout=5)
            print(f"📥 Pong: {pong}")
            
            # Test status
            await websocket.send('{"type": "get_status"}')
            status = await asyncio.wait_for(websocket.recv(), timeout=5)
            print(f"📥 Status: {status}")
            
            print("✅ All tests passed!")
            return True
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    result = asyncio.run(test_wintestlab())
    print("✅ Success!" if result else "❌ Failed!")