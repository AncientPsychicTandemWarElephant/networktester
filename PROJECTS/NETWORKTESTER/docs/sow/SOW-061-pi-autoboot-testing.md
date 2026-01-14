# SOW-061: Raspberry Pi Auto-Boot Testing

## Document Control

| Field | Value |
|-------|-------|
| SOW ID | SOW-061 |
| Version | 1.0 |
| Status | COMPLETE |
| Author | Claude Agent |
| Created | 2026-01-14 |

---

## 1. Objective

Verify that both Raspberry Pi devices (Controller and Agent) automatically boot into a fully operational state after a power cycle, requiring zero manual intervention.

---

## 2. Scope

### 2.1 In Scope

- Power cycle testing of Controller Pi (10.0.0.40)
- Power cycle testing of Agent Pi (10.0.0.41)
- Verification of automatic service startup
- End-to-end system functionality validation
- Boot time measurement

### 2.2 Out of Scope

- Hardware modifications
- OS reinstallation
- Network infrastructure changes

---

## 3. Test Environment

| Device | Hostname | IP Address | Role |
|--------|----------|------------|------|
| Raspberry Pi 4 (8GB) | NickPi | 10.0.0.40 | Controller |
| Raspberry Pi 5 | NickPiHeadless | 10.0.0.41 | Agent |

### 3.1 Expected Services

**Controller (10.0.0.40):**
- Kiosk UI (serve.py on port 3000)
- Kiosk Backend (FastAPI on port 3001)
- Chromium browser in kiosk mode
- X11 display server

**Agent (10.0.0.41):**
- Agent API (uvicorn on port 8080)
- iperf3 server capability

---

## 4. Test Cases

### 4.1 Pre-Reboot Baseline (P0)

| Test ID | Description | Expected Result | Priority |
|---------|-------------|-----------------|----------|
| PRE-1 | Record Controller services running | Document PIDs and ports | P0 |
| PRE-2 | Record Agent services running | Document PIDs and ports | P0 |
| PRE-3 | Verify current system health | All health endpoints return healthy | P0 |

### 4.2 Power Cycle Execution (P0)

| Test ID | Description | Expected Result | Priority |
|---------|-------------|-----------------|----------|
| PWR-1 | Initiate Controller reboot via SSH | Reboot command accepted | P0 |
| PWR-2 | Initiate Agent reboot via SSH | Reboot command accepted | P0 |
| PWR-3 | Wait for boot completion | Both Pis respond to ping within 3 minutes | P0 |

### 4.3 Controller Auto-Boot Verification (P0)

| Test ID | Description | Expected Result | Priority |
|---------|-------------|-----------------|----------|
| CTL-1 | SSH connectivity restored | SSH responds within 3 minutes | P0 |
| CTL-2 | Kiosk Backend running | Port 3001 responds with healthy | P0 |
| CTL-3 | Kiosk UI server running | Port 3000 serves HTML | P0 |
| CTL-4 | X11 display running | DISPLAY=:0 is active | P0 |
| CTL-5 | Chromium browser running | chromium process exists | P0 |
| CTL-6 | kiosk_backend symlink exists | Symlink in ~/networktester/packages/ | P0 |

### 4.4 Agent Auto-Boot Verification (P0)

| Test ID | Description | Expected Result | Priority |
|---------|-------------|-----------------|----------|
| AGT-1 | SSH connectivity restored | SSH responds within 3 minutes | P0 |
| AGT-2 | Agent API running | Port 8080 responds with healthy | P0 |
| AGT-3 | iperf3 capability available | iperf3 binary accessible | P0 |
| AGT-4 | Network interfaces UP | Test network interface has IP 10.42.0.51 | P0 |
| AGT-5 | UDP buffers configured | rmem_max >= 8388608 (8MB) | P0 |

### 4.5 End-to-End Functionality (P0)

| Test ID | Description | Expected Result | Priority |
|---------|-------------|-----------------|----------|
| E2E-1 | Controller can reach Agent | Agent health check passes via backend | P0 |
| E2E-2 | Backend reports agent connected | Health shows agent_connected: true | P0 |
| E2E-3 | Basic load test executes | 10-second TCP test completes | P0 |
| E2E-4 | Lidar test executes | VLP-16 test receives packets | P1 |

### 4.6 Boot Time Measurement (P1)

| Test ID | Description | Expected Result | Priority |
|---------|-------------|-----------------|----------|
| TIME-1 | Controller boot time | Services available within 120 seconds | P1 |
| TIME-2 | Agent boot time | API available within 90 seconds | P1 |

---

## 5. Test Procedure

### 5.1 Phase 1: Baseline Capture
1. Record current service status on both Pis
2. Verify all services healthy before reboot
3. Document current uptime

### 5.2 Phase 2: Power Cycle
1. Issue `sudo reboot` to Agent Pi first
2. Wait 30 seconds
3. Issue `sudo reboot` to Controller Pi
4. Start boot timer

### 5.3 Phase 3: Recovery Monitoring
1. Ping both Pis every 10 seconds
2. Record time when each responds
3. Wait additional 60 seconds for services to start

### 5.4 Phase 4: Service Verification
1. Test all health endpoints
2. Verify all expected processes running
3. Check network connectivity

### 5.5 Phase 5: Functional Validation
1. Run basic load test
2. Verify results returned correctly
3. Confirm system fully operational

---

## 6. Acceptance Criteria

| Criterion | Requirement |
|-----------|-------------|
| All P0 tests pass | 100% |
| Boot time (Controller) | < 120 seconds to full operation |
| Boot time (Agent) | < 90 seconds to API available |
| Zero manual intervention | No SSH commands needed post-reboot |
| System functional | Load test completes successfully |

---

## 7. Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| Pi fails to boot | HIGH | Physical access required; document recovery steps |
| Service fails to auto-start | MEDIUM | Check systemd/startup scripts; fix and re-test |
| Network not available | MEDIUM | Wait longer; check DHCP/static IP config |

---

## 8. Deliverables

1. SOW-061-TEST-RESULTS.md - Detailed test execution results
2. Boot time measurements
3. Service verification evidence
4. Pass/Fail verdict with sign-off

---

## 9. Sign-off

| Role | Name | Date | Signature |
|------|------|------|-----------|
| Author | Claude Agent | 2026-01-14 | Drafted |
| SOW Reviewer | Strict Auditor | 2026-01-14 | CONDITIONAL PASS (3 fixes applied) |
| Test Executor | Claude Agent | 2026-01-14 | 23/23 tests executed |
| Auditor | Strict Auditor | 2026-01-14 | APPROVED (100% pass rate) |
