# SOW-001: Production GUI for Tether Validation

**Status:** In Progress
**Created:** 2026-01-03
**Author:** Claude + Nick Trevean

---

## Overview

Build a production-ready GUI application for the NETWORKTESTER tether validation system. The GUI runs on the RPI4 controller with attached screen and provides a simple interface for production operators to validate network tethers.

## Background

NETWORKTESTER validates fiber optic tethers used on ROVs/robots. The system consists of:
- **Controller (RPI4)**: Screen + GUI, orchestrates tests, generates reports
- **Agent (RPI3)**: Headless receiver, traffic sink, diagnostics endpoint

Tethers consist of:
- 100m fiber optic cable
- Media converters
- BotBlox network switches
- 5-port output (4x Ethernet for cameras/LiDAR/EdgePC, 1x RS485/FEMTO)

## Requirements

### Functional Requirements

1. **Serial Number Input**
   - Text entry field for tether serial number
   - Barcode scanner support (keyboard wedge)
   - Validation of serial number format

2. **Test Execution**
   - Single "START TEST" button to begin automated sequence
   - Visual progress indicator
   - Estimated time remaining
   - Cancel capability

3. **Test Sequence**
   - Link detection and negotiation check
   - NIC error counter baseline
   - Throughput test (iperf3)
   - Latency test (ping flood)
   - Packet loss measurement
   - Bidirectional stress test
   - Error counter delta check
   - BERT pattern test (future)

4. **Results Display**
   - Clear PASS/FAIL indication
   - Per-test breakdown with metrics
   - Error details if failed
   - Color-coded status indicators

5. **Report Generation**
   - PDF report with all metrics
   - JSON data file for database import
   - Auto-save to network share
   - Print capability (future)

6. **History**
   - View recent test results
   - Search by serial number

### Non-Functional Requirements

1. **Usability**
   - Touch-friendly UI (800x480 minimum)
   - Large buttons and text
   - Minimal operator training required
   - Single-hand operation

2. **Performance**
   - Test sequence completes in <3 minutes
   - UI remains responsive during tests
   - Report generation <5 seconds

3. **Reliability**
   - Graceful handling of disconnections
   - Auto-recovery from agent communication failures
   - Local result caching if network share unavailable

## Technical Design

### Architecture

```
┌─────────────────────────────────────────────────────────┐
│  Production GUI (tkinter)                               │
├─────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────┐ │
│  │ Serial Input│  │ Test Runner │  │ Report Generator│ │
│  └─────────────┘  └─────────────┘  └─────────────────┘ │
├─────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────────┐│
│  │  Diagnostics Module (shared)                        ││
│  │  - NIC Stats, Link Info, iperf3, ping, BERT        ││
│  └─────────────────────────────────────────────────────┘│
├─────────────────────────────────────────────────────────┤
│  Network Layer (eth0: 192.168.100.1)                    │
└─────────────────────────────────────────────────────────┘
                          │
                    Tether Under Test
                          │
┌─────────────────────────────────────────────────────────┐
│  Agent (RPI3 @ 192.168.100.2)                           │
│  - iperf3 server                                        │
│  - Traffic responder                                    │
└─────────────────────────────────────────────────────────┘
```

### Tech Stack

- **GUI Framework**: tkinter (built into Python, works on Pi)
- **Styling**: Custom dark theme, touch-optimized
- **Reports**: ReportLab (PDF generation)
- **Data**: JSON for results, SQLite for history (optional)

### File Structure

```
packages/controller/src/
├── gui/
│   ├── __init__.py
│   ├── app.py              # Main application window
│   ├── test_display.py     # Existing test display (keep)
│   ├── components/
│   │   ├── serial_input.py
│   │   ├── test_runner.py
│   │   ├── results_panel.py
│   │   └── progress_bar.py
│   └── themes/
│       └── production.py   # Colors, fonts, sizes
├── orchestrator.py         # Test sequence coordination
├── reporter.py             # PDF/JSON generation
└── main.py                 # CLI entry point
```

## Test Sequence Definition

| Step | Test | Duration | Pass Criteria |
|------|------|----------|---------------|
| 1 | Link Detection | 2s | Link UP at expected speed |
| 2 | Error Baseline | 1s | Capture counters |
| 3 | Latency Check | 5s | RTT <10ms, loss <0.1% |
| 4 | Throughput (TX) | 10s | >90% of link speed |
| 5 | Throughput (RX) | 10s | >90% of link speed |
| 6 | Bidirectional Stress | 30s | Sustained throughput |
| 7 | Error Delta | 1s | No new errors |
| 8 | Generate Report | 2s | PDF saved |

**Total: ~60 seconds**

## Pass/Fail Thresholds

| Metric | Pass | Warn | Fail |
|--------|------|------|------|
| Link Speed | >=100Mbps | - | <100Mbps or no link |
| Throughput | >90% | 80-90% | <80% |
| Latency | <5ms | 5-10ms | >10ms |
| Packet Loss | 0% | <0.1% | >=0.1% |
| Jitter | <2ms | 2-5ms | >5ms |
| CRC Errors | 0 | - | >0 |
| Frame Errors | 0 | - | >0 |

## Deliverables

1. [ ] Production GUI application
2. [ ] Test orchestration module
3. [ ] PDF report generator
4. [ ] Network share upload
5. [ ] Deployment script updates
6. [ ] User documentation

## Acceptance Criteria

1. Operator can enter serial number and run test with single button press
2. Test completes in <90 seconds
3. Clear PASS/FAIL displayed on screen
4. PDF report generated and saved to network share
5. GUI remains responsive throughout test
6. Works on 800x480 touchscreen

---

## Notes

- RPI3 ethernet is 100Mbps max (USB-attached), so tests will be limited to 100Mbps
- Future: Add USB-Ethernet adapters for multi-port testing
- Future: Add BERT pattern testing for bit-error detection
- Future: Add RS485/FEMTO serial port testing
