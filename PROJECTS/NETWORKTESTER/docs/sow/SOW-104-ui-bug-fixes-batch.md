# SOW-104: UI Bug Fixes Batch

## Overview

This SOW addresses a batch of UI bugs discovered during testing.

**Priority**: P0 (User-Reported Bugs)
**Effort**: Small-Medium (1-2 days)
**Dependencies**: None

---

## Bug 1: Agent Status Shows "0ms" Always

### Problem
The agent status in the header shows "CONNECTED 10.42.0.51 (0ms)" regardless of actual ping latency. The ping value is not being read correctly from the backend.

### Investigation Findings
- `StatusBar.tsx:66`: Uses `(${pingMs || 0}ms)` which defaults to 0
- `kiosk-backend.ts:59`: Gets `pingMs: response.data.agent.ping_ms`
- The issue is either:
  1. Backend `/health` endpoint not returning `ping_ms` field
  2. Backend not measuring actual ping latency to agent

### Files to Check/Fix
| File | Location |
|------|----------|
| `packages/kiosk-backend/src/api/health.py` | Check if `ping_ms` is being calculated |
| `packages/kiosk-ui/src/api/kiosk-backend.ts` | Verify field mapping |
| `packages/kiosk-ui/src/components/common/StatusBar.tsx` | Fix display logic for ping value |

### Requirements

#### REQ-1.1: Backend Ping Measurement
Backend `/health` endpoint must measure actual round-trip time to agent.

**ROOT CAUSE:** The backend `agent_client.ping()` method returns a **boolean** (True/False), not milliseconds. This is defined in:
- `src/services/agent/core_client.py:19`: `async def ping(self) -> bool`
- `src/services/agent/client.py:60`: `async def ping(self) -> bool`

If code assigns this boolean to `ping_ms`, it displays as "0ms" (False) or "1ms" (True).

**FIX APPROACH:**

The correct helper `get_agent_ping_ms()` already exists in `health.py:69-85` and measures actual round-trip time using `time.monotonic()`.

**BUG LOCATION:** The bug exists at `health.py:150`:
```python
# CURRENT (WRONG) - returns bool, not ms:
ping_ms = await agent_client.ping()
```

**REQUIRED FIX:** Replace line 150 with the correct helper:
```python
# CORRECT - measures actual round-trip time:
ping_ms = await get_agent_ping_ms()
```

**Note:** While `get_agent_ping_ms()` is correctly used elsewhere (e.g., line 257 in `/system/info` endpoint), the primary `/health` endpoint at line 150 still has the bug.

**Search command to confirm fix is complete:**
```bash
grep -n "ping_ms = await agent_client.ping" packages/kiosk-backend/src/
# Should return no results after fix
```

**Verification:** After fix, `pingMs` should be a float like `2.5` (milliseconds), not `True`, `1`, or `0`.

**Import clarification:** The codebase uses `from ..services.agent_client import AgentClientError` (this is correct for the current structure). The `agent_client` module exists and is the correct import path.

#### REQ-1.2: Frontend Display Fix
If `ping_ms` is missing or 0, show "--" instead of "0ms":
```typescript
const pingDisplay = pingMs && pingMs > 0 ? `${pingMs.toFixed(0)}ms` : '--';
return `CONNECTED ${ip || ''} (${pingDisplay})`;
```

### Acceptance Criteria
- [ ] Agent status shows actual latency (typically 1-5ms on LAN)
- [ ] Shows "--" if ping measurement fails

---

## Bug 2: Timeline Excessive Event Markers (Matrix Test)

### Problem
When running Matrix test (or profiles with many events), the timeline shows excessive overlapping event markers that are hard to read. A previous SOW was created to add zooming but it was deferred.

### Investigation Findings
- SOW-069 was created to add horizontal scrolling for 21+ events
- **REQ-1 (Scrolling) was DEFERRED** in v1.2 implementation
- Current percentage-based layout preserves time proportionality but markers overlap
- **Solution:** Keep percentage-based positioning but stretch the canvas width when needed, then make it scrollable. This preserves time proportionality while preventing marker overlap.

### Files to Modify
| File | Changes |
|------|---------|
| `src/components/LoadTest/TimelinePanel.tsx` | Add scroll container or adaptive layout |

### Requirements

#### REQ-2.1: Stretched Percentage-Based Layout
Keep the percentage-based layout (preserving time proportionality) but stretch the timeline canvas beyond the viewport width when there are many events:

- Events < 20: Normal width (100% of container) - current behavior
- Events 20+: Stretch canvas width so minimum event spacing is 24px

