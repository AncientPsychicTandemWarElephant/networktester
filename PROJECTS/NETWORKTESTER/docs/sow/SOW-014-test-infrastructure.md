# SOW-014: Test Infrastructure & Mocks

## Overview

**Purpose:** Define the testing infrastructure including mock services, test data factories, and simulation modes for development and CI/CD without physical hardware.

**Scope:** Unit tests, integration tests, and mock Agent API for frontend development

## Requirements

### Functional Requirements

1. **Mock Agent API**
   - Simulates Agent REST API responses
   - Configurable latency and error injection
   - Realistic iperf3 result simulation
   - Multiple scenario presets (all pass, some fail, network issues)

2. **Test Data Factories**
   - Generate realistic test results
   - Device scan data generation
   - Time-series metrics simulation
   - Edge case data sets

3. **iperf3 Output Simulation**
   - JSON output format matching real iperf3
   - Configurable throughput, jitter, packet loss
   - Multi-stream result generation
   - Error condition simulation

4. **CI/CD Integration**
   - Headless test execution
   - Coverage reporting
   - Performance benchmarks
   - Screenshot comparison (optional)

### Non-Functional Requirements

| Requirement | Target | Measurement |
|-------------|--------|-------------|
| Unit Test Coverage | > 80% | Lines covered |
| Integration Test Coverage | > 60% | API endpoints covered |
| Mock Response Time | < 50ms | Simulated latency excluded |
| CI Pipeline Duration | < 5 minutes | Full test suite |
| Test Isolation | 100% | No shared state between tests |

## Mock Agent API

### Configuration

```python
# mock_agent_config.py

class MockAgentConfig:
    """Configuration for Mock Agent API behavior."""

    # Response timing
    base_latency_ms: int = 10
    latency_variance_ms: int = 5

    # Failure injection
    failure_rate: float = 0.0  # 0.0 to 1.0
    timeout_rate: float = 0.0

    # Scenario presets
    scenario: str = "happy_path"  # happy_path, degraded, failing, offline

    # iperf3 simulation
    base_throughput_mbps: int = 940
    throughput_variance_mbps: int = 20
    jitter_ms: float = 0.5
    packet_loss_percent: float = 0.0


SCENARIOS = {
    "happy_path": MockAgentConfig(
        base_throughput_mbps=940,
        packet_loss_percent=0.0,
        failure_rate=0.0
    ),
    "degraded": MockAgentConfig(
        base_throughput_mbps=750,
        jitter_ms=2.5,
        packet_loss_percent=0.5,
        failure_rate=0.1
    ),
    "failing": MockAgentConfig(
        base_throughput_mbps=400,
        jitter_ms=10.0,
        packet_loss_percent=5.0,
        failure_rate=0.3
    ),
    "offline": MockAgentConfig(
        failure_rate=1.0,
        timeout_rate=1.0
    )
}
```

### Mock Endpoints

```python
# mock_agent.py

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
import asyncio
import random

app = FastAPI(title="Mock Agent API")
config = MockAgentConfig()

@app.get("/api/v1/health")
async def health():
    """Mock health endpoint."""
    await _simulate_latency()
    if _should_fail():
        raise HTTPException(status_code=503, detail="Service unavailable")
    return {
        "status": "healthy",
        "version": "1.0.0-mock",
        "uptime_seconds": random.randint(1000, 100000),
        "iperf3_servers": 3
    }

@app.post("/api/v1/iperf3/start")
async def start_iperf3(request: Iperf3StartRequest):
    """Mock iperf3 test start."""
    await _simulate_latency()
    if _should_fail():
        raise HTTPException(status_code=500, detail="Failed to start iperf3")

    return {
        "session_id": f"mock-{uuid.uuid4().hex[:8]}",
        "port": request.port or 5201,
        "status": "running"
    }

@app.get("/api/v1/iperf3/result/{session_id}")
async def get_iperf3_result(session_id: str):
    """Mock iperf3 result."""
    await _simulate_latency()
    if _should_fail():
        raise HTTPException(status_code=500, detail="Test failed")

    return _generate_iperf3_result()

@app.post("/api/v1/devices/scan")
async def scan_devices(request: ScanRequest):
    """Mock device scan."""
    await _simulate_latency()
    return {
        "devices": _generate_device_list(request.targets),
        "unknown_devices": [],
        "duration_ms": random.randint(1500, 3000)
    }

async def _simulate_latency():
    """Add realistic network latency."""
    delay = config.base_latency_ms + random.randint(0, config.latency_variance_ms)
    await asyncio.sleep(delay / 1000)

def _should_fail():
    """Determine if request should fail based on config."""
    return random.random() < config.failure_rate
```

