# Gantt Effort Variance Indicator - Context

## Relevant Files

### Primary Implementation Files
- `/home/nicktrevean/PROJECTS/PROJECTREPORTER/packages/frontend/src/components/GanttChart.tsx` - Main Gantt chart component (1852 lines)
- `/home/nicktrevean/PROJECTS/PROJECTREPORTER/packages/frontend/src/styles/GanttChart.css` - Gantt chart styles

### Related Type Definitions
- `/home/nicktrevean/PROJECTS/PROJECTREPORTER/packages/frontend/src/services/api.ts` - Task and TimeEntry interfaces

### Data Flow
- Tasks come from Celoxis API via backend
- TimeEntries aggregated for actual effort calculation
- Variance calculated in component: `actualEffort - estimatedEffort`

## Key Architectural Decisions

### Rendering Approach: SVG with D3.js
**Decision**: Use D3.js for all chart rendering including variance indicators
**Rationale**:
- Existing chart uses D3.js extensively
- SVG provides precise positioning and scaling
- Performance is good with D3 data joins
- Consistent with effort columns implementation

### Positioning Strategy: Right of Task Bar
**Decision**: Place indicators immediately to the right of task bar end
**Rationale**:
- Natural reading order (left to right)
- Doesn't interfere with task labels (which can be inside or right of bar)
- Clear association with task bar
- Won't overlap with effort columns above

**Calculation**:
```javascript
const indicatorX = xScale(task.end) + 8; // 8px spacing from bar end
const indicatorY = taskBarY + effectiveTaskBarHeight / 2; // Vertically centered
```

### Data Source: Leverage Existing effortColumnsData
**Decision**: Reuse effort calculation logic from effort columns feature
**Rationale**:
- Already calculates `totalHours`, `estimatedEffort`, and `originalEstimatedEffort`
- Handles parent task roll-ups correctly
- Respects baseline effort logic
- Avoids code duplication

### Color Coding: Traffic Light System
**Decision**: Red (over), Blue (under), Green (on-track)
**Rationale**:
- Red universally signals "problem" or "caution"
- Blue is neutral/informational (not a problem, just under)
- Green is positive (on track)
- Matches existing variance indicators in tooltips

### Display Format: Hours with Sign
**Decision**: Show `+15h`, `-5h`, `0h` format
**Rationale**:
- Sign prefix (+ or -) immediately shows direction
- Hours are actionable (user can make resource decisions)
- Compact format (4-6 characters typically)
- More useful than percentage for planning

## Database Schema

No database changes required. Uses existing Task and TimeEntry data:

```typescript
// From api.ts (existing types)
interface Task {
  id: string;
  name: string;
  estimatedEffort: number;      // Planned hours from Celoxis
  actualEffort: number;          // Rolled-up actual hours
  hasBaselineEffort?: boolean;   // Whether effort is from baseline
  // ... other fields
}

interface TimeEntry {
  id: string;
  taskId: string;
  userId: string;
  userName?: string;
  date: string;
  hours: number;
}
```

## Integration Points

### 1. Effort Columns Toggle
- Variance indicators should **always** show when task has effort data
- Independent of `showEffortColumns` state
- Provides value even when effort columns are hidden

### 2. Task Bar Rendering
- Indicators render **after** task bars but **before** right-side labels
- Z-order: Grid → Arrows → Task Bars → Effort Columns → Variance Indicators → Labels

### 3. Zoom and Pan
- Indicators must transform with zoom/pan operations
- Use `xScale` for X positioning (respects zoom transform)
- Vertical position uses `yScale` (respects vertical scaling)

### 4. Tooltips
- Clicking indicator should highlight task (like clicking bar)
- Hover tooltip shows detailed breakdown:
  ```
  Variance: +15.5h 🔴
  Planned: 40h
  Actual: 55.5h
  ```

### 5. Parent Task Aggregation
- Use rolled-up `task.actualEffort` for parent tasks
- Variance calculation same as leaf tasks
- Indicator represents all descendant effort

## Technical Constraints

### Performance
- Must render efficiently for 100+ tasks
- Target: <50ms for indicator rendering
- Use single D3 data join, not individual appends

### Responsive Behavior
- Hide indicators when `verticalScale < 0.7` (too cramped)
- Adjust font size based on zoom level (optional)
- Ensure text remains readable at all zoom levels

### Accessibility
- Add ARIA labels to indicator elements
- Ensure color is not the only indicator (text shows sign)
- Support keyboard navigation (tab to indicator, enter to highlight)

### Collision Detection
- Check for overlap with right-side labels
- If task label is positioned right of bar, push indicator further right
- Maintain minimum 5px spacing between elements

