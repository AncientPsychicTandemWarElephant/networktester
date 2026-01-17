# SOW-089: Frontend/Backend Data Mishandling Fixes

## Overview
Fix critical data format mismatches between kiosk-backend (Python) and kiosk-ui (TypeScript) that cause channel display failures and inconsistent field naming.

## Problem Statement
The backend returns data with incorrect field formats that don't match frontend expectations:
1. `port_to_channel()` returns `ch1` but frontend expects `CH 1`
2. Hardcoded dict literals bypass Pydantic's camelCase alias generator
3. Inconsistent snake_case/camelCase in API responses

## Requirements

### REQ-1: Fix port_to_channel() Channel Format
**File:** `packages/kiosk-backend/src/api/load_test.py`
**Function:** `port_to_channel()`

- **Current:** Returns `ch1`, `ch2`, `ch3`, `ch4`
- **Expected:** Returns `CH 1`, `CH 2`, `CH 3`, `CH 4`
- **Pattern:** `port1` → `CH 1`, `port2` → `CH 2`, etc.

**Acceptance Criteria:**
- [ ] Function returns uppercase format with space: `CH {num}`
- [ ] All callers of `port_to_channel()` receive correct format
- [ ] Channel names match frontend `CHANNELS` constant: `['CH 1', 'CH 2', 'CH 3', 'CH 4']`

### REQ-2: Fix channel_to_port() Inverse Function
**File:** `packages/kiosk-backend/src/api/load_test.py`
**Function:** `channel_to_port()`

- **Current:** Expects `ch1` format
- **Expected:** Accepts `CH 1` format from frontend

**Acceptance Criteria:**
- [ ] Function accepts uppercase format with space: `CH 1`, `CH 2`, etc.
- [ ] Returns correct port format: `port1`, `port2`, etc.
- [ ] Handles edge cases (invalid input, empty string)

### REQ-3: Verify All Channel Format Usages
**Files:** All files in `packages/kiosk-backend/src/api/`

**Acceptance Criteria:**
- [ ] All backend API responses use `CH 1` format for channel names
- [ ] All frontend-to-backend requests accept `CH 1` format
- [ ] No hardcoded `ch1` format remains in API responses

## Files to Modify

| File | Changes |
|------|---------|
| `packages/kiosk-backend/src/api/load_test.py` | Fix `port_to_channel()`, `channel_to_port()` |
| `packages/kiosk-backend/src/api/production_test.py` | Verify channel format consistency |
| `packages/kiosk-backend/src/api/interference.py` | Verify channel format consistency |

## Testing

### Test Cases
1. **port_to_channel conversion:**
   - `port1` → `CH 1`
   - `port2` → `CH 2`
   - `port3` → `CH 3`
   - `port4` → `CH 4`

2. **channel_to_port conversion:**
   - `CH 1` → `port1`
   - `CH 2` → `port2`
   - `CH 3` → `port3`
   - `CH 4` → `port4`

3. **API response verification:**
   - Load test status returns channels as `CH 1`, `CH 2`, etc.
   - Production test results use correct channel format
   - Interference test uses correct channel format

## Out of Scope
- Pydantic model refactoring (deferred to future SOW)
- Full snake_case/camelCase audit (deferred to future SOW)
- Frontend changes (frontend already expects correct format)

## Success Criteria
- All channel names in API responses match frontend `CHANNELS` constant
- No `ch1` format appears in any API response
- TypeScript compilation passes
- Backend starts without errors
