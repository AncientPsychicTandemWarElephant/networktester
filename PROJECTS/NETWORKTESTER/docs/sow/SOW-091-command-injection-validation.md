# SOW-091: Command Injection Input Validation

## Overview
Fix incomplete IP address validation in the device scan endpoint that could allow malformed input to bypass security checks.

## Problem Statement
The `/devices/scan/{target}` endpoint at `packages/kiosk-backend/src/api/devices.py:84-136` uses regex validation that:
1. Allows invalid IP octets like "999.999.999.999"
2. Does not validate octets are within 0-255 range
3. Falls through to treating invalid IPs as scan_ids

## Current Implementation
```python
# devices.py:88-94
ip_pattern = r'^(\d{1,3}\.){3}\d{1,3}$'
if re.match(ip_pattern, target):
    result = subprocess.run(
        ['ping', '-c', '1', '-W', '1', target],
        capture_output=True,
        timeout=2
    )
```

## Requirements

### R1: IP Validation Function
Create a proper IPv4 validation function:
```python
def is_valid_ipv4(ip: str) -> bool:
    """Validate IPv4 address with proper octet range checking."""
    parts = ip.split('.')
    if len(parts) != 4:
        return False
    for part in parts:
        try:
            num = int(part)
            if num < 0 or num > 255:
                return False
            # Reject leading zeros (e.g., "01.02.03.04")
            if part != str(num):
                return False
        except ValueError:
            return False
    return True
```

### R2: Replace Regex Validation
Replace the existing regex pattern match with the new validation function at line 88.

### R3: Add Input Sanitization
Add explicit sanitization before any subprocess call:
```python
import shlex

# Validate before use
if not is_valid_ipv4(target):
    raise HTTPException(status_code=400, detail="Invalid IP address format")
```

### R4: Add Unit Tests
Create test cases for:
- Valid IPs: "192.168.1.1", "10.0.0.1", "255.255.255.255"
- Invalid IPs: "256.1.1.1", "1.1.1", "1.1.1.1.1", "abc.def.ghi.jkl"
- Edge cases: "0.0.0.0", "01.02.03.04" (leading zeros)

## Files to Modify
| File | Changes |
|------|---------|
| `packages/kiosk-backend/src/api/devices.py` | Add validation function, replace regex |
| `packages/kiosk-backend/tests/test_devices.py` | Add validation unit tests |

## Acceptance Criteria
- [ ] `is_valid_ipv4()` function implemented
- [ ] Regex validation replaced with function call
- [ ] Invalid IPs return 400 Bad Request
- [ ] Unit tests pass for all edge cases
- [ ] No breaking changes to existing functionality

## Severity
**HIGH** - Security vulnerability (input validation bypass)
