#!/usr/bin/env python3

import asyncio
import websockets
import json
import traceback

async def test_connection():
    uri = "ws://10.0.0.21:8765"
    
    try:
        print(f"Attempting to connect to {uri}")
        print("This may take a moment...")
        
        # Try with shorter timeout and more verbose error handling
        async with websockets.connect(
            uri, 
            timeout=10,
            ping_interval=None,  # Disable ping
            ping_timeout=None    # Disable ping timeout
        ) as websocket:
            print("✅ Successfully connected!")
            
            # Send a simple message
            message = {"type": "ping", "message": "hello from claude"}
            print(f"Sending: {json.dumps(message)}")
            
            await websocket.send(json.dumps(message))
            print("Message sent, waiting for response...")
            
            # Wait for response
            response = await asyncio.wait_for(websocket.recv(), timeout=15)
            print(f"Received: {response}")
            
    except asyncio.TimeoutError as e:
        print(f"❌ Timeout error: {e}")
        print("The connection attempt timed out")
    except websockets.exceptions.InvalidStatusCode as e:
        print(f"❌ Invalid status code: {e}")
        print("Server returned unexpected HTTP status")
    except websockets.exceptions.ConnectionRefused as e:
        print(f"❌ Connection refused: {e}")
        print("Server actively refused the connection")
    except OSError as e:
        print(f"❌ OS Error: {e}")
        print("Network-level error occurred")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        print(f"Error type: {type(e).__name__}")
        print("Full traceback:")
        traceback.print_exc()

if __name__ == "__main__":
    print("🔧 Testing WebSocket connection to WinTestLab...")
    asyncio.run(test_connection())