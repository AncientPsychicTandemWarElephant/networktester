# SOW-077: Results Page Comprehensive Fixes

## Overview

Fix multiple issues with the Results History page and Test Results detail page, including layout problems, data display errors, terminology inconsistencies, and missing features.

## Problem Statement

The Results pages have numerous issues identified during user testing:

1. **Results History List:**
   - Duration column wraps to two lines
   - "Ports" column terminology confusing (shows "16/4" - unclear meaning)

2. **Test Results Detail:**
   - Text fields don't trigger on-screen keyboard on touchscreen
   - Aggregate Mbps calculation appears incorrect
   - Throughput over time X-axis shows "0:00" across all labels
   - Packet loss over time always shows zero
   - Latency over time always shows zero
   - Latency distribution shows no data
   - Failure analysis uses "ports" instead of "channels"
   - Event log shows "NaN:NaN" for timestamps
   - Device type custom value doesn't persist when clicking out
   - Print only prints first page

3. **Missing Features:**
   - No USB export functionality for CSV data dump

## Requirements

---

## PART 1: Results History List Fixes

### REQ-1: Fix Duration Column Layout

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/ResultsIndex/index.tsx`

**Problem:** Duration displays on two lines with "Duration" label overlapping (e.g., "18m" / "36s").

**Current (line 262-265):**
```tsx
<div className="w-[70px] text-center shrink-0">
  <div className="text-sm text-gray-400">Duration</div>
  <div className="font-medium">{formatDuration(test.duration_seconds)}</div>
</div>
```

**Solution:** Widen column and format duration on single line:

```tsx
<div className="w-[90px] text-center shrink-0">
  <div className="text-sm text-gray-400">Duration</div>
  <div className="font-medium whitespace-nowrap">{formatDuration(test.duration_seconds)}</div>
</div>
```

Also update `formatDuration` to be more compact:
```tsx
const formatDuration = (seconds?: number) => {
  if (!seconds) return '—';
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  if (mins === 0) return `${secs}s`;
  return `${mins}m${secs}s`;  // Remove space between m and s
};
```

### REQ-2: Rename "Ports" to "Channels" with Clear Format

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/ResultsIndex/index.tsx`

**Problem:** Column shows "Ports" with values like "16/4" which is confusing. The system tests **channels**, not ports.

**Current (line 274-282):**
```tsx
<div className="w-[70px] text-center shrink-0">
  <div className="text-sm text-gray-400">Ports</div>
  <div className="font-medium">
    <span className="text-green-400">{test.ports_passed}</span>
    {test.ports_failed > 0 && (
      <span className="text-red-400">/{test.ports_failed}</span>
    )}
  </div>
</div>
```

**Solution:** Rename to "Channels" and show format as "✓X / ✗Y":

```tsx
<div className="w-[100px] text-center shrink-0">
  <div className="text-sm text-gray-400">Channels</div>
  <div className="font-medium">
    <span className="text-green-400">✓{test.ports_passed}</span>
    {test.ports_failed > 0 && (
      <span className="text-red-400 ml-1">✗{test.ports_failed}</span>
    )}
  </div>
</div>
```

Also rename the backend response fields or create frontend aliases:
- `ports_tested` → treat as `channels_tested`
- `ports_passed` → treat as `channels_passed`
- `ports_failed` → treat as `channels_failed`

---

## PART 2: Test Results Detail Fixes

### REQ-3: Add On-Screen Keyboard Support for Text Fields

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/HeaderInfo.tsx`

**Problem:** On touchscreen devices, tapping text input fields doesn't open the virtual keyboard.

**Solution:** Add `inputMode` and `enterKeyHint` attributes to all input fields:

```tsx
<input
  type="text"
  inputMode="text"
  enterKeyHint="done"
  value={assetId}
  onChange={(e) => onAssetUpdate?.('asset_id', e.target.value)}
  onBlur={() => /* save on blur */}
  className="..."
/>
```

For the notes/textarea field:
```tsx
<textarea
  inputMode="text"
  enterKeyHint="done"
  value={notes}
  onChange={(e) => onAssetUpdate?.('notes', e.target.value)}
  onBlur={() => /* save on blur */}
  className="..."
