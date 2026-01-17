# SOW-067: Bandwidth Override & Comprehensive Stress Testing

## Overview

**Status**: DRAFT
**Priority**: HIGH
**Estimated Complexity**: Medium
**Affected Components**: Backend (load_test.py, iperf3_runner.py, traffic_profiles.py), Frontend (types, profile editor)
**Dependencies**: None

## Problem Statement

### Current Limitation

The system cannot send traffic at a **specific bandwidth percentage**. Each traffic type has a hardcoded bandwidth:

```python
# traffic_profiles.py
"bulk-tcp": {"bandwidth": "0"}      # Unlimited (saturates link)
"bulk-udp": {"bandwidth": "1G"}     # Fixed 1 Gbps
"video-4k30": {"bandwidth": "25M"}  # Fixed 25 Mbps
```

This binary on/off approach makes it impossible to:
1. Find the **threshold** where degradation begins
2. Test **gradual ramp-up** scenarios
3. Create **stress tests** that explore the performance envelope

### User Need

Create a comprehensive stress test profile that:
- Gradually ramps traffic from 25% → 50% → 75% → 100%
- Tests different channel combinations (1, 2, 3, 4 channels)
- Tests different traffic types at various loads
- Runs for ~80 minutes and produces a detailed analysis report

## Requirements

### REQ-1: Add bandwidthMbps to Channel Config

Allow optional bandwidth override in channel configurations:

**Current format:**
```javascript
{ "channel": "CH 1", "trafficType": "bulk-tcp" }
```

**New format:**
```javascript
{ "channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 25 }
```

**Behavior:**
| bandwidthMbps Value | Behavior |
|---------------------|----------|
| Omitted/undefined | Use traffic profile default (backwards compatible) |
| 0 | Use traffic profile default (same as omitted) |
| 1-10000 | Override with specified bandwidth in Mbps |
| Negative | Validation error |
| > 10000 | Validation error |
| Non-integer | Validation error |

**Validation Rules:**
- Type: Optional positive integer
- Minimum: 1 (when provided)
- Maximum: 10000 (10 Gbps cap)
- Default: undefined (use profile default)

### REQ-2: Backend API Changes

**File: `packages/kiosk-backend/src/api/load_test.py`**

#### Request Schema Update

Add `bandwidthMbps` to channel config schema:

```python
# Pydantic model for channel config
class ChannelConfigRequest(BaseModel):
    channel: str  # "CH 1", "CH 2", etc.
    trafficType: str  # "bulk-tcp", "video-4k30", etc.
    bandwidthMbps: Optional[int] = Field(
        None,
        ge=1,
        le=10000,
        description="Bandwidth override in Mbps. If omitted, uses traffic profile default."
    )
```

#### Processing Logic

```python
# In event-chunked processing
for cc in channel_configs:
    channel = cc.get("channel")
    traffic_type = cc.get("trafficType")
    bandwidth_override = cc.get("bandwidthMbps")  # Optional override

    # Get profile defaults
    profile = TRAFFIC_PROFILES.get(traffic_type, TRAFFIC_PROFILES["bulk-tcp"])

    # Determine bandwidth to use
    if bandwidth_override and bandwidth_override > 0:
        bandwidth = f"{bandwidth_override}M"
        logger.info(f"[{channel}] Using bandwidth override: {bandwidth}")
    else:
        bandwidth = profile.get("bandwidth", "0")
        logger.info(f"[{channel}] Using profile default bandwidth: {bandwidth}")

    # Pass to iperf3 runner
    await start_iperf3_client(
        server_ip=agent_ip,
        port=iperf3_port,
        bandwidth=bandwidth,
        ...
    )
```

#### Response Schema Update

Include bandwidth info in test status response:

```python
class ChannelStatusResponse(BaseModel):
    channel: str
    trafficType: str
    bandwidthRequested: Optional[int]  # What was requested (None = profile default)
    bandwidthActual: str  # What iperf3 is using (e.g., "50M" or "0")
    throughputMbps: float  # Measured throughput
```

#### Error Response

When validation fails:

```json
{
  "detail": "Validation error",
  "errors": [
    {
      "field": "events[0].channelConfigs[0].bandwidthMbps",
      "message": "Value must be between 1 and 10000",
      "value": -5
    }
  ]
}
```

### REQ-3: iperf3 Runner Bandwidth Parameter

**File: `packages/kiosk-backend/src/services/iperf3_runner.py`**

