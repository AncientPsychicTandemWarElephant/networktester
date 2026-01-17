# WinTestLab v7 - Localhost API Specifications

## API Overview

Simple RESTful API for Windows desktop application, running locally with lightweight authentication and SQLite backend.

## Base Configuration

### Base URL
- **Local Only**: `http://localhost:3000/api/v1`
- **Desktop UI**: `http://localhost:3000` (main interface)

### Authentication (Simplified)
```http
Authorization: Bearer <LOCAL_TOKEN>
X-Session-ID: <SESSION_ID>
```

### Common Headers
```http
Content-Type: application/json
Accept: application/json
X-Request-ID: <UUID>
X-Client-Version: 7.0.0
```

### Rate Limiting (Desktop Optimized)
- 500 requests per minute (generous for local use)
- No authentication rate limiting (single user)
- WebSocket: 200 messages per minute

### Response Format
```json
{
    "success": true,
    "data": {},
    "meta": {
        "timestamp": "2025-09-14T10:00:00Z",
        "request_id": "550e8400-e29b-41d4-a716-446655440000",
        "version": "1.0"
    },
    "errors": []
}
```

### Error Format
```json
{
    "success": false,
    "data": null,
    "meta": {...},
    "errors": [
        {
            "code": "VALIDATION_ERROR",
            "message": "Invalid input",
            "field": "name",
            "details": {}
        }
    ]
}
```

---

## Authentication Endpoints (Simplified)

### POST /auth/login
Simple local authentication for desktop app.

**Request:**
```json
{
    "username": "admin",
    "password": "password"
}
```

**Response:** `200 OK`
```json
{
    "success": true,
    "data": {
        "token": "local-session-token-123",
        "user": {
            "id": 1,
            "username": "admin",
            "role": "admin"
        },
        "expires_in": 86400
    }
}
```

### POST /auth/logout
End local session.

**Response:** `204 No Content`

### GET /auth/status
Check authentication status.

**Response:** `200 OK`
```json
{
    "success": true,
    "data": {
        "authenticated": true,
        "user": {
            "id": 1,
            "username": "admin"
        },
        "session_expires": "2025-09-15T10:00:00Z"
    }
}
```

---

## Test Management Endpoints

### POST /test-plans
Create a new test plan (local storage).

**Request:**
```json
{
    "name": "Shopping Cart Tests",
    "description": "Test shopping cart functionality",
    "test_type": "E2E",
    "config": {
        "base_url": "https://shop.example.com",
        "browser": "chromium",
        "parallel_workers": 2
    },
    "tags": ["shopping", "critical"]
}
```

**Response:** `201 Created`
```json
{
    "success": true,
    "data": {
        "id": 1,
        "name": "Shopping Cart Tests",
        "status": "draft",
        "created_at": "2025-09-14T10:00:00Z",
        "test_cases_count": 0
    }
}
```

### GET /test-plans
List all test plans (SQLite query).

**Query Parameters:**
- `status`: draft, active, archived
- `test_type`: UNIT, INTEGRATION, E2E, PERFORMANCE
- `tags`: Comma-separated tags
- `page`: Page number (default: 1)
- `limit`: Items per page (default: 20, max: 100)
- `sort`: created_at, updated_at, name
- `order`: asc, desc

**Response:** `200 OK`
```json
{
    "success": true,
    "data": {
        "items": [
            {
                "id": 1,
                "name": "Shopping Cart Tests",
                "status": "active",
                "test_type": "E2E",
                "tags": ["shopping", "critical"],
                "created_at": "2025-09-14T10:00:00Z",
                "test_cases_count": 15,
                "last_execution": "2025-09-14T09:00:00Z"
            }
        ],
        "total": 5,
        "page": 1,
        "pages": 1,
        "limit": 20
    }
}
```

### GET /test-plans/{id}
Get detailed test plan information.

