# SOW-002: Tabbed UI Redesign

**Project:** NETWORKTESTER
**Version:** 2.0
**Date:** 2025-01-04
**Status:** Draft
**Revision:** 2 (Audit fixes applied)

---

## 1. Overview

Redesign the NETWORKTESTER GUI to maximize plot visualization space using a tabbed interface. Each test phase gets its own tab that displays a full-screen plot with live data. Tabs indicate pass/fail status via color coding and allow users to review or re-run individual tests.

### Target Hardware
- Raspberry Pi 4 (8GB)
- 7" touchscreen display (1920x1080, ~271 DPI)
- Touch input (finger/gloved operation)
- Optional: USB barcode scanner for serial input

### Design Goals
- Maximize plot area for data visualization
- Minimize UI chrome and wasted space
- Professional "mission control" aesthetic
- Touch-optimized for factory floor use
- Readable at arm's length on high-DPI screen

---

## 2. Layout Specification

### 2.1 Screen Regions

```
┌─────────────────────────────────────────────────────────────────────────┐
│                              HEADER (80px)                              │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│                                                                         │
│                          PLOT AREA (950px)                              │
│                                                                         │
│                                                                         │
├─────────────────────────────────────────────────────────────────────────┤
│                            METRICS BAR (50px)                           │
└─────────────────────────────────────────────────────────────────────────┘
```

**Total Height:** 1080px
**Header:** 80px (increased from 60px to fit tabs)
**Metrics Bar:** 50px (increased for readability)
**Plot Area:** 950px (remaining)

### 2.2 Header Layout

```
┌─────────────────────────────────────────────────────────────────────────┐
│┌────┬────┬────┬────┬────┬────┬────┬──────┐       ┌──────────┬─────────┐│
││LINK│ERR │LAT │ TX │ RX │STRS│CHK │REPORT│       │ ▶ START  │TEST-001 ││
││ ✓  │ ✓  │ ●  │    │    │    │    │      │       └──────────┴─────────┘│
│└────┴────┴────┴────┴────┴────┴────┴──────┘        ◉ 1000M    12:34:56  │
└─────────────────────────────────────────────────────────────────────────┘
```

**Left Section - Tabs:**
- 8 tabs total: LINK, ERR, LAT, TX, RX, STRS, CHK, REPORT
- Each tab: 80px wide × 60px tall (fits within 80px header with 10px padding)
- Contains: Label (top, 20px) + Status icon (bottom, 28px)
- Spacing: 4px gap between tabs

**Right Section - Controls:**
- START/STOP button: 140px × 50px
- Serial number input: 120px × 50px (editable field)
- Link indicator: Icon + speed (e.g., "◉ 1000M")
- Clock: HH:MM:SS format

### 2.3 Plot Area Layout

```
┌─────────────────────────────────────────────────────────────────────────┐
│                                                  ┌────────────────────┐ │
│  LATENCY TEST                                    │ MIN   0.21 ms      │ │
│                                                  │ AVG   0.28 ms      │ │
│  0.5 ┤                                           │ MAX   0.35 ms      │ │
│      │         ╭─╮      ╭──╮           ╭─╮       │ JIT   0.02 ms      │ │
│  0.3 ┤───╮╭───╯  ╰────╮╯   ╰─────╮╭───╯  ╰───╮╭─ └────────────────────┘ │
│      │   ╰╯           ╰          ╰╯          ╰╯                         │
│  0.1 ┤                                                                  │
│      └──────────────────────────────────────────────────────────────    │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

**Title:** Top-left, test phase name
**Stats Box:** Top-right floating panel (220px × 140px)
**Plot:** Matplotlib figure, dark theme, full remaining space

### 2.4 Metrics Bar Layout

```
┌─────────────────────────────────────────────────────────────────────────┐
│ TX: 941 Mbps │ RX: 938 Mbps │ LAT: 0.28ms │ LOSS: 0% │ ERR: 0 │ 00:47  │
└─────────────────────────────────────────────────────────────────────────┘
```

**Height:** 50px (single line, increased for readability)
**Font:** Monospace, 24px
**Content:** Key metrics + elapsed time
**Separators:** Vertical bars between values (color: `#2a3a4a`)

