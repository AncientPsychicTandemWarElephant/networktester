# SOW-011: Results Storage & Export

## Overview

**Purpose:** Persist test results for historical analysis, enable export to external formats, and provide a browsable test history interface.

**Location:** Kiosk Pi (10.42.0.50)

**Related:** SOW-015 (Data Architecture) defines the underlying database schema and retention policies.

## Requirements

### Functional Requirements

1. **Test History Storage**
   - All test results automatically saved
   - Metadata stored (test type, config, timestamps)
   - Results queryable by date, type, result
   - Full details retrievable

2. **Export Formats**
   - JSON export (full data)
   - CSV export (summary data)
   - USB stick export option
   - Email export (future)

3. **Test History Browser**
   - List of all past tests
   - Filter by type, date range, result
   - View details of any test
   - Compare multiple tests (future)

4. **Storage Management**
   - View storage usage
   - Manual purge option
   - Retention policy display
   - See SOW-015 for retention implementation

### Non-Functional Requirements

| Requirement | Target | Measurement |
|-------------|--------|-------------|
| Save Time | < 500ms | After test completion |
| Query Time | < 100ms | List retrieval |
| Export Generation | < 2s | For 30-day data |
| USB Detection | < 1s | After insertion |
| History Page Load | < 500ms | Initial render |

## Data Architecture Reference

See **SOW-015: Data Architecture & Schema** for:
- Database schema definitions
- Table structures and relationships
- Data retention policies
- Connection loss recovery
- Real-time streaming architecture

## Export Specifications

### JSON Export Format

```json
{
  "export_metadata": {
    "export_date": "2024-01-07T10:30:00Z",
    "export_version": "1.0",
    "kiosk_id": "networktester-kiosk-01",
    "date_range": {
      "start": "2024-01-01T00:00:00Z",
      "end": "2024-01-07T23:59:59Z"
    },
    "test_count": 47
  },
  "tests": [
    {
      "id": 123,
      "test_type": "production",
      "started_at": "2024-01-07T10:15:00Z",
      "completed_at": "2024-01-07T10:16:12Z",
      "status": "completed",
      "overall_result": "pass",
      "config": {
        "test_duration_seconds": 10,
        "throughput_threshold_mbps": 900,
        "ports_to_test": ["tether", "port1", "port2", "port3", "port4", "port5"]
      },
      "port_results": [
        {
          "port_name": "tether",
          "link_status": "up",
          "speed_gbps": 1.0,
          "throughput_mbps": 946.2,
          "result": "pass",
          "tested_at": "2024-01-07T10:15:12Z"
        }
        // ... more ports
      ]
    }
    // ... more tests
  ]
}
```

### CSV Export Format

```csv
test_id,test_type,started_at,completed_at,status,overall_result,ports_tested,ports_passed,ports_failed
123,production,2024-01-07T10:15:00Z,2024-01-07T10:16:12Z,completed,pass,6,6,0
124,load,2024-01-07T11:00:00Z,2024-01-07T11:02:30Z,completed,pass,5,5,0
125,network_scan,2024-01-07T11:15:00Z,2024-01-07T11:15:05Z,completed,pass,14,12,2
```

### Export API Endpoints

```python
# routes/export.py

@router.get("/api/v1/export/json")
async def export_json(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    test_type: Optional[str] = None
):
    """Export test results as JSON."""
    tests = await get_tests(start_date, end_date, test_type)
    return {
        "export_metadata": build_metadata(tests, start_date, end_date),
        "tests": tests
    }

@router.get("/api/v1/export/csv")
async def export_csv(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    test_type: Optional[str] = None
):
    """Export test results as CSV."""
    tests = await get_tests(start_date, end_date, test_type)
    csv_content = generate_csv(tests)
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=tests_{date.today()}.csv"}
    )
```

## USB Export

### USB Detection

