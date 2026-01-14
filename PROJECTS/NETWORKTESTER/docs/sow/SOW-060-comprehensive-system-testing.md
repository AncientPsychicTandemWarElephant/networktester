# SOW-060: Comprehensive System Testing & Validation

## Document Control
| Field | Value |
|-------|-------|
| SOW ID | SOW-060 |
| Title | Comprehensive System Testing & Validation |
| Version | 1.1 |
| Status | DRAFT |
| Created | 2026-01-14 |
| Last Modified | 2026-01-14 |
| Author | Claude Agent |
| Priority | P0 - Critical |
| Estimated Effort | 6-8 hours execution |

### Revision History
| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-14 | Claude Agent | Initial creation |
| 1.1 | 2026-01-14 | Claude Agent | Fixed duration limits (5s-3600s), added missing test suites, added terminology, improved measurement steps |

---

## 1. Overview

### 1.1 Purpose
Execute comprehensive end-to-end testing of the NetworkTester application covering all UI workflows, API endpoints, edge cases, error handling, and performance characteristics. Each test will be executed, validated for correctness, and results verified.

### 1.2 Scope
- All 7 UI pages and their workflows
- All 25+ API endpoints
- All 19 traffic types/profiles
- Edge cases and boundary conditions
- Error recovery scenarios
- Performance and stress testing
- Concurrent operation testing

### 1.3 Testing Philosophy
```
┌─────────────────────────────────────────────────────────────────┐
│                    THREE-PHASE VALIDATION                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  Phase 1: TEST VALIDATION                                        │
│  ├─ Verify test setup is correct                                │
│  ├─ Confirm preconditions are met                               │
│  └─ Validate test actually exercises intended code path         │
│                                                                  │
│  Phase 2: EXECUTION VALIDATION                                   │
│  ├─ Monitor test execution in real-time                         │
│  ├─ Capture logs, metrics, and artifacts                        │
│  └─ Verify expected behaviors occur during execution            │
│                                                                  │
│  Phase 3: RESULT VALIDATION                                      │
│  ├─ Verify result matches expected outcome                      │
│  ├─ Cross-reference with logs and metrics                       │
│  └─ Confirm no side effects or regressions                      │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 2. Test Environment

### 2.1 Hardware Configuration
| Component | Device | IP Address | Role |
|-----------|--------|------------|------|
| Controller | RPI4 (NickPi) | 10.0.0.40 | Kiosk UI + Backend |
| Agent | RPI5 (NickPiHeadless) | 10.0.0.41 / 10.42.0.51 | Traffic target |
| Test Network | USB-ETH adapters | 10.42.0.50-54 | Multi-channel testing |

### 2.2 Software Prerequisites
```bash
# Controller (10.0.0.40)
- kiosk-ui running on port 3000
- kiosk-backend running on port 3001
- chromium in kiosk mode

# Agent (10.0.0.41)
- agent API running on port 8080
- iperf3 available
- UDP buffers configured (8MB rmem_max)
```

### 2.3 Pre-Test Checklist
| # | Check | Command | Expected |
|---|-------|---------|----------|
| ENV-1 | Controller UI accessible | `curl -s http://${CONTROLLER_IP}:3000` | HTML response |
| ENV-2 | Backend API healthy | `curl -s http://${CONTROLLER_IP}:3001/api/v1/health` | `{"status":"ok"}` |
| ENV-3 | Agent API healthy | `curl -s http://${AGENT_IP}:8080/api/v1/health` | `{"status":"ok"}` |
| ENV-4 | Network connectivity | `ping -c 3 ${AGENT_IP}` | 0% loss |
| ENV-5 | UDP buffers configured | `ssh agent cat /proc/sys/net/core/rmem_max` | ≥8388608 |
| ENV-6 | No stale processes | `ssh agent pgrep iperf3` | Empty (no running) |

### 2.4 Environment Variables
```bash
# Set these before running tests (defaults shown)
export CONTROLLER_IP=${CONTROLLER_IP:-10.0.0.40}
export AGENT_IP=${AGENT_IP:-10.42.0.51}
export AGENT_MGMT_IP=${AGENT_MGMT_IP:-10.0.0.41}
```

### 2.5 Terminology
| Term | Usage | Example |
|------|-------|---------|
| port1, port2, ... | API request port identifiers | `"ports": ["port1"]` |
| CH 1, CH 2, ... | UI display channel names | Channel selection checkboxes |
| eth1, eth2, ... | Linux network interface names | System-level configuration |

---

## 3. Test Execution Methodology

### 3.1 Test Case Template
Each test follows this structure:

```
┌─────────────────────────────────────────────────────────────────┐
│ TEST ID: [Category]-[Number]                                     │
│ Title: [Descriptive name]                                        │
│ Priority: P0/P1/P2/P3                                           │
├─────────────────────────────────────────────────────────────────┤
│ PRECONDITIONS:                                                   │
│ • [Required state before test]                                  │
│ • [Dependencies]                                                │
├─────────────────────────────────────────────────────────────────┤
│ TEST VALIDATION (Phase 1):                                       │
│ □ Preconditions verified                                        │
│ □ Test inputs prepared                                          │
│ □ Expected outcome documented                                   │
├─────────────────────────────────────────────────────────────────┤
│ EXECUTION STEPS:                                                 │
│ 1. [Action]                                                     │
│ 2. [Action]                                                     │
│ 3. [Observation point]                                          │
├─────────────────────────────────────────────────────────────────┤
│ EXECUTION VALIDATION (Phase 2):                                  │
│ □ Step N produced expected intermediate result                  │
│ □ Logs show expected entries                                    │
│ □ No errors during execution                                    │
├─────────────────────────────────────────────────────────────────┤
│ EXPECTED RESULT:                                                 │
│ • [Specific measurable outcome]                                 │
├─────────────────────────────────────────────────────────────────┤
│ RESULT VALIDATION (Phase 3):                                     │
│ □ Result matches expected                                       │
│ □ Logs confirm correct behavior                                 │
│ □ No side effects observed                                      │
│ □ System state clean after test                                 │
├─────────────────────────────────────────────────────────────────┤
│ ACTUAL RESULT: [To be filled during execution]                  │
│ STATUS: PASS / FAIL / BLOCKED / SKIP                            │
│ NOTES: [Observations, issues, anomalies]                        │
└─────────────────────────────────────────────────────────────────┘
```

