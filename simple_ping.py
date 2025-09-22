#!/usr/bin/env python3
import asyncio
import websockets
import json

async def ping_test():
    uri = "ws://10.0.0.21:8765"
    try:
        print(f"Connecting to {uri}...")
        async with websockets.connect(uri) as websocket:
            print("Connected! Sending ping...")
            
            ping_msg = {"type": "ping"}
            await websocket.send(json.dumps(ping_msg))
            print("Ping sent, waiting for response...")
            
            response = await asyncio.wait_for(websocket.recv(), timeout=10)
            print(f"Response: {response}")
            
    except Exception as e:
        print(f"Error: {e}")

asyncio.run(ping_test())