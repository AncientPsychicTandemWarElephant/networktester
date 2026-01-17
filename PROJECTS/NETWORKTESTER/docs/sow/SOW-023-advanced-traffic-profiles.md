# SOW-023: Advanced Traffic Profiles and Bidirectional Analysis

## Overview

**Purpose:** Extend the Load Test system with advanced traffic profile types (Video, Lidar, RS485), bidirectional analysis comparing kiosk-sent vs agent-received data, and diagnostic verdicts.

**Location:** Kiosk Pi (10.42.0.50) + Agent Pi (10.42.0.1)

**Technology:** React + TypeScript + Tailwind CSS (Kiosk), Python (Agent)

**Related SOWs:**
- SOW-018: Load Test (provides traffic engine foundation)
- SOW-020: Shared Results Page (displays analysis results)

## Architecture

### Data Flow

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           KIOSK PI (10.42.0.50)                         │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │                    TRAFFIC GENERATOR                             │    │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐            │    │
│  │  │  Video   │ │  Lidar   │ │  RS485   │ │ Bulk TCP │            │    │
│  │  │ Simulator│ │ Simulator│ │ Simulator│ │ (iperf3) │            │    │
│  │  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘            │    │
│  │       └────────────┴────────────┴────────────┘                   │    │
│  │                           │                                      │    │
│  │              ┌────────────▼────────────┐                         │    │
│  │              │   CLIENT-SIDE METRICS   │                         │    │
│  │              │ • Bytes sent            │                         │    │
│  │              │ • Packets sent          │                         │    │
│  │              │ • TCP retransmits       │                         │    │
│  │              │ • Send timestamps       │                         │    │
│  │              └─────────────────────────┘                         │    │
│  └─────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ TETHER (Network Under Test)
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                           AGENT PI (10.42.0.1)                          │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │                    TRAFFIC RECEIVER                              │    │
│  │              ┌─────────────────────────┐                         │    │
│  │              │   AGENT-SIDE METRICS    │                         │    │
│  │              │ • Bytes received        │◄──── Stored locally     │    │
│  │              │ • Packets received      │      during test        │    │
│  │              │ • Out-of-order count    │                         │    │
│  │              │ • Receive timestamps    │                         │    │
│  │              │ • CPU/Memory usage      │                         │    │
│  │              └─────────────────────────┘                         │    │
│  └─────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ POST-TEST: Pull metrics blob
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                        BIDIRECTIONAL ANALYSIS                           │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │  Client Sent: 1,000,000 packets    Agent Received: 998,500      │    │
│  │  Client Bytes: 1.2 GB              Agent Bytes: 1.198 GB        │    │
│  │                                                                  │    │
│  │  ANALYSIS:                                                       │    │
│  │  • Packet Loss: 0.15% (1,500 packets)                           │    │
│  │  • Loss Location: Network (not agent bottleneck)                │    │
│  │  • Jitter: 2.3ms avg (within video tolerance)                   │    │
│  │  • Verdict: PASS - Minor packet loss, acceptable for 1080p      │    │
│  └─────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────┘
```

### Communication Paradox Solution

During sustained test traffic, we cannot reliably poll the agent. Solution:

1. **Agent buffers locally** - Stores timestamped metrics during test
2. **TCP retransmits as canary** - Visible client-side during test (early warning)
3. **Post-test pull** - Retrieve complete metrics blob when test ends
4. **Burst-pause mode** - Optional: brief pauses to check agent (for long tests)

## Traffic Types

### 1. Video Traffic Simulation

Simulates IP camera / video streaming traffic patterns.

| Profile | Resolution | Bitrate | Packet Size | Packet Rate |
|---------|------------|---------|-------------|-------------|
| 4K30 | 3840×2160 | 25 Mbps | 1316 bytes | ~2,400 pps |
| 4K60 | 3840×2160 | 40 Mbps | 1316 bytes | ~3,800 pps |
| 1080p30 | 1920×1080 | 8 Mbps | 1316 bytes | ~760 pps |
| 1080p60 | 1920×1080 | 15 Mbps | 1316 bytes | ~1,400 pps |
| 720p30 | 1280×720 | 4 Mbps | 1316 bytes | ~380 pps |

**Video-Specific Metrics:**

| Metric | Description | Threshold |
|--------|-------------|-----------|
| Jitter | Variation in packet arrival time | <5ms for smooth playback |
| Packet Loss | % of packets not received | <0.1% for artifact-free |
| Burst Loss | Consecutive packet loss events | <3 packets (1 frame) |
| Out-of-Order | Packets arriving wrong sequence | <0.01% |
| Frame Loss Est. | Estimated frames affected | Calculated from packet loss |

**Frame Loss Calculation:**
```
packets_per_frame = bitrate / (framerate * packet_size * 8)
frames_affected = ceil(lost_packets / packets_per_frame)
frame_loss_percent = frames_affected / (duration * framerate) * 100
```

### 2. Lidar Traffic Simulation

Simulates industrial Lidar sensor data streams.

| Profile | Sensor Type | Data Rate | Rotation | Packet Size |
|---------|-------------|-----------|----------|-------------|
| Velodyne VLP-16 | 16-beam | 10 Mbps | 20 Hz | 1248 bytes |
| Velodyne VLP-32 | 32-beam | 20 Mbps | 20 Hz | 1248 bytes |
| Ouster OS1-64 | 64-beam | 50 Mbps | 20 Hz | 1456 bytes |
| Custom | Configurable | Variable | Variable | Variable |

**Lidar-Specific Metrics:**

| Metric | Description | Threshold |
|--------|-------------|-----------|
| Packet Loss | Missing scan data | <0.5% for usable point cloud |
| Scan Line Loss | Complete rotation segments lost | 0 (any = gap in coverage) |
| Out-of-Order | Packets arriving wrong sequence | <0.1% |
| Burst Duration | Time when no data received | <2ms |

**Traffic Pattern:**
- Burst of packets per rotation (50ms @ 20Hz)
- Brief gap between rotations
- Consistent packet sizing

### 3. RS485/Serial Traffic Simulation

Simulates Modbus RTU, industrial control commands via Ethernet-to-Serial converters (e.g., FEMTO).

| Profile | Baud Rate | Typical Use | Latency Target |
|---------|-----------|-------------|----------------|
| Modbus Slow | 9600 bps | Legacy PLCs | <50ms RTT |
| Modbus Standard | 19200 bps | Standard control | <25ms RTT |
| Modbus Fast | 115200 bps | Modern control | <10ms RTT |
| Custom | Configurable | Variable | Variable |

**RS485-Specific Metrics:**

| Metric | Description | Threshold |
|--------|-------------|-----------|
| RTT Latency | Round-trip time for command/response | Profile-dependent |
| Latency Jitter | Variation in RTT | <20% of target |
| Command Success | % of commands acknowledged | 100% (TCP guarantees) |
| Response Time | Time from command to response | <target RTT |

**Traffic Pattern:**
- Small packets (10-100 bytes)
- Request/response pairs
- Low bandwidth, latency-critical
- TCP protocol (commands must arrive)

### 4. Bulk TCP (Existing)

Standard throughput testing using iperf3.

| Metric | Description | Threshold |
|--------|-------------|-----------|
| Throughput | Sustained transfer rate | User-defined (e.g., 900 Mbps) |
| Retransmits | TCP retransmission count | <0.1% of segments |
| RTT | Round-trip time | Network dependent |

## Preset Definitions

Each preset in the traffic type dropdown maps to these exact configurations:

### Video Presets

| Preset | Protocol | Bandwidth | Packet Size | Pattern | Metrics |
|--------|----------|-----------|-------------|---------|---------|
| Video - 4K @ 30fps | UDP | 25 Mbps | 1316 bytes | Continuous | Jitter, Loss, Burst, Frame |
| Video - 4K @ 60fps | UDP | 40 Mbps | 1316 bytes | Continuous | Jitter, Loss, Burst, Frame |
| Video - 1080p @ 30fps | UDP | 8 Mbps | 1316 bytes | Continuous | Jitter, Loss, Burst, Frame |
| Video - 1080p @ 60fps | UDP | 15 Mbps | 1316 bytes | Continuous | Jitter, Loss, Burst, Frame |
| Video - 720p @ 30fps | UDP | 4 Mbps | 1316 bytes | Continuous | Jitter, Loss, Burst, Frame |

### Lidar Presets

| Preset | Protocol | Bandwidth | Packet Size | Pattern | Metrics |
|--------|----------|-----------|-------------|---------|---------|
| Lidar - Velodyne VLP-16 | UDP | 10 Mbps | 1248 bytes | Rotation 20Hz | Loss, OoO, Scan Line |
| Lidar - Velodyne VLP-32 | UDP | 20 Mbps | 1248 bytes | Rotation 20Hz | Loss, OoO, Scan Line |
| Lidar - Ouster OS1-64 | UDP | 50 Mbps | 1456 bytes | Rotation 20Hz | Loss, OoO, Scan Line |

### RS485 Presets

| Preset | Protocol | Bandwidth | Packet Size | Pattern | Metrics |
|--------|----------|-----------|-------------|---------|---------|
| RS485 - Slow (9600) | TCP | 9.6 Kbps | 10-100 bytes | Request/Response | RTT, Jitter |
| RS485 - Standard (19200) | TCP | 19.2 Kbps | 10-100 bytes | Request/Response | RTT, Jitter |
| RS485 - Fast (115200) | TCP | 115.2 Kbps | 10-100 bytes | Request/Response | RTT, Jitter |

### Bulk TCP

| Preset | Protocol | Bandwidth | Packet Size | Pattern | Metrics |
|--------|----------|-----------|-------------|---------|---------|
| Bulk TCP | TCP | MAX | MTU | Continuous | Throughput, Retransmits |

## Profile Editor

### Profile Data Structure

```typescript
interface TrafficProfile {
  id: string;
  name: string;
  description?: string;
  createdAt: string;
  modifiedAt: string;

