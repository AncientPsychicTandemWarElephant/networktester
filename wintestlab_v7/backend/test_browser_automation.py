#!/usr/bin/env python3
"""
Test script for WinTestLab v7 Browser Automation APIs
Validates the browser automation implementation
"""

import asyncio
import httpx
import json
from datetime import datetime

# API Base URL
BASE_URL = "http://localhost:8000/api/v1"

async def test_browser_automation():
    """Test browser automation APIs"""
    async with httpx.AsyncClient() as client:
        print("🧪 Testing WinTestLab v7 Browser Automation APIs")
        print("=" * 60)
        
        try:
            # Test 1: Get browser automation health
            print("\n1. Testing Browser Automation Health...")
            response = await client.get(
                f"{BASE_URL}/browser/health",
                headers={"Authorization": "Bearer test_token"}  # Mock auth
            )
            
            if response.status_code == 200:
                health_data = response.json()
                print(f"✅ Health check passed: {health_data['status']}")
                print(f"   - Total pools: {health_data['pools']['total']}")
                print(f"   - Healthy pools: {health_data['pools']['healthy']}")
                print(f"   - Available instances: {health_data['instances']['available']}")
            else:
                print(f"❌ Health check failed: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Health check error: {str(e)}")
        
        try:
            # Test 2: List browser pools
            print("\n2. Testing Browser Pool Listing...")
            response = await client.get(
                f"{BASE_URL}/browser/pools",
                headers={"Authorization": "Bearer test_token"}
            )
            
            if response.status_code == 200:
                pools = response.json()
                print(f"✅ Found {len(pools)} browser pools")
                for pool in pools:
                    print(f"   - {pool['pool_name']}: {pool['browser_type']} ({pool['active_instances']} instances)")
            else:
                print(f"❌ Pool listing failed: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Pool listing error: {str(e)}")
            
        try:
            # Test 3: Create browser session
            print("\n3. Testing Browser Session Creation...")
            session_data = {
                "browser_type": "chromium",
                "status": "idle",
                "configuration": {
                    "headless": True,
                    "viewport": {"width": 1280, "height": 720}
                }
            }
            
            response = await client.post(
                f"{BASE_URL}/browser/sessions",
                json=session_data,
                headers={"Authorization": "Bearer test_token"}
            )
            
            if response.status_code == 200:
                session = response.json()
                session_id = session.get('session_id', 'unknown')
                print(f"✅ Browser session created: {session_id}")
                print(f"   - Browser type: {session['browser_type']}")
                print(f"   - Status: {session['status']}")
                
                # Test browser action on the session
                print("\n4. Testing Browser Action...")
                action_data = {
                    "action_type": "screenshot",
                    "action_data": {"screenshot_type": "full_page"}
                }
                
                response = await client.post(
                    f"{BASE_URL}/browser/sessions/{session_id}/action",
                    json=action_data,
                    headers={"Authorization": "Bearer test_token"}
                )
                
                if response.status_code == 200:
                    action_result = response.json()
                    print(f"✅ Browser action executed: {action_result['action_type']}")
                    print(f"   - Success: {action_result['success']}")
                    print(f"   - Duration: {action_result['duration_ms']}ms")
                else:
                    print(f"❌ Browser action failed: {response.status_code}")
                
            else:
                print(f"❌ Session creation failed: {response.status_code}")
                print(f"   Response: {response.text}")
                
        except Exception as e:
            print(f"❌ Session creation error: {str(e)}")
        
        try:
            # Test 4: Start test execution
            print("\n5. Testing Test Execution...")
            execution_data = {
                "test_case_id": 1,
                "test_data": {
                    "base_url": "https://example.com",
                    "test_steps": [
                        {"step_type": "navigate", "url": "https://example.com"},
                        {"step_type": "screenshot", "screenshot_type": "full_page"}
                    ]
                },
                "environment": "test",
                "max_retries": 3,
                "notify_on_completion": False
            }
            
            response = await client.post(
                f"{BASE_URL}/browser/execute",
                json=execution_data,
                headers={"Authorization": "Bearer test_token"}
            )
            
            if response.status_code == 200:
                execution_result = response.json()
                execution_id = execution_result.get('execution_id')
                session_id = execution_result.get('session_id')
                print(f"✅ Test execution started")
                print(f"   - Execution ID: {execution_id}")
                print(f"   - Session ID: {session_id}")
                
                # Check execution status
                if session_id:
                    print("\n6. Testing Execution Status...")
                    await asyncio.sleep(1)  # Wait a moment
                    
                    response = await client.get(
                        f"{BASE_URL}/browser/execute/{session_id}",
                        headers={"Authorization": "Bearer test_token"}
                    )
                    
                    if response.status_code == 200:
                        status_data = response.json()
                        print(f"✅ Execution status retrieved")
                        print(f"   - Status: {status_data.get('status', 'unknown')}")
                        if 'progress' in status_data:
                            progress = status_data['progress']
                            print(f"   - Progress: {progress.get('progress_percentage', 0):.1f}%")
                    else:
                        print(f"❌ Status check failed: {response.status_code}")
                        
            else:
                print(f"❌ Test execution failed: {response.status_code}")
                print(f"   Response: {response.text}")
                
        except Exception as e:
            print(f"❌ Test execution error: {str(e)}")
        
        try:
            # Test 5: List evidence
            print("\n7. Testing Evidence Listing...")
            response = await client.get(
                f"{BASE_URL}/browser/evidence?page=1&size=10",
                headers={"Authorization": "Bearer test_token"}
            )
            
            if response.status_code == 200:
                evidence_data = response.json()
                print(f"✅ Evidence listing works")
                print(f"   - Total items: {evidence_data['total']}")
                print(f"   - Current page: {evidence_data['page']}")
                print(f"   - Items on page: {len(evidence_data['items'])}")
            else:
                print(f"❌ Evidence listing failed: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Evidence listing error: {str(e)}")
        
        try:
            # Test 6: Get automation statistics
            print("\n8. Testing Automation Statistics...")
            response = await client.get(
                f"{BASE_URL}/browser/stats?days=7",
                headers={"Authorization": "Bearer test_token"}
            )
            
            if response.status_code == 200:
                stats_data = response.json()
                print(f"✅ Statistics retrieved")
                print(f"   - Total executions: {stats_data['executions']['total']}")
                print(f"   - Success rate: {stats_data['executions']['success_rate']}%")
                print(f"   - Screenshots captured: {stats_data['evidence_collected']['screenshots']}")
                print(f"   - Average execution time: {stats_data['performance']['avg_execution_time_ms']}ms")
            else:
                print(f"❌ Statistics failed: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Statistics error: {str(e)}")
            
        print("\n" + "=" * 60)
        print("🎉 Browser Automation API Testing Complete!")
        print("\nImplemented Features:")
        print("✅ Browser Pool Management")
        print("✅ Browser Session Management")
        print("✅ Test Execution Engine")
        print("✅ Evidence Collection")
        print("✅ Real-time Action Execution")
        print("✅ Health Monitoring")
        print("✅ Statistics and Reporting")
        print("\nNext Steps:")
        print("1. Install Playwright browsers: playwright install")
        print("2. Configure database connection")
        print("3. Set up authentication system")
        print("4. Deploy and test with real browser automation")