**Response:** `200 OK`
```json
{
    "success": true,
    "data": {
        "id": 1,
        "name": "Shopping Cart Tests",
        "description": "Test shopping cart functionality",
        "test_type": "E2E",
        "status": "active",
        "config": {...},
        "test_cases": [
            {
                "id": 1,
                "name": "Add item to cart",
                "priority": 8,
                "estimated_duration": 30
            }
        ],
        "recent_executions": [...],
        "statistics": {
            "total_cases": 15,
            "last_run": "2025-09-14T09:00:00Z",
            "pass_rate": 0.92
        }
    }
}
```

### PUT /test-plans/{id}
Update test plan.

**Request:** (Partial updates supported)
```json
{
    "name": "Updated Test Plan Name",
    "status": "active"
}
```

**Response:** `200 OK`

### DELETE /test-plans/{id}
Delete test plan (soft delete in SQLite).

**Response:** `204 No Content`

### POST /test-plans/{id}/test-cases
Add test case to plan.

**Request:**
```json
{
    "name": "Add item to cart",
    "description": "Verify item can be added to shopping cart",
    "priority": 8,
    "estimated_duration": 30,
    "preconditions": {
        "logged_in": true,
        "products_available": true
    },
    "steps": [
        {
            "action": "Navigate to product page",
            "expected": "Product page loads"
        },
        {
            "action": "Click 'Add to Cart'",
            "expected": "Item added, cart count increases"
        }
    ],
    "expected_results": {
        "cart_updated": true,
        "notification_shown": true
    }
}
```

**Response:** `201 Created`

---

## Test Execution Endpoints

### POST /executions
Start test execution (local threading).

**Request:**
```json
{
    "test_plan_id": 1,
    "config": {
        "parallel_workers": 2,
        "continue_on_failure": true,
        "retry_failed": true,
        "max_retries": 2,
        "timeout_seconds": 3600,
        "browser_type": "chromium",
        "headless": true
    },
    "notify_desktop": true
}
```

**Response:** `202 Accepted`
```json
{
    "success": true,
    "data": {
        "execution_id": 101,
        "status": "pending",
        "estimated_duration": 900,
        "websocket_url": "/ws/executions/101"
    }
}
```

### GET /executions/{id}
Get execution status and results.

**Response:** `200 OK`
```json
{
    "success": true,
    "data": {
        "id": 101,
        "status": "running",
        "progress": {
            "total": 15,
            "completed": 8,
            "passed": 7,
            "failed": 1,
            "skipped": 0
        },
        "started_at": "2025-09-14T10:00:00Z",
        "duration_ms": 240000,
        "current_test": "Login validation",
        "results": [...]
    }
}
```

### POST /executions/{id}/cancel
Cancel running execution.

**Response:** `200 OK`

### POST /executions/{id}/retry
Retry failed tests in execution.

**Request:**
```json
{
    "only_failed": true,
    "max_retries": 2
}
```

**Response:** `202 Accepted`

### GET /executions/{id}/logs
Stream execution logs (local file access).

**Query Parameters:**
- `level`: debug, info, warning, error
- `tail`: Number of recent lines
- `follow`: Stream updates (Server-Sent Events)

**Response:** `200 OK` (Server-Sent Events)
```
data: {"timestamp": "2025-09-14T10:00:00Z", "level": "info", "message": "Test started"}
data: {"timestamp": "2025-09-14T10:00:01Z", "level": "info", "message": "Browser launched"}
```

---

## Browser Automation Endpoints

### POST /browser/sessions
Create browser session (local Playwright).

**Request:**
```json
{
    "browser_type": "chromium",
    "headless": true,
    "viewport": {
        "width": 1920,
        "height": 1080
    },
    "user_agent": "Mozilla/5.0...",
    "recording": {
        "enabled": true,
        "save_path": "C:\\Users\\%USERNAME%\\AppData\\Roaming\\WinTestLab\\recordings"
    }
}
```

**Response:** `201 Created`
```json
{
    "success": true,
    "data": {
        "session_id": 201,
        "browser_type": "chromium",
        "status": "active",
        "websocket_url": "/ws/browser/201"
    }
}
```