/>
```

### REQ-4: Fix Aggregate Mbps Calculation

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/TestResults/index.tsx`

**Problem:** Aggregate Mbps doesn't seem correct.

**Current (line 218-219):**
```tsx
const portResults = testData?.port_results || [];
const aggregateMbps = portResults.reduce((sum, p) => sum + (p.throughput_mbps || 0), 0);
```

**Investigation needed:** Check if:
1. `port_results` array is populated correctly from API
2. `throughput_mbps` field exists and has correct values
3. Calculation should be average instead of sum

**Likely fix:** If showing per-channel, use average:
```tsx
const aggregateMbps = portResults.length > 0
  ? portResults.reduce((sum, p) => sum + (p.throughput_mbps || 0), 0) / portResults.length
  : 0;
```

Or if it should be total throughput, verify data source is correct.

### REQ-5: Fix Throughput Plot X-Axis Labels

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/ThroughputPlot.tsx`

**Problem:** X-axis shows "0:00" across all labels.

**Root cause:** Likely the `data` array timestamps are not being parsed correctly, or the time calculation returns 0.

**Investigation:** Check the `metrics_history` data structure:
```typescript
interface MetricsSample {
  timestamp_ms: number;  // Should be milliseconds from epoch or test start
  channels: Record<string, ChannelMetrics>;
}
```

**Fix:** Ensure time is calculated correctly from timestamp:
```tsx
// Convert timestamp_ms to seconds from test start
const testStartMs = data[0]?.timestamp_ms || 0;
const timeSeconds = (point.timestamp_ms - testStartMs) / 1000;
```

### REQ-6: Fix Packet Loss Plot Data

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/PacketLossPlot.tsx`

**Problem:** Always shows zero.

**Root cause:** Either:
1. `packet_loss_percent` field not being stored in metrics history
2. Field name mismatch between API and frontend
3. Data not being collected during test

**Solution:** Verify the metrics schema includes packet loss:
```typescript
interface ChannelMetrics {
  throughput_mbps: number;
  packet_loss_percent?: number;  // Ensure this exists
  retransmits?: number;
}
```

### REQ-7: Fix Latency Plot Data

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/LatencyPlot.tsx`

**Problem:** Always shows zero.

**Root cause:** Similar to packet loss - `latency_ms` field may not be collected or stored.

**Solution:** Verify metrics collection includes latency data from iperf3 output.

### REQ-8: Fix Latency Distribution Histogram

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/LatencyHistogram.tsx`

**Problem:** Shows no data.

**Root cause:** Depends on latency data being available (same as REQ-7).

### REQ-9: Change "Ports" to "Channels" in Failure Analysis

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/FailureAnalysisPanel.tsx`

**Current (line 41):**
```tsx
<h4 className="text-sm font-bold text-gray-400 mb-2">FAILED PORTS</h4>
```

**Also (line 46):**
```tsx
<span className="font-bold text-red-400">{f.port_name}</span>
```

**Solution:**
```tsx
<h4 className="text-sm font-bold text-gray-400 mb-2">FAILED CHANNELS</h4>
```

And rename `port_name` displays to show channel names:
```tsx
<span className="font-bold text-red-400">{f.port_name.replace(/^port/i, 'CH')}</span>
```

### REQ-10: Fix Event Log NaN:NaN Timestamps

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/EventLogPanel.tsx`

**Problem:** Shows "NaN:NaN" for all timestamps.

**Root cause:** `event.time` is undefined, null, or not a valid number.

**Current (line 46-48):**
```tsx
<span className="text-gray-500 shrink-0 w-[50px]">
  {formatMMSS(event.time)}
</span>
```

**Solution:** Add defensive check:
```tsx
<span className="text-gray-500 shrink-0 w-[50px]">
  {typeof event.time === 'number' && !isNaN(event.time)
    ? formatMMSS(event.time)
    : '—:——'}
</span>
```

Also check the event conversion in `TestResults/index.tsx` (line 236-243):
```tsx
const events = testData?.events?.map((e) => ({
  time: e.timestamp_ms / 1000,  // Ensure timestamp_ms exists
  // ...
})) || [];
```

Add null check:
```tsx
time: typeof e.timestamp_ms === 'number' ? e.timestamp_ms / 1000 : 0,
```

