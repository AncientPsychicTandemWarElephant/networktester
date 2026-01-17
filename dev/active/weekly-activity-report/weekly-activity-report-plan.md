# Weekly Activity Report - Plan

## Executive Summary

Add a new dashboard report (005 - Weekly Activity Snapshot) that provides a focused view of the last week's project activity. The report shows only tasks that had time logged during the selected week, grouped by role/discipline, with effort columns (planned vs actual) displayed above task bars - matching the visual style of the main Gantt chart. Person initials appear above each day's effort column to show who worked when.

**Primary Goal**: At a glance, understand what happened last week - which teams delivered, who drove the effort, and where shortfalls occurred.

## Implementation Phases

### Phase 1: Data Layer
- Filter time entries to selected week (Mon-Fri)
- Group time entries by task
- Aggregate hours per task per day
- Calculate planned hours for the week (task estimated effort / task workdays, prorated to week)
- Group tasks by role/discipline (using parent task name or task prefix)
- Calculate role subtotals

### Phase 2: Component Structure
- Create `WeeklyActivityReport.tsx` component
- Week selector (defaults to last complete week, allows navigation)
- Role group sections (collapsible)
- Task rows with effort columns
- Summary header with totals

### Phase 3: Visualization (D3.js)
- Fixed 5-column layout (Mon-Tue-Wed-Thu-Fri)
- Task bar (horizontal, showing span of work that week)
- Effort columns ON TOP of task bar (matching Gantt style):
  - Grey = planned daily effort
  - Green = actual under/on budget
  - Red = actual over budget
  - Orange = logged outside task dates
  - Cyan = no planned comparison possible
- Person initials above each day's column
- Variance indicator at end of row

### Phase 4: Role Grouping
- Determine role from task hierarchy (parent task name) or prefix
- Group header with role name and subtotal (planned/actual/variance)
- Visual separation between role groups
- Sort tasks within group by variance (biggest issues first)

### Phase 5: Polish & Integration
- Add to DashboardPage after PhaseReport
- Responsive layout
- Tooltips for detailed breakdown
- Loading/error states
- CSS styling to match dashboard theme

## Technical Considerations

### Role Determination Strategy
Options (in order of preference):
1. **Parent task name**: If task is child of "Mechanical Engineering" parent, role = "Mechanical"
2. **Task name prefix**: Parse "MECH - Assembly" → role = "MECH"
3. **Fallback**: "Uncategorized" for tasks that don't match

### Planned Hours Calculation
For weekly view, planned hours per task = `estimatedEffort / workdays_in_task_duration * workdays_in_selected_week`

If task spans outside the week, only count the overlap days.

### Multiple Contributors
When multiple people log time on same task on same day:
- Show all initials comma-separated: "MJ,SC"
- If 3+ people: Show "MJ+2" to save space
- Tooltip shows full breakdown

### Performance
- Only fetch/process tasks with time entries in selected week
- Reuse existing timeEntries data from DashboardPage (already cached)
- No additional API calls needed

## Success Criteria

1. Report displays only tasks with time logged in selected week
2. Tasks grouped by role with subtotals
3. Effort columns match Gantt chart visual style
4. Person initials visible above each day's effort
5. Variance indicators show over/under plan
6. Week navigation works
7. Performance acceptable (<500ms render)

## Estimated Effort

- Phase 1 (Data Layer): 2 hours
- Phase 2 (Component Structure): 2 hours
- Phase 3 (Visualization): 4 hours
- Phase 4 (Role Grouping): 2 hours
- Phase 5 (Polish): 2 hours

**Total: ~12 hours**

## Dependencies

- Existing `timeEntries` data from DashboardPage
- Existing `tasks` data from DashboardPage
- D3.js (already installed)
- GanttChart.tsx patterns for effort column rendering

## Open Questions

1. How to reliably determine role/discipline from task data?
   - Need to examine actual task data to decide best approach

2. Should week selection persist across project changes?
   - Probably reset to "last week" when project changes

3. Should this report be printable/exportable?
   - Nice to have, not MVP
