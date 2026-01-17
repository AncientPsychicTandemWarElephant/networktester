# NetworkTester Comprehensive Test Brainstorm

## Overview

This document outlines high-level test scenarios and edge cases for thorough testing of the NetworkTester application, covering UI interactions, API behavior, and system resilience.

---

## 1. HIGH-LEVEL TEST SCENARIOS (Happy Paths)

### 1.1 Load Test Workflow
| # | Scenario | Expected Result |
|---|----------|-----------------|
| L1 | Start basic bulk-tcp test with default duration | Test runs, throughput displayed, results stored |
| L2 | Run multi-channel test (3+ channels) | All channels show independent metrics |
| L3 | Complete full test and view results | Results page shows accurate summary |
| L4 | Use preset profile (e.g., "Video Streaming") | Correct traffic types applied |
| L5 | Create custom profile with timeline events | Events fire at scheduled times |

### 1.2 Production Test Workflow
| # | Scenario | Expected Result |
|---|----------|-----------------|
| P1 | Run standard production test suite | All test steps execute in order |
| P2 | Complete test with all channels passing | PASS verdict displayed |
| P3 | Generate production test report | Report contains all metrics |

### 1.3 Network Scan Workflow
| # | Scenario | Expected Result |
|---|----------|-----------------|
| N1 | Scan subnet with 5-10 devices | All devices discovered |
| N2 | View ping latency for single device | Live ping chart updates |
| N3 | Watch mode monitors devices over time | Status changes reflected |

### 1.4 Interference Test Workflow
| # | Scenario | Expected Result |
|---|----------|-----------------|
| I1 | Start interference test with baseline | Baseline metrics captured |
| I2 | Apply interference via master slider | Throughput degrades proportionally |
| I3 | Provide feedback (pass/fail) at each level | Feedback recorded |

### 1.5 Settings Workflow
| # | Scenario | Expected Result |
|---|----------|-----------------|
| S1 | Change network interface | New interface used for tests |
| S2 | Configure channel mapping | Mapping persisted |
| S3 | Modify system settings | Settings take effect |

---

## 2. EDGE CASES BY FEATURE

### 2.1 Load Test Edge Cases

#### 2.1.1 Duration Boundaries
| # | Edge Case | Input | Expected Behavior |
|---|-----------|-------|-------------------|
| LE1 | Minimum duration | 1 second | Test completes quickly, metrics captured |
| LE2 | Maximum duration | 300 seconds | Test runs full duration without timeout |
| LE3 | Zero duration | 0 seconds | Validation error, test not started |
| LE4 | Negative duration | -5 seconds | Validation error |
| LE5 | Non-integer duration | 10.5 seconds | Rounded or rejected |

#### 2.1.2 Bandwidth/Bitrate Boundaries
| # | Edge Case | Input | Expected Behavior |
|---|-----------|-------|-------------------|
| LE6 | Minimum bandwidth | 1 Kbps | Test runs at low rate |
| LE7 | Maximum bandwidth | 10 Gbps | Capped at hardware limit |
| LE8 | Zero bandwidth | 0 Mbps | Validation error |
| LE9 | Bandwidth exceeds link capacity | 100 Gbps on 1G link | Achieves max possible, no crash |

#### 2.1.3 Channel Configuration
| # | Edge Case | Input | Expected Behavior |
|---|-----------|-------|-------------------|
| LE10 | No channels selected | Empty selection | Validation error, cannot start |
| LE11 | All channels selected | 8 channels | All run concurrently |
| LE12 | Same channel twice | Duplicate | Deduplicated or error |
| LE13 | Invalid channel number | Channel 99 | Validation error |

#### 2.1.4 Traffic Types
| # | Edge Case | Traffic Type | Expected Behavior |
|---|-----------|--------------|-------------------|
| LE14 | Unknown traffic type | "invalid-type" | Error: unknown profile |
| LE15 | Video without target | video-4k60 | Uses default target |
| LE16 | Lidar on wrong port | lidar-vlp16 on port 80 | Port validation error |
| LE17 | RS485 without serial device | rs485-standard | Graceful error |