### 3.2 Validation Evidence Collection
For each test, collect:
1. **Screenshots** - UI state before/during/after
2. **API Logs** - Backend and Agent logs during test
3. **Network Captures** - tcpdump for traffic validation tests
4. **Metrics** - Throughput, latency, packet counts
5. **Timestamps** - Precise timing of events

### 3.3 Pass/Fail Criteria
| Verdict | Criteria |
|---------|----------|
| **PASS** | All three validation phases succeed, result matches expected |
| **FAIL** | Any validation phase fails, result doesn't match expected |
| **BLOCKED** | Cannot execute due to environment/dependency issue |
| **SKIP** | Intentionally skipped (with documented reason) |

---

## 4. Test Suites

### 4.1 Suite A: Load Test Workflows (20 tests)

#### A.1 Basic Load Test Operations

**TEST A.1.1: Start Basic TCP Test**
| Field | Value |
|-------|-------|
| Priority | P0 |
| Preconditions | No tests running, Agent healthy |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ UI shows "Configure" state □ Channel 1 available □ Agent responding |
| Execution | 1. Navigate to Load Test page 2. Select Channel 1 3. Set duration=10s, traffic=bulk-tcp 4. Click Start 5. Wait for completion |
| Execution Validation | □ UI transitions to "Running" state □ Throughput plot updates □ Progress bar advances □ Backend logs show test start |
| Result Validation | □ Test completes without error □ Results displayed □ Throughput > 0 Mbps □ Agent logs show iperf3 session |

**TEST A.1.2: Multi-Channel Test (3 channels)**
| Field | Value |
|-------|-------|
| Priority | P0 |
| Preconditions | Channels 1-3 configured and connected |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ All 3 channels show "connected" □ No other tests running |
| Execution | 1. Select Channels 1, 2, 3 2. Set duration=15s, traffic=bulk-tcp 3. Click Start 4. Monitor all channel metrics |
| Execution Validation | □ All 3 channels show activity □ Independent throughput values □ No cross-channel interference |
| Result Validation | □ All channels report results □ Total throughput ~300 Mbps (3x100) □ No channel failures |

**TEST A.1.3: Maximum Duration Test (3600s / 1 hour)**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | System idle, sufficient time available (skip if time-constrained) |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Duration field accepts 3600 □ No timeout warnings □ API allows up to 3600s |
| Execution | 1. Set duration=3600s (or 300s for abbreviated test) 2. Start test 3. Monitor periodically 4. Check memory usage every 5 min |
| Execution Validation | □ Test runs continuously □ No UI freezes □ Memory stable □ Logs continuous |
| Result Validation | □ Completes at expected duration □ Full results available □ No memory leak |

**Note:** API maximum is 3600s (1 hour). For time-constrained testing, 300s is acceptable to verify long-duration stability.

**TEST A.1.4: Minimum Duration Test (5s)**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | System idle |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Duration field accepts 5 □ API minimum is 5 seconds |
| Execution | 1. Set duration=5s 2. Start test 3. Observe quick completion |
| Execution Validation | □ Test starts and stops quickly □ Data captured |
| Result Validation | □ Results show brief test □ Metrics present |

**TEST A.1.5: Stop Test Mid-Execution**
| Field | Value |
|-------|-------|
| Priority | P0 |
| Preconditions | None |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Stop button visible during test |
| Execution | 1. Start 30s test 2. Wait 10s 3. Click Stop 4. Observe cleanup |
| Execution Validation | □ Stop acknowledged □ UI transitions to stopped state □ Backend receives stop command |
| Result Validation | □ Partial results available □ No zombie processes □ Agent iperf3 terminated □ Can start new test immediately |

#### A.2 Traffic Type Tests

**TEST A.2.1: Video 4K60 Traffic**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | Agent video validator available |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ video-4k60 profile selectable □ Agent has FFmpeg |
| Execution | 1. Select traffic type: video-4k60 2. Duration: 10s 3. Start test |
| Execution Validation | □ Video stream initiated □ ~25 Mbps throughput □ Validator receiving |
| Result Validation | □ Video validation metrics present □ Frame analysis complete □ Status reflects quality |

**TEST A.2.2: Lidar VLP-16 Traffic**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | UDP buffers configured on agent |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ lidar-vlp16 profile available □ Port 5230-5239 free |
| Execution | 1. Select traffic type: lidar-vlp16 2. Duration: 10s 3. Start test |
| Execution Validation | □ UDP packets flowing □ ~6.4 Mbps rate □ Rotation patterns detected |
| Result Validation | □ Packet loss < 0.5% □ Rotation count accurate □ OoO packets minimal |

**TEST A.2.3: Lidar MID-360 Traffic (High Bandwidth)**
| Field | Value |
|-------|-------|
| Priority | P0 |
| Preconditions | UDP rmem_max ≥ 8MB on agent |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ lidar-mid360 profile available □ Buffer check: `cat /proc/sys/net/core/rmem_max` ≥ 8388608 |
| Execution | 1. Select traffic type: lidar-mid360 2. Duration: 10s 3. Start test |
| Execution Validation | □ ~25 Mbps sustained □ No buffer overflow warnings |
| Result Validation | □ Packet loss < 1.5% □ Scan loss < 1% □ All rotations complete |

**TEST A.2.4: RS485 Serial Traffic**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | RS485 responder available on agent |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ rs485-standard profile available □ Port 5220-5229 free |
| Execution | 1. Select traffic type: rs485-standard 2. Duration: 10s 3. Start test |
| Execution Validation | □ Command/response pairs exchanged □ Latency measured |
| Result Validation | □ Response rate reported □ Latency within spec □ No protocol errors |

**TEST A.2.5: Mixed Traffic Types (TCP + UDP)**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | Multiple channels available |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Can select different traffic per channel |
| Execution | 1. CH1: bulk-tcp 2. CH2: lidar-vlp16 3. Duration: 15s 4. Start |
| Execution Validation | □ Both traffic types running □ Independent metrics |
| Result Validation | □ TCP results valid □ Lidar results valid □ No interference |

