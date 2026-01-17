# NETWORKTESTER - Statement of Work Overview

## Project Goal
Build a portable network testing tool for validating fiber optic tethers and Brix module network infrastructure used in underwater robotics systems.

## Hardware
- **Kiosk Pi** (10.42.0.50): RPI4 with 1920x1080 touchscreen, 3x USB-ETH adapters
- **Agent Pi** (10.42.0.51): RPI5 headless, receives test traffic

## Technology Stack
- **Frontend:** React + TypeScript + Tailwind CSS (Chromium kiosk mode)
- **Backend (Kiosk):** Python FastAPI - test orchestration, iperf3 client
- **Backend (Agent):** Python FastAPI - iperf3 server, metrics
- **Testing:** iperf3 for bandwidth/latency/jitter/packet loss

## Test Modes

### 1. Production Test
Verify fiber tether and Brix module ports work correctly. Used for new robot checkout.
- Tests tether connection first
- Sequential test of each Brix port
- Pass/fail per port based on link, speed, throughput

### 2. Network Scan
Discover and monitor devices on the robotics network (10.42.0.x).
- Ping sweep of known devices
- Port status checking
- Watch mode for troubleshooting

### 3. Load Test
Maximum capacity testing - blast all ports simultaneously.
- Configurable traffic type (TCP/UDP)
- Duration options (10s to 2hr)
- Per-port and aggregate throughput display

### 4. Interference Test
Stress test a live running robot system.
- Inject interference traffic at configurable levels
- Operator feedback buttons
- Find breaking point / headroom

---

## SoW Breakdown

### SOW-001: Agent REST API Service
**Purpose:** Backend service on Agent Pi that manages iperf3 tests and provides metrics.

**Deliverables:**
- FastAPI service running on Agent Pi (port 8080)
- Endpoints: `/api/v1/health`, `/api/v1/test/*`, `/api/v1/iperf3/*`
- Multi-port iperf3 server management (ports 5201-5210)
- Systemd service for auto-start
- Standard error response format, rate limiting

**Acceptance Criteria:**
- [ ] Service starts on boot
- [ ] Can start/stop iperf3 tests via API
- [ ] Reports throughput, latency, jitter, packet loss
- [ ] Supports multi-port concurrent testing

---

### SOW-002: Kiosk Backend API Service
**Purpose:** Backend service on Kiosk Pi that orchestrates tests and communicates with Agent.

**Deliverables:**
- FastAPI service running on Kiosk Pi (port 3001)
- Test orchestration for all 4 test modes
- iperf3 client execution
- Interface management for USB-ETH adapters
- Standard error format, rate limiting

**Acceptance Criteria:**
- [ ] Production test orchestrates sequential port tests
- [ ] Load test runs concurrent iperf3 streams
- [ ] Interference test adjusts bandwidth in real-time
- [ ] Communicates with Agent API

---

### SOW-003: Multi-Interface Configuration
**Purpose:** Define USB-ETH adapter mapping to Brix ports and network namespace management.

**Deliverables:**
- Network namespace configuration for USB-ETH adapters
- Interface-to-port mapping configuration
- iperf3 execution within namespaces
- Boot script for namespace setup

**Acceptance Criteria:**
- [ ] USB-ETH adapters mapped to network namespaces
- [ ] iperf3 can run bound to specific interface
- [ ] Configuration persists across reboots

---

### SOW-004: Device Auto-Detection
**Purpose:** Scan network and identify connected robotics devices.

**Deliverables:**
- Network scanner for 10.42.0.x subnet
- Known device database
- Port checker for device-specific ports (RTSP, TCP-Serial, etc.)
- Watch mode for continuous monitoring

**Acceptance Criteria:**
- [ ] Discovers all devices in known device list
- [ ] Checks appropriate ports for each device type
- [ ] Returns structured results (IP, name, status, ports)

---

### SOW-005: Kiosk GUI - Main Menu
**Purpose:** Touch-friendly main menu for test selection.

**Deliverables:**
- React main menu screen
- Large touch buttons (min 60px) for 4 test modes
- Agent connection status indicator
- Settings button

**Acceptance Criteria:**
- [ ] Boots directly into app (kiosk mode)
- [ ] Shows agent connection status
- [ ] 4 test mode buttons navigate correctly
- [ ] Minimum 60px touch targets

---

### SOW-006: Kiosk GUI - Production Test
**Purpose:** UI for verifying tether and Brix module ports.

**Deliverables:**
- Visual diagram of test setup
- Port status table with live results
- Sequential port testing
- Pass/fail summary

**Acceptance Criteria:**
- [ ] Tests tether + all Brix ports
- [ ] Shows live throughput during test
- [ ] Displays pass/fail per port

---

### SOW-007: Kiosk GUI - Network Scan
**Purpose:** UI for scanning and displaying network devices.

**Deliverables:**
- Device table with status, IP, name, ports
- Scan all / re-poll selected controls
- Watch mode for continuous monitoring
- Summary bar with counts

