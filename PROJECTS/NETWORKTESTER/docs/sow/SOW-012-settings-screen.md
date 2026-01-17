# SOW-012: Kiosk GUI - Settings Screen

## Overview

**Purpose:** GUI for configuring test thresholds, network settings, presets, and system preferences.

**Location:** Kiosk Pi (10.42.0.50)

**Technology:** React + TypeScript + Tailwind CSS

**Display:** 1920x1080 touchscreen, landscape orientation

## Requirements

### Functional Requirements

1. **Network Configuration**
   - Agent IP address setting
   - Interface-to-port mapping
   - View interface status

2. **Test Thresholds**
   - Throughput pass/fail threshold (Mbps)
   - Latency threshold (ms)
   - Packet loss threshold (%)
   - Jitter threshold (ms)

3. **Preset Management**
   - View built-in presets
   - Create custom presets
   - Edit/delete custom presets
   - Export/import presets

4. **Display Settings**
   - Theme selection (dark/light)
   - Screen brightness
   - Touch sound enable/disable
   - Screen lock for cleaning

5. **System Information**
   - Software version
   - System uptime
   - Disk usage
   - Network status

### Non-Functional Requirements

| Requirement | Target | Measurement |
|-------------|--------|-------------|
| Settings Save Time | < 500ms | Time to persist changes |
| Settings Load Time | < 200ms | Time to load on screen open |
| Touch Target Size | >= 60px | All interactive elements |

## Screen Layout

```
┌────────────────────────────────────────────────────────────────────────────────────────────────┐
│  ◄ BACK                            SETTINGS                              Agent: ● CONNECTED   │
│══════════════════════════════════════════════════════════════════════════════════════════════════│
│                                                                                                │
│   ┌─────────────────────┐                                                                     │
│   │                     │   ┌──────────────────────────────────────────────────────────────┐  │
│   │   ▶ Network         │   │  NETWORK CONFIGURATION                                       │  │
│   │                     │   │  ──────────────────────────────────────────────────────────  │  │
│   │     Thresholds      │   │                                                              │  │
│   │                     │   │  Agent IP Address:                                           │  │
│   │     Presets         │   │  ┌────────────────────────────────┐                          │  │
│   │                     │   │  │       10.42.0.51               │                          │  │
│   │     Display         │   │  └────────────────────────────────┘                          │  │
│   │                     │   │                                                              │  │
│   │     System          │   │  Agent Status: ● Connected (1.2ms ping)                      │  │
│   │                     │   │                                                              │  │
│   └─────────────────────┘   │  ────────────────────────────────────────────────────────    │  │
│                             │                                                              │  │
│                             │  INTERFACE MAPPING                                           │  │
│                             │                                                              │  │
│                             │  ┌──────────┬─────────────┬───────────┬─────────┬─────────┐ │  │
│                             │  │ Logical  │  Interface  │    IP     │  Status │  Speed  │ │  │
│                             │  ├──────────┼─────────────┼───────────┼─────────┼─────────┤ │  │
│                             │  │ Tether   │    eth0     │ 10.42.0.50│   UP    │ 1 Gbps  │ │  │
│                             │  │ Port 1   │    eth1     │ 10.42.0.54│   UP    │ 1 Gbps  │ │  │
│                             │  │ Port 2   │    eth2     │ 10.42.0.52│   UP    │ 1 Gbps  │ │  │
│                             │  │ Port 3   │    eth3     │ 10.42.0.53│  DOWN   │   --    │ │  │
│                             │  └──────────┴─────────────┴───────────┴─────────┴─────────┘ │  │
│                             │                                                              │  │
│                             │               ┌─────────────────────────────┐                │  │
│                             │               │     REFRESH INTERFACES      │                │  │
│                             │               └─────────────────────────────┘                │  │
│                             │                                                              │  │
│                             └──────────────────────────────────────────────────────────────┘  │
│                                                                                                │
│────────────────────────────────────────────────────────────────────────────────────────────────│
│                                                                                                │
│      ┌───────────────────────────────────────────┐        ┌─────────────────────────┐         │
│      │                                           │        │                         │         │
│      │             SAVE CHANGES                  │        │     RESET DEFAULTS      │         │
│      │                                           │        │                         │         │
│      └───────────────────────────────────────────┘        └─────────────────────────┘         │
│                                                                                                │
└────────────────────────────────────────────────────────────────────────────────────────────────┘
```

## Settings Sections

### 1. Network Configuration

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  NETWORK CONFIGURATION                                                        │
│  ──────────────────────────────────────────────────────────────────────────  │
│                                                                              │
│  Agent IP Address:                                                           │
│  ┌────────────────────────────────┐  ┌──────────────┐                        │
│  │       10.42.0.51               │  │    TEST      │                        │
│  └────────────────────────────────┘  └──────────────┘                        │
│                                                                              │
│  Agent Status: ● Connected (1.2ms ping)                                      │
│  Agent Version: 1.0.0                                                        │
│                                                                              │
│  ────────────────────────────────────────────────────────────────────────    │
│                                                                              │
│  INTERFACE MAPPING                                                           │
│                                                                              │
│  [Interface table as shown above]                                            │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