  settings: ProfileSettings;
  channels: ChannelConfig[];
  timeline: TimelineEvent[];
}

interface ProfileSettings {
  // Test execution
  testMode: 'sequential' | 'parallel';
  duration: number;                    // seconds (0 = until complete)

  // Pass/fail thresholds
  thresholds: {
    bulkTcp: {
      minThroughputMbps: number;       // e.g., 900
      maxRetransmitPercent: number;    // e.g., 0.1
    };
    video: {
      maxJitterMs: number;             // e.g., 5
      maxPacketLossPercent: number;    // e.g., 0.1
      maxBurstLossPackets: number;     // e.g., 3
    };
    lidar: {
      maxPacketLossPercent: number;    // e.g., 0.5
      maxOutOfOrderPercent: number;    // e.g., 0.1
    };
    rs485: {
      maxRttMs: number;                // e.g., 10
      maxJitterPercent: number;        // e.g., 20
    };
  };

  // Agent data collection
  agentCollection: {
    enabled: boolean;
    collectInterval: number;           // ms (during burst-pause mode)
    metrics: ('bytes' | 'packets' | 'timestamps' | 'cpu' | 'memory')[];
  };
}

// All traffic types available in dropdown - presets are first-class options
type TrafficType =
  // Basic
  | 'off'
  | 'bulk-tcp'
  // Video presets
  | 'video-4k30'
  | 'video-4k60'
  | 'video-1080p30'
  | 'video-1080p60'
  | 'video-720p30'
  // Lidar presets
  | 'lidar-vlp16'
  | 'lidar-vlp32'
  | 'lidar-os1-64'
  // RS485 presets
  | 'rs485-slow'
  | 'rs485-standard'
  | 'rs485-fast'
  // Full control
  | 'custom';

