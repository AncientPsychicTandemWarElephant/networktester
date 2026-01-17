#!/bin/bash
# Deploy NETWORKTESTER to Raspberry Pi via SSH
# Usage: ./deploy.sh [controller|agent] [host]

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

# Default configuration
DEFAULT_CONTROLLER_HOST="10.0.0.40"  # RPI4
DEFAULT_AGENT_HOST="10.0.0.41"       # NickPiHeadless (new agent)
SSH_USER="ntrevean"
REMOTE_DIR="/home/ntrevean/networktester"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

print_usage() {
    echo "Usage: $0 <component> [host]"
    echo ""
    echo "Components:"
    echo "  controller  - Deploy controller package"
    echo "  agent       - Deploy agent package"
    echo "  all         - Deploy both packages"
    echo ""
    echo "Examples:"
    echo "  $0 controller              # Deploy to default controller host"
    echo "  $0 controller 10.0.0.48    # Deploy to specific host"
    echo "  $0 agent 10.0.0.49         # Deploy agent to specific host"
}

deploy_package() {
    local package=$1
    local host=$2

    echo -e "${GREEN}Deploying $package to $host...${NC}"

    # Create remote directory
    echo "Creating remote directory..."
    ssh "$SSH_USER@$host" "mkdir -p $REMOTE_DIR/packages/$package"

    # Sync shared package
    echo "Syncing shared package..."
    rsync -avz --delete \
        "$PROJECT_DIR/packages/shared/" \
        "$SSH_USER@$host:$REMOTE_DIR/packages/shared/"

    # Sync target package
    echo "Syncing $package package..."
    rsync -avz --delete \
        "$PROJECT_DIR/packages/$package/" \
        "$SSH_USER@$host:$REMOTE_DIR/packages/$package/"

    # Sync requirements
    echo "Syncing requirements..."
    rsync -avz "$PROJECT_DIR/requirements.txt" "$SSH_USER@$host:$REMOTE_DIR/"

    # Setup virtual environment and install dependencies
    echo "Setting up virtual environment and installing dependencies..."
    ssh "$SSH_USER@$host" "cd $REMOTE_DIR && \
        (python3 -m venv venv 2>/dev/null || echo 'venv exists') && \
        . venv/bin/activate && \
        pip install --upgrade pip -q && \
        pip install -r requirements.txt -q"

    echo -e "${GREEN}$package deployed successfully to $host${NC}"
}

# Parse arguments
if [ $# -lt 1 ]; then
    print_usage
    exit 1
fi

COMPONENT=$1
HOST=$2

case $COMPONENT in
    controller)
        HOST=${HOST:-$DEFAULT_CONTROLLER_HOST}
        deploy_package "controller" "$HOST"
        ;;
    agent)
        if [ -z "$HOST" ] && [ -z "$DEFAULT_AGENT_HOST" ]; then
            echo -e "${RED}Error: Agent host not specified and no default configured${NC}"
            echo "Usage: $0 agent <host>"
            exit 1
        fi
        HOST=${HOST:-$DEFAULT_AGENT_HOST}
        deploy_package "agent" "$HOST"
        ;;
    all)
        if [ -z "$HOST" ]; then
            echo -e "${YELLOW}Deploying to default hosts...${NC}"
            deploy_package "controller" "$DEFAULT_CONTROLLER_HOST"
            if [ -n "$DEFAULT_AGENT_HOST" ]; then
                deploy_package "agent" "$DEFAULT_AGENT_HOST"
            else
                echo -e "${YELLOW}Skipping agent - no default host configured${NC}"
            fi
        else
            deploy_package "controller" "$HOST"
            deploy_package "agent" "$HOST"
        fi
        ;;
    *)
        echo -e "${RED}Unknown component: $COMPONENT${NC}"
        print_usage
        exit 1
        ;;
esac

echo -e "${GREEN}Deployment complete!${NC}"
