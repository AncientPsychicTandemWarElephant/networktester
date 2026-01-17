# SOW-059: Lidar Validator HTTP Response Timing Fix

## Problem Statement

The Lidar validation tests exhibit 100% packet loss because the HTTP response from the agent's `/lidar/start-validator` endpoint is not sent until the background validation task completes (15+ seconds later). This causes the simulator on the kiosk-backend to start sending packets **after** the validator has already stopped listening.

### Observed Behavior

Test logs show the following timing sequence:

```
12:07:06 - Agent: "Lidar validator {id} listening on port 5230"
12:07:21 - Agent: Validator task completes (15 seconds later)
12:07:21 - Agent: HTTP 201 response sent
12:07:22 - Kiosk: Simulation starts (AFTER validator finished!)
```

**Expected behavior**: HTTP response should return within ~100ms of task creation, not after task completion.

### Impact

- All Lidar profile tests fail with 100% packet loss
- 3760 packets sent, 0 received
- RS485 tests may exhibit similar issues (same pattern)

---

## Root Cause Analysis

### Code Flow Trace

1. **kiosk-backend/api/load_test.py** (`run_lidar_test` @ line 881):
   ```python
   # Step 1: Start validator on Agent
   validator_response = await agent_client.start_lidar_validator(
       port=lidar_port,
       duration=duration,
       profile=traffic_type,
   )
   # Step 2: Wait 500ms for validator readiness
   await asyncio.sleep(0.5)
   # Step 3: Start simulation (TOO LATE - validator already finished!)
   ```

2. **kiosk-backend/services/agent_client.py** (`start_lidar_validator` @ line 852):
   ```python
   response = await client.post(
       "/lidar/start-validator",
       json={...},
       timeout=30.0,  # Waits up to 30s for response
   )
   ```

3. **agent/api/lidar.py** (`start_lidar_validator` @ line 47):
   ```python
   validator_id = await validator.start_validator(...)
   return {"validator_id": validator_id, "status": "listening", ...}
   ```

4. **agent/services/lidar_validator.py** (`start_validator` @ line 213):
   ```python
   # Line 270 - Log message appears
   logger.info(f"Lidar validator {validator_id} listening on port {port}")

   # Line 274-276 - Task creation (PROBLEM AREA)
   loop = asyncio.get_event_loop()
   task = loop.create_task(self._receive_packets(validator_id, duration + 10))
   session._task = task

   return validator_id  # Should return immediately, but doesn't
   ```

### Identified Issues

#### Issue 1: Deprecated Event Loop Pattern

The code uses `asyncio.get_event_loop()` which is deprecated in Python 3.10+ and can return unexpected results when called from a coroutine:

```python
loop = asyncio.get_event_loop()  # May not be the running loop!
task = loop.create_task(...)
```

In Python 3.10+, this raises a `DeprecationWarning` and may return a newly created loop instead of the running loop, causing the task to be scheduled on the wrong loop.

#### Issue 2: No Yield Point After Task Creation

After `create_task()`, there's no explicit yield point (like `await asyncio.sleep(0)`) to allow the event loop to process the response before the task starts consuming resources.

#### Issue 3: Task Reference Holding

The task is stored on the session object:
```python
session._task = task
```

While this shouldn't block, it creates a strong reference that might interact unexpectedly with garbage collection or event loop behavior.

#### Issue 4: FastAPI Background Task Pattern Not Used

FastAPI has a built-in `BackgroundTasks` feature specifically designed for this use case. The current implementation bypasses this in favor of manual task management.

---

## Proposed Solution

### Option A: Use `asyncio.create_task()` with Yield Point (Recommended)

Replace the deprecated pattern with the modern asyncio approach:

**File: `packages/agent/src/services/lidar_validator.py`**