---

## 3. Tab Specifications

### 3.1 Tab States & Colors

| State | Background | Icon | Text Color | Border | Glow |
|-------|------------|------|------------|--------|------|
| Not Started | `#2a2a3a` | `○` | `#606070` | none | none |
| Running | `#00aaff` | `●` | `#ffffff` | none | `0 0 15px rgba(0, 170, 255, 0.6)` |
| Passed | `#00ff88` | `✓` | `#000000` | none | none |
| Failed | `#ff4444` | `✗` | `#ffffff` | none | none |
| Skipped | `#2a2a3a` | `–` | `#606070` | none | none |

**Selected Tab Indicator:**
- Bottom border: 4px solid `#00ffcc`
- Applied IN ADDITION to state styling
- A tab can be both "Running" AND "Selected" (running + bottom border)
- A tab can be both "Passed" AND "Selected" (green + bottom border)

**State Precedence:**
1. State determines background color and icon
2. Selected adds bottom border overlay
3. Both can be true simultaneously

### 3.2 Tab Definitions

| Tab | ID | Test Phase | Plot Type | Stats Displayed | data-testid |
|-----|-----|------------|-----------|-----------------|-------------|
| LINK | `link` | Link Check | Status graphic | Speed, Duplex, Cable, MAC | `tab-link` |
| ERR | `error` | Error Baseline | Bar chart | RX Err, TX Err, CRC, Drops | `tab-error` |
| LAT | `latency` | Latency Test | Line graph | Min, Avg, Max, Jitter | `tab-latency` |
| TX | `tx` | Throughput TX | Line graph | Current, Peak, Avg, Total | `tab-tx` |
| RX | `rx` | Throughput RX | Line graph | Current, Peak, Avg, Total | `tab-rx` |
| STRS | `stress` | Stress Test | Dual line graph | TX, RX, Combined, Duration | `tab-stress` |
| CHK | `check` | Error Check | Before/After comparison | Before, After, Delta | `tab-check` |
| REPORT | `report` | Summary | Result cards | Overall verdict + actions | `tab-report` |

### 3.3 Tab Behavior

**Initial State (App Launch):**
- LINK tab is selected
- All tabs show "Not Started" state (grey, ○ icon)
- Plot area shows "Ready to Test" message centered
- Serial input is focused and ready for input/scan
- START button enabled, STOP button hidden

**During Test Run:**
- Tabs auto-advance as each phase completes
- Current tab shows "Running" state (blue, pulsing)
- Current tab is also "Selected" (has bottom border)
- Completed tabs turn green (✓) or red (✗)
- User cannot click ahead to future tabs (disabled)
- User CAN click back to view completed tabs (pauses auto-advance)

**After Test Complete:**
- All tabs clickable
- REPORT tab auto-selected on completion
- Clicking any tab shows its results
- All tabs (pass or fail) show "RE-RUN" button in stats box
- START button changes to "NEW TEST"

**Re-run Behavior:**
- Click any completed tab to view results
- Stats box shows "↻ RE-RUN" button
- Clicking RE-RUN runs only that single test
- Tab shows "Running" state during re-run
- On completion, tab updates to new pass/fail status
- Overall result recalculated
- Report tab refreshes with new totals
- Other phases retain original data

---

## 4. Plot Specifications

### 4.1 Common Plot Style