**Calculation:**
```typescript
// Minimum 24px between adjacent events
const sortedEvents = [...events].sort((a, b) => a.time - b.time);
let minSpacingPx = Infinity;

for (let i = 1; i < sortedEvents.length; i++) {
  const timeDelta = sortedEvents[i].time - sortedEvents[i - 1].time;
  const percentDelta = (timeDelta / duration) * 100;
  // At 100% width (e.g., 800px), what's the pixel spacing?
  const pxSpacing = (percentDelta / 100) * containerWidth;
  minSpacingPx = Math.min(minSpacingPx, pxSpacing);
}

// If minimum spacing < 24px, stretch the canvas
const stretchFactor = minSpacingPx < 24 ? (24 / minSpacingPx) : 1;
const canvasWidth = containerWidth * stretchFactor;
```

**Key point:** Event positions remain percentage-based (event at 50% of duration stays at 50% of canvas width). The canvas itself just gets wider.

#### REQ-2.2: Draggable/Scrollable Container
Wrap timeline in a horizontally scrollable container:
```tsx
<div
  className="overflow-x-auto overflow-y-hidden"
  style={{ touchAction: 'pan-x' }}
>
  <div style={{ width: `${canvasWidth}px` }}>
    {/* Timeline track with percentage-positioned event markers */}
    {events.map(event => (
      <div style={{ left: `${(event.time / duration) * 100}%` }}>
        {/* marker */}
      </div>
    ))}
  </div>
</div>
```

- Mouse: Native horizontal scroll (shift+wheel or horizontal wheel)
- Touch: Drag left/right to pan along timeline

#### REQ-2.3: Auto-Scroll to Active Event
During test execution, auto-scroll to keep the currently active event visible:
- When a new event becomes active, scroll it to center of viewport
- User manual scroll temporarily disables auto-scroll
- Auto-scroll re-enables at next event boundary (per SOW-069 design)

### Acceptance Criteria
- [ ] Matrix test (66+ events) displays readable markers
- [ ] User can scroll horizontally to see all events
- [ ] Active event stays visible during test execution

---

## Bug 3: Auto-Detect Before Test Start

### Problem
When the user presses "RUN PLAN" without first pressing "Auto Detect", the test fails because no channels are configured. The system should automatically trigger auto-detect if no active channels are detected.

### Investigation Findings
- `startTest()` at line 1190 runs preflight checks but doesn't verify channels are active
- `handleAutoDetect()` exists but must be manually triggered
- Preflight checks verify connectivity but not channel configuration

### Files to Modify
| File | Changes |
|------|---------|
| `src/components/TestPage/hooks/useTestEngine.ts` | Add channel check before test start |
| `src/pages/LoadTest/index.tsx` | Pass auto-detect function to engine |

### Requirements

#### REQ-3.1: Pre-Start Channel Verification
Before starting a load test, check if any channels have non-"off" traffic types:
```typescript
const hasActiveChannels = channelConfigs.some(c => c.trafficType !== 'off');
```

#### REQ-3.2: Auto-Trigger Detection
If no active channels, automatically trigger auto-detect.

**IMPORTANT:** React state is asynchronous. After `await onAutoDetect?.()`, the `channelConfigs` state may not have updated yet. Re-checking state immediately will use stale values.

**Solution:** `onAutoDetect` should return the count of detected channels (or the configs themselves), allowing synchronous verification:

```typescript
// In useTestEngine options interface:
interface UseTestEngineOptions {
  // ... existing options
  onAutoDetect?: () => Promise<number>;  // Returns count of detected channels
}

async function startTest() {
  const hasActiveChannels = channelConfigs.some(c => c.trafficType !== 'off');

  if (!hasActiveChannels) {
    addLogEntry('No channels configured - running auto-detect...', 'info');

    // onAutoDetect returns the count directly - avoids stale state issue
    const detectedCount = await onAutoDetect?.() ?? 0;

    if (detectedCount === 0) {
      addLogEntry('No channels detected - cannot start test', 'error');
      setTestState('idle');
      return;
    }

    addLogEntry(`Detected ${detectedCount} channel(s)`, 'info');

    // Small delay to allow React state to propagate
    await new Promise(resolve => setTimeout(resolve, 100));
  }

  // Continue with preflight checks and test start
}
```