### REQ-11: Fix Device Type Custom Value Persistence

**Files:**
- `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/TestResults/index.tsx`
- `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/HeaderInfo.tsx`

**Problem:** When selecting "Custom" device type and typing a value, it doesn't persist when clicking away.

**Root cause:** The PATCH request may be failing, or `onBlur` handler isn't calling `updateAssetInfo`.

**Solution:** Ensure `onBlur` triggers save:
```tsx
<input
  type="text"
  value={customDeviceType}
  onChange={(e) => setCustomDeviceType(e.target.value)}
  onBlur={() => {
    if (customDeviceType.trim()) {
      onAssetUpdate?.('device_type', customDeviceType.trim());
    }
  }}
/>
```

Also verify the PATCH endpoint is working correctly and returning success.

### REQ-12: Fix Print to Include All Pages

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/styles/index.css` (print styles)

**Problem:** Print only shows first page.

**Root cause:** Missing print CSS for page breaks and overflow handling.

**Solution:** Add print-specific CSS:
```css
@media print {
  /* Allow content to flow across pages */
  html, body {
    height: auto !important;
    overflow: visible !important;
  }

  /* Main scrollable area should not clip */
  main {
    overflow: visible !important;
    height: auto !important;
  }

  /* Page breaks */
  .page-break-before {
    page-break-before: always;
  }

  .page-break-after {
    page-break-after: always;
  }

  /* Prevent awkward breaks inside elements */
  .bg-card {
    page-break-inside: avoid;
  }

  /* Hide footer during print */
  [data-print-hide] {
    display: none !important;
  }

  /* Ensure plots render at full size */
  canvas {
    max-width: 100% !important;
    height: auto !important;
  }
}
```

---

## PART 3: New Features

### REQ-13: USB Drive Detection

**Backend:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-backend/src/api/system.py` (add new endpoint)

Add endpoint to detect mounted USB drives:

```python
@router.get("/system/usb-drives")
async def get_usb_drives():
    """Detect mounted USB storage devices."""
    import subprocess
    import os

    drives = []

    # Check /media and /mnt for USB mounts
    for base_path in ['/media', '/mnt']:
        if not os.path.exists(base_path):
            continue
        for mount_point in os.listdir(base_path):
            full_path = os.path.join(base_path, mount_point)
            if os.path.ismount(full_path):
                # Get drive info
                try:
                    stat = os.statvfs(full_path)
                    total_gb = (stat.f_blocks * stat.f_frsize) / (1024**3)
                    free_gb = (stat.f_bavail * stat.f_frsize) / (1024**3)
                    drives.append({
                        'path': full_path,
                        'label': mount_point,
                        'total_gb': round(total_gb, 2),
                        'free_gb': round(free_gb, 2),
                    })
                except Exception:
                    pass

    # Also check lsblk for USB devices
    try:
        result = subprocess.run(
            ['lsblk', '-J', '-o', 'NAME,MOUNTPOINT,SIZE,TYPE,TRAN'],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            import json
            data = json.loads(result.stdout)
            for device in data.get('blockdevices', []):
                if device.get('tran') == 'usb' and device.get('mountpoint'):
                    # Add if not already found
                    mp = device['mountpoint']
                    if not any(d['path'] == mp for d in drives):
                        drives.append({
                            'path': mp,
                            'label': device['name'],
                            'size': device.get('size', 'Unknown'),
                        })
    except Exception:
        pass

    return {
        'drives': drives,
        'count': len(drives),
    }
```

### REQ-14: CSV Export to USB Endpoint