**TEST A.2.6: Bidirectional TCP Traffic (bulk-tcp-bidir)**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | Agent supports bidirectional |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ bulk-tcp-bidir profile available |
| Execution | 1. Select traffic type: bulk-tcp-bidir 2. Duration: 10s 3. Start |
| Execution Validation | □ Traffic flows both directions □ Upload and download metrics |
| Result Validation | □ Both TX and RX throughput reported □ Aggregate ~200 Mbps |

**TEST A.2.7: Video 1080p Traffic (video-1080p60)**
| Field | Value |
|-------|-------|
| Priority | P2 |
| Preconditions | Agent video validator available |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ video-1080p60 profile available |
| Execution | 1. Select traffic type: video-1080p60 2. Duration: 10s 3. Start |
| Execution Validation | □ ~8 Mbps throughput □ Validator receiving |
| Result Validation | □ Video metrics present □ Lower bandwidth than 4K |

**TEST A.2.8: Lidar VLP-32 Traffic**
| Field | Value |
|-------|-------|
| Priority | P2 |
| Preconditions | UDP buffers configured |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ lidar-vlp32 profile available |
| Execution | 1. Select traffic type: lidar-vlp32 2. Duration: 10s 3. Start |
| Execution Validation | □ ~12.8 Mbps rate □ 80 packets/rotation |
| Result Validation | □ Packet loss < 0.5% □ Rotation patterns valid |

**TEST A.2.9: Lidar OS1-64 Traffic (High Bandwidth)**
| Field | Value |
|-------|-------|
| Priority | P2 |
| Preconditions | UDP rmem_max ≥ 8MB |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ lidar-os1-64 profile available |
| Execution | 1. Select traffic type: lidar-os1-64 2. Duration: 10s 3. Start |
| Execution Validation | □ ~38 Mbps rate □ 200 packets/rotation |
| Result Validation | □ Packet loss < 2.0% □ All rotations complete |

**TEST A.2.10: RS485 Fast Traffic**
| Field | Value |
|-------|-------|
| Priority | P2 |
| Preconditions | RS485 responder available |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ rs485-fast profile available |
| Execution | 1. Select traffic type: rs485-fast 2. Duration: 10s 3. Start |
| Execution Validation | □ Higher command rate than standard □ Latency measured |
| Result Validation | □ Response rate reported □ No protocol errors |

#### A.3 Profile & Timeline Tests

**TEST A.3.1: Use Preset Profile**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | Preset profiles exist |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Profile selector populated □ At least one preset available |
| Execution | 1. Open profile selector 2. Choose "Video Streaming" preset 3. Verify settings applied 4. Run test |
| Execution Validation | □ Correct traffic type loaded □ Correct duration □ Correct channels |
| Result Validation | □ Test uses preset configuration □ Results match expected profile |

**TEST A.3.2: Custom Profile with Timeline Events**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | Profile editor accessible |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Can create events □ Can set event times |
| Execution | 1. Create profile with events at 0s, 5s, 10s 2. Duration: 15s 3. Start test 4. Watch for event markers |
| Execution Validation | □ Events fire at correct times □ Markers appear on plot □ Config changes apply |
| Result Validation | □ Event log shows all events □ Timing accurate (±1s) |

**TEST A.3.3: Save and Load Custom Profile**
| Field | Value |
|-------|-------|
| Priority | P2 |
| Preconditions | None |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Save button available □ Profile name field present |
| Execution | 1. Configure custom settings 2. Save as "Test Profile A" 3. Navigate away 4. Return and load "Test Profile A" |
| Execution Validation | □ Save completes without error □ Profile appears in list |
| Result Validation | □ Loaded settings match saved □ All fields restored correctly |

---

### 4.2 Suite B: Edge Cases & Boundary Testing (25 tests)

#### B.1 Input Validation

**TEST B.1.1: Zero Duration Rejection**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | None |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Duration field editable |
| Execution | 1. Enter duration: 0 2. Attempt to start test |
| Execution Validation | □ Validation triggered before API call |
| Result Validation | □ Error message displayed □ Test not started □ No API call made |

**TEST B.1.2: Negative Duration Rejection**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | None |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Duration field allows typing negative |
| Execution | 1. Enter duration: -5 2. Attempt to start |
| Execution Validation | □ Validation error shown |
| Result Validation | □ Test blocked □ Clear error message |

**TEST B.1.3: Duration Exceeds Maximum (>3600s)**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | None |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Field accepts large numbers |
| Execution | 1. Enter duration: 9999 2. Attempt to start |
| Execution Validation | □ Either clamped to 3600 or rejected with error |
| Result Validation | □ Consistent behavior □ No unexpected test length □ Error message if rejected |

**TEST B.1.3a: Duration Below Minimum (<5s)**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | None |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Field accepts small numbers |
| Execution | 1. Enter duration: 1 or 3 2. Attempt to start |
| Execution Validation | □ Validation error shown |
| Result Validation | □ Error: "Duration must be at least 5 seconds" □ Test not started |

**TEST B.1.4: No Channels Selected**
| Field | Value |
|-------|-------|
| Priority | P0 |
| Preconditions | None |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Can deselect all channels |
| Execution | 1. Deselect all channels 2. Attempt to start |
| Execution Validation | □ Validation prevents start |
| Result Validation | □ Error: "Select at least one channel" □ Start button disabled or error shown |

**TEST B.1.5: Invalid Channel Number via API**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | API access |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Can send direct API request |
| Execution | `curl -X POST http://10.0.0.40:3001/api/v1/load-test/start -d '{"ports":["port99"],"duration_seconds":10}'` |
| Execution Validation | □ API validates input |
| Result Validation | □ 400 Bad Request □ Error message explains issue |

**TEST B.1.6: Unknown Traffic Type via API**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | API access |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Can send arbitrary traffic type |
| Execution | `curl -X POST ... -d '{"events":[{"channelConfigs":[{"trafficType":"invalid-type"}]}]}'` |
| Execution Validation | □ API rejects unknown type |
| Result Validation | □ 400 error □ Lists valid traffic types |

#### B.2 Concurrent Operations

**TEST B.2.1: Start Test While Test Running**
| Field | Value |
|-------|-------|
| Priority | P0 |
| Preconditions | None |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Can attempt to start second test |
| Execution | 1. Start 30s test 2. Immediately try to start another via API |
| Execution Validation | □ Second request handled |
| Result Validation | □ Second test rejected □ First test unaffected □ Error: "Test already in progress" |