Ensure bandwidth parameter flows through to iperf3 client:

```python
async def run_client_async(
    self,
    server_ip: str,
    port: int,
    duration: int,
    bandwidth: str = "0",  # "0" = unlimited, "25M" = 25 Mbps
    protocol: str = "tcp",
    bidirectional: bool = False,
    on_interval: Optional[Callable] = None,
) -> dict:
    """Run iperf3 client with specified bandwidth.

    Args:
        bandwidth: Target bandwidth. Format: "{value}{unit}" where unit is K, M, or G.
                   "0" means unlimited (TCP will saturate link, UDP will use 1Mbps default).
    """
    cmd = [self.iperf3_path, "-c", server_ip, "-p", str(port)]
    cmd.extend(["-t", str(duration)])
    cmd.extend(["-b", bandwidth])  # Always pass bandwidth

    if protocol == "udp":
        cmd.append("-u")
    if bidirectional:
        cmd.append("--bidir")

    # ... rest of implementation
```

### REQ-4: Frontend Type Updates

**File: `packages/kiosk-ui/src/types/profiles.ts`**

```typescript
/**
 * Channel configuration for timeline events.
 * SOW-067: Added optional bandwidthMbps override.
 */
export interface EventChannelConfig {
  channel: string;  // "CH 1", "CH 2", etc.
  trafficType: TrafficType;
  /**
   * Optional bandwidth override in Mbps.
   * If omitted or 0, uses traffic profile default.
   * Valid range: 1-10000.
   */
  bandwidthMbps?: number;
}

/**
 * Timeline event definition.
 * SOW-067: Updated channelConfigs to support bandwidth override.
 */
export interface TimelineEvent {
  time: number;
  name: string;
  channelConfigs: EventChannelConfig[];
}

/**
 * Channel configuration (general use).
 * SOW-067: Added bandwidthMbps field.
 */
export interface ChannelConfig {
  channel: ChannelName;
  trafficType: TrafficType;
  bandwidthMbps?: number;
  bulkTcpConfig?: BulkTcpConfig;
  customConfig?: CustomConfig;
}
```

**File: `packages/kiosk-ui/src/api/kiosk-backend.ts`**

```typescript
// Update request types
export interface ChannelConfigRequest {
  channel: string;
  trafficType: string;
  bandwidthMbps?: number;  // SOW-067: Optional bandwidth override
}
```

### REQ-5: Profile Editor Enhancement

**File: `packages/kiosk-ui/src/components/LoadTest/ChannelConfigPopup.tsx`**

Add bandwidth input to channel configuration popup:

```
┌─────────────────────────────────────────┐
│ Configure CH 1                          │
├─────────────────────────────────────────┤
│ Traffic Type: [Bulk TCP        ▼]       │
│                                         │
│ Bandwidth:                              │
│ ○ Use profile default                   │
│ ● Custom: [___50___] Mbps              │
│                                         │
│ ┌─────────────────────────────────────┐ │
│ │ Reference (100 Mbps link):          │ │
│ │   25 Mbps = 25% load                │ │
│ │   50 Mbps = 50% load                │ │
│ │   100 Mbps = 100% (saturation)      │ │
│ └─────────────────────────────────────┘ │
├─────────────────────────────────────────┤
│            [Cancel]  [Apply]            │
└─────────────────────────────────────────┘
```

**Test IDs:**
- `bandwidth-mode-default` - Radio button for default mode
- `bandwidth-mode-custom` - Radio button for custom mode
- `bandwidth-override-input` - Number input field
- `bandwidth-apply-button` - Apply button

### REQ-6: Matrix Sweep Stress Test Profile

**Profile Storage:** `packages/kiosk-ui/public/profiles/matrix-sweep-100mbps.json`

**Profile Metadata:**
| Property | Value |
|----------|-------|
| Name | Matrix Sweep - 100Mbps |
| Description | Comprehensive stress test to find performance limits on 100 Mbps link |
| Duration | 4800 seconds (80 minutes) |
| Event Count | 66 events |
| Target Link Speed | 100 Mbps |

**Phase Structure:**