### iperf3 Result Generator

```python
# iperf3_simulator.py

def generate_iperf3_result(
    duration_seconds: int = 10,
    parallel_streams: int = 1,
    protocol: str = "tcp"
) -> dict:
    """Generate realistic iperf3 JSON output."""

    throughput_bps = (config.base_throughput_mbps +
                      random.randint(-config.throughput_variance_mbps,
                                     config.throughput_variance_mbps)) * 1_000_000

    # Generate interval data
    intervals = []
    for i in range(duration_seconds):
        interval_throughput = throughput_bps * (0.95 + random.random() * 0.1)
        intervals.append({
            "sum": {
                "start": float(i),
                "end": float(i + 1),
                "seconds": 1.0,
                "bytes": int(interval_throughput / 8),
                "bits_per_second": interval_throughput,
                "retransmits": random.randint(0, 5) if protocol == "tcp" else 0
            }
        })

    result = {
        "start": {
            "test_start": {
                "protocol": protocol.upper(),
                "num_streams": parallel_streams,
                "blksize": 131072,
                "duration": duration_seconds
            },
            "timestamp": {
                "time": datetime.utcnow().isoformat(),
                "timesecs": int(time.time())
            }
        },
        "intervals": intervals,
        "end": {
            "sum_sent": {
                "bytes": int(throughput_bps * duration_seconds / 8),
                "bits_per_second": throughput_bps
            },
            "sum_received": {
                "bytes": int(throughput_bps * duration_seconds / 8 * 0.99),
                "bits_per_second": throughput_bps * 0.99
            }
        }
    }

    # Add UDP-specific fields
    if protocol == "udp":
        result["end"]["sum"] = {
            "jitter_ms": config.jitter_ms + random.random() * 0.5,
            "lost_packets": int(duration_seconds * 100 * config.packet_loss_percent / 100),
            "packets": duration_seconds * 100,
            "lost_percent": config.packet_loss_percent
        }

    return result


def generate_iperf3_error(error_type: str = "connection_refused") -> dict:
    """Generate iperf3 error output."""
    errors = {
        "connection_refused": {
            "error": "error - unable to connect to server: Connection refused"
        },
        "timeout": {
            "error": "error - test timed out waiting for server response"
        },
        "interrupted": {
            "error": "error - the test was interrupted"
        },
        "bind_failed": {
            "error": "error - unable to bind: Address already in use"
        }
    }
    return errors.get(error_type, errors["connection_refused"])
```

## Test Data Factories

### Device Factory