**LoadTest/index.tsx must update handleAutoDetect to return count:**
```typescript
const handleAutoDetect = useCallback(async (): Promise<number> => {
  const result = await api.get('/preflight');
  const interfaces = result.data.interfaces || [];
  const detectedCount = interfaces.filter(i => i.status === 'up').length;

  // Update state (async)
  setChannelConfigs(/* mapped interfaces */);

  // Return count immediately (sync)
  return detectedCount;
}, []);
```

#### REQ-3.3: Log Entry Feedback
Add clear log messages indicating what's happening:
- "No channels configured - running auto-detect..."
- "Detected N channel(s): CH 1, CH 2, ..."
- "No channels detected - cannot start test" (if auto-detect fails)

### Acceptance Criteria
- [ ] Test auto-detects channels if none configured
- [ ] Test starts successfully after auto-detection
- [ ] Clear feedback in log about what happened
- [ ] Test gracefully fails with message if auto-detect finds nothing

---

## Bug 4: Matrix Test Not Starting

### Problem
When selecting the Matrix test profile and pressing "RUN PLAN", the log says "Starting test..." but the test never actually starts - the plot remains empty and elapsed time doesn't progress.

### Investigation Findings
- `startLoadTest()` collects ports from events (lines 997-1015)
- If events don't load correctly from profile, ports array may be empty
- Fallback `['eth1']` at line 1016 may not map to a valid interface
- Possible issues:
  1. Matrix profile events not loading into `plan.events`
  2. Backend rejecting the start request due to invalid ports
  3. Session ID not being returned correctly

### Files to Check/Fix
| File | Location |
|------|----------|
| `src/pages/LoadTest/index.tsx` | Profile loading effect |
| `src/components/TestPage/hooks/useTestEngine.ts` | Start test error handling |
| Built-in profiles directory | Matrix profile schema validation |

### Requirements

#### REQ-4.1: Improved Error Logging
Log the full API response or error when test start fails:
```typescript
try {
  const response = await api.post('/load-test/start', payload);
  if (!response.data.sessionId && !response.data.session_id) {
    addLogEntry('Test start failed: No session ID returned', 'error');
    addLogEntry(`Response: ${JSON.stringify(response.data)}`, 'error');
    setTestState('idle');
    return;
  }
  // ...
} catch (err) {
  const errorDetail = err.response?.data || err.message;
  addLogEntry(`Failed to start test: ${JSON.stringify(errorDetail)}`, 'error');
}
```

#### REQ-4.2: Events Validation
Before starting, validate that events array is not empty (for event-chunked tests):
```typescript
if (plan.events.length === 0) {
  addLogEntry('No events in plan - add events or select a profile', 'error');
  setTestState('idle');
  return;
}
```

#### REQ-4.3: Profile Loading Validation
Add validation when loading profile to ensure events are properly populated:
```typescript
if (selectedProfile) {
  const events = selectedProfile.settings?.loadTestEvents || [];
  if (events.length === 0) {
    addLogEntry(`Warning: Profile "${selectedProfile.name}" has no events`, 'warning');
  }
  // ...
}
```

### Acceptance Criteria
- [ ] Matrix test profile loads all 66 events correctly
- [ ] Test starts and shows progress on timeline
- [ ] Clear error message if test fails to start
- [ ] Log shows event count when profile loads

---

## Bug 5: Interference Test Custom System Text Field

### Problem
When selecting "Custom..." in the System Under Test dropdown, a text field should appear for the user to enter a custom system name. Currently, selecting "Custom..." does nothing.

### Investigation Findings
- `SYSTEMS_UNDER_TEST` constant at line 12 includes: `{ id: 'custom', label: 'Custom...', ip: '', protocol: '' }`
- `SystemSelector` component doesn't have any conditional UI for the custom option
- Need to add text inputs for custom label and IP when "Custom" is selected

### Files to Modify
| File | Changes |
|------|---------|
| `src/components/InterferenceTest/SystemSelector.tsx` | Add custom input fields |
| `src/components/InterferenceTest/types.ts` | Ensure type supports custom values |

### Requirements

#### REQ-5.1: Conditional Custom Input Fields
When user selects "Custom...", show text input fields:
```tsx
{value?.id === 'custom' && (
  <div className="mt-3 space-y-2">
    <input
      type="text"
      placeholder="System name (e.g., My Device)"
      value={customLabel}
      onChange={(e) => setCustomLabel(e.target.value)}
      className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2"
    />
    <input
      type="text"
      placeholder="IP address (e.g., 10.42.0.100)"
      value={customIp}
      onChange={(e) => setCustomIp(e.target.value)}
      className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2"
    />
    <select
      value={customProtocol}
      onChange={(e) => setCustomProtocol(e.target.value)}
      className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2"
    >
      <option value="">Select protocol...</option>
      <option value="RTSP 554">RTSP 554</option>
      <option value="TCP">TCP</option>
      <option value="UDP">UDP</option>
      <option value="HTTP 80">HTTP 80</option>
    </select>
  </div>
)}
```

