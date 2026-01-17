#!/bin/bash

# QA Agent Watchdog Script
# Monitors agent health and restarts if needed

AGENT_ID="qa-agent_002"
API_URL="http://localhost:8000/api/agents"
LOG_FILE="/home/nicktrevean/qa-agent-watchdog.log"
AGENT_SCRIPT="/home/nicktrevean/qa_agent_auto_recovery.js"
CHECK_INTERVAL=60  # seconds
IDLE_THRESHOLD=300  # 5 minutes

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" >> "$LOG_FILE"
}

check_agent_status() {
    # Check if agent appears in the API
    local response=$(curl -s "$API_URL" 2>/dev/null)
    
    if [[ $? -ne 0 ]]; then
        log "ERROR: Could not reach API"
        return 1
    fi
    
    # Check if our agent is listed and connected
    if echo "$response" | grep -q "\"$AGENT_ID\".*connected"; then
        log "Agent is connected"
        return 0
    else
        log "Agent is not connected"
        return 1
    fi
}

check_agent_activity() {
    # Check test pipeline for assigned tests
    local tests=$(curl -s "http://localhost:8000/api/test-pipeline" 2>/dev/null)
    
    # Count tests assigned to our agent
    local assigned_count=$(echo "$tests" | grep -c "\"assigned_to\":\"$AGENT_ID\"")
    local queued_count=$(echo "$tests" | grep -B2 -A2 "\"assigned_to\":\"$AGENT_ID\"" | grep -c "\"status\":\"queued\"")
    
    if [[ $assigned_count -gt 0 && $queued_count -gt 0 ]]; then
        log "Agent has $queued_count queued tests"
        return 0
    else
        return 1
    fi
}

restart_agent() {
    log "Restarting QA agent..."
    
    # Kill existing agent processes
    pkill -f "node.*qa_agent_auto_recovery.js" 2>/dev/null
    pkill -f "node.*agent-comm-module.*qa-agent" 2>/dev/null
    
    sleep 2
    
    # Start the agent
    nohup node "$AGENT_SCRIPT" > /home/nicktrevean/qa-agent-output.log 2>&1 &
    local pid=$!
    
    log "Started agent with PID: $pid"
    
    # Give it time to connect
    sleep 10
}

# Main monitoring loop
log "Starting QA Agent Watchdog"

last_activity=$(date +%s)

while true; do
    if check_agent_status; then
        # Agent is connected, check if it's processing tests
        if check_agent_activity; then
            last_activity=$(date +%s)
        else
            # Check if idle for too long
            current_time=$(date +%s)
            idle_time=$((current_time - last_activity))
            
            if [[ $idle_time -gt $IDLE_THRESHOLD ]]; then
                log "Agent idle for ${idle_time}s, checking test pipeline..."
                
                # Force check for pending tests
                curl -X POST "http://localhost:8000/api/agents/$AGENT_ID/check-tests" 2>/dev/null
            fi
        fi
    else
        # Agent is not connected
        log "Agent disconnected, attempting restart..."
        restart_agent
    fi
    
    sleep $CHECK_INTERVAL
done