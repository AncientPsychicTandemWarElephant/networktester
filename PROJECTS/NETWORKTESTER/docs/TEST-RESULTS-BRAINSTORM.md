# Test Results & History - Brainstorm

## Date: 2026-01-14

## Problem Statement

The current results page is outdated and needs rework to:
1. Display results clearly on the kiosk touchscreen
2. Support PDF export for sharing/archiving
3. Persist ALL test results on the Pi
4. Provide easy access to historical test data

---

## BRAINSTORM SESSION 2 - Complete Redesign (2026-01-14)

### Context: What Are We Testing?

**System**: Underwater robotics with fiber optic tethers and BRIX network modules

**Test Types**:
| Test | Purpose | Key Metrics |
|------|---------|-------------|
| **Production Test** | New robot checkout - verify tether + all BRIX ports work | Pass/Fail per port, link speed, throughput |
| **Load Test** | Max capacity - blast all ports simultaneously | Aggregate throughput, per-port throughput, packet loss |
| **Interference Test** | Stress test live system - find breaking point | Headroom %, operator feedback, failure point |
| **Network Scan** | Discover devices on 10.42.0.x network | Device list, status, ports |

**Traffic Types Supported**:
| Category | Profiles | Use Case |
|----------|----------|----------|
| **Bulk** | TCP, UDP, Bidir | Raw bandwidth testing |
| **Video** | 720p30, 1080p30, 1080p60, 4K30, 4K60 | Camera stream simulation |
| **Lidar** | VLP-16, VLP-32, OS1-64, MID-360 | Lidar sensor simulation |
| **RS485** | Slow (9600), Standard (115200), Fast (921600) | Serial control bus simulation |

---

### Different BRIX Configurations (Real-World Scenarios)

The user might be testing different robot configurations:

```
┌─────────────────────────────────────────────────────────────────────┐
│ SCENARIO A: Basic Robot (4-port BRIX)                               │
│                                                                     │
│   BRIX Port 1 → Controller PC (10.42.0.1)                          │
│   BRIX Port 2 → Front Camera (10.42.0.11) - RTSP 4K video          │
│   BRIX Port 3 → RS485 Hub (10.42.0.10) - Serial commands           │
│   BRIX Port 4 → Spare                                               │
│                                                                     │
│   Test Profile: 1× TCP control, 1× Video 4K60, 1× RS485-standard   │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│ SCENARIO B: Inspection Robot (8-port BRIX)                          │
│                                                                     │
│   BRIX Port 1 → Controller PC                                       │
│   BRIX Port 2 → Front Camera (4K)                                   │
│   BRIX Port 3 → Payload Camera (1080p)                             │
│   BRIX Port 4 → Rear Camera (720p)                                 │
│   BRIX Port 5 → Lidar (MID-360)                                    │
│   BRIX Port 6 → RS485 Hub                                          │
│   BRIX Port 7 → UT Module                                          │
│   BRIX Port 8 → Spare                                               │
│                                                                     │
│   Test Profile: Mixed video + Lidar + RS485                        │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│ SCENARIO C: Generic Network Switch                                   │
│                                                                     │
│   Not a BRIX at all - just a network switch being tested           │
│   User wants to rename "BRIX" → "Network Switch"                   │
│   Or "Office Switch" or "Rack 3 Switch"                            │
│                                                                     │
│   Test Profile: Bulk TCP across all ports                          │
└─────────────────────────────────────────────────────────────────────┘
```

---

### Asset Identification (User Request)

**Problem**: User wants to record WHAT they tested, not just the results.

**Proposed Fields**:
| Field | Type | Example | Purpose |
|-------|------|---------|---------|
| **Asset ID** | Text (optional) | "ROV-042", "SN-12345" | Unique identifier for traceability |
| **Asset Name** | Text (optional) | "Argus Unit 3", "Lab Test Bench" | Human-friendly name |
| **Device Type** | Dropdown | "BRIX Module", "Network Switch", "Fiber Tether", "Custom" | Categorization |
| **Notes** | Text area | "Testing after repair of port 3" | Free-form context |

**UI Location**:
- On Results Page header (editable)
- Also on "Start Test" config screen (pre-fill before test)

---

### What Test Data is Actually Useful?

**For a PASS report (quick summary)**:
```
┌─────────────────────────────────────────────────────────────────┐
│  ✓ PASS                              Asset: ROV-042            │
│  ──────────────────────────────────────────────────────────────│
│  Test: Production Test                                         │
│  Date: 2026-01-14 15:23:45                                     │
│  Duration: 2m 30s                                              │
│                                                                │
│  Summary:                                                      │
│  • 4/4 ports passed                                           │
│  • Aggregate throughput: 3.8 Gbps                             │
│  • No packet loss detected                                     │
└─────────────────────────────────────────────────────────────────┘
```