```python
# Current (line 272-276):
# Start background task to receive packets
# Use ensure_future to avoid blocking on task completion
loop = asyncio.get_event_loop()
task = loop.create_task(self._receive_packets(validator_id, duration + 10))
session._task = task

return validator_id

# Proposed:
# Start background task to receive packets
# Use asyncio.create_task() which automatically uses the running loop
task = asyncio.create_task(self._receive_packets(validator_id, duration + 10))
session._task = task

# Yield to event loop to ensure task is scheduled before returning
# This allows the HTTP response to be sent immediately
await asyncio.sleep(0)

return validator_id
```

### Option B: Use FastAPI BackgroundTasks

Move task creation to the API layer using FastAPI's built-in mechanism:

**File: `packages/agent/src/api/lidar.py`**

```python
from fastapi import BackgroundTasks

@router.post("/lidar/start-validator", status_code=201)
async def start_lidar_validator(
    request: Request,
    body: LidarStartValidatorRequest,
    background_tasks: BackgroundTasks,  # FastAPI injects this
):
    validator = get_lidar_validator()

    # Create session and socket (synchronous setup)
    validator_id = validator.prepare_validator(
        port=body.port,
        duration=body.duration,
        profile=body.profile,
    )

    # Schedule packet reception as background task
    background_tasks.add_task(
        validator.receive_packets,
        validator_id,
        body.duration + 10,
    )

    return {
        "validator_id": validator_id,
        "status": "listening",
        ...
    }
```

This requires refactoring `start_validator()` into `prepare_validator()` (sync setup) and `receive_packets()` (background work).

### Option C: Fire-and-Forget with Task Name (Alternative)

Use named tasks for better debugging:

```python
task = asyncio.create_task(
    self._receive_packets(validator_id, duration + 10),
    name=f"lidar-validator-{validator_id}"
)
session._task = task

# Explicitly don't await the task
return validator_id
```

---

## Implemented Solution: FastAPI BackgroundTasks (Option B)

**Note**: Option A (`asyncio.create_task()` + `await asyncio.sleep(0)`) was attempted first but
failed because any `await` after `create_task()` yields control to the event loop, which then
runs the scheduled task to completion before returning to the caller. This is a fundamental
asyncio behavior, not a bug.

The final implementation uses **FastAPI BackgroundTasks**, which guarantees the HTTP response
is sent before the background task runs by executing the task in a separate thread pool.

### Implementation Details

**Results**: HTTP response time reduced from **20+ seconds to 18 milliseconds** (1000x improvement)

1. **Modified `packages/agent/src/api/lidar.py`**:
   ```python
   from fastapi import BackgroundTasks

   @router.post("/lidar/start-validator", status_code=201)
   async def start_lidar_validator(
       request: Request,
       body: LidarStartValidatorRequest,
       background_tasks: BackgroundTasks,  # FastAPI injects this
   ):
       validator = get_lidar_validator()

       # SOW-059: Use prepare_validator to set up socket without starting task
       validator_id = await validator.prepare_validator(
           port=body.port,
           duration=body.duration,
           profile=body.profile,
       )

       # SOW-059: Schedule packet receiving as FastAPI background task
       # This ensures HTTP response is sent BEFORE the task runs
       background_tasks.add_task(
           validator.run_receive_packets,
           validator_id,
           body.duration + 10,
       )

       return {"validator_id": validator_id, "status": "listening", ...}
   ```

2. **Added to `packages/agent/src/services/lidar_validator.py`**:
   ```python
   async def prepare_validator(self, port, duration, profile) -> str:
       """Prepare socket and session without starting background task."""
       # Create socket, bind, set status to "listening"
       # Return validator_id

   def run_receive_packets(self, validator_id: str, timeout: int) -> None:
       """Sync wrapper for BackgroundTasks (runs in thread pool)."""
       asyncio.run(self._receive_packets(validator_id, timeout))
   ```

3. **Verification test**:
   ```bash
   AGENT_IP=10.42.0.51 bash scripts/test-sow059-timing.sh
   ```

   **Result**: Response time = 0.018849s ✅

---

## Testing Plan

