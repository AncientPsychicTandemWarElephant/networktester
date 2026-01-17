#!/usr/bin/env python3
import json
import os
import time
import random
from datetime import datetime
from pathlib import Path
import sys

# Define directories
REQUESTS_DIR = Path("./cc-bridge/requests")
RESPONSES_DIR = Path("./cc-bridge/responses")

# Ensure directories exist
REQUESTS_DIR.mkdir(parents=True, exist_ok=True)
RESPONSES_DIR.mkdir(parents=True, exist_ok=True)

def generate_mock_agents():
    return [
        {
            "id": "agent_001",
            "name": "Frontend Developer",
            "status": "active",
            "currentTask": "Building user dashboard",
            "progress": 75,
            "lastUpdate": datetime.utcnow().isoformat() + "Z"
        },
        {
            "id": "agent_002",
            "name": "Backend Engineer",
            "status": "active",
            "currentTask": "Implementing API endpoints",
            "progress": 60,
            "lastUpdate": datetime.utcnow().isoformat() + "Z"
        },
        {
            "id": "agent_003",
            "name": "Database Architect",
            "status": "paused",
            "currentTask": "Optimizing queries",
            "progress": 40,
            "lastUpdate": datetime.utcnow().isoformat() + "Z"
        },
        {
            "id": "agent_004",
            "name": "DevOps Specialist",
            "status": "active",
            "currentTask": "Setting up CI/CD pipeline",
            "progress": 90,
            "lastUpdate": datetime.utcnow().isoformat() + "Z"
        }
    ]

def generate_mock_projects():
    return [
        {
            "id": "proj_001",
            "name": "E-commerce Platform",
            "status": "in_progress",
            "completion": 65,
            "agents": ["agent_001", "agent_002"],
            "deadline": "2024-03-15"
        },
        {
            "id": "proj_002",
            "name": "Analytics Dashboard",
            "status": "planning",
            "completion": 20,
            "agents": ["agent_003", "agent_004"],
            "deadline": "2024-04-01"
        },
        {
            "id": "proj_003",
            "name": "Mobile App API",
            "status": "in_progress",
            "completion": 80,
            "agents": ["agent_002"],
            "deadline": "2024-02-28"
        }
    ]

def generate_mock_approvals():
    return [
        {
            "id": "approval_001",
            "type": "code_change",
            "description": "Implement new authentication system",
            "requestedBy": "agent_002",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "impact": "high",
            "details": "Changes to user authentication flow affecting login and session management"
        },
        {
            "id": "approval_002",
            "type": "deployment",
            "description": "Deploy v2.1.0 to production",
            "requestedBy": "agent_004",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "impact": "medium",
            "details": "Includes bug fixes and performance improvements"
        }
    ]

def process_request(request):
    """Process a request and return appropriate response data"""
    action = request.get("action")
    data = request.get("data", {})
    
    if action == "list-agents":
        return {"agents": generate_mock_agents()}
    
    elif action == "list-projects":
        return {"projects": generate_mock_projects()}
    
    elif action == "list-approvals":
        return {"approvals": generate_mock_approvals()}
    
    elif action == "pause-agent":
        agent_id = data.get("agentId")
        return {
            "message": f"Agent {agent_id} has been paused",
            "agentId": agent_id,
            "newStatus": "paused"
        }
    
    elif action == "resume-agent":
        agent_id = data.get("agentId")
        return {
            "message": f"Agent {agent_id} has been resumed",
            "agentId": agent_id,
            "newStatus": "active"
        }
    
    elif action == "approve":
        approval_id = data.get("approvalId")
        return {
            "message": f"Approval {approval_id} has been approved",
            "approvalId": approval_id,
            "status": "approved"
        }
    
    elif action == "reject":
        approval_id = data.get("approvalId")
        reason = data.get("reason", "No reason provided")
        return {
            "message": f"Approval {approval_id} has been rejected",
            "approvalId": approval_id,
            "status": "rejected",
            "reason": reason
        }
    
    else:
        raise ValueError(f"Unknown action: {action}")

def handle_request_file(filepath):
    """Read request file, process it, and write response"""
    try:
        # Read request
        with open(filepath, 'r') as f:
            request = json.load(f)
        
        print(f"Processing request: {request['id']} - Action: {request['action']}")
        
        # Process request
        response_data = process_request(request)
        
        # Create response
        response = {
            "requestId": request["id"],
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "status": "success",
            "data": response_data
        }
        
    except Exception as e:
        print(f"Error processing request: {str(e)}")
        response = {
            "requestId": request.get("id", "unknown"),
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "status": "error",
            "data": {},
            "error": str(e)
        }
    
    # Write response
    response_file = RESPONSES_DIR / filepath.name
    with open(response_file, 'w') as f:
        json.dump(response, f, indent=2)
    
    print(f"Response written to: {response_file}")
    
    # Delete processed request file
    os.remove(filepath)

def monitor_requests():
    """Continuously monitor requests directory for new files"""
    print("CLAUDEMASTER Backend Orchestrator Started")
    print(f"Monitoring: {REQUESTS_DIR}")
    print(f"Responses will be written to: {RESPONSES_DIR}")
    print("Ready to process requests...")
    
    processed_files = set()
    
    while True:
        try:
            # Get all JSON files in requests directory
            request_files = list(REQUESTS_DIR.glob("*.json"))
            
            for filepath in request_files:
                # Skip if already processed (safety check)
                if filepath.name in processed_files:
                    continue
                
                # Process new file
                handle_request_file(filepath)
                processed_files.add(filepath.name)
                
                # Clean up old entries from processed_files set
                if len(processed_files) > 100:
                    processed_files = set(list(processed_files)[-50:])
            
            # Small sleep to prevent CPU spinning
            time.sleep(0.1)
            
        except KeyboardInterrupt:
            print("\nShutting down monitor...")
            break
        except Exception as e:
            print(f"Monitor error: {str(e)}")
            time.sleep(1)

if __name__ == "__main__":
    monitor_requests()