### POST /browser/sessions/{id}/navigate
Navigate to URL.

**Request:**
```json
{
    "url": "https://example.com",
    "wait_until": "networkidle"
}
```

**Response:** `200 OK`

### POST /browser/sessions/{id}/interact
Interact with page element.

**Request:**
```json
{
    "selector": "#submit-button",
    "action": "click",
    "wait_for": "visible",
    "timeout": 5000
}
```

**Response:** `200 OK`

### POST /browser/sessions/{id}/screenshot
Capture screenshot (save locally).

**Request:**
```json
{
    "full_page": true,
    "save_path": "C:\\Users\\%USERNAME%\\AppData\\Roaming\\WinTestLab\\artifacts\\screenshots"
}
```

**Response:** `200 OK`
```json
{
    "success": true,
    "data": {
        "screenshot_path": "C:\\Users\\user\\AppData\\Roaming\\WinTestLab\\artifacts\\screenshots\\screenshot_001.png",
        "size": 245780,
        "dimensions": {
            "width": 1920,
            "height": 1080
        },
        "url": "/artifacts/screenshots/screenshot_001.png"
    }
}
```

### DELETE /browser/sessions/{id}
Close browser session.

**Response:** `204 No Content`

---

## Validation Endpoints

### POST /validations/element
Validate element state.

**Request:**
```json
{
    "session_id": 201,
    "validations": [
        {
            "selector": "#title",
            "property": "text",
            "expected": "Welcome",
            "comparison": "equals"
        },
        {
            "selector": ".price",
            "property": "text",
            "expected": "\\$[0-9]+\\.[0-9]{2}",
            "comparison": "regex"
        }
    ]
}
```

**Response:** `200 OK`
```json
{
    "success": true,
    "data": {
        "passed": true,
        "results": [
            {
                "selector": "#title",
                "passed": true,
                "actual": "Welcome",
                "expected": "Welcome"
            }
        ]
    }
}
```

### POST /validations/visual
Perform visual comparison (local baseline images).

**Request:**
```json
{
    "session_id": 201,
    "baseline_path": "C:\\Users\\user\\AppData\\Roaming\\WinTestLab\\baselines\\login_page.png",
    "threshold": 0.95,
    "ignore_regions": [
        {"x": 0, "y": 0, "width": 200, "height": 50}
    ]
}
```

**Response:** `200 OK`
```json
{
    "success": true,
    "data": {
        "similarity_score": 0.98,
        "passed": true,
        "diff_image_path": "C:\\Users\\user\\AppData\\Roaming\\WinTestLab\\artifacts\\diffs\\diff_001.png",
        "different_pixels": 1250
    }
}
```

### POST /validations/performance
Validate performance metrics.

**Request:**
```json
{
    "session_id": 201,
    "thresholds": {
        "page_load_time": 3000,
        "first_contentful_paint": 1500,
        "time_to_interactive": 5000
    }
}
```

**Response:** `200 OK`

---

## Evidence & Artifacts Endpoints (Local File Management)

### POST /artifacts
Upload or register test artifact (local file).

**Request:** (multipart/form-data OR JSON with path)
```json
{
    "type": "screenshot",
    "name": "Login Screenshot",
    "file_path": "C:\\Users\\user\\AppData\\Roaming\\WinTestLab\\artifacts\\screenshots\\login.png",
    "test_id": 123,
    "step": 5,
    "metadata": {
        "browser": "chromium",
        "viewport": "1920x1080"
    }
}
```

**Response:** `201 Created`
```json
{
    "success": true,
    "data": {
        "artifact_id": 301,
        "file_path": "C:\\Users\\user\\AppData\\Roaming\\WinTestLab\\artifacts\\screenshots\\login.png",
        "url": "/artifacts/301",
        "size": 245780,
        "type": "screenshot"
    }
}
```

### GET /artifacts/{id}
Serve artifact file (local file serving).

**Response:** `200 OK`
Binary file data with appropriate Content-Type header

### DELETE /artifacts/{id}
Delete artifact (remove local file and database record).