**TEST B.2.2: Stop Non-Existent Test**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | No test running |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Can call stop endpoint |
| Execution | `curl -X POST http://10.0.0.40:3001/api/v1/load-test/stop` |
| Execution Validation | □ Request processed |
| Result Validation | □ 404 or "no test running" □ No crash □ System stable |

**TEST B.2.3: Rapid Start/Stop Cycles**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | None |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Can send rapid requests |
| Execution | 1. Start test 2. Stop after 2s 3. Repeat 5 times rapidly |
| Execution Validation | □ Each cycle completes □ No hung processes |
| Result Validation | □ All 5 cycles work □ No resource leak □ Agent stable |

**TEST B.2.4: Two Tests Same Port (Port Conflict)**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | API access, understanding of port usage |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Can craft requests for same port |
| Execution | 1. Start lidar validator on port 5230 2. Attempt second validator on 5230 |
| Execution Validation | □ Conflict detected |
| Result Validation | □ Clear error message □ First validator unaffected □ Port released on cleanup |

#### B.3 Network Failure Scenarios

**TEST B.3.1: Agent Disconnect During Test**
| Field | Value |
|-------|-------|
| Priority | P0 |
| Preconditions | Ability to disconnect agent network |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Can disconnect agent mid-test |
| Execution | 1. Start 60s test 2. At 20s, disconnect agent network 3. Observe UI behavior |
| Execution Validation | □ Error detected within timeout □ UI updates to error state |
| Result Validation | □ Test marked as failed □ Error message shown □ Can retry after reconnect |

**TEST B.3.2: Agent Restart During Test**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | SSH access to agent |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Can restart agent process |
| Execution | 1. Start 60s test 2. `ssh agent "sudo systemctl restart agent"` 3. Observe recovery |
| Execution Validation | □ Disconnect detected □ UI handles gracefully |
| Result Validation | □ Test fails cleanly □ System recoverable □ New test can start after agent up |

**TEST B.3.3: Backend Restart During Test**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | SSH access to controller |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Can restart backend |
| Execution | 1. Start test 2. Restart kiosk-backend 3. Observe UI |
| Execution Validation | □ UI detects disconnect □ Shows error or reconnects |
| Result Validation | □ UI recovers on backend restart □ Can start new test |

---

### 4.3 Suite C: API Endpoint Testing (30 tests)

#### C.1 Health & Status Endpoints

**TEST C.1.1: Backend Health Check**
```bash
curl -s http://10.0.0.40:3001/api/v1/health | jq
```
| Validation | Expected |
|------------|----------|
| Status code | 200 |
| Response | `{"status": "ok", ...}` |
| Agent status | Connected or status shown |

**TEST C.1.2: Agent Health Check**
```bash
curl -s http://10.42.0.51:8080/api/v1/health | jq
```
| Validation | Expected |
|------------|----------|
| Status code | 200 |
| Response | `{"status": "ok", "iperf3": true, ...}` |

**TEST C.1.3: Device Discovery**
```bash
curl -s http://10.0.0.40:3001/api/v1/devices | jq
```
| Validation | Expected |
|------------|----------|
| Status code | 200 |
| Response | Array of devices |
| Agent present | 10.42.0.51 in list |

#### C.2 Load Test API

**TEST C.2.1: Start Load Test (Valid Request)**
```bash
curl -X POST http://10.0.0.40:3001/api/v1/load-test/start \
  -H 'Content-Type: application/json' \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 10,
    "test_method": "event-chunked",
    "events": [{
      "time": 0,
      "name": "Start",
      "channelConfigs": [{
        "channel": "CH 1",
        "trafficType": "bulk-tcp",
        "bandwidth": "100M"
      }]
    }]
  }' | jq
```
| Validation | Expected |
|------------|----------|
| Status code | 200 or 201 |
| session_id | Non-empty string |
| status | "running" or "started" |

**TEST C.2.2: Get Load Test Status**
```bash
curl -s http://10.0.0.40:3001/api/v1/load-test/status | jq
```
| Validation | Expected |
|------------|----------|
| While running | `{"status": "running", "progress": ...}` |
| While idle | `{"status": "idle"}` |

**TEST C.2.3: Stop Load Test**
```bash
curl -X POST http://10.0.0.40:3001/api/v1/load-test/stop | jq
```
| Validation | Expected |
|------------|----------|
| Status code | 200 |
| Response | Confirmation of stop |

**TEST C.2.4: Get Load Test Results**
```bash
curl -s http://10.0.0.40:3001/api/v1/load-test/results | jq
```
| Validation | Expected |
|------------|----------|
| Status code | 200 |
| Results | Throughput, metrics present |

#### C.3 Lidar Validator API

**TEST C.3.1: Start Lidar Validator**
```bash
curl -X POST http://${AGENT_IP}:8080/api/v1/lidar/start-validator \
  -H 'Content-Type: application/json' \
  -d '{"port": 5235, "duration": 10, "profile": "lidar-vlp16"}' \
  -w '\nResponse time: %{time_total}s\n'
```
| Validation | Expected |
|------------|----------|
| Status code | 201 |
| Response time | < 1.0s (per SOW-059: HTTP response must return before packet receiving begins, enabling sender to start immediately) |
| validator_id | Non-empty |
| status | "listening" |

**Note (SOW-059 Context):** The Lidar validator uses FastAPI BackgroundTasks to ensure the HTTP response is sent immediately before the packet-receiving task runs. This allows the caller to start sending packets right after receiving the response, ensuring the validator is ready to receive them.

**TEST C.3.2: Get Lidar Validator Status**
```bash
curl -s http://10.42.0.51:8080/api/v1/lidar/{validator_id}/status | jq
```
| Validation | Expected |
|------------|----------|
| Status code | 200 |
| status | "listening" or "completed" |
| packets_received | Number |

**TEST C.3.3: Get Lidar Results**
```bash
curl -X POST http://10.42.0.51:8080/api/v1/lidar/{validator_id}/results \
  -H 'Content-Type: application/json' \
  -d '{"packets_sent": 1000}' | jq
```
| Validation | Expected |
|------------|----------|
| Status code | 200 |
| packet_loss_percent | Number |
| rotation_count | Number |

