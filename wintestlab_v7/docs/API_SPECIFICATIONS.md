# WinTestLab v7 - API Specifications

## API Overview

RESTful API built with FastAPI, following OpenAPI 3.0 specification with WebSocket support for real-time features.

## Base Configuration

### Base URLs
- Development: `http://localhost:8000/api/v1`
- Staging: `https://staging.wintestlab.com/api/v1`
- Production: `https://api.wintestlab.com/v1`

### Authentication
```http
Authorization: Bearer <JWT_TOKEN>
```

### Common Headers
```http
Content-Type: application/json
Accept: application/json
X-Request-ID: <UUID>
X-Client-Version: 7.0.0
```

### Rate Limiting
- 1000 requests per minute per user
- 100 requests per minute for unauthenticated
- WebSocket: 100 messages per minute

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
            "field": "email",
            "details": {}
        }
    ]
}
```

---

## Authentication Endpoints

### POST /auth/register
Register a new user account.

**Request:**
```json
{
    "email": "user@example.com",
    "password": "SecurePass123!",
    "username": "testuser",
    "full_name": "Test User"
}
```

**Response:** `201 Created`
```json
{
    "success": true,
    "data": {
        "user": {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "email": "user@example.com",
            "username": "testuser",
            "role": "tester"
        },
        "access_token": "eyJhbGciOiJIUzI1NiIs...",
        "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
        "expires_in": 3600
    }
}
```

### POST /auth/login
Authenticate user and receive tokens.

**Request:**
```json
{
    "email": "user@example.com",
    "password": "SecurePass123!"
}
```

**Response:** `200 OK`
```json
{
    "success": true,
    "data": {
        "access_token": "eyJhbGciOiJIUzI1NiIs...",
        "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
        "token_type": "bearer",
        "expires_in": 3600
    }
}
```

### POST /auth/refresh
Refresh access token using refresh token.

**Request:**
```json
{
    "refresh_token": "eyJhbGciOiJIUzI1NiIs..."
}
```

**Response:** `200 OK`

### POST /auth/logout
Invalidate current session.

**Response:** `204 No Content`

---

## Test Management Endpoints

### POST /test-plans
Create a new test plan.

**Request:**
```json
{
    "name": "E2E Shopping Cart Tests",
    "description": "Complete shopping cart functionality testing",
    "test_type": "E2E",
    "config": {
        "base_url": "https://shop.example.com",
        "environment": "staging",
        "parallel_execution": true,
        "max_workers": 5
    },
    "tags": ["shopping", "critical", "regression"]
}
```

**Response:** `201 Created`
```json
{
    "success": true,
    "data": {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "name": "E2E Shopping Cart Tests",
        "status": "draft",
        "created_at": "2025-09-14T10:00:00Z",
        "test_cases_count": 0
    }
}
```

### GET /test-plans
List all test plans with filtering.

**Query Parameters:**
- `status`: draft, active, archived
- `test_type`: UNIT, INTEGRATION, E2E, PERFORMANCE
- `tags`: Comma-separated tags
- `page`: Page number (default: 1)
- `limit`: Items per page (default: 20)
- `sort`: created_at, updated_at, name
- `order`: asc, desc

**Response:** `200 OK`
```json
{
    "success": true,
    "data": {
        "items": [...],
        "total": 150,
        "page": 1,
        "pages": 8,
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
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "name": "E2E Shopping Cart Tests",
        "description": "...",
        "test_cases": [...],
        "executions": [...],
        "statistics": {
            "total_cases": 25,
            "last_run": "2025-09-14T09:00:00Z",
            "pass_rate": 0.92
        }
    }
}
```

### PUT /test-plans/{id}
Update test plan.

**Request:** (Partial update supported)
```json
{
    "name": "Updated Test Plan Name",
    "status": "active"
}
```

**Response:** `200 OK`

### DELETE /test-plans/{id}
Soft delete test plan.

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
Start test execution.

**Request:**
```json
{
    "test_plan_id": "550e8400-e29b-41d4-a716-446655440000",
    "environment_id": "dev-env-001",
    "config": {
        "parallel_workers": 5,
        "continue_on_failure": true,
        "retry_failed": true,
        "max_retries": 3,
        "timeout_seconds": 3600
    },
    "notify_channels": ["email", "slack"]
}
```

**Response:** `202 Accepted`
```json
{
    "success": true,
    "data": {
        "execution_id": "750e8400-e29b-41d4-a716-446655440000",
        "status": "pending",
        "estimated_duration": 1800,
        "websocket_url": "/ws/executions/750e8400-e29b-41d4-a716-446655440000"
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
        "id": "750e8400-e29b-41d4-a716-446655440000",
        "status": "running",
        "progress": {
            "total": 25,
            "completed": 15,
            "passed": 14,
            "failed": 1,
            "skipped": 0
        },
        "started_at": "2025-09-14T10:00:00Z",
        "duration_ms": 45000,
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
Stream execution logs.

**Query Parameters:**
- `level`: debug, info, warning, error
- `tail`: Number of recent lines
- `follow`: Stream updates (SSE)

**Response:** `200 OK` (Server-Sent Events)
```
data: {"timestamp": "2025-09-14T10:00:00Z", "level": "info", "message": "Test started"}
data: {"timestamp": "2025-09-14T10:00:01Z", "level": "info", "message": "Browser launched"}
```

---

## Browser Automation Endpoints

### POST /browser/sessions
Create browser session.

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
    "proxy": {
        "server": "http://proxy.example.com:8080",
        "username": "user",
        "password": "pass"
    },
    "recording": {
        "enabled": true,
        "dir": "./recordings"
    }
}
```

**Response:** `201 Created`
```json
{
    "success": true,
    "data": {
        "session_id": "950e8400-e29b-41d4-a716-446655440000",
        "browser_type": "chromium",
        "status": "active",
        "websocket_url": "/ws/browser/950e8400-e29b-41d4-a716-446655440000"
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
Capture screenshot.

**Request:**
```json
{
    "full_page": true,
    "clip": {
        "x": 0,
        "y": 0,
        "width": 800,
        "height": 600
    }
}
```

**Response:** `200 OK`
```json
{
    "success": true,
    "data": {
        "screenshot_url": "/artifacts/screenshots/abc123.png",
        "size": 245780,
        "dimensions": {
            "width": 1920,
            "height": 1080
        }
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
    "session_id": "950e8400-e29b-41d4-a716-446655440000",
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
Perform visual comparison.

**Request:**
```json
{
    "session_id": "950e8400-e29b-41d4-a716-446655440000",
    "baseline_id": "baseline-001",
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
        "diff_image_url": "/artifacts/diffs/diff-123.png",
        "different_pixels": 1250
    }
}
```

### POST /validations/performance
Validate performance metrics.

**Request:**
```json
{
    "session_id": "950e8400-e29b-41d4-a716-446655440000",
    "thresholds": {
        "page_load_time": 3000,
        "first_contentful_paint": 1500,
        "time_to_interactive": 5000
    }
}
```

**Response:** `200 OK`

---

## Evidence & Artifacts Endpoints

### POST /artifacts
Upload test artifact.

**Request:** (multipart/form-data)
```
------WebKitFormBoundary
Content-Disposition: form-data; name="file"; filename="screenshot.png"
Content-Type: image/png

[binary data]
------WebKitFormBoundary
Content-Disposition: form-data; name="metadata"

{"type": "screenshot", "test_id": "123", "step": 5}
------WebKitFormBoundary--
```

**Response:** `201 Created`
```json
{
    "success": true,
    "data": {
        "artifact_id": "artifact-123",
        "url": "/artifacts/artifact-123",
        "size": 245780,
        "type": "screenshot"
    }
}
```

### GET /artifacts/{id}
Download artifact.

**Response:** `200 OK`
Binary file data with appropriate Content-Type header

### DELETE /artifacts/{id}
Delete artifact.

**Response:** `204 No Content`

### POST /artifacts/compare
Compare test executions.

**Request:**
```json
{
    "execution_ids": [
        "exec-001",
        "exec-002"
    ],
    "comparison_type": "sequential",
    "include_artifacts": true
}
```

**Response:** `200 OK`
```json
{
    "success": true,
    "data": {
        "comparison_id": "comp-123",
        "differences": [...],
        "similarity_score": 0.85,
        "report_url": "/reports/comp-123"
    }
}
```

---

## Reporting Endpoints

### POST /reports
Generate report.

**Request:**
```json
{
    "execution_id": "750e8400-e29b-41d4-a716-446655440000",
    "format": "html",
    "template": "detailed",
    "include_sections": [
        "summary",
        "test_results",
        "performance_metrics",
        "screenshots",
        "recommendations"
    ]
}
```

**Response:** `202 Accepted`
```json
{
    "success": true,
    "data": {
        "report_id": "report-123",
        "status": "generating",
        "estimated_time": 30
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
        "report_id": "report-123",
        "status": "completed",
        "format": "html",
        "url": "/reports/report-123/download",
        "size": 1048576
    }
}
```

### GET /reports/trends
Get trend analysis.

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
                "total_executions": 45
            }
        ]
    }
}
```

### GET /reports/executive-summary
Get executive dashboard data.

**Response:** `200 OK`
```json
{
    "success": true,
    "data": {
        "kpis": {
            "overall_pass_rate": 0.94,
            "tests_executed": 15420,
            "bugs_found": 127,
            "automation_coverage": 0.78
        },
        "risk_indicators": [...],
        "recommendations": [...]
    }
}
```

---

## Human Collaboration Endpoints

### POST /reviews
Create manual review session.

**Request:**
```json
{
    "execution_id": "750e8400-e29b-41d4-a716-446655440000",
    "test_result_id": "result-123",
    "reviewers": ["user1@example.com", "user2@example.com"],
    "timeout_minutes": 60
}
```

**Response:** `201 Created`
```json
{
    "success": true,
    "data": {
        "review_id": "review-123",
        "review_url": "https://app.wintestlab.com/reviews/review-123",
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
    "comments": "Looks good, minor UI issue noted",
    "observations": [
        {
            "type": "bug",
            "severity": "low",
            "description": "Button text slightly misaligned"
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
    "execution_id": "750e8400-e29b-41d4-a716-446655440000",
    "type": "bug",
    "severity": "high",
    "title": "Cart total calculation error",
    "description": "Total shows $0 when multiple items added",
    "screenshots": ["screenshot-1.png", "screenshot-2.png"]
}
```

**Response:** `201 Created`

### POST /collaboration/sessions
Start collaborative debugging session.

**Request:**
```json
{
    "execution_id": "750e8400-e29b-41d4-a716-446655440000",
    "participants": ["user1@example.com", "user2@example.com"],
    "type": "debugging"
}
```

**Response:** `201 Created`
```json
{
    "success": true,
    "data": {
        "session_id": "collab-123",
        "join_url": "https://app.wintestlab.com/collaborate/collab-123",
        "webrtc_config": {
            "ice_servers": [...]
        }
    }
}
```

---

## System Endpoints

### GET /health
Health check endpoint.

**Response:** `200 OK`
```json
{
    "status": "healthy",
    "checks": {
        "database": "healthy",
        "redis": "healthy",
        "playwright": "healthy",
        "storage": "healthy"
    },
    "version": "7.0.0",
    "uptime": 864000
}
```

### GET /metrics
Prometheus metrics endpoint.

**Response:** `200 OK`
```
# HELP test_executions_total Total number of test executions
# TYPE test_executions_total counter
test_executions_total 15420

# HELP test_duration_seconds Test execution duration
# TYPE test_duration_seconds histogram
test_duration_seconds_bucket{le="0.1"} 1520
test_duration_seconds_bucket{le="0.5"} 8420
```

### GET /status
System status and statistics.

**Response:** `200 OK`
```json
{
    "success": true,
    "data": {
        "active_sessions": 45,
        "queued_jobs": 12,
        "storage_used_gb": 125.4,
        "cpu_usage": 0.42,
        "memory_usage": 0.68
    }
}
```

---

## WebSocket Endpoints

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
        "completed": 15,
        "total": 25,
        "current_test": "Login validation"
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
    "screenshot": "base64..."
}
```

### WS /ws/collaborate/{session_id}
Collaborative session communication.

**Client → Server:**
```json
{
    "type": "cursor",
    "position": {"x": 100, "y": 200}
}
```

**Server → Client:**
```json
{
    "type": "participant_cursor",
    "user_id": "user-123",
    "position": {"x": 100, "y": 200}
}
```

---

## Error Codes

| Code | Description | HTTP Status |
|------|-------------|-------------|
| AUTH_001 | Invalid credentials | 401 |
| AUTH_002 | Token expired | 401 |
| AUTH_003 | Insufficient permissions | 403 |
| VAL_001 | Validation error | 400 |
| VAL_002 | Missing required field | 400 |
| RES_001 | Resource not found | 404 |
| RES_002 | Resource already exists | 409 |
| EXEC_001 | Execution failed | 500 |
| EXEC_002 | Execution timeout | 408 |
| RATE_001 | Rate limit exceeded | 429 |
| SYS_001 | Internal server error | 500 |
| SYS_002 | Service unavailable | 503 |

---

## SDK Examples

### Python SDK
```python
from wintestlab import Client

client = Client(
    base_url="https://api.wintestlab.com/v1",
    api_key="your-api-key"
)

# Create test plan
plan = client.test_plans.create(
    name="API Tests",
    test_type="E2E"
)

# Execute tests
execution = client.executions.create(
    test_plan_id=plan.id,
    parallel_workers=5
)

# Wait for completion
result = execution.wait_for_completion()
print(f"Pass rate: {result.pass_rate}%")
```

### JavaScript SDK
```javascript
import { WinTestLabClient } from '@wintestlab/sdk';

const client = new WinTestLabClient({
    baseUrl: 'https://api.wintestlab.com/v1',
    apiKey: 'your-api-key'
});

// Create and execute test
const plan = await client.testPlans.create({
    name: 'UI Tests',
    testType: 'E2E'
});

const execution = await client.executions.create({
    testPlanId: plan.id,
    parallelWorkers: 5
});

// Subscribe to updates
execution.on('progress', (data) => {
    console.log(`Progress: ${data.completed}/${data.total}`);
});
```

---

## Postman Collection

Available at: `/docs/postman/wintestlab-v7.postman_collection.json`

## OpenAPI Specification

Available at: `/openapi.json`

Interactive documentation: `/docs` (Swagger UI)

---

**Document Version**: 1.0  
**Last Updated**: September 14, 2025  
**API Version**: v1  
**Status**: Ready for Implementation