### Test 1: HTTP Response Timing (Critical)

**Purpose**: Verify the API returns within 500ms, not 15+ seconds.

```bash
#!/bin/bash
# scripts/test-sow059-timing.sh - Run against Agent API

AGENT_IP="${AGENT_IP:-10.42.0.51}"
AGENT_PORT="${AGENT_PORT:-8080}"
MAX_RESPONSE_TIME="1.0"  # seconds

echo "=== SOW-059 HTTP Response Timing Test ==="
echo "Testing: http://${AGENT_IP}:${AGENT_PORT}/api/v1/lidar/start-validator"

# Test with 10-second duration validator
RESPONSE=$(curl -s -X POST "http://${AGENT_IP}:${AGENT_PORT}/api/v1/lidar/start-validator" \
  -H 'Content-Type: application/json' \
  -d '{"port": 5235, "duration": 10, "profile": "lidar-vlp16"}' \
  -w '\n{"response_time": %{time_total}}' \
  --max-time 30)

# Extract response time
RESPONSE_TIME=$(echo "$RESPONSE" | tail -1 | jq -r '.response_time')
VALIDATOR_ID=$(echo "$RESPONSE" | head -1 | jq -r '.validator_id')

echo "Response time: ${RESPONSE_TIME}s"
echo "Validator ID: ${VALIDATOR_ID}"

# Cleanup validator
if [ -n "$VALIDATOR_ID" ] && [ "$VALIDATOR_ID" != "null" ]; then
  curl -s -X POST "http://${AGENT_IP}:${AGENT_PORT}/api/v1/lidar/${VALIDATOR_ID}/stop" > /dev/null
fi

# Check if response time is acceptable
if (( $(echo "$RESPONSE_TIME < $MAX_RESPONSE_TIME" | bc -l) )); then
  echo "✅ PASS: Response time ${RESPONSE_TIME}s < ${MAX_RESPONSE_TIME}s"
  exit 0
else
  echo "❌ FAIL: Response time ${RESPONSE_TIME}s >= ${MAX_RESPONSE_TIME}s (expected < ${MAX_RESPONSE_TIME}s)"
  exit 1
fi
```

**Pass Criteria**: Response time < 1.0 second (previously ~15 seconds)

### Test 2: End-to-End Lidar Packet Loss Test

**Purpose**: Verify packets are actually received (not 100% loss).

```bash
#!/bin/bash
# scripts/test-sow059-e2e.sh - Full end-to-end test

KIOSK_IP="${KIOSK_IP:-127.0.0.1}"
KIOSK_PORT="${KIOSK_PORT:-3001}"
MAX_LOSS_PERCENT="5.0"

echo "=== SOW-059 End-to-End Lidar Test ==="

# Start a quick Lidar load test
RESPONSE=$(curl -s -X POST "http://${KIOSK_IP}:${KIOSK_PORT}/api/v1/load-test/start" \
  -H 'Content-Type: application/json' \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 5,
    "test_method": "event-chunked",
    "events": [{
      "time": 0,
      "name": "LidarTest",
      "channelConfigs": [{"channel": "CH 1", "trafficType": "lidar-vlp16"}]
    }]
  }')

SESSION_ID=$(echo "$RESPONSE" | jq -r '.session_id')
echo "Session ID: ${SESSION_ID}"

# Wait for test to complete
echo "Waiting for test completion..."
sleep 8

# Get results
RESULTS=$(curl -s "http://${KIOSK_IP}:${KIOSK_PORT}/api/v1/load-test/results/${SESSION_ID}")

# Extract Lidar metrics
PACKETS_SENT=$(echo "$RESULTS" | jq -r '.segments[0].port_results[0].lidarMetrics.packetsSent // 0')
PACKETS_RECV=$(echo "$RESULTS" | jq -r '.segments[0].port_results[0].lidarMetrics.packetsReceived // 0')
LOSS_PCT=$(echo "$RESULTS" | jq -r '.segments[0].port_results[0].lossPercent // 100')

echo "Packets Sent: ${PACKETS_SENT}"
echo "Packets Received: ${PACKETS_RECV}"
echo "Loss Percent: ${LOSS_PCT}%"

# Check pass criteria
if (( $(echo "$LOSS_PCT < $MAX_LOSS_PERCENT" | bc -l) )); then
  echo "✅ PASS: Packet loss ${LOSS_PCT}% < ${MAX_LOSS_PERCENT}%"
  exit 0
else
  echo "❌ FAIL: Packet loss ${LOSS_PCT}% >= ${MAX_LOSS_PERCENT}% (target < ${MAX_LOSS_PERCENT}%)"
  exit 1
fi
```

