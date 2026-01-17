# SOW-080: Results Page CORS Fix and Custom Device Keyboard

## Overview

Fix two issues with the Test Results page:
1. **CORS Error**: Backend returns responses without CORS headers when exceptions occur, blocking frontend API calls
2. **Custom Device Input**: No on-screen keyboard for entering custom device type text on kiosk touchscreen

## Problem Statement

### Issue 1: CORS Error

When accessing the frontend from a remote browser (e.g., `http://10.0.0.40:3000`) to the backend (`http://10.0.0.40:3001`), CORS errors occur:

```
Access to fetch at 'http://10.0.0.40:3001/api/v1/history/5' from origin
'http://10.0.0.40:3000' has been blocked by CORS policy: No
'Access-Control-Allow-Origin' header is present on the requested resource.
```

**Root Cause**: FastAPI's exception handlers return responses that bypass the CORS middleware. When an exception is raised:
1. The exception handler is invoked directly
2. It returns a `JSONResponse` without CORS headers
3. The response does NOT go through the `CORSMiddleware` header injection

This affects:
- `global_exception_handler` (500 errors)
- `rate_limit_exceeded_handler` (429 errors)
- `BodySizeLimitMiddleware` (413 errors)
- Any `HTTPException` raised by route handlers

### Issue 2: Custom Device Input

When selecting "Custom" from the Device Type dropdown, a text input appears but:
- On kiosk touchscreen, there's no physical keyboard
- The input relies on `inputMode="text"` which only suggests keyboard type, doesn't provide one
- Users cannot enter custom device type names

**Location**: `HeaderInfo.tsx:187-202`

## Solution

### Part A: CORS Fix

Move CORS middleware to be added LAST (so it wraps everything) and add CORS headers to exception handler responses.

### Part B: On-Screen Keyboard Integration

Integrate the `OnScreenKeyboard` component (from SOW-079) into the custom device type input field.

---

## Part A: CORS Fix

### REQ-A1: Reorder Middleware

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-backend/src/main.py`

Change middleware order so CORS is added LAST (executes first/last in the chain):

**Current (incorrect):**
```python
# SOW-038 § 1.1: Add body size limit middleware (64KB)
app.add_middleware(BodySizeLimitMiddleware)

# Add CORS middleware - allow all origins for kiosk use
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    ...
)
```

**Fixed:**
```python
# Add CORS middleware FIRST (will execute last, wrapping all responses)
# This ensures CORS headers are added to ALL responses including errors
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# SOW-038 § 1.1: Add body size limit middleware (64KB)
app.add_middleware(BodySizeLimitMiddleware)
```

### REQ-A2: Add CORS Headers to Exception Handlers

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-backend/src/middleware/error_handler.py`

```python
"""Global error handling middleware."""

import logging
from fastapi import Request
from fastapi.responses import JSONResponse

from ..models.errors import create_error_response, INTERNAL_ERROR

logger = logging.getLogger(__name__)

# CORS headers for error responses
CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "*",
    "Access-Control-Allow-Headers": "*",
}


async def global_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    """Handle uncaught exceptions globally.

    Args:
        request: HTTP request
        exc: Exception that was raised

    Returns:
        JSONResponse: Error response with CORS headers
    """
    logger.exception(f"Unhandled exception: {exc}")

    error = create_error_response(
        INTERNAL_ERROR,
        "An internal error occurred. Please try again later.",
        {"path": str(request.url.path)},
    )

    return JSONResponse(
        status_code=500,
        content=error.model_dump(),
        headers=CORS_HEADERS,  # SOW-080: Add CORS headers
    )
```

### REQ-A3: Add CORS Headers to Rate Limit Handler

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-backend/src/middleware/rate_limit.py`

Add CORS headers to rate limit exceeded response:

```python
from fastapi import Request
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

# CORS headers for error responses
CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "*",
    "Access-Control-Allow-Headers": "*",
}

limiter = Limiter(key_func=get_remote_address)


async def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded):
    """Handle rate limit exceeded errors.

    Returns a 429 response with retry information.
    """
    return JSONResponse(
        status_code=429,
        content={
            "error": {
                "code": "RATE_LIMIT_EXCEEDED",
                "message": "Too many requests. Please slow down.",
                "details": {
                    "limit": str(exc.detail),
                },
            }
        },
        headers=CORS_HEADERS,  # SOW-080: Add CORS headers
    )
```

### REQ-A4: Add CORS Headers to Body Size Middleware

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-backend/src/middleware/body_size_limit.py`