**Backend:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-backend/src/api/history.py` (add new endpoint)

Add endpoint to export test data as CSV to USB:

```python
@router.post("/history/{test_id}/export-usb")
async def export_to_usb(test_id: int, request: ExportRequest):
    """Export test results as CSV to USB drive."""
    import csv
    import os
    from datetime import datetime

    # Validate USB path exists and is writable
    usb_path = request.usb_path
    if not os.path.exists(usb_path) or not os.access(usb_path, os.W_OK):
        raise HTTPException(400, f"USB path not accessible: {usb_path}")

    # Fetch test data
    test = await get_test_by_id(test_id)
    if not test:
        raise HTTPException(404, f"Test {test_id} not found")

    # Generate filename
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    asset_id = test.get('asset_id', 'NoAsset').replace(' ', '_')
    filename = f"NetworkTest_{asset_id}_{timestamp}.csv"
    filepath = os.path.join(usb_path, filename)

    # Write CSV
    with open(filepath, 'w', newline='') as f:
        writer = csv.writer(f)

        # Header info
        writer.writerow(['Network Tester Export'])
        writer.writerow(['Test ID', test_id])
        writer.writerow(['Test Type', test.get('test_type')])
        writer.writerow(['Started', test.get('started_at')])
        writer.writerow(['Completed', test.get('completed_at')])
        writer.writerow(['Result', test.get('overall_result')])
        writer.writerow(['Asset ID', test.get('asset_id', '')])
        writer.writerow(['Device Type', test.get('device_type', '')])
        writer.writerow([])

        # Channel results
        writer.writerow(['Channel Results'])
        writer.writerow(['Channel', 'Result', 'Throughput (Mbps)', 'Packet Loss (%)', 'Latency (ms)'])
        for port in test.get('port_results', []):
            writer.writerow([
                port.get('port_name'),
                port.get('result'),
                port.get('throughput_mbps'),
                port.get('packet_loss_percent'),
                port.get('latency_ms'),
            ])
        writer.writerow([])

        # Metrics history (if available)
        metrics = test.get('metrics_history', [])
        if metrics:
            writer.writerow(['Metrics History'])
            # Dynamic headers based on channels
            channels = list(metrics[0].get('channels', {}).keys()) if metrics else []
            headers = ['Timestamp (ms)'] + [f'{ch} Mbps' for ch in channels]
            writer.writerow(headers)

            for sample in metrics:
                row = [sample.get('timestamp_ms')]
                for ch in channels:
                    ch_data = sample.get('channels', {}).get(ch, {})
                    row.append(ch_data.get('throughput_mbps', ''))
                writer.writerow(row)

    return {
        'success': True,
        'filename': filename,
        'path': filepath,
        'size_bytes': os.path.getsize(filepath),
    }
```

### REQ-15: USB Export Button in UI

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/TestResults/index.tsx`

Add button next to print button:

```tsx
// State for USB drives
const [usbDrives, setUsbDrives] = useState<Array<{path: string; label: string; free_gb?: number}>>([]);
const [showUsbMenu, setShowUsbMenu] = useState(false);
const [exporting, setExporting] = useState(false);

// Fetch USB drives when menu opens
const handleUsbExport = async () => {
  try {
    const response = await fetch(`${API_BASE}/system/usb-drives`);
    const data = await response.json();
    setUsbDrives(data.drives || []);
    setShowUsbMenu(true);
  } catch (err) {
    alert('Failed to detect USB drives');
  }
};

// Export to selected drive
const exportToUsb = async (usbPath: string) => {
  if (!testData?.id) return;
  setExporting(true);
  try {
    const response = await fetch(`${API_BASE}/history/${testData.id}/export-usb`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ usb_path: usbPath }),
    });
    const data = await response.json();
    if (data.success) {
      alert(`Exported to ${data.filename}`);
    } else {
      alert('Export failed');
    }
  } catch (err) {
    alert('Export failed: ' + (err instanceof Error ? err.message : 'Unknown error'));
  } finally {
    setExporting(false);
    setShowUsbMenu(false);
  }
};
```

**Button JSX:**
```tsx
{/* USB Export button */}
<button
  type="button"
  onClick={handleUsbExport}
  disabled={!testData?.id}
  className="w-[60px] h-[60px] rounded-xl font-bold text-2xl bg-gray-600 hover:bg-gray-500 btn-press flex items-center justify-center disabled:opacity-50"
  data-testid="export-usb-button"
  title="Export to USB"
>
  💾
</button>

{/* USB Drive Selection Popup */}
{showUsbMenu && (
  <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70">
    <div className="bg-card border border-card-border rounded-lg p-6 min-w-[300px]">
      <h3 className="font-bold text-lg mb-4">Select USB Drive</h3>
      {usbDrives.length === 0 ? (
        <p className="text-gray-400 mb-4">No USB drives detected</p>
      ) : (
        <div className="space-y-2 mb-4">
          {usbDrives.map((drive) => (
            <button
              key={drive.path}
              type="button"
              onClick={() => exportToUsb(drive.path)}
              disabled={exporting}
              className="w-full p-3 bg-gray-700 hover:bg-gray-600 rounded-lg text-left"
            >
              <div className="font-medium">{drive.label}</div>
              <div className="text-sm text-gray-400">
                {drive.free_gb ? `${drive.free_gb} GB free` : drive.path}
              </div>
            </button>
          ))}
        </div>
      )}
      <button
        type="button"
        onClick={() => setShowUsbMenu(false)}
        className="w-full py-2 bg-gray-600 hover:bg-gray-500 rounded-lg"
      >
        Cancel
      </button>
    </div>
  </div>
)}
```