**Pass Criteria**: Packet loss < 5% (previously 100%)

### Test 3: Validator Ready-Before-Sender Test

**Purpose**: Verify validator is listening BEFORE packets arrive.

```bash
#!/bin/bash
# scripts/test-sow059-sequence.sh - Timing sequence validation

echo "=== SOW-059 Sequence Timing Test ==="

# This test verifies the correct sequence:
# 1. Validator starts listening (T=0)
# 2. HTTP response returns (T < 0.5s)
# 3. Simulator starts sending (T ~ 0.5s)
# 4. Packets are received (T > 0.5s)

AGENT_IP="${AGENT_IP:-10.42.0.51}"

# Start validator and capture timing
echo "Starting validator..."
START_TIME=$(date +%s.%N)

VALIDATOR_RESPONSE=$(curl -s -X POST "http://${AGENT_IP}:8080/api/v1/lidar/start-validator" \
  -H 'Content-Type: application/json' \
  -d '{"port": 5236, "duration": 5, "profile": "lidar-vlp16"}')

RESPONSE_TIME=$(date +%s.%N)
ELAPSED=$(echo "$RESPONSE_TIME - $START_TIME" | bc)

VALIDATOR_ID=$(echo "$VALIDATOR_RESPONSE" | jq -r '.validator_id')
STATUS=$(echo "$VALIDATOR_RESPONSE" | jq -r '.status')

echo "Validator ID: ${VALIDATOR_ID}"
echo "Status: ${STATUS}"
echo "HTTP Response Time: ${ELAPSED}s"

# Check status is "listening" (not "completed")
if [ "$STATUS" != "listening" ]; then
  echo "❌ FAIL: Expected status 'listening', got '${STATUS}'"
  exit 1
fi

# Check response time
if (( $(echo "$ELAPSED < 1.0" | bc -l) )); then
  echo "✅ HTTP response returned quickly (${ELAPSED}s)"
else
  echo "❌ FAIL: HTTP response too slow (${ELAPSED}s)"
  exit 1
fi

# Verify validator is still running
sleep 0.5
STATUS_CHECK=$(curl -s "http://${AGENT_IP}:8080/api/v1/lidar/${VALIDATOR_ID}/status" | jq -r '.status')

if [ "$STATUS_CHECK" = "listening" ] || [ "$STATUS_CHECK" = "receiving" ]; then
  echo "✅ Validator still active after 0.5s (status: ${STATUS_CHECK})"
else
  echo "❌ FAIL: Validator not active after 0.5s (status: ${STATUS_CHECK})"
  exit 1
fi

# Cleanup
curl -s -X POST "http://${AGENT_IP}:8080/api/v1/lidar/${VALIDATOR_ID}/stop" > /dev/null

echo "✅ PASS: Sequence timing test passed"
exit 0
```

**Pass Criteria**:
- HTTP response < 1s
- Status = "listening" on response
- Validator still active 0.5s after response

### Test 4: Unit Test (pytest)

**File**: `packages/agent/tests/test_lidar_timing.py`