### 2.2 Profile Editor Edge Cases

#### 2.2.1 Timeline Events
| # | Edge Case | Input | Expected Behavior |
|---|-----------|-------|-------------------|
| PE1 | Event at time 0 | Event starts at 0s | Fires immediately |
| PE2 | Event past duration | Event at 60s, duration 30s | Warning or auto-adjust |
| PE3 | Overlapping events | Two events same start time | Both fire (or error) |
| PE4 | 100+ events | Many events | Performance acceptable |
| PE5 | Delete all events | Empty timeline | Test runs with defaults |

#### 2.2.2 Profile Management
| # | Edge Case | Input | Expected Behavior |
|---|-----------|-------|-------------------|
| PE6 | Empty profile name | "" | Validation error |
| PE7 | Very long profile name | 500 characters | Truncated or error |
| PE8 | Special characters in name | "Test/Profile\n" | Sanitized or rejected |
| PE9 | Duplicate profile name | Existing name | Error or rename |
| PE10 | Delete active profile | Delete while running | Blocked or warned |

### 2.3 Network Scan Edge Cases

#### 2.3.1 Subnet Scanning
| # | Edge Case | Input | Expected Behavior |
|---|-----------|-------|-------------------|
| NS1 | Empty subnet | No devices | "No devices found" message |
| NS2 | Large subnet | /16 (65k hosts) | Scan completes (may be slow) |
| NS3 | Single host | /32 | Scans single IP |
| NS4 | Invalid subnet | "not.a.subnet" | Validation error |
| NS5 | Self-scan | Kiosk's own IP | Device discovered |

#### 2.3.2 Device States
| # | Edge Case | Scenario | Expected Behavior |
|---|-----------|----------|-------------------|
| NS6 | Device goes offline during scan | Mid-scan disconnect | Marked as offline |
| NS7 | Device appears mid-scan | New device joins | Discovered in refresh |
| NS8 | Device with high latency | 500ms+ RTT | Still discovered, slow indicator |
| NS9 | Device drops packets | 50% loss | Intermittent status |

### 2.4 Interference Test Edge Cases

#### 2.4.1 Slider Interaction
| # | Edge Case | Input | Expected Behavior |
|---|-----------|-------|-------------------|
| IT1 | Slider at 0% | No interference | Baseline performance |
| IT2 | Slider at 100% | Max interference | Maximum degradation |
| IT3 | Rapid slider changes | Fast drag | Debounced updates |
| IT4 | Slider during measurement | Mid-sample change | Current sample completed |

### 2.5 API Edge Cases

#### 2.5.1 Concurrent Operations
| # | Edge Case | Scenario | Expected Behavior |
|---|-----------|----------|-------------------|
| AE1 | Start test while test running | Duplicate start | Error: test in progress |
| AE2 | Stop non-existent test | Wrong session ID | 404 error |
| AE3 | Results for running test | Query mid-test | Partial results or wait |
| AE4 | Two tests same port | Port conflict | Error: port in use |

#### 2.5.2 Validation Endpoints
| # | Edge Case | Scenario | Expected Behavior |
|---|-----------|----------|-------------------|
| AE5 | Lidar validator no packets | No traffic sent | 100% loss reported |
| AE6 | Video validator wrong format | Corrupt stream | Validation error |
| AE7 | RS485 wrong baud rate | Mismatched config | Garbage data reported |

#### 2.5.3 Rate Limiting
| # | Edge Case | Scenario | Expected Behavior |
|---|-----------|----------|-------------------|
| AE8 | Exceed rate limit | 100 requests/second | 429 Too Many Requests |
| AE9 | Burst then pause | 50 rapid, wait, 50 more | Allowed after cooldown |

---

## 3. UI-TO-API INTERACTION TESTS