```python
# services/usb_export.py

import pyudev
import asyncio

class USBExportService:
    """Monitor for USB drives and handle export."""

    def __init__(self):
        self.context = pyudev.Context()
        self.monitor = pyudev.Monitor.from_netlink(self.context)
        self.monitor.filter_by(subsystem='block', device_type='partition')

    async def watch_for_usb(self):
        """Watch for USB drive insertion."""
        for device in iter(self.monitor.poll, None):
            if device.action == 'add' and self._is_usb_drive(device):
                mount_point = await self._mount_drive(device)
                yield USBDriveEvent(
                    action='inserted',
                    device_path=device.device_node,
                    mount_point=mount_point
                )
            elif device.action == 'remove':
                yield USBDriveEvent(action='removed', device_path=device.device_node)

    def _is_usb_drive(self, device) -> bool:
        """Check if device is a USB mass storage device."""
        parent = device.find_parent(subsystem='usb', device_type='usb_device')
        return parent is not None

    async def export_to_usb(self, mount_point: str, format: str = 'json'):
        """Export data to mounted USB drive."""
        filename = f"networktester_export_{datetime.now():%Y%m%d_%H%M%S}.{format}"
        filepath = os.path.join(mount_point, filename)

        if format == 'json':
            data = await generate_json_export()
            with open(filepath, 'w') as f:
                json.dump(data, f, indent=2)
        elif format == 'csv':
            data = await generate_csv_export()
            with open(filepath, 'w') as f:
                f.write(data)

        return filepath
```

### USB Export UI Flow

```
1. User inserts USB drive
2. System detects drive, shows notification
3. Export dialog appears:
   - Date range selector
   - Format selector (JSON/CSV/Both)
   - Export button
4. Progress indicator during export
5. Success notification with file name
6. Safe removal prompt
```

## Test History Browser

### History Screen Layout

```
┌────────────────────────────────────────────────────────────────────────────────────────────────┐
│  ◄ BACK                            TEST HISTORY                         Agent: ● CONNECTED    │
│══════════════════════════════════════════════════════════════════════════════════════════════════│
│                                                                                                │
│   ┌──────────────────────────────────────────────────────────────────────────────────────────┐ │
│   │  FILTERS:  [All Types ▼]  [Last 7 Days ▼]  [All Results ▼]       [ 🔍 Search ]         │ │
│   └──────────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                                │
│   ┌──────────────────────────────────────────────────────────────────────────────────────────┐ │
│   │  DATE/TIME          │    TYPE      │  DURATION  │   RESULT   │   DETAILS                │ │
│   ├─────────────────────┼──────────────┼────────────┼────────────┼──────────────────────────┤ │
│   │  Jan 7, 10:15 AM    │  Production  │   1m 12s   │   ✓ PASS   │   6/6 ports passed       │ │
│   │  Jan 7, 11:00 AM    │  Load Test   │   2m 30s   │   ✓ PASS   │   2.84 Gbps aggregate    │ │
│   │  Jan 7, 11:15 AM    │  Network     │      5s    │   ◐ PARTIAL│   12/14 devices online   │ │
│   │  Jan 6, 09:30 AM    │  Production  │   1m 08s   │   ✗ FAIL   │   Port 3 failed          │ │
│   │  Jan 6, 10:45 AM    │  Interference│  12m 45s   │   ✓ PASS   │   25% headroom           │ │
│   │  ...                │  ...         │   ...      │   ...      │   ...                    │ │
│   └──────────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                                │
│   Showing 47 tests  •  Page 1 of 3      [ ◄ Prev ]  [ 1 ] [ 2 ] [ 3 ]  [ Next ► ]             │
│                                                                                                │
│────────────────────────────────────────────────────────────────────────────────────────────────│
│                                                                                                │
│      ┌─────────────────────────┐   ┌─────────────────────────┐   ┌─────────────────────────┐  │
│      │                         │   │                         │   │                         │  │
│      │     VIEW SELECTED       │   │     EXPORT DATA         │   │     CLEAR FILTERS       │  │
│      │                         │   │                         │   │                         │  │
│      └─────────────────────────┘   └─────────────────────────┘   └─────────────────────────┘  │
│                                                                                                │
└────────────────────────────────────────────────────────────────────────────────────────────────┘
```

### Filter Options

| Filter | Options |
|--------|---------|
| Type | All, Production, Load Test, Network Scan, Interference |
| Date Range | Today, Last 7 Days, Last 30 Days, Custom Range |
| Result | All, Pass Only, Fail Only |

### Test Detail View