**For a FAIL report (need details)**:
```
┌─────────────────────────────────────────────────────────────────┐
│  ✗ FAIL                              Asset: ROV-042            │
│  ──────────────────────────────────────────────────────────────│
│  Test: Production Test                                         │
│  Date: 2026-01-14 15:23:45                                     │
│  Duration: 2m 30s                                              │
│                                                                │
│  FAILURE DETAILS:                                              │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │ Port 3: FAIL                                             │  │
│  │ • Expected: 1000 Mbps link                              │  │
│  │ • Actual: 100 Mbps link (degraded)                      │  │
│  │ • Throughput: 94 Mbps (expected >900 Mbps)              │  │
│  │ • Possible cause: Cable damage, bad connector          │  │
│  └─────────────────────────────────────────────────────────┘  │
│                                                                │
│  Passed Ports: 1, 2, 4                                        │
└─────────────────────────────────────────────────────────────────┘
```

---

### Data by Test Type

#### Production Test Results
| Metric | Why Useful |
|--------|------------|
| Per-port pass/fail | Which port failed? |
| Link speed detected | 100M vs 1G - cable issue indicator |
| Throughput achieved | Did it hit target? |
| Latency | Any unexpected delay? |
| Test duration per port | Unusually slow = problem |

#### Load Test Results
| Metric | Why Useful |
|--------|------------|
| Aggregate throughput | Total system capacity |
| Per-port throughput | Bottleneck identification |
| Throughput over time (graph) | Stability - did it drop? |
| Packet loss % | Network reliability |
| Jitter (UDP) | Real-time traffic quality |
| Traffic type breakdown | Which streams ran where |

#### Interference Test Results
| Metric | Why Useful |
|--------|------------|
| Headroom % | How much spare capacity? |
| Breaking point level | When did operator say "stop"? |
| Operator feedback log | Timestamped notes |
| Baseline vs stressed throughput | Impact of interference |

#### Network Scan Results
| Metric | Why Useful |
|--------|------------|
| Devices found | What's on the network? |
| Device status (up/down) | Any missing devices? |
| Port status per device | Is RTSP port responding? |
| Response times | Slow device = problem |

---

### Results Page Layout Ideas (Redesigned)

**Option A: Summary-First (Recommended)**
```
┌─────────────────────────────────────────────────────────────────┐
│ ← BACK              TEST REPORT              [Edit] [Export PDF]│
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│   ┌─────────────────────────────────────────────────────────┐  │
│   │         ██████╗  █████╗ ███████╗███████╗               │  │
│   │         ██╔══██╗██╔══██╗██╔════╝██╔════╝               │  │
│   │         ██████╔╝███████║███████╗███████╗     OR FAIL   │  │
│   │         ██╔═══╝ ██╔══██║╚════██║╚════██║               │  │
│   │         ██║     ██║  ██║███████║███████║               │  │
│   │         ╚═╝     ╚═╝  ╚═╝╚══════╝╚══════╝               │  │
│   └─────────────────────────────────────────────────────────┘  │
│                                                                 │
│   Asset: ROV-042 (BRIX Module)          2026-01-14 15:23       │
│   Test Type: Production Test            Duration: 2m 30s       │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│                     KEY METRICS                                 │
│   ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐      │
│   │ 4/4      │  │ 3.8      │  │ 0.0%     │  │ 1.2 ms   │      │
│   │ Ports    │  │ Gbps     │  │ Loss     │  │ Latency  │      │
│   │ Passed   │  │ Total    │  │          │  │          │      │
│   └──────────┘  └──────────┘  └──────────┘  └──────────┘      │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│                  [Expand: Port Details]                        │
│                  [Expand: Timeline Chart]                       │
│                  [Expand: Traffic Breakdown]                    │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│   Notes: Testing after port 3 repair                           │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│                              [Back to Menu]    [Export PDF]    │
└─────────────────────────────────────────────────────────────────┘
```

**Option B: Two-Panel (Desktop-style)**
```
┌─────────────────────────────────────────────────────────────────┐
│ ← BACK              TEST REPORT              [Edit] [Export PDF]│
├────────────────────────────┬────────────────────────────────────┤
│                            │                                    │
│   ✓ PASS                   │   PORT DETAILS                    │
│                            │                                    │
│   Asset: ROV-042           │   CH1 ✓ 955 Mbps                  │
│   Type: BRIX Module        │   CH2 ✓ 948 Mbps                  │
│   Date: 2026-01-14         │   CH3 ✓ 962 Mbps                  │
│   Duration: 2m 30s         │   CH4 ✓ 951 Mbps                  │
│                            │                                    │
│   ──────────────────       │   ──────────────────              │
│   Total: 3.8 Gbps          │                                    │
│   Loss: 0.0%               │   TRAFFIC TYPES                   │
│   Latency: 1.2 ms          │   • 2× Bulk TCP                   │
│                            │   • 1× Video 4K60                  │
│                            │   • 1× Lidar MID-360               │
│                            │                                    │
├────────────────────────────┴────────────────────────────────────┤
│   Notes: [Edit notes here...]                                  │
├─────────────────────────────────────────────────────────────────┤
│                              [Back to Menu]    [Export PDF]    │
└─────────────────────────────────────────────────────────────────┘
```

