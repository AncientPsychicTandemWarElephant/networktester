# SOW-008: Kiosk GUI - Load Test

## Overview

**Purpose:** GUI for maximum capacity testing - blast all ports simultaneously to find aggregate throughput limits and bottlenecks.

**Location:** Kiosk Pi (10.42.0.50)

**Technology:** React + TypeScript + Tailwind CSS (in Chromium kiosk mode)

**Display:** 1920x1080 touchscreen, landscape orientation

## Requirements

### Functional Requirements

1. **Configuration Screen**
   - Traffic type selection (TCP/UDP/Bidirectional)
   - Duration selection (10s to 2hr)
   - Bandwidth target (max/fixed/percentage)
   - Parallel streams per port
   - Port selection checkboxes
   - Traffic pattern (constant/ramp/burst)
   - Preset save/load

2. **Test Execution Screen**
   - Aggregate throughput display
   - Per-port throughput bars
   - Live metrics (latency, packet loss, retransmits)
   - Progress indicator
   - Start/Stop controls

3. **Results Summary**
   - Final aggregate throughput
   - Per-port breakdown
   - Pass/fail against expected capacity
   - Bottleneck identification

### Non-Functional Requirements

| Requirement | Target | Measurement |
|-------------|--------|-------------|
| Touch Target Size | >= 60px | All interactive elements |
| Metrics Refresh | 500ms | Live throughput updates |
| Max Test Duration | 2 hours | Long-running burn-in |
| Memory Usage | < 150MB | During long tests |
| UI Responsiveness | < 100ms | Touch feedback time |
| Config Persistence | Instant | Preset save/load |

1. **Real-time Updates:** Metrics refresh every 500ms
2. **Touch-optimized:** All controls minimum 60px touch targets
3. **Long-running:** Support tests up to 2 hours

### Accessibility Requirements

| Requirement | Implementation |
|-------------|----------------|
| Keyboard Navigation | Tab through controls, Enter/Space to activate |
| Focus Indicators | Visible focus ring (3px outline) on all inputs |
| ARIA Labels | All form controls have descriptive aria-labels |
| Live Regions | Test progress announced via aria-live |
| Color Contrast | Minimum 4.5:1 ratio for all text |
| Radio/Checkbox | Clear selected state indicators |

## Screen 1: Configuration