```python
PLOT_THEME = {
    'bg_color': '#0a0a0f',
    'grid_color': '#1a2a3a',
    'grid_alpha': 0.3,
    'grid_style': '--',
    'axis_color': '#2a3a4a',
    'text_color': '#e0e0e0',
    'title_color': '#00ffcc',
    'title_size': 28,
    'axis_label_size': 20,
    'tick_label_size': 16,
    'line_width': 2.5,
    'fill_alpha': 0.15,  # Gradient fill below lines
}

# Gradient fill colors (line color with alpha)
FILL_COLORS = {
    'tx': 'rgba(0, 255, 204, 0.15)',      # Cyan fill
    'rx': 'rgba(0, 170, 255, 0.15)',      # Blue fill
    'latency': 'rgba(255, 170, 0, 0.15)', # Amber fill
}
```

### 4.2 Plot Types by Tab

**LINK Tab - Status Display:**
```
┌─────────────────────────────────────────────────┐
│                                                 │
│            ◉ LINK ESTABLISHED                   │
│                                                 │
│         ┌──────────┐      ┌──────────┐          │
│         │CONTROLLER│══════│  AGENT   │          │
│         │ .100.1   │ 1Gbps│  .100.2  │          │
│         └──────────┘      └──────────┘          │
│                                                 │
│              Full Duplex │ Cat6                 │
│                                                 │
└─────────────────────────────────────────────────┘
```

**LAT/TX/RX Tabs - Time Series:**
- X-axis: Time (last 60 seconds, scrolling)
- Y-axis: Value (auto-scaling with 10% padding)
- Line: Smooth, 2.5px, colored by type
- Fill: Gradient from line color (alpha 0.15) to transparent

**STRESS Tab - Dual Overlay:**
- Two lines: TX (cyan `#00ffcc`) and RX (blue `#00aaff`)
- Shared Y-axis (Mbps)
- Legend in stats box (not on plot)

**ERROR/CHECK Tabs - Bar Chart:**
- Grouped bars for error categories
- Before (grey `#606070`) vs After (green `#00ff88` or red `#ff4444`)
- Delta value shown above each bar group

**REPORT Tab - Summary Cards:**
```
┌─────────────────────────────────────────────────┐
│                  TEST REPORT                    │
│  Device: TEST-001         Date: 2025-01-04      │
│  Duration: 00:01:47       Station: CTRL-01      │
├─────────────────────────────────────────────────┤
│ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐     │
│ │   ✓    │ │   ✓    │ │   ✓    │ │   ✓    │     │
│ │ 1000M  │ │ 941Mbps│ │ 0.28ms │ │ 0 ERR  │     │
│ │  LINK  │ │ THRUPT │ │LATENCY │ │ ERRORS │     │
│ └────────┘ └────────┘ └────────┘ └────────┘     │
│                                                 │
│              ✓  OVERALL: PASS                   │
│              Grade: A (Score: 98)               │
│                                                 │
│  [💾 SAVE]  [📤 UPLOAD]  [🖨 PRINT]  [🔄 NEW]   │
└─────────────────────────────────────────────────┘
```

---

## 5. Stats Box Specifications

### 5.1 Position & Size
- **Position:** Top-right of plot area
- **Size:** 220px × 140px (increased for readability)
- **Margin:** 20px from edges
- **Background:** `rgba(10, 10, 15, 0.90)` (90% opacity dark)
- **Border:** 1px solid `#2a3a4a`
- **Border Radius:** 8px
- **Padding:** 12px

### 5.2 Content by Tab

| Tab | Line 1 | Line 2 | Line 3 | Line 4 |
|-----|--------|--------|--------|--------|
| LINK | Speed: 1000 Mbps | Duplex: Full | Cable: Cat6 | MAC: aa:bb:cc |
| ERR | RX Err: 0 | TX Err: 0 | CRC: 0 | Drops: 0 |
| LAT | MIN: 0.21 ms | AVG: 0.28 ms | MAX: 0.35 ms | JIT: 0.02 ms |
| TX | NOW: 941 Mbps | PEAK: 948 Mbps | AVG: 940 Mbps | TOTAL: 1.2 GB |
| RX | NOW: 938 Mbps | PEAK: 945 Mbps | AVG: 937 Mbps | TOTAL: 1.1 GB |
| STRS | TX: 847 Mbps | RX: 832 Mbps | COMB: 1679 Mbps | DUR: 00:30 |
| CHK | BEFORE: 0 | AFTER: 0 | DELTA: 0 | STATUS: ✓ |
| REPORT | TESTS: 7/7 | PASSED: 7 | FAILED: 0 | GRADE: A |