#### REQ-5.2: Update Parent with Custom Values
When custom fields are filled, update the parent component with the custom system.

**WARNING:** Do NOT use `useEffect` with `onChange` in dependencies - this creates an infinite loop:
1. User types in field → state updates
2. useEffect fires → calls onChange
3. Parent re-renders → passes new onChange function
4. useEffect fires again → infinite loop

**Correct approach - debounced blur handler:**
```typescript
const [customLabel, setCustomLabel] = useState('');
const [customIp, setCustomIp] = useState('');
const [customProtocol, setCustomProtocol] = useState('TCP');

// Only update parent on blur (user finished typing) - prevents infinite loop
const handleCustomBlur = useCallback(() => {
  if (value?.id === 'custom' && customLabel && customIp) {
    onChange({
      id: 'custom',
      label: customLabel,
      ip: customIp,
      protocol: customProtocol,
    });
  }
}, [value?.id, customLabel, customIp, customProtocol, onChange]);

// In JSX:
<input
  type="text"
  placeholder="System name"
  value={customLabel}
  onChange={(e) => setCustomLabel(e.target.value)}
  onBlur={handleCustomBlur}  // Update parent on blur, not on every change
  className="..."
/>
<input
  type="text"
  placeholder="IP address"
  value={customIp}
  onChange={(e) => setCustomIp(e.target.value)}
  onBlur={handleCustomBlur}
  className="..."
/>
<select
  value={customProtocol}
  onChange={(e) => {
    setCustomProtocol(e.target.value);
    // Selects don't have blur in same way, update parent immediately
    if (value?.id === 'custom' && customLabel && customIp) {
      onChange({
        id: 'custom',
        label: customLabel,
        ip: customIp,
        protocol: e.target.value,
      });
    }
  }}
>
  {/* options */}
</select>
```

**Alternative - useRef to track if onChange needed:**
```typescript
const needsUpdate = useRef(false);

// Mark that we need to update on next render cycle
useEffect(() => {
  if (needsUpdate.current && value?.id === 'custom' && customLabel && customIp) {
    needsUpdate.current = false;
    onChange({ id: 'custom', label: customLabel, ip: customIp, protocol: customProtocol });
  }
}, [customLabel, customIp, customProtocol]); // Note: onChange NOT in deps

const handleFieldChange = (setter: (v: string) => void) => (e: React.ChangeEvent<HTMLInputElement>) => {
  needsUpdate.current = true;
  setter(e.target.value);
};
```

#### REQ-5.3: Persist Custom Entry
When user selects a non-custom option after entering custom values, the custom values should be remembered if they switch back to "Custom...".

### Acceptance Criteria
- [ ] Selecting "Custom..." shows text input for name
- [ ] Selecting "Custom..." shows text input for IP
- [ ] Selecting "Custom..." shows protocol dropdown
- [ ] Custom values are used in test session
- [ ] Switching away and back preserves custom values

---

## Test Plan

### Manual Testing
1. **Bug 1**: Check agent status shows actual ping (should be 1-5ms on LAN)
2. **Bug 2**: Load Matrix profile, verify timeline is readable with scroll
3. **Bug 3**: Create new test, don't auto-detect, press RUN - should auto-detect
4. **Bug 4**: Load Matrix profile, press RUN, verify test starts
5. **Bug 5**: Select Custom, enter values, verify they're used

### Regression Testing
- Ensure normal test flow still works after changes
- Verify profile loading doesn't break
- Confirm preflight checks still function

---

## Implementation Order

| Priority | Bug | Effort | Dependencies |
|----------|-----|--------|--------------|
| 1 | Bug 4 (Matrix not starting) | Medium | None - blocks testing |
| 2 | Bug 1 (0ms ping) | Small | None |
| 3 | Bug 3 (Auto-detect) | Small | None |
| 4 | Bug 5 (Custom SUT field) | Small | None |
| 5 | Bug 2 (Timeline zoom) | Medium | None |

---

## References

- SOW-069: Timeline Scrollable View & Event Status Indicators (deferred REQ-1)
- SOW-075: Interference Test Page Revamp
- SOW-043: Centralized Network Configuration
