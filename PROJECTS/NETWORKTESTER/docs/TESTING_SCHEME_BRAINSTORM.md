# Network Tester - Testing Scheme Brainstorm

## Context

**Physical Setup:**
```
┌─────────────────────────────────────────────────────────────────────────┐
│                                                                          │
│   KIOSK PI (Controller)              AGENT PI (Juicebox Emulator)       │
│   ┌─────────────────────┐            ┌─────────────────────┐            │
│   │  Screen + GUI       │            │  Headless           │            │
│   │                     │            │                     │            │
│   │  eth0 ─────────────────────────────► eth0              │            │
│   │  (10.42.0.50)       │  FIBER     │  (10.42.0.51)       │            │
│   │                     │  TETHER    │                     │            │
│   │  eth1 (10.42.0.54) ─┼───┐        │                     │            │
│   │  eth2 (10.42.0.52) ─┼───┼─ USB   │                     │            │
│   │  eth3 (10.42.0.53) ─┼───┘  ETH   │                     │            │
│   │                     │  ADAPTERS  │                     │            │
│   └─────────────────────┘            └─────────────────────┘            │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

**Real Robot Network (what we're emulating/testing):**
```
Controller PC ◄──── Fiber Tether ────► Juicebox (switch) ──┬── Camera 10.42.0.11
(10.42.0.1)                                                ├── Camera 10.42.0.12
                                                           ├── Lidar  10.42.0.201
                                                           ├── UT     10.42.0.205
                                                           └── etc...
```

---

## Test Types

### 1. SYNTHETIC LOAD TEST (No real devices)
**Purpose:** Verify fiber tether can handle expected bandwidth from multiple devices

**How it works:**
- Kiosk Pi generates synthetic traffic simulating cameras, lidar, etc.
- Each USB-ETH adapter emulates different device types
- Agent Pi receives and logs everything
- After test, both Pis compare notes

**Traffic profiles to emulate:**
| Device Type | Bandwidth | Protocol | Characteristics |
|-------------|-----------|----------|-----------------|
| HD Camera (RTSP 554) | ~5-10 Mbps | UDP | Continuous stream |
| 4K Camera (RTSP 8554) | ~25-35 Mbps | UDP | Continuous stream |
| Lidar (Velodyne 2368) | ~100 Mbps | UDP | Bursty point clouds |
| Lidar (Livox 56300) | ~50 Mbps | UDP | Continuous |
| UT Module | ~1 Mbps | TCP | Small packets |
| Control traffic | ~0.5 Mbps | TCP | Latency-sensitive |

**Failure detection:**
- [ ] Packet loss > threshold
- [ ] Bandwidth below expected
- [ ] Latency spikes
- [ ] Jitter exceeds threshold

**Results:**
- Both Pis log sent/received packets with timestamps
- Post-test comparison shows:
  - Packets sent vs received
  - Missing packet IDs
  - Latency distribution
  - Throughput over time graph

---

### 2. LIVE DEVICE DETECTION TEST
**Purpose:** Discover what's actually connected and verify connectivity

**How it works:**
- Scan the 10.42.0.x network for known device IPs
- For each discovered device, run appropriate tests:
  - Cameras: Check RTSP stream availability
  - Lidar: Check data port responding
  - TCP-Serial: Check port connectivity
- Display results on kiosk screen

**Device discovery checklist:**
```
[ ] 10.42.0.1   Controller PC
[ ] 10.42.0.10  Robot TCP-RS485
[ ] 10.42.0.11  Front Camera      → Test RTSP 554/8554
[ ] 10.42.0.12  Payload Camera    → Test RTSP
[ ] 10.42.0.13  Rear Camera       → Test RTSP
[ ] 10.42.0.20  Auxiliary TCP-Serial
[ ] 10.42.0.100 Magneto
[ ] 10.42.0.111 Scope 4K Femto
[ ] 10.42.0.201 Argus Lidar       → Test port 2368/56300
[ ] 10.42.0.202 Argus TCP2Serial
[ ] 10.42.0.205 Sonobotics UT
[ ] 10.42.0.206 Thornetix UT      → Test port 3134
```

**Output:**
- Visual grid showing each expected device
- Green = responding, Red = not found, Yellow = partial (ping OK, port fail)

---

### 3. ACTIVE SYSTEM STRESS TEST (Piggyback mode)
**Purpose:** Test if network can handle additional load while robot is operating

**Scenario:** Robot is connected and being controlled. We inject extra traffic to find breaking point.

**How it works:**
1. User connects tester in parallel with live robot system
2. Tester monitors baseline traffic (passive mode)
3. User triggers stress test
4. Tester gradually injects additional traffic
5. User operates robot and reports if control degrades
6. Tester records at what bandwidth level problems started

**Stress levels:**
- Level 1: +10% baseline traffic
- Level 2: +25% baseline traffic
- Level 3: +50% baseline traffic
- Level 4: +100% baseline traffic (double)
- Level 5: Max flood

**User feedback integration:**
- Button on kiosk: "Robot feels sluggish"
- Button: "Video is choppy"
- Button: "Control lost"
- These events get logged with timestamp and current stress level

---

### 4. PRODUCTION LINE TEST (Port verification)
**Purpose:** Fresh robot from production - verify all ports are wired correctly

**Scenario:** New robot, no controller, just need to verify each port on the juicebox/tether is connected and working.

**How it works:**
1. Connect tester to each port one at a time (or all at once via USB-ETH adapters)
2. For each port:
   - Link detection (cable connected?)
   - Speed detection (100M/1G?)
   - Loopback test if possible
   - Assign expected device IP, verify routing

**Test sequence:**
```
Port 1: [ ] Link UP  [ ] 1Gbps  [ ] Ping OK  [ ] Expected: Camera
Port 2: [ ] Link UP  [ ] 1Gbps  [ ] Ping OK  [ ] Expected: Lidar
Port 3: [ ] Link UP  [ ] 100Mbps [ ] Ping OK [ ] Expected: UT Module
...
```

**Pass/Fail criteria:**
- All ports show link
- All ports achieve expected speed
- All ports can route to controller IP

---

## Data Flow & Logging

### During Test
```
KIOSK PI                              AGENT PI
─────────                             ─────────
Generate traffic ──────────────────►  Receive & log
Log sent packets                      Log received packets
with timestamps                       with timestamps
     │                                      │
     │         Test Complete                │
     │◄─────────────────────────────────────┤
     │         Share logs via SSH           │
     ▼                                      │
