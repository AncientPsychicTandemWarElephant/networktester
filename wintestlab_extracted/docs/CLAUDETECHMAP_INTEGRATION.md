# CLAUDETECHMAP Integration Guide for WinTestLab

This guide explains how to integrate WinTestLab with your CLAUDETECHMAP testing infrastructure.

## Overview

WinTestLab provides distributed browser testing capabilities for CLAUDETECHMAP's tech tree visualization and D3.js components. It supports specialized tests for position fix validation, cross-browser compatibility, and performance monitoring.

## Integration Architecture

```
CLAUDETECHMAP Server (10.0.0.24)
         |
         | WebSocket (port 8765)
         ↓
   WinTestLab Instances
   ├── Laptop 1 (Windows)
   ├── Laptop 2 (Windows)
   └── Laptop N (Windows)
```

## Setting Up Integration

### 1. Configure CC Terminal Client

On your CLAUDETECHMAP server, update the remote client configuration:

```javascript
// remote-playwright-client.js modifications
const WINTESTLAB_CONFIG = {
    port: 8765,  // WinTestLab default port
    token: process.env.WINTESTLAB_TOKEN || 'your-jwt-token',
    timeout: 30000,
    retries: 3
};

// Updated connection
class RemotePlaywrightClient {
    constructor(laptopIP, port = WINTESTLAB_CONFIG.port) {
        this.baseUrl = `ws://${laptopIP}:${port}`;
        this.token = WINTESTLAB_CONFIG.token;
    }
    
    async connect() {
        this.ws = new WebSocket(this.baseUrl);
        
        // Authenticate on connection
        this.ws.on('open', () => {
            this.ws.send(JSON.stringify({
                type: 'auth',
                token: this.token,
                name: 'CLAUDETECHMAP-CC',
                capabilities: ['playwright', 'puppeteer']
            }));
        });
    }
}
```

### 2. Generate Authentication Token

Generate a JWT token for secure communication:

```bash
# On WinTestLab machine
python -m wintestlab.tools.generate_token --name "CLAUDETECHMAP" --days 365
```

This will output a token like:
```
Token generated successfully:
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...

Add this to your CLAUDETECHMAP .env file:
WINTESTLAB_TOKEN=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

### 3. Configure Network Discovery

WinTestLab supports automatic discovery. On your CLAUDETECHMAP server:

```javascript
// auto-discover-wintestlab.js
const bonjour = require('bonjour')();

// Browse for WinTestLab instances
const browser = bonjour.find({ type: 'wintestlab' });

browser.on('up', service => {
    console.log(`Found WinTestLab at ${service.host}:${service.port}`);
    // Auto-connect to discovered instance
});
```

## Specialized Test Types for CLAUDETECHMAP

### Position Fix Validation

Test that D3.js cards are not stuck at (0,0):

```javascript
const testConfig = {
    type: 'test_request',
    test_config: {
        name: 'CLAUDETECHMAP Position Fix Validation',
        type: 'position_fix',
        framework: 'playwright',
        url: 'http://10.0.0.26:4004/tech-tree-from-working-latest.html',
        browsers: ['chromium', 'firefox', 'webkit'],
        timeout: 30000,
        assertions: {
            no_clustering: true,
            valid_positions: true,
            proper_distribution: true
        }
    }
};
```

### Tech Tree Comprehensive Test

Full tech tree functionality validation:

```javascript
const testConfig = {
    type: 'test_request',
    test_config: {
        name: 'Tech Tree Full Test',
        type: 'tech_tree',
        framework: 'playwright',
        url: 'http://10.0.0.26:4004/tech-tree-from-working-latest.html',
        browsers: ['chromium'],
        actions: [
            { type: 'wait_for_load', timeout: 5000 },
            { type: 'check_nodes', expected_count: 2 },
            { type: 'drag_node', from: 'tech-1', to: { x: 400, y: 300 } },
            { type: 'verify_persistence', refresh: true },
            { type: 'check_dependencies', count: 1 }
        ]
    }
};
```

### Performance Monitoring

Monitor rendering performance:

```javascript
const testConfig = {
    type: 'test_request',
    test_config: {
        name: 'D3.js Performance Test',
        type: 'performance',
        framework: 'playwright',
        url: 'http://10.0.0.26:4004/tech-tree-from-working-latest.html',
        browsers: ['chromium'],
        metrics: [
            'first_contentful_paint',
            'largest_contentful_paint',
            'cumulative_layout_shift',
            'time_to_interactive',
            'd3_render_time'
        ],
        thresholds: {
            d3_render_time: 2000,  // 2 second max
            time_to_interactive: 3000  // 3 second max
        }
    }
};
```

## Message Protocol

### Request Format

```json
{
    "type": "test_request",
    "id": "unique-request-id",
    "test_config": {
        "name": "Test Name",
        "type": "position_fix|tech_tree|performance|accessibility",
        "framework": "playwright|puppeteer",
        "url": "http://10.0.0.26:4004/...",
        "browsers": ["chromium", "firefox", "webkit"],
        "timeout": 30000,
        "priority": "normal|high|critical",
        "retry_on_failure": true,
        "screenshot_on_failure": true
    }
}
```

### Response Format