```python
# factories/device_factory.py

from dataclasses import dataclass
from typing import List, Optional
import random

@dataclass
class MockDevice:
    ip: str
    name: str
    device_type: str
    online: bool
    ping_ms: Optional[float]
    ports: List[dict]

class DeviceFactory:
    """Generate realistic device data for testing."""

    KNOWN_DEVICES = [
        ("10.42.0.1", "Controller PC", "controller", []),
        ("10.42.0.10", "Robot TCP-RS485", "serial", [1002, 1003]),
        ("10.42.0.11", "Front Camera", "camera", [554, 8554]),
        ("10.42.0.12", "Payload Camera", "camera", [554, 8554]),
        ("10.42.0.13", "Rear Camera", "camera", [554]),
        ("10.42.0.20", "Auxiliary TCP-Serial", "serial", [1002]),
        ("10.42.0.100", "Magneto (LattePanda)", "compute", []),
        ("10.42.0.101", "Magneto Femto", "camera", []),
        ("10.42.0.111", "Scope 4K Femto", "camera", [1002, 1003]),
        ("10.42.0.113", "Monic PWM PCB", "control", [1002]),
        ("10.42.0.201", "Argus Lidar", "lidar", [2368, 56300]),
        ("10.42.0.202", "Argus TCP2Serial/IMU", "serial", [1002, 1003]),
        ("10.42.0.205", "Sonobotics UT Module", "sensor", []),
        ("10.42.0.206", "Thornetix UT Module", "sensor", [3134]),
    ]

    @classmethod
    def all_online(cls) -> List[MockDevice]:
        """All devices online with good metrics."""
        return [
            MockDevice(
                ip=ip,
                name=name,
                device_type=dtype,
                online=True,
                ping_ms=round(random.uniform(0.5, 2.0), 1),
                ports=[{"port": p, "open": True} for p in ports]
            )
            for ip, name, dtype, ports in cls.KNOWN_DEVICES
        ]

    @classmethod
    def some_offline(cls, offline_count: int = 3) -> List[MockDevice]:
        """Some devices offline."""
        devices = cls.all_online()
        offline_indices = random.sample(range(len(devices)), offline_count)
        for i in offline_indices:
            devices[i].online = False
            devices[i].ping_ms = None
            devices[i].ports = [{"port": p["port"], "open": False} for p in devices[i].ports]
        return devices

    @classmethod
    def degraded_network(cls) -> List[MockDevice]:
        """All online but some ports failing."""
        devices = cls.all_online()
        for device in devices:
            for port in device.ports:
                if random.random() < 0.2:  # 20% port failure
                    port["open"] = False
            device.ping_ms = round(random.uniform(1.0, 10.0), 1)  # Higher latency
        return devices

    @classmethod
    def with_unknown(cls) -> List[MockDevice]:
        """Include unknown devices."""
        devices = cls.all_online()
        devices.append(MockDevice(
            ip="10.42.0.99",
            name="(Unknown Device)",
            device_type="unknown",
            online=True,
            ping_ms=round(random.uniform(1.0, 5.0), 1),
            ports=[]
        ))
        return devices
```

### Test Result Factory

```python
# factories/result_factory.py

@dataclass
class PortTestResult:
    port_name: str
    link_up: bool
    speed_gbps: float
    throughput_mbps: float
    passed: bool
    failure_reason: Optional[str]

class TestResultFactory:
    """Generate test result data."""

    PORTS = ["tether", "port1", "port2", "port3", "port4", "port5"]

    @classmethod
    def all_pass(cls) -> List[PortTestResult]:
        """All ports passing."""
        return [
            PortTestResult(
                port_name=port,
                link_up=True,
                speed_gbps=1.0,
                throughput_mbps=round(random.uniform(935, 950), 1),
                passed=True,
                failure_reason=None
            )
            for port in cls.PORTS
        ]

    @classmethod
    def one_fail_link(cls) -> List[PortTestResult]:
        """One port with link down."""
        results = cls.all_pass()
        fail_idx = random.randint(1, len(results) - 1)
        results[fail_idx] = PortTestResult(
            port_name=results[fail_idx].port_name,
            link_up=False,
            speed_gbps=0,
            throughput_mbps=0,
            passed=False,
            failure_reason="Link down"
        )
        return results

    @classmethod
    def one_fail_throughput(cls) -> List[PortTestResult]:
        """One port with low throughput."""
        results = cls.all_pass()
        fail_idx = random.randint(1, len(results) - 1)
        results[fail_idx] = PortTestResult(
            port_name=results[fail_idx].port_name,
            link_up=True,
            speed_gbps=1.0,
            throughput_mbps=round(random.uniform(700, 850), 1),
            passed=False,
            failure_reason="Throughput below threshold"
        )
        return results

    @classmethod
    def multiple_fail(cls, fail_count: int = 3) -> List[PortTestResult]:
        """Multiple ports failing."""
        results = cls.all_pass()
        fail_indices = random.sample(range(len(results)), fail_count)
        for i in fail_indices:
            if random.random() < 0.5:
                results[i] = PortTestResult(
                    port_name=results[i].port_name,
                    link_up=False,
                    speed_gbps=0,
                    throughput_mbps=0,
                    passed=False,
                    failure_reason="Link down"
                )
            else:
                results[i] = PortTestResult(
                    port_name=results[i].port_name,
                    link_up=True,
                    speed_gbps=0.1,
                    throughput_mbps=round(random.uniform(50, 200), 1),
                    passed=False,
                    failure_reason="Speed/throughput degraded"
                )
        return results
```