Compare logs                                │
Calculate metrics                           │
Display results ◄───────────────────────────┘
```

### Log Format (both sides)
```json
{
  "test_id": "uuid",
  "timestamp": "2024-01-07T10:30:00Z",
  "packets": [
    {"seq": 1, "time": 1704621000.001, "size": 1400, "src": "10.42.0.52", "dst": "10.42.0.51"},
    {"seq": 2, "time": 1704621000.002, "size": 1400, "src": "10.42.0.52", "dst": "10.42.0.51"},
    ...
  ],
  "summary": {
    "total_sent": 100000,
    "total_bytes": 140000000,
    "duration_sec": 10.5
  }
}
```

---

## UI/UX Concepts for Kiosk

### Main Menu
```
┌─────────────────────────────────────────────────────────────────┐
│                     NETWORK TESTER v1.0                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│   ┌─────────────────┐    ┌─────────────────┐                   │
│   │                 │    │                 │                   │
│   │  SYNTHETIC      │    │  DEVICE         │                   │
│   │  LOAD TEST      │    │  DETECTION      │                   │
│   │                 │    │                 │                   │
│   └─────────────────┘    └─────────────────┘                   │
│                                                                 │
│   ┌─────────────────┐    ┌─────────────────┐                   │
│   │                 │    │                 │                   │
│   │  STRESS TEST    │    │  PRODUCTION     │                   │
│   │  (LIVE SYSTEM)  │    │  LINE TEST      │                   │
│   │                 │    │                 │                   │
│   └─────────────────┘    └─────────────────┘                   │
│                                                                 │
│   Agent Status: ● CONNECTED (10.42.0.51)     [Settings]        │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### Synthetic Load Test Screen
```
┌─────────────────────────────────────────────────────────────────┐
│  ◄ BACK              SYNTHETIC LOAD TEST                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Traffic Profile:  [Dropdown: Camera Array / Full Robot / Custom]
│                                                                 │
│  Duration: [30 sec ▼]     Target Bandwidth: [500 Mbps ▼]       │
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  LIVE METRICS                                           │   │
│  │                                                         │   │
│  │  Throughput:  ████████████░░░░  456 / 500 Mbps         │   │
│  │  Packet Loss: ░░░░░░░░░░░░░░░░  0.02%                  │   │
│  │  Latency:     ████░░░░░░░░░░░░  2.3ms avg              │   │
│  │  Jitter:      ██░░░░░░░░░░░░░░  0.8ms                  │   │
│  │                                                         │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
│            ┌──────────────────────────────┐                    │
│            │        START TEST            │                    │
│            └──────────────────────────────┘                    │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### Device Detection Screen
```
┌─────────────────────────────────────────────────────────────────┐
│  ◄ BACK              DEVICE DETECTION                           │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐              │
│  │ ✓ GREEN │ │ ✓ GREEN │ │ ✗ RED   │ │ ? SCAN  │              │
│  │ Camera 1│ │ Camera 2│ │ Camera 3│ │ Lidar   │              │
│  │ .11     │ │ .12     │ │ .13     │ │ .201    │              │
│  │ RTSP OK │ │ RTSP OK │ │ NO PING │ │ ...     │              │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘              │
│                                                                 │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐              │
│  │ ✓ GREEN │ │ ⚠ YELLOW│ │ ✓ GREEN │ │ ✓ GREEN │              │
│  │ Magneto │ │ Femto   │ │ UT Sono │ │ UT Thor │              │
│  │ .100    │ │ .111    │ │ .205    │ │ .206    │              │
│  │ PING OK │ │ PORT ERR│ │ TCP OK  │ │ 3134 OK │              │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘              │
│                                                                 │
│       [SCAN ALL]              [TEST SELECTED]                   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### Production Line Test Screen
```
┌─────────────────────────────────────────────────────────────────┐
│  ◄ BACK            PRODUCTION LINE TEST                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Robot Serial: [________________]     [Load Config ▼]           │
│                                                                 │
│  PORT STATUS:                                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ Port │ Link │ Speed  │ Ping │ Expected Device │ Status   │  │
│  ├──────┼──────┼────────┼──────┼─────────────────┼──────────┤  │
│  │  1   │  UP  │ 1 Gbps │  OK  │ Front Camera    │ ✓ PASS   │  │
│  │  2   │  UP  │ 1 Gbps │  OK  │ Payload Camera  │ ✓ PASS   │  │
│  │  3   │ DOWN │  ---   │ FAIL │ Rear Camera     │ ✗ FAIL   │  │
│  │  4   │  UP  │ 100Mbps│  OK  │ Lidar           │ ⚠ SPEED  │  │
│  │  5   │  UP  │ 1 Gbps │  OK  │ UT Module       │ ✓ PASS   │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                 │
│  RESULT:  2 PASS  │  1 FAIL  │  1 WARNING                      │
│                                                                 │
│       [RUN TEST]              [EXPORT REPORT]                   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## Technical Decisions

### 1. Traffic Generation - RTSP Emulation
**Decision:** Use `mediamtx` (lightweight RTSP server) + `ffmpeg` for stream generation

**Kiosk side (stream source):**
```bash
# Generate test pattern RTSP stream simulating a camera
ffmpeg -re -f lavfi -i testsrc=size=1920x1080:rate=30 \
       -f lavfi -i sine=frequency=1000:sample_rate=48000 \
       -c:v libx264 -preset ultrafast -tune zerolatency \
       -c:a aac -f rtsp rtsp://localhost:8554/camera1
