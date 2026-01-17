# SOW-078: Results History Page Redesign

## Overview

Redesign the Results History page (`/results`) to use a multi-line card layout that surfaces key information at a glance. The current single-line row is cramped and doesn't effectively communicate test health or profile information.

## Problem Statement

Current issues with the Results History page:
1. **"Channels" column is misleading** - Shows segment pass/fail counts (✓39 ✗73), not channel counts
2. **No profile name shown** - Users can't see which test profile was used without clicking into details
3. **No peak throughput** - Key performance metric missing from list view
4. **Cramped single-row layout** - Hard to scan, information hierarchy unclear
5. **Pass/Fail badge not prominent** - Small badge on far right, easy to miss

## Solution

Implement a multi-line card layout (Design D4) with:
- Large left badge showing PASS/FAIL + health percentage
- Profile name as primary identifier
- Key metrics in a scannable row
- Renamed "Channels" to "Segments" for accuracy

## Design Specification

### Card Layout (D4)

```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│                                                                                      │
│  ┌──────────┐                                                                        │
│  │   PASS   │   Matrix Sweep                                  15 Jan 2026 14:32     │
│  │          │   ROBOT-001                                                            │
│  │   35%    │   ─────────────────────────────────────────────────────────────────   │
│  │ healthy  │   📊 Load  •  4 CH  •  5m 23s  •  380 Mbps peak                       │
│  └──────────┘                                                                        │
│                                                                                      │
└──────────────────────────────────────────────────────────────────────────────────────┘
```

### Badge States