```json
{
    "type": "test_complete",
    "test_id": "test-uuid",
    "status": "completed|failed",
    "result": {
        "summary": {
            "passed": 7,
            "failed": 0,
            "total": 7
        },
        "browsers": [
            {
                "browser": "chromium",
                "success": true,
                "tests": [
                    {
                        "name": "no_clustering_fix",
                        "passed": true,
                        "message": "No nodes clustered at (0,0)",
                        "details": {
                            "clusteredCount": 0,
                            "totalNodes": 2
                        }
                    }
                ],
                "performance": {
                    "d3_render_time": 1523,
                    "memory_usage": 45.2
                }
            }
        ],
        "screenshots": [
            "/screenshots/test-uuid-chromium-final.png"
        ]
    }
}
```

## Load Balancing Strategy

WinTestLab automatically distributes tests across available laptops:

1. **Health-based routing**: Tests go to least loaded machines
2. **Capability matching**: Puppeteer tests only go to Puppeteer-capable machines
3. **Priority queuing**: Critical tests execute first
4. **Automatic failover**: If a laptop fails, tests redistribute

## Monitoring Integration

### Prometheus Metrics

WinTestLab exposes metrics at `http://laptop-ip:9090/metrics`:

```
# HELP wintestlab_active_connections Number of active CC terminal connections
# TYPE wintestlab_active_connections gauge
wintestlab_active_connections 3

# HELP wintestlab_tests_completed_total Total number of tests completed
# TYPE wintestlab_tests_completed_total counter
wintestlab_tests_completed_total{status="success"} 142
wintestlab_tests_completed_total{status="failed"} 8

# HELP wintestlab_test_duration_seconds Test execution duration
# TYPE wintestlab_test_duration_seconds histogram
wintestlab_test_duration_seconds_bucket{le="5.0"} 89
wintestlab_test_duration_seconds_bucket{le="10.0"} 134
```

### Grafana Dashboard

Import the provided dashboard for real-time monitoring:

```json
{
    "dashboard": {
        "title": "WinTestLab - CLAUDETECHMAP Testing",
        "panels": [
            {
                "title": "Active Test Workers",
                "targets": [{"expr": "wintestlab_active_connections"}]
            },
            {
                "title": "Test Success Rate",
                "targets": [{"expr": "rate(wintestlab_tests_completed_total[5m])"}]
            },
            {
                "title": "D3.js Render Time",
                "targets": [{"expr": "histogram_quantile(0.95, wintestlab_d3_render_time)"}]
            }
        ]
    }
}
```

## Troubleshooting Common Issues

### Connection Refused

```bash
# Check if WinTestLab is running
telnet laptop-ip 8765

# Check firewall
netsh advfirewall firewall show rule name="WinTestLab"

# Check logs
type %APPDATA%\WinTestLab\logs\app.log
```

### Authentication Failed

```bash
# Verify token is correct
echo %WINTESTLAB_TOKEN%

# Test token manually
curl -X POST http://laptop-ip:8765/api/auth/verify -H "Authorization: Bearer YOUR_TOKEN"
```

### Tests Not Executing

```bash
# Check worker status
curl http://laptop-ip:8765/api/workers/status

# View test queue
curl http://laptop-ip:8765/api/queue/status

# Force worker restart
curl -X POST http://laptop-ip:8765/api/workers/restart
```

## Best Practices

1. **Use Priority Levels**: Mark position fix tests as 'high' priority
2. **Enable Screenshots**: Always capture on failure for debugging
3. **Set Reasonable Timeouts**: D3.js visualization may need 5-10 seconds
4. **Monitor Performance**: Track render times to catch regressions
5. **Distribute Load**: Use at least 2-3 Windows laptops for redundancy

## Example Integration Script

Complete example for CLAUDETECHMAP:

```javascript
// claudetechmap-wintestlab-runner.js
const { RemotePlaywrightClient } = require('./remote-playwright-client');

class CLAUDETECHMAPTestRunner {
    constructor() {
        this.clients = [];
        this.discover();
    }
    
    async discover() {
        // Auto-discover WinTestLab instances
        const instances = await this.findWinTestLabInstances();
        
        for (const instance of instances) {
            const client = new RemotePlaywrightClient(instance.ip, instance.port);
            await client.connect();
            this.clients.push(client);
        }
    }
    
    async runPositionFixValidation() {
        const results = await Promise.all(
            this.clients.map(client => 
                client.runTest({
                    name: 'Position Fix Validation',
                    type: 'position_fix',
                    url: 'http://10.0.0.26:4004/tech-tree-from-working-latest.html',
                    browsers: ['chromium', 'firefox', 'webkit']
                })
            )
        );
        
        return this.aggregateResults(results);
    }
    
    async runComprehensiveTests() {
        // Run all test types in parallel
        const tests = [
            this.runPositionFixValidation(),
            this.runTechTreeTests(),
            this.runPerformanceTests(),
            this.runAccessibilityTests()
        ];
        
        return await Promise.all(tests);
    }
}

// Usage
const runner = new CLAUDETECHMAPTestRunner();
await runner.runComprehensiveTests();
```

## Support

For CLAUDETECHMAP-specific integration issues:
- Check WinTestLab logs: `%APPDATA%\WinTestLab\logs\`
- Review WebSocket messages in debug mode
- Contact support with test IDs for investigation

Remember to keep your WinTestLab instances updated for the latest CLAUDETECHMAP test types and improvements!