### 3.1 State Synchronization
| # | Test | Steps | Validation |
|---|------|-------|------------|
| UI1 | Start button state | Click Start | Button disables, shows "Running" |
| UI2 | Stop button enables | Test running | Stop button clickable |
| UI3 | Progress updates | Watch progress bar | Matches elapsed/total |
| UI4 | Results appear | Test completes | Results panel populates |
| UI5 | Error display | API returns error | Error banner shown |

### 3.2 Form Validation
| # | Test | Steps | Validation |
|---|------|-------|------------|
| UI6 | Empty required field | Leave duration blank | Submit blocked |
| UI7 | Invalid number | Enter "abc" in port | Input rejected |
| UI8 | Out of range | Duration = 999999 | Clamped to max |

### 3.3 Real-time Updates
| # | Test | Steps | Validation |
|---|------|-------|------------|
| UI9 | Throughput plot updates | Run test | Plot animates smoothly |
| UI10 | Metrics stream | Watch aggregate display | Values update each interval |
| UI11 | Event markers | Timeline events fire | Markers appear on plot |

---

## 4. CONCURRENT OPERATION TESTS

### 4.1 Multi-Channel Concurrency
| # | Test | Scenario | Expected |
|---|------|----------|----------|
| C1 | 8 channels simultaneous | All channels active | No interference between channels |
| C2 | Mixed traffic types | TCP + UDP + video | All types function |
| C3 | Staggered starts | Channels start 5s apart | Each starts correctly |

### 4.2 Multi-Test Concurrency
| # | Test | Scenario | Expected |
|---|------|----------|----------|
| C4 | Load + Ping concurrent | Run load while pinging | Both function |
| C5 | Two load tests | Attempt second test | Blocked or queued |

### 4.3 Resource Contention
| # | Test | Scenario | Expected |
|---|------|----------|----------|
| C6 | CPU saturation | 8 high-bandwidth channels | Graceful degradation |
| C7 | Memory pressure | Long test with logging | No memory leak |
| C8 | Port exhaustion | Many rapid tests | Ports released correctly |

---

## 5. ERROR RECOVERY SCENARIOS

### 5.1 Network Failures
| # | Test | Failure | Recovery |
|---|------|---------|----------|
| E1 | Agent disconnect | Kill agent mid-test | UI shows error, can retry |
| E2 | Network cable pull | Physical disconnect | Test fails gracefully |
| E3 | Agent restart | Restart during test | Test marked failed, can restart |

### 5.2 Backend Failures
| # | Test | Failure | Recovery |
|---|------|---------|----------|
| E4 | Backend crash | Kill kiosk-backend | UI reconnects on restart |
| E5 | Database unavailable | Storage error | Test runs, results cached |

### 5.3 User-Initiated Interrupts
| # | Test | Action | Expected |
|---|------|--------|----------|
| E6 | Stop mid-test | Click Stop | Clean shutdown, partial results |
| E7 | Emergency stop | Hit E-Stop | All tests halt immediately |
| E8 | Navigate away | Leave page mid-test | Test continues or warns |
| E9 | Browser refresh | F5 during test | Reconnects to running test |

---

## 6. CONFIGURATION EDGE CASES

### 6.1 Settings Persistence
| # | Test | Steps | Validation |
|---|------|-------|------------|
| CF1 | Settings survive restart | Change setting, restart | Setting persists |
| CF2 | Invalid saved config | Corrupt localStorage | Defaults restored |
| CF3 | Missing config file | Delete config | Created with defaults |

### 6.2 Channel Mapping
| # | Test | Configuration | Expected |
|---|------|---------------|----------|
| CF4 | No channels mapped | Empty mapping | Warning shown |
| CF5 | All same channel | All map to CH1 | Conflict error |
| CF6 | Mapping to offline port | Disconnected port | Error on test start |

### 6.3 Network Interface Selection
| # | Test | Configuration | Expected |
|---|------|---------------|----------|
| CF7 | No interfaces available | All NICs down | Error message |
| CF8 | Interface changes IP | DHCP renewal | Handled gracefully |
| CF9 | Invalid interface name | "eth99" | Error: not found |