```python
"""Request body size limit middleware.

SOW-038 § 1.1: MAX_REQUEST_BODY_SIZE = 64KB
"""

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

# SOW-038 § 1.1: 64KB max request body
MAX_REQUEST_BODY_SIZE = 65536  # 64KB

# CORS headers for error responses
CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "*",
    "Access-Control-Allow-Headers": "*",
}


class BodySizeLimitMiddleware(BaseHTTPMiddleware):
    """Middleware to enforce request body size limits."""

    def __init__(self, app, max_size: int = MAX_REQUEST_BODY_SIZE):
        super().__init__(app)
        self.max_size = max_size

    async def dispatch(self, request: Request, call_next):
        # Only check body size for methods that have bodies
        if request.method in ("POST", "PUT", "PATCH"):
            content_length = request.headers.get("content-length")

            if content_length:
                try:
                    length = int(content_length)
                    if length > self.max_size:
                        return JSONResponse(
                            status_code=413,
                            content={
                                "error": {
                                    "code": "PAYLOAD_TOO_LARGE",
                                    "message": f"Request body too large. Maximum size is {self.max_size} bytes ({self.max_size // 1024}KB)",
                                    "details": {
                                        "content_length": length,
                                        "limit": self.max_size,
                                    }
                                }
                            },
                            headers=CORS_HEADERS,  # SOW-080: Add CORS headers
                        )
                except ValueError:
                    pass

        return await call_next(request)
```

### REQ-A5: Export CORS Headers Constant

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-backend/src/middleware/__init__.py`

```python
"""Middleware package."""

from .rate_limit import limiter, rate_limit_exceeded_handler
from .error_handler import global_exception_handler, CORS_HEADERS
from .body_size_limit import BodySizeLimitMiddleware, MAX_REQUEST_BODY_SIZE

__all__ = [
    "limiter",
    "rate_limit_exceeded_handler",
    "global_exception_handler",
    "BodySizeLimitMiddleware",
    "MAX_REQUEST_BODY_SIZE",
    "CORS_HEADERS",
]
```

---

## Part B: On-Screen Keyboard for Custom Device Type

### REQ-B1: Add Keyboard State to HeaderInfo

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/HeaderInfo.tsx`

Add keyboard state management:

```typescript
import { useState, useCallback } from 'react';
import { OnScreenKeyboard } from '../common';

// ... existing code ...

export function HeaderInfo({
  // ... props ...
}: HeaderInfoProps) {
  // ... existing state ...

  // SOW-080: On-screen keyboard state for custom device type
  const [showKeyboard, setShowKeyboard] = useState(false);
  const [keyboardTarget, setKeyboardTarget] = useState<'asset_id' | 'custom_device' | 'notes' | null>(null);

  // ... rest of component ...
}
```

### REQ-B2: Open Keyboard on Custom Device Input Tap

When the custom device input is tapped, open the keyboard instead of relying on system keyboard:

```typescript
// Handle opening keyboard for custom device input
const handleCustomDeviceTap = () => {
  setKeyboardTarget('custom_device');
  setShowKeyboard(true);
};

// Handle keyboard done
const handleKeyboardDone = async (value: string) => {
  setShowKeyboard(false);

  if (keyboardTarget === 'custom_device') {
    setCustomDeviceText(value);
    if (onAssetUpdate && value.trim()) {
      setSaving(true);
      try {
        await onAssetUpdate('device_type', value.trim());
      } finally {
        setSaving(false);
      }
    }
  } else if (keyboardTarget === 'asset_id') {
    setEditingAssetId(value);
    if (onAssetUpdate && value !== assetId) {
      setSaving(true);
      try {
        await onAssetUpdate('asset_id', value);
      } finally {
        setSaving(false);
      }
    }
  }

  setKeyboardTarget(null);
};

// Handle keyboard cancel
const handleKeyboardCancel = () => {
  setShowKeyboard(false);
  setKeyboardTarget(null);
};
```

### REQ-B3: Custom Device Input UI

Replace the text input with a tappable display that opens the keyboard:

```tsx
{showCustomInput && (
  <div
    onClick={handleCustomDeviceTap}
    className="flex-1 px-3 py-2 bg-gray-800 border border-gray-600 rounded-lg
             text-white cursor-pointer hover:bg-gray-700 min-h-[42px] flex items-center"
    data-testid="custom-device-input"
  >
    {customDeviceText || (
      <span className="text-gray-500">Tap to enter custom type...</span>
    )}
  </div>
)}
```

### REQ-B4: Render Keyboard Overlay

At the end of the component, render the keyboard overlay:

```tsx
{/* SOW-080: On-Screen Keyboard */}
{showKeyboard && (
  <OnScreenKeyboard
    initialValue={
      keyboardTarget === 'custom_device' ? customDeviceText :
      keyboardTarget === 'asset_id' ? editingAssetId :
      ''
    }
    placeholder={
      keyboardTarget === 'custom_device' ? 'Enter custom device type...' :
      keyboardTarget === 'asset_id' ? 'Enter Asset ID...' :
      ''
    }
    maxLength={64}
    onDone={handleKeyboardDone}
    onCancel={handleKeyboardCancel}
  />
)}
```

### REQ-B5: Asset ID Keyboard Support

Also make Asset ID tappable to open keyboard (for consistency):

