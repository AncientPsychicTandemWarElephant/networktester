#!/bin/bash
# Launch NETWORKTESTER display on RPI
# Can be run locally on the Pi or remotely via SSH

CONTROLLER_HOST="${1:-10.0.0.48}"
SSH_USER="ntrevean"
REMOTE_DIR="/home/ntrevean/networktester"

if [ "$1" = "local" ]; then
    # Running directly on the Pi
    cd "$REMOTE_DIR"
    . venv/bin/activate
    export DISPLAY=:0
    python3 -m packages.controller.src.gui.test_display
else
    # Running remotely via SSH
    echo "Launching display on $CONTROLLER_HOST..."
    ssh -X "$SSH_USER@$CONTROLLER_HOST" \
        "cd $REMOTE_DIR && . venv/bin/activate && DISPLAY=:0 python3 -m packages.controller.src.gui.test_display"
fi
