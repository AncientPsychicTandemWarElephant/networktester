# Risk Assessment Dashboard - Context

## Project Information
**Project:** FMEASTUDIO
**Architecture:** Monorepo with pnpm workspaces
**Stack:** React 18 + TypeScript + Node.js + Express + PostgreSQL + Prisma

## Relevant Files

### Core Implementation Files

**Backend:**
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/routes/analytics.routes.ts` - NEW: Create analytics routes
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/services/analytics.service.ts` - NEW: Aggregation logic
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/index.ts` - Register analytics routes

**Frontend:**
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/pages/RiskDashboardPage.tsx` - NEW: Main dashboard
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/pages/RiskDashboardPage.css` - NEW: Dashboard styles
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/dashboard/KPICards.tsx` - NEW: KPI summary
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/dashboard/ParetoChart.tsx` - NEW: Pareto visualization
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/dashboard/RiskByComponentChart.tsx` - NEW
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/dashboard/RiskByStateChart.tsx` - NEW
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/dashboard/CriticalFailuresTable.tsx` - NEW
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/dashboard/MitigationEffectivenessChart.tsx` - NEW
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/hooks/useAnalytics.ts` - NEW: React Query hooks
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/utils/exportUtils.ts` - NEW: PDF/Excel export
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/App.tsx` - Add dashboard route

**Shared Types:**
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/shared/src/types/analytics.ts` - NEW: Dashboard data types

### Test Files
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/__tests__/analytics.test.ts` - NEW: Analytics tests
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/__tests__/RiskDashboardPage.test.tsx` - NEW: Dashboard tests
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/tests/e2e/dashboard.spec.ts` - NEW: E2E tests

## Key Decisions

### Decision 1: 7 Dashboard Sections
**Choice:** KPIs, Pareto, by Component, by State, Critical Table, Mitigation Effectiveness, Trends
**Rationale:** Covers all key stakeholder needs (executive overview, engineering deep-dive, tracking)
**Alternatives Considered:** Single mega-chart → Rejected: Too cluttered

### Decision 2: Real-Time vs Snapshot
**Choice:** On-demand refresh (not continuous polling)
**Rationale:** Single-user app, manual refresh sufficient, saves resources
**Alternatives Considered:** Auto-refresh every 30s → Deferred to future

### Decision 3: Export Formats (PDF + Excel)
**Choice:** PDF for presentations, Excel for data analysis
**Rationale:** PDF preserves layout, Excel enables custom analysis
**Alternatives Considered:** CSV only → Rejected: Loses visual context

## Architecture Overview

Dashboard aggregates data from all FMEA tables to provide system-wide risk insights.

### Key Dashboard Sections

**1. KPI Cards (Top Row)**
- Total RPN (sum across all failures)
- Critical Failures Count (RPN > 200)
- Components at Risk (components with high RPN failures)
- Mitigation Coverage % (% of off-ramps with mitigations)

**2. Pareto Chart**
- X-axis: Failures (sorted by RPN descending)
- Y-axis: RPN (bar chart)
- Secondary Y-axis: Cumulative % (line chart)
- Highlights 80/20 rule (top 20% failures account for 80% risk)

**3. Risk by Component**
- Horizontal bar chart
- X-axis: Total RPN
- Y-axis: Component name
- Color-coded by severity

**4. Risk by State**
- Stacked bar chart
- X-axis: System states
- Y-axis: RPN
- Stacks: Failures grouped by severity (Critical/High/Medium/Low)

**5. Critical Failures Table**
- Sortable table with columns: Failure Name, Base RPN, Max RPN, Max State, Components Affected
- Filterable by state, component
- Click row → Navigate to Cause & Effect detail

**6. Mitigation Effectiveness**
- Bubble chart
- X-axis: Off-ramp likelihood (before mitigation)
- Y-axis: Mitigation effectiveness average
- Bubble size: Number of mitigation layers
- Shows which off-ramps are well-protected vs vulnerable

