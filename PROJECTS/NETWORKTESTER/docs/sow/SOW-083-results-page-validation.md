# SOW-083: Results Page Testing & Validation Plan

## Overview

Define a comprehensive testing checklist for the Results Page improvements implemented in SOW-079. This ensures all features work correctly before considering the work complete.

## Problem Statement

SOW-079 implemented many features across the Results Page:
- Custom fields (device_type, asset_id, notes)
- Segment Results Panel
- Throughput plots
- Export functionality
- Print preview

Without a formal validation plan, bugs can slip through (e.g., device_type field wasn't saving correctly). This SOW defines the test cases needed to verify everything works.

---

## Requirements

### REQ-1: Backend API Validation

**Manual Test: Custom Fields Save/Load**

Run these curl commands to verify the backend correctly saves and retrieves custom fields:

```bash
# 1. Get a test run ID from history (note: response is paginated with "tests" array)
curl -s http://localhost:3001/api/v1/history | jq '.tests[0].id'

# 2. PATCH to update custom fields (replace {id} with actual ID)
# Valid device_type values: "BRIX Module (4-port)", "BRIX Module (8-port)",
#                           "Fiber Tether", "Network Switch", "Custom"
curl -X PATCH http://localhost:3001/api/v1/history/{id} \
  -H "Content-Type: application/json" \
  -d '{"device_type": "Custom", "asset_id": "ARG-001", "notes": "Test validation"}'

# Note: PATCH returns {"updated": true}, not the saved fields

# 3. GET to verify fields saved
curl -s http://localhost:3001/api/v1/history/{id} | jq '{device_type, asset_id, notes}'

# Expected output:
# {
#   "device_type": "Custom",
#   "asset_id": "ARG-001",
#   "notes": "Test validation"
# }
```

**Acceptance Criteria:**
- [ ] PATCH returns 200 OK
- [ ] GET returns the saved `device_type` value
- [ ] GET returns the saved `asset_id` value
- [ ] GET returns the saved `notes` value

### REQ-2: Database Schema Validation

**Manual Test: Verify Column Exists**

```bash
# SSH to Pi and check database schema
# Note: Database is at /var/lib/networktester/results.db
ssh ntrevean@10.0.0.40 "sqlite3 /var/lib/networktester/results.db '.schema test_runs'"

# Expected: Should include device_type column
# CREATE TABLE test_runs (
#   ...
#   device_type TEXT,
#   asset_id TEXT,
#   notes TEXT,
#   ...
# );
```

**Acceptance Criteria:**
- [ ] `test_runs` table has `device_type` column
- [ ] `test_runs` table has `asset_id` column
- [ ] `test_runs` table has `notes` column

### REQ-3: UI Rendering Validation

**Manual Test: Plots Render Correctly**

1. Run a load test with multiple events (3+ segments)
2. Navigate to Test Results page
3. Verify each plot section

**Acceptance Criteria:**
- [ ] Throughput plot shows data points (not blank)
- [ ] Packet loss plot renders (if applicable)
- [ ] Latency plot renders (if applicable)
- [ ] No JavaScript console errors

### REQ-4: Duration Display Validation

**Manual Test: Duration Formatting**

| Test Duration | Expected Display |
|---------------|------------------|
| 30 seconds | `0:30` |
| 90 seconds | `1:30` |
| 5 minutes | `5:00` |
| 65 minutes | `65:00` or `1:05:00` |

**Acceptance Criteria:**
- [ ] Duration under 1 minute displays correctly (e.g., `0:30`)
- [ ] Duration over 1 minute displays correctly (e.g., `1:30`)
- [ ] Duration over 1 hour displays correctly

### REQ-5: Segment Results Panel Validation

**Manual Test: Multi-Segment Display**

1. Create a profile with 10+ events
2. Run the test
3. Navigate to Results page

**Acceptance Criteria:**
- [ ] All segments display in the panel
- [ ] Segment names show correctly
- [ ] Time ranges show in M:SS format
- [ ] Pass/fail status per channel is visible
- [ ] Panel scrolls smoothly with 20+ segments
- [ ] Aggregate throughput shows for multi-channel segments

### REQ-6: Throughput Statistics Validation

**Manual Test: Min/Max/Avg Calculation**

Review the MetricsCards or summary section.

**Acceptance Criteria:**
- [ ] Min throughput excludes zero values (startup/teardown)
- [ ] Max throughput reflects actual peak
- [ ] Avg throughput calculated correctly
- [ ] Values display with 1 decimal place

### REQ-7: Print Preview Validation

**Manual Test: Print Layout**

1. Navigate to Results page
2. Press Ctrl+P or use Print button
3. Check print preview

**Acceptance Criteria:**
- [ ] All content visible (no blank sections)
- [ ] Plots render in print view
- [ ] Header info (device type, asset ID) shows
- [ ] Page breaks at logical points
- [ ] No overlapping elements

### REQ-8: Export Menu Validation

**Manual Test: Kiosk vs Remote Browser**

| Context | Expected Behavior |
|---------|-------------------|
| Kiosk (localhost) | USB Save + Print/PDF only |
| Remote (10.0.0.40) | USB Save + Print/PDF + Download JSON + Download CSV |

**Acceptance Criteria:**
- [ ] Export menu opens (click export button)
- [ ] Menu closes when clicking outside
- [ ] On kiosk: Only USB and Print options visible
- [ ] On remote: Download JSON option visible
- [ ] On remote: Download CSV option visible
- [ ] JSON download creates valid file
- [ ] CSV download creates valid file with headers
- [ ] Filename includes asset_id and date

### REQ-9: Error Handling Validation

**Manual Test: Edge Cases**

**Acceptance Criteria:**
- [ ] Empty test result (no data) shows appropriate message
- [ ] Results page handles missing device_type gracefully
- [ ] Results page handles missing metrics_history gracefully
- [ ] Back button returns to correct previous page

---

## Test Execution Checklist

Use this checklist when validating the Results Page:

```
RESULTS PAGE VALIDATION CHECKLIST
=================================
Date: ____________
Tester: ____________
Build Version: ____________

BACKEND API
[ ] PATCH saves device_type
[ ] PATCH saves asset_id
[ ] PATCH saves notes
[ ] GET returns saved fields

DATABASE
[ ] device_type column exists
[ ] asset_id column exists
[ ] notes column exists

UI RENDERING
[ ] Throughput plot renders
[ ] Segment panel displays
[ ] Duration format correct
[ ] No console errors

SEGMENT PANEL
[ ] Shows all segments
[ ] Correct time ranges
[ ] Pass/fail indicators
[ ] Scrolls with 20+ segments

STATISTICS
[ ] Min excludes zeros
[ ] Max is accurate
[ ] Avg calculated correctly

PRINT
[ ] All content visible
[ ] Plots render
[ ] No blank sections

EXPORT (Remote Browser)
[ ] Menu opens/closes
[ ] JSON download works
[ ] CSV download works
[ ] Correct filename format

OVERALL RESULT: [ ] PASS  [ ] FAIL

Notes:
_________________________________
_________________________________
```

---

## Test Data Setup

### Create Test Profile with Many Segments

To test the Segment Results Panel with many segments:

```json
{
  "name": "Validation Profile",
  "events": [
    { "time": 0, "name": "Baseline", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidth": 100}] },
    { "time": 10, "name": "Ramp 25%", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidth": 250}] },
    { "time": 20, "name": "Ramp 50%", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidth": 500}] },
    { "time": 30, "name": "Ramp 75%", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidth": 750}] },
    { "time": 40, "name": "Max Load", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidth": "MAX"}] },
    { "time": 50, "name": "Add Video", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidth": 500}, {"channel": "CH 2", "trafficType": "video-4k-30fps"}] },
    { "time": 60, "name": "Add Lidar", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidth": 400}, {"channel": "CH 2", "trafficType": "video-4k-30fps"}, {"channel": "CH 3", "trafficType": "lidar-mid360"}] },
    { "time": 70, "name": "Add RS485", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidth": 300}, {"channel": "CH 2", "trafficType": "video-4k-30fps"}, {"channel": "CH 3", "trafficType": "lidar-mid360"}, {"channel": "CH 4", "trafficType": "rs485"}] },
    { "time": 80, "name": "Stress", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidth": "MAX"}, {"channel": "CH 2", "trafficType": "video-4k-30fps"}, {"channel": "CH 3", "trafficType": "lidar-mid360"}, {"channel": "CH 4", "trafficType": "rs485"}] },
    { "time": 90, "name": "Recovery", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp", "bandwidth": 100}] }
  ],
  "duration": 100
}
```

---

## Files to Reference

| File | Purpose |
|------|---------|
| `packages/kiosk-backend/src/routes/history.py` | PATCH/GET endpoints for custom fields |
| `packages/kiosk-backend/src/services/results_storage.py` | Database operations and valid device types |
| `packages/kiosk-ui/src/pages/TestResults/index.tsx` | Main results page |
| `packages/kiosk-ui/src/components/TestResults/SegmentResultsPanel.tsx` | Segment display |
| `packages/kiosk-ui/src/components/TestResults/ExportMenu.tsx` | Export functionality |

---

## Priority

Medium - Validation ensures implemented features work correctly.

## Dependencies

- SOW-079 (Results Page Improvements) - Must be implemented first

## Estimated Effort

1-2 hours (manual testing)

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-16 | Claude | Initial SOW - extracted from SOW-079 Part L |
| 1.1 | 2026-01-16 | Claude | Fixed curl command for paginated history response (.tests[0].id), used valid device_type value ("Custom"), fixed database path (/var/lib/networktester/results.db), fixed file path (routes/history.py not api/history.py) |