```
┌────────────────────────────────────────────────────────────────────────────────────────────────┐
│  ◄ BACK                       LOAD TEST - CONFIGURATION                  Agent: ● CONNECTED   │
│══════════════════════════════════════════════════════════════════════════════════════════════════│
│                                                                                                │
│   ┌─────────────────────────────────────┐    ┌─────────────────────────────────────┐          │
│   │  TRAFFIC TYPE                       │    │  TEST DURATION                      │          │
│   │  ─────────────────────────────────  │    │  ─────────────────────────────────  │          │
│   │                                     │    │                                     │          │
│   │  ○ TCP (reliable, max throughput)   │    │   ┌──────┐ ┌──────┐ ┌──────┐       │          │
│   │  ● UDP (real-time, measures loss)   │    │   │ 10s  │ │ 2min │ │ 5min │       │          │
│   │  ○ Bidirectional (both at once)     │    │   └──────┘ └──────┘ └──────┘       │          │
│   │                                     │    │   ┌──────┐ ┌──────┐ ┌──────┐       │          │
│   │                                     │    │   │10min │ │ 1hr  │ │ 2hr  │       │          │
│   │                                     │    │   └──────┘ └──────┘ └──────┘       │          │
│   │                                     │    │   Custom: [____] minutes            │          │
│   └─────────────────────────────────────┘    └─────────────────────────────────────┘          │
│                                                                                                │
│   ┌─────────────────────────────────────┐    ┌─────────────────────────────────────┐          │
│   │  BANDWIDTH TARGET                   │    │  PARALLEL STREAMS                   │          │
│   │  ─────────────────────────────────  │    │  ─────────────────────────────────  │          │
│   │                                     │    │                                     │          │
│   │  ● Maximum (saturate link)          │    │   Per port:  ┌─────────────────┐   │          │
│   │  ○ Fixed rate per port:             │    │              │  ◄   4   ►      │   │          │
│   │      [500] Mbps                     │    │              └─────────────────┘   │          │
│   │  ○ Percentage of link:              │    │                                     │          │
│   │      [75] %                         │    │   (more streams = better saturation)│          │
│   │                                     │    │                                     │          │
│   └─────────────────────────────────────┘    └─────────────────────────────────────┘          │
│                                                                                                │
│   ┌─────────────────────────────────────┐    ┌─────────────────────────────────────┐          │
│   │  PORTS TO TEST                      │    │  TRAFFIC PATTERN                    │          │
│   │  ─────────────────────────────────  │    │  ─────────────────────────────────  │          │
│   │                                     │    │                                     │          │
│   │  ☑ Tether     ☑ Port 1   ☑ Port 2  │    │  ● Constant (steady rate)           │          │
│   │  ☑ Port 3     ☑ Port 4   ☐ Port 5  │    │  ○ Ramp up (0% → 100% over time)    │          │
│   │                                     │    │  ○ Burst (spike every 5s)           │          │
│   │  [Select All]  [Clear All]          │    │                                     │          │
│   │                                     │    │                                     │          │
│   └─────────────────────────────────────┘    └─────────────────────────────────────┘          │
│                                                                                                │
│   ┌────────────────────────────────────────────────────────────────────────────────────────┐   │
│   │  PRESETS:   [ Quick Test (30s TCP) ]  [ Stress Test (120s UDP) ]  [ Camera Sim (UDP) ] │   │
│   └────────────────────────────────────────────────────────────────────────────────────────┘   │
│                                                                                                │
│────────────────────────────────────────────────────────────────────────────────────────────────│
│                                                                                                │
│      ┌───────────────────────────────────────────┐        ┌─────────────────────────┐         │
│      │                                           │        │                         │         │
│      │             START LOAD TEST               │        │     SAVE AS PRESET      │         │
│      │                                           │        │                         │         │
│      └───────────────────────────────────────────┘        └─────────────────────────┘         │
│                                                                                                │
└────────────────────────────────────────────────────────────────────────────────────────────────┘
```

## Screen 2: Test Running

```
┌────────────────────────────────────────────────────────────────────────────────────────────────┐
│  ◄ BACK                            LOAD TEST                             Agent: ● CONNECTED   │
│══════════════════════════════════════════════════════════════════════════════════════════════════│
│                                                                                                │
│   ┌──────────────────────────────────────────────────────────────────────────────────────────┐ │
│   │                              AGGREGATE THROUGHPUT                                         │ │
│   │                                                                                          │ │
│   │                              ████  2.84 Gbps  ████                                       │ │
│   │                                                                                          │ │
│   │      ┌─────────────────────────────────────────────────────────────────────────────┐    │ │
│   │      │█████████████████████████████████████████████████████████████████░░░░░░░░░░░│    │ │
│   │      └─────────────────────────────────────────────────────────────────────────────┘    │ │
│   │                              71% of theoretical 4 Gbps                                   │ │
│   │                                                                                          │ │
│   └──────────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                                │
│   ┌──────────────────────────────────────────────────────────────────────────────────────────┐ │
│   │  PORT STREAMS                                                                            │ │
│   │  ┌─────────────┬────────────────────────────────────────────────┬───────────┬──────────┐│ │
│   │  │    PORT     │                  THROUGHPUT                     │   SPEED   │  STATUS  ││ │
│   │  ├─────────────┼────────────────────────────────────────────────┼───────────┼──────────┤│ │
│   │  │  Tether     │ ████████████████████████████████████░░  946 Mbps│   1 Gbps  │    ●     ││ │
│   │  │  Port 1     │ ████████████████████████████████████░░  941 Mbps│   1 Gbps  │    ●     ││ │
│   │  │  Port 2     │ ████████████████████████████████████░░  938 Mbps│   1 Gbps  │    ●     ││ │
│   │  │  Port 3     │ ██████████████████████████░░░░░░░░░░░░  687 Mbps│   1 Gbps  │    ◐     ││ │
│   │  │  Port 4     │ ███████████████░░░░░░░░░░░░░░░░░░░░░░░  412 Mbps│   1 Gbps  │    ◐     ││ │
│   │  └─────────────┴────────────────────────────────────────────────┴───────────┴──────────┘│ │
│   └──────────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                                │
│   ┌───────────────────────────────────────┐    ┌───────────────────────────────────────────┐  │
│   │  TEST PROGRESS                        │    │  METRICS                                  │  │
│   │  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │    │  ─────────────────────────────────────    │  │
│   │  Elapsed: 18s / 2min                  │    │  Avg Latency:   1.8 ms                    │  │
│   │  ████████████████████░░░░░░░░░░  15%  │    │  Packet Loss:   0.02%                     │  │
│   │                                       │    │  Retransmits:   142                       │  │
│   │  Config: UDP / Max / 4 streams        │    │  Jitter:        0.12 ms                   │  │
│   └───────────────────────────────────────┘    └───────────────────────────────────────────┘  │
│                                                                                                │
│────────────────────────────────────────────────────────────────────────────────────────────────│
│                                                                                                │
│      ┌─────────────────────────┐                      ┌─────────────────────────┐             │
│      │                         │                      │                         │             │
│      │      STOP TEST          │                      │      CONFIGURE          │             │
│      │                         │                      │       (disabled)        │             │
│      └─────────────────────────┘                      └─────────────────────────┘             │
│                                                                                                │
└────────────────────────────────────────────────────────────────────────────────────────────────┘
```

