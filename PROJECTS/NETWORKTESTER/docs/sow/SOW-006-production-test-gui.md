# SOW-006: Kiosk GUI - Production Test

## Overview

**Purpose:** GUI for verifying fiber tether and Brix module ports work correctly. Used for new robot checkout before shipping.

**Location:** Kiosk Pi (10.42.0.50)

**Technology:** React + TypeScript + Tailwind CSS (in Chromium kiosk mode)

**Display:** 1920x1080 touchscreen, landscape orientation

## Requirements

### Functional Requirements

1. **Tether Test**
   - Verify fiber tether link is up
   - Confirm 1Gbps connection speed
   - Run throughput test to verify capacity

2. **Port-by-Port Testing**
   - Test each Brix module port sequentially
   - Check link status and speed
   - Run brief throughput test per port
   - Pass/fail determination per port

3. **Progress Display**
   - Visual diagram of tester → tether → Brix
   - Port status indicators (pending, testing, pass, fail)
   - Current test metrics
   - Overall progress bar

4. **Results Summary**
   - Pass/fail for each port
   - Throughput achieved per port
   - Overall pass/fail verdict

### Non-Functional Requirements

| Requirement | Target | Measurement |
|-------------|--------|-------------|
| Touch Target Size | >= 60px | All interactive elements |
| Test Duration | ~10 seconds | Per port test time |
| Metrics Update | 500ms | Live throughput refresh |
| Total Test Time | ~70 seconds | 6 ports at 10s + overhead |
| Memory Usage | < 100MB | During active test |

1. **Test Duration:** ~10 seconds per port
2. **Touch Controls:** Large start/stop buttons (minimum 60px height)
3. **Visual Feedback:** Clear status colors and icons

### Accessibility Requirements

| Requirement | Implementation |
|-------------|----------------|
| Keyboard Navigation | Tab through buttons, Enter/Space to activate |
| Focus Indicators | Visible focus ring (3px outline) on controls |
| ARIA Labels | Buttons and status have descriptive aria-labels |
| Live Regions | Test status updates announced via aria-live |
| Color Contrast | Minimum 4.5:1 ratio for all text |

## Screen Layout

```
┌────────────────────────────────────────────────────────────────────────────────────────────────┐
│  ◄ BACK                          PRODUCTION TEST                         Agent: ● CONNECTED   │
│══════════════════════════════════════════════════════════════════════════════════════════════════│
│                                                                                                │
│   ┌─────────────────────────────────────────────────────────────────────────────────────────┐  │
│   │                              TETHER & BRIX MODULE TEST                                   │  │
│   │                                                                                          │  │
│   │    ┌────────┐         ══════════════         ┌─────────────────────────────────────┐    │  │
│   │    │ TESTER │═════════  FIBER TETHER  ═══════│           BRIX MODULE               │    │  │
│   │    │        │         ══════════════         │  ┌─────┬─────┬─────┬─────┬─────┐   │    │  │
│   │    └────────┘              ✓ OK              │  │ P1  │ P2  │ P3  │ P4  │ P5  │   │    │  │
│   │                                              │  │  ✓  │  ✓  │ ▶   │  ○  │  ○  │   │    │  │
│   │                                              │  └─────┴─────┴─────┴─────┴─────┘   │    │  │
│   │                                              └─────────────────────────────────────┘    │  │
│   └─────────────────────────────────────────────────────────────────────────────────────────┘  │
│                                                                                                │
│   ┌─────────────────────────────────────────────────────────────────────────────────────────┐  │
│   │  PORT STATUS                                                                             │  │
│   │  ┌─────────────┬─────────────┬─────────────┬─────────────┬─────────────────────────────┐│  │
│   │  │    PORT     │    LINK     │    SPEED    │  THROUGHPUT │           STATUS            ││  │
│   │  ├─────────────┼─────────────┼─────────────┼─────────────┼─────────────────────────────┤│  │
│   │  │  Tether     │     UP      │   1 Gbps    │   946 Mbps  │      ✓ PASS                 ││  │
│   │  │  Port 1     │     UP      │   1 Gbps    │   943 Mbps  │      ✓ PASS                 ││  │
│   │  │  Port 2     │     UP      │   1 Gbps    │   941 Mbps  │      ✓ PASS                 ││  │
│   │  │  Port 3     │     UP      │   1 Gbps    │   ---       │      ▶ TESTING...           ││  │
│   │  │  Port 4     │     --      │   --        │   ---       │      ○ PENDING              ││  │
│   │  │  Port 5     │     --      │   --        │   ---       │      ○ PENDING              ││  │
│   │  └─────────────┴─────────────┴─────────────┴─────────────┴─────────────────────────────┘│  │
│   └─────────────────────────────────────────────────────────────────────────────────────────┘  │
│                                                                                                │
│   ┌───────────────────────────────────────┐    ┌───────────────────────────────────────────┐  │
│   │  CURRENT TEST: Port 3                 │    │  OVERALL PROGRESS                         │  │
│   │  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │    │  ████████████░░░░░░░░  3/6 ports         │  │
│   │  Throughput: 847 Mbps                 │    │                                           │  │
│   │  Elapsed: 4.2s / 10s                  │    │  Passed: 3   Failed: 0   Pending: 3      │  │
│   └───────────────────────────────────────┘    └───────────────────────────────────────────┘  │
│                                                                                                │
│────────────────────────────────────────────────────────────────────────────────────────────────│
│                                                                                                │
│      ┌─────────────────────────┐                      ┌─────────────────────────┐             │
│      │                         │                      │                         │             │
│      │      START TEST         │                      │      STOP TEST          │             │
│      │                         │                      │                         │             │
│      └─────────────────────────┘                      └─────────────────────────┘             │
│                                                                                                │
└────────────────────────────────────────────────────────────────────────────────────────────────┘
```