**Acceptance Criteria:**
- [ ] Shows all known devices in table
- [ ] Updates status after scan
- [ ] Watch mode works for selected device

---

### SOW-008: Kiosk GUI - Load Test
**Purpose:** UI for maximum capacity testing.

**Deliverables:**
- Configuration screen (traffic type, duration, bandwidth, streams)
- Live aggregate throughput display
- Per-port throughput bars
- Presets system

**Acceptance Criteria:**
- [ ] Can configure all test parameters
- [ ] Shows live metrics during test
- [ ] Displays aggregate and per-port results

---

### SOW-009: Kiosk GUI - Interference Test
**Purpose:** UI for stress testing live running systems.

**Deliverables:**
- Interference level slider (0-100%)
- Operator feedback buttons
- Auto-ramp mode
- Timestamped test log

**Acceptance Criteria:**
- [ ] Can adjust interference level
- [ ] Records operator feedback with timestamps
- [ ] Calculates headroom percentage

---

### SOW-010: Test Coordination Protocol
**Purpose:** Communication protocol between Kiosk and Agent during tests.

**Deliverables:**
- Test session management (start, monitor, stop)
- Results synchronization
- Error handling and timeouts
- Retry logic

**Acceptance Criteria:**
- [ ] Kiosk can orchestrate full test cycle
- [ ] Results are collected from both sides
- [ ] Handles network interruptions gracefully

---

### SOW-011: Results Storage & Export
**Purpose:** Persist test results and allow export.

**Deliverables:**
- SQLite database for test history
- Export to JSON/CSV
- USB export option
- Test history browser

**Acceptance Criteria:**
- [ ] Saves all test results
- [ ] Can export to USB stick
- [ ] Can browse historical results

---

### SOW-012: Kiosk GUI - Settings Screen
**Purpose:** Configuration and settings management UI.

**Deliverables:**
- Network configuration (Agent IP, ports)
- Test thresholds configuration
- Preset management
- Display settings

**Acceptance Criteria:**
- [ ] Can configure network settings
- [ ] Can adjust test thresholds
- [ ] Settings persist across restarts

---

### SOW-013: Hardware Acceptance Testing
**Purpose:** Validate physical test equipment before software deployment.

**Deliverables:**
- Pi system health checks (CPU, memory, storage)
- USB-ETH adapter detection and speed verification
- Network namespace validation
- Agent communication tests
- USB bus contention testing

**Acceptance Criteria:**
- [ ] All HAT tests pass before deployment
- [ ] USB-ETH adapters detected at 1Gbps
- [ ] Network namespaces functional
- [ ] Agent API reachable from Kiosk

---

### SOW-014: Test Infrastructure & Mocks
**Purpose:** Testing infrastructure for development and CI/CD without physical hardware.

**Deliverables:**
- Mock Agent API with configurable responses
- iperf3 output simulation
- Test data factories (devices, results)
- CI/CD pipeline configuration
- Frontend test utilities

**Acceptance Criteria:**
- [ ] Unit test coverage > 80%
- [ ] Integration tests work with mock Agent
- [ ] CI pipeline runs in < 5 minutes
- [ ] Multiple test scenarios available

---

### SOW-015: Data Architecture & Schema
**Purpose:** Define database schema, retention policies, and real-time streaming.

**Deliverables:**
- SQLite schema with PKs, FKs, constraints
- Data retention manager with auto-cleanup
- WebSocket streaming for live metrics
- Connection loss data buffering
- Database size monitoring

**Acceptance Criteria:**
- [ ] Schema normalized with proper constraints
- [ ] Retention policy configurable (default 30 days)
- [ ] WebSocket streaming functional
- [ ] Recovery after connection loss

---

### SOW-016: Safety & Emergency Stop
**Purpose:** Safety mechanisms for industrial use environments.

**Deliverables:**
- Emergency stop button (always visible during tests)
- Confirmation dialogs for destructive actions
- Glove mode (enlarged touch targets, debouncing)
- Graceful test interruption
- High contrast mode option

**Acceptance Criteria:**
- [ ] E-stop kills all iperf3 within 200ms
- [ ] Confirmation required for Interference Test
- [ ] Glove mode supports 100px touch targets
- [ ] Partial results saved on interruption

---

## Dependency Graph

```
SOW-013 (Hardware Acceptance Testing)
    │
    ▼
SOW-001 (Agent API)
    │
    ├──────────────────────────────────────┐
    │                                      │
SOW-002 (Kiosk Backend API)                │
    │                                      │
SOW-003 (Multi-Interface Config)           │
    │                                      │
SOW-004 (Device Detection) ◄───────────────┘
    │
SOW-010 (Coordination Protocol) ◄─────────── SOW-015 (Data Architecture)
    │
SOW-005 (Main Menu) ◄─────────────────────── SOW-016 (Safety/E-Stop)
    │
    ├───────────┬────────────┬────────────┬────────────┐
    │           │            │            │            │
SOW-006     SOW-007      SOW-008      SOW-009      SOW-012
(Production) (Network)    (Load)     (Interference) (Settings)
    │           │            │            │
    └───────────┴────────────┴────────────┘
                    │
               SOW-011 (Results)

Cross-cutting:
SOW-014 (Test Infrastructure) ─────► All SoWs (mocks, test data)
SOW-015 (Data Architecture) ────────► SOW-010, SOW-011
SOW-016 (Safety) ───────────────────► SOW-008, SOW-009
```