**TEST C.3.4: Stop Lidar Validator**
```bash
curl -X POST http://10.42.0.51:8080/api/v1/lidar/{validator_id}/stop | jq
```
| Validation | Expected |
|------------|----------|
| Status code | 200 |
| status | "stopped" |

**TEST C.3.5: Stop All Lidar Validators**
```bash
curl -X POST http://10.42.0.51:8080/api/v1/lidar/stop-all | jq
```
| Validation | Expected |
|------------|----------|
| Status code | 200 |
| stopped_count | Number ≥ 0 |

#### C.4 Rate Limiting Tests

**TEST C.4.1: Rate Limit Enforcement**
```bash
# Send 100 requests rapidly
for i in {1..100}; do
  curl -s -o /dev/null -w "%{http_code}\n" http://10.42.0.51:8080/api/v1/health &
done | sort | uniq -c
```
| Validation | Expected |
|------------|----------|
| Most responses | 200 |
| Some responses | 429 (rate limited) |

---

### 4.4 Suite D: UI Workflow Testing (20 tests)

#### D.1 Navigation & State

**TEST D.1.1: Main Menu Navigation**
| Steps | Validation |
|-------|------------|
| 1. Load main menu | □ All 4 test buttons visible |
| 2. Click "Load Test" | □ Navigates to Load Test page |
| 3. Click back/home | □ Returns to main menu |
| 4. Repeat for all pages | □ All navigation works |

**TEST D.1.2: Settings Persistence**
| Steps | Validation |
|-------|------------|
| 1. Open Settings | □ Settings page loads |
| 2. Change brightness to 80% | □ Screen dims |
| 3. Navigate away | □ Setting persisted |
| 4. Return to Settings | □ Shows 80% |
| 5. Refresh browser | □ Still 80% |

**TEST D.1.3: Browser Refresh During Test**
| Steps | Validation |
|-------|------------|
| 1. Start 60s test | □ Test running |
| 2. Press F5 to refresh | □ Page reloads |
| 3. Observe state | □ Reconnects to running test OR shows test still running |

#### D.2 Form Interactions

**TEST D.2.1: Duration Input Field**
| Input | Expected Behavior |
|-------|-------------------|
| Type "10" | Accepted, shows 10 |
| Type "abc" | Rejected or cleared |
| Type "-5" | Rejected or error |
| Type "3" | Error: minimum is 5 seconds |
| Type "9999" | Clamped to 3600 or error (max is 1 hour) |
| Clear field | Shows default or error |

**TEST D.2.2: Channel Selection**
| Action | Expected Behavior |
|--------|-------------------|
| Click channel checkbox | Toggles selection |
| Click "Select All" | All channels selected |
| Click "Clear All" | All channels deselected |
| No selection + Start | Error shown |

**TEST D.2.3: Traffic Type Dropdown**
| Action | Expected Behavior |
|--------|-------------------|
| Open dropdown | Shows all 19 traffic types |
| Select "video-4k60" | Updates channel config |
| Select "lidar-vlp16" | Updates channel config |
| Options sorted | Alphabetically or by category |

#### D.3 Real-time Updates

**TEST D.3.1: Throughput Plot Animation**
| Steps | Validation |
|-------|------------|
| 1. Start test | □ Plot visible |
| 2. Watch for 10s | □ New data points appear |
| 3. Check smoothness | □ No jank or freezing |
| 4. Check accuracy | □ Values match API metrics |

**TEST D.3.2: Progress Bar Accuracy**
| Steps | Validation |
|-------|------------|
| 1. Start 30s test | □ Progress at 0% |
| 2. Wait 15s | □ Progress ~50% |
| 3. Wait until end | □ Progress reaches 100% |
| 4. Timing accuracy | □ Within ±2s of actual |

**TEST D.3.3: Event Markers on Timeline**
| Steps | Validation |
|-------|------------|
| 1. Create profile with events at 5s, 10s | □ Events saved |
| 2. Start 20s test | □ Test runs |
| 3. Watch at 5s mark | □ Event marker appears |
| 4. Watch at 10s mark | □ Second marker appears |

---

### 4.5 Suite E: Error Handling & Recovery (15 tests)

#### E.1 User-Initiated Interrupts

**TEST E.1.1: Emergency Stop**
| Steps | Validation |
|-------|------------|
| 1. Start test | □ Test running |
| 2. Trigger E-Stop | □ All tests halt immediately |
| 3. Check system state | □ Clean shutdown |
| 4. Clear E-Stop | □ Can start new tests |

**TEST E.1.2: Navigate Away During Test**
| Steps | Validation |
|-------|------------|
| 1. Start test | □ Test running |
| 2. Click "Home" button | □ Navigation attempted |
| 3. Observe behavior | □ Warning shown OR test continues in background |

#### E.2 Error Display

**TEST E.2.1: API Error Display**
| Steps | Validation |
|-------|------------|
| 1. Disconnect agent | □ Agent unreachable |
| 2. Attempt to start test | □ Error banner appears |
| 3. Check error message | □ Clear, actionable message |
| 4. Reconnect agent | □ Error clears, can retry |

**TEST E.2.2: Validation Error Display**
| Steps | Validation |
|-------|------------|
| 1. Enter invalid duration | □ Field shows error |
| 2. Try to start | □ Blocked with message |
| 3. Fix error | □ Error clears |
| 4. Start succeeds | □ Test begins |

---

### 4.6 Suite F: Performance & Stress Testing (10 tests)

#### F.1 Long Duration Stability

**TEST F.1.1: 5-Minute Sustained Test**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | System idle, SSH access to controller and agent |

| Metrics to Track | Threshold | Measurement Command |
|------------------|-----------|---------------------|
| Memory usage (backend) | No growth > 50MB | `ssh controller "ps -o rss= -p $(pgrep -f kiosk-backend)"` |
| Memory usage (agent) | No growth > 50MB | `ssh agent "ps -o rss= -p $(pgrep -f 'python.*main')"` |
| CPU usage | < 80% sustained | `ssh controller "ps -o %cpu= -p $(pgrep -f kiosk-backend)"` |
| Throughput stability | ±10% variance | Observe throughput plot |
| UI responsiveness | No freezing | Manual interaction |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Record initial memory: backend, agent □ Record initial CPU |
| Execution | 1. Start 300s test 2. Every 60s: record memory via SSH 3. Every 60s: check UI responsiveness 4. Log throughput values |
| Execution Validation | □ Memory delta < 50MB at each checkpoint □ CPU < 80% □ UI responsive throughout |
| Result Validation | □ Test completes □ Final memory ≈ initial memory □ No zombie processes |