### 5.3 Re-run Button
When viewing a completed tab (not during active test):
```
┌────────────────────┐
│ MIN   0.21 ms      │
│ AVG   0.28 ms      │
│ MAX   0.35 ms      │
├────────────────────┤
│   ↻ RE-RUN TEST    │  <- 44px height, full width
└────────────────────┘
```

**Button Specs:**
- Height: 44px (meets touch target minimum)
- Background: `#2a3a4a`
- Hover: `#00aaff`
- Text: 18px bold, white
- data-testid: `btn-rerun`

---

## 6. Color Palette

```python
COLORS = {
    # Backgrounds
    'bg_dark': '#0a0a0f',
    'bg_panel': '#12121a',
    'bg_header': '#1a1a2a',
    'bg_tab_inactive': '#2a2a3a',
    'bg_stats_box': 'rgba(10, 10, 15, 0.90)',

    # Borders
    'border': '#2a3a4a',
    'border_active': '#00ffcc',

    # Status
    'status_pass': '#00ff88',
    'status_fail': '#ff4444',
    'status_warn': '#ffaa00',
    'status_running': '#00aaff',
    'status_pending': '#606070',

    # Accent
    'accent': '#00ffcc',
    'accent_secondary': '#00aaff',

    # Text
    'text_primary': '#e0e0e0',
    'text_secondary': '#aaaaaa',
    'text_muted': '#606070',
    'text_dark': '#000000',

    # Plot lines
    'plot_tx': '#00ffcc',
    'plot_rx': '#00aaff',
    'plot_latency': '#ffaa00',
    'plot_error': '#ff4444',

    # Glow effects
    'glow_running': 'rgba(0, 170, 255, 0.6)',
    'glow_pass': 'rgba(0, 255, 136, 0.4)',
    'glow_fail': 'rgba(255, 68, 68, 0.4)',
}
```

---

## 7. Typography (Scaled for 271 DPI)

All sizes scaled 1.5-2x for readability on 7" high-DPI screen.

```python
FONTS = {
    # Headers
    'tab_label': ('Helvetica', 22, 'bold'),     # Was 16
    'tab_icon': ('Helvetica', 28),               # Was 20
    'plot_title': ('Helvetica', 32, 'bold'),     # Was 24

    # Data display
    'stats_label': ('Courier', 20),              # Was 14
    'stats_value': ('Courier', 24, 'bold'),      # Was 18
    'metrics_bar': ('Courier', 24),              # Was 16

    # Controls
    'button': ('Helvetica', 26, 'bold'),         # Was 18
    'serial_input': ('Courier', 26, 'bold'),     # Was 18

    # Status
    'clock': ('Courier', 20),                    # Was 14
    'link_status': ('Helvetica', 18),            # Was 12

    # Plot
    'plot_axis_label': ('Helvetica', 20),
    'plot_tick_label': ('Helvetica', 16),
}
```

---

## 8. Interaction Specifications

### 8.1 Touch Targets
- Minimum touch target: 44px × 44px (Apple HIG)
- Recommended: 60px × 60px for primary actions
- Tabs: 80px × 60px (exceeds minimum)
- Buttons: 140px × 50px (exceeds minimum)
- Serial input: 120px × 50px (exceeds minimum)

### 8.2 Gestures