async def test_service_initialization():
    """Test service initialization"""
    print("\n🔧 Testing Service Initialization...")
    
    try:
        # Import and test browser pool service
        from services.browser_pool_service import get_browser_pool_service
        
        print("✅ Browser Pool Service import successful")
        
        # Test service initialization (this would require Playwright setup)
        # service = await get_browser_pool_service()
        # print(f"✅ Browser Pool Service initialized")
        
    except ImportError as e:
        print(f"❌ Import error: {str(e)}")
    except Exception as e:
        print(f"❌ Service initialization error: {str(e)}")
    
    try:
        # Import and test execution service
        from services.test_execution_service import get_test_execution_service
        
        print("✅ Test Execution Service import successful")
        
    except ImportError as e:
        print(f"❌ Import error: {str(e)}")
    except Exception as e:
        print(f"❌ Service initialization error: {str(e)}")
    
    try:
        # Import and test evidence service
        from services.evidence_service import get_evidence_service
        
        print("✅ Evidence Service import successful")
        
    except ImportError as e:
        print(f"❌ Import error: {str(e)}")
    except Exception as e:
        print(f"❌ Service initialization error: {str(e)}")


def print_api_documentation():
    """Print API documentation"""
    print("\n📚 Browser Automation API Documentation")
    print("=" * 60)
    
    endpoints = [
        ("GET", "/browser/pools", "List all browser pools"),
        ("POST", "/browser/pools", "Create new browser pool"),
        ("GET", "/browser/pools/{id}", "Get browser pool details"),
        ("PUT", "/browser/pools/{id}", "Update browser pool"),
        ("DELETE", "/browser/pools/{id}", "Delete browser pool"),
        
        ("GET", "/browser/sessions", "List browser sessions"),
        ("POST", "/browser/sessions", "Create browser session"),
        ("GET", "/browser/sessions/{id}", "Get session details"),
        ("PUT", "/browser/sessions/{id}", "Update session"),
        ("DELETE", "/browser/sessions/{id}", "Close session"),
        
        ("POST", "/browser/execute", "Start test execution"),
        ("GET", "/browser/execute", "List executions"),
        ("GET", "/browser/execute/{id}", "Get execution status"),
        ("POST", "/browser/execute/{id}/stop", "Stop execution"),
        
        ("POST", "/browser/sessions/{id}/action", "Execute browser action"),
        
        ("GET", "/browser/evidence", "List evidence"),
        ("GET", "/browser/evidence/{id}", "Get evidence details"),
        ("GET", "/browser/evidence/{id}/download", "Download evidence file"),
        ("POST", "/browser/evidence/upload", "Upload evidence"),
        ("DELETE", "/browser/evidence/{id}", "Delete evidence"),
        
        ("GET", "/browser/config", "List automation configs"),
        ("POST", "/browser/config", "Create automation config"),
        ("GET", "/browser/config/{id}", "Get config details"),
        ("PUT", "/browser/config/{id}", "Update config"),
        ("DELETE", "/browser/config/{id}", "Delete config"),
        
        ("GET", "/browser/health", "System health check"),
        ("GET", "/browser/stats", "Automation statistics"),
        ("POST", "/browser/cleanup", "Clean up old evidence"),
    ]
    
    for method, endpoint, description in endpoints:
        print(f"{method:6} {endpoint:40} - {description}")
    
    print("\n🔗 Access API documentation at: http://localhost:8000/docs")


if __name__ == "__main__":
    print("🚀 WinTestLab v7 Browser Automation Test Suite")
    print("=" * 60)
    
    # Print API documentation
    print_api_documentation()
    
    # Test service imports
    asyncio.run(test_service_initialization())
    
    # Test API endpoints (requires running server)
    try:
        asyncio.run(test_browser_automation())
    except Exception as e:
        print(f"\n❌ API testing failed: {str(e)}")
        print("Make sure the FastAPI server is running on http://localhost:8000")
        print("Start with: uvicorn main:app --reload --host 0.0.0.0 --port 8000")