| Phase | Time Range | Duration | Events | Description |
|-------|------------|----------|--------|-------------|
| 1. Single Channel Baseline | 0-960s | 16 min | 16 | Each channel at 25%, 50%, 75%, 100% |
| 2. Dual Channel Stacking | 960-1920s | 16 min | 14 | All 2-channel combinations at various loads |
| 3. Triple Channel | 1920-2640s | 12 min | 8 | 3-channel combinations at 50%, 75%, 100% |
| 4. All Four Channels | 2640-3360s | 12 min | 8 | All 4 channels at 25%, 50%, 75%, 100% + asymmetric |
| 5. Traffic Type Matrix | 3360-4320s | 16 min | 14 | Video, Lidar, RS485, UDP, Bidirectional |
| 6. Mixed Traffic Stress | 4320-4800s | 8 min | 6 | Realistic combinations |

**Full Profile JSON:**

```json
{
  "name": "Matrix Sweep - 100Mbps",
  "description": "Comprehensive stress test to find performance limits on 100 Mbps link",
  "version": "1.0",
  "targetLinkSpeedMbps": 100,
  "durationSeconds": 4800,
  "eventCount": 66,
  "events": [
    {"time": 0, "name": "=== PHASE 1: Single Channel Baseline ===", "channelConfigs": []},

    {"time": 0, "name": "CH1 @ 25%", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 25}]},
    {"time": 60, "name": "CH1 @ 50%", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 50}]},
    {"time": 120, "name": "CH1 @ 75%", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 75}]},
    {"time": 180, "name": "CH1 @ 100%", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 100}]},

    {"time": 240, "name": "CH2 @ 25%", "channelConfigs": [{"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 25}]},
    {"time": 300, "name": "CH2 @ 50%", "channelConfigs": [{"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 50}]},
    {"time": 360, "name": "CH2 @ 75%", "channelConfigs": [{"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 75}]},
    {"time": 420, "name": "CH2 @ 100%", "channelConfigs": [{"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 100}]},

    {"time": 480, "name": "CH3 @ 25%", "channelConfigs": [{"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 25}]},
    {"time": 540, "name": "CH3 @ 50%", "channelConfigs": [{"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 50}]},
    {"time": 600, "name": "CH3 @ 75%", "channelConfigs": [{"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 75}]},
    {"time": 660, "name": "CH3 @ 100%", "channelConfigs": [{"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 100}]},

    {"time": 720, "name": "CH4 @ 25%", "channelConfigs": [{"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 25}]},
    {"time": 780, "name": "CH4 @ 50%", "channelConfigs": [{"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 50}]},
    {"time": 840, "name": "CH4 @ 75%", "channelConfigs": [{"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 75}]},
    {"time": 900, "name": "CH4 @ 100%", "channelConfigs": [{"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 100}]},

    {"time": 960, "name": "=== PHASE 2: Dual Channel Stacking ===", "channelConfigs": []},

    {"time": 960, "name": "CH1+CH2 @ 50%", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 50},
      {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 50}
    ]},
    {"time": 1020, "name": "CH1+CH2 @ 75%", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 75},
      {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 75}
    ]},
    {"time": 1080, "name": "CH1+CH2 @ 100%", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 100},
      {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 100}
    ]},
    {"time": 1140, "name": "CH1+CH3 @ 50%", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 50},
      {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 50}
    ]},
    {"time": 1200, "name": "CH1+CH3 @ 100%", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 100},
      {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 100}
    ]},
    {"time": 1260, "name": "CH1+CH4 @ 50%", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 50},
      {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 50}
    ]},
    {"time": 1320, "name": "CH1+CH4 @ 100%", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 100},
      {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 100}
    ]},
    {"time": 1380, "name": "CH2+CH3 @ 50%", "channelConfigs": [
      {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 50},
      {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 50}
    ]},
    {"time": 1440, "name": "CH2+CH3 @ 100%", "channelConfigs": [
      {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 100},
      {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 100}
    ]},
    {"time": 1500, "name": "CH2+CH4 @ 50%", "channelConfigs": [
      {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 50},
      {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 50}
    ]},
    {"time": 1560, "name": "CH2+CH4 @ 100%", "channelConfigs": [
      {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 100},
      {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 100}
    ]},
    {"time": 1620, "name": "CH3+CH4 @ 50%", "channelConfigs": [
      {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 50},
      {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 50}
    ]},
    {"time": 1680, "name": "CH3+CH4 @ 100%", "channelConfigs": [
      {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 100},
      {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 100}
    ]},
    {"time": 1740, "name": "Asymmetric: CH1@100% + CH2@25%", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 100},
      {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 25}
    ]},
    {"time": 1800, "name": "Asymmetric: CH1@25% + CH2@100%", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 25},
      {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 100}
    ]},
    {"time": 1860, "name": "Cross: CH1+CH4 vs CH2+CH3 @ 75%", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 75},
      {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 75},
      {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 75},
      {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 75}
    ]},

    {"time": 1920, "name": "=== PHASE 3: Triple Channel ===", "channelConfigs": []},

    {"time": 1920, "name": "CH1+CH2+CH3 @ 50%", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 50},
      {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 50},
      {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 50}
    ]},
    {"time": 2010, "name": "CH1+CH2+CH3 @ 75%", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 75},
      {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 75},
      {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 75}
    ]},
    {"time": 2100, "name": "CH1+CH2+CH3 @ 100%", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 100},
      {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 100},
      {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 100}
    ]},
    {"time": 2190, "name": "CH1+CH2+CH4 @ 75%", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 75},
      {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 75},
      {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 75}
    ]},
    {"time": 2280, "name": "CH1+CH3+CH4 @ 75%", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 75},
      {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 75},
      {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 75}
    ]},
    {"time": 2370, "name": "CH2+CH3+CH4 @ 75%", "channelConfigs": [
      {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 75},
      {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 75},
      {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 75}
    ]},
    {"time": 2460, "name": "CH1+CH2+CH4 @ 100%", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 100},
      {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 100},
      {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 100}
    ]},
    {"time": 2550, "name": "CH2+CH3+CH4 @ 100%", "channelConfigs": [
      {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 100},
      {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 100},
      {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 100}
    ]},

    {"time": 2640, "name": "=== PHASE 4: All Four Channels ===", "channelConfigs": []},

    {"time": 2640, "name": "All @ 25%", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 25},
      {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 25},
      {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 25},
      {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 25}
    ]},
    {"time": 2730, "name": "All @ 50%", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 50},
      {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 50},
      {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 50},
      {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 50}
    ]},
    {"time": 2820, "name": "All @ 75%", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 75},
      {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 75},
      {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 75},
      {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 75}
    ]},
    {"time": 2910, "name": "All @ 100%", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 100},
      {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 100},
      {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 100},
      {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 100}
    ]},
    {"time": 3000, "name": "Gradient 100/75/50/25", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 100},
      {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 75},
      {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 50},
      {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 25}
    ]},
    {"time": 3090, "name": "Alternating 100/25/100/25", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 100},
      {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 25},
      {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 100},
      {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 25}
    ]},
    {"time": 3180, "name": "Reverse Gradient 25/50/75/100", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 25},
      {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 50},
      {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 75},
      {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 100}
    ]},
    {"time": 3270, "name": "Heavy Ends 100/25/25/100", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 100},
      {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 25},
      {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 25},
      {"channel": "CH 4", "trafficType": "bulk-tcp", "bandwidthMbps": 100}
    ]},

    {"time": 3360, "name": "=== PHASE 5: Traffic Type Matrix ===", "channelConfigs": []},

    {"time": 3360, "name": "Video 1080p30 x4", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "video-1080p30"},
      {"channel": "CH 2", "trafficType": "video-1080p30"},
      {"channel": "CH 3", "trafficType": "video-1080p30"},
      {"channel": "CH 4", "trafficType": "video-1080p30"}
    ]},
    {"time": 3420, "name": "Video 4K30 x2", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "video-4k30"},
      {"channel": "CH 2", "trafficType": "video-4k30"}
    ]},
    {"time": 3480, "name": "Video 4K30 x4", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "video-4k30"},
      {"channel": "CH 2", "trafficType": "video-4k30"},
      {"channel": "CH 3", "trafficType": "video-4k30"},
      {"channel": "CH 4", "trafficType": "video-4k30"}
    ]},
    {"time": 3540, "name": "Lidar VLP-16 x4", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "lidar-vlp16"},
      {"channel": "CH 2", "trafficType": "lidar-vlp16"},
      {"channel": "CH 3", "trafficType": "lidar-vlp16"},
      {"channel": "CH 4", "trafficType": "lidar-vlp16"}
    ]},
    {"time": 3600, "name": "Lidar MID-360 x2", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "lidar-mid360"},
      {"channel": "CH 2", "trafficType": "lidar-mid360"}
    ]},
    {"time": 3660, "name": "Lidar MID-360 x4", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "lidar-mid360"},
      {"channel": "CH 2", "trafficType": "lidar-mid360"},
      {"channel": "CH 3", "trafficType": "lidar-mid360"},
      {"channel": "CH 4", "trafficType": "lidar-mid360"}
    ]},
    {"time": 3720, "name": "RS485 Standard x4", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "rs485-standard"},
      {"channel": "CH 2", "trafficType": "rs485-standard"},
      {"channel": "CH 3", "trafficType": "rs485-standard"},
      {"channel": "CH 4", "trafficType": "rs485-standard"}
    ]},
    {"time": 3780, "name": "RS485 Fast x4", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "rs485-fast"},
      {"channel": "CH 2", "trafficType": "rs485-fast"},
      {"channel": "CH 3", "trafficType": "rs485-fast"},
      {"channel": "CH 4", "trafficType": "rs485-fast"}
    ]},
    {"time": 3840, "name": "UDP @ 50% x4", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-udp", "bandwidthMbps": 50},
      {"channel": "CH 2", "trafficType": "bulk-udp", "bandwidthMbps": 50},
      {"channel": "CH 3", "trafficType": "bulk-udp", "bandwidthMbps": 50},
      {"channel": "CH 4", "trafficType": "bulk-udp", "bandwidthMbps": 50}
    ]},
    {"time": 3900, "name": "UDP @ 100% x4", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-udp", "bandwidthMbps": 100},
      {"channel": "CH 2", "trafficType": "bulk-udp", "bandwidthMbps": 100},
      {"channel": "CH 3", "trafficType": "bulk-udp", "bandwidthMbps": 100},
      {"channel": "CH 4", "trafficType": "bulk-udp", "bandwidthMbps": 100}
    ]},
    {"time": 3960, "name": "Bidir TCP @ 50% x2", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp-bidir", "bandwidthMbps": 50},
      {"channel": "CH 2", "trafficType": "bulk-tcp-bidir", "bandwidthMbps": 50}
    ]},
    {"time": 4020, "name": "Bidir TCP @ 75% x4", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp-bidir", "bandwidthMbps": 75},
      {"channel": "CH 2", "trafficType": "bulk-tcp-bidir", "bandwidthMbps": 75},
      {"channel": "CH 3", "trafficType": "bulk-tcp-bidir", "bandwidthMbps": 75},
      {"channel": "CH 4", "trafficType": "bulk-tcp-bidir", "bandwidthMbps": 75}
    ]},
    {"time": 4080, "name": "Bidir UDP @ 50% x4", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-udp-bidir", "bandwidthMbps": 50},
      {"channel": "CH 2", "trafficType": "bulk-udp-bidir", "bandwidthMbps": 50},
      {"channel": "CH 3", "trafficType": "bulk-udp-bidir", "bandwidthMbps": 50},
      {"channel": "CH 4", "trafficType": "bulk-udp-bidir", "bandwidthMbps": 50}
    ]},
    {"time": 4140, "name": "Video 4K60 x2 (High BW)", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "video-4k60"},
      {"channel": "CH 2", "trafficType": "video-4k60"}
    ]},
    {"time": 4200, "name": "Lidar OS1-64 x2 (High BW)", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "lidar-os1-64"},
      {"channel": "CH 2", "trafficType": "lidar-os1-64"}
    ]},
    {"time": 4260, "name": "Mixed: Video + UDP @ 75%", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "video-4k30"},
      {"channel": "CH 2", "trafficType": "bulk-udp", "bandwidthMbps": 75},
      {"channel": "CH 3", "trafficType": "video-1080p30"},
      {"channel": "CH 4", "trafficType": "bulk-udp", "bandwidthMbps": 75}
    ]},

    {"time": 4320, "name": "=== PHASE 6: Mixed Traffic Stress ===", "channelConfigs": []},

    {"time": 4320, "name": "Mix: Video + Lidar", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "video-4k30"},
      {"channel": "CH 2", "trafficType": "lidar-mid360"},
      {"channel": "CH 3", "trafficType": "video-1080p30"},
      {"channel": "CH 4", "trafficType": "lidar-vlp16"}
    ]},
    {"time": 4380, "name": "Mix: Video + RS485 + Bulk", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "video-4k30"},
      {"channel": "CH 2", "trafficType": "rs485-standard"},
      {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 50},
      {"channel": "CH 4", "trafficType": "rs485-fast"}
    ]},
    {"time": 4440, "name": "Mix: Lidar + Bulk Heavy", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "lidar-mid360"},
      {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 75},
      {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 75},
      {"channel": "CH 4", "trafficType": "lidar-vlp16"}
    ]},
    {"time": 4500, "name": "Realistic: Camera + Lidar + Control", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "video-4k30"},
      {"channel": "CH 2", "trafficType": "lidar-mid360"},
      {"channel": "CH 3", "trafficType": "rs485-standard"},
      {"channel": "CH 4", "trafficType": "video-1080p30"}
    ]},
    {"time": 4560, "name": "Maximum Stress: All Types", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "video-4k60"},
      {"channel": "CH 2", "trafficType": "lidar-mid360"},
      {"channel": "CH 3", "trafficType": "bulk-tcp", "bandwidthMbps": 100},
      {"channel": "CH 4", "trafficType": "rs485-fast"}
    ]},
    {"time": 4620, "name": "Maximum Stress: Bidir + Video", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp-bidir", "bandwidthMbps": 100},
      {"channel": "CH 2", "trafficType": "video-4k30"},
      {"channel": "CH 3", "trafficType": "bulk-tcp-bidir", "bandwidthMbps": 100},
      {"channel": "CH 4", "trafficType": "video-4k30"}
    ]},
    {"time": 4680, "name": "Cool Down: Light Load", "channelConfigs": [
      {"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidthMbps": 10},
      {"channel": "CH 2", "trafficType": "bulk-tcp", "bandwidthMbps": 10}
    ]},
    {"time": 4740, "name": "=== TEST COMPLETE ===", "channelConfigs": []}
  ]
}
```