## Configuration Parameters

### Traffic Type
| Option | Description | iperf3 Flag |
|--------|-------------|-------------|
| TCP | Reliable, measures max throughput | (default) |
| UDP | Real-time simulation, measures loss/jitter | `-u` |
| Bidirectional | Both directions simultaneously | `--bidir` |

### Test Duration
| Option | Seconds | Use Case |
|--------|---------|----------|
| 10s | 10 | Quick sanity check |
| 2min | 120 | Standard test |
| 5min | 300 | Thorough test |
| 10min | 600 | Extended stress |
| 1hr | 3600 | Burn-in / thermal soak |
| 2hr | 7200 | Full production burn-in |
| Custom | User-defined | Specific requirements |

### Bandwidth Target
| Option | Description | iperf3 Flag |
|--------|-------------|-------------|
| Maximum | Saturate link | (default) |
| Fixed rate | e.g., 500 Mbps per port | `-b 500M` |
| Percentage | e.g., 75% of 1Gbps | `-b 750M` |

### Parallel Streams
| Value | Description | iperf3 Flag |
|-------|-------------|-------------|
| 1 | Single stream | (default) |
| 2-8 | Multiple streams | `-P 4` |

More streams can better saturate high-bandwidth links by overcoming single-flow TCP limitations.

### Traffic Pattern
| Pattern | Description | Implementation |
|---------|-------------|----------------|
| Constant | Steady rate throughout | Standard iperf3 |
| Ramp up | 0% → 100% over duration | Staged tests with increasing `-b` |
| Burst | Spike every 5s | Custom scripting with pauses |

## Data Model

### LoadTestConfig
```typescript
interface LoadTestConfig {
  trafficType: 'tcp' | 'udp' | 'bidirectional';
  durationSeconds: number;
  bandwidthTarget: {
    mode: 'maximum' | 'fixed' | 'percentage';
    value?: number;  // Mbps or percentage
  };
  parallelStreams: number;
  portsToTest: string[];
  trafficPattern: 'constant' | 'ramp' | 'burst';
}
```

### LoadTestResult
```typescript
interface LoadTestResult {
  config: LoadTestConfig;
  startTime: string;
  endTime: string;
  aggregate: {
    throughputMbps: number;
    theoreticalMaxMbps: number;
    efficiencyPercent: number;
  };
  ports: PortResult[];
  metrics: {
    avgLatencyMs: number;
    packetLossPercent: number;
    retransmits: number;
    jitterMs: number;
  };
  passed: boolean;
}

interface PortResult {
  port: string;
  throughputMbps: number;
  linkSpeedGbps: number;
  status: 'healthy' | 'degraded' | 'failed';
}
```

### Preset
```typescript
interface LoadTestPreset {
  id: string;
  name: string;
  config: LoadTestConfig;
  isBuiltIn: boolean;
}
```

## Built-in Presets

