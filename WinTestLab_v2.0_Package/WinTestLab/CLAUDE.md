# WinTestLab - Distributed Browser Testing System

## Overview

WinTestLab is a distributed testing system that enables CLAUDETECHMAP (running on Linux VM) to execute browser tests on Windows laptops via WebSocket communication. The Windows application runs Playwright tests and reports results back through a shared Samba folder structure.

## Architecture

```
┌─────────────────────────┐         ┌──────────────────────────┐
│   Linux VM (10.0.0.24)  │         │  Windows Laptop          │
├─────────────────────────┤         ├──────────────────────────┤
│  CLAUDETECHMAP          │◄────────│  WinTestLab              │
│  - Frontend (4004)      │  WebSocket  - PyQt6 GUI            │
│  - Backend API (8002)   │  (8765)  │  - Playwright Testing   │
│                         │         │  - WebSocket Client      │
│  /srv/sambashare/       │◄────────│  Samba Share Access      │
│    WinTestLab/          │  SMB    │    \\server\SharedFolder │
└─────────────────────────┘         └──────────────────────────┘
```

## Samba Share Structure

The Samba share at `/srv/sambashare/WinTestLab/` is used for file exchange between Windows and Linux:

### Directory Structure:
```
/srv/sambashare/WinTestLab/
├── Installer/          # Windows installers pushed from Linux for distribution
├── Logs/              # Runtime logs uploaded from Windows application
└── Test Results/      # Browser test results uploaded from Windows for Linux processing
```

### Windows Access:
- Network path: `\\10.0.0.26\SharedFolder\WinTestLab\`
- Installer artifact: `WinTestLab_Final_v2.0.zip` (single file)
- Full read/write access enabled
- Guest access allowed (no authentication required)

## Application Files

### Core Application:
- `wintestlab_v2.py` - Main PyQt6 application with ProactorEventLoop fix
- `remote_control.py` - Linux-side remote control script
- `setup_helper.py` - Environment validation and setup assistance
- `wintestlab_config.json` - Configuration file (auto-created, live-reloaded)

### Configuration:
- `requirements_simple_improved.txt` - Python dependencies
- `SIMPLE_SETUP_IMPROVED.md` - Detailed setup guide for Windows users

## WebSocket Protocol

### Connection:
- Default port: 8765
- Linux connects to Windows: `ws://10.0.0.25:8765`

### Test Request (Linux → Windows):
```json
{
  "type": "test_request",
  "test_config": {
    "url": "http://10.0.0.26:4004/tech-tree-from-working-latest.html",
    "test_type": "position_fix",
    "browser": "chromium",
    "test_id": "test_20250106_123456"
  }
}
```

### Test Result (Windows → Linux):
```json
{
  "type": "test_result",
  "test_id": "test_20250106_123456",
  "result": {
    "passed": true,
    "message": "No nodes clustered at (0,0)",
    "screenshot": "screenshots/position_fix_20250106_123456.png",
    "details": {
      "totalNodes": 150,
      "validPositions": 150,
      "clusteredNodes": 0
    }
  }
}
```

## Test Types

### 1. Position Fix Test
- Validates D3.js node positioning in CLAUDETECHMAP
- Ensures cards are not stuck at (0,0)
- Checks for proper force-directed layout

### 2. Basic Load Test
- Simple page load verification
- Title and content checks
- SVG element detection

## Key Features

1. **Single Connection Design** - Simplified for one CC terminal at a time
2. **Automatic Screenshot Capture** - All tests save screenshots
3. **Windows Event Loop Fix** - Proper asyncio handling for Windows
4. **Firewall Helper** - Built-in commands for Windows firewall configuration
5. **Network Detection** - Shows all available IP addresses
6. **Error Recovery** - Graceful handling of browser crashes

## Testing Workflow

1. **CC Terminal** sends test request via WebSocket
2. **WinTestLab** receives request and launches Playwright
3. **Browser** executes test on specified URL
4. **Results** saved to `/srv/sambashare/WinTestLab/Test Results/`
5. **Screenshot** captured for visual verification
6. **Response** sent back via WebSocket
7. **Log** written to `/srv/sambashare/WinTestLab/Logs/`

## File Paths

### Windows Application Paths:
- Screenshots: `./screenshots/`
- Config: `./wintestlab_config.json`
- Logs: `./wintestlab.log`

### Samba Share Paths (from Windows):
- Test Results: `\\10.0.0.26\SharedFolder\WinTestLab\Test Results\`
- Logs: `\\10.0.0.26\SharedFolder\WinTestLab\Logs\`
- Installer: `\\10.0.0.26\SharedFolder\WinTestLab\Installer\`

### Linux Access Paths:
- Test Results: `/srv/sambashare/WinTestLab/Test Results/`
- Logs: `/srv/sambashare/WinTestLab/Logs/`
- Installer: `/srv/sambashare/WinTestLab/Installer/WinTestLab_Final_v1.1.5.zip`

## Important Commands

### Check CLAUDETECHMAP Services:
```bash
# Frontend
curl -I http://10.0.0.26:4004/tech-tree-from-working-latest.html

# Backend API  
curl http://10.0.0.26:8002/api/v1/simple-tech-tree/default/network
```

### Windows Firewall Setup:
```cmd
# Run as Administrator
netsh advfirewall firewall add rule name="WinTestLab" dir=in action=allow protocol=TCP localport=8765
```

### Test from Linux:
```bash
# Using Node.js client
node test_from_claudetechmap.js <WINDOWS_IP>

# Using Python client  
python simple_client_test.py <WINDOWS_IP>
```

## Remote Control Features (v2.0)

The Linux-side `remote_control.py` script allows:
- Live configuration updates without restarting Windows app
- Real-time log monitoring from Samba share
- Test execution control
- Fix issues without redeploying packages

### Usage:
```bash
cd /home/nicktrevean/WinTestLab_v2.0_Package/WinTestLab
python3 remote_control.py
```

## Known Issues (Fixed in v2.0)

1. ~~**AsyncIO NotImplementedError** - Fixed with ProactorEventLoop~~
2. ~~**WebSocket handler error** - Fixed signature (removed 'path' parameter)~~
3. ~~**Viewport too small** - Fixed to 1920x1080~~
4. ~~**Manual log copying** - Auto-syncs to Samba share~~

## Remaining Checks

1. **Port 8765 conflicts** - Check with `netstat -ano | findstr :8765`
2. **Browser installation** - Run `python -m playwright install` if missing
3. **PyQt6 DLL errors** - Install Visual C++ Redistributable 2019 x64
4. **Network visibility** - Ensure Windows firewall allows connections

## Version History

- v2.0.0 - Remote Control Edition (2025-09-07)
  - Fixed asyncio NotImplementedError with ProactorEventLoop
  - Added automatic log syncing to Samba share
  - Live configuration updates from Linux
  - WebSocket handler signature fixed
  - Browser viewport: 1920x1080
  - Dual logging (local + Samba)
  - Remote control capabilities via remote_control.py

- v1.2.1 - WebSocket handler fix
- v1.2.0 - Fixed viewport to 1920x1080
- v1.0.0 - Simplified single-connection version