### REQ-7: Stress Test Report Format (Required)

After test completion, generate structured analysis report.

**Report Storage:** Results are stored in `packages/kiosk-backend/data/results/{session_id}/stress_report.json`

**Report Schema:**

```typescript
interface StressTestReport {
  metadata: {
    profileName: string;
    profileVersion: string;
    targetLinkSpeedMbps: number;
    startTime: string;  // ISO 8601
    endTime: string;
    durationSeconds: number;
    eventsTotal: number;
    eventsCompleted: number;
    eventsFailed: number;
  };

  summary: {
    overallResult: 'PASS' | 'PASS_WITH_WARNINGS' | 'FAIL';
    warningCount: number;
    failureCount: number;
    breakingPoints: string[];  // Human-readable descriptions
    recommendations: string[];
  };

  phaseResults: Array<{
    phase: number;
    name: string;
    startTime: number;
    endTime: number;
    eventsRun: number;
    status: 'PASS' | 'WARN' | 'FAIL';
    notes: string[];
  }>;

  channelBaseline: {
    [channel: string]: {
      maxThroughputMbps: number;
      at25Percent: { throughput: number; status: string };
      at50Percent: { throughput: number; status: string };
      at75Percent: { throughput: number; status: string };
      at100Percent: { throughput: number; status: string };
    };
  };

  aggregateAnalysis: {
    maxAggregateThroughputMbps: number;
    degradationThresholdMbps: number;  // Where performance started dropping
    channelCombinations: Array<{
      channels: string[];
      loadPercent: number;
      expectedMbps: number;
      achievedMbps: number;
      variancePercent: number;
      status: string;
    }>;
  };

  trafficTypeAnalysis: Array<{
    trafficType: string;
    channelsTested: number;
    avgThroughputMbps: number;
    packetLossPercent: number;
    jitterMs?: number;
    status: string;
  }>;

  eventLog: Array<{
    eventIndex: number;
    eventName: string;
    startTime: number;
    endTime: number;
    channels: Array<{
      channel: string;
      trafficType: string;
      bandwidthRequested: number | null;
      throughputAchieved: number;
      packetLoss: number;
      status: string;
    }>;
  }>;
}
```

