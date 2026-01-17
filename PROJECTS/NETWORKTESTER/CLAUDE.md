# NETWORKTESTER - AI Assistant Documentation

## Project Overview
- **Purpose**: Network load testing tool for Raspberry Pi 3 devices
- **Target User**: Single user, deployed via SSH to RPIs
- **Stack**: Python 3 (primary), with shell scripts for deployment
- **Deployment**: SSH to Raspberry Pi 3 devices
- **GitHub**: TBD

## Deployment Targets
```
Controller (RPI4):  ssh ntrevean@10.0.0.40 or 10.0.0.41  (8GB RAM, screen) - NickPi
Agent (RPI5):       10.42.0.51 via test network (headless, USB-ETH adapters) - NickPiHeadless
Password:           hippo101

Note: Controller IP may be .40 or .41 depending on which Pi is booted. Try both if one doesn't respond.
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
# NOTE: Replace PI_IP with 10.0.0.40 or 10.0.0.41 depending on which Pi is active
# Build locally
cd packages/kiosk-ui
npm run build

# Deploy to Pi (from local machine)
# IMPORTANT: Must deploy to /home/ntrevean/networktester/packages/kiosk-ui/dist/
# NOT to /home/ntrevean/kiosk-ui/ - that's an old unused location!
rsync -avz --delete packages/kiosk-ui/dist/ ntrevean@10.0.0.41:/home/ntrevean/networktester/packages/kiosk-ui/dist/

# Restart serve.py on Pi (if needed)
ssh ntrevean@10.0.0.41 "pkill -f 'python3 serve.py'; cd ~/networktester/packages/kiosk-ui && nohup python3 serve.py > /tmp/serve.log 2>&1 &"

# Refresh browser on Pi (clear cache AND config to avoid display issues)
# IMPORTANT: UI is served on port 3000, NOT port 8080 (8080 is the Agent API)
# IMPORTANT: Must clear ~/.config/chromium too, not just cache - see "LCD Panel / Chromium Display Issues"
ssh ntrevean@10.0.0.41 "pkill -9 chromium; rm -rf ~/.config/chromium ~/.cache/chromium; sleep 1; DISPLAY=:0 chromium --kiosk --start-fullscreen --window-size=1920,1080 --window-position=0,0 http://localhost:3000 &"

# One-liner for build + deploy + refresh:
cd packages/kiosk-ui && npm run build && rsync -avz --delete dist/ ntrevean@10.0.0.41:/home/ntrevean/networktester/packages/kiosk-ui/dist/ && ssh ntrevean@10.0.0.41 "pkill -9 chromium; rm -rf ~/.config/chromium ~/.cache/chromium; sleep 1; DISPLAY=:0 chromium --kiosk --start-fullscreen --window-size=1920,1080 --window-position=0,0 http://localhost:3000 &"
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
ssh ntrevean@10.0.0.41 "sudo reboot"
```

Note: The kiosk-backend requires a symlink for Python imports:
```bash
cd ~/networktester/packages && ln -sf kiosk-backend kiosk_backend
```

### LCD Panel / Chromium Display Issues

**Problem**: After deploying and restarting chromium, the display may show at 50% width or have other rendering issues.

**Cause**: The startup script runs chromium in a `while true` restart loop. When you kill chromium mid-session:
1. The loop immediately restarts chromium
2. Without the full startup sequence (`xrandr` display setup, clearing config)
3. Chromium may restore cached window geometry from `~/.config/chromium`

**Solution**: When restarting the browser after deployment, either:

1. **Reboot the Pi** (recommended - cleanest):
   ```bash
   ssh ntrevean@10.0.0.41 "sudo reboot"
   ```

2. **Clear BOTH cache AND config**:
   ```bash
   ssh ntrevean@10.0.0.41 "pkill -9 chromium; rm -rf ~/.config/chromium ~/.cache/chromium; sleep 1; DISPLAY=:0 chromium --kiosk --start-fullscreen --window-size=1920,1080 --window-position=0,0 http://localhost:3000 &"
   ```

**Important**: Just clearing `~/.cache/chromium` is NOT enough - you must also clear `~/.config/chromium` to reset window geometry.

### USB-ETH Interface Mapping
Channel mapping for USB-ETH adapters (as of 2026-01-14):
```bash
# Channel mapping stored in: ~/networktester/config/interface_mapping.json
#
#   DIAG = eth0 (2c:cf:67:36:1a:8a) @ 10.42.0.40 - Onboard Pi ethernet (diagnostics only)
#   CH 1 = eth4 (c8:a3:62:e3:1b:31) @ 10.42.0.50 - Tether to Agent
#   CH 2 = eth1 (00:e0:4c:68:02:ec) @ 10.42.0.52 - USB-ETH adapter
#   CH 3 = eth2 (c8:a3:62:e2:2f:ef) @ 10.42.0.53 - USB-ETH adapter
#   CH 4 = eth3 (9c:69:d3:1f:f4:01) @ 10.42.0.54 - USB-ETH adapter
#
# Note: DIAG (eth0) is the onboard Pi ethernet, not used for testing
# Note: CH1-CH4 are USB-ETH adapters (TP-Link via USB-A hub)
# Note: All interfaces in default namespace (namespace isolation disabled)
# Note: Use "RESCAN" button in Settings to re-apply IPs after USB replug
# Note: Use "RE-LEARN" button only if hardware MAC addresses change

# Quick connectivity test
ping 10.42.0.51  # Ping Agent from Controller

# iperf3 test to Agent
iperf3 -c 10.42.0.51 -t 5

# Check interface status
ip -br link
curl http://localhost:3001/api/v1/system/interfaces
```

