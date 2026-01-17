# Gantt Effort Variance Indicator - Implementation Plan

## Executive Summary

Add a persistent variance indicator to the right of each task bar in the Gantt chart that shows the effort variance (actual vs. planned) in hours with color-coded visual feedback. This allows users to quickly assess task budget status without hovering.

## Current State

- Gantt chart displays task bars with planned/actual effort columns (when enabled)
- Variance information is only visible in hover tooltips
- Users must hover over each task to see if it's over/under budget
- No quick visual scan capability for budget status across all tasks

## Proposed Solution

Add a compact variance indicator to the right of each task bar showing:
- **Exact variance in hours**: `+15h` (over) or `-5h` (under)
- **Color-coded emoji/icon**:
  - 🔴 Red: Over budget (variance > 0)
  - 🔵 Blue: Under budget (variance < 0)
  - 🟢 Green: On track (variance = 0)

**Visual Example:**
```
Task Bar ━━━━━━━━ [+15h] 🔴
Task Bar ━━━━━━━━ [-5h] 🔵
Task Bar ━━━━━━━━ [0h] 🟢
```

## Implementation Phases

### Phase 1: Core Indicator Rendering
1. Calculate variance for each task (actualEffort - estimatedEffort)
2. Determine indicator position (right of task bar + 5-10px offset)
3. Render variance text with formatting
4. Apply color coding based on variance sign

### Phase 2: Visual Refinement
1. Add background pill/badge for better visibility
2. Implement color schemes (text + background)
3. Handle edge cases (milestones, parent tasks, tasks with no planned effort)
4. Add subtle border/shadow for depth

### Phase 3: Responsiveness & UX
1. Hide indicators when vertical zoom < 0.7 (prevent clutter)
2. Add click handler to highlight task
3. Enhance tooltip with detailed breakdown
4. Handle overlap detection and positioning adjustment
5. Ensure indicators stay visible during horizontal pan/zoom

### Phase 4: Polish & Testing
1. Test with various data scenarios (zero effort, high variance, negative variance)
2. Verify positioning with different task bar widths
3. Ensure accessibility (ARIA labels, keyboard navigation)
4. Performance testing with 100+ tasks
5. Visual consistency check across different project sizes

## Technical Considerations

### Data Requirements
- Access to `task.estimatedEffort` (planned hours)
- Access to `task.actualEffort` or calculated from `timeEntries`
- Variance calculation: `actualEffort - estimatedEffort`

### Positioning Logic
- X position: `xScale(task.end) + indicatorOffset`
- Y position: Centered vertically with task bar
- Account for label positioning (avoid overlap with right-side labels)

### Color Palette
```javascript
// Over budget (positive variance)
OVER_BUDGET = {
  bg: '#fee2e2',      // Red-100
  border: '#fca5a5',  // Red-300
  text: '#dc2626',    // Red-600
  icon: '🔴'
}

// Under budget (negative variance)
UNDER_BUDGET = {
  bg: '#dbeafe',      // Blue-100
  border: '#93c5fd',  // Blue-300
  text: '#2563eb',    // Blue-600
  icon: '🔵'
}

// On track (zero variance)
ON_TRACK = {
  bg: '#d1fae5',      // Green-100
  border: '#6ee7b7',  // Green-300
  text: '#059669',    // Green-600
  icon: '🟢'
}
```

### Performance Optimization
- Render indicators in a single D3 data join (batch rendering)
- Use CSS classes instead of inline styles where possible
- Throttle rendering during zoom/pan operations
- Consider virtual rendering for very large task lists (>200 tasks)

### Edge Cases
1. **Tasks with no planned effort**: Show actual hours only, use cyan/info color
2. **Milestones**: Skip indicator (no effort expected)
3. **Parent tasks**: Show rolled-up variance from all child tasks
4. **Zero duration tasks**: Position indicator to the right of diamond
5. **Very small variance** (<0.5h): Round to 0h, show green

### Integration Points
- Fits into existing Gantt chart rendering pipeline (after task bars, before labels)
- Uses existing `effortColumnsData` calculation logic
- Respects `showEffortColumns` toggle (show indicators regardless)
- Coordinates with existing tooltip system

## Success Criteria

### Functional Requirements
- ✅ Variance indicator visible for all non-milestone tasks
- ✅ Correct calculation of actual vs. planned effort
- ✅ Color coding matches variance sign
- ✅ Indicators remain visible during pan/zoom
- ✅ Click to highlight task functionality works

### Visual Requirements
- ✅ Indicators are readable at default zoom level
- ✅ Colors are distinct and accessible (WCAG AA contrast)
- ✅ Positioning doesn't overlap with existing labels
- ✅ Consistent styling with rest of Gantt chart

### Performance Requirements
- ✅ No noticeable lag with 100+ tasks
- ✅ Smooth pan/zoom with indicators visible
- ✅ Render time < 100ms for typical project (50 tasks)

### UX Requirements
- ✅ Quick visual scan capability for budget status
- ✅ Actionable information (hours, not just percentage)
- ✅ Intuitive color meaning (red = problem, blue = under, green = good)
- ✅ Tooltip provides additional context

## Estimated Timeline

- **Phase 1**: 2-3 hours (core rendering)
- **Phase 2**: 2 hours (visual polish)
- **Phase 3**: 2 hours (responsiveness)
- **Phase 4**: 1-2 hours (testing & refinement)
- **Total**: 7-9 hours

## Future Enhancements

1. **Variance trends**: Show trend arrow (increasing/decreasing variance over time)
2. **Configurable thresholds**: User-defined "acceptable variance" ranges
3. **Grouped indicators**: For parent tasks, show breakdown by child
4. **Export to reports**: Include variance indicators in PDF/PNG exports
5. **Budget alerts**: Highlight tasks approaching variance threshold

## Rollback Plan

If implementation causes performance issues or visual clutter:
1. Add toggle button to show/hide variance indicators
2. Make indicators opt-in via user settings
3. Revert to tooltip-only approach
4. Consider alternative positioning (below task bar instead of right)

---

**Last Updated**: 2025-11-10
**Status**: Planning Complete, Ready for Implementation