**Response:** `204 No Content`

### GET /artifacts
List artifacts with filtering.

**Query Parameters:**
- `type`: screenshot, video, log, report
- `test_id`: Filter by test
- `execution_id`: Filter by execution
- `date_from`: ISO 8601 date
- `date_to`: ISO 8601 date

**Response:** `200 OK`
```json
{
    "success": true,
    "data": {
        "items": [
            {
                "id": 301,
                "name": "Login Screenshot",
                "type": "screenshot",
                "file_path": "C:\\...\\login.png",
                "size": 245780,
                "created_at": "2025-09-14T10:00:00Z"
            }
        ],
        "total": 15
    }
}
```

---

## Reporting Endpoints

### POST /reports
Generate report (local file creation).

**Request:**
```json
{
    "execution_id": 101,
    "format": "html",
    "template": "detailed",
    "output_path": "C:\\Users\\user\\AppData\\Roaming\\WinTestLab\\reports",
    "include_sections": [
        "summary",
        "test_results",
        "screenshots",
        "performance_metrics"
    ]
}
```

**Response:** `202 Accepted`
```json
{
    "success": true,
    "data": {
        "report_id": 401,
        "status": "generating",
        "estimated_time": 30,
        "output_path": "C:\\Users\\user\\AppData\\Roaming\\WinTestLab\\reports\\report_401.html"
    }
}
```

### GET /reports/{id}
Get report status or download.

**Response:** `200 OK`
```json
{
    "success": true,
    "data": {
        "report_id": 401,
        "status": "completed",
        "format": "html",
        "file_path": "C:\\Users\\user\\AppData\\Roaming\\WinTestLab\\reports\\report_401.html",
        "url": "/reports/401/download",
        "size": 1048576
    }
}
```

### GET /reports/trends
Get trend analysis (local SQLite aggregation).

**Query Parameters:**
- `start_date`: ISO 8601 date
- `end_date`: ISO 8601 date
- `group_by`: day, week, month
- `metrics`: Comma-separated metrics

**Response:** `200 OK`
```json
{
    "success": true,
    "data": {
        "period": {
            "start": "2025-09-01",
            "end": "2025-09-14"
        },
        "trends": [
            {
                "date": "2025-09-01",
                "pass_rate": 0.92,
                "avg_duration": 1250,
                "total_executions": 12
            }
        ]
    }
}
```

---

## Human Collaboration Endpoints (Simplified)

### POST /reviews
Create manual review session (local session).

**Request:**
```json
{
    "execution_id": 101,
    "test_result_id": 501,
    "timeout_minutes": 60
}
```

**Response:** `201 Created`
```json
{
    "success": true,
    "data": {
        "review_id": 601,
        "review_url": "http://localhost:3000/reviews/601",
        "expires_at": "2025-09-14T11:00:00Z"
    }
}
```

### POST /reviews/{id}/complete
Complete review with decision.

**Request:**
```json
{
    "decision": "approved",
    "comments": "Test passed successfully",
    "observations": [
        {
            "type": "note",
            "description": "Performance was good"
        }
    ]
}
```

**Response:** `200 OK`

### POST /observations
Submit human observation.

**Request:**
```json
{
    "execution_id": 101,
    "type": "bug",
    "severity": "medium",
    "title": "Button alignment issue",
    "description": "Submit button is slightly misaligned",
    "screenshots": [
        "C:\\Users\\user\\AppData\\Roaming\\WinTestLab\\artifacts\\screenshots\\bug_001.png"
    ]
}
```

**Response:** `201 Created`

---

## System Endpoints (Desktop Specific)

### GET /health
System health check (local components).

**Response:** `200 OK`
```json
{
    "status": "healthy",
    "checks": {
        "database": "healthy",
        "playwright": "healthy",
        "filesystem": "healthy",
        "browser_binaries": "healthy"
    },
    "version": "7.0.0",
    "uptime": 3600,
    "local_time": "2025-09-14T10:00:00",
    "disk_space": {
        "available_gb": 25.4,
        "used_gb": 2.1
    }
}
```