---

## 7. SPECIAL TRAFFIC TYPE TESTS

### 7.1 Video Validation (video-4k60, video-1080p30)
| # | Test | Scenario | Expected |
|---|------|----------|----------|
| V1 | Valid H.264 stream | Correct format | PASS, metrics reported |
| V2 | Corrupt stream | Bit errors | Frame errors counted |
| V3 | Wrong resolution | Send 720p as 4K | Mismatch detected |
| V4 | Stream stops early | Premature EOF | Error reported |

### 7.2 Lidar Validation (lidar-vlp16, lidar-vlp32, lidar-os1-64)
| # | Test | Scenario | Expected |
|---|------|----------|----------|
| LV1 | Perfect stream | All packets received | 0% loss |
| LV2 | 10% packet loss | Drop every 10th | ~10% loss reported |
| LV3 | Out of order | Shuffle packets | OoO count incremented |
| LV4 | Wrong port | Send to wrong UDP port | 0 packets received |
| LV5 | Rotation integrity | Complete rotations | Rotation count accurate |

### 7.3 RS485 Validation (rs485-standard, rs485-fast)
| # | Test | Scenario | Expected |
|---|------|----------|----------|
| RS1 | Echo test | Send/receive match | PASS |
| RS2 | Baud mismatch | Wrong baud rate | Garbage/errors |
| RS3 | Buffer overflow | Rapid burst | Handled or error |

---

## 8. PERFORMANCE & STRESS TESTS

### 8.1 Long Duration Tests
| # | Test | Duration | Validation |
|---|------|----------|------------|
| ST1 | 5-minute test | 300 seconds | Completes without issues |
| ST2 | Memory stability | 5 minutes | No memory growth |
| ST3 | Plot performance | 5 minutes of data | UI remains responsive |

### 8.2 High Throughput Tests
| # | Test | Bandwidth | Validation |
|---|------|-----------|------------|
| ST4 | 1 Gbps sustained | Full link speed | Stable throughput |
| ST5 | 8 x 100 Mbps | 800 Mbps aggregate | All channels perform |

### 8.3 Rapid Test Cycles
| # | Test | Scenario | Validation |
|---|------|----------|------------|
| ST6 | 10 tests in 2 minutes | Start/stop rapidly | All complete correctly |
| ST7 | Rapid profile switches | Change profile each test | Correct profile applied |

---

## 9. ACCESSIBILITY & USABILITY

### 9.1 Keyboard Navigation
| # | Test | Action | Expected |
|---|------|--------|----------|
| A1 | Tab through controls | Tab key | Logical order |
| A2 | Enter to activate | Press Enter | Button activates |
| A3 | Escape to cancel | Press Escape | Modal closes |

### 9.2 Screen Reader
| # | Test | Element | Expected |
|---|------|---------|----------|
| A4 | Status announcements | Test state changes | Announced to SR |
| A5 | Error announcements | Error occurs | Read aloud |

---

## 10. BROWSER COMPATIBILITY

| # | Browser | Version | Tests |
|---|---------|---------|-------|
| B1 | Chrome | Latest | Full test suite |
| B2 | Firefox | Latest | Full test suite |
| B3 | Chromium (Kiosk) | Embedded | Full test suite |

---

## Priority Order for Testing

### P0 - Critical (Must Pass)
- L1, L2, L3 (Basic Load Test)
- P1, P2 (Production Test)
- E1, E6, E7 (Error Recovery)

### P1 - High (Should Pass)
- All duration boundaries (LE1-LE5)
- Channel configuration (LE10-LE13)
- Concurrent operations (C1-C5)
- Lidar validation (LV1-LV5)

### P2 - Medium (Nice to Have)
- Profile editor edge cases
- Performance tests
- Accessibility tests

### P3 - Low (If Time Permits)
- Browser compatibility
- Extreme stress tests