---

### Device Type / Asset Naming

**Default Device Types**:
- BRIX Module (4-port)
- BRIX Module (8-port)
- Fiber Tether
- Network Switch
- Custom (user enters name)

**Rename Capability**:
- Store device type separately from display name
- User can override "BRIX Module" → "Main Switch Rack 3"
- Persisted with test result

---

### Decisions Made

1. **Layout**: Option A (Summary-First) ✓
2. **Asset ID entry timing**: On results page AFTER test (avoids workflow friction) ✓
3. **Device type presets**: No - keep it simple ✓
4. **Photo attachment**: Not in v1 (but easy to add later with webcam - see below)
5. **QR code on PDF**: No ✓
6. **Comparison view**: No ✓

### UI Details Decided

7. **PASS/FAIL banner**: Full-width, large - visible from a distance ✓
8. **Auto-navigate**: Test completion auto-jumps to results page ✓
9. **Scrolling vs collapsible**: Long scroll (same as PDF output) - figure mechanics later ✓
10. **Asset ID edit**: Tap on field → opens on-screen keyboard ✓
11. **Plots**: As many detailed plots as possible ✓

---

## FINAL CONTENT SPECIFICATION

### Results Page Section Order (Top to Bottom)

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                 │
│   ██████╗  █████╗ ███████╗███████╗                             │
│   ██████╔╝███████║███████╗███████╗    ~150px tall              │
│   GREEN background (or RED for FAIL)                           │
│                                                                 │
│   SECTION 1: PASS/FAIL BANNER                                  │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ SECTION 2: HEADER INFO                                         │
│                                                                 │
│   Asset: [ROV-042 ✎]         Device Type: [BRIX Module ▼]     │
│   Test: Production Test       Date: 2026-01-14 15:23:45        │
│   Duration: 2m 30s                                              │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ SECTION 3: KEY METRICS (4 cards)                               │
│                                                                 │
│   ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐      │
│   │   4/4    │  │  3.8     │  │  0.0%    │  │  1.2ms   │      │
│   │  Ports   │  │  Gbps    │  │  Loss    │  │ Latency  │      │
│   │  Passed  │  │  Total   │  │          │  │  Avg     │      │
│   └──────────┘  └──────────┘  └──────────┘  └──────────┘      │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ SECTION 4: EVENT TIMELINE (visual)                             │
│                                                                 │
│ TIME    0s      15s      30s      45s      60s                 │
│         │        │        │        │        │                  │
│ CH 1    ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓ Bulk TCP       │
│         ▲ Start                              ▲ End              │
│                                                                 │
│ CH 2    ░░░░░▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓ Video 4K60      │
│              ▲ Start                         ▲ End              │
│                                                                 │
│ CH 3    ░░░░░░░░░░▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓░░░░░ Lidar MID-360   │
│                   ▲ Start    ⚠ Degraded  ▲ End                 │
│                                                                 │
│ CH 4    ░░░░░░░░░░░░░░░▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓ RS485           │
│                        ▲ Start               ▲ End              │
│                                                                 │
│ LEGEND: ▓ Active  ░ Idle  ▲ Event  ⚠ Warning  ✗ Failure       │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ SECTION 5: THROUGHPUT OVER TIME (Plot 1)                       │
│                                                                 │
│  Mbps                                                           │
│  1000 ┤                    ████████████████████                │
│   800 ┤   ████████████████                                     │
│   600 ┤                                                         │
│   400 ┤                         ▼ CH3 dropped                  │
│   200 ┤                         ████████████                   │
│     0 ┼────────────────────────────────────────► Time          │
│       0s    15s    30s    45s    60s                           │
│                                                                 │
│   ── CH1  ── CH2  ── CH3  ── CH4  ━━ Aggregate                │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ SECTION 6: PORT DETAILS TABLE                                  │
│                                                                 │
│   PORT   STATUS   LINK      THROUGHPUT   LOSS    TRAFFIC       │
│   ────────────────────────────────────────────────────────────  │
│   CH 1   ✓ PASS   1 Gbps    955 Mbps     0.00%   Bulk TCP      │
│   CH 2   ✓ PASS   1 Gbps    948 Mbps     0.01%   Video 4K60    │
│   CH 3   ✗ FAIL   100 Mbps  94 Mbps      3.20%   Lidar MID-360 │
│   CH 4   ✓ PASS   1 Gbps    951 Mbps     0.00%   RS485-Std     │
│   ────────────────────────────────────────────────────────────  │
│   TOTAL          N/A        3816 Mbps    0.80%                 │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ SECTION 7: PACKET LOSS OVER TIME (Plot 2)                      │
│                                                                 │
│  Loss%                                                          │
│   5.0 ┤                              ▲                         │
│   4.0 ┤                             █│█                        │
│   3.0 ┤                            ██│██   CH3                 │
│   2.0 ┤                           ███│███                      │
│   1.0 ┤ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ┼ ─ ─ ─ threshold        │
│   0.0 ┼──────────────────────────────┴────────► Time          │
│       0s    15s    30s    45s    60s                           │
│                                                                 │
│   Shows when/where packet loss occurred                        │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ SECTION 8: LATENCY OVER TIME (Plot 3)                          │
│                                                                 │
│  ms                                                             │
│  10.0 ┤                                                         │
│   8.0 ┤                              ████                      │
│   6.0 ┤                         █████    ███                   │
│   4.0 ┤      ███████████████████            ███                │
│   2.0 ┤ █████                                  ████            │
│   0.0 ┼────────────────────────────────────────────► Time      │
│       0s    15s    30s    45s    60s                           │
│                                                                 │
│   Latency spike correlates with packet loss event              │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ SECTION 9: LATENCY DISTRIBUTION (Plot 4 - Histogram)           │
│                                                                 │
│  Count                                                          │
│   500 ┤    ████                                                │
│   400 ┤   ██████                                               │
│   300 ┤  ████████                                              │
│   200 ┤ ██████████                                             │
│   100 ┤████████████░░░                                         │
│     0 ┼─────────────────────────────────────────► Latency      │
│       0ms   1ms   2ms   3ms   4ms   5ms+                       │
│                                                                 │
│   Tight distribution = consistent, spread = jitter issue       │
│   Mean: 1.2ms  |  P95: 2.8ms  |  P99: 4.1ms  |  Max: 8.3ms    │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ SECTION 10: JITTER OVER TIME (Plot 5 - UDP traffic only)       │
│                                                                 │
│  ms                                                             │
│   5.0 ┤                                                         │
│   4.0 ┤                              ████                      │
│   3.0 ┤                         █████    ██                    │
│   2.0 ┤ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ threshold      │
│   1.0 ┤ █████████████████████                 ████████         │
│   0.0 ┼────────────────────────────────────────────► Time      │
│       0s    15s    30s    45s    60s                           │
│                                                                 │
│   Jitter spike at 30-40s indicates congestion                  │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ SECTION 11: TRAFFIC-SPECIFIC PLOTS (conditional)               │
│                                                                 │
│ ┌─────────────────────────────────────────────────────────────┐│
│ │ LIDAR: SCAN COMPLETENESS (if Lidar traffic)                 ││
│ │                                                              ││
│ │  Packets   Expected: 200/rotation                            ││
│ │  200 ┤ ████████████████████████████████░░░░░░░░             ││
│ │  150 ┤                                                       ││
│ │  100 ┤                                 ████████              ││
│ │   50 ┤                                                       ││
│ │    0 ┼──────────────────────────────────────────► Rotation  ││
│ │       1    10    20    30    40    50    60                 ││
│ │                                                              ││
│ │   Rotations 45-60: Incomplete scans detected                ││
│ │   Total Rotations: 60  |  Complete: 44  |  Partial: 16     ││
│ └─────────────────────────────────────────────────────────────┘│
│                                                                 │
│ ┌─────────────────────────────────────────────────────────────┐│
│ │ VIDEO: BITRATE STABILITY (if Video traffic)                 ││
│ │                                                              ││
│ │  Mbps   Target: 40 Mbps                                     ││
│ │   50 ┤ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─            ││
│ │   40 ┤ ████████████████████████████████████████             ││
│ │   30 ┤                                                       ││
│ │   20 ┤                                                       ││
│ │    0 ┼──────────────────────────────────────────► Time      ││
│ │                                                              ││
│ │   Bitrate stable throughout test                            ││
│ │   Avg: 39.8 Mbps  |  Min: 38.2 Mbps  |  Max: 40.1 Mbps     ││
│ └─────────────────────────────────────────────────────────────┘│
│                                                                 │
│ ┌─────────────────────────────────────────────────────────────┐│
│ │ RS485: ROUND-TRIP TIME (if RS485 traffic)                   ││
│ │                                                              ││
│ │  ms     Target: 25ms                                        ││
│ │   40 ┤                                                       ││
│ │   30 ┤ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ threshold           ││
│ │   20 ┤ ████████████████████████████████████████             ││
│ │   10 ┤                                                       ││
│ │    0 ┼──────────────────────────────────────────► Time      ││
│ │                                                              ││
│ │   Commands: 3000  |  Responses: 3000  |  Timeouts: 0       ││
│ │   Avg RTT: 18.2ms  |  P95: 22.1ms  |  Max: 28.4ms          ││
│ └─────────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ SECTION 12: FAILURE ANALYSIS (only if FAIL)                    │
│                                                                 │
│   ┌─────────────────────────────────────────────────────────┐  │
│   │ ⚠ PORT 3 FAILURE ANALYSIS                               │  │
│   │                                                          │  │
│   │ Expected: 1 Gbps link, >900 Mbps throughput             │  │
│   │ Actual: 100 Mbps link, 94 Mbps throughput               │  │
│   │                                                          │  │
│   │ Failure Timeline:                                        │  │
│   │ • 00:32 - Packet loss exceeded 1% threshold             │  │
│   │ • 00:38 - Loss continued, marked DEGRADED               │  │
│   │ • 00:45 - Loss peaked at 3.2%                           │  │
│   │                                                          │  │
│   │ Possible causes:                                         │  │
│   │ • Cable damage or poor termination                      │  │
│   │ • Port auto-negotiation issue (1G → 100M fallback)      │  │
│   │ • Switch port configuration                             │  │
│   │ • EMI interference on cable run                         │  │
│   └─────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ SECTION 13: EVENT LOG (text)                                   │
│                                                                 │
│   TIMESTAMP    EVENT                                            │
│   ──────────────────────────────────────────────────────────── │
│   00:00:00.000  ● Test session started                         │
│   00:00:00.012  ● CH1 Bulk TCP started (target: 1000 Mbps)    │
│   00:00:05.003  ● CH2 Video 4K60 started (target: 40 Mbps)    │
│   00:00:10.008  ● CH3 Lidar MID-360 started (target: 25 Mbps) │
│   00:00:15.001  ● CH4 RS485-Standard started                   │
│   00:00:32.445  ⚠ CH3 packet loss exceeded 1% threshold       │
│   00:00:38.112  ⚠ CH3 marked DEGRADED (loss: 2.1%)            │
│   00:00:45.887  ✗ CH3 loss peaked (3.2%)                      │
│   00:01:00.000  ○ All channels completed                       │
│   00:01:00.005  ○ Test session ended - FAIL (1 port failed)   │
│   ──────────────────────────────────────────────────────────── │
│   Total Events: 10  |  Warnings: 2  |  Failures: 1            │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ SECTION 14: NOTES (editable)                                   │
│                                                                 │
│   [Tap to add notes...]                                        │
│                                                                 │
│   "Testing after port 3 cable replacement. Cable was showing  │
│    signs of wear near the connector. Will retest tomorrow."   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ SECTION 15: FOOTER (sticky at bottom of viewport)              │
│                                                                 │
│   [← Back to Menu]                            [Export PDF]     │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### Complete Plot List