---

## UI Mockup - Fixed Results History

**Before:**
```
┌─────────────────────────────────────────────────────────────────────────┐
│ 15/01/2026 12:56 pm │ Duration │ Asset: — │ Ports  │ FAIL │
│                     │ 18m      │          │ 16/4   │      │
│                     │ 36s      │          │        │      │
│                     │ Duration │          │        │      │
└─────────────────────────────────────────────────────────────────────────┘
```

**After:**
```
┌─────────────────────────────────────────────────────────────────────────┐
│ 📊 │ 15/01/2026 12:56 pm │ Duration │ Asset: — │ Channels │ FAIL │
│    │                     │ 18m36s   │          │ ✓16 ✗4   │      │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Acceptance Criteria

### Results History List
1. [ ] Duration displays on single line (e.g., "18m36s")
2. [ ] "Ports" column renamed to "Channels"
3. [ ] Channel format shows "✓X ✗Y" clearly

### Test Results Detail
4. [ ] Text fields open on-screen keyboard on touchscreen
5. [ ] Aggregate Mbps shows correct value
6. [ ] Throughput plot X-axis shows correct timestamps
7. [ ] Packet loss plot shows actual data (if collected)
8. [ ] Latency plot shows actual data (if collected)
9. [ ] Latency histogram shows distribution (if data available)
10. [ ] Failure analysis says "Channels" not "Ports"
11. [ ] Event log shows valid timestamps (no NaN:NaN)
12. [ ] Custom device type persists when clicking away
13. [ ] Print includes all pages (no content cutoff)

### USB Export
14. [ ] USB drive detection endpoint works
15. [ ] CSV export endpoint writes valid CSV
16. [ ] UI shows USB export button
17. [ ] USB drive selection popup appears
18. [ ] Export to USB completes successfully
19. [ ] Exported CSV contains all test data

---

## Files to Modify

### Frontend (kiosk-ui)

| File | Changes |
|------|---------|
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/ResultsIndex/index.tsx` | Fix duration format (lines 262-265), rename Ports to Channels (lines 274-282) |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/HeaderInfo.tsx` | Add inputMode for on-screen keyboard |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/TestResults/index.tsx` | Fix aggregate calculation (lines 218-219), add USB export UI, fix event conversion (lines 236-243) |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/ThroughputPlot.tsx` | Fix X-axis timestamp calculation |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/PacketLossPlot.tsx` | Verify data source, fix field name mapping |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/LatencyPlot.tsx` | Verify data source, fix field name mapping |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/LatencyHistogram.tsx` | Verify data source |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/FailureAnalysisPanel.tsx` | Rename "Ports" to "Channels" (lines 41, 46) |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/EventLogPanel.tsx` | Add NaN check for timestamps (lines 46-48) |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/styles/index.css` | Add print CSS for multi-page support |

### Backend (kiosk-backend) - Files to Create/Modify

| File | Action | Changes |
|------|--------|---------|
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-backend/src/api/system.py` | Modify | Add `/system/usb-drives` endpoint |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-backend/src/api/history.py` | Create | New file for `/history/{test_id}/export-usb` POST endpoint |

---

## Dependencies

- SOW-062: Results Page (existing implementation)

## Priority

High - Multiple user-facing issues affecting test reporting functionality.

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-15 | Claude | Initial SOW with all identified issues |
| 1.1 | 2026-01-15 | Claude | Audit fix: All file paths updated to full absolute paths with line number references where applicable |
