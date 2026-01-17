# Weekly Activity Report - Context

## Relevant Files

### Existing Components to Reference
- `/packages/frontend/src/components/GanttChart.tsx` - Effort column rendering patterns (lines 1091-1400)
- `/packages/frontend/src/components/DeliveryForecast.tsx` - D3.js chart patterns, bar rendering
- `/packages/frontend/src/components/PhaseReport.tsx` - Report section structure
- `/packages/frontend/src/components/MetricsReport.tsx` - Table-based report patterns

### Files to Create
- `/packages/frontend/src/components/WeeklyActivityReport.tsx` - Main component
- `/packages/frontend/src/styles/WeeklyActivityReport.css` - Styling

### Files to Modify
- `/packages/frontend/src/pages/DashboardPage.tsx` - Add WeeklyActivityReport after PhaseReport

## Key Data Structures

### TimeEntry (from api.ts)
```typescript
interface TimeEntry {
  id: string;
  taskId: string;
  userId: string;
  userName: string;
  date: string;        // "2025-11-18"
  hours: number;
  description?: string;
}
```

### Task (from api.ts)
```typescript
interface Task {
  id: string;
  name: string;
  parentTaskId?: string;
  startDate?: string;
  endDate?: string;
  estimatedEffort: number;  // Total planned hours
  actualEffort: number;     // Total logged hours
  progress: number;         // 0-100%
  status: string;
  sequenceNumber?: number;
}
```

### Proposed WeeklyTaskData
```typescript
interface WeeklyTaskData {
  task: Task;
  role: string;                    // Derived from parent or prefix
  weeklyPlannedHours: number;      // Prorated planned for this week
  weeklyActualHours: number;       // Sum of time entries this week
  variance: number;                // actual - planned
  dailyData: Map<string, {         // Keyed by date "2025-11-18"
    plannedHours: number;
    actualHours: number;
    contributors: string[];        // User initials
  }>;
}

interface RoleGroup {
  role: string;
  tasks: WeeklyTaskData[];
  totalPlannedHours: number;
  totalActualHours: number;
  variance: number;
}
```

## Key Decisions

### Role Determination
**Decision**: Use parent task name as role, with fallback to task name prefix
- If task has parent: role = parent.name (e.g., "Mechanical Engineering")
- If no parent but has prefix: role = prefix (e.g., "MECH" from "MECH - Assembly")
- Fallback: "Other"

**Rationale**: Parent task typically represents the discipline/phase in Celoxis WBS structure

### Week Selection
**Decision**: Default to last complete week (Mon-Sun before today)
- If today is Wed Nov 20, show Nov 11-15
- Allow navigation to previous weeks
- Reset to last week when project changes

**Rationale**: Current week is incomplete (grey area in DeliveryForecast), so last complete week is most useful

### Effort Column Visual Style
**Decision**: Match GanttChart exactly
- Grey bars = planned (baseline)
- Green = actual under plan
- Red = actual over plan (task over budget)
- Orange = actual outside task dates
- Cyan = actual with no planned comparison

**Rationale**: Visual consistency across reports

### Person Initials Format
**Decision**: Show initials above columns
- Single person: "MJ"
- Two people: "MJ,SC"
- Three+: "MJ+2"

**Rationale**: Space-efficient while showing who worked when

## Integration Points

- Uses same `tasks` and `timeEntries` props as GanttChart
- Passed from DashboardPage (already fetched and cached)
- No additional API calls required
- Report number: 005 (after 004 - Phase Report)

## Visual Layout Reference

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  005 - WEEKLY ACTIVITY SNAPSHOT                                             │
│  Week of Nov 18-22, 2025                    [< Prev] [Next >]   Total: 182h │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  TASK                              Mon   Tue   Wed   Thu   Fri   PLAN ACTUAL│
│  ─────────────────────────────────────────────────────────────────────────  │
│                                                                             │
│  ▼ MECHANICAL ENGINEERING                                       64h   92h  │
│    ─────────────────────────────────────────────────────────    ▲ +28h     │
│                                    MJ    MJ    SC    MJ   MJ,SC             │
│                                    ┌─┐   ┌─┐   ┌─┐   ┌─┐  ┌──┐              │
│                                    │█│   │█│   │▓│   │█│  │██│              │
│    Assembly - Frame Section        │█│   │█│   │▓│   │█│  │██│  24h   38h  │
│                                    └─┴───┴─┴───┴─┴───┴─┴──┴──┘             │
│                                    ░░░░░░░░░░░░░░░░░░░░░░░░░░░  ▲ +14h    │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Technical Constraints

- Must handle projects with 50+ tasks efficiently
- Column width fixed at ~80px to fit initials
- Task name truncation if too long (with tooltip for full name)
- Weekend columns not shown (Mon-Fri only)

## Dependencies

- d3 ^7.x (already installed)
- Existing CSS variables from Dashboard.css
- html2canvas (for future export, already installed)

Last Updated: 2025-11-26 12:00