| # | Plot Name | When Shown | Purpose |
|---|-----------|------------|---------|
| 1 | Throughput Over Time | Always | Overall bandwidth stability |
| 2 | Packet Loss Over Time | Always | When/where loss occurred |
| 3 | Latency Over Time | Always | Latency trends |
| 4 | Latency Distribution | Always | Histogram - jitter visibility |
| 5 | Jitter Over Time | UDP traffic | Real-time traffic quality |
| 6 | Lidar Scan Completeness | Lidar traffic | Per-rotation packet counts |
| 7 | Video Bitrate Stability | Video traffic | Stream consistency |
| 8 | RS485 Round-Trip Time | RS485 traffic | Command/response timing |

### Key Metrics Cards (vary by test type)

**Production Test:**
| Card 1 | Card 2 | Card 3 | Card 4 |
|--------|--------|--------|--------|
| Ports Passed (4/4) | Total Throughput | Packet Loss % | Avg Latency |

**Load Test:**
| Card 1 | Card 2 | Card 3 | Card 4 |
|--------|--------|--------|--------|
| Aggregate Mbps | Peak Mbps | Packet Loss % | Duration |

**Interference Test:**
| Card 1 | Card 2 | Card 3 | Card 4 |
|--------|--------|--------|--------|
| Headroom % | Breaking Point | Feedback Count | Duration |