```

**Agent side (stream receiver + frame counter):**
```bash
# Receive stream and count frames, detect drops
ffmpeg -i rtsp://10.42.0.52:8554/camera1 -f null - 2>&1 | grep frame
# Or use Python + OpenCV for precise frame counting
```

**Frame loss detection:**
- Embed frame number in video (burned-in timecode or SEI metadata)
- Receiver checks sequence, logs any gaps
- Report: "Sent 9000 frames, received 8847, lost 153 (1.7%)"

### 2. Results Exchange
**Decision:** REST API on Agent

Agent runs a lightweight FastAPI service:
```
POST /api/test/start     - Start receiving/logging
POST /api/test/stop      - Stop and finalize logs
GET  /api/test/results   - Return collected metrics
GET  /api/health         - Agent status check
```

Benefits:
- Clean separation of concerns
- Easy to extend
- Can query agent status from GUI
- No SSH complexity during tests

### 3. Test Coordination Protocol
**Decision:** REST API (same as above)

Test flow:
```
KIOSK                                    AGENT
──────                                   ──────
POST /api/test/start ──────────────────► Start logging
     {"test_type": "rtsp", "duration": 30}

Generate RTSP streams ─────────────────► Receive & count frames
     (30 seconds)

POST /api/test/stop ───────────────────► Stop logging, calculate metrics