```
┌────────────────────────────────────────────────────────────────────────────────────────────────┐
│  ◄ BACK                       PRODUCTION TEST #123                                            │
│══════════════════════════════════════════════════════════════════════════════════════════════════│
│                                                                                                │
│   ┌──────────────────────────────────────────────────────────────────────────────────────────┐ │
│   │  DATE: Jan 7, 2024 10:15 AM               DURATION: 1m 12s                               │ │
│   │  RESULT: ✓ PASS                           PORTS: 6/6 passed                              │ │
│   └──────────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                                │
│   ┌──────────────────────────────────────────────────────────────────────────────────────────┐ │
│   │  PORT RESULTS                                                                            │ │
│   ├──────────────────────────────────────────────────────────────────────────────────────────┤ │
│   │  PORT      │  LINK   │  SPEED    │  THROUGHPUT  │  RESULT                                │ │
│   ├────────────┼─────────┼───────────┼──────────────┼────────────────────────────────────────┤ │
│   │  Tether    │   UP    │  1 Gbps   │   946 Mbps   │  ✓ PASS                                │ │
│   │  Port 1    │   UP    │  1 Gbps   │   943 Mbps   │  ✓ PASS                                │ │
│   │  Port 2    │   UP    │  1 Gbps   │   941 Mbps   │  ✓ PASS                                │ │
│   │  Port 3    │   UP    │  1 Gbps   │   938 Mbps   │  ✓ PASS                                │ │
│   │  Port 4    │   UP    │  1 Gbps   │   940 Mbps   │  ✓ PASS                                │ │
│   │  Port 5    │   UP    │  1 Gbps   │   942 Mbps   │  ✓ PASS                                │ │
│   └──────────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                                │
│   ┌──────────────────────────────────────────────────────────────────────────────────────────┐ │
│   │  TEST CONFIGURATION                                                                      │ │
│   │  Duration: 10s per port  •  Threshold: 900 Mbps  •  Streams: 1                           │ │
│   └──────────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                                │
│────────────────────────────────────────────────────────────────────────────────────────────────│
│      ┌─────────────────────────┐   ┌─────────────────────────┐   ┌─────────────────────────┐  │
│      │     EXPORT THIS         │   │     RE-RUN TEST         │   │        BACK             │  │
│      └─────────────────────────┘   └─────────────────────────┘   └─────────────────────────┘  │
└────────────────────────────────────────────────────────────────────────────────────────────────┘
```

## Storage Management UI

### Storage Panel (in Settings)

```
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│  STORAGE MANAGEMENT                                                                          │
│  ────────────────────────────────────────────────────────────────────────────────────────    │
│                                                                                              │
│  Database Size:  127.4 MB / 500 MB  (25.5%)                                                 │
│  ██████████████████░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░        │
│                                                                                              │
│  Total Tests:    347                                                                         │
│  Oldest Test:    Dec 1, 2023                                                                │
│  Newest Test:    Jan 7, 2024                                                                │
│                                                                                              │
│  Retention:      30 days (auto-cleanup enabled)                                             │
│  Next Cleanup:   Jan 8, 2024 03:00 AM                                                       │
│                                                                                              │
│  ┌─────────────────────────┐   ┌─────────────────────────┐                                  │
│  │    CHANGE RETENTION     │   │    PURGE OLD DATA       │                                  │
│  └─────────────────────────┘   └─────────────────────────┘                                  │
│                                                                                              │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

## Component Structure

```
packages/kiosk-ui/
└── src/
    ├── pages/
    │   ├── TestHistory/
    │   │   ├── index.tsx              # History list
    │   │   └── [id].tsx               # Test detail view
    │   └── Settings/
    │       └── StoragePanel.tsx       # Storage management
    ├── components/
    │   ├── TestHistory/
    │   │   ├── TestTable.tsx          # History table
    │   │   ├── FilterBar.tsx          # Filter controls
    │   │   ├── Pagination.tsx
    │   │   └── ExportDialog.tsx
    │   └── common/
    │       └── DateRangePicker.tsx
    ├── hooks/
    │   ├── useTestHistory.ts          # Query and filter
    │   └── useUSBExport.ts            # USB detection
    └── api/
        ├── history.ts                 # History endpoints
        └── export.ts                  # Export endpoints
```

## Acceptance Criteria

### Must Have
- [ ] All test results automatically saved
- [ ] Test history list with filters
- [ ] View test details
- [ ] JSON export functionality
- [ ] CSV export functionality

### Should Have
- [ ] USB drive export
- [ ] Pagination for large history
- [ ] Storage usage display
- [ ] Manual purge option

### Could Have
- [ ] Email export
- [ ] Compare multiple tests
- [ ] PDF report generation
- [ ] Historical charts/trends

## Estimated Effort

- History list UI: 2 hours
- Test detail view: 1.5 hours
- Filter system: 1 hour
- Export functionality: 2 hours
- USB export: 1.5 hours
- Storage management: 1 hour
- Testing: 1 hour

**Total: ~10 hours**