| Action | Gesture | Result | data-testid |
|--------|---------|--------|-------------|
| Select tab | Tap | Switch to tab view | `tab-{id}` |
| Start test | Tap START | Begin test sequence | `btn-start` |
| Stop test | Tap STOP | Cancel current test | `btn-stop` |
| Edit serial | Tap serial field | Show keyboard / accept scanner | `input-serial` |
| Re-run test | Tap RE-RUN in stats | Re-run current phase | `btn-rerun` |
| New test | Tap NEW TEST | Reset for new DUT | `btn-new` |
| Save report | Tap SAVE | Save PDF to disk | `btn-save` |

### 8.3 Keyboard Shortcuts

| Key | Action | Context |
|-----|--------|---------|
| `Enter` | Start test | When serial focused and not empty |
| `Enter` | No action | When serial empty (field stays focused) |
| `Escape` | Exit application | Always |
| `F11` | Toggle fullscreen | Always |
| `1-8` | Select tab 1-8 | When test not running |
| `Space` | Start/Stop test | Always |

### 8.4 Serial Number Validation

**Empty Serial Handling:**
- START button visually enabled but shows warning on click
- On click with empty serial:
  - Flash serial input border red (200ms)
  - Show toast: "Enter serial number" (2 seconds)
  - Focus serial input
  - Do NOT start test

**Valid Serial:**
- Any non-empty string after trim
- Leading/trailing whitespace removed
- No character restrictions (allows alphanumeric, dashes, etc.)

### 8.5 Barcode Scanner Support

**Scanner Input Behavior:**
- Scanners typically send characters followed by Enter key
- Serial input field captures all keyboard input when focused
- On Enter key with non-empty value: auto-start test
- Scanner should be configured to:
  - Add Enter suffix after scan
  - No prefix required

**Focus Management:**
- Serial input auto-focused on app launch
- Serial input auto-focused after test complete
- Serial input cleared after successful test start
- Click anywhere outside input does NOT steal focus

---

## 9. Animation Specifications

### 9.1 Tab Transitions
- **Duration:** 150ms
- **Easing:** ease-out
- **Effect:** Background color fade

### 9.2 Running Indicator
- **Effect:** Pulse animation on active tab
- **Duration:** 1000ms cycle
- **Keyframes:**
  ```css
  0%   { opacity: 0.7; box-shadow: 0 0 10px glow_running; }
  50%  { opacity: 1.0; box-shadow: 0 0 20px glow_running; }
  100% { opacity: 0.7; box-shadow: 0 0 10px glow_running; }
  ```

### 9.3 Plot Updates
- **Frequency:** 200ms (5 FPS) - balanced for Pi performance
- **Style:** Smooth line extension (not jumpy)
- **Scroll:** Auto-scroll X-axis as data arrives

### 9.4 Status Changes
- **Pass/Fail:** Quick flash (100ms) then solid
- **Flash keyframes:**
  ```css
  0%   { opacity: 0; }
  50%  { opacity: 1; }
  100% { opacity: 1; }
  ```
- **Stats update:** Instant (no animation)

### 9.5 Error Flash
- **Serial validation fail:** Border flash red
- **Duration:** 200ms
- **Color:** `#ff4444`

---

## 10. Data Flow

### 10.1 Test Sequence
```
START pressed
    │
    ▼
┌───────────┐   ┌───────────┐   ┌───────────┐
│   LINK    │──▶│   ERROR   │──▶│  LATENCY  │
└───────────┘   └───────────┘   └───────────┘
                                      │
    ┌─────────────────────────────────┘
    ▼
┌───────────┐   ┌───────────┐   ┌───────────┐   ┌───────────┐
│    TX     │──▶│    RX     │──▶│  STRESS   │──▶│   CHECK   │
└───────────┘   └───────────┘   └───────────┘   └───────────┘
                                                      │
                                                      ▼
                                               ┌───────────┐
                                               │  REPORT   │
                                               └───────────┘
```