**Network Scan:**
| Card 1 | Card 2 | Card 3 | Card 4 |
|--------|--------|--------|--------|
| Devices Found | Online | Offline | Scan Duration |

### Future: Webcam Photo Attachment (Nice-to-Have)

If a USB webcam is attached to the Pi, adding photo capture is straightforward:
- Use browser `navigator.mediaDevices.getUserMedia({ video: true })`
- "Take Photo" button → camera preview → capture → save as base64
- ~100 lines of code, 2-3 hours effort
- Photo stored in SQLite with test result, included in PDF export

---

## BRAINSTORM: SOW-063 - PDF Export

### The Goal

Generate a professional PDF report from any test result that can be:
- Saved to USB drive
- Downloaded via browser
- Printed (A4 format)
- Shared/archived

### PDF Generation Approaches

| Approach | Pros | Cons | Complexity |
|----------|------|------|------------|
| **Puppeteer (server-side)** | Same as screen, charts work, WYSIWYG | 60MB install, 2-3s generation | Medium |
| **Browser print-to-PDF** | No server deps, user triggers | Can't auto-save to USB, needs user action | Low |
| **ReportLab (Python)** | Pure Python, no browser | Must rebuild layout manually, charts tricky | High |
| **jsPDF (client-side)** | No server deps | Charts don't render well, manual layout | High |
| **WeasyPrint (Python)** | HTML→PDF, good CSS support | Needs HTML template, separate from React | Medium |
| **react-pdf** | React components for PDF | Different component tree, duplication | High |

