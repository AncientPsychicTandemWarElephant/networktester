#!/bin/bash
# Initial Raspberry Pi setup for NETWORKTESTER
# Run this on a fresh RPI to install dependencies

set -e

echo "NETWORKTESTER - Raspberry Pi Setup"
echo "===================================="

# Update system
echo "Updating system packages..."
sudo apt-get update
sudo apt-get upgrade -y

# Install Python and pip
echo "Installing Python dependencies..."
sudo apt-get install -y \
    python3 \
    python3-pip \
    python3-venv \
    python3-dev

# Install network tools
echo "Installing network tools..."
sudo apt-get install -y \
    iperf3 \
    netcat-openbsd \
    tcpdump \
    nmap \
    net-tools

# Install build dependencies for some Python packages
echo "Installing build dependencies..."
sudo apt-get install -y \
    build-essential \
    libffi-dev \
    libssl-dev

# Create project directory
echo "Creating project directory..."
mkdir -p ~/networktester

# Install Python packages
echo "Installing Python packages..."
pip3 install --user \
    click \
    rich \
    pyyaml \
    structlog \
    netifaces

echo ""
echo "Setup complete!"
echo "Next steps:"
echo "  1. Run deploy.sh from the development machine"
echo "  2. cd ~/networktester"
echo "  3. python3 -m packages.controller.src.main status"