### 10.2 Live Data Updates
- Plot receives data points via callback
- Stats box updates with each data point
- Metrics bar updates every 500ms
- Tab status updates on phase complete

### 10.3 Re-run Data Handling
- Single test re-run replaces that phase's data
- Overall result recalculated
- Report tab refreshes
- Other phases retain original data

---

## 11. File Structure

```
packages/controller/src/gui/
├── app_v3.py              # Main application (this SOW)
├── components/
│   ├── __init__.py
│   ├── header.py          # Header bar with tabs & controls
│   ├── plot_area.py       # Plot container with stats box
│   ├── metrics_bar.py     # Bottom metrics display
│   ├── tab_button.py      # Individual tab widget
│   └── stats_box.py       # Floating stats panel
├── plots/
│   ├── __init__.py
│   ├── base_plot.py       # Common plot functionality
│   ├── line_plot.py       # Time-series plots
│   ├── bar_plot.py        # Bar chart plots
│   ├── status_plot.py     # Link status display
│   └── report_plot.py     # Summary cards
├── themes/
│   ├── __init__.py
│   └── mission_control.py # Colors, fonts, sizes
└── utils/
    ├── __init__.py
    └── animations.py      # Pulse, fade effects
```

---

## 12. Implementation Phases

### Phase 1: Core Framework
- [ ] Create component structure
- [ ] Implement theme/constants
- [ ] Build header with tabs
- [ ] Build metrics bar
- [ ] Basic tab switching

### Phase 2: Plot Integration
- [ ] Base plot class with dark theme
- [ ] Line plot for LAT/TX/RX
- [ ] Stats box overlay
- [ ] Live data updates

### Phase 3: All Tab Views
- [ ] LINK status display
- [ ] ERROR bar chart
- [ ] STRESS dual plot
- [ ] CHECK comparison
- [ ] REPORT summary

### Phase 4: Test Integration
- [ ] Connect to orchestrator
- [ ] Auto-advance tabs
- [ ] Status color updates
- [ ] Re-run functionality

### Phase 5: Polish
- [ ] Animations
- [ ] Touch optimization
- [ ] Error handling
- [ ] Performance tuning

---

## 13. Acceptance Criteria

- [ ] All 8 tabs functional and display correct content
- [ ] Tabs change color based on test status
- [ ] Live plots update smoothly during test
- [ ] Stats box shows relevant metrics per tab
- [ ] Metrics bar displays all key values
- [ ] Start/Stop button works correctly
- [ ] Serial number can be entered/scanned
- [ ] Empty serial shows validation error
- [ ] Re-run individual tests works
- [ ] REPORT tab shows summary and save options
- [ ] UI responsive on 7" 1080p touchscreen
- [ ] Touch targets meet minimum size requirements
- [ ] Fullscreen mode works
- [ ] No visual glitches or lag
- [ ] All data-testid attributes present
- [ ] Keyboard shortcuts work

---

## 14. Dependencies

```
customtkinter>=5.2.0
matplotlib>=3.8.0
numpy>=1.24.0
pillow>=10.0.0
reportlab>=4.0.0    # For PDF generation
```

---

## 15. References

- SOW-001: Production GUI (original design)
- NETWORKTESTER CLAUDE.md
- CustomTkinter documentation
- Matplotlib embedding guide

---

## 16. Error Handling

### 16.1 Agent Connection Errors

| Error | Detection | User Feedback | Recovery |
|-------|-----------|---------------|----------|
| SSH connection failed | Timeout after 5s | Toast: "Cannot reach agent at {ip}" | Retry button in stats box |
| SSH auth failed | Auth exception | Toast: "Agent authentication failed" | Check SSH keys |
| Agent unreachable | Ping fails | Toast: "Agent not responding" | Retry button |

### 16.2 Test Execution Errors

