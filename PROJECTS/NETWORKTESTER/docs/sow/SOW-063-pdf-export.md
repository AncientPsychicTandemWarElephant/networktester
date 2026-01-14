# SOW-063: PDF Export

## Overview

**Status**: DRAFT
**Priority**: MEDIUM
**Estimated Complexity**: Low-Medium
**Affected Components**: Frontend (print styles, export button), Future: Backend (Puppeteer)
**Dependencies**: SOW-062 (Results Page Redesign)

## Problem Statement

Users need to generate PDF reports from test results for:
- Archiving test records
- Sharing with colleagues/customers
- Printing physical copies
- Compliance documentation

Currently there is no PDF export capability - only JSON/CSV export to USB.

## Proposed Solution

**Phase 1 (this SOW)**: Browser-based print-to-PDF
- Add `@media print` stylesheet to Results page
- "Export PDF" button triggers `window.print()`
- User saves via browser print dialog (Chromium's built-in Save as PDF)
- Zero server dependencies, works immediately

**Phase 2 (future SOW-064)**: Server-side Puppeteer for direct USB export
- Headless browser renders page and saves PDF directly to USB
- No user interaction required beyond button click

## Requirements

### REQ-1: Print Stylesheet

Create comprehensive `@media print` styles that:

```css
@media print {
  /* Page setup */
  @page {
    size: A4 portrait;
    margin: 15mm;
  }

  /* Hide interactive elements */
  .footer-buttons,
  .back-button,
  .edit-icon,
  .dropdown-arrow,
  .export-button,
  [data-print-hide] {
    display: none !important;
  }

  /* Show print-only elements */
  [data-print-only] {
    display: block !important;
  }

  /* Ensure colors print */
  * {
    -webkit-print-color-adjust: exact !important;
    print-color-adjust: exact !important;
  }

  /* PASS/FAIL banner colors */
  .pass-banner {
    background-color: #22c55e !important;
    color: white !important;
  }
  .fail-banner {
    background-color: #ef4444 !important;
    color: white !important;
  }

  /* Page break control */
  .section-header { page-break-after: avoid; }
  .plot-container { page-break-inside: avoid; }
  .port-table { page-break-inside: avoid; }
  .failure-analysis { page-break-before: auto; }
  .event-log { page-break-before: auto; }

  /* Reset dark theme for print */
  body {
    background: white !important;
    color: black !important;
  }
  .card, .panel, .section {
    background: white !important;
    border: 1px solid #e5e7eb !important;
  }

  /* Ensure full width */
  .content-container {
    width: 100% !important;
    max-width: none !important;
    padding: 0 !important;
  }

  /* Scale plots appropriately */
  .plot-container svg {
    width: 100% !important;
    height: auto !important;
  }
}
```

### REQ-2: Print Header (Print-Only)

Add a header that only appears in print:

```
┌─────────────────────────────────────────────────────────────────┐
│ NETWORKTESTER REPORT                                            │
│ Generated: 2026-01-14 15:30:00                                  │
│ Asset: ROV-042 | Device: BRIX Module (4-port)                   │
└─────────────────────────────────────────────────────────────────┘
```

Implementation:
```tsx
<div data-print-only className="print-header hidden print:block">
  <h1>NETWORKTESTER REPORT</h1>
  <p>Generated: {new Date().toISOString()}</p>
  <p>Asset: {assetId} | Device: {deviceType}</p>
</div>
```

### REQ-3: Print Footer (Print-Only)

Add a footer that only appears in print:

```
┌─────────────────────────────────────────────────────────────────┐
│ Session: {session_id}                            Page {n} of {m}│
└─────────────────────────────────────────────────────────────────┘
```

Note: Page numbers require CSS `@page` counter support or may need Puppeteer for accurate page numbering.

### REQ-4: Export PDF Button

Add button to Results page footer:

```tsx
<button
  onClick={() => window.print()}
  className="export-pdf-button"
  data-testid="export-pdf-button"
>
  Export PDF
</button>
```

Button styling:
- Same size as other footer buttons (160px × 60px)
- Distinct color (e.g., blue or gray)
- Icon: printer or document icon

### REQ-5: Chart Print Compatibility

Ensure all 4 main chart types plus traffic-specific metrics render correctly when printed:

| Chart | Technology | Print Compatibility |
|-------|------------|---------------------|
| Throughput Over Time | recharts (SVG) | ✓ Native SVG prints well |
| Packet Loss Over Time | recharts (SVG) | ✓ Native SVG prints well |
| Latency Over Time | recharts (SVG) | ✓ Native SVG prints well |
| Latency Histogram | recharts (SVG) | ✓ Native SVG prints well |

Traffic-specific metrics (VideoMetrics, LidarMetrics, Rs485Metrics) should also print correctly.

Requirements:
- All chart colors must use `-webkit-print-color-adjust: exact`
- Chart legends must be visible
- Axis labels must be legible (minimum 10pt font)
- Grid lines should be light gray for print

### REQ-6: Event Timeline Print Styling

The visual event timeline must print correctly:
- Channel bars visible with distinct colors
- Event markers (▲ ⚠ ✗) visible
- Legend visible
- Time axis labels legible

### REQ-7: Table Print Styling

Port Details table must print correctly:
- Borders visible
- Header row distinct (bold or shaded)
- PASS/FAIL status colors visible
- Alternating row colors (optional, subtle)

### REQ-8: File Naming Convention

When user saves PDF via browser dialog, suggest filename:
```
NetworkTester_{AssetID}_{Date}.pdf
```

Example: `NetworkTester_ROV-042_2026-01-14.pdf`

Implementation: Set document title before print:
```tsx
const handleExportPdf = () => {
  const originalTitle = document.title;
  const filename = `NetworkTester_${assetId || 'Report'}_${formatDate(new Date())}`;
  document.title = filename;
  window.print();
  document.title = originalTitle;
};
```

### REQ-9: Print Preview Considerations

Chromium kiosk mode may have limited print dialog. Test:
- Does Ctrl+P work in kiosk mode?
- Does "Save as PDF" option appear?
- Can user select destination (file location)?

Fallback if kiosk mode restricts print:
- May need to open print in new window
- Or use Puppeteer approach (SOW-064)

## Implementation Plan

### Phase 1: Print Stylesheet

| Step | Task | Files |
|------|------|-------|
| 1.1 | Add @media print rules to main stylesheet | `src/index.css` |
| 1.2 | Ensure print styles are loaded via Tailwind config | `tailwind.config.js` |
| 1.3 | Add `data-print-hide` to interactive elements | Various components |
| 1.4 | Add print header component (hidden on screen) | `TestResults/PrintHeader.tsx` |
| 1.5 | Add print footer component (hidden on screen) | `TestResults/PrintFooter.tsx` |

### Phase 2: Export Button

| Step | Task | Files |
|------|------|-------|
| 2.1 | Add Export PDF button to Results footer | `pages/TestResults/index.tsx` |
| 2.2 | Implement handleExportPdf with title change | `pages/TestResults/index.tsx` |

### Phase 3: Chart Optimization

| Step | Task | Files |
|------|------|-------|
| 3.1 | Test all 4 chart types print correctly | Manual testing |
| 3.2 | Add print-specific styling to charts if needed | `src/index.css` |
| 3.3 | Ensure chart legends print | Chart components |

### Phase 4: Testing

| Step | Task | Files |
|------|------|-------|
| 4.1 | Test on Chromium kiosk mode | On Pi hardware |
| 4.2 | Test all chart types | Generate test data |
| 4.3 | Test PASS and FAIL reports | Both scenarios |
| 4.4 | Verify A4 page breaks work correctly | Multi-page reports |

## Print Layout Specification

```
┌─────────────────────────────────────────────────────────────────┐
│                    NETWORKTESTER REPORT                         │
│ Generated: 2026-01-14 15:30:00                                  │
│ Asset: ROV-042 | Device: BRIX Module (4-port)                   │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│   ██████╗  █████╗ ███████╗███████╗                             │
│   ██████╔╝███████║███████╗███████╗                             │
│   (Green or Red background)                                     │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│   Test: Production Test    Date: 2026-01-14 15:23:45           │
│   Duration: 2m 30s                                              │
│                                                                 │
│   ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐         │
│   │   4/4    │ │  3.8     │ │  0.0%    │ │  1.2ms   │         │
│   │  Ports   │ │  Gbps    │ │  Loss    │ │ Latency  │         │
│   └──────────┘ └──────────┘ └──────────┘ └──────────┘         │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│   EVENT TIMELINE                                                │
│   [Visual timeline graphic]                                     │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│   THROUGHPUT OVER TIME                                          │
│   [Line chart - full width]                                     │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│   PORT DETAILS                                                  │
│   ┌────────────────────────────────────────────────────────┐   │
│   │ PORT  STATUS  LINK     THROUGHPUT  LOSS   TRAFFIC     │   │
│   │ CH 1  ✓ PASS  1 Gbps   955 Mbps    0.00%  Bulk TCP    │   │
│   │ CH 2  ✓ PASS  1 Gbps   948 Mbps    0.01%  Video 4K60  │   │
│   │ ...                                                    │   │
│   └────────────────────────────────────────────────────────┘   │
│                                                                 │
│   [Page break if needed]                                        │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│   PACKET LOSS OVER TIME                                         │
│   [Line chart]                                                  │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│   LATENCY OVER TIME                                             │
│   [Line chart]                                                  │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│   LATENCY DISTRIBUTION                                          │
│   [Histogram]                                                   │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│   [Traffic-specific plots if applicable]                        │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│   EVENT LOG                                                     │
│   00:00:00  ● Test session started                             │
│   00:00:00  ● CH1 Bulk TCP started                             │
│   ...                                                           │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│   NOTES                                                         │
│   Testing after port 3 cable replacement...                    │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│ Session: abc-123-def                                            │
└─────────────────────────────────────────────────────────────────┘
```

## Acceptance Criteria

- [ ] Export PDF button visible on Results page
- [ ] Clicking Export PDF opens browser print dialog
- [ ] Browser suggests correct filename (NetworkTester_{AssetID}_{Date}.pdf)
- [ ] PASS banner prints green
- [ ] FAIL banner prints red
- [ ] All 4 chart types plus traffic metrics render correctly in PDF
- [ ] Event timeline renders correctly
- [ ] Port details table renders correctly
- [ ] Page breaks occur at sensible locations (not mid-chart)
- [ ] Interactive elements (buttons, edit icons) are hidden in print
- [ ] Print header appears with report title and generation date
- [ ] A4 page size used
- [ ] Portrait orientation

## Test Scenarios

| Scenario | Expected Result |
|----------|-----------------|
| Print PASS report | Green banner, all sections visible |
| Print FAIL report | Red banner, failure analysis section visible |
| Print report with Lidar traffic | Lidar-specific plot included |
| Print report with Video traffic | Video-specific plot included |
| Print report with RS485 traffic | RS485-specific plot included |
| Print multi-page report | Clean page breaks, no cut-off charts |
| Print with no Asset ID | Filename uses "Report" as placeholder |

## Risk Assessment

| Risk | Impact | Mitigation |
|------|--------|------------|
| Kiosk mode restricts print dialog | High | Test early; fallback to Puppeteer (SOW-064) |
| Charts don't render in print | Medium | Test each chart type; add print-specific fixes |
| Page breaks cut off content | Medium | Use `page-break-inside: avoid` on sections |
| Colors don't print | Low | Use `-webkit-print-color-adjust: exact` |

## Dependencies

| Item | Relationship |
|------|--------------|
| SOW-062 | Results page must be implemented first |
| recharts | Charts must be SVG-based (already are) |
| Chromium | Browser's print-to-PDF capability |

## Future Enhancement (SOW-064)

If browser print is insufficient (kiosk mode restrictions), implement Puppeteer-based export:
- Backend endpoint: `POST /api/v1/export/pdf/{session_id}`
- Install Puppeteer on Pi (~60MB)
- Render Results page headlessly
- Save PDF directly to USB mount
- Return filename to frontend

## Estimated Effort

| Phase | Complexity | Estimate |
|-------|------------|----------|
| Phase 1: Print Stylesheet | Low | 2 hours |
| Phase 2: Export Button | Low | 0.5 hours |
| Phase 3: Chart Optimization | Low | 1 hour |
| Phase 4: Testing | Medium | 1.5 hours |
| **Total** | | **5 hours** |

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-14 | Claude | Initial SOW |
| 1.1 | 2026-01-14 | Claude | Fixed: Updated chart count from 8 to 4 (matches SOW-062), fixed file paths for Tailwind CSS project structure |