### Recommendation: Hybrid Approach

**Primary: Browser Print CSS + Print button**
- Add `@media print` stylesheet to Results page
- "Export PDF" button triggers `window.print()`
- User saves via browser print dialog
- Zero server dependencies
- Works immediately

**Future Enhancement: Puppeteer for USB Export**
- Backend endpoint renders Results page headlessly
- Saves PDF directly to USB
- Triggered by "Save to USB" button
- Better for automated/batch workflows

### Print Stylesheet Considerations

```css
@media print {
  /* Hide interactive elements */
  .footer-buttons,
  .edit-icons,
  .back-button { display: none; }

  /* Force page breaks */
  .plot-section { page-break-inside: avoid; }
  .failure-analysis { page-break-before: always; }

  /* Ensure colors print */
  .pass-banner {
    background: #22c55e !important;
    -webkit-print-color-adjust: exact;
  }
  .fail-banner {
    background: #ef4444 !important;
    -webkit-print-color-adjust: exact;
  }

  /* A4 sizing */
  @page {
    size: A4;
    margin: 15mm;
  }

  /* Scale plots to fit */
  .plot-container {
    width: 100%;
    height: auto;
  }
}
```

### PDF Content (should match screen)

Same 15 sections as SOW-062:
1. PASS/FAIL Banner
2. Header Info (Asset, Date, Duration)
3. Key Metrics Cards
4. Event Timeline
5. Throughput Plot
6. Port Details Table
7. Packet Loss Plot
8. Latency Plot
9. Latency Histogram
10. Jitter Plot (if applicable)
11. Traffic-Specific Plots (if applicable)
12. Failure Analysis (if applicable)
13. Event Log
14. Notes
15. ~~Footer~~ (hidden in print)

### PDF Header/Footer (print only)

```
┌─────────────────────────────────────────────────────────────────┐
│ NETWORKTESTER REPORT                        Page 1 of 3        │
│ Generated: 2026-01-14 15:30:00              Asset: ROV-042     │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│                      [Page Content]                             │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│ Session: abc-123-def                        CONFIDENTIAL        │
└─────────────────────────────────────────────────────────────────┘
```

### USB Export Flow (Future - Puppeteer)

```
User clicks "Save to USB"
    │
    ▼
Frontend: POST /api/v1/export/pdf/{session_id}
    │
    ▼
Backend:
  1. Check USB mounted at /media/usb
  2. Launch Puppeteer headless
  3. Navigate to http://localhost:3000/results?session_id=xxx&print=true
  4. Wait for page load
  5. Generate PDF
  6. Save to /media/usb/NetworkTester_ROV-042_2026-01-14.pdf
  7. Return { success: true, filename: "..." }
    │
    ▼
Frontend: Show "Saved to USB: NetworkTester_ROV-042_2026-01-14.pdf"
```

### Chart Rendering in PDF

Charts (using recharts) should render fine because:
- recharts uses SVG, which prints well
- SVG is vector, scales to any resolution
- Colors preserved with `-webkit-print-color-adjust: exact`

Test needed: Verify all 8 plot types render correctly when printed.

### Implementation Phases

**Phase 1: Print CSS (SOW-063)**
- Add @media print stylesheet
- Hide interactive elements
- Ensure charts render
- Add "Export PDF" button that calls window.print()
- Test all plot types print correctly

**Phase 2: USB Export (SOW-064 - Future)**
- Install Puppeteer on Pi
- Create backend endpoint
- Detect USB mount
- Generate and save PDF
- Add "Save to USB" button

### Decisions Made

1. **File naming**: `NetworkTester_{AssetID}_{Date}.pdf` ✓
2. **Page size**: A4 always ✓
3. **Orientation**: Portrait (easier scrolling, consistent with screen) ✓

---

## Current State

