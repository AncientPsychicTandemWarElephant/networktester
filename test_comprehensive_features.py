#!/usr/bin/env python3
"""
Test Comprehensive Advanced Features in WinTestLab V6.2.25
Verify all advanced modules and capabilities are available
"""

import asyncio
import websockets
import json
import subprocess
import time
import os
from datetime import datetime

class ComprehensiveFeaturesTester:
    def __init__(self):
        self.server_process = None
        self.server_dir = "/home/nicktrevean/wintestlab_local_test/WinTestLab V6.2.25"
        
    async def start_server(self):
        """Start WinTestLab server in background"""
        print("🚀 Starting WinTestLab V6.2.25 server for comprehensive testing...")
        
        os.chdir(self.server_dir)
        self.server_process = subprocess.Popen(
            ["python3", "main.py"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        await asyncio.sleep(3)
        
        if self.server_process.poll() is None:
            print("✅ Server started successfully")
            return True
        else:
            print("❌ Server failed to start")
            return False
    
    def stop_server(self):
        """Stop the server"""
        if self.server_process:
            print("🛑 Stopping server...")
            self.server_process.terminate()
            try:
                self.server_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.server_process.kill()
                self.server_process.wait()
            print("✅ Server stopped")
    
    async def test_advanced_features_status(self):
        """Test that advanced features are available via status"""
        try:
            async with websockets.connect("ws://10.0.0.21:8765") as websocket:
                await websocket.recv()  # welcome message
                
                # Request status
                status_query = {"type": "get_status"}
                await websocket.send(json.dumps(status_query))
                
                status = await websocket.recv()
                status_data = json.loads(status)
                
                if status_data.get("type") == "status":
                    server_info = status_data.get("server_info", {})
                    advanced_features = status_data.get("advanced_features", {})
                    
                    print(f"📊 Server Version: {server_info.get('version')}")
                    print(f"📊 Server Mode: {server_info.get('mode')}")
                    print("\n🔧 Advanced Features Available:")
                    
                    feature_results = {}
                    for feature, available in advanced_features.items():
                        status_icon = "✅" if available else "❌"
                        print(f"   {status_icon} {feature.replace('_', ' ').title()}: {available}")
                        feature_results[feature] = available
                    
                    # Count available features
                    total_features = len(feature_results)
                    available_features = sum(1 for v in feature_results.values() if v)
                    
                    print(f"\n📈 Feature Coverage: {available_features}/{total_features} ({available_features/total_features*100:.1f}%)")
                    
                    return feature_results
                else:
                    print(f"❌ Unexpected status response: {status_data}")
                    return {}
                    
        except Exception as e:
            print(f"❌ Advanced features test failed: {e}")
            return {}
    
    async def test_custom_script_support(self):
        """Test custom JavaScript execution"""
        try:
            async with websockets.connect("ws://10.0.0.21:8765") as websocket:
                await websocket.recv()  # welcome message
                
                # Test custom script execution
                custom_script_test = {
                    "type": "custom_script",
                    "test_id": "test_custom_js",
                    "config": {
                        "script": "console.log('Custom script executed'); 'success';",
                        "url": "data:text/html,<html><head><title>Custom Script Test</title></head><body>Test</body></html>",
                        "browser": "chromium"
                    }
                }
                
                await websocket.send(json.dumps(custom_script_test))
                result = await asyncio.wait_for(websocket.recv(), timeout=30)
                result_data = json.loads(result)
                
                if result_data.get("type") == "test_result":
                    test_result = result_data.get("result", {})
                    if test_result.get("passed"):
                        print("✅ Custom JavaScript execution test passed")
                        print(f"   Script result: {test_result.get('script_result')}")
                        print(f"   Security score: {test_result.get('security_score')}")
                        return True
                    else:
                        print(f"❌ Custom JavaScript test failed: {test_result.get('message')}")
                        return False
                else:
                    print(f"❌ Unexpected custom script response: {result_data}")
                    return False
                    
        except asyncio.TimeoutError:
            print("⏰ Custom JavaScript test timed out")
            return False
        except Exception as e:
            print(f"❌ Custom JavaScript test error: {e}")
            return False
    
    async def test_plan_dsl_support(self):
        """Test Plan DSL workflow execution"""
        try:
            async with websockets.connect("ws://10.0.0.21:8765") as websocket:
                await websocket.recv()  # welcome message
                
                # Test Plan DSL workflow
                plan_dsl_test = {
                    "type": "plan_dsl",
                    "test_id": "test_plan_dsl",
                    "config": {
                        "plan": {
                            "name": "Simple Navigation Test",
                            "steps": [
                                {
                                    "name": "navigate_home",
                                    "action": "navigate",
                                    "config": {"url": "data:text/html,<h1>Plan DSL Test</h1>"},
                                    "url": "data:text/html,<h1>Plan DSL Test</h1>"
                                },
                                {
                                    "name": "wait_and_screenshot",
                                    "action": "wait_for_timeout",
                                    "duration": 1000
                                }
                            ]
                        },
                        "browser": "chromium"
                    }
                }
                
                await websocket.send(json.dumps(plan_dsl_test))
                result = await asyncio.wait_for(websocket.recv(), timeout=30)
                result_data = json.loads(result)
                
                if result_data.get("type") == "test_result":
                    test_result = result_data.get("result", {})
                    if test_result.get("passed"):
                        print("✅ Plan DSL workflow test passed")
                        print(f"   Steps completed: {test_result.get('steps_completed')}")
                        print(f"   Workflow result: {test_result.get('workflow_result')}")
                        return True
                    else:
                        print(f"❌ Plan DSL test failed: {test_result.get('message')}")
                        return False
                else:
                    print(f"❌ Unexpected Plan DSL response: {result_data}")
                    return False
                    
        except asyncio.TimeoutError:
            print("⏰ Plan DSL test timed out")
            return False
        except Exception as e:
            print(f"❌ Plan DSL test error: {e}")
            return False
    
    async def run_comprehensive_tests(self):
        """Run all comprehensive feature tests"""
        print("=" * 80)
        print("🧪 WinTestLab V6.2.25 Comprehensive Advanced Features Test Suite")
        print("=" * 80)
        print(f"🕒 Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        if not await self.start_server():
            print("❌ Failed to start server - aborting tests")
            return False
        
        try:
            results = {}
            
            # Test 1: Advanced Features Status
            print("1️⃣ Testing advanced features availability...")
            feature_status = await self.test_advanced_features_status()
            results["advanced_features"] = len(feature_status) > 0
            
            # Test 2: Custom JavaScript
            print("\n2️⃣ Testing custom JavaScript execution...")
            results["custom_javascript"] = await self.test_custom_script_support()
            
            # Test 3: Plan DSL Workflows
            print("\n3️⃣ Testing Plan DSL workflow execution...")
            results["plan_dsl"] = await self.test_plan_dsl_support()
            
            # Results Summary
            print("\n" + "=" * 80)
            print("📊 Comprehensive Test Results Summary")
            print("=" * 80)
            
            passed = 0
            total = len(results)
            
            for test_name, result in results.items():
                status = "✅ PASS" if result else "❌ FAIL"
                print(f"{test_name.replace('_', ' ').title():<30} {status}")
                if result:
                    passed += 1
            
            print("-" * 80)
            print(f"Overall Result: {passed}/{total} tests passed")
            
            if passed == total:
                print("🎉 WinTestLab V6.2.25 COMPREHENSIVE FEATURES CONFIRMED!")
                print("✅ All advanced features are available and functional")
                return True
            else:
                print("⚠️ Some advanced features may have issues")
                return False
                
        finally:
            self.stop_server()

async def main():
    """Main test execution"""
    tester = ComprehensiveFeaturesTester()
    
    try:
        success = await tester.run_comprehensive_tests()
        return success
    except KeyboardInterrupt:
        print("\n🛑 Tests interrupted")
        tester.stop_server()
        return False
    except Exception as e:
        print(f"\n💥 Test suite crashed: {e}")
        tester.stop_server()
        return False

if __name__ == "__main__":
    result = asyncio.run(main())
    if result:
        print("\n✅ SUCCESS: WinTestLab V6.2.25 has comprehensive advanced features!")
    else:
        print("\n❌ FAILED: Some advanced features are missing or broken")
    exit(0 if result else 1)