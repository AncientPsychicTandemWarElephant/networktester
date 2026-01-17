import json
import requests
from datetime import datetime

# Test configuration
test_data = {
    "test_name": "Test Workflow UI Validation",
    "test_type": "comprehensive",
    "description": "Validates complete test workflow in UI: creation, pipeline entry, status transitions (pending→queued→running→completed), progress tracking, results display, report generation, and activity logging. Tests 20 scenarios of the testing pipeline itself.",
    "priority": "critical",
    "assigned_to": "qa-agent_002",
    "created_by": "qa-agent_002",
    "config": {
        "test_file": "tests/test_workflow_validation_comprehensive.js",
        "test_command": "node tests/test_workflow_validation_comprehensive.js",
        "timeout": 180000,
        "test_cases": [
            {
                "id": "TWV001",
                "name": "Test Creation & Pipeline Entry",
                "description": "Verify test can be created and appears in pipeline UI"
            },
            {
                "id": "TWV002",
                "name": "Test Queue Position",
                "description": "Verify test appears in correct queue position based on priority"
            },
            {
                "id": "TWV003",
                "name": "Test Assignment to Agent",
                "description": "Verify test can be assigned to an agent and UI reflects assignment"
            },
            {
                "id": "TWV004",
                "name": "Test Status - Pending to Queued",
                "description": "Verify test status changes from pending to queued when assigned"
            },
            {
                "id": "TWV005",
                "name": "Test Status - Queued to Running",
                "description": "Verify test status changes to running when execution starts"
            },
            {
                "id": "TWV006",
                "name": "Test Progress Indicators",
                "description": "Verify progress indicators update during test execution"
            },
            {
                "id": "TWV007",
                "name": "Test Duration Tracking",
                "description": "Verify test duration is tracked and displayed"
            },
            {
                "id": "TWV008",
                "name": "Test Status - Running to Completed",
                "description": "Verify test moves to completed section when finished"
            },
            {
                "id": "TWV009",
                "name": "Test Results Display",
                "description": "Verify test results (pass/fail counts) display correctly"
            },
            {
                "id": "TWV010",
                "name": "Test Report Generation",
                "description": "Verify test report is generated and accessible"
            },
            {
                "id": "TWV011",
                "name": "Screenshot Integration",
                "description": "Verify screenshots are linked and viewable in results"
            },
            {
                "id": "TWV012",
                "name": "Error Message Display",
                "description": "Verify error messages display for failed tests"
            },
            {
                "id": "TWV013",
                "name": "Test History Persistence",
                "description": "Verify completed tests remain in history"
            },
            {
                "id": "TWV014",
                "name": "Test Result Statistics",
                "description": "Verify statistics (pass rate, duration) calculate correctly"
            },
            {
                "id": "TWV015",
                "name": "Activity Log Integration",
                "description": "Verify test events appear in activity log"
            },
            {
                "id": "TWV016",
                "name": "Real-time Updates",
                "description": "Verify UI updates in real-time without refresh"
            },
            {
                "id": "TWV017",
                "name": "Test Filtering & Search",
                "description": "Verify tests can be filtered by status, type, and searched"
            },
            {
                "id": "TWV018",
                "name": "Test Report Export",
                "description": "Verify test reports can be exported/downloaded"
            },
            {
                "id": "TWV019",
                "name": "Clear Completed Tests",
                "description": "Verify completed tests can be cleared from UI"
            },
            {
                "id": "TWV020",
                "name": "Test Pipeline Metrics",
                "description": "Verify overall pipeline metrics update correctly"
            }
        ],
        "requirements": [
            "Creates real test entries via API",
            "Simulates complete test lifecycle",
            "Validates UI updates at each stage",
            "Checks cross-component consistency",
            "Verifies report generation"
        ],
        "mock_data": {
            "creates_test": True,
            "simulates_execution": True,
            "submits_results": True
        }
    }
}

# Add test to pipeline
try:
    response = requests.post(
        'http://localhost:8000/api/test-pipeline',
        json=test_data,
        headers={'Content-Type': 'application/json'}
    )
    
    if response.status_code == 200:
        result = response.json()
        print(f"✅ Test Workflow Validation test added successfully!")
        print(f"Test ID: {result.get('test_id', 'Unknown')}")
        print(f"Status: {result.get('status', 'Unknown')}")
        print("\nTest Details:")
        print(f"- Name: {test_data['test_name']}")
        print(f"- Type: {test_data['test_type']}")
        print(f"- Priority: {test_data['priority']}")
        print(f"- Test Cases: {len(test_data['config']['test_cases'])}")
        print(f"- Assigned to: {test_data['assigned_to']}")
        print("\nThis test will:")
        print("- Create a mock test in the pipeline")
        print("- Simulate its complete lifecycle")
        print("- Validate UI updates at each stage")
        print("- Check report generation")
        print("- Verify activity logging")
    else:
        print(f"❌ Failed to add test: HTTP {response.status_code}")
        print(f"Response: {response.text}")
        
except Exception as e:
    print(f"❌ Error adding test to pipeline: {e}")

# Also save test metadata locally
metadata_file = '/home/nicktrevean/roadmap-app/planner-interface/tests/test_workflow_validation_metadata.json'
with open(metadata_file, 'w') as f:
    json.dump({
        **test_data,
        "created_at": datetime.now().isoformat(),
        "test_file_location": "/home/nicktrevean/roadmap-app/planner-interface/tests/test_workflow_validation_comprehensive.js"
    }, f, indent=2)
    
print(f"\n📝 Test metadata saved to: {metadata_file}")