### GET /system/info
Windows system information.

**Response:** `200 OK`
```json
{
    "success": true,
    "data": {
        "os": "Windows 11 Pro",
        "version": "22H2",
        "architecture": "x64",
        "python_version": "3.11.5",
        "app_version": "7.0.0",
        "install_path": "C:\\Program Files\\WinTestLab",
        "data_path": "C:\\Users\\user\\AppData\\Roaming\\WinTestLab",
        "browsers": [
            {"name": "chromium", "version": "119.0.6045.0", "installed": true},
            {"name": "firefox", "version": "118.0.1", "installed": true}
        ]
    }
}
```

### GET /system/logs
Access application logs.

**Query Parameters:**
- `level`: debug, info, warning, error
- `lines`: Number of recent lines (default: 100)
- `component`: app, database, browser, tests

**Response:** `200 OK`
```json
{
    "success": true,
    "data": {
        "logs": [
            {
                "timestamp": "2025-09-14T10:00:00Z",
                "level": "info",
                "component": "app",
                "message": "Application started"
            }
        ],
        "total_lines": 1247,
        "log_file": "C:\\Users\\user\\AppData\\Roaming\\WinTestLab\\logs\\wintestlab.log"
    }
}
```

### POST /system/backup
Create database backup.

**Request:**
```json
{
    "backup_path": "C:\\Users\\user\\Documents\\WinTestLab_Backups",
    "include_artifacts": false
}
```

**Response:** `202 Accepted`
```json
{
    "success": true,
    "data": {
        "backup_id": 701,
        "status": "creating",
        "estimated_size_mb": 15.2
    }
}
```

### POST /system/cleanup
Clean up old data and files.

**Request:**
```json
{
    "older_than_days": 30,
    "cleanup_artifacts": true,
    "cleanup_logs": true,
    "dry_run": false
}
```

**Response:** `200 OK`
```json
{
    "success": true,
    "data": {
        "files_deleted": 127,
        "space_freed_mb": 245.7,
        "database_records_cleaned": 350
    }
}
```

### GET /system/shared-logs
Access shared network folder logs.

**Response:** `200 OK`
```json
{
    "success": true,
    "data": {
        "shared_path": "\\\\shared\\wintestlab_logs",
        "accessible": true,
        "recent_files": [
            {
                "filename": "wintestlab_2025-09-14.log",
                "size_mb": 2.3,
                "modified": "2025-09-14T10:00:00Z"
            }
        ]
    }
}
```

---

## WebSocket Endpoints (Local Connections)

### WS /ws/executions/{execution_id}
Real-time execution updates.

**Client → Server:**
```json
{
    "type": "subscribe",
    "events": ["progress", "logs", "results"]
}
```

**Server → Client:**
```json
{
    "type": "progress",
    "data": {
        "completed": 8,
        "total": 15,
        "current_test": "Login validation",
        "estimated_remaining": 420
    }
}
```

### WS /ws/browser/{session_id}
Browser session control.

**Client → Server:**
```json
{
    "type": "command",
    "action": "click",
    "selector": "#button"
}
```

**Server → Client:**
```json
{
    "type": "result",
    "success": true,
    "screenshot_path": "C:\\...\\screenshot.png"
}
```

### WS /ws/system
System notifications and updates.

**Server → Client:**
```json
{
    "type": "notification",
    "level": "info",
    "message": "Test execution completed",
    "data": {
        "execution_id": 101,
        "status": "completed",
        "pass_rate": 0.87
    }
}
```

---

## Windows Desktop Integration

### POST /desktop/notification
Send Windows desktop notification.

**Request:**
```json
{
    "title": "Test Execution Complete",
    "message": "Shopping Cart Tests - 12/15 passed",
    "icon": "success",
    "duration": 5000,
    "action_url": "http://localhost:3000/executions/101"
}
```

**Response:** `200 OK`

### GET /desktop/file-associations
Check file associations.