**Human-Readable Report Format:**

```
═══════════════════════════════════════════════════════════════════
                    MATRIX SWEEP STRESS TEST REPORT
                    100 Mbps Switch - 80 Minute Test
═══════════════════════════════════════════════════════════════════

EXECUTIVE SUMMARY
─────────────────────────────────────────────────────────────────
Profile:        Matrix Sweep - 100Mbps v1.0
Test Duration:  80 minutes (4800 seconds)
Events Run:     66/66
Overall Result: PASS (with warnings)
Warnings:       3
Failures:       0

PHASE SUMMARY
─────────────────────────────────────────────────────────────────
Phase 1 (Single Channel):     PASS    16/16 events
Phase 2 (Dual Channel):       PASS    14/14 events
Phase 3 (Triple Channel):     PASS    8/8 events
Phase 4 (All Channels):       WARN    8/8 events (degradation detected)
Phase 5 (Traffic Types):      PASS    14/14 events
Phase 6 (Mixed Traffic):      PASS    6/6 events

CHANNEL BASELINE (Phase 1)
─────────────────────────────────────────────────────────────────
Channel   25%      50%      75%      100%     Max Achieved
CH 1      ✓ 25.1   ✓ 50.0   ✓ 75.2   ✓ 94.8   94.8 Mbps
CH 2      ✓ 25.0   ✓ 50.1   ✓ 75.0   ✓ 94.6   94.6 Mbps
CH 3      ✓ 25.1   ✓ 50.0   ✓ 75.1   ✓ 94.7   94.7 Mbps
CH 4      ✓ 25.0   ✓ 50.0   ✓ 74.9   ✓ 94.5   94.5 Mbps

AGGREGATE THROUGHPUT (Phase 4)
─────────────────────────────────────────────────────────────────
Configuration     Expected    Achieved    Variance    Status
All @ 25%         100 Mbps    99.8 Mbps   -0.2%       ✓ PASS
All @ 50%         200 Mbps    199.5 Mbps  -0.3%       ✓ PASS
All @ 75%         300 Mbps    298.1 Mbps  -0.6%       ✓ PASS
All @ 100%        400 Mbps    352.4 Mbps  -11.9%      ⚠ DEGRADED

TRAFFIC TYPE PERFORMANCE (Phase 5)
─────────────────────────────────────────────────────────────────
Type              Channels    Throughput    Packet Loss    Status
bulk-tcp          4           94.5 Mbps     0.0%           ✓
bulk-udp          4           93.2 Mbps     0.3%           ✓
bulk-tcp-bidir    4           47.2 Mbps     0.0%           ✓
video-4k30        4           25.0 Mbps     0.0%           ✓
video-4k60        2           40.0 Mbps     0.0%           ✓
lidar-mid360      4           25.0 Mbps     0.1%           ✓
lidar-vlp16       4           7.0 Mbps      0.0%           ✓
rs485-standard    4           0.1 Mbps      0.0%           ✓

BREAKING POINTS IDENTIFIED
─────────────────────────────────────────────────────────────────
• Aggregate throughput degrades above 350 Mbps (4x100% on 100Mbps switch)
• Switch backplane limiting factor confirmed
• Bidirectional traffic at 100% shows expected ~50% per direction

RECOMMENDATIONS
─────────────────────────────────────────────────────────────────
1. For production use, limit aggregate load to 75% per channel (300 Mbps total)
2. All traffic types perform within specification
3. Consider upgrading to Gigabit switch for higher aggregate throughput

═══════════════════════════════════════════════════════════════════
```