| Preset | Config |
|--------|--------|
| Quick Test | TCP, 10s, Max bandwidth, 1 stream, All ports, Constant |
| Standard Test | TCP, 2min, Max bandwidth, 4 streams, All ports, Constant |
| Stress Test | UDP, 5min, Max bandwidth, 8 streams, All ports, Constant |
| Burn-in | TCP, 1hr, Max bandwidth, 4 streams, All ports, Constant |
| Camera Simulation | UDP, 5min, 100Mbps per port, 1 stream, All ports, Constant |
| Ramp Test | TCP, 5min, Max bandwidth, 4 streams, All ports, Ramp |

## Visualization Specifications

### Chart Library

**Recommended:** Recharts (React wrapper for D3)

**Rationale:**
- React-native components (no manual DOM manipulation)
- Built-in responsive containers
- Touch-friendly tooltips
- Good performance for moderate data volumes
- TypeScript support

**Alternatives Considered:**
- Chart.js: Canvas-based, better for very high data rates but less React-friendly
- D3 direct: Maximum control but more complex, manual cleanup needed
- Victory: Good but heavier bundle size

### Render Budget

| Metric | Target | Action if Exceeded |
|--------|--------|-------------------|
| Frame Rate | >= 30 FPS | Reduce update frequency |
| Chart Render | < 16ms | Downsample data points |
| DOM Updates | < 10ms | Batch updates |
| Memory Delta | < 1MB/min | Trigger cleanup |

### Chart Components

#### AggregateThroughputChart
```typescript
interface AggregateThroughputChartProps {
  data: ThroughputDataPoint[];  // Max 120 points (2 min at 1/sec)
  theoreticalMax: number;
  height?: number;  // Default 200px
}

interface ThroughputDataPoint {
  timestamp: number;
  throughputMbps: number;
}
```

#### PerPortBarChart
```typescript
interface PerPortBarChartProps {
  ports: PortThroughput[];
  maxThroughput: number;  // For scale normalization
}

interface PortThroughput {
  name: string;
  current: number;
  max: number;
  status: 'healthy' | 'degraded' | 'failed';
}
```

### Data Point Management

For long-running tests (up to 2 hours), implement data point downsampling:

```typescript
const MAX_DATA_POINTS = 600;  // 10 minutes at 1/sec, or 2 hours at 12/sec

function downsampleData(data: ThroughputDataPoint[]): ThroughputDataPoint[] {
  if (data.length <= MAX_DATA_POINTS) return data;

  const factor = Math.ceil(data.length / MAX_DATA_POINTS);
  const downsampled: ThroughputDataPoint[] = [];

  for (let i = 0; i < data.length; i += factor) {
    const slice = data.slice(i, i + factor);
    const avgThroughput = slice.reduce((sum, d) => sum + d.throughputMbps, 0) / slice.length;
    downsampled.push({
      timestamp: slice[Math.floor(slice.length / 2)].timestamp,
      throughputMbps: avgThroughput
    });
  }

  return downsampled;
}
```

### Memory Management

```typescript
// hooks/useChartMemory.ts

const CLEANUP_INTERVAL_MS = 60000;  // Every minute
const MAX_MEMORY_MB = 150;

function useChartMemory(data: ThroughputDataPoint[], setData: React.Dispatch<SetStateAction<ThroughputDataPoint[]>>) {
  useEffect(() => {
    const interval = setInterval(() => {
      // Check memory usage (if available)
      if (performance.memory) {
        const usedMB = performance.memory.usedJSHeapSize / (1024 * 1024);
        if (usedMB > MAX_MEMORY_MB * 0.8) {
          console.warn('Memory usage high, downsampling chart data');
          setData(prev => downsampleData(prev));
        }
      }

      // Always downsample if too many points
      if (data.length > MAX_DATA_POINTS) {
        setData(prev => downsampleData(prev));
      }
    }, CLEANUP_INTERVAL_MS);

    return () => clearInterval(interval);
  }, [data.length, setData]);
}
```

### Animation Guidelines

```css
/* Reduce animations for performance */
@media (prefers-reduced-motion: reduce) {
  .chart-animation {
    transition: none;
  }
}

/* Bar chart transitions */
.throughput-bar {
  transition: width 300ms ease-out;
}

/* Disable animations during heavy load */
.high-load .throughput-bar {
  transition: none;
}
```

