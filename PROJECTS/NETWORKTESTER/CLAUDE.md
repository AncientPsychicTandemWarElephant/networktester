# NETWORKTESTER - AI Assistant Documentation

## Project Overview
- **Purpose**: Network load testing tool for Raspberry Pi 3 devices
- **Target User**: Single user, deployed via SSH to RPIs
- **Stack**: Python 3 (primary), with shell scripts for deployment
- **Deployment**: SSH to Raspberry Pi 3 devices
- **GitHub**: TBD

## Deployment Targets
```
Controller (RPI4):  ssh ntrevean@10.0.0.40  (8GB RAM, screen) - NickPi
Agent (RPI5):       ssh ntrevean@10.0.0.41  (headless, USB-ETH adapters) - NickPiHeadless
Password:           hippo101
```

## Architecture

### System Design
Two Raspberry Pi 3 devices connected via a test network:
- **Controller Node**: Orchestrates tests, collects results
- **Agent Node**: Responds to test commands, generates traffic

```
┌─────────────────┐     Test Network      ┌─────────────────┐
│   Controller    │◄────────────────────►│     Agent       │
│   (RPI #1)      │                       │   (RPI #2)      │
│   10.0.0.48     │                       │   10.0.0.XX     │
└─────────────────┘                       └─────────────────┘
```

### Test Types (Planned)
- **Bandwidth Test**: Max throughput measurement (iperf3-style)
- **Latency Test**: RTT measurement under various conditions
- **Packet Loss Test**: Reliability under load
- **Jitter Test**: Latency variance analysis
- **Stress Test**: Combined load testing

---

## File Structure

```
NETWORKTESTER/
├── packages/
│   ├── agent/              # Agent node software (runs on RPI #2)
│   │   ├── src/
│   │   ├── requirements.txt
│   │   └── README.md
│   │
│   ├── kiosk-ui/           # React touchscreen UI (runs on Controller)
│   │   ├── src/
│   │   │   ├── pages/      # MainMenu, ProductionTest, LoadTest, etc.
│   │   │   ├── components/ # Reusable UI components
│   │   │   └── hooks/      # React hooks (useAgentStatus, useConfig, etc.)
│   │   ├── dist/           # Built production files (served by serve.py)
│   │   ├── serve.py        # Python SPA server (serves from dist/ on port 3000)
│   │   └── package.json
│   │
│   ├── kiosk-backend/      # FastAPI backend (port 3001)
│   │   └── src/
│   │
│   └── shared/             # Shared utilities and protocols
│       ├── src/
│       └── README.md
│
├── scripts/
│   ├── deploy.sh           # Deploy to RPI via SSH
│   ├── setup-rpi.sh        # Initial RPI setup
│   └── run-test.sh         # Remote test execution
│
├── docs/
│   └── ARCHITECTURE.md
│
├── CLAUDE.md               # This file
├── requirements.txt        # Root dependencies
└── .gitignore
```

---

## Quick Reference

### Deploy to RPI
```bash
./scripts/deploy.sh controller   # Deploy controller to 10.0.0.48
./scripts/deploy.sh agent        # Deploy agent to secondary RPI
```

### SSH Access
```bash
ssh ntrevean@10.0.0.48           # Primary RPI (controller)
# Password: hippo101
```

### Run Tests
```bash
# From controller RPI:
python3 -m controller.main --test bandwidth
python3 -m controller.main --test latency
python3 -m controller.main --test all
```