---

## Lidar Traffic Simulation

### Supported Lidar Profiles

| Profile | Sensor | Data Rate | Packets/Rotation | Rotation Hz |
|---------|--------|-----------|------------------|-------------|
| lidar-vlp16 | Velodyne VLP-16 | 6.4 Mbps | 40 | 20 Hz |
| lidar-vlp32 | Velodyne VLP-32 | 12.8 Mbps | 80 | 20 Hz |
| lidar-os1-64 | Ouster OS1-64 | 38 Mbps | 200 | 20 Hz |
| **lidar-mid360** | **Livox MID-360** | **25 Mbps** | **200** | **10 Hz** |

### Livox MID-360 (Primary Lidar)
The Livox MID-360 is the primary Lidar used in production. Key specs:
- **Data Rate**: 25 Mbps (~200,000 points/sec)
- **Frame Rate**: 10 Hz (100ms per frame)
- **Packet Size**: 1400 bytes (UDP)
- **Packets per Frame**: 200
- **Scan Pattern**: Non-repetitive (solid-state, not traditional spinning)
- **FOV**: 360° horizontal

### Port Assignments
| Port Range | Protocol | Usage |
|------------|----------|-------|
| 5201-5210 | TCP | iperf3 servers |
| 5220-5229 | TCP | RS485 command/response |
| 5230-5239 | UDP | Lidar traffic validation |

### CRITICAL: UDP Buffer Requirements

High-throughput Lidar profiles (OS1-64, MID-360) require increased kernel UDP receive buffers.

**Problem**: Default Linux UDP buffer (208KB) causes packet loss at 25+ Mbps.

**Required Settings on Controller Pi (10.0.0.40 or .41)**:
```bash
# Check current settings
cat /proc/sys/net/core/rmem_max
cat /proc/sys/net/core/rmem_default

# Set increased buffers (required for MID-360)
sudo sysctl -w net.core.rmem_max=8388608
sudo sysctl -w net.core.rmem_default=4194304

# Make persistent (already configured in /etc/sysctl.d/99-lidar-buffers.conf)
echo 'net.core.rmem_max=8388608
net.core.rmem_default=4194304' | sudo tee /etc/sysctl.d/99-lidar-buffers.conf
sudo sysctl -p /etc/sysctl.d/99-lidar-buffers.conf
```

**Impact of small buffers**:
| Buffer Size | MID-360 Result |
|-------------|----------------|
| 208KB (default) | ❌ 0.5-1% packet loss, 4-5% scan loss, intermittent failures |
| 8MB (required) | ✅ 0% packet loss, 0% scan loss, all tests pass |

### Lidar Test Validation
```bash
# Run full Lidar test suite (12 tests)
cd /home/ntrevean/networktester
bash scripts/test-lidar-validation.sh

# Quick MID-360 test via API
curl -X POST 'http://127.0.0.1:3001/api/v1/load-test/start' \
  -H 'Content-Type: application/json' \
  -d '{"ports":["port1"],"duration_seconds":10,"test_method":"event-chunked","events":[{"time":0,"name":"MID360","channelConfigs":[{"channel":"CH 1","trafficType":"lidar-mid360"}]}]}'
```

### Lidar Status Thresholds
| Status | Packet Loss | Scan Loss | Out-of-Order |
|--------|-------------|-----------|--------------|
| healthy | ≤ max_loss% | ≤ 1% | ≤ 0.1% |
| degraded | ≤ 1.5× max_loss% | ≤ 5% | ≤ 0.5% |
| failed | > 1.5× max_loss% | > 5% | > 0.5% |

Where `max_loss%` varies by profile (VLP-16: 0.5%, MID-360: 1.5%, OS1-64: 2.0%)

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
| Network Tester Controller CH1 (eth3, tether) | 10.42.0.50 | - |
| Network Tester Agent | 10.42.0.51 | 5201: iperf3 |
| Controller USB-ETH CH2 (eth2, ns-eth2) | 10.42.0.52 | loopback test |
| Controller USB-ETH CH3 (eth1, ns-eth1) | 10.42.0.53 | loopback test |
| Controller USB-ETH CH4 (eth4, ns-eth4) | 10.42.0.54 | loopback test |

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

### v1.8.1 (2026-01-16)
- Fixed profile storage key mismatch between `useProfiles.ts` and `ProfileService.ts`
- Added legacy profile migration (from `network-tester-profiles` to `networktester-profiles`)
- Controller IP can be either 10.0.0.40 or 10.0.0.41 depending on which Pi is booted
- Added "LCD Panel / Chromium Display Issues" documentation
- Updated deploy commands to clear both `~/.config/chromium` and `~/.cache/chromium`

### v1.8.0 (2026-01-14)
- SOW-066: Added RESCAN button to Adapter Status (re-applies IPs after USB replug)
- SOW-066: Fixed event line positioning on ThroughputPlot (wall-clock time sync)
- SOW-066: Moved warning banner from top to footer on MainMenu
- Added DIAG channel for onboard Pi ethernet (eth0 @ 10.42.0.40)
- Updated interface mapping with MAC addresses for all channels
- Config file location: ~/networktester/config/interface_mapping.json

### v1.7.0 (2026-01-12)
- Added Livox MID-360 Lidar profile (25 Mbps, 10 Hz, solid-state)
- Fixed intermittent MID-360 test failures by increasing UDP receive buffer
- Added `/etc/sysctl.d/99-lidar-buffers.conf` for persistent buffer settings
- All 12 Lidar tests now pass with 0% packet loss
- Added comprehensive Lidar documentation to CLAUDE.md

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