**Measurement Script:**
```bash
# Run this every 60s during test
echo "=== $(date) ==="
echo "Backend memory (KB): $(ssh controller 'ps -o rss= -p $(pgrep -f kiosk-backend)')"
echo "Agent memory (KB): $(ssh agent 'ps -o rss= -p $(pgrep -f "python.*main")')"
echo "Backend CPU%: $(ssh controller 'ps -o %cpu= -p $(pgrep -f kiosk-backend)')"
```

**TEST F.1.2: Repeated Test Cycles (10x)**
| Steps | Validation |
|-------|------------|
| 1. Run 10 consecutive 30s tests | □ All complete |
| 2. Check for resource leaks | □ No memory growth |
| 3. Check process count | □ No zombie processes |
| 4. Final test performance | □ Same as first test |

#### F.2 High Throughput

**TEST F.2.1: Maximum Single-Channel Throughput**
| Steps | Validation |
|-------|------------|
| 1. Configure for max bandwidth | □ Set bandwidth high |
| 2. Run 30s test | □ Completes |
| 3. Measure achieved throughput | □ Near link capacity |
| 4. Check for errors | □ No packet loss |

**TEST F.2.2: 8-Channel Aggregate Throughput**
| Steps | Validation |
|-------|------------|
| 1. Enable all 8 channels | □ All configured |
| 2. Run 30s test | □ Completes |
| 3. Aggregate throughput | □ Sum of all channels |
| 4. Per-channel performance | □ No starvation |

---

### 4.7 Suite G: Production Test Workflows (10 tests)

#### G.1 Basic Production Test

**TEST G.1.1: Start Production Test**
| Field | Value |
|-------|-------|
| Priority | P0 |
| Preconditions | Agent healthy, all channels connected |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Production Test page loads □ All configured channels shown □ Agent status healthy |
| Execution | 1. Navigate to Production Test 2. Verify channel configuration 3. Click Start |
| Execution Validation | □ Test sequence begins □ Each step shown in diagram □ Progress updates |
| Result Validation | □ All steps complete □ PASS/FAIL verdict shown □ Results stored |

**TEST G.1.2: Production Test with Failing Channel**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | One channel misconfigured or agent down |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ At least one channel will fail |
| Execution | 1. Start production test 2. Watch for failure |
| Execution Validation | □ Failure detected □ Test continues or stops per config |
| Result Validation | □ FAIL verdict shown □ Failed channel identified □ Failure reason logged |

**TEST G.1.3: Production Test Diagram Updates**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | None |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Diagram component visible |
| Execution | 1. Start production test 2. Watch diagram during test |
| Execution Validation | □ Current step highlighted □ Completed steps marked □ Pending steps shown |
| Result Validation | □ Final diagram shows all results □ Colors indicate pass/fail |

**TEST G.1.4: Production Test Results Export**
| Field | Value |
|-------|-------|
| Priority | P2 |
| Preconditions | Completed production test |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Results available □ Export button visible |
| Execution | 1. Complete production test 2. Click export/save |
| Execution Validation | □ Export initiated |
| Result Validation | □ Results saved □ Format correct (JSON/CSV) |

---

### 4.8 Suite H: Interference Test Workflows (10 tests)

#### H.1 Basic Interference Test

**TEST H.1.1: Start Interference Test with Baseline**
| Field | Value |
|-------|-------|
| Priority | P0 |
| Preconditions | Agent healthy, channel connected |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Interference Test page loads □ Baseline capture option available |
| Execution | 1. Navigate to Interference Test 2. Select channel 3. Click Start with baseline enabled |
| Execution Validation | □ Baseline measurement runs □ Throughput captured □ UI shows baseline value |
| Result Validation | □ Baseline stored □ Can proceed to interference levels |

**TEST H.1.2: Master Slider at 0% (No Interference)**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | Baseline captured |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Master slider visible □ Set to 0% |
| Execution | 1. Set slider to 0% 2. Run measurement |
| Execution Validation | □ Traffic flows at full rate □ No degradation |
| Result Validation | □ Throughput matches baseline □ Status shows healthy |

**TEST H.1.3: Master Slider at 50% Interference**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | Baseline captured |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Slider can be set to 50% |
| Execution | 1. Set slider to 50% 2. Run measurement |
| Execution Validation | □ Interference applied □ Throughput degrades |
| Result Validation | □ Throughput ~50% of baseline □ Degradation proportional |

**TEST H.1.4: Master Slider at 100% Interference**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | Baseline captured |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Slider can be set to 100% |
| Execution | 1. Set slider to 100% 2. Run measurement |
| Execution Validation | □ Maximum interference applied |
| Result Validation | □ Throughput minimal or zero □ Maximum degradation |

**TEST H.1.5: Provide Feedback at Each Level**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | Multiple interference levels tested |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Feedback buttons visible (Pass/Fail) |
| Execution | 1. At each level, click Pass or Fail 2. Verify feedback recorded |
| Execution Validation | □ Button click acknowledged □ Feedback saved |
| Result Validation | □ All feedback recorded □ Can review feedback history |

**TEST H.1.6: Rapid Slider Movement**
| Field | Value |
|-------|-------|
| Priority | P2 |
| Preconditions | Test running |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Slider is draggable |
| Execution | 1. Rapidly drag slider back and forth 2. Observe system behavior |
| Execution Validation | □ Updates debounced □ No UI freeze □ No API flood |
| Result Validation | □ System stable □ Final value applied correctly |

---

### 4.9 Suite I: Results Page Testing (8 tests)

#### I.1 Results Display

**TEST I.1.1: View Load Test Results**
| Field | Value |
|-------|-------|
| Priority | P0 |
| Preconditions | Completed load test |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Results page accessible □ Recent test available |
| Execution | 1. Navigate to Results 2. Select recent load test |
| Execution Validation | □ Results load □ All metrics displayed |
| Result Validation | □ Throughput chart shown □ Summary panel accurate □ Event markers visible |