## Error Handling

### Test Interruption Scenarios

| Scenario | Behavior | Recovery |
|----------|----------|----------|
| User clicks STOP | Gracefully stop current event, save partial results | Results saved with `status: "cancelled"` |
| Connection to agent drops | Retry 3x with 2s delay, then fail event | Mark event as `status: "connection_error"`, continue to next |
| Single event times out | Kill iperf3 process, mark event failed | Log error, continue to next event |
| iperf3 process crash | Detect via exit code, mark event failed | Restart iperf3 for next event |
| Frontend disconnects | Backend continues test, buffers results | Frontend can reconnect and resume viewing |
| Backend crash | Test stops | On restart, detect incomplete test, mark as `status: "interrupted"` |

### Partial Results Handling

- Results are saved incrementally after each event completes
- If test interrupted, all completed events are preserved
- Report generation handles partial data gracefully
- UI shows "X of Y events completed" for interrupted tests

### Validation Error Handling

```python
# Backend validation
try:
    validate_channel_configs(channel_configs)
except ValidationError as e:
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Invalid channel configuration",
            "errors": [
                {"field": err["loc"], "message": err["msg"]}
                for err in e.errors()
            ]
        }
    )
```

## Implementation Plan

### Phase 1: Bandwidth Override (Backend)

| Step | Task | File | Est. Lines |
|------|------|------|-----------|
| 1.1 | Add bandwidthMbps validation to channel config | `api/load_test.py` | 20 |
| 1.2 | Extract bandwidth override in event processing | `api/load_test.py` | 15 |
| 1.3 | Pass bandwidth to iperf3 runner calls | `api/load_test.py` | 10 |
| 1.4 | Add logging for bandwidth override | `api/load_test.py` | 5 |
| 1.5 | Update status response to include bandwidth info | `api/load_test.py` | 10 |