## Dependencies

### Existing (already in project)
- `d3` ^7.9.0 - SVG rendering and data binding
- React 18 - Component framework
- TypeScript - Type safety

### No New Dependencies Required
- All functionality achievable with existing libraries
- Use built-in color values (no color library needed)
- Emoji rendering via Unicode (browser native)

## Code Patterns to Follow

### 1. D3 Data Join Pattern (from effort columns)
```typescript
// Collect all indicator data first
const varianceIndicators: Array<{
  task: Task;
  variance: number;
  x: number;
  y: number;
  color: string;
  icon: string;
}> = [];

// Batch render with D3
chartGroup.selectAll('.variance-indicator')
  .data(varianceIndicators)
  .enter()
  .append('g')
  .attr('class', 'variance-indicator')
  // ... styling
```

### 2. Variance Calculation (from tooltip logic, line 1054)
```typescript
const variance = totalHours - task.estimatedEffort;
const varianceStr = variance >= 0 ? `+${variance.toFixed(1)}h` : `${variance.toFixed(1)}h`;
const varianceIndicator = variance > 0 ? '🔴' : (variance < 0 ? '🔵' : '🟢');
```

### 3. Positioning Logic (from task labels, line 1031-1040)
```typescript
const indicatorX = xScale(task.end) + 8;
const labelYCenter = taskBarY + effectiveTaskBarHeight / 2;
```

### 4. Conditional Rendering (from effort columns, line 1092)
```typescript
if (!isMilestone && totalHours > 0) {
  // Render indicator
}
```

## Known Edge Cases

### 1. Tasks with No Planned Effort
- `estimatedEffort = 0` but `actualEffort > 0`
- Show actual hours in cyan/teal: `+25h` 🔷
- Indicates "unplanned work"

### 2. Tasks with No Baseline (Red Effort Columns)
- `hasBaselineEffort = false` and `originalEstimatedEffort > 0`
- Still show variance, but add "⚠️" to indicate calculated effort
- Format: `+15h ⚠️🔴`

### 3. Parent Tasks with Collapsed Children
- Variance shown is roll-up of all descendants
- No special handling needed (already calculated in `actualEffort`)

### 4. Very Large Variance
- If variance > 999h, show "999+h" to prevent overflow
- Add warning indicator: `999+h ⚠️🔴`

### 5. Fractional Hours
- Round to 1 decimal place: `+15.5h`
- If < 0.5h, round to 0: `0h` 🟢

### 6. Milestone Tasks
- Skip indicator entirely (no effort expected)
- Same logic as effort columns: `if (isMilestone) continue;`

## Testing Strategy

### Unit Tests
- Variance calculation accuracy
- Color determination logic
- Edge case handling (zero, negative, large values)

### Visual Tests
- Indicator positioning across zoom levels
- Color visibility and contrast
- Overlap detection with labels
- Responsive behavior (hide at low zoom)

### Integration Tests
- Click to highlight task
- Tooltip accuracy
- Parent task roll-up
- Pan/zoom stability

### Performance Tests
- Render time with 100+ tasks
- Zoom/pan smoothness
- Memory usage over extended use

## Color Palette (Final)

```typescript
const VARIANCE_COLORS = {
  OVER: {
    bg: '#fee2e2',     // Red-100
    border: '#ef4444', // Red-500
    text: '#dc2626',   // Red-600
    icon: '🔴'
  },
  UNDER: {
    bg: '#dbeafe',     // Blue-100
    border: '#3b82f6', // Blue-500
    text: '#2563eb',   // Blue-600
    icon: '🔵'
  },
  ON_TRACK: {
    bg: '#d1fae5',     // Green-100
    border: '#10b981', // Green-500
    text: '#059669',   // Green-600
    icon: '🟢'
  },
  NO_PLAN: {
    bg: '#e0f2fe',     // Sky-100
    border: '#06b6d4', // Cyan-500
    text: '#0891b2',   // Cyan-600
    icon: '🔷'
  }
};
```

## Questions & Clarifications

### Q: Should indicators show for tasks with effort columns disabled?
**A**: YES - Indicators provide value independently of effort columns

### Q: What about tasks with only planned effort (no actual logged)?
**A**: Show as under budget: `-40h` 🔵 (all planned is "remaining")

### Q: Should parent tasks be clickable?
**A**: YES - Same behavior as task bars (toggle collapse/expand)

### Q: Export to PDF/PNG?
**A**: Phase 2 - Ensure indicators are included in export dialog

---

**Last Updated**: 2025-11-10 02:30
**Next Review**: After Phase 1 implementation