**7. Trend Chart (Future Enhancement)**
- Line chart: RPN over time
- Requires historical snapshots (Phase 13S)
- For now: Show placeholder "Coming Soon"

## Shared Technical Decisions

**IMPORTANT:** This feature uses calculations and patterns defined in:
- `/home/nicktrevean/dev/active/SHARED_TECHNICAL_DECISIONS.md`
- RPN calculation logic (CRITICAL for all KPIs)
- Chart library (Recharts)
- Database indexing strategy

## API Contracts

### GET /api/analytics/kpis
**Purpose:** Get dashboard KPI summary

**Prisma Query Example:**
```typescript
import { calculateBaseRPN, getRPNSeverity, RPN_THRESHOLDS } from '@/constants/rpnCalculations';

async calculateKPIs() {
  // Get all failures with overrides
  const failures = await prisma.failure.findMany({
    where: { deletedAt: null },
    include: {
      componentEffects: { where: { deletedAt: null } },
      stateRiskOverrides: { where: { deletedAt: null } }
    }
  });

  let totalRPN = 0;
  let criticalCount = 0, highCount = 0, mediumCount = 0, lowCount = 0;
  const componentsAtRisk = new Set<string>();

  for (const failure of failures) {
    // Calculate base RPN
    const baseRPN = calculateBaseRPN(failure.baseSeverity, failure.baseOccurrence, failure.baseDetection);

    // Find max RPN across all states
    let maxRPN = baseRPN;
    for (const override of failure.stateRiskOverrides) {
      const stateRPN = calculateBaseRPN(override.severity, override.occurrence, override.detection);
      maxRPN = Math.max(maxRPN, stateRPN);
    }

    totalRPN += maxRPN;

    // Classify severity
    const severity = getRPNSeverity(maxRPN);
    if (maxRPN > RPN_THRESHOLDS.CRITICAL) criticalCount++;
    else if (maxRPN >= RPN_THRESHOLDS.HIGH) highCount++;
    else if (maxRPN >= RPN_THRESHOLDS.MEDIUM) mediumCount++;
    else lowCount++;

    // Track components affected
    failure.componentEffects.forEach(ce => componentsAtRisk.add(ce.componentId));
  }

  // Mitigation coverage
  const offRamps = await prisma.offRamp.findMany({
    where: { deletedAt: null },
    include: {
      mitigationLayers: {
        where: { deletedAt: null, implemented: true }
      }
    }
  });

  const mitigatedCount = offRamps.filter(or => or.mitigationLayers.length > 0).length;
  const mitigationCoverage = offRamps.length > 0 ? (mitigatedCount / offRamps.length) * 100 : 0;

  return {
    totalRPN,
    criticalFailuresCount: criticalCount,
    highFailuresCount: highCount,
    mediumFailuresCount: mediumCount,
    lowFailuresCount: lowCount,
    componentsAtRiskCount: componentsAtRisk.size,
    totalFailures: failures.length,
    totalComponents: await prisma.component.count({ where: { deletedAt: null } }),
    totalStates: await prisma.systemState.count({ where: { deletedAt: null } }),
    totalStories: await prisma.userStory.count({ where: { deletedAt: null } }),
    totalOffRamps: offRamps.length,
    mitigationCoverage: Math.round(mitigationCoverage * 10) / 10
  };
}
```

**Response:**
```json
{
  "totalRPN": 3850,
  "criticalFailuresCount": 8,
  "highFailuresCount": 15,
  "mediumFailuresCount": 22,
  "lowFailuresCount": 5,
  "componentsAtRiskCount": 12,
  "totalFailures": 50,
  "totalComponents": 45,
  "totalStates": 6,
  "totalStories": 8,
  "totalOffRamps": 124,
  "mitigationCoverage": 78.5
}
```

### GET /api/analytics/pareto
**Purpose:** Get Pareto chart data (failures sorted by RPN)