### Phase 2: Frontend Types

| Step | Task | File | Est. Lines |
|------|------|------|-----------|
| 2.1 | Add bandwidthMbps to EventChannelConfig | `types/profiles.ts` | 5 |
| 2.2 | Add bandwidthMbps to ChannelConfig | `types/profiles.ts` | 3 |
| 2.3 | Update API request types | `api/kiosk-backend.ts` | 5 |

### Phase 3: Profile Editor UI (Optional Enhancement)

| Step | Task | File | Est. Lines |
|------|------|------|-----------|
| 3.1 | Add bandwidth mode radio buttons | `ChannelConfigPopup.tsx` | 25 |
| 3.2 | Add bandwidth input field | `ChannelConfigPopup.tsx` | 15 |
| 3.3 | Add validation feedback | `ChannelConfigPopup.tsx` | 10 |

### Phase 4: Stress Test Profile

| Step | Task | File |
|------|------|------|
| 4.1 | Create matrix-sweep-100mbps.json | `public/profiles/` |
| 4.2 | Add to profile presets list | `constants/profiles.ts` |
| 4.3 | Test profile loading | Manual test |
| 4.4 | Run full 80-minute test | Manual test |

### Phase 5: Report Generation

| Step | Task | File | Est. Lines |
|------|------|------|-----------|
| 5.1 | Create StressTestReport interface | `models/schemas.py` | 50 |
| 5.2 | Implement report generation logic | `services/results_storage.py` | 150 |
| 5.3 | Add report endpoint | `api/load_test.py` | 30 |
| 5.4 | Generate human-readable text report | `services/results_storage.py` | 100 |