**Response:** `200 OK`
```json
{
    "success": true,
    "data": {
        "test_plans": {
            "extension": ".wtl",
            "registered": true
        },
        "reports": {
            "extension": ".wtlr",
            "registered": false
        }
    }
}
```

### POST /desktop/file-associations
Register file associations.

**Request:**
```json
{
    "extensions": [".wtl", ".wtlr"],
    "register": true
}
```

**Response:** `200 OK`

---

## Error Codes (Desktop Specific)

| Code | Description | HTTP Status |
|------|-------------|-------------|
| AUTH_001 | Invalid local credentials | 401 |
| AUTH_002 | Session expired | 401 |
| VAL_001 | Validation error | 400 |
| VAL_002 | Missing required field | 400 |
| RES_001 | Resource not found | 404 |
| RES_002 | Resource already exists | 409 |
| EXEC_001 | Execution failed | 500 |
| EXEC_002 | Execution timeout | 408 |
| BROWSER_001 | Browser launch failed | 500 |
| BROWSER_002 | Browser crashed | 500 |
| FILE_001 | File not found | 404 |
| FILE_002 | File access denied | 403 |
| FILE_003 | Disk space insufficient | 507 |
| SYSTEM_001 | Windows permission error | 403 |
| SYSTEM_002 | Network path unavailable | 503 |
| DB_001 | SQLite database error | 500 |
| DB_002 | Database locked | 423 |

---

## Local Development & Testing

### Python Development Setup
```python
from wintestlab import LocalClient

# Connect to local instance
client = LocalClient(
    base_url="http://localhost:3000/api/v1",
    auto_auth=True  # Use local session
)

# Create test plan
plan = client.test_plans.create(
    name="Local API Tests",
    test_type="E2E"
)

# Execute tests
execution = client.executions.create(
    test_plan_id=plan.id,
    parallel_workers=2
)

# Wait for completion with desktop notifications
result = execution.wait_for_completion(notify_desktop=True)
print(f"Pass rate: {result.pass_rate}%")
```

### JavaScript/Electron Integration
```javascript
// For Electron desktop UI
const { WinTestLabLocal } = require('./wintestlab-local');

const client = new WinTestLabLocal({
    baseUrl: 'http://localhost:3000/api/v1'
});

// Create and execute test
const plan = await client.testPlans.create({
    name: 'UI Tests',
    testType: 'E2E'
});

const execution = await client.executions.create({
    testPlanId: plan.id,
    parallelWorkers: 2
});

// Subscribe to desktop updates
execution.on('progress', (data) => {
    // Update Electron UI
    mainWindow.webContents.send('test-progress', data);
});
```

---

## Installation & Configuration

### Windows Installer Configuration
- **Install Path**: `C:\Program Files\WinTestLab`
- **Data Path**: `%APPDATA%\WinTestLab`
- **Logs Path**: `%APPDATA%\WinTestLab\logs`
- **Shared Logs**: `\\shared\wintestlab_logs` (configurable)

### Default Configuration File
```json
{
    "server": {
        "host": "localhost",
        "port": 3000,
        "debug": false
    },
    "database": {
        "path": "%APPDATA%\\WinTestLab\\wintestlab.db"
    },
    "testing": {
        "default_browser": "chromium",
        "max_parallel_workers": 4,
        "screenshot_on_failure": true,
        "artifact_retention_days": 30
    },
    "logging": {
        "level": "INFO",
        "local_path": "%APPDATA%\\WinTestLab\\logs",
        "shared_path": "\\\\shared\\wintestlab_logs",
        "max_file_size_mb": 100
    }
}
```

### API Documentation
- **Interactive Docs**: `http://localhost:3000/docs` (Swagger UI)
- **OpenAPI Spec**: `http://localhost:3000/openapi.json`
- **Health Check**: `http://localhost:3000/health`

---

**Document Version**: 1.0  
**Last Updated**: September 14, 2025  
**API Version**: v1  
**Target Platform**: Windows 10/11 Desktop  
**Status**: Planning Phase - Ready for Implementation