GET /api/test/results ─────────────────► Return frame counts, losses, etc
     ◄─────────────────────────────────  {"sent": 9000, "received": 8847, ...}

Display results
```

### 4. Device Detection
**Decision:** Auto-detect only, no config files

Scan approach:
```python
KNOWN_DEVICES = {
    "10.42.0.1": {"name": "Controller PC", "tests": ["ping"]},
    "10.42.0.11": {"name": "Front Camera", "tests": ["ping", "rtsp:554", "rtsp:8554"]},
    "10.42.0.12": {"name": "Payload Camera", "tests": ["ping", "rtsp:554"]},
    "10.42.0.13": {"name": "Rear Camera", "tests": ["ping", "rtsp:554"]},
    "10.42.0.100": {"name": "Magneto", "tests": ["ping"]},
    "10.42.0.201": {"name": "Argus Lidar", "tests": ["ping", "udp:2368", "udp:56300"]},
    "10.42.0.206": {"name": "Thornetix UT", "tests": ["ping", "tcp:3134"]},
    # ... etc
}

# Scan all known IPs, report what responds
# Also scan for unknown devices in range
```

---

## RTSP Test Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│  KIOSK PI (Emulating cameras)                                           │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │  mediamtx (RTSP server)                                          │  │
│  │  ├── rtsp://10.42.0.52:8554/camera1  (eth2, ns-eth2)            │  │
│  │  ├── rtsp://10.42.0.53:8554/camera2  (eth3, ns-eth3)            │  │
│  │  └── rtsp://10.42.0.54:8554/camera3  (eth1, ns-eth1)            │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                          │                                              │
│                          │ RTSP streams (UDP/TCP)                       │
│                          ▼                                              │
│  ════════════════════════════════════════════════════════════════════  │
│                     FIBER TETHER                                        │
│  ════════════════════════════════════════════════════════════════════  │
│                          │                                              │
│                          ▼                                              │
│  AGENT PI (Emulating juicebox/controller)                              │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │  Frame Counter Service                                           │  │
│  │  ├── Connects to each RTSP stream                                │  │
│  │  ├── Counts frames received                                      │  │
│  │  ├── Detects sequence gaps                                       │  │
│  │  └── Reports via REST API                                        │  │
│  └──────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Frame Loss Detection Methods

### Method 1: Burned-in Frame Counter
- ffmpeg burns frame number into video
- Receiver uses OCR or pattern matching to read it
- Simple but CPU intensive

### Method 2: RTP Sequence Numbers
- RTSP uses RTP which has sequence numbers
- Parse RTP headers to detect gaps
- More accurate, lower overhead

### Method 3: Custom Frame Metadata
- Embed frame ID in H.264 SEI NAL units
- Receiver extracts and checks sequence
- Most accurate, requires custom code

**Recommendation:** Start with RTP sequence numbers (Method 2) - it's what the protocol is designed for.

---

## Next Steps

1. [x] Decide on traffic generation approach - mediamtx + ffmpeg
2. [x] Design agent-side service - FastAPI REST API
3. [x] Design communication protocol - REST
4. [x] Device detection - auto-detect with known device list
5. [ ] Install mediamtx on Kiosk Pi
6. [ ] Build frame counter service for Agent Pi
7. [ ] Build REST API on Agent Pi
8. [ ] Build basic GUI for Kiosk Pi
9. [ ] Integration testing