## Acceptance Criteria

### Bandwidth Override
- [ ] `bandwidthMbps: 50` in channel config results in `-b 50M` passed to iperf3
- [ ] `bandwidthMbps: 0` or omitted uses profile default bandwidth
- [ ] `bandwidthMbps: -5` returns 422 validation error
- [ ] `bandwidthMbps: 15000` returns 422 validation error
- [ ] Status response includes `bandwidthRequested` and `bandwidthActual` fields
- [ ] Backwards compatible: existing profiles without bandwidthMbps work unchanged

### Stress Test Profile
- [ ] Profile loads without errors in UI
- [ ] All 66 events execute sequentially
- [ ] Events transition at correct times (±2 seconds)
- [ ] Each phase completes with no gaps
- [ ] Test completes in 80 minutes (±5 minutes)
- [ ] Partial cancel saves completed events

### Report Generation
- [ ] JSON report generated after test completion
- [ ] Human-readable report generated
- [ ] Phase breakdown accurate
- [ ] Breaking points identified when degradation > 5%
- [ ] Report handles interrupted tests gracefully

## Test IDs

| Element | Test ID |
|---------|---------|
| Bandwidth mode default radio | `bandwidth-mode-default` |
| Bandwidth mode custom radio | `bandwidth-mode-custom` |
| Bandwidth input field | `bandwidth-override-input` |
| Apply button | `bandwidth-apply-button` |
| Stress test profile in list | `profile-matrix-sweep-100mbps` |
| Phase summary in results | `stress-phase-summary` |
| Channel baseline table | `stress-channel-baseline` |
| Aggregate analysis table | `stress-aggregate-analysis` |
| Breaking points section | `stress-breaking-points` |

## Risk Assessment

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| Long test duration | Medium | High | Show progress, allow cancel/resume |
| Event transition timing | Medium | Medium | Use server-side timing, buffer tolerance |
| Report data volume | Low | Medium | Aggregate per-phase, lazy load details |
| iperf3 bandwidth accuracy | Low | Low | Accept ±5% variance |
| Browser timeout during test | Medium | Medium | Backend runs independently, reconnect support |

## Scalability Notes

The profile JSON uses absolute bandwidth in Mbps. For different link speeds:

| Link Speed | 25% | 50% | 75% | 100% |
|------------|-----|-----|-----|------|
| 100 Mbps   | 25  | 50  | 75  | 100  |
| 1000 Mbps  | 250 | 500 | 750 | 1000 |
| 10 Gbps    | 2500| 5000| 7500| 10000|

**Future Enhancement:** Add `bandwidthPercent` field that auto-calculates based on detected link speed.

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-14 | Claude | Initial SOW |
| 1.1 | 2026-01-14 | Claude | Fixed audit findings: added validation rules, API schema, fixed phase timing, clarified report scope, added error handling |
