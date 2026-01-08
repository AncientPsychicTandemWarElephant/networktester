# NetworkTester Kiosk Backend API

Backend service for NetworkTester Kiosk that orchestrates tests, runs iperf3 client, and communicates with the Agent Pi.

## Overview

This service runs on the Kiosk Pi (10.42.0.50) and provides:

- Health monitoring for both Kiosk and Agent
- Production test orchestration (sequential port testing)
- Load test orchestration (concurrent iperf3 streams)
- Interference test management
- Configuration and preset management

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. Ensure iperf3 is installed:
```bash
sudo apt install iperf3
```

## Running

### Development
```bash
uvicorn packages.kiosk_backend.src.main:app --host 0.0.0.0 --port 3001 --reload
```

### Production (systemd)
```bash
sudo cp networktester-kiosk-backend.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable networktester-kiosk-backend
sudo systemctl start networktester-kiosk-backend
```

## API Endpoints

### Health
- `GET /api/v1/health` - Kiosk and Agent health status

### Production Test
- `POST /api/v1/production-test/start` - Start sequential port test
- `GET /api/v1/production-test/{session_id}/status` - Get test progress
- `POST /api/v1/production-test/{session_id}/stop` - Stop test

### Load Test
- `POST /api/v1/load-test/start` - Start concurrent load test
- `GET /api/v1/load-test/{session_id}/metrics` - Get live metrics
- `POST /api/v1/load-test/{session_id}/stop` - Stop test

### Interference Test
- `POST /api/v1/interference/start` - Start interference injection
- `PUT /api/v1/interference/{session_id}/level` - Adjust level
- `POST /api/v1/interference/{session_id}/feedback` - Log feedback
- `POST /api/v1/interference/{session_id}/stop` - Stop test

### Devices
- `GET /api/v1/devices/scan` - Scan connected devices
- `GET /api/v1/devices/ports` - Get port status
- `GET /api/v1/devices/agent` - Get Agent status

### Configuration
- `GET /api/v1/config` - Get configuration
- `PUT /api/v1/config` - Update configuration
- `GET /api/v1/presets` - List presets
- `POST /api/v1/presets` - Create preset
- `DELETE /api/v1/presets/{id}` - Delete preset

## Rate Limits

| Endpoint | Limit |
|----------|-------|
| Default | 100/minute |
| /health | 60/minute |
| /*/start | 5/minute |
| /devices/scan | 2/minute |

## Architecture

```
React Frontend (port 3000)
        │
        ▼
Kiosk Backend (port 3001) ◄── This service
        │
        ▼
Agent Backend (port 8080)
```