interface ChannelConfig {
  channel: 'CH 1' | 'CH 2' | 'CH 3' | 'CH 4' | 'CH 5';
  trafficType: TrafficType;

  // Only used when trafficType === 'bulk-tcp'
  bulkTcpConfig?: {
    threshold: number;                 // Pass/fail threshold in Mbps
  };

  // Only used when trafficType === 'custom'
  customConfig?: {
    protocol: 'tcp' | 'udp';
    bandwidthMbps: number;
    packetSize: number;                // bytes
    pattern: 'continuous' | 'burst-pause' | 'rotation';
    burstOnMs?: number;                // for burst-pause
    burstOffMs?: number;               // for burst-pause
    rotationHz?: number;               // for rotation pattern
    metrics: ('jitter' | 'loss' | 'out-of-order' | 'rtt')[];
  };
}

interface TimelineEvent {
  id: string;
  time: number;                        // seconds from start
  action: 'start' | 'stop' | 'modify';
  channels: string[];                  // which channels affected
  config?: Partial<ChannelConfig>;     // for 'modify' action
}
```

### Profile Editor UI

```
┌──────────────────────────────────────────────────────────────────────────┐
│ ◄ BACK              EDIT PROFILE: Industrial Test             [ SAVE ]   │
├──────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  ┌────────────────┐ ┌────────────────┐ ┌────────────────┐               │
│  │   SETTINGS     │ │    CHANNELS    │ │   TIMELINE     │               │
│  │   (selected)   │ │                │ │                │               │
│  └────────────────┘ └────────────────┘ └────────────────┘               │
│                                                                          │
│  ═══════════════════════════════════════════════════════════════════    │
│                                                                          │
│  TEST EXECUTION                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │ Test Mode:     ◉ Sequential (one channel at a time)             │    │
│  │                ○ Parallel (all channels simultaneously)          │    │
│  │                                                                  │    │
│  │ Duration:      [ 60 ] seconds   □ Run until complete             │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                                                                          │
│  PASS/FAIL THRESHOLDS                                                    │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │ Bulk TCP                                                         │    │
│  │   Min Throughput:  [ 900 ] Mbps    Max Retransmit: [ 0.1 ] %    │    │
│  │                                                                  │    │
│  │ Video                                                            │    │
│  │   Max Jitter: [ 5 ] ms    Max Loss: [ 0.1 ] %   Burst: [ 3 ] pkt│    │
│  │                                                                  │    │
│  │ Lidar                                                            │    │
│  │   Max Packet Loss: [ 0.5 ] %    Max Out-of-Order: [ 0.1 ] %     │    │
│  │                                                                  │    │
│  │ RS485                                                            │    │
│  │   Max RTT: [ 10 ] ms    Max Jitter: [ 20 ] %                    │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                                                                          │
│  AGENT DATA COLLECTION                                                   │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │ ☑ Enable agent-side metrics collection                          │    │
│  │                                                                  │    │
│  │ Collect: ☑ Bytes  ☑ Packets  ☑ Timestamps  □ CPU  □ Memory     │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                                                                          │
├──────────────────────────────────────────────────────────────────────────┤
│                                              [ CANCEL ]    [ APPLY ]     │
└──────────────────────────────────────────────────────────────────────────┘
```

### Channels Tab

#### Traffic Type Dropdown

All presets are first-class options in the dropdown. Selecting a preset shows a read-only summary. Only "Custom" shows editable fields.

```
▼ Traffic Type:
├── OFF
├── Bulk TCP
├── ─────────────────────
├── Video - 4K @ 30fps
├── Video - 4K @ 60fps
├── Video - 1080p @ 30fps
├── Video - 1080p @ 60fps
├── Video - 720p @ 30fps
├── ─────────────────────
├── Lidar - Velodyne VLP-16
├── Lidar - Velodyne VLP-32
├── Lidar - Ouster OS1-64
├── ─────────────────────
├── RS485 - Slow (9600 baud)
├── RS485 - Standard (19200 baud)
├── RS485 - Fast (115200 baud)
├── ─────────────────────
└── Custom...
```

#### Preset Selected (Read-Only Summary)

When a preset is selected, the channel card shows a compact read-only summary:

```
┌──────────────────────────────────────────────────────────────────────────┐
│  ┌────────────────┐ ┌────────────────┐ ┌────────────────┐               │
│  │   SETTINGS     │ │    CHANNELS    │ │   TIMELINE     │               │
│  │                │ │   (selected)   │ │                │               │
│  └────────────────┘ └────────────────┘ └────────────────┘               │
│                                                                          │
│  ═══════════════════════════════════════════════════════════════════    │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │ CHANNEL 1                              [▼ Lidar - Velodyne VLP-16]│   │
│  │ ┌──────────────────────────────────────────────────────────────┐ │   │
│  │ │ UDP  •  10 Mbps  •  1248 byte packets  •  20Hz rotation      │ │   │
│  │ │ Metrics: Packet Loss, Out-of-Order, Scan Line Integrity      │ │   │
│  │ └──────────────────────────────────────────────────────────────┘ │   │
│  └──────────────────────────────────────────────────────────────────┘   │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │ CHANNEL 2                          [▼ RS485 - Fast (115200 baud)]│   │
│  │ ┌──────────────────────────────────────────────────────────────┐ │   │
│  │ │ TCP  •  115.2 Kbps  •  Small packets  •  Request/Response    │ │   │
│  │ │ Metrics: RTT Latency, Jitter, Command Success                │ │   │
│  │ └──────────────────────────────────────────────────────────────┘ │   │
│  └──────────────────────────────────────────────────────────────────┘   │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │ CHANNEL 3                              [▼ Video - 1080p @ 30fps ]│   │
│  │ ┌──────────────────────────────────────────────────────────────┐ │   │
│  │ │ UDP  •  8 Mbps  •  1316 byte packets  •  Continuous          │ │   │
│  │ │ Metrics: Jitter, Packet Loss, Burst Loss, Frame Loss         │ │   │
│  │ └──────────────────────────────────────────────────────────────┘ │   │
│  └──────────────────────────────────────────────────────────────────┘   │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │ CHANNEL 4                                              [▼ Bulk TCP]│   │
│  │ ┌──────────────────────────────────────────────────────────────┐ │   │
│  │ │ TCP MAX throughput test                                      │ │   │
│  │ │ Pass threshold: [ 900 ] Mbps                                 │ │   │
│  │ └──────────────────────────────────────────────────────────────┘ │   │
│  └──────────────────────────────────────────────────────────────────┘   │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │ CHANNEL 5                                                  [▼ OFF]│   │
│  └──────────────────────────────────────────────────────────────────┘   │
│                                                                          │
└──────────────────────────────────────────────────────────────────────────┘
```

#### Custom Selected (Editable Fields)

Only when "Custom" is selected does the channel card expand to show editable configuration:

```
┌──────────────────────────────────────────────────────────────────────────┐
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │ CHANNEL 3                                            [▼ Custom...]│   │
│  │ ┌──────────────────────────────────────────────────────────────┐ │   │
│  │ │ Protocol          Bandwidth           Packet Size            │ │   │
│  │ │ ◉ UDP  ○ TCP      [ 50   ] Mbps       [ 1400 ] bytes         │ │   │
│  │ │                                                              │ │   │
│  │ │ Traffic Pattern                                              │ │   │
│  │ │ ○ Continuous                                                 │ │   │
│  │ │ ◉ Burst-Pause     On: [ 40 ] ms     Off: [ 10 ] ms          │ │   │
│  │ │ ○ Rotation        Rate: [    ] Hz                            │ │   │
│  │ │                                                              │ │   │
│  │ │ Metrics to track:                                            │ │   │
│  │ │ ☑ Jitter   ☑ Packet Loss   ☑ Out-of-Order   ☑ RTT           │ │   │
│  │ └──────────────────────────────────────────────────────────────┘ │   │
│  └──────────────────────────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────────────────────────┘
```

### Timeline Tab

(Uses existing timeline editor design from SOW-018)

```
┌──────────────────────────────────────────────────────────────────────────┐
│  ┌────────────────┐ ┌────────────────┐ ┌────────────────┐               │
│  │   SETTINGS     │ │    CHANNELS    │ │   TIMELINE     │               │
│  │                │ │                │ │   (selected)   │               │
│  └────────────────┘ └────────────────┘ └────────────────┘               │
│                                                                          │
│  ═══════════════════════════════════════════════════════════════════    │
│                                                                          │
│  TIMELINE EVENTS                                            [ + ADD ]    │
│  ┌────────┬──────────┬────────────────────────────────────┬──────────┐  │
│  │ TIME   │ ACTION   │ CHANNELS                           │          │  │
│  ├────────┼──────────┼────────────────────────────────────┼──────────┤  │
│  │ 0:00   │ START    │ CH1 (Lidar), CH2 (RS485), CH3 (Vid)│ [ EDIT ] │  │
│  │ 0:30   │ MODIFY   │ CH3: Increase to 4K                │ [ EDIT ] │  │
│  │ 1:00   │ STOP     │ CH1 (Lidar)                        │ [ EDIT ] │  │
│  │ 1:30   │ STOP     │ ALL                                │ [ EDIT ] │  │
│  └────────┴──────────┴────────────────────────────────────┴──────────┘  │
│                                                                          │
│  VISUAL TIMELINE                                                         │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │     0:00      0:30      1:00      1:30                           │   │
│  │       │         │         │         │                            │   │
│  │ CH1   ████████████████████│                     Lidar            │   │
│  │ CH2   ██████████████████████████████████        RS485            │   │
│  │ CH3   ██████████│█████████████████████████      Video (→4K)      │   │
│  │ CH4                                                              │   │
│  │ CH5                                                              │   │
│  └──────────────────────────────────────────────────────────────────┘   │
│                                                                          │
└──────────────────────────────────────────────────────────────────────────┘
```

## Bidirectional Analysis

### Results Enhancement

When agent collection is enabled, results include bidirectional comparison:

```
┌──────────────────────────────────────────────────────────────────────────┐
│ BIDIRECTIONAL ANALYSIS                                                   │
├──────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │                     KIOSK (SENT)        AGENT (RECEIVED)        │    │
│  │  ─────────────────────────────────────────────────────────────  │    │
│  │  CH1 Lidar       6,000,000 pkts        5,991,000 pkts          │    │
│  │                  750 MB                 748.9 MB                │    │
│  │                                                                 │    │
│  │  CH2 RS485       600 commands          600 commands            │    │
│  │                  42 KB                  42 KB                   │    │
│  │                                                                 │    │
│  │  CH3 Video       1,368,000 pkts        1,366,800 pkts          │    │
│  │                  1.8 GB                 1.798 GB                │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                                                                          │
│  ANALYSIS SUMMARY                                                        │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │                                                                  │    │
│  │  CH1 Lidar:   0.15% packet loss                      ● PASS     │    │
│  │               Lost in network (agent CPU OK)                    │    │
│  │                                                                  │    │
│  │  CH2 RS485:   0% loss, 8.2ms avg RTT                 ● PASS     │    │
│  │               All commands acknowledged                         │    │
│  │                                                                  │    │
│  │  CH3 Video:   0.09% loss, 3.1ms jitter               ● PASS     │    │
│  │               ~12 frames affected (0.013%)                      │    │
│  │               Suitable for 1080p30 streaming                    │    │
│  │                                                                  │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                                                                          │
└──────────────────────────────────────────────────────────────────────────┘
```

### Diagnostic Verdicts

The system automatically generates diagnostic verdicts based on analysis:

| Condition | Verdict | Recommendation |
|-----------|---------|----------------|
| Agent received < sent, agent CPU high | Agent bottleneck | Check agent resources |
| Agent received < sent, agent CPU OK | Network issue | Check cable/switch |
| High jitter, low loss | Buffer/queue issue | Check QoS settings |
| Burst loss patterns | Congestion | Check bandwidth allocation |
| RS485 high RTT | Converter latency | Check FEMTO settings |
| Video frame loss > 1% | Not suitable | Lower resolution or fix network |

## Component Structure

### New Components

```
packages/kiosk-ui/src/
├── components/
│   └── ProfileEditor/
│       ├── index.ts
│       ├── ProfileEditor.tsx          # Main editor container
│       ├── SettingsTab.tsx            # Test settings tab
│       ├── ChannelsTab.tsx            # Channel configuration tab
│       ├── TimelineTab.tsx            # Timeline events tab
│       ├── ChannelCard.tsx            # Individual channel config
│       ├── ThresholdInputs.tsx        # Threshold configuration
│       └── AgentCollectionConfig.tsx  # Agent settings
│   └── Results/
│       ├── BidirectionalAnalysis.tsx  # Sent vs received comparison
│       ├── DiagnosticVerdicts.tsx     # Automated analysis
│       ├── VideoMetrics.tsx           # Video-specific results
│       ├── LidarMetrics.tsx           # Lidar-specific results
│       └── Rs485Metrics.tsx           # RS485-specific results
├── hooks/
│   ├── useVideoSimulator.ts           # Video traffic generation
│   ├── useLidarSimulator.ts           # Lidar traffic generation
│   ├── useRs485Simulator.ts           # RS485 traffic generation
│   └── useAgentMetrics.ts             # Agent data collection
├── services/
│   └── ProfileService.ts              # Profile CRUD operations
└── types/
    └── profiles.ts                    # Profile type definitions