### 2. Test Thresholds

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  TEST THRESHOLDS                                                              │
│  ──────────────────────────────────────────────────────────────────────────  │
│                                                                              │
│  These thresholds determine pass/fail for Production Tests.                  │
│                                                                              │
│  Throughput (minimum):                                                       │
│  ┌────────────────────────────────────────────────────────────────────┐     │
│  │ ◄──────────────────────●──────────────────────────────────────► │     │
│  └────────────────────────────────────────────────────────────────────┘     │
│                        900 Mbps                                              │
│                                                                              │
│  Latency (maximum):                                                          │
│  ┌────────────────────────────────────────────────────────────────────┐     │
│  │ ◄────●─────────────────────────────────────────────────────────► │     │
│  └────────────────────────────────────────────────────────────────────┘     │
│                         5 ms                                                 │
│                                                                              │
│  Packet Loss (maximum):                                                      │
│  ┌────────────────────────────────────────────────────────────────────┐     │
│  │ ◄──●───────────────────────────────────────────────────────────► │     │
│  └────────────────────────────────────────────────────────────────────┘     │
│                        0.1 %                                                 │
│                                                                              │
│  Jitter (maximum):                                                           │
│  ┌────────────────────────────────────────────────────────────────────┐     │
│  │ ◄────●─────────────────────────────────────────────────────────► │     │
│  └────────────────────────────────────────────────────────────────────┘     │
│                         2 ms                                                 │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

### 3. Presets

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  PRESETS                                                                      │
│  ──────────────────────────────────────────────────────────────────────────  │
│                                                                              │
│  LOAD TEST PRESETS                                                           │
│                                                                              │
│  ┌────────────────────────────────────────────────────────────────────────┐ │
│  │  NAME              │  TYPE  │ DURATION │ BANDWIDTH │        ACTIONS    │ │
│  ├────────────────────┼────────┼──────────┼───────────┼───────────────────┤ │
│  │  Quick Test        │  TCP   │   10s    │    Max    │  Built-in         │ │
│  │  Standard Test     │  TCP   │   2min   │    Max    │  Built-in         │ │
│  │  Stress Test       │  UDP   │   5min   │    Max    │  Built-in         │ │
│  │  My Custom Preset  │  UDP   │  10min   │   500Mbps │  [Edit] [Delete]  │ │
│  └────────────────────┴────────┴──────────┴───────────┴───────────────────┘ │
│                                                                              │
│  ┌─────────────────────────┐  ┌─────────────────────────┐                   │
│  │     CREATE PRESET       │  │   IMPORT / EXPORT       │                   │
│  └─────────────────────────┘  └─────────────────────────┘                   │
│                                                                              │
│  INTERFERENCE TEST PRESETS                                                   │
│                                                                              │
│  ┌────────────────────────────────────────────────────────────────────────┐ │
│  │  NAME              │ AUTO-RAMP │ STEPS │ INTERVAL │        ACTIONS    │ │
│  ├────────────────────┼───────────┼───────┼──────────┼───────────────────┤ │
│  │  Standard Ramp     │    Yes    │  10%  │   30s    │  Built-in         │ │
│  │  Fine Ramp         │    Yes    │   5%  │   20s    │  Built-in         │ │
│  └────────────────────┴───────────┴───────┴──────────┴───────────────────┘ │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

### 4. Display Settings

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  DISPLAY SETTINGS                                                             │
│  ──────────────────────────────────────────────────────────────────────────  │
│                                                                              │
│  Theme:                                                                      │
│  ┌─────────────────────┐  ┌─────────────────────┐                            │
│  │   ● DARK THEME      │  │   ○ LIGHT THEME     │                            │
│  └─────────────────────┘  └─────────────────────┘                            │
│                                                                              │
│  Screen Brightness:                                                          │
│  ┌────────────────────────────────────────────────────────────────────┐     │
│  │ ☀ ◄──────────────────────────────●─────────────────────────────► ☀ │     │
│  └────────────────────────────────────────────────────────────────────┘     │
│                                  75%                                         │
│                                                                              │
│  Touch Sound:                                                                │
│  ┌─────────────────────┐  ┌─────────────────────┐                            │
│  │   ● ON              │  │   ○ OFF             │                            │
│  └─────────────────────┘  └─────────────────────┘                            │
│                                                                              │
│  ────────────────────────────────────────────────────────────────────────    │
│                                                                              │
│  SCREEN LOCK (for cleaning)                                                  │
│                                                                              │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                                                                        │  │
│  │                    LOCK SCREEN FOR 30 SECONDS                          │  │
│  │                                                                        │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