```python
"""SOW-059: Lidar validator timing tests."""
import asyncio
import time
import pytest


class TestLidarValidatorTiming:
    """Test suite for SOW-059 timing fix."""

    @pytest.fixture
    def validator(self):
        """Create fresh validator instance."""
        from packages.agent.src.services.lidar_validator import LidarValidator
        return LidarValidator()

    @pytest.mark.asyncio
    async def test_start_validator_returns_within_1_second(self, validator):
        """SOW-059: start_validator must return within 1 second."""
        start = time.monotonic()

        validator_id = await validator.start_validator(
            port=5237,
            duration=10,  # 10-second duration
            profile="lidar-vlp16",
        )

        elapsed = time.monotonic() - start

        # Cleanup
        validator.stop_validator(validator_id)

        # Must return in < 1 second, regardless of duration
        assert elapsed < 1.0, f"start_validator took {elapsed:.2f}s, expected < 1.0s"
        assert validator_id is not None

    @pytest.mark.asyncio
    async def test_validator_is_listening_on_return(self, validator):
        """SOW-059: Validator must be in 'listening' state when function returns."""
        validator_id = await validator.start_validator(
            port=5238,
            duration=5,
            profile="lidar-vlp16",
        )

        # Check status immediately after return
        status = validator.get_validator_status(validator_id)

        # Cleanup
        validator.stop_validator(validator_id)

        # Should be listening, not completed
        assert status is not None
        assert status.get("status") in ("listening", "receiving"), \
            f"Expected 'listening' or 'receiving', got '{status.get('status')}'"

    @pytest.mark.asyncio
    async def test_validator_still_active_after_500ms(self, validator):
        """SOW-059: Validator must still be active 500ms after start."""
        validator_id = await validator.start_validator(
            port=5239,
            duration=5,
            profile="lidar-vlp16",
        )

        # Wait 500ms (time for sender to start)
        await asyncio.sleep(0.5)

        status = validator.get_validator_status(validator_id)

        # Cleanup
        validator.stop_validator(validator_id)

        # Must still be running
        assert status is not None
        assert status.get("status") in ("listening", "receiving"), \
            f"Validator not active after 500ms: {status.get('status')}"

    @pytest.mark.asyncio
    async def test_multiple_validators_concurrent(self, validator):
        """SOW-059: Multiple validators should all return quickly."""
        start = time.monotonic()

        # Start 3 validators concurrently
        tasks = [
            validator.start_validator(port=5230 + i, duration=5, profile="lidar-vlp16")
            for i in range(3)
        ]
        validator_ids = await asyncio.gather(*tasks)

        elapsed = time.monotonic() - start

        # Cleanup
        for vid in validator_ids:
            validator.stop_validator(vid)

        # All 3 should complete within 2 seconds total
        assert elapsed < 2.0, f"3 concurrent validators took {elapsed:.2f}s"
        assert len(validator_ids) == 3
```

**Run**: `pytest packages/agent/tests/test_lidar_timing.py -v`

### Test 5: All Lidar Profiles Integration Test

```bash
#!/bin/bash
# scripts/test-sow059-all-profiles.sh - Test all Lidar profiles

PROFILES=("lidar-vlp16" "lidar-vlp32" "lidar-os1-64" "lidar-mid360")
PASSED=0
FAILED=0

echo "=== SOW-059 All Profiles Test ==="

for PROFILE in "${PROFILES[@]}"; do
  echo -n "Testing ${PROFILE}... "

  RESPONSE=$(curl -s -X POST 'http://127.0.0.1:3001/api/v1/load-test/start' \
    -H 'Content-Type: application/json' \
    -d "{
      \"ports\": [\"port1\"],
      \"duration_seconds\": 3,
      \"test_method\": \"event-chunked\",
      \"events\": [{
        \"time\": 0,
        \"name\": \"Test\",
        \"channelConfigs\": [{\"channel\": \"CH 1\", \"trafficType\": \"${PROFILE}\"}]
      }]
    }")

  SESSION_ID=$(echo "$RESPONSE" | jq -r '.session_id')
  sleep 6

  RESULTS=$(curl -s "http://127.0.0.1:3001/api/v1/load-test/results/${SESSION_ID}")
  LOSS=$(echo "$RESULTS" | jq -r '.segments[0].port_results[0].lossPercent // 100')

  if (( $(echo "$LOSS < 10" | bc -l) )); then
    echo "✅ PASS (loss: ${LOSS}%)"
    ((PASSED++))
  else
    echo "❌ FAIL (loss: ${LOSS}%)"
    ((FAILED++))
  fi
done

echo ""
echo "=== Results: ${PASSED} passed, ${FAILED} failed ==="
[ $FAILED -eq 0 ] && exit 0 || exit 1
```

