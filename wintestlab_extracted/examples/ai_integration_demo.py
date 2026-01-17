#!/usr/bin/env python3
"""
AI Integration Demo - WINTESTLAB
Demonstrates the integrated AI validation capabilities in the WINTESTLAB system.
"""

import asyncio
import json
import sys
import os
import time
import websockets
from pathlib import Path
from typing import Dict, Any, Optional

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

class WinTestLabAIDemo:
    """
    Demonstration client showing AI validation integration
    """
    
    def __init__(self, server_url: str = "ws://localhost:8765"):
        self.server_url = server_url
        self.websocket = None
        self.connected = False
        self.test_results = []
    
    async def connect(self):
        """Connect to WINTESTLAB server"""
        try:
            print(f"🔗 Connecting to WINTESTLAB server at {self.server_url}")
            self.websocket = await websockets.connect(self.server_url)
            self.connected = True
            print("✅ Connected successfully!")
            
            # Send authentication message
            auth_message = {
                "type": "auth",
                "token": "demo_token",
                "name": "AI Integration Demo Client",
                "capabilities": ["playwright", "ai_validation"]
            }
            await self.websocket.send(json.dumps(auth_message))
            
            # Wait for welcome message
            response = await self.websocket.recv()
            welcome_data = json.loads(response)
            print(f"📝 Server response: {welcome_data.get('message', 'Connected')}")
            
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            self.connected = False
    
    async def disconnect(self):
        """Disconnect from server"""
        if self.websocket:
            await self.websocket.close()
            self.connected = False
            print("🔌 Disconnected from server")
    
    async def run_ai_validation_demo(self):
        """Run comprehensive AI validation demonstration"""
        if not self.connected:
            print("❌ Not connected to server")
            return
        
        print("\n🤖 Starting AI Validation Integration Demo")
        print("=" * 50)
        
        # Test configurations for different validation scenarios
        test_scenarios = [
            {
                "name": "Position Fix Test with AI Validation",
                "config": {
                    "url": "http://10.0.0.26:4004/tech-tree-from-working-latest.html",
                    "test_type": "position_fix",
                    "browser": "chromium",
                    "ai_validation_enabled": True
                },
                "description": "Tests D3.js node positioning with AI visual and layout validation"
            },
            {
                "name": "Basic Load Test with AI OCR",
                "config": {
                    "url": "http://10.0.0.26:4004/tech-tree-from-working-latest.html",
                    "test_type": "basic_load",
                    "browser": "chromium",
                    "ai_validation_enabled": True
                },
                "description": "Tests page loading with AI OCR text validation"
            },
            {
                "name": "Control Test (No AI Validation)",
                "config": {
                    "url": "http://10.0.0.26:4004/tech-tree-from-working-latest.html",
                    "test_type": "basic_load",
                    "browser": "chromium",
                    "ai_validation_enabled": False
                },
                "description": "Traditional test without AI validation for comparison"
            }
        ]
        
        for i, scenario in enumerate(test_scenarios, 1):
            print(f"\n🧪 Test {i}: {scenario['name']}")
            print(f"📋 Description: {scenario['description']}")
            print("▶️  Running test...")
            
            # Send test request
            test_request = {
                "type": "test_request",
                "test_config": scenario["config"]
            }
            
            await self.websocket.send(json.dumps(test_request))
            
            # Wait for test completion
            test_result = await self.wait_for_test_result()
            
            if test_result:
                self.analyze_test_result(test_result, scenario["name"])
                self.test_results.append({
                    "scenario": scenario["name"],
                    "result": test_result
                })
            
            # Wait between tests
            if i < len(test_scenarios):
                print("⏱️  Waiting 3 seconds before next test...")
                await asyncio.sleep(3)
    
    async def wait_for_test_result(self, timeout: int = 120) -> Optional[Dict[str, Any]]:
        """Wait for test result with timeout"""
        try:
            # Wait for test acceptance
            response = await asyncio.wait_for(self.websocket.recv(), timeout=10)
            acceptance_data = json.loads(response)
            
            if acceptance_data.get("type") == "test_accepted":
                print("✅ Test accepted by server")
            elif acceptance_data.get("type") == "error":
                print(f"❌ Test rejected: {acceptance_data.get('message')}")
                return None
            
            # Wait for test result
            print("⏳ Waiting for test completion...")
            result_response = await asyncio.wait_for(self.websocket.recv(), timeout=timeout)
            result_data = json.loads(result_response)
            
            if result_data.get("type") == "test_result":
                return result_data.get("result")
            else:
                print(f"⚠️  Unexpected response type: {result_data.get('type')}")
                return None
                
        except asyncio.TimeoutError:
            print("⏰ Test timed out")
            return None
        except Exception as e:
            print(f"❌ Error waiting for test result: {e}")
            return None
    
    def analyze_test_result(self, result: Dict[str, Any], test_name: str):
        """Analyze and display test result"""
        print(f"\n📊 Test Results for '{test_name}':")
        print("-" * 40)
        
        # Basic test result
        passed = result.get("passed", False)
        status_icon = "✅" if passed else "❌"
        print(f"{status_icon} Test Status: {'PASSED' if passed else 'FAILED'}")
        print(f"📝 Message: {result.get('message', 'No message')}")
        
        # Screenshot info
        screenshot = result.get("screenshot")
        if screenshot:
            print(f"📸 Screenshot: {screenshot}")
        
        # AI Validation Analysis
        ai_validation = result.get("ai_validation")
        ai_summary = result.get("ai_validation_summary")
        
        if ai_validation or ai_summary:
            print("\n🤖 AI Validation Results:")
            
            if ai_validation:
                # Full AI validation data
                print(f"   📋 Summary: {ai_validation.get('summary', 'No summary')}")
                print(f"   🎯 AI Passed: {'YES' if ai_validation.get('passed') else 'NO'}")
                
                # Visual validation
                visual = ai_validation.get("visual_validation")
                if visual:
                    similarity = visual.get("similarity", 0) * 100
                    print(f"   👁️  Visual: {similarity:.1f}% similarity")
                
                # OCR validation
                ocr = ai_validation.get("ocr_validation")
                if ocr:
                    text_found = "YES" if ocr.get("matched_expected") else "NO"
                    confidence = ocr.get("confidence", 0) * 100
                    print(f"   📝 OCR: Expected text found: {text_found} (confidence: {confidence:.1f}%)")
                
                # Layout validation
                layout = ai_validation.get("layout_validation")
                if layout:
                    stable = "YES" if layout.get("stable") else "NO"
                    shifted = layout.get("shifted_elements", 0)
                    print(f"   📐 Layout: Stable: {stable} ({shifted} elements shifted)")
                
                # Recommendations
                recommendations = ai_validation.get("recommendations", [])
                if recommendations:
                    print("   💡 Recommendations:")
                    for rec in recommendations:
                        print(f"      • {rec}")
            
            elif ai_summary:
                # Compressed AI validation data
                print(f"   🎯 AI Enabled: {'YES' if ai_summary.get('enabled') else 'NO'}")
                if ai_summary.get("enabled"):
                    print(f"   📋 Summary: {ai_summary.get('summary', 'No summary')}")
                    validation_types = ai_summary.get("validation_types", [])
                    for vtype in validation_types:
                        type_name = vtype.get("type", "unknown")
                        passed = "✅" if vtype.get("passed") else "❌"
                        print(f"   {passed} {type_name.title()} validation")
                else:
                    print(f"   ❓ Reason: {ai_summary.get('reason', 'Unknown')}")
        else:
            print("\n🤖 AI Validation: Not available")
    
    def generate_demo_report(self):
        """Generate a summary report of the demo"""
        print("\n" + "=" * 60)
        print("🎯 AI INTEGRATION DEMO REPORT")
        print("=" * 60)
        
        if not self.test_results:
            print("❌ No test results to report")
            return
        
        print(f"📊 Total Tests Run: {len(self.test_results)}")
        
        ai_enabled_tests = sum(1 for r in self.test_results 
                              if r['result'].get('ai_validation') or 
                                 r['result'].get('ai_validation_summary', {}).get('enabled', False))
        
        print(f"🤖 Tests with AI Validation: {ai_enabled_tests}/{len(self.test_results)}")
        
        # Test outcomes
        passed_tests = sum(1 for r in self.test_results if r['result'].get('passed', False))
        print(f"✅ Passed Tests: {passed_tests}/{len(self.test_results)}")
        
        # AI validation outcomes
        ai_passed = 0
        for result_data in self.test_results:
            result = result_data['result']
            ai_validation = result.get('ai_validation')
            if ai_validation and ai_validation.get('passed'):
                ai_passed += 1
        
        if ai_enabled_tests > 0:
            print(f"🤖 AI Validation Pass Rate: {ai_passed}/{ai_enabled_tests}")
        
        print("\n📋 Individual Test Results:")
        for i, result_data in enumerate(self.test_results, 1):
            scenario_name = result_data['scenario']
            result = result_data['result']
            
            test_status = "✅ PASSED" if result.get('passed') else "❌ FAILED"
            ai_status = ""
            
            ai_validation = result.get('ai_validation')
            ai_summary = result.get('ai_validation_summary')
            
            if ai_validation:
                ai_status = " | AI: ✅ PASSED" if ai_validation.get('passed') else " | AI: ❌ FAILED"
            elif ai_summary and ai_summary.get('enabled'):
                ai_status = " | AI: ✅ ENABLED"
            else:
                ai_status = " | AI: ❌ DISABLED"
            
            print(f"  {i}. {scenario_name}: {test_status}{ai_status}")
        
        print("\n💡 Integration Features Demonstrated:")
        print("   ✅ AI validation can be enabled/disabled per test")
        print("   ✅ Multiple AI validation types (Visual, OCR, Layout)")
        print("   ✅ Smart failure analysis and recommendations")
        print("   ✅ WebSocket protocol enhancement with AI data")
        print("   ✅ Backward compatibility with existing tests")
        print("   ✅ Configurable AI validation settings")
        
        print("\n🎉 Demo completed successfully!")

async def main():
    """Main demo function"""
    print("🚀 WINTESTLAB AI Integration Demo")
    print("=" * 40)
    
    # Check if server is likely running
    print("ℹ️  This demo requires WINTESTLAB server to be running on localhost:8765")
    print("   Start the server with: python simple_main_fixed.py")
    
    input("\n⏸️  Press Enter when server is ready...")
    
    demo = WinTestLabAIDemo()
    
    try:
        # Connect to server
        await demo.connect()
        
        if demo.connected:
            # Run AI validation demonstration
            await demo.run_ai_validation_demo()
            
            # Generate report
            demo.generate_demo_report()
        
    except KeyboardInterrupt:
        print("\n⏹️  Demo interrupted by user")
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
    finally:
        await demo.disconnect()

if __name__ == "__main__":
    print("🤖 WINTESTLAB AI Integration Demo Starting...")
    print("This demo showcases the AI validation capabilities integrated into WINTESTLAB")
    print()
    
    # Check Python version
    if sys.version_info < (3, 8):
        print("❌ Python 3.8+ required")
        sys.exit(1)
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Demo terminated by user")
    except Exception as e:
        print(f"\n💥 Demo crashed: {e}")
        sys.exit(1)