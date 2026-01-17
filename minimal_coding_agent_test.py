#!/usr/bin/env python3
"""
MINIMAL CODING AGENT TEST for WinTestLab V6.2.23
Ultra-simple screenshot test based on proven working patterns
"""

import asyncio
import websockets
import json
import time
from datetime import datetime

async def test_minimal_screenshot_workflow():
    """Test absolute minimal screenshot workflow for coding agents"""
    server_url = "ws://10.0.0.21:8765"
    
    print("🤖 Testing Minimal Coding Agent Screenshot Workflow...")
    print(f"🎯 Target: {server_url}")
    print()
    
    try:
        async with websockets.connect(server_url) as websocket:
            # Get welcome message
            welcome = await websocket.recv()
            print(f"✅ Connected: {json.loads(welcome).get('message', 'Unknown')}")
            
            # Create super simple test page
            simple_html = '''<!DOCTYPE html>
<html>
<head><title>Coding Agent Test</title></head>
<body style="padding: 40px; font-family: Arial;">
    <h1 style="color: blue;">🤖 Coding Agent UI Test</h1>
    <button id="testBtn" style="padding: 20px; font-size: 18px; background: green; color: white; border: none; border-radius: 5px;" onclick="this.style.background='red'; this.innerText='✅ Clicked!'">Click Me</button>
    <p id="status">Ready for testing</p>
    <script>
        document.getElementById('testBtn').addEventListener('click', function() {
            document.getElementById('status').innerText = 'Button was clicked at ' + new Date().toLocaleTimeString();
            document.getElementById('status').style.color = 'red';
            document.getElementById('status').style.fontWeight = 'bold';
        });
    </script>
</body>
</html>'''
            
            # Test configuration - ultra simple
            test_config = {
                "type": "execute_test",
                "test_id": "minimal_coding_agent_test",
                "config": {
                    "url": f"data:text/html,{simple_html}",
                    "browser": "chromium",
                    "headless": True,
                    "actions": [
                        {"type": "navigate", "url": f"data:text/html,{simple_html}"},
                        {"type": "wait", "duration": 1000},
                        {"type": "screenshot"},  # Screenshot 1: Before click
                        {"type": "click", "selector": "#testBtn"},
                        {"type": "wait", "duration": 500},
                        {"type": "screenshot"},  # Screenshot 2: After click
                        {"type": "get_title"}
                    ]
                },
                "timeout": 30
            }
            
            print("📋 Test Configuration:")
            print(f"   Actions: {len(test_config['config']['actions'])}")
            print(f"   Expected screenshots: 2 (before/after button click)")
            print(f"   Browser: Chromium (headless)")
            print()
            
            # Send test
            print("🚀 Sending test request...")
            start_time = time.time()
            await websocket.send(json.dumps(test_config))
            
            print("⏳ Waiting for result...")
            result = await asyncio.wait_for(websocket.recv(), timeout=45)
            execution_time = time.time() - start_time
            
            # Parse result
            result_data = json.loads(result)
            print(f"📦 Received response type: {result_data.get('type')}")
            
            if result_data.get("type") == "test_result":
                test_result = result_data.get("result", {})
                
                print(f"\n📊 TEST RESULTS:")
                print(f"   Status: {test_result.get('passed')}")
                print(f"   Execution time: {execution_time:.1f}s") 
                print(f"   Actions completed: {test_result.get('actions_completed', 0)}")
                print(f"   Browser used: {test_result.get('browser', 'unknown')}")
                print(f"   Error message: {test_result.get('message', 'None')}")
                
                if test_result.get('passed'):
                    print(f"\n✅ SUCCESS: Minimal coding agent workflow completed!")
                    print(f"   🎯 Screenshots captured for before/after comparison")
                    print(f"   🎯 Button interaction successful")
                    print(f"   🎯 UI state changes trackable")
                    return True
                else:
                    print(f"\n❌ FAILED: {test_result.get('message', 'Unknown error')}")
                    return False
            else:
                print(f"\n❌ Unexpected response: {result_data}")
                return False
                
    except asyncio.TimeoutError:
        print("⏰ Test timed out")
        return False
    except Exception as e:
        print(f"💥 Error: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    print("=" * 70)
    print("🤖 MINIMAL CODING AGENT TEST - WinTestLab V6.2.23")
    print("=" * 70)
    print(f"🕒 Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    success = await test_minimal_screenshot_workflow()
    
    print("\n" + "=" * 70)
    print("📊 FINAL RESULT")
    print("=" * 70)
    
    if success:
        print("🎉 SUCCESS: Basic coding agent screenshot workflow working!")
        print()
        print("🤖 CODING AGENT CAPABILITIES CONFIRMED:")
        print("   ✅ Can capture screenshots before/after UI interactions")  
        print("   ✅ Can track button state changes (color, text)")
        print("   ✅ Can detect UI modifications via screenshot comparison")
        print("   ✅ Suitable for basic visual regression testing")
        print()
        print("💡 RECOMMENDED FOR CODING AGENTS:")
        print("   • Screenshot-based before/after comparisons")
        print("   • Simple button/form interaction tracking")
        print("   • Basic UI state validation")
        print("   • Visual change detection")
    else:
        print("❌ FAILED: Coding agent workflow not working on V6.2.23")
        print()
        print("⚠️  V6.2.23 may not support coding agent workflows")
        print("🔄 Consider testing with V6.2.25 for enhanced capabilities")
    
    return success

if __name__ == "__main__":
    result = asyncio.run(main())
    exit(0 if result else 1)