| Error | Detection | User Feedback | Recovery |
|-------|-----------|---------------|----------|
| iperf server start failed | SSH command fails | Toast: "Failed to start iperf on agent" | Retry phase |
| iperf client timeout | No data for 10s | Mark phase FAIL, show timeout | Continue to next phase |
| Test command failed | Non-zero exit | Mark phase FAIL, show error | Continue to next phase |
| Network cable disconnected | Link down event | Abort test, show "Link Lost" | Must restart test |

### 16.3 Single Test Failure Behavior

When a single test phase fails:
1. Mark that tab as FAILED (red, ✗)
2. Log error details to phase data
3. **Continue to next phase** (do not abort sequence)
4. Overall result becomes FAIL if any phase failed
5. User can re-run failed phases individually

### 16.4 Critical Failures (Abort Sequence)

These errors abort the entire test:
- Link down during test
- Agent becomes unreachable during test
- User presses STOP

On abort:
1. Mark current phase as FAIL
2. Mark remaining phases as "Skipped" (grey, `-`)
3. Jump to REPORT tab
4. Show partial results
5. Allow re-run of completed phases

### 16.5 Error Display

**Toast Notifications:**
- Position: Bottom-center, above metrics bar
- Size: Auto-width, 50px height
- Background: `#ff4444` (error), `#ffaa00` (warning), or `#00ff88` (success)
- Text: White for error/warning, black for success
- Duration: 3 seconds, then fade
- data-testid: `toast-error`, `toast-warning`, or `toast-success`

**Phase Error Details:**
- Shown in stats box when failed tab selected
- Shows: Error type, message, timestamp
- Includes: "↻ RE-RUN" button to retry

---

## 17. Data Persistence

### 17.1 Report Storage

**File Location:**
```
~/networktester/reports/
├── 2025-01-04/
│   ├── TEST-001_143207.pdf
│   ├── TEST-001_143207.json
│   ├── TEST-002_144532.pdf
│   └── TEST-002_144532.json
```

**Filename Format:** `{serial}_{HHMMSS}.{ext}`
**Directory Format:** `YYYY-MM-DD`

### 17.2 File Formats

**PDF Report:**
- Generated by reportlab
- Contains: Header, test summary, phase details, charts
- Size: A4 portrait
- Branded with NETWORKTESTER logo

**JSON Data:**
```json
{
  "version": "2.0",
  "serial": "TEST-001",
  "station": "CTRL-01",
  "timestamp": "2025-01-04T14:32:07Z",
  "duration_seconds": 107,
  "overall_result": "PASS",
  "grade": "A",
  "score": 98,
  "phases": [
    {
      "id": "link",
      "name": "Link Check",
      "status": "PASS",
      "duration_ms": 1200,
      "data": { "speed": 1000, "duplex": "full" }
    },
    ...
  ]
}
```

### 17.3 Auto-Save Behavior

- Reports auto-saved on test completion (both PDF and JSON)
- Save happens in background thread (non-blocking)
- Success: Brief toast "Report saved"
- Failure: Error toast with retry option

### 17.4 Upload Destination

**Network Share (optional):**
- Configurable SMB/CIFS path in config
- Example: `//fileserver/reports/networktester/`
- Falls back to local-only if share unavailable
- Upload button triggers manual upload attempt

### 17.5 Station ID Source

**Station ID (`CTRL-01`) comes from:**
1. Environment variable: `NETWORKTESTER_STATION`
2. Config file: `~/.networktester/config.json` → `station_id`
3. Hostname fallback: First 8 chars of hostname
4. Default: `"STATION"`

---

## 18. Grading Criteria

### 18.1 Score Calculation

Each phase contributes to overall score (0-100):