## Implementation Phases

### Phase 0 (Infrastructure)
| SoW | Name | Est. Hours |
|-----|------|------------|
| SOW-013 | Hardware Acceptance Testing | 7 |
| SOW-014 | Test Infrastructure & Mocks | 12 |
| SOW-015 | Data Architecture & Schema | 12 |
| **Total** | | **~31 hours** |

### Phase 1 (MVP)
| SoW | Name | Est. Hours |
|-----|------|------------|
| SOW-001 | Agent REST API | 10-11 |
| SOW-002 | Kiosk Backend API | 15 |
| SOW-003 | Multi-Interface Configuration | 12 |
| SOW-004 | Device Auto-Detection | 7-8 |
| SOW-010 | Test Coordination Protocol | 7-8 |
| SOW-005 | Main Menu GUI | 7-8 |
| SOW-006 | Production Test GUI | 8 |
| SOW-007 | Network Scan GUI | 8 |
| SOW-012 | Settings Screen | 6 |
| **Total** | | **~80-86 hours** |

### Phase 2 (Full Feature Set)
| SoW | Name | Est. Hours |
|-----|------|------------|
| SOW-008 | Load Test GUI | 12 |
| SOW-009 | Interference Test GUI | 12 |
| SOW-011 | Results Storage & Export | 10 |
| SOW-016 | Safety & Emergency Stop | 10 |
| **Total** | | **~44 hours** |

### Phase 3 (Future Enhancements)
- RTSP Stream Generator
- Frame Loss Detection
- PDF Report Export
- Historical comparison/trending
- Physical E-stop button integration (GPIO)

## Risk Areas

1. **Multi-stream performance** - USB-ETH adapters share USB bus, may bottleneck
2. **Pi CPU load** - Running multiple iperf3 streams may load Pi4
3. **Long-running tests** - 2hr tests need stable processes and UI
4. **Network namespace complexity** - Requires root privileges for setup

## Design Decisions

1. **Metrics approach**: Use iperf3 for all bandwidth/latency/jitter/packet loss testing. It's proven, reliable, and gives excellent metrics.

2. **Traffic type**: Raw iperf3 bandwidth with TCP and UDP options.

3. **GUI Technology**: React + TypeScript + Tailwind CSS for better UI/UX and touch responsiveness.

4. **Architecture**: Three-tier - React frontend → Kiosk Backend API → Agent API. Frontend never talks directly to Agent.

5. **Results display**: On-screen for initial release. PDF export deferred to Phase 3.

6. **API Design**: RESTful with versioning (/api/v1), standard error format, rate limiting on all endpoints.

## Non-Functional Requirements (Global)

| Requirement | Target |
|-------------|--------|
| Touch Target Size | >= 60px |
| API Response Time | < 200ms |
| Boot to Ready | < 30 seconds |
| Uptime | 99.9% (auto-restart) |
| Memory (Frontend) | < 100MB |
| Memory (Backend) | < 150MB |

## Detailed SoW Documents

### Core Backend
- [SOW-001: Agent REST API](sow/SOW-001-agent-rest-api.md)
- [SOW-002: Kiosk Backend API](sow/SOW-002-kiosk-backend-api.md)
- [SOW-003: Multi-Interface Configuration](sow/SOW-003-multi-interface-config.md)
- [SOW-004: Device Auto-Detection](sow/SOW-004-device-detection.md)
- [SOW-010: Test Coordination Protocol](sow/SOW-010-test-coordination.md)

### GUI Screens
- [SOW-005: Main Menu GUI](sow/SOW-005-main-menu-gui.md)
- [SOW-006: Production Test GUI](sow/SOW-006-production-test-gui.md)
- [SOW-007: Network Scan GUI](sow/SOW-007-network-scan-gui.md)
- [SOW-008: Load Test GUI](sow/SOW-008-load-test-gui.md)
- [SOW-009: Interference Test GUI](sow/SOW-009-interference-test-gui.md)
- [SOW-011: Results Storage & Export](sow/SOW-011-results-storage.md)
- [SOW-012: Settings Screen](sow/SOW-012-settings-screen.md)

### Infrastructure & Cross-cutting
- [SOW-013: Hardware Acceptance Testing](sow/SOW-013-hardware-acceptance-testing.md)
- [SOW-014: Test Infrastructure & Mocks](sow/SOW-014-test-infrastructure.md)
- [SOW-015: Data Architecture & Schema](sow/SOW-015-data-architecture.md)
- [SOW-016: Safety & Emergency Stop](sow/SOW-016-safety-emergency-stop.md)