## Frontend Test Utilities

### React Testing Setup

```typescript
// src/test/setup.ts

import { afterEach } from 'vitest';
import { cleanup } from '@testing-library/react';
import '@testing-library/jest-dom/vitest';

// Cleanup after each test
afterEach(() => {
  cleanup();
});

// Mock localStorage
const localStorageMock = {
  store: {} as Record<string, string>,
  getItem: (key: string) => localStorageMock.store[key] || null,
  setItem: (key: string, value: string) => { localStorageMock.store[key] = value; },
  removeItem: (key: string) => { delete localStorageMock.store[key]; },
  clear: () => { localStorageMock.store = {}; }
};
Object.defineProperty(window, 'localStorage', { value: localStorageMock });

// Mock fetch for API calls
global.fetch = vi.fn();
```

### API Mock Helpers

```typescript
// src/test/mocks/api.ts

import { vi } from 'vitest';

export const mockApiResponse = <T>(data: T, delay = 0) => {
  return vi.fn().mockImplementation(() =>
    new Promise((resolve) =>
      setTimeout(() => resolve({
        ok: true,
        json: () => Promise.resolve(data)
      }), delay)
    )
  );
};

export const mockApiError = (status: number, message: string) => {
  return vi.fn().mockImplementation(() =>
    Promise.resolve({
      ok: false,
      status,
      json: () => Promise.resolve({ error: { code: `ERR_${status}`, message } })
    })
  );
};

export const mockNetworkError = () => {
  return vi.fn().mockRejectedValue(new Error('Network error'));
};

// Preset mocks
export const mocks = {
  healthyAgent: mockApiResponse({ status: 'healthy', version: '1.0.0' }),
  offlineAgent: mockNetworkError(),
  deviceScanAllOnline: mockApiResponse({
    devices: DeviceFactory.allOnline(),
    duration_ms: 2500
  }),
  productionTestPass: mockApiResponse({
    passed: true,
    port_results: TestResultFactory.allPass()
  }),
  productionTestFail: mockApiResponse({
    passed: false,
    port_results: TestResultFactory.oneFailLink()
  })
};
```

### Component Test Example

```typescript
// src/components/ProductionTest/__tests__/PortStatusTable.test.tsx

import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { PortStatusTable } from '../PortStatusTable';
import { TestResultFactory } from '@/test/factories/result';

describe('PortStatusTable', () => {
  it('renders all ports with correct status icons', () => {
    const results = TestResultFactory.allPass();
    render(<PortStatusTable results={results} />);

    // All ports should show pass icon
    const passIcons = screen.getAllByTestId(/port-status-.*-pass/);
    expect(passIcons).toHaveLength(results.length);
  });

  it('shows fail icon for failed ports', () => {
    const results = TestResultFactory.oneFailLink();
    render(<PortStatusTable results={results} />);

    const failIcons = screen.getAllByTestId(/port-status-.*-fail/);
    expect(failIcons).toHaveLength(1);
  });

  it('displays throughput values', () => {
    const results = TestResultFactory.allPass();
    render(<PortStatusTable results={results} />);

    // Check throughput is displayed
    results.forEach(result => {
      if (result.throughput_mbps > 0) {
        expect(screen.getByText(new RegExp(`${Math.round(result.throughput_mbps)}`))).toBeInTheDocument();
      }
    });
  });

  it('shows pending state for untested ports', () => {
    const results = TestResultFactory.allPass().map((r, i) =>
      i > 2 ? { ...r, status: 'pending' } : r
    );
    render(<PortStatusTable results={results} currentPort={2} />);

    const pendingIcons = screen.getAllByTestId(/port-status-.*-pending/);
    expect(pendingIcons.length).toBeGreaterThan(0);
  });
});
```