### What Exists
- `/pages/TestResults/index.tsx` - Results display page (235 lines)
- Components: SummaryPanel, ChannelActivityChart, EventMarker, BidirectionalAnalysisPanel, HeadroomAnalysisPanel
- `/routes/history.py` - History API with filtering & pagination
- `/routes/export.py` - USB export (JSON/CSV)
- `/services/results_storage.py` - **SQLite database storage!**
  - Location: `/var/lib/networktester/results.db`
  - Default retention: 30 days
  - Stores: test_type, started_at, completed_at, status, overall_result, config, port_results

### Screen Info
- **Resolution: 1920x1080** (Full HD)
- Touchscreen display
- Chromium in kiosk mode

### Current Limitations
1. **Results page uses `location.state`** - data passed via router, NOT fetched from DB
2. **History API exists but UI doesn't use it** - no history browser in frontend
3. **No PDF generation** - only JSON/CSV export to USB
4. **Scrolling not touch-optimized** - standard web scrolling
5. **Results lost on navigation** - if you go back, results are gone

---

## Requirements (Draft)

### R1: Results Page Redesign
- [ ] Optimize for 1920x1080 kiosk display
- [ ] Touch-friendly scrolling (large touch targets)
- [ ] Clear visual hierarchy
- [ ] Support all test types (Load, Production, Interference, Network Scan)

### R2: PDF Generation
- [ ] Generate PDF from any test result
- [ ] Include all metrics, charts, pass/fail status
- [ ] Professional layout suitable for reports
- [ ] Save to USB or download

### R3: Test Persistence
- [ ] Save EVERY test result automatically
- [ ] Store on Pi local storage (SD card)
- [ ] Include full metrics, config, timestamps
- [ ] Reasonable retention (last N tests or last X days)

### R4: History Browser
- [ ] List all saved tests with date/time/type/status
- [ ] Filter by test type, date range, pass/fail
- [ ] Quick preview before full view
- [ ] Delete old tests option

---

## Brainstorm Ideas

### Results Page Layout Ideas
- **Full-width header**: Test type icon, timestamp, PASS/FAIL badge (large, touch-friendly)
- **Scrollable content area**: Uses momentum scrolling (`-webkit-overflow-scrolling: touch`)
- **Sticky action bar**: Export PDF, Back button always visible at bottom
- **Card-based sections**: Summary, Per-Channel, Timeline events in collapsible cards
- **Large touch targets**: Min 48px height for all interactive elements

### PDF Generation Approach
**Recommended: Browser Print-to-PDF via Puppeteer (server-side)**
- Pros: Uses same React components, WYSIWYG, charts render correctly
- Cons: Needs Puppeteer installed on Pi (60MB), 2-3 sec generation time

**Alternative Options:**
- **ReportLab (Python)**: Pure Python, no browser needed, but must recreate layout manually
- **jsPDF (client-side)**: No server deps, but charts tricky, limited styling
- **WeasyPrint (Python)**: HTML to PDF, needs HTML template separate from React

**Recommendation**: Puppeteer - consistent with existing UI, charts "just work"

### Storage Strategy
**Current: SQLite at `/var/lib/networktester/results.db`** - KEEP THIS
- 30-day retention is reasonable (adjustable via config)
- Storage estimate: ~50KB per test × 100 tests/day = 5MB/day = 150MB/month
- SD card has plenty of space

**Verify all test types save:** (VERIFIED 2026-01-14)
- Load Test: ✓ (`load_test.py:466` calls `get_results_storage()`)
- Production Test: ✓ (`production_test.py:152` calls `get_results_storage()`)
- Interference Test: ✓ (`interference.py:320` calls `get_results_storage()`)
- Network Scan: ✗ **NOT SAVING** (`devices.py` has no results_storage import)

**Enhancement ideas:**
- Add "starred" flag to protect important tests from auto-cleanup
- Export all to USB as backup option

### History UI Ideas
**Results Index Page Design:**
- Touch-friendly list (min 60px row height)
- Swipe gestures: swipe left to delete, swipe right to star/protect
- Pull-to-refresh pattern
- Infinite scroll (load more on scroll) OR pagination buttons (touch-easier)
- Filter chips at top: [All] [Load] [Prod] [Scan] | [All] [Pass] [Fail]
- Quick summary in row: test type icon, date/time, key metric, pass/fail badge

---

## Questions to Resolve

1. ~~What screen size/resolution are we targeting?~~ **ANSWERED: 1920x1080 Full HD**
2. ~~How many tests should we retain?~~ **ANSWERED: Keep 30 days, add "starred" protection for important tests**
3. ~~PDF library choice?~~ **ANSWERED: Puppeteer (server-side) - uses same React components, charts work**
4. ~~Where to store?~~ **ANSWERED: SQLite at /var/lib/networktester/results.db**
5. ~~Should history be a separate page or integrated into results?~~ **ANSWERED: Separate "Results Index" page from Main Menu**
6. ~~Verify all test types are being saved~~ **VERIFIED: Load/Prod/Interference save. Network Scan does NOT save (low priority)**