| State | Background | Text |
|-------|------------|------|
| PASS | `bg-green-500` (#22c55e) | White |
| FAIL | `bg-red-500` (#ef4444) | White |
| N/A | `bg-gray-500` (#6b7280) | White |

### Health Percentage Calculation

```typescript
const healthPercent = Math.round(
  (ports_passed / (ports_passed + ports_failed)) * 100
) || 0;
```

## Requirements

### REQ-1: Multi-line Card Layout

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/ResultsIndex/index.tsx`

Each test row becomes a card with:
- Height: 100px
- Padding: 16px
- Border: 1px solid card-border
- Border-radius: 8px (rounded-lg)
- Hover: bg-gray-800/50

### REQ-2: Left Badge Component

```
┌──────────┐
│   PASS   │  ← 14px bold, uppercase
│          │
│   35%    │  ← 24px bold
│ healthy  │  ← 11px, opacity 70%
└──────────┘
```

Specifications:
- Width: 90px
- Height: 100% of card (minus padding)
- Border-radius: 8px
- Background: green-500 (pass), red-500 (fail), gray-500 (other)
- All text: white, centered

### REQ-3: Content Area Layout

```
Profile Name                                    Date Time
Asset ID
────────────────────────────────────────────────────────────
📊 Type  •  N CH  •  Duration  •  Peak Mbps
```

| Element | Style | Position |
|---------|-------|----------|
| Profile Name | 18px semibold, white | Top left |
| Asset ID | 14px regular, gray-300 | Below profile |
| Date/Time | 14px regular, gray-400 | Top right |
| Divider | 1px, gray-700 | Full width |
| Metrics row | 13px, gray-400 | Bottom, with • separators |

### REQ-4: Metrics Row Content

Display in order, separated by " • ":
1. Test type icon + label: `📊 Load` or `📡 Interference`
2. Channel count: `4 CH`
3. Duration: `5m 23s`
4. Peak throughput: `380 Mbps peak`

### REQ-5: Rename "Channels" to "Segments"

The health percentage replaces the old "Channels" column. The actual segment counts are still accessible:
- Shown in badge as percentage
- Tooltip on badge shows: "39 healthy / 112 total segments"

### REQ-6: Backend API Updates

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-backend/src/services/results_storage.py`

Add to `get_test_summaries()` response:

```python
{
    # Existing fields
    "id": 123,
    "test_type": "load",
    "started_at": "2026-01-15T14:32:00",
    "completed_at": "2026-01-15T14:37:23",
    "status": "completed",
    "overall_result": "pass",
    "duration_seconds": 323,
    "ports_tested": 112,
    "ports_passed": 39,
    "ports_failed": 73,
    "asset_id": "ROBOT-001",

    # NEW fields for SOW-078
    "profile_name": "Matrix Sweep",        # From config.profile_name or config.name
    "peak_throughput_mbps": 380.5,         # Max throughput from any segment
    "channels_active": 4,                  # Distinct channel count
}
```

### REQ-7: Extract Profile Name

**Location:** `results_storage.py` in `get_test_summaries()`

```python
# Extract profile name from config JSON
config = json.loads(row["config"]) if row["config"] else {}
profile_name = config.get("profile_name") or config.get("name") or None
```

### REQ-8: Calculate Peak Throughput

```python
# Get peak throughput from port_results
peak_result = conn.execute(
    """
    SELECT MAX(throughput_mbps) as peak
    FROM port_results
    WHERE test_run_id = ?
    """,
    (row["id"],)
).fetchone()
peak_throughput_mbps = peak_result["peak"] if peak_result else None
```

### REQ-9: Count Active Channels

```python
# Count distinct channels tested
channel_count = conn.execute(
    """
    SELECT COUNT(DISTINCT port_name) as count
    FROM port_results
    WHERE test_run_id = ?
    """,
    (row["id"],)
).fetchone()
channels_active = channel_count["count"] if channel_count else 0
```

### REQ-10: Frontend Interface Update

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/ResultsIndex/index.tsx`

Update `TestSummary` interface:

```typescript
interface TestSummary {
  id: number;
  test_type: string;
  started_at: string;
  completed_at?: string;
  status: string;
  overall_result: string;
  duration_seconds?: number;
  ports_tested: number;
  ports_passed: number;
  ports_failed: number;
  asset_id?: string;
  // NEW fields
  profile_name?: string;
  peak_throughput_mbps?: number;
  channels_active?: number;
}
```

### REQ-11: Edge Case Handling

| Scenario | Display |
|----------|---------|
| No profile name | Show "(No profile)" in gray-500 italic |
| No asset ID | Show "—" |
| No peak throughput | Omit from metrics row |
| 0 segments (ports_passed + ports_failed = 0) | Show "—" instead of "0%" |
| 100% healthy | Show "100%" with full green badge |
| 0% healthy | Show "0%" with full red badge |

### REQ-12: Test IDs

| Element | Test ID |
|---------|---------|
| Card row | `test-card-{id}` |
| Badge | `test-badge-{id}` |
| Profile name | `test-profile-{id}` |
| Asset ID | `test-asset-{id}` |

### REQ-13: Responsive Behavior

On narrower screens (< 800px):
- Stack date below asset ID instead of right-aligned
- Reduce badge width to 80px
- Reduce profile name font to 16px

## UI Mockups

### Pass State
```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│  ╔══════════╗                                                                        │
│  ║   PASS   ║   Matrix Sweep                                  15 Jan 2026 14:32     │
│  ║          ║   ROBOT-001                                                            │
│  ║   78%    ║   ─────────────────────────────────────────────────────────────────   │
│  ║ healthy  ║   📊 Load  •  4 CH  •  5m 23s  •  380 Mbps peak                       │
│  ╚══════════╝                                                                        │
└──────────────────────────────────────────────────────────────────────────────────────┘
  Green badge
```

### Fail State
```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│  ╔══════════╗                                                                        │
│  ║   FAIL   ║   Stress Test High Load                         14 Jan 2026 09:15     │
│  ║          ║   DRONE-042                                                            │
│  ║   12%    ║   ─────────────────────────────────────────────────────────────────   │
│  ║ healthy  ║   📊 Load  •  4 CH  •  30m 00s  •  125 Mbps peak                      │
│  ╚══════════╝                                                                        │
└──────────────────────────────────────────────────────────────────────────────────────┘
  Red badge
```

### Missing Data
```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│  ╔══════════╗                                                                        │
│  ║   PASS   ║   (No profile)                                  13 Jan 2026 16:45     │
│  ║          ║   —                                                                    │
│  ║   95%    ║   ─────────────────────────────────────────────────────────────────   │
│  ║ healthy  ║   📡 Interference  •  2 CH  •  10m 15s                                │
│  ╚══════════╝                                                                        │
└──────────────────────────────────────────────────────────────────────────────────────┘
  No profile, no asset, no peak throughput
```

## Files to Modify

| File | Changes |
|------|---------|
| `/packages/kiosk-backend/src/services/results_storage.py` | Add profile_name, peak_throughput_mbps, channels_active to summaries |
| `/packages/kiosk-ui/src/pages/ResultsIndex/index.tsx` | Complete redesign with card layout |

## Acceptance Criteria

### Backend
1. [ ] `GET /api/v1/history` returns `profile_name` field
2. [ ] `GET /api/v1/history` returns `peak_throughput_mbps` field
3. [ ] `GET /api/v1/history` returns `channels_active` field
4. [ ] Missing config gracefully returns null for profile_name
5. [ ] Tests with no port_results return 0 for channels_active

### Frontend
6. [ ] Card layout renders at 100px height
7. [ ] Left badge shows PASS/FAIL with correct color
8. [ ] Left badge shows health percentage
9. [ ] Profile name displayed prominently
10. [ ] Asset ID displayed below profile
11. [ ] Date/time aligned right
12. [ ] Metrics row shows type, channels, duration, peak
13. [ ] Missing profile shows "(No profile)" placeholder
14. [ ] Missing asset shows "—"
15. [ ] 0% and 100% edge cases display correctly
16. [ ] Cards are clickable (navigate to detail view)
17. [ ] Hover state visible

### Terminology
18. [ ] No references to "Channels" column (now "Segments" via health %)
19. [ ] Tooltip on badge shows segment counts

## Dependencies

- None (standalone improvement)

## Priority

Medium - UX improvement for results browsing.

## Estimated Complexity

- Backend: Low (3 additional queries in existing function)
- Frontend: Medium (complete layout rewrite)

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-15 | Claude | Initial SOW |