## CI/CD Configuration

### GitHub Actions Workflow

```yaml
# .github/workflows/test.yml

name: Test Suite

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  backend-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install -r requirements-dev.txt

      - name: Run unit tests
        run: pytest tests/unit --cov=src --cov-report=xml

      - name: Run integration tests (mock mode)
        env:
          MOCK_AGENT: "true"
        run: pytest tests/integration --cov=src --cov-append --cov-report=xml

      - name: Upload coverage
        uses: codecov/codecov-action@v3

  frontend-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Node
        uses: actions/setup-node@v4
        with:
          node-version: '20'

      - name: Install dependencies
        run: npm ci

      - name: Run tests
        run: npm test -- --coverage

      - name: Upload coverage
        uses: codecov/codecov-action@v3

  e2e-tests:
    runs-on: ubuntu-latest
    needs: [backend-tests, frontend-tests]
    steps:
      - uses: actions/checkout@v4

      - name: Start mock services
        run: |
          docker-compose -f docker-compose.test.yml up -d
          sleep 5

      - name: Run E2E tests
        run: npm run test:e2e

      - name: Stop services
        if: always()
        run: docker-compose -f docker-compose.test.yml down
```

## File Structure

```
packages/
├── kiosk-backend/
│   ├── tests/
│   │   ├── unit/
│   │   │   ├── test_iperf3_parser.py
│   │   │   └── test_device_scanner.py
│   │   ├── integration/
│   │   │   ├── test_api_endpoints.py
│   │   │   └── test_agent_communication.py
│   │   └── factories/
│   │       ├── device_factory.py
│   │       └── result_factory.py
│   └── mock_agent/
│       ├── __init__.py
│       ├── config.py
│       ├── app.py
│       └── iperf3_simulator.py
│
├── kiosk-ui/
│   ├── src/
│   │   └── test/
│   │       ├── setup.ts
│   │       ├── mocks/
│   │       │   └── api.ts
│   │       └── factories/
│   │           ├── device.ts
│   │           └── result.ts
│   └── vitest.config.ts
│
└── shared/
    └── test-data/
        ├── iperf3-samples/
        │   ├── tcp-success.json
        │   ├── udp-success.json
        │   └── error-connection-refused.json
        └── device-scan-samples/
            ├── all-online.json
            ├── some-offline.json
            └── with-unknown.json
```

## Acceptance Criteria

### Must Have
- [ ] Mock Agent API functional with all endpoints
- [ ] iperf3 result simulation with configurable parameters
- [ ] Device factory with preset scenarios
- [ ] Test result factory with pass/fail variants
- [ ] Unit test coverage > 80%
- [ ] CI pipeline runs all tests

### Should Have
- [ ] Integration test coverage > 60%
- [ ] Configurable failure injection
- [ ] Multiple scenario presets
- [ ] Coverage reporting in CI

### Could Have
- [ ] E2E test suite with Playwright
- [ ] Visual regression testing
- [ ] Performance benchmarks

## Estimated Effort

- Mock Agent API: 4 hours
- Test data factories: 3 hours
- Frontend test setup: 2 hours
- CI/CD configuration: 2 hours
- Documentation: 1 hour

**Total: ~12 hours**