## Layout Specifications

### Header Bar (60px height)
| Element | Position | Size | Content |
|---------|----------|------|---------|
| Back Button | Left | 100px | "◄ BACK" |
| Title | Center | 300px | "PRODUCTION TEST" |
| Agent Status | Right | 250px | "Agent: ● STATUS" |

### Diagram Panel (200px height)
Visual representation of test setup:
- Tester box (left)
- Fiber tether connection line with status
- Brix module box (right) with port indicators

### Port Status Table
| Column | Width | Content |
|--------|-------|---------|
| PORT | 120px | Port name/number |
| LINK | 100px | UP / DOWN / -- |
| SPEED | 100px | 1 Gbps / 100 Mbps / -- |
| THROUGHPUT | 120px | Measured Mbps |
| STATUS | 200px | Icon + text |

### Status Icons
| Status | Icon | Color | Text |
|--------|------|-------|------|
| Pending | ○ | Gray (#6b7280) | "PENDING" |
| Testing | ▶ | Blue (#3b82f6) | "TESTING..." |
| Pass | ✓ | Green (#22c55e) | "PASS" |
| Fail | ✗ | Red (#ef4444) | "FAIL" |
| Skipped | ⊘ | Yellow (#eab308) | "SKIPPED" |

### Current Test Panel (left)
- Port being tested
- Live throughput reading
- Elapsed time / total time
- Progress bar for current port

### Overall Progress Panel (right)
- Progress bar (ports completed / total)
- Count of passed, failed, pending

### Control Buttons
| Button | Size | State |
|--------|------|-------|
| START TEST | 250px × 80px (min 60px) | Enabled when idle, Agent connected |
| STOP TEST | 250px × 80px (min 60px) | Enabled when running |
| BACK | 100px × 60px | Always enabled |

## Test Flow

### Sequence
```
1. User taps START TEST
2. Test tether connection first
   - Check link status
   - Measure throughput (10s)
   - Record pass/fail
3. For each Brix port (1 to N):
   - Check link status
   - If link up, measure throughput (10s)
   - If link down, mark as FAIL
   - Record results
4. Display overall results
5. User can tap BACK or run again
```

### Pass/Fail Criteria
| Check | Pass Condition | Fail Condition |
|-------|----------------|----------------|
| Link | UP | DOWN |
| Speed | 1 Gbps | < 1 Gbps |
| Throughput | > 900 Mbps | < 900 Mbps |

### Overall Result
- **PASS:** All ports pass all checks
- **FAIL:** Any port fails any check

## Test Configuration

### Settings (from Settings screen)
```python
PRODUCTION_TEST_CONFIG = {
    "test_duration_seconds": 10,      # Per-port test duration
    "throughput_threshold_mbps": 900, # Minimum acceptable throughput
    "speed_threshold_gbps": 1,        # Expected link speed
    "ports_to_test": ["tether", "port1", "port2", "port3", "port4", "port5"],
    "parallel_streams": 1,            # iperf3 streams
    "skip_disconnected": False        # If True, skip ports with no link
}
```

## API Integration

### Start Test
```python
async def start_production_test(config: ProductionTestConfig):
    """Start sequential port testing."""
    results = []

    for port in config.ports_to_test:
        # Update UI: port is now testing
        yield PortStatus(port, "testing")

        # Run test via Agent API
        result = await run_port_test(port, config.test_duration_seconds)

        # Update UI: port result
        yield PortStatus(port, "pass" if result.passed else "fail", result)
        results.append(result)

    # Return overall result
    return ProductionTestResult(
        passed=all(r.passed for r in results),
        port_results=results
    )
```

### Port Test
```python
async def run_port_test(port: str, duration: int) -> PortTestResult:
    """Test a single port."""
    # 1. Check link status
    link = await check_link_status(port)
    if not link.up:
        return PortTestResult(port, passed=False, reason="Link down")

    # 2. Check speed
    if link.speed_gbps < 1:
        return PortTestResult(port, passed=False, reason=f"Speed {link.speed_mbps}Mbps")

    # 3. Run throughput test
    throughput = await run_iperf3_test(duration)
    if throughput.mbps < 900:
        return PortTestResult(port, passed=False, reason=f"Throughput {throughput.mbps}Mbps")

    return PortTestResult(port, passed=True, throughput_mbps=throughput.mbps)
```

## Screen States

### Idle State
- START TEST button enabled
- STOP TEST button disabled
- Port table shows all pending
- No current test info

### Running State
- START TEST button disabled
- STOP TEST button enabled
- Port table updates as tests complete
- Current test panel shows live metrics

### Completed State
- START TEST button enabled (for re-run)
- STOP TEST button disabled
- Port table shows all results
- Current test panel shows "COMPLETE"
- Overall result displayed prominently

### Stopped State (user cancelled)
- Same as idle, but shows partial results
- Incomplete ports marked as "SKIPPED"

## Results Display

### Test Complete Overlay (optional)
```
┌─────────────────────────────────────────────────┐
│                                                 │
│              PRODUCTION TEST                    │
│                                                 │
│         ████  ALL PORTS PASSED  ████           │
│                   ✓                             │
│                                                 │
│    Tether: 946 Mbps  ✓                         │
│    Port 1: 943 Mbps  ✓                         │
│    Port 2: 941 Mbps  ✓                         │
│    Port 3: 938 Mbps  ✓                         │
│    Port 4: 940 Mbps  ✓                         │
│    Port 5: 942 Mbps  ✓                         │
│                                                 │
│    Total Time: 1m 02s                          │
│                                                 │
│         ┌───────────────────────┐              │
│         │         OK            │              │
│         └───────────────────────┘              │
│                                                 │
└─────────────────────────────────────────────────┘
```

## File Structure

```
packages/kiosk-ui/
└── src/
    └── pages/
        └── ProductionTest/
            ├── index.tsx              # Main page
            ├── TestScreen.tsx         # Test running UI
            └── ResultsScreen.tsx      # Final results
    └── components/
        └── ProductionTest/
            ├── DiagramPanel.tsx       # Tester → Tether → Brix visual
            ├── PortStatusTable.tsx    # Port results table
            ├── TestProgress.tsx       # Progress bars and counters
            └── ResultOverlay.tsx      # Test complete popup
```

## Acceptance Criteria

### Must Have
- [ ] Visual diagram of test setup
- [ ] Port status table with all columns
- [ ] Sequential testing of tether + all ports
- [ ] Live throughput display during test
- [ ] Pass/fail per port with clear indicators
- [ ] Overall pass/fail result
- [ ] START/STOP buttons work correctly

### Should Have
- [ ] Progress bar for current test
- [ ] Overall progress bar
- [ ] Test complete overlay/summary
- [ ] Back button returns to main menu

### Could Have
- [ ] Skip individual ports
- [ ] Re-test single port
- [ ] Export results

## Test Plan

1. **Unit Tests**
   - Test pass/fail logic
   - Test state transitions

2. **Integration Tests**
   - Mock Agent API responses
   - Test full flow with simulated ports

3. **Manual Tests**
   - Run on actual Pi with Agent
   - Verify touch responsiveness
   - Test with intentional failures

## Estimated Effort

- Screen layout: 1.5 hours
- Diagram component: 1 hour
- Port status table: 1 hour
- Test flow logic: 1.5 hours
- API integration: 1 hour
- Result overlay: 30 min
- Testing: 1.5 hours

**Total: ~8 hours**