```

### Test IDs

| Element | Test ID |
|---------|---------|
| Profile editor | `profile-editor` |
| Settings tab | `settings-tab` |
| Channels tab | `channels-tab` |
| Timeline tab | `timeline-tab` |
| Test mode toggle | `test-mode-toggle` |
| Duration input | `duration-input` |
| Threshold inputs | `threshold-{type}-{metric}` |
| Agent collection toggle | `agent-collection-toggle` |
| Channel card | `channel-card-{1-5}` |
| Traffic type dropdown | `traffic-type-{1-5}` |
| Preset summary | `preset-summary-{1-5}` |
| Custom config panel | `custom-config-{1-5}` |
| Protocol toggle | `protocol-toggle-{1-5}` |
| Bandwidth input | `bandwidth-input-{1-5}` |
| Packet size input | `packet-size-{1-5}` |
| Pattern selector | `pattern-selector-{1-5}` |
| Metrics checkboxes | `metrics-{metric}-{1-5}` |
| Bidirectional analysis | `bidirectional-analysis` |
| Diagnostic verdicts | `diagnostic-verdicts` |
| Traffic metrics | `{traffic-type}-metrics-{channel}` |

## File Storage

### Profile Storage

Profiles stored in localStorage with the following structure:

```typescript
// Key: 'network-tester-profiles'
interface ProfileStorage {
  profiles: TrafficProfile[];
  activeProfileId: string | null;
  lastModified: string;
}
```

### Export Format

Profiles can be exported as JSON files:

```json
{
  "version": "1.0",
  "exportedAt": "2026-01-08T10:30:00Z",
  "profile": {
    "id": "industrial-test-001",
    "name": "Industrial Test",
    "settings": { ... },
    "channels": [ ... ],
    "timeline": [ ... ]
  }
}
```

## Acceptance Criteria

### Must Have

- [ ] Traffic type dropdown with all presets as first-class options
- [ ] Preset selection shows read-only summary (protocol, bandwidth, packet size, pattern)
- [ ] Custom traffic type with editable fields (protocol, bandwidth, packet size, pattern, metrics)
- [ ] Bulk TCP option with configurable pass/fail threshold
- [ ] Video presets (5 options) with jitter, packet loss, burst loss, frame loss metrics
- [ ] Lidar presets (3 options) with packet loss, out-of-order, scan line metrics
- [ ] RS485 presets (3 options) with RTT latency, jitter metrics
- [ ] Profile editor with Settings tab (thresholds, agent collection)
- [ ] Profile editor with Channels tab (traffic type per channel)
- [ ] Profile editor with Timeline tab (event scheduling)
- [ ] Bidirectional analysis comparing sent vs received
- [ ] Diagnostic verdicts with recommendations
- [ ] Profile save/load functionality

### Should Have

- [ ] Custom traffic pattern options: continuous, burst-pause, rotation
- [ ] Agent CPU/memory correlation in analysis
- [ ] Visual timeline in profile editor
- [ ] Profile import/export

### Could Have

- [ ] Additional preset categories (e.g., audio streaming, IoT sensors)
- [ ] Historical comparison across test runs
- [ ] Automated recommendations based on traffic type

## Test Plan

1. **Unit Tests**
   - Traffic simulator calculations
   - Metric calculations (jitter, frame loss, etc.)
   - Profile validation
   - Diagnostic verdict logic

2. **Integration Tests**
   - Profile save/load cycle
   - Traffic generation with agent collection
   - Results page with bidirectional data

3. **Manual Tests**
   - Visual verification of profile editor
   - Touch responsiveness on Pi
   - Export file generation