| Phase | Weight | Pass Criteria | Score if Pass |
|-------|--------|---------------|---------------|
| LINK | 10% | Link established at expected speed | 10 |
| ERROR | 10% | Zero errors in baseline | 10 |
| LATENCY | 20% | Avg < 1ms, Max < 5ms | 20 (scaled) |
| TX | 20% | Throughput > 900 Mbps | 20 (scaled) |
| RX | 20% | Throughput > 900 Mbps | 20 (scaled) |
| STRESS | 10% | Combined > 1600 Mbps | 10 (scaled) |
| CHECK | 10% | Zero new errors | 10 |

**Scaled Scoring Example (Latency):**
- Target: 0.3ms avg
- Score = 20 × (target / actual) capped at 20
- 0.3ms → 20 points, 0.6ms → 10 points, >1ms → 0 points

### 18.2 Grade Thresholds

| Grade | Score Range | Overall Result |
|-------|-------------|----------------|
| A | 95-100 | PASS |
| B | 85-94 | PASS |
| C | 70-84 | PASS (marginal) |
| D | 50-69 | WARN |
| F | 0-49 | FAIL |

### 18.3 Automatic Fail Conditions

Regardless of score, grade is F if:
- Any phase status is FAIL
- Link lost during test
- Test aborted by user

---

## 19. Accessibility

### 19.1 Keyboard Navigation

| Key | Action |
|-----|--------|
| `Tab` | Move focus to next control |
| `Shift+Tab` | Move focus to previous control |
| `Arrow Left/Right` | Navigate between tabs |
| `Enter/Space` | Activate focused button/tab |

### 19.2 ARIA Labels

```python
ARIA_LABELS = {
    'tab-link': 'Link test tab, {status}',
    'tab-error': 'Error baseline tab, {status}',
    'tab-latency': 'Latency test tab, {status}',
    'tab-tx': 'TX throughput tab, {status}',
    'tab-rx': 'RX throughput tab, {status}',
    'tab-stress': 'Stress test tab, {status}',
    'tab-check': 'Error check tab, {status}',
    'tab-report': 'Test report tab',
    'btn-start': 'Start test',
    'btn-stop': 'Stop test',
    'btn-rerun': 'Re-run this test phase',
    'input-serial': 'Device serial number',
    'metrics-bar': 'Live test metrics',
}
```

### 19.3 Screen Reader Support

- All interactive elements have descriptive labels
- Status changes announced (e.g., "Latency test passed")
- Error messages announced immediately
- Progress percentage announced every 25%

### 19.4 Visual Accessibility

- Color contrast ratio ≥ 4.5:1 for text
- Status not conveyed by color alone (icons + colors)
- Focus indicators visible (2px cyan outline)
- No flashing content >3Hz

---

## 20. Test IDs Reference

Complete list of data-testid attributes:

```python
TEST_IDS = {
    # Tabs
    'tab-link': 'Tab button for Link phase',
    'tab-error': 'Tab button for Error phase',
    'tab-latency': 'Tab button for Latency phase',
    'tab-tx': 'Tab button for TX phase',
    'tab-rx': 'Tab button for RX phase',
    'tab-stress': 'Tab button for Stress phase',
    'tab-check': 'Tab button for Check phase',
    'tab-report': 'Tab button for Report phase',

    # Controls
    'btn-start': 'Start test button',
    'btn-stop': 'Stop test button',
    'btn-new': 'New test button',
    'btn-rerun': 'Re-run phase button',
    'btn-save': 'Save report button',
    'btn-upload': 'Upload report button',
    'btn-print': 'Print label button',
    'input-serial': 'Serial number input field',

    # Display
    'plot-area': 'Main plot display area',
    'stats-box': 'Stats overlay panel',
    'metrics-bar': 'Bottom metrics bar',
    'toast-error': 'Error notification toast',
    'toast-success': 'Success notification toast',

    # Metrics
    'metric-tx': 'TX throughput value',
    'metric-rx': 'RX throughput value',
    'metric-lat': 'Latency value',
    'metric-loss': 'Packet loss value',
    'metric-err': 'Error count value',
    'metric-time': 'Elapsed time value',
}
```
