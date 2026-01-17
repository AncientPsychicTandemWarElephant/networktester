import json
import requests
from datetime import datetime

# Test configuration
test_data = {
    "test_name": "Agent Lifecycle & Status Monitoring Test",
    "test_type": "comprehensive",
    "description": "Extensive testing of agent joining/leaving, status updates, work progress display, and cross-UI synchronization. Tests 15 scenarios including connection, disconnection, task assignment, progress updates, heartbeat monitoring, and activity logging.",
    "priority": "critical",
    "assigned_to": "qa-agent_002",
    "created_by": "qa-agent_002",
    "config": {
        "test_file": "tests/agent_lifecycle_comprehensive_test.js",
        "test_command": "node tests/agent_lifecycle_comprehensive_test.js",
        "timeout": 180000,
        "test_cases": [
            {
                "id": "ALC001",
                "name": "Agent Connection & Initial Display",
                "description": "Verify new agent appears in UI when connecting"
            },
            {
                "id": "ALC002", 
                "name": "Agent Status Transition - Connected",
                "description": "Verify agent status changes from unknown to connected"
            },
            {
                "id": "ALC003",
                "name": "Agent Disconnection Detection",
                "description": "Verify UI updates when agent disconnects"
            },
            {
                "id": "ALC004",
                "name": "Agent Work Status Display",
                "description": "Verify agent shows 'working' status when processing tasks"
            },
            {
                "id": "ALC005",
                "name": "Task Assignment Visibility",
                "description": "Verify assigned tasks appear in agent card and task board"
            },
            {
                "id": "ALC006",
                "name": "Progress Bar Updates",
                "description": "Verify progress bars update as agent works"
            },
            {
                "id": "ALC007",
                "name": "Test Execution Status",
                "description": "Verify test execution status shows in agent card and test pipeline"
            },
            {
                "id": "ALC008",
                "name": "Multiple Agent Coordination",
                "description": "Verify multiple agents can connect without conflicts"
            },
            {
                "id": "ALC009",
                "name": "Agent Heartbeat Monitoring",
                "description": "Verify heartbeat timeout detection and status update"
            },
            {
                "id": "ALC010",
                "name": "Agent Reconnection Handling",
                "description": "Verify agent can reconnect and resume status"
            },
            {
                "id": "ALC011",
                "name": "Activity Log Integration",
                "description": "Verify all agent events appear in activity log"
            },
            {
                "id": "ALC012",
                "name": "Real-time Status Synchronization",
                "description": "Verify status updates propagate to all UI components"
            },
            {
                "id": "ALC013",
                "name": "Agent Role Badge Updates",
                "description": "Verify role badges update when agent role changes"
            },
            {
                "id": "ALC014",
                "name": "Agent Avatar State Changes",
                "description": "Verify avatar changes based on agent state (idle/working/error)"
            },
            {
                "id": "ALC015",
                "name": "Cross-Component Status Consistency",
                "description": "Verify agent status is consistent across all UI areas"
            }
        ],
        "requirements": [
            "WebSocket support for creating test agents",
            "Puppeteer for UI verification",
            "Tests real agent connections and disconnections",
            "Monitors status across multiple UI components"
        ]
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
        print(f"✅ Test added successfully!")
        print(f"Test ID: {result.get('test_id', 'Unknown')}")
        print(f"Status: {result.get('status', 'Unknown')}")
        print("\nTest Details:")
        print(f"- Name: {test_data['test_name']}")
        print(f"- Type: {test_data['test_type']}")
        print(f"- Priority: {test_data['priority']}")
        print(f"- Test Cases: {len(test_data['config']['test_cases'])}")
        print(f"- Assigned to: {test_data['assigned_to']}")
    else:
        print(f"❌ Failed to add test: HTTP {response.status_code}")
        print(f"Response: {response.text}")
        
except Exception as e:
    print(f"❌ Error adding test to pipeline: {e}")

# Also save test metadata locally
metadata_file = '/home/nicktrevean/roadmap-app/planner-interface/tests/agent_lifecycle_test_metadata.json'
with open(metadata_file, 'w') as f:
    json.dump({
        **test_data,
        "created_at": datetime.now().isoformat(),
        "test_file_location": "/home/nicktrevean/roadmap-app/planner-interface/tests/agent_lifecycle_comprehensive_test.js"
    }, f, indent=2)
    
print(f"\n📝 Test metadata saved to: {metadata_file}")