### Acceptance Criteria Summary

| Test | Criteria | Pre-Fix | Post-Fix Target |
|------|----------|---------|-----------------|
| HTTP Response Time | < 1.0s | ~15s | < 0.5s |
| Packet Loss (VLP-16) | < 5% | 100% | < 1% |
| Packet Loss (VLP-32) | < 5% | 100% | < 1% |
| Packet Loss (OS1-64) | < 5% | 100% | < 2% |
| Packet Loss (MID-360) | < 5% | 100% | < 2% |
| Validator Status on Return | "listening" | N/A | "listening" |
| Validator Active at T+0.5s | Yes | No | Yes |

---

## Risks and Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Background task starts before socket is ready | Low | Medium | Socket is created before task, no race condition |
| Task not cleaned up on error | Low | Low | Existing finally block handles cleanup |
| Python version compatibility | Low | Low | `asyncio.create_task()` available since Python 3.7 |
| Existing tests break | Low | Low | Tests should run faster, not slower |

---

## Definition of Done

- [ ] `start_validator()` returns HTTP response within 500ms
- [ ] Lidar tests pass with < 2% packet loss
- [ ] RS485 tests (if affected) also fixed
- [ ] No regression in existing iperf3 tests
- [ ] All 12 Lidar profile tests pass

---

## Files Modified

| File | Change |
|------|--------|
| `packages/agent/src/api/lidar.py` | Added `BackgroundTasks` parameter, refactored to use `prepare_validator()` + `run_receive_packets()` |
| `packages/agent/src/services/lidar_validator.py` | Added `prepare_validator()` and `run_receive_packets()` methods |
| `scripts/test-sow059-timing.sh` | New test script for HTTP response timing validation |

**Note**: RS485 responder uses a similar pattern but may not exhibit the same issue since it uses TCP (connection-oriented). Monitor for similar issues if observed.

---

## Appendix: Why This Happens

### The `get_event_loop()` Problem

In Python 3.10+, `asyncio.get_event_loop()` has subtle behavior changes:

1. When called from a **coroutine** (our case), it may return the running loop OR create a new one
2. When called from **non-async code**, it creates a new loop if none exists

The recommended pattern since Python 3.7 is:
- `asyncio.get_running_loop()` - Get the currently running loop (only works inside async)
- `asyncio.create_task()` - Automatically uses the running loop

### Why `await asyncio.sleep(0)` Helps

This is a "cooperative yield" - it tells the event loop "I'm done for now, process other work." Without this:

1. `create_task()` schedules the task
2. Function returns immediately
3. FastAPI processes the return value
4. **BUT** - if the event loop is "busy" with the new task, the response might be delayed

With `await asyncio.sleep(0)`:

1. `create_task()` schedules the task
2. `await asyncio.sleep(0)` yields control
3. Event loop sees: "I have a scheduled task AND a pending response"
4. Event loop sends response (higher priority than new tasks in some implementations)
5. Event loop then runs the scheduled task

---

## References

- Python asyncio documentation: https://docs.python.org/3/library/asyncio-task.html
- FastAPI BackgroundTasks: https://fastapi.tiangolo.com/tutorial/background-tasks/
- SOW-045: Lidar traffic validation (original implementation)
- SOW-046: RS485 serial traffic (similar pattern)