### Touch Interactions

```typescript
// Chart touch handlers
const chartConfig = {
  // Larger hit areas for touch
  activeDot: { r: 12 },  // 24px diameter

  // Tooltip follows touch
  tooltip: {
    trigger: 'click',  // Not hover for touch
    wrapperStyle: {
      pointerEvents: 'auto'
    }
  },

  // Disable zoom/pan gestures (conflicts with scroll)
  zoom: false,
  pan: false
};
```

## API Integration

### Start Load Test
```typescript
// POST /api/load-test/start
const response = await fetch('/api/load-test/start', {
  method: 'POST',
  body: JSON.stringify(config)
});
const { sessionId } = await response.json();
```

### Get Live Metrics
```typescript
// GET /api/load-test/{sessionId}/metrics (poll every 500ms)
// or WebSocket for real-time updates
const metrics = await fetch(`/api/load-test/${sessionId}/metrics`);
```

### Stop Test
```typescript
// POST /api/load-test/{sessionId}/stop
const results = await fetch(`/api/load-test/${sessionId}/stop`, {
  method: 'POST'
});
```

## Component Structure

```
packages/kiosk-ui/
└── src/
    ├── pages/
    │   └── LoadTest/
    │       ├── index.tsx              # Main page router
    │       ├── ConfigScreen.tsx       # Configuration UI
    │       ├── RunningScreen.tsx      # Live test display
    │       └── ResultsScreen.tsx      # Final results
    ├── components/
    │   ├── LoadTest/
    │   │   ├── TrafficTypeSelector.tsx
    │   │   ├── DurationSelector.tsx
    │   │   ├── BandwidthTargetSelector.tsx
    │   │   ├── StreamsSelector.tsx
    │   │   ├── PortCheckboxes.tsx
    │   │   ├── PatternSelector.tsx
    │   │   ├── PresetBar.tsx
    │   │   ├── AggregateThroughput.tsx
    │   │   ├── PortThroughputTable.tsx
    │   │   └── MetricsPanel.tsx
    │   └── common/
    │       ├── ProgressBar.tsx
    │       └── RadioGroup.tsx
    ├── hooks/
    │   ├── useLoadTest.ts             # Test state management
    │   └── usePresets.ts              # Preset CRUD
    └── api/
        └── loadTest.ts                # API client
```

## Screen States

### Config Screen States
- **Idle**: All controls enabled, ready to configure
- **Loading preset**: Preset being applied
- **Validating**: Checking configuration before start

### Running Screen States
- **Starting**: Initializing test, waiting for first metrics
- **Running**: Test in progress, live updates
- **Stopping**: User requested stop, waiting for cleanup
- **Completed**: Test finished, showing final results

## Acceptance Criteria

### Must Have
- [ ] Configuration screen with all parameters
- [ ] Traffic type selection (TCP/UDP/Bidirectional)
- [ ] Duration selection (10s to 2hr + custom)
- [ ] Bandwidth target options
- [ ] Port selection checkboxes
- [ ] Start/Stop test controls
- [ ] Live aggregate throughput display
- [ ] Per-port throughput bars
- [ ] Progress indicator with elapsed/total time

### Should Have
- [ ] Parallel streams selector
- [ ] Traffic pattern options
- [ ] Built-in presets
- [ ] Save custom presets
- [ ] Live metrics (latency, loss, jitter)
- [ ] Bottleneck highlighting (degraded ports)

### Could Have
- [ ] WebSocket for real-time updates
- [ ] Historical comparison
- [ ] Export results
- [ ] Throughput graph over time

## Test Plan

1. **Unit Tests**
   - Test config validation
   - Test preset loading/saving
   - Test state transitions

2. **Integration Tests**
   - Test API calls with mock backend
   - Test live metric updates
   - Test long-running test handling

3. **Manual Tests**
   - Run all duration options
   - Verify touch responsiveness
   - Test on actual hardware with real load

## Estimated Effort

- Configuration screen: 3 hours
- Running screen: 2 hours
- Results display: 1 hour
- API integration: 2 hours
- Presets system: 1 hour
- State management: 1 hour
- Testing: 2 hours

**Total: ~12 hours**
