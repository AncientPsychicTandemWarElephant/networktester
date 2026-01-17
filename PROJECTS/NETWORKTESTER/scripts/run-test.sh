#!/bin/bash
# Run network test remotely on controller RPI
# Usage: ./run-test.sh [test-type] [agent-host]

CONTROLLER_HOST="10.0.0.48"
SSH_USER="ntrevean"
REMOTE_DIR="/home/ntrevean/networktester"

TEST_TYPE=${1:-bandwidth}
AGENT_HOST=${2:-}

if [ -z "$AGENT_HOST" ]; then
    echo "Usage: $0 <test-type> <agent-host>"
    echo ""
    echo "Test types: bandwidth, latency, packet_loss, jitter, stress, all"
    exit 1
fi

echo "Running $TEST_TYPE test from $CONTROLLER_HOST to $AGENT_HOST..."

ssh "$SSH_USER@$CONTROLLER_HOST" \
    "cd $REMOTE_DIR && . venv/bin/activate && python3 -m packages.controller.src.main test --agent $AGENT_HOST --type $TEST_TYPE"