---

## Notes

### Discussion 2026-01-14

**User Direction:**

1. **Main Menu Changes:**
   - Move Settings button back to footer (was there before)
   - 4th main button becomes "Results"
   - Direct access to results without going through Load Test first

2. **Results Flow:**
   ```
   Main Menu
      ├── Load Test      → [run test] → Results Page (by session_id)
      ├── Network Scan   → [run test] → Results Page
      ├── Interference   → [run test] → Results Page
      ├── Production     → [run test] → Results Page
      └── Results ←NEW   → Results Index (list all tests)
                              └── Click test → Same Results Page
   ```

3. **Key Insight:**
   - Results Index = NEW page (list of all tests with date/type/status)
   - Results Page = EXISTING page (reused, but fetch by session_id from API)
   - One results page for everything, just different entry points

**Architecture:**
```
┌─────────────────────────────────────────────────────────────┐
│                      MAIN MENU                               │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│  │  Load    │ │ Network  │ │Interfere │ │ Results  │       │
│  │  Test    │ │  Scan    │ │   Test   │ │  Index   │       │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘       │
│                                              [⚙ Settings]   │
└─────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
┌─────────────────────────────────────────────────────────────┐
│                    RESULTS INDEX (NEW)                       │
│  ┌─────────────────────────────────────────────────────────┐│
│  │ Filter: [All Types ▼] [All Results ▼] [Date Range]     ││
│  └─────────────────────────────────────────────────────────┘│
│  ┌─────────────────────────────────────────────────────────┐│
│  │ 📊 Load Test      2026-01-14 15:23   955 Mbps    ✓ PASS ││
│  │ 📊 Load Test      2026-01-14 14:10   932 Mbps    ✓ PASS ││
│  │ 🔧 Production     2026-01-14 12:45   CH1-4       ✓ PASS ││
│  │ 📡 Network Scan   2026-01-14 10:30   8 devices   ✓ DONE ││
│  │ 📊 Load Test      2026-01-13 16:22   850 Mbps    ✗ FAIL ││
│  └─────────────────────────────────────────────────────────┘│
│  [← Back]                                    [Page 1 of 5]  │
└─────────────────────────────────────────────────────────────┘
                                   │
                              Click test
                                   ▼
┌─────────────────────────────────────────────────────────────┐
│              RESULTS PAGE (existing, enhanced)               │
│  - Fetches from API by session_id                           │
│  - Same page whether from test completion OR from index     │
│  - Add [Export PDF] button                                  │
│  - Add [← Back to Index] when coming from index             │
└─────────────────────────────────────────────────────────────┘
```

**TODO (Later):**
- [ ] Move Settings to footer on Main Menu
- [ ] Add "Results" as 4th main button
- [ ] Create Results Index page
- [ ] Modify Results Page to fetch by session_id
- [ ] Add PDF export button

---

## Implementation Plan (When Ready)

### Phase 1: Data Foundation (Backend)
1. **Verify storage**: Confirm all 4 test types save to SQLite
2. **Add history API endpoint**: `/api/v1/history/{session_id}` for fetching single result
3. **Test the history API**: Ensure it returns all required data for results page

### Phase 2: Results Page Refactor (UI)
1. **Add session_id param support**: Results page accepts `?session_id=xxx` or from location.state
2. **Fetch from API**: When session_id provided, fetch from history API instead of location.state
3. **Touch optimization**: Momentum scrolling, larger touch targets
4. **Back navigation**: Detect entry point, show "Back to Index" or "Back to Test"

### Phase 3: Results Index Page (UI)
1. **Create new page**: `/results` route → ResultsIndex component
2. **List view**: Fetch from history API with pagination
3. **Filters**: Test type chips, pass/fail toggle
4. **Row click**: Navigate to Results page with session_id

### Phase 4: Main Menu Changes (UI)
1. **Move Settings**: Settings button → footer
2. **Add Results button**: 4th main button → navigates to Results Index
3. **Update icons**: Ensure consistent iconography

### Phase 5: PDF Export
1. **Install Puppeteer**: On kiosk Pi (or use lightweight alternative)
2. **Create print stylesheet**: Optimize results page for A4 PDF
3. **Add backend endpoint**: `/api/v1/export/pdf/{session_id}`
4. **Add UI button**: "Export PDF" on results page

### Estimated Effort
| Phase | Complexity | Est. Work |
|-------|------------|-----------|
| 1 - Data Foundation | Low | 1-2 hours |
| 2 - Results Refactor | Medium | 2-3 hours |
| 3 - Results Index | Medium | 3-4 hours |
| 4 - Main Menu | Low | 1 hour |
| 5 - PDF Export | Medium-High | 3-4 hours |
| **Total** | | **~12 hours**

