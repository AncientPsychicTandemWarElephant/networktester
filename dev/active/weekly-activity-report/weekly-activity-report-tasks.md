# Weekly Activity Report - Tasks

## Phase 1: Data Layer
- [ ] Create `useWeeklyActivityData` hook or inline data processing
- [ ] Filter time entries to selected week (Mon 00:00 to Fri 23:59)
- [ ] Group time entries by taskId
- [ ] Calculate daily breakdown per task (hours per day, contributors per day)
- [ ] Calculate weekly planned hours (prorate estimatedEffort to week overlap)
- [ ] Determine role for each task (from parent task or prefix)
- [ ] Group tasks by role
- [ ] Calculate role subtotals (planned, actual, variance)
- [ ] Sort tasks within role by variance (biggest issues first)

## Phase 2: Component Structure
- [ ] Create `WeeklyActivityReport.tsx` component skeleton
- [ ] Add props interface (tasks, timeEntries, projectName)
- [ ] Add week state (selectedWeekStart date)
- [ ] Calculate last complete week as default
- [ ] Add week navigation buttons (< Prev / Next >)
- [ ] Create report header with week label and totals
- [ ] Create role group container (collapsible)
- [ ] Create task row structure

## Phase 3: Visualization (D3.js)
- [ ] Set up SVG with proper dimensions
- [ ] Create fixed x-scale for Mon-Fri (5 columns)
- [ ] Create y-scale for effort columns (per task row)
- [ ] Render task name labels (left column)
- [ ] Render task duration bar (horizontal, spans days with work)
- [ ] Render planned effort columns (grey) for each weekday
- [ ] Render actual effort columns with color coding:
  - [ ] Green when actual <= planned
  - [ ] Red when actual > planned AND task is over budget
  - [ ] Orange when logged outside task date range
  - [ ] Cyan when no planned comparison possible
- [ ] Render person initials above each day's column
- [ ] Render PLAN/ACTUAL/variance at end of row

## Phase 4: Role Grouping
- [ ] Implement role detection logic (parent task name or prefix)
- [ ] Create role group header component
- [ ] Show role name, planned/actual totals, variance
- [ ] Add visual separator between groups
- [ ] Implement collapse/expand for role groups (optional)
- [ ] Sort roles by variance (biggest shortfall first)

## Phase 5: Polish & Integration
- [ ] Create `WeeklyActivityReport.css` with matching styles
- [ ] Add to DashboardPage.tsx after PhaseReport
- [ ] Add loading state
- [ ] Add empty state (no activity this week)
- [ ] Add error handling
- [ ] Add tooltips for:
  - [ ] Task name (full name if truncated)
  - [ ] Effort column (date, planned, actual, contributors)
  - [ ] Variance indicator (explanation)
- [ ] Test with real project data
- [ ] Test week navigation
- [ ] Test responsive behavior

## Next Steps
1. Start with Phase 1: Create data processing logic
2. Examine actual task data to finalize role detection approach

## Blockers
- None currently

## Notes
- Reference GanttChart.tsx lines 1091-1400 for effort column rendering patterns
- Reference DeliveryForecast.tsx for simpler D3 bar chart patterns
- Keep initial implementation simple, can add features later

## Discovered During Implementation
(Add notes here as you work)

Last Updated: 2025-11-26 12:00