**TEST I.1.2: View Production Test Results**
| Field | Value |
|-------|-------|
| Priority | P0 |
| Preconditions | Completed production test |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Production test results available |
| Execution | 1. Navigate to Results 2. Select production test |
| Execution Validation | □ Results load □ Channel status shown |
| Result Validation | □ PASS/FAIL verdict displayed □ Per-channel results accurate |

**TEST I.1.3: Results Summary Panel**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | Test results available |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Summary panel component exists |
| Execution | 1. View results 2. Check summary panel |
| Execution Validation | □ Summary loads |
| Result Validation | □ Key metrics displayed □ Duration accurate □ Status correct |

**TEST I.1.4: Bidirectional Analysis Panel**
| Field | Value |
|-------|-------|
| Priority | P2 |
| Preconditions | Bidirectional test completed |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Bidir test results available |
| Execution | 1. Select bidirectional test result 2. View analysis |
| Execution Validation | □ Both directions shown |
| Result Validation | □ TX and RX separated □ Aggregate calculated |

**TEST I.1.5: Channel Activity Chart**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | Multi-channel test results |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Multi-channel results available |
| Execution | 1. Select multi-channel test 2. View activity chart |
| Execution Validation | □ Chart renders □ All channels shown |
| Result Validation | □ Per-channel lines visible □ Legend accurate □ Time axis correct |

**TEST I.1.6: Event Markers Display**
| Field | Value |
|-------|-------|
| Priority | P1 |
| Preconditions | Test with timeline events |

| Phase | Validation Steps |
|-------|------------------|
| Test Validation | □ Test with events available |
| Execution | 1. Select test with events 2. View timeline |
| Execution Validation | □ Events shown on chart |
| Result Validation | □ Markers at correct times □ Event names displayed □ Clickable for details |

---

## 5. Test Execution Log Template

### 5.1 Daily Test Run Header
```
═══════════════════════════════════════════════════════════════════
TEST EXECUTION LOG
═══════════════════════════════════════════════════════════════════
Date: YYYY-MM-DD
Tester: [Name]
Environment: Controller 10.0.0.40, Agent 10.42.0.51
Software Versions:
  - kiosk-ui: vX.Y.Z
  - kiosk-backend: vX.Y.Z
  - agent: vX.Y.Z
Pre-test checks: PASS / FAIL (details if fail)
═══════════════════════════════════════════════════════════════════
```

### 5.2 Individual Test Record
```
───────────────────────────────────────────────────────────────────
TEST: [ID] [Title]
───────────────────────────────────────────────────────────────────
Time: HH:MM:SS
Duration: X minutes

PHASE 1 - TEST VALIDATION:
□ Precondition 1: [PASS/FAIL] [Notes]
□ Precondition 2: [PASS/FAIL] [Notes]

PHASE 2 - EXECUTION:
Step 1: [Action taken] → [Observation]
Step 2: [Action taken] → [Observation]
Step 3: [Action taken] → [Observation]

Execution Validation:
□ Check 1: [PASS/FAIL] [Notes]
□ Check 2: [PASS/FAIL] [Notes]

PHASE 3 - RESULT VALIDATION:
Expected: [What should happen]
Actual: [What happened]
□ Result matches expected: [PASS/FAIL]
□ Logs confirm behavior: [PASS/FAIL]
□ No side effects: [PASS/FAIL]

VERDICT: [PASS / FAIL / BLOCKED]
EVIDENCE: [Screenshots, log snippets, metrics]
NOTES: [Any observations, anomalies, suggestions]
───────────────────────────────────────────────────────────────────
```

### 5.3 Daily Summary Template
```
═══════════════════════════════════════════════════════════════════
DAILY TEST SUMMARY - YYYY-MM-DD
═══════════════════════════════════════════════════════════════════

OVERALL RESULTS:
┌─────────┬───────┬───────┬─────────┬───────┐
│ Suite   │ Pass  │ Fail  │ Blocked │ Total │
├─────────┼───────┼───────┼─────────┼───────┤
│ A (Load)│   X   │   Y   │    Z    │   W   │
│ B (Edge)│   X   │   Y   │    Z    │   W   │
│ C (API) │   X   │   Y   │    Z    │   W   │
│ D (UI)  │   X   │   Y   │    Z    │   W   │
│ E (Err) │   X   │   Y   │    Z    │   W   │
│ F (Perf)│   X   │   Y   │    Z    │   W   │
│ G (Prod)│   X   │   Y   │    Z    │   W   │
│ H (Intf)│   X   │   Y   │    Z    │   W   │
│ I (Rslt)│   X   │   Y   │    Z    │   W   │
├─────────┼───────┼───────┼─────────┼───────┤
│ TOTAL   │   X   │   Y   │    Z    │   W   │
└─────────┴───────┴───────┴─────────┴───────┘

PASS RATE: XX.X%

FAILED TESTS:
1. [Test ID]: [Brief reason]
2. [Test ID]: [Brief reason]

BLOCKED TESTS:
1. [Test ID]: [Blocker reason]

ISSUES DISCOVERED:
1. [Issue description] - Severity: [CRITICAL/MAJOR/MINOR]
2. [Issue description] - Severity: [CRITICAL/MAJOR/MINOR]

RECOMMENDATIONS:
1. [Recommendation]
2. [Recommendation]

NEXT ACTIONS:
1. [Action item]
2. [Action item]
═══════════════════════════════════════════════════════════════════
```

---

## 6. Acceptance Criteria

### 6.1 Test Completion Criteria
| Criterion | Requirement |
|-----------|-------------|
| All P0 tests executed | 100% |
| All P1 tests executed | ≥95% |
| P0 pass rate | 100% |
| P1 pass rate | ≥90% |
| No critical bugs | 0 unresolved |
| Documentation complete | All tests logged |

### 6.2 Quality Gates
```
Gate 1: Environment Ready
├─ All pre-test checks pass
├─ All services running
└─ Network connectivity verified

Gate 2: Smoke Test Pass
├─ Basic health checks pass (Suite C.1)
├─ One successful load test (A.1.1)
└─ UI loads correctly

Gate 3: Core Functionality
├─ Suite A complete (Load Tests)
├─ Suite C complete (API)
├─ No P0 failures

Gate 4: All Test Types
├─ Suite G complete (Production Tests)
├─ Suite H complete (Interference Tests)
├─ Suite I complete (Results Page)
├─ No P0 failures

Gate 5: Edge Cases & Error Handling
├─ Suite B complete (Edge Cases)
├─ Suite E complete (Error Handling)
├─ No P0/P1 failures

Gate 6: Full Validation
├─ All suites (A-I) complete
├─ Suite D complete (UI Workflows)
├─ Suite F complete (Performance)
├─ Performance benchmarks met
└─ All results documented
```

