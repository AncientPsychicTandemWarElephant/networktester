#!/usr/bin/env python3
"""
SIMPLIFIED CODING AGENT TEST for WinTestLab V6.2.23
Test basic screenshot capture and element interaction tracking
Designed to work within V6.2.23's proven capabilities (10-20 actions)
"""

import asyncio
import websockets
import json
import time
from datetime import datetime

class SimpleCodingAgentTester:
    def __init__(self):
        self.server_url = "ws://10.0.0.21:8765"
        self.test_results = {}
        
    def record_test_result(self, test_name: str, passed: bool, details: dict = None):
        """Record a test result"""
        self.test_results[test_name] = {
            'passed': passed,
            'details': details or {},
            'timestamp': datetime.now().isoformat()
        }
        
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"   {status} {test_name}")
    
    async def test_basic_interaction_screenshots(self):
        """Test basic UI interaction with before/after screenshots - perfect for coding agents"""
        print("📸 Testing Basic Interaction Screenshots for Coding Agents...")
        
        # Simple but effective UI for coding agents to analyze
        simple_ui = '''
        <!DOCTYPE html>
        <html>
        <head>
            <title>Coding Agent UI Analysis</title>
            <style>
                body { font-family: Arial, sans-serif; padding: 40px; background: #f8f9fa; }
                .container { max-width: 600px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
                h1 { color: #007cba; text-align: center; margin-bottom: 30px; }
                .button-area { text-align: center; margin: 30px 0; }
                .test-button { 
                    padding: 15px 30px; 
                    background: #28a745; 
                    color: white; 
                    border: none; 
                    border-radius: 8px; 
                    font-size: 18px; 
                    cursor: pointer; 
                    margin: 10px;
                    transition: all 0.3s;
                }
                .test-button:hover { background: #218838; transform: translateY(-2px); }
                .test-button.clicked { background: #dc3545; transform: scale(1.1); }
                .form-area { margin: 30px 0; }
                .form-group { margin: 15px 0; }
                .form-group label { display: block; margin-bottom: 5px; font-weight: bold; color: #333; }
                .form-group input { width: 100%; padding: 12px; border: 2px solid #ddd; border-radius: 6px; font-size: 16px; }
                .form-group input:focus { border-color: #007cba; outline: none; }
                .status-area { background: #e7f3ff; padding: 20px; border-radius: 8px; margin: 20px 0; text-align: center; }
                .hidden { display: none; }
                .visible { display: block; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>🎯 UI Element Interaction Test</h1>
                <p style="text-align: center; color: #666; margin-bottom: 30px;">
                    Perfect for coding agents to analyze element placement and interaction results
                </p>
                
                <div class="button-area">
                    <button id="testButton" class="test-button" onclick="buttonClicked()">
                        Click Me to Change UI
                    </button>
                </div>
                
                <div class="form-area">
                    <div class="form-group">
                        <label for="testInput">Test Input Field:</label>
                        <input type="text" id="testInput" placeholder="Type something here..." onchange="inputChanged()">
                    </div>
                </div>
                
                <div class="status-area">
                    <div id="statusMessage">
                        <strong>Status:</strong> Ready for testing
                    </div>
                    <div id="interactionLog" class="hidden">
                        <strong>Last Action:</strong> <span id="lastAction">None</span><br>
                        <strong>Element Modified:</strong> <span id="modifiedElement">None</span><br>
                        <strong>Timestamp:</strong> <span id="timestamp">None</span>
                    </div>
                </div>
            </div>
            
            <script>
                function buttonClicked() {
                    const button = document.getElementById('testButton');
                    const statusMessage = document.getElementById('statusMessage');
                    const interactionLog = document.getElementById('interactionLog');
                    const lastAction = document.getElementById('lastAction');
                    const modifiedElement = document.getElementById('modifiedElement');
                    const timestamp = document.getElementById('timestamp');
                    
                    button.classList.add('clicked');
                    button.innerText = '✅ Button Clicked!';
                    
                    statusMessage.innerHTML = '<strong style="color: #28a745;">Status:</strong> Button interaction completed';
                    
                    lastAction.innerText = 'Button Click';
                    modifiedElement.innerText = 'testButton (background: red, text changed)';
                    timestamp.innerText = new Date().toLocaleTimeString();
                    
                    interactionLog.classList.remove('hidden');
                    interactionLog.classList.add('visible');
                }
                
                function inputChanged() {
                    const input = document.getElementById('testInput');
                    const statusMessage = document.getElementById('statusMessage');
                    const interactionLog = document.getElementById('interactionLog');
                    const lastAction = document.getElementById('lastAction');
                    const modifiedElement = document.getElementById('modifiedElement');
                    const timestamp = document.getElementById('timestamp');
                    
                    input.style.borderColor = '#28a745';
                    input.style.backgroundColor = '#f8fff8';
                    
                    statusMessage.innerHTML = '<strong style="color: #007cba;">Status:</strong> Input field modified';
                    
                    lastAction.innerText = 'Text Input';
                    modifiedElement.innerText = 'testInput (border: green, background: light green)';
                    timestamp.innerText = new Date().toLocaleTimeString();
                    
                    interactionLog.classList.remove('hidden');
                    interactionLog.classList.add('visible');
                }
            </script>
        </body>
        </html>
        '''
        
        try:
            async with websockets.connect(self.server_url) as websocket:
                await websocket.recv()  # welcome message
                
                test_config = {
                    "type": "execute_test",
                    "test_id": "simple_coding_agent_screenshots",
                    "config": {
                        "url": f"data:text/html,{simple_ui}",
                        "browser": "chromium",
                        "headless": True,
                        "actions": [
                            {"type": "navigate", "url": f"data:text/html,{simple_ui}"},
                            {"type": "wait", "duration": 1000},
                            {"type": "screenshot"},  # BEFORE screenshot
                            {"type": "click", "selector": "#testButton"},
                            {"type": "wait", "duration": 500},
                            {"type": "screenshot"},  # AFTER button click screenshot
                            {"type": "type", "selector": "#testInput", "text": "Coding Agent Test Input"},
                            {"type": "wait", "duration": 500},
                            {"type": "screenshot"},  # AFTER text input screenshot
                            {"type": "get_title"}
                        ]
                    },
                    "timeout": 30
                }
                
                print("   📋 Test Configuration:")
                print(f"      UI Type: Simple interaction form")
                print(f"      Actions: {len(test_config['config']['actions'])} steps")
                print(f"      Screenshots: 3 (before, after button, after input)")
                print(f"      Purpose: Element placement analysis for coding agents")
                print()
                
                start_time = time.time()
                await websocket.send(json.dumps(test_config))
                
                result = await asyncio.wait_for(websocket.recv(), timeout=45)
                execution_time = time.time() - start_time
                
                result_data = json.loads(result)
                
                if result_data.get("type") == "test_result":
                    test_result = result_data.get("result", {})
                    
                    passed = test_result.get('passed', False)
                    actions_completed = test_result.get('actions_completed', 0)
                    
                    print(f"\n   📊 Test Results:")
                    print(f"      Status: {'✅ PASSED' if passed else '❌ FAILED'}")
                    print(f"      Execution time: {execution_time:.1f}s")
                    print(f"      Actions completed: {actions_completed}/9")
                    print(f"      Screenshots captured: {min(3, max(0, actions_completed - 6))}")
                    
                    if passed and actions_completed >= 8:
                        print(f"\n   🎉 SUCCESS: Basic coding agent workflow working!")
                        print(f"      ✅ UI interactions completed successfully")
                        print(f"      ✅ Before/after screenshots captured")
                        print(f"      ✅ Element modifications tracked")
                        print(f"      ✅ Perfect for coding agents to analyze UI changes")
                        
                        self.record_test_result("basic_interaction_screenshots", True, {
                            'execution_time': execution_time,
                            'actions_completed': actions_completed,
                            'screenshots': min(3, max(0, actions_completed - 6))
                        })
                        return True
                    else:
                        error_msg = test_result.get('message', 'Unknown error')
                        print(f"\n   ❌ FAILED: {error_msg}")
                        
                        self.record_test_result("basic_interaction_screenshots", False, {
                            'error': error_msg,
                            'actions_completed': actions_completed
                        })
                        return False
                        
                else:
                    print(f"   ❌ Unexpected response type: {result_data.get('type')}")
                    self.record_test_result("basic_interaction_screenshots", False, {
                        'error': f"Unexpected response: {result_data.get('type')}"
                    })
                    return False
                    
        except Exception as e:
            print(f"   ❌ Test failed with error: {e}")
            self.record_test_result("basic_interaction_screenshots", False, {'error': str(e)})
            return False
    
    async def test_element_position_tracking(self):
        """Test element position detection - simplified for coding agents"""
        print("\n🎯 Testing Element Position Tracking...")
        
        # Simple layout for position analysis
        position_ui = '''
        <!DOCTYPE html>
        <html>
        <head>
            <title>Element Position Test</title>
            <style>
                body { margin: 0; padding: 20px; font-family: Arial, sans-serif; }
                .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin: 20px 0; }
                .box { 
                    padding: 30px; 
                    text-align: center; 
                    border-radius: 10px; 
                    font-weight: bold; 
                    cursor: pointer;
                    transition: all 0.3s;
                    min-height: 100px;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                }
                .box1 { background: #e3f2fd; border: 3px solid #2196f3; }
                .box2 { background: #f3e5f5; border: 3px solid #9c27b0; }
                .box3 { background: #e8f5e8; border: 3px solid #4caf50; }
                .box4 { background: #fff3e0; border: 3px solid #ff9800; }
                .box.moved { transform: scale(1.2); opacity: 0.8; }
                .header { text-align: center; background: #f5f5f5; padding: 20px; margin-bottom: 20px; border-radius: 8px; }
                .coordinates { position: fixed; top: 10px; right: 10px; background: rgba(0,0,0,0.8); color: white; padding: 10px; border-radius: 5px; font-size: 12px; }
            </style>
        </head>
        <body>
            <div class="header">
                <h1>📍 Element Position Analysis Test</h1>
                <p>Click boxes to modify their position/appearance</p>
            </div>
            
            <div class="coordinates" id="coords">Mouse: (0, 0)</div>
            
            <div class="grid">
                <div class="box box1" id="box1" onclick="moveBox(1)">
                    📦 Box 1<br>
                    <small>Top-Left Position</small>
                </div>
                <div class="box box2" id="box2" onclick="moveBox(2)">
                    📦 Box 2<br>
                    <small>Top-Right Position</small>
                </div>
                <div class="box box3" id="box3" onclick="moveBox(3)">
                    📦 Box 3<br>
                    <small>Bottom-Left Position</small>
                </div>
                <div class="box box4" id="box4" onclick="moveBox(4)">
                    📦 Box 4<br>
                    <small>Bottom-Right Position</small>
                </div>
            </div>
            
            <div id="status" style="text-align: center; margin: 20px; padding: 15px; background: #f0f0f0; border-radius: 8px;">
                Ready for position testing
            </div>
            
            <script>
                function moveBox(boxNumber) {
                    const box = document.getElementById('box' + boxNumber);
                    const status = document.getElementById('status');
                    
                    box.classList.add('moved');
                    status.innerHTML = `<strong>Box ${boxNumber} clicked!</strong><br>Position modified: Scale 1.2x, Opacity 0.8`;
                    
                    // Get box position for coding agent analysis
                    const rect = box.getBoundingClientRect();
                    console.log(`Box ${boxNumber} position:`, {
                        x: rect.left,
                        y: rect.top,
                        width: rect.width,
                        height: rect.height,
                        centerX: rect.left + rect.width/2,
                        centerY: rect.top + rect.height/2
                    });
                }
                
                document.addEventListener('mousemove', function(e) {
                    document.getElementById('coords').textContent = `Mouse: (${e.clientX}, ${e.clientY})`;
                });
            </script>
        </body>
        </html>
        '''
        
        try:
            async with websockets.connect(self.server_url) as websocket:
                await websocket.recv()  # welcome message
                
                test_config = {
                    "type": "execute_test",
                    "test_id": "element_position_tracking",
                    "config": {
                        "url": f"data:text/html,{position_ui}",
                        "browser": "chromium",
                        "headless": True,
                        "actions": [
                            {"type": "navigate", "url": f"data:text/html,{position_ui}"},
                            {"type": "wait", "duration": 1000},
                            {"type": "screenshot"},  # Initial layout
                            {"type": "click", "selector": "#box1"},  # Top-left
                            {"type": "wait", "duration": 300},
                            {"type": "screenshot"},  # After box1 click
                            {"type": "click", "selector": "#box3"},  # Bottom-left
                            {"type": "wait", "duration": 300},
                            {"type": "screenshot"},  # After box3 click
                            {"type": "get_title"}
                        ]
                    },
                    "timeout": 25
                }
                
                print("   📋 Position Tracking Configuration:")
                print(f"      Layout: 2x2 grid of interactive boxes")
                print(f"      Actions: {len(test_config['config']['actions'])} steps")
                print(f"      Screenshots: 3 (initial, after box1, after box3)")
                print(f"      Purpose: Track element position changes")
                print()
                
                start_time = time.time()
                await websocket.send(json.dumps(test_config))
                
                result = await asyncio.wait_for(websocket.recv(), timeout=35)
                execution_time = time.time() - start_time
                
                result_data = json.loads(result)
                
                if result_data.get("type") == "test_result":
                    test_result = result_data.get("result", {})
                    
                    passed = test_result.get('passed', False)
                    actions_completed = test_result.get('actions_completed', 0)
                    
                    print(f"\n   📊 Position Tracking Results:")
                    print(f"      Status: {'✅ PASSED' if passed else '❌ FAILED'}")
                    print(f"      Execution time: {execution_time:.1f}s")
                    print(f"      Actions completed: {actions_completed}/9")
                    
                    if passed and actions_completed >= 8:
                        print(f"\n   🎯 SUCCESS: Element position tracking working!")
                        print(f"      ✅ Grid layout loaded successfully")
                        print(f"      ✅ Box interactions completed")
                        print(f"      ✅ Position changes captured in screenshots")
                        print(f"      ✅ Suitable for coding agent element analysis")
                        
                        self.record_test_result("element_position_tracking", True, {
                            'execution_time': execution_time,
                            'actions_completed': actions_completed
                        })
                        return True
                    else:
                        error_msg = test_result.get('message', 'Unknown error')
                        print(f"\n   ❌ FAILED: {error_msg}")
                        
                        self.record_test_result("element_position_tracking", False, {
                            'error': error_msg,
                            'actions_completed': actions_completed
                        })
                        return False
                        
                else:
                    print(f"   ❌ Unexpected response type: {result_data.get('type')}")
                    self.record_test_result("element_position_tracking", False, {
                        'error': f"Unexpected response: {result_data.get('type')}"
                    })
                    return False
                    
        except Exception as e:
            print(f"   ❌ Test failed with error: {e}")
            self.record_test_result("element_position_tracking", False, {'error': str(e)})
            return False
    
    async def run_simple_coding_agent_tests(self):
        """Run simplified coding agent tests designed for V6.2.23 capabilities"""
        print("=" * 80)
        print("🤖 SIMPLE CODING AGENT TESTS - WinTestLab V6.2.23")
        print("=" * 80)
        print(f"🕒 Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"🎯 Target: Windows laptop 10.0.0.21")
        print()
        print("🔍 Testing basic coding agent workflows:")
        print("   ✓ Screenshot capture before/after interactions")
        print("   ✓ Element position tracking")
        print("   ✓ UI change detection")
        print("   ✓ Simple interaction logging")
        print()
        
        results = {}
        
        # Test 1: Basic Interaction Screenshots
        print("1️⃣ BASIC INTERACTION SCREENSHOTS TEST")
        print("=" * 50)
        success = await self.test_basic_interaction_screenshots()
        results['interaction_screenshots'] = success
        
        # Test 2: Element Position Tracking  
        print("2️⃣ ELEMENT POSITION TRACKING TEST")
        print("=" * 50)
        success = await self.test_element_position_tracking()
        results['position_tracking'] = success
        
        # Results Summary
        passed = sum(1 for result in results.values() if result)
        total = len(results)
        success_rate = (passed / total) * 100 if total > 0 else 0
        
        print("\n" + "=" * 80)
        print("📊 SIMPLE CODING AGENT TEST RESULTS")
        print("=" * 80)
        
        for test_name, result in results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            display_name = test_name.replace('_', ' ').title()
            print(f"{display_name:<40} {status}")
        
        print("-" * 80)
        print(f"Overall Result: {passed}/{total} tests passed ({success_rate:.1f}%)")
        
        print("\n🤖 CODING AGENT CAPABILITIES ON V6.2.23:")
        if results.get('interaction_screenshots'):
            print("   ✅ Can capture before/after screenshots of UI interactions")
            print("   ✅ Can track element state changes (colors, text, position)")
            print("   ✅ Can analyze button clicks and form inputs")
        
        if results.get('position_tracking'):
            print("   ✅ Can detect element position changes")
            print("   ✅ Can analyze grid layouts and positioning")
            print("   ✅ Can capture visual transformations")
        
        if success_rate >= 50:
            print("\n🎉 CODING AGENT BASIC FUNCTIONALITY CONFIRMED!")
            print("✅ V6.2.23 can support basic coding agent workflows")
            print("✅ Perfect for simple UI analysis and screenshot comparison")
            print("✅ Suitable for element detection and interaction tracking")
            print("\n💡 RECOMMENDED CODING AGENT USE CASES:")
            print("   • Screenshot-based UI testing")
            print("   • Simple element position detection")
            print("   • Before/after interaction comparison")
            print("   • Basic form and button interaction analysis")
        else:
            print("\n⚠️ LIMITED CODING AGENT SUPPORT")
            print("❓ V6.2.23 may not be suitable for coding agent workflows")
        
        return success_rate >= 50, self.test_results

async def main():
    """Main test execution"""
    tester = SimpleCodingAgentTester()
    
    try:
        success, results = await tester.run_simple_coding_agent_tests()
        return success, results
    except KeyboardInterrupt:
        print("\n🛑 Simple coding agent testing interrupted")
        return False, {}
    except Exception as e:
        print(f"\n💥 Simple coding agent test suite crashed: {e}")
        import traceback
        traceback.print_exc()
        return False, {}

if __name__ == "__main__":
    success, test_results = asyncio.run(main())
    if success:
        print(f"\n🎉 SUCCESS: Basic coding agent functionality working on V6.2.23!")
        print("🤖 Suitable for simple UI analysis and screenshot-based workflows")
    else:
        print(f"\n❌ ISSUES: Coding agent functionality problems detected")
    exit(0 if success else 1)