```tsx
{readOnly ? (
  <div className="text-lg font-bold">{assetId || '—'}</div>
) : (
  <div
    onClick={() => {
      setKeyboardTarget('asset_id');
      setShowKeyboard(true);
    }}
    className="w-full px-3 py-2 bg-gray-800 border border-gray-600 rounded-lg
             text-white cursor-pointer hover:bg-gray-700 min-h-[42px] flex items-center"
    data-testid="asset-id-input"
  >
    {editingAssetId || (
      <span className="text-gray-500">Tap to enter Asset ID...</span>
    )}
  </div>
)}
```

### REQ-B6: Test IDs

| Element | Test ID |
|---------|---------|
| Asset ID display/button | `asset-id-input` |
| Custom device display/button | `custom-device-input` |
| On-screen keyboard | `on-screen-keyboard` |

---

## Files to Modify

| File | Changes |
|------|---------|
| `/packages/kiosk-backend/src/main.py` | Reorder middleware (CORS first) |
| `/packages/kiosk-backend/src/middleware/error_handler.py` | Add CORS headers to response |
| `/packages/kiosk-backend/src/middleware/rate_limit.py` | Add CORS headers to response |
| `/packages/kiosk-backend/src/middleware/body_size_limit.py` | Add CORS headers to response |
| `/packages/kiosk-backend/src/middleware/__init__.py` | Export CORS_HEADERS constant |
| `/packages/kiosk-ui/src/components/TestResults/HeaderInfo.tsx` | Add keyboard state and tap-to-edit UI |

---

## Acceptance Criteria

### CORS Fix (Part A)
1. [REQ-A1] [ ] CORS middleware added FIRST in main.py (executes last, wrapping all)
2. [REQ-A2] [ ] `global_exception_handler` returns response with CORS headers
3. [REQ-A3] [ ] `rate_limit_exceeded_handler` returns response with CORS headers
4. [REQ-A4] [ ] `BodySizeLimitMiddleware` returns error response with CORS headers
5. [REQ-A5] [ ] CORS_HEADERS constant exported from middleware package
6. [REQ-A1] [ ] PATCH request to `/api/v1/history/{id}` succeeds from remote browser
7. [REQ-A2] [ ] 500 errors include CORS headers (test by triggering exception)
8. [REQ-A3] [ ] 429 errors include CORS headers (test by exceeding rate limit)
9. [REQ-A4] [ ] 413 errors include CORS headers (test with large body)

### On-Screen Keyboard (Part B)
10. [REQ-B3] [ ] Tapping custom device input opens on-screen keyboard
11. [REQ-B2] [ ] Keyboard shows current custom device text as initial value
12. [REQ-B2] [ ] Typing on keyboard updates preview
13. [REQ-B2] [ ] "Done" saves custom device type and closes keyboard
14. [REQ-B2] [ ] Backdrop tap cancels without saving
15. [REQ-B5] [ ] Asset ID input also opens keyboard on tap
16. [REQ-B4] [ ] Keyboard placeholder text matches input context
17. [REQ-B3] [ ] Custom device input displays current value when not editing
18. [REQ-B3] [ ] Empty state shows placeholder text with gray color

---

## Testing

### CORS Testing

From a remote browser (not localhost), test these scenarios:

```bash
# Test 1: Normal GET request
curl -v 'http://10.0.0.40:3001/api/v1/history' \
  -H 'Origin: http://10.0.0.40:3000'
# Expect: Access-Control-Allow-Origin: * in response

# Test 2: PATCH request (cross-origin)
curl -v -X PATCH 'http://10.0.0.40:3001/api/v1/history/5' \
  -H 'Content-Type: application/json' \
  -H 'Origin: http://10.0.0.40:3000' \
  -d '{"device_type": "Test Device"}'
# Expect: Access-Control-Allow-Origin: * in response

# Test 3: Trigger 413 error
curl -v -X POST 'http://10.0.0.40:3001/api/v1/load-test/start' \
  -H 'Content-Type: application/json' \
  -H 'Origin: http://10.0.0.40:3000' \
  -H 'Content-Length: 100000' \
  -d '{"large": "body..."}'
# Expect: 413 response with Access-Control-Allow-Origin: *

# Test 4: Preflight OPTIONS request
curl -v -X OPTIONS 'http://10.0.0.40:3001/api/v1/history/5' \
  -H 'Origin: http://10.0.0.40:3000' \
  -H 'Access-Control-Request-Method: PATCH'
# Expect: 200 with CORS headers
```

### Keyboard Testing

1. Open Test Results page on kiosk touchscreen
2. Select "Custom" from Device Type dropdown
3. Tap the custom device input area
4. Verify keyboard appears
5. Type a custom device name
6. Tap "Done" and verify value is saved
7. Repeat for Asset ID field

---

## Dependencies

- SOW-079: On-Screen Keyboard component must be implemented first

## Priority

High - CORS errors block core functionality on remote browser access.

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-15 | Claude | Initial SOW - CORS fix and custom device keyboard |