**Response:**
```json
{
  "failures": [
    {
      "id": "uuid",
      "name": "Loss of 72V Power",
      "rpn": 450,
      "cumulativePercent": 11.7
    },
    {
      "id": "uuid",
      "name": "Sensor Drift",
      "rpn": 380,
      "cumulativePercent": 21.5
    }
  ],
  "totalRPN": 3850
}
```

### GET /api/analytics/by-component
**Purpose:** Get risk aggregated by component

**Response:**
```json
{
  "components": [
    {
      "id": "uuid",
      "name": "Grinding Head",
      "path": "Robot System > Grinding Module > Grinding Head",
      "totalRPN": 1240,
      "failuresCount": 8,
      "criticalCount": 3
    }
  ]
}
```

### GET /api/analytics/by-state
**Purpose:** Get risk aggregated by state

**Response:**
```json
{
  "states": [
    {
      "id": "uuid",
      "name": "GRINDING",
      "color": "🔴",
      "totalRPN": 2150,
      "criticalRPN": 850,
      "highRPN": 720,
      "mediumRPN": 480,
      "lowRPN": 100
    }
  ]
}
```

### GET /api/analytics/critical-failures
**Purpose:** Get failures with RPN > 200

**Response:**
```json
{
  "failures": [
    {
      "id": "uuid",
      "name": "Loss of 72V Power",
      "baseRPN": 80,
      "maxRPN": 450,
      "maxRPNState": "GRINDING",
      "componentsAffected": ["Grinding Head", "Servo Motor"],
      "offRampsCount": 5
    }
  ]
}
```

### GET /api/analytics/mitigation-effectiveness
**Purpose:** Get mitigation effectiveness data

**Response:**
```json
{
  "offRamps": [
    {
      "id": "uuid",
      "failureName": "Sensor Drift",
      "stepDescription": "Initialize sensors",
      "likelihood": 7,
      "mitigationCount": 3,
      "avgEffectiveness": 8.3,
      "implementedCount": 2
    }
  ]
}
```

## Integration Points

### Integrates With
- **All previous phases:** Aggregates data from States, Failures, Components, Stories
- **Used for:** Executive reporting, risk tracking, continuous improvement

### Shared Dependencies
- Prisma ORM (complex aggregation queries)
- Chart.js or Recharts (visualization library)
- jsPDF (PDF export)
- xlsx (Excel export)
- React Query (data fetching)

## Dependencies

### External Libraries
- **chart.js** or **recharts** - Charting library
- **jspdf** - PDF generation
- **xlsx** - Excel file generation

### Internal Modules
- All previous phase data models

## Technical Constraints

### Performance Requirements
- Dashboard loads in < 2s with typical data
- Aggregation queries complete in < 500ms each
- Chart rendering in < 300ms
- Export to PDF in < 3s

### Scalability Considerations
- Tested with 100 failures, 50 components, 15 states
- Pagination not needed (dashboard shows aggregates, not details)
- Consider query result caching for expensive calculations

## Known Issues / Gotchas

### Issue 1: Slow Aggregation Queries
Complex GROUP BY queries may be slow. Mitigation: Indexes on foreign keys, consider materialized views.

### Issue 2: PDF Export Layout
Charts may not render correctly in PDF. Mitigation: Use canvas-based chart library, test across browsers.

### Issue 3: Trend Chart Data
Requires historical snapshots. For MVP, show "Coming Soon" placeholder.

## References

### Design Documents
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/RISK_ASSESSMENT_DASHBOARD_DESIGN.md` - Complete UI design

### External Documentation
- [Chart.js Documentation](https://www.chartjs.org/docs/)
- [jsPDF Documentation](https://github.com/parallax/jsPDF)
- [xlsx Documentation](https://docs.sheetjs.com/)

---
**Last Updated:** 2025-11-06 17:30
**Maintained By:** Development Team
**Status:** Ready for Implementation (after User Stories)
