# SOW-093: State Management Safety Fixes

## Overview
Fix memory leak in useMetricsStream hook and add thread-safety to SessionManager to prevent race conditions.

## Problem 1: Memory Leak in useMetricsStream

### Location
`packages/kiosk-ui/src/hooks/useMetricsStream.ts:35-120`

### Issue
The reconnection timeout callback captures stale `connect` function reference. When dependencies change, a new `connect` callback is created but the old timeout may still fire with the old reference.

### Current Implementation
```typescript
// Lines 87-94
ws.onclose = () => {
  setConnected(false);
  wsRef.current = null;

  if (enabledRef.current && attempts < reconnectAttempts) {
    const delay = reconnectDelay * Math.pow(2, attempts);
    reconnectTimeoutRef.current = setTimeout(() => {
      setAttempts((a) => a + 1);
      connect();  // Captures connect at closure time
    }, delay);
  }
};
```

### Fix
Use a ref to always access the latest connect function:

```typescript
const connectRef = useRef(connect);
useEffect(() => {
  connectRef.current = connect;
}, [connect]);

// In onclose handler:
reconnectTimeoutRef.current = setTimeout(() => {
  setAttempts((a) => a + 1);
  connectRef.current();  // Always calls latest connect
}, delay);
```

## Problem 2: Race Condition in SessionManager

### Location
`packages/kiosk-backend/src/services/session_manager.py:193-441`

### Issue
The `SessionManager` class manages `_current_session` without synchronization primitives, allowing race conditions when:
1. Two threads check `has_active_session` simultaneously
2. Both see False and both create sessions
3. One session overwrites the other

### Current Implementation
```python
class SessionManager:
    def __init__(self):
        self._current_session: Optional[TestSession] = None  # NOT LOCKED
        self._session_history: list[TestSession] = []

    @property
    def has_active_session(self) -> bool:
        return (
            self._current_session is not None  # NO LOCK
            and self._current_session.status in ("created", "running")
        )

    def create_session(self, session_type: str, config: dict, prefix: str = "test") -> TestSession:
        if self.has_active_session:  # READ without lock
            raise SessionExistsError(...)
        # ... creates session
        self._current_session = session  # WRITE without lock
```

### Fix
Add asyncio lock for session operations:

```python
import asyncio
from contextlib import asynccontextmanager

class SessionManager:
    def __init__(self):
        self._current_session: Optional[TestSession] = None
        self._session_history: list[TestSession] = []
        self._session_lock = asyncio.Lock()

    @asynccontextmanager
    async def _session_context(self):
        """Acquire session lock for thread-safe operations."""
        async with self._session_lock:
            yield

    async def create_session(self, session_type: str, config: dict, prefix: str = "test") -> TestSession:
        async with self._session_lock:
            if self.has_active_session:
                raise SessionExistsError(...)
            session = TestSession(...)
            self._current_session = session
            return session

    async def complete_session(self, session_id: str, results: dict) -> TestSession:
        async with self._session_lock:
            # ... complete session logic
```

## Requirements

### R1: Fix useMetricsStream Closure
- Add `connectRef` to hold latest connect function
- Update timeout callback to use ref

### R2: Add Session Lock
- Add `_session_lock = asyncio.Lock()` to SessionManager
- Convert `create_session`, `complete_session`, `fail_session`, `stop_session` to async with lock

### R3: Update API Endpoints
- Update endpoint handlers to await async session methods
- Ensure proper error handling around locked operations

### R4: Add Tests
- Test concurrent session creation attempts
- Test metrics stream reconnection after dependency change

## Files to Modify
| File | Changes |
|------|---------|
| `packages/kiosk-ui/src/hooks/useMetricsStream.ts` | Add connectRef pattern |
| `packages/kiosk-backend/src/services/session_manager.py` | Add asyncio.Lock |
| `packages/kiosk-backend/src/api/production_test.py` | Update to await async methods |
| `packages/kiosk-backend/src/api/load_test.py` | Update to await async methods |

## Acceptance Criteria
- [ ] useMetricsStream uses ref for latest connect function
- [ ] SessionManager has asyncio.Lock for session operations
- [ ] All session-modifying methods are async with lock
- [ ] API endpoints updated to await async session methods
- [ ] No race conditions possible in session creation
- [ ] Memory leak prevented in metrics stream reconnection

## Severity
**MEDIUM** - Race condition and memory leak
