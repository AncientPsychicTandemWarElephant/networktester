# NETWORKTESTER Architecture

## Overview

NETWORKTESTER is a distributed network load testing system designed for Raspberry Pi 3 devices. It uses a controller-agent architecture to measure network performance between two nodes connected via a test network.

## System Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                     Development Machine                          │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │  PROJECTS/NETWORKTESTER/                                    │ │
│  │  ├── packages/controller/   # Controller source             │ │
│  │  ├── packages/agent/        # Agent source                  │ │
│  │  ├── packages/shared/       # Shared protocol               │ │
│  │  └── scripts/deploy.sh      # Deployment script             │ │
│  └────────────────────────────────────────────────────────────┘ │
└─────────────────────────────┬────────────────────────────────────┘
                              │ SSH Deploy (rsync)
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                        Test Network                              │
│                                                                  │
│  ┌─────────────────────┐         ┌─────────────────────┐        │
│  │   Controller RPI    │         │     Agent RPI       │        │
│  │   (10.0.0.48)       │◄───────►│   (10.0.0.XX)       │        │
│  │                     │  Test   │                     │        │
│  │  - Orchestrates     │  Link   │  - Responds to      │        │
│  │    tests            │         │    commands         │        │
│  │  - Collects         │         │  - Generates        │        │
│  │    results          │         │    traffic          │        │
│  │  - Reports          │         │  - Measures         │        │
│  └─────────────────────┘         └─────────────────────┘        │
└─────────────────────────────────────────────────────────────────┘
```

## Component Details

### Controller Node

**Location:** `packages/controller/`

**Responsibilities:**
- Initialize and configure tests
- Send commands to agent node
- Measure results from controller perspective
- Aggregate and report results
- Store test history

**Key Files:**
- `src/main.py` - CLI entry point
- `src/orchestrator.py` - Test orchestration (TODO)
- `src/reporter.py` - Result reporting (TODO)

### Agent Node

**Location:** `packages/agent/`

**Responsibilities:**
- Listen for controller commands
- Execute test operations (send/receive traffic)
- Return results to controller
- Minimal resource footprint

**Key Files:**
- `src/main.py` - CLI entry point
- `src/server.py` - Command server (TODO)
- `src/traffic.py` - Traffic generator (TODO)

### Shared Package

**Location:** `packages/shared/`

**Responsibilities:**
- Protocol definitions
- Message serialization
- Common data structures
- Utility functions

**Key Files:**
- `src/protocol.py` - Message types and structures

## Communication Protocol

### Message Format

```json
{
  "type": "start_test",
  "payload": {
    "test_type": "bandwidth",
    "duration_seconds": 10,
    "packet_size": 1024
  },
  "timestamp": 1704326400.123
}
```

### Message Types

| Type | Direction | Description |
|------|-----------|-------------|
| `ping` | C → A | Health check |
| `pong` | A → C | Health response |
| `start_test` | C → A | Begin test |
| `test_ack` | A → C | Test started |
| `test_result` | A → C | Test completed |
| `error` | Both | Error occurred |

## Test Types

### Bandwidth Test
Measures maximum throughput between nodes.
- Uses TCP streams
- Reports: Mbps, transfer size

### Latency Test
Measures round-trip time.
- Uses ICMP or TCP
- Reports: min/avg/max/stddev RTT

### Packet Loss Test
Measures reliability under load.
- Sends known number of packets
- Reports: loss percentage, out-of-order

### Jitter Test
Measures latency variance.
- Continuous RTT sampling
- Reports: jitter distribution

### Stress Test
Combined load testing.
- Multiple concurrent tests
- Reports: performance under load

## Deployment

### Prerequisites
- Raspberry Pi 3 (or newer)
- Python 3.7+
- Network connectivity between nodes

### Deployment Flow

```
1. Development Machine
   └── scripts/deploy.sh controller
       └── rsync packages/controller → RPI #1
       └── rsync packages/shared → RPI #1
       └── pip install requirements

2. Development Machine
   └── scripts/deploy.sh agent <agent-ip>
       └── rsync packages/agent → RPI #2
       └── rsync packages/shared → RPI #2
       └── pip install requirements
```

## Future Enhancements

- [ ] Web dashboard for results visualization
- [ ] Continuous monitoring mode
- [ ] Multi-agent support (test mesh networks)
- [ ] Historical data storage and trending
- [ ] Automated regression testing
- [ ] Integration with network monitoring tools