### 5. System Information

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  SYSTEM INFORMATION                                                           │
│  ──────────────────────────────────────────────────────────────────────────  │
│                                                                              │
│  SOFTWARE                                                                    │
│  ─────────────────────────────────────────────                               │
│  Kiosk Version:     1.0.0                                                    │
│  Backend Version:   1.0.0                                                    │
│  Agent Version:     1.0.0                                                    │
│                                                                              │
│  SYSTEM                                                                      │
│  ─────────────────────────────────────────────                               │
│  Hostname:          NickPi                                                   │
│  Uptime:            2 days, 5 hours, 32 minutes                              │
│  CPU Usage:         12%                                                      │
│  Memory Usage:      42% (1.7 GB / 4 GB)                                      │
│  Disk Usage:        23% (7.2 GB / 32 GB)                                     │
│  Temperature:       48°C                                                     │
│                                                                              │
│  NETWORK                                                                     │
│  ─────────────────────────────────────────────                               │
│  Kiosk IP:          10.42.0.50                                               │
│  Agent IP:          10.42.0.51                                               │
│  Agent Ping:        1.2 ms                                                   │
│                                                                              │
│  ────────────────────────────────────────────────────────────────────────    │
│                                                                              │
│  ┌─────────────────────────┐  ┌─────────────────────────┐                   │
│  │   RESTART KIOSK APP     │  │    REBOOT SYSTEM        │                   │
│  └─────────────────────────┘  └─────────────────────────┘                   │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

## Data Model

### SettingsConfig
```typescript
interface SettingsConfig {
  network: {
    agentIp: string;
    agentPort: number;
    interfaceMapping: InterfaceMapping[];
  };
  thresholds: {
    throughputMinMbps: number;
    latencyMaxMs: number;
    packetLossMaxPercent: number;
    jitterMaxMs: number;
  };
  display: {
    theme: 'dark' | 'light';
    brightness: number;  // 0-100
    touchSound: boolean;
  };
}

interface InterfaceMapping {
  logicalPort: string;
  interfaceName: string;
  ip: string;
  namespace: string | null;
  enabled: boolean;
}
```

### Default Values
```json
{
  "network": {
    "agentIp": "10.42.0.51",
    "agentPort": 8080
  },
  "thresholds": {
    "throughputMinMbps": 900,
    "latencyMaxMs": 5,
    "packetLossMaxPercent": 0.1,
    "jitterMaxMs": 2
  },
  "display": {
    "theme": "dark",
    "brightness": 75,
    "touchSound": true
  }
}
```

## Touch Target Specifications

| Element | Minimum Size | Notes |
|---------|--------------|-------|
| Menu items | 60px height | Full width tap area |
| Sliders | 80px track height, 60px thumb | For gloved operation |
| Radio buttons | 60px x 60px | Include label in tap area |
| Table rows | 56px height | Selection via tap |
| Action buttons | 200px x 70px | Primary actions |

## File Structure

```
packages/kiosk-ui/
└── src/
    └── pages/
        └── Settings/
            ├── index.tsx              # Main settings page with tabs
            ├── NetworkSection.tsx     # Network config
            ├── ThresholdsSection.tsx  # Test thresholds
            ├── PresetsSection.tsx     # Preset management
            ├── DisplaySection.tsx     # Display settings
            └── SystemSection.tsx      # System info
    └── components/
        └── Settings/
            ├── SettingsMenu.tsx       # Left sidebar menu
            ├── SliderInput.tsx        # Touch-friendly slider
            ├── InterfaceTable.tsx     # Interface mapping table
            └── PresetTable.tsx        # Preset list
    └── hooks/
        └── useSettings.ts             # Settings state & persistence
```

## Acceptance Criteria

### Must Have
- [ ] View and edit Agent IP address
- [ ] View interface status table
- [ ] Edit test thresholds with sliders
- [ ] View and create presets
- [ ] Theme selection (dark/light)
- [ ] Save/Reset buttons work
- [ ] Settings persist after restart

### Should Have
- [ ] Brightness control
- [ ] Touch sound toggle
- [ ] Screen lock for cleaning
- [ ] Import/export presets

### Could Have
- [ ] Restart app button
- [ ] Reboot system button
- [ ] Temperature monitoring

## Test Plan

1. **Unit Tests**
   - Test settings validation
   - Test default value loading

2. **Integration Tests**
   - Test settings persistence
   - Test API calls for interface status

3. **Manual Tests**
   - Verify all sliders work with touch
   - Verify settings save correctly
   - Test theme switching

## Estimated Effort

- Settings page layout: 2 hours
- Network section: 1.5 hours
- Thresholds section: 1 hour
- Presets section: 2 hours
- Display section: 1 hour
- System section: 1 hour
- Settings persistence: 1 hour
- Testing: 1.5 hours

**Total: ~11 hours**