### Deploy Kiosk UI
```bash
# Build locally
cd packages/kiosk-ui
npm run build

# Deploy to Pi (from local machine)
# IMPORTANT: Must deploy to /home/ntrevean/networktester/packages/kiosk-ui/dist/
# NOT to /home/ntrevean/kiosk-ui/ - that's an old unused location!
rsync -avz --delete packages/kiosk-ui/dist/ ntrevean@10.0.0.40:/home/ntrevean/networktester/packages/kiosk-ui/dist/

# Restart serve.py on Pi (if needed)
ssh ntrevean@10.0.0.40 "pkill -f 'python3 serve.py'; cd ~/networktester/packages/kiosk-ui && nohup python3 serve.py > /tmp/serve.log 2>&1 &"

# Refresh browser on Pi (clear cache)
# IMPORTANT: UI is served on port 3000, NOT port 8080 (8080 is the Agent API)
ssh ntrevean@10.0.0.40 "pkill -9 chromium; rm -rf ~/.cache/chromium; DISPLAY=:0 nohup chromium --kiosk http://localhost:3000 >/dev/null 2>&1 &"

# One-liner for build + deploy + refresh:
cd packages/kiosk-ui && npm run build && rsync -avz --delete dist/ ntrevean@10.0.0.40:/home/ntrevean/networktester/packages/kiosk-ui/dist/ && ssh ntrevean@10.0.0.40 "pkill -9 chromium; rm -rf ~/.cache/chromium; DISPLAY=:0 nohup chromium --kiosk http://localhost:3000 >/dev/null 2>&1 &"
```

### Port Reference
| Port | Service | Notes |
|------|---------|-------|
| 3000 | Kiosk UI (serve.py) | Frontend - browser points here |
| 3001 | Kiosk Backend (FastAPI) | Backend API for orchestrating tests |
| 8080 | Agent API (uvicorn) | Agent service on controller Pi |

### Kiosk UI Version
- Version is displayed in bottom-left corner of main menu
- Bump version in `packages/kiosk-ui/src/components/common/Footer.tsx` (APP_VERSION)
- Also update `packages/kiosk-ui/package.json` version to match

### Pi Kiosk Auto-Start
The Pi auto-starts the kiosk UI on boot via:
1. Getty autologin on tty1 (`/etc/systemd/system/getty@tty1.service.d/autologin.conf`)
2. `.bash_profile` detects tty1 and runs `startx ~/start-networktester.sh`
3. `start-networktester.sh` starts:
   - kiosk-backend (FastAPI on port 3001)
   - serve.py (frontend on port 8080)
   - chromium in kiosk mode

To manually restart after deploy:
```bash
ssh ntrevean@10.0.0.40 "sudo reboot"
```

Note: The kiosk-backend requires a symlink for Python imports:
```bash
cd ~/networktester/packages && ln -sf kiosk-backend kiosk_backend
```

### USB-ETH Loopback Testing
eth1, eth2, eth3 are in isolated network namespaces for real cable throughput testing:
```bash
# Namespaces and IPs:
#   ns-eth1: 10.42.0.54
#   ns-eth2: 10.42.0.52
#   ns-eth3: 10.42.0.53

# Ping test (eth2 -> eth3)
sudo ip netns exec ns-eth2 ping 10.42.0.53

# iperf3 test (run server in one namespace, client in other)
sudo ip netns exec ns-eth3 iperf3 -s &
sudo ip netns exec ns-eth2 iperf3 -c 10.42.0.53

# Check namespace status
ip netns list
sudo ip netns exec ns-eth1 ip addr
sudo ip netns exec ns-eth2 ip addr
sudo ip netns exec ns-eth3 ip addr
```
Namespaces are configured automatically on boot via `netns-setup.service`.

---

## Development Notes

### RPI Requirements
- Raspberry Pi 3 (or newer)
- Python 3.7+
- Network connectivity between test nodes

### Key Considerations
- Low overhead on RPI hardware
- Accurate timing measurements
- Results logging and export
- Simple CLI interface

---

## Standard Robotics IP Addresses

These are the standard IP addresses and ports used across the robotics fleet. The network tester should be configured to test connectivity to these devices.

### Controller Range: 10.42.0.1 - 10.42.0.10

| Device | IP | Ports |
|--------|-----|-------|
| Controller PC | 10.42.0.1 | - |
| Robot TCP-RS485 | 10.42.0.10 | 1002: Serial Bus 1 (default), 1003: Serial Bus 2 |

### Camera Primary Range: 10.42.0.11 - 10.42.0.19

| Device | IP | Ports |
|--------|-----|-------|
| Front Camera | 10.42.0.11 | 554 (HD) or 8554 (4K): RTSP, 1000: VISCA Protocol, 1002: TCP-RS485 |
| Payload Camera | 10.42.0.12 | - |
| Rear Camera | 10.42.0.13 | 554: RTSP |
| Multi Monic Systems | Range starting at 10.42.0.11 | 554: RTSP |