---

## 7. Test Execution Schedule

### 7.1 Suggested Order
```
Hour 1: Environment Setup & Smoke Tests
├─ Pre-test checklist (15 min)
├─ Suite C.1: Health endpoints (15 min)
└─ Suite A.1.1-A.1.2: Basic load tests (30 min)

Hour 2: Core Load Test Functionality
├─ Suite A.1.3-A.1.5: Duration/stop tests (30 min)
└─ Suite A.2.1-A.2.5: Core traffic types (30 min)

Hour 3: Extended Traffic Types & Profiles
├─ Suite A.2.6-A.2.10: Additional traffic types (30 min)
└─ Suite A.3: Profile & timeline tests (30 min)

Hour 4: API & Edge Cases
├─ Suite C.2-C.4: Load/Lidar/Rate APIs (30 min)
└─ Suite B.1: Input validation (30 min)

Hour 5: Concurrent & Error Scenarios
├─ Suite B.2: Concurrent operations (20 min)
├─ Suite B.3: Network failures (20 min)
└─ Suite E: Error handling (20 min)

Hour 6: Production & Interference Tests
├─ Suite G: Production test workflows (30 min)
└─ Suite H: Interference test workflows (30 min)

Hour 7: UI, Results & Performance
├─ Suite D: UI workflows (20 min)
├─ Suite I: Results page testing (20 min)
└─ Suite F: Performance tests (20 min)

Hour 8: Documentation & Wrap-up
├─ Complete test logs (20 min)
├─ Generate summary report (20 min)
└─ Document issues and recommendations (20 min)
```

---

## 8. Appendix

### 8.1 Quick Reference Commands

```bash
# Health checks
curl -s http://10.0.0.40:3001/api/v1/health | jq
curl -s http://10.42.0.51:8080/api/v1/health | jq

# Start basic load test
curl -X POST http://10.0.0.40:3001/api/v1/load-test/start \
  -H 'Content-Type: application/json' \
  -d '{"ports":["port1"],"duration_seconds":10,"test_method":"event-chunked","events":[{"time":0,"name":"Test","channelConfigs":[{"channel":"CH 1","trafficType":"bulk-tcp"}]}]}'

# Check load test status
curl -s http://10.0.0.40:3001/api/v1/load-test/status | jq

# Stop load test
curl -X POST http://10.0.0.40:3001/api/v1/load-test/stop

# Start lidar validator
curl -X POST http://10.42.0.51:8080/api/v1/lidar/start-validator \
  -H 'Content-Type: application/json' \
  -d '{"port":5235,"duration":10,"profile":"lidar-vlp16"}'

# Check agent processes
ssh ntrevean@10.0.0.41 "pgrep -a iperf3"
ssh ntrevean@10.0.0.41 "pgrep -a python"

# View backend logs
ssh ntrevean@10.0.0.40 "tail -50 /tmp/kiosk-backend.log"

# View agent logs
ssh ntrevean@10.0.0.41 "tail -50 /tmp/agent.log"
```

### 8.2 Common Issues & Solutions

| Issue | Symptom | Solution |
|-------|---------|----------|
| Agent unreachable | Connection refused | Check agent service, restart if needed |
| High packet loss | Lidar tests fail | Verify UDP buffers configured |
| UI not updating | Stale display | Clear browser cache, refresh |
| Port conflict | Address in use | Stop stale processes, wait for cleanup |
| Test hangs | No progress | Check logs, may need to kill processes |

### 8.3 SSH Host Aliases
Add to `~/.ssh/config` for convenience:
```
Host controller
    HostName 10.0.0.40
    User ntrevean

Host agent
    HostName 10.0.0.41
    User ntrevean
```

### 8.4 Test Coverage Summary
| Suite | Description | Test Count | Priority Mix |
|-------|-------------|------------|--------------|
| A | Load Test Workflows | 15 | 3 P0, 10 P1, 2 P2 |
| B | Edge Cases & Boundaries | 12 | 2 P0, 10 P1 |
| C | API Endpoint Testing | 12 | 3 P0, 9 P1 |
| D | UI Workflow Testing | 9 | 0 P0, 6 P1, 3 P2 |
| E | Error Handling | 4 | 1 P0, 3 P1 |
| F | Performance & Stress | 4 | 0 P0, 4 P1 |
| G | Production Test | 4 | 1 P0, 2 P1, 1 P2 |
| H | Interference Test | 6 | 1 P0, 4 P1, 1 P2 |
| I | Results Page | 6 | 2 P0, 3 P1, 1 P2 |
| **Total** | | **~72** | **13 P0, 51 P1, 8 P2** |

---

## 9. Sign-off

| Role | Name | Date | Signature |
|------|------|------|-----------|
| Test Author | Claude Agent | 2026-01-14 | ✓ |
| SOW Reviewer | Code Review Agent | 2026-01-14 | ✓ |
| Revision Author | Claude Agent | 2026-01-14 | ✓ (v1.1 fixes applied) |
| Approver | | | |

### Review Notes (v1.1)
All issues from SOW review have been addressed:
- ✅ Fixed duration limits (5s min, 3600s max)
- ✅ Added version history and revision tracking
- ✅ Added environment variables for IP addresses
- ✅ Added terminology section (port1 vs CH 1 vs eth1)
- ✅ Added SOW-059 context for Lidar timing requirement
- ✅ Added Suite G: Production Test Workflows
- ✅ Added Suite H: Interference Test Workflows
- ✅ Added Suite I: Results Page Testing
- ✅ Added additional traffic type tests (A.2.6-A.2.10)
- ✅ Added concrete measurement steps for performance tests
- ✅ Updated schedule to 8 hours
- ✅ Updated quality gates to include all suites

---

*Document generated for SOW-060: Comprehensive System Testing & Validation*
*Version 1.1 - All review issues resolved*