### Auxiliary Device Range: 10.42.0.20 - 10.42.0.49

| Device | IP | Ports |
|--------|-----|-------|
| Auxiliary TCP-Serial (e.g. Raise-lower-mechanism) | 10.42.0.20 | 1002: Serial connection to device |

### Test Equipment Range: 10.42.0.50 - 10.42.0.59

| Device | IP | Ports |
|--------|-----|-------|
| Network Tester Controller (eth0) | 10.42.0.50 | - |
| Network Tester Agent | 10.42.0.51 | 5201: iperf3 |
| Controller USB-ETH #1 (eth1, ns-eth1) | 10.42.0.54 | loopback test |
| Controller USB-ETH #2 (eth2, ns-eth2) | 10.42.0.52 | loopback test |
| Controller USB-ETH #3 (eth3, ns-eth3) | 10.42.0.53 | loopback test |

### Magneto Range: 10.42.0.100

| Device | IP | Ports |
|--------|-----|-------|
| Magneto (LattePanda) | 10.42.0.100 | - |
| Magneto's Femto | 10.42.0.101 | - |

### Camera Companion Range: 10.42.0.111 - 10.42.0.119 (camera primary IP + 100)

| Device | IP | Ports |
|--------|-----|-------|
| Scope 4K Femto | 10.42.0.111 | 1002: TCP-RS485 (pan/tilt/lights), 1003: VISCA Protocol |
| Monic PWM PCB | 10.42.0.113 | 1002: TCP-RS485 (lights controller) |

### Specialized Sensor Range: 10.42.0.201 - TBD

| Device | IP | Ports |
|--------|-----|-------|
| Argus Lidar | 10.42.0.201 | Velodyne: 2368 (Pointcloud), Livox: 56300 (Pointcloud), 56400 (IMU) |
| Argus TCP2Serial/IMU | 10.42.0.202 | 1002: TCP-RS485 (IMU), 1003: TCP-RS485 (Snowtocol PPS board) |
| Sonobotics UT Module | 10.42.0.205 | - |
| Thornetix UT Module | 10.42.0.206 | 3134: TCP Server |

---

## Notes for Future AI Assistants

1. **Python-based** - Optimized for Raspberry Pi
2. **Two-node architecture** - Controller + Agent
3. **SSH deployment** - Use scripts/deploy.sh
4. **Single user tool** - No auth required
5. **Test network isolation** - Dedicated test link between RPIs

---

## Changelog

### v1.6.0 (2026-01-08)
- Load Test redesigned to mirror Production Test layout:
  - Config state: 2-column layout (config options left, port selection right)
  - Running state: 2-column layout (diagram + throughput left, port table right)
- New components: LoadTestDiagramPanel, LoadTestPortTable, MetricsPanel
- ConfigPanel converted from radio buttons to dropdowns for space efficiency

### v1.5.0 (2026-01-08)
- Network Scan: Summary bar shows "X devices detected" instead of status counts
- Interference Test: Made compact to fit without scrolling
- Interference Test: Added TrafficIndicator for visual traffic flow feedback
- Load Test: Converted to dropdown selects (Traffic Type, Pattern, Bandwidth)

### v1.4.0 (2025-01-08)
- Redesigned all test pages with consistent 80px footer
- Buttons right-aligned on all pages (primary action rightmost)
- Production Test: 2-column layout (diagram left, table right)
- Load Test: Clean two-state design (full-screen config/running)
- Network Scan: Simplified button labels
- Interference Test: Compact layout
- Main Menu: Added icons to 4 test buttons, settings icon in footer
- Fixed serve.py to serve from dist/ subdirectory

### v1.3.0 (2025-01-08)
- Added version display in bottom-left of main menu
- Added settings icon button in bottom-right
- Fixed brightness control (CSS filter on documentElement)
- Default brightness set to 100%

### v0.0.1 (Initial Setup)
- Project structure created
- Deployment target configured
- Architecture documented
