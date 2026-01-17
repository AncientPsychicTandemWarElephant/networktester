# Gantt Effort Variance Indicator - Tasks

## Phase 1: Core Indicator Rendering

### Backend/Data Preparation
- [x] Review existing variance calculation in tooltip (line 1054-1057)
- [x] Confirm data availability (estimatedEffort, actualEffort, totalHours)
- [x] Document edge cases (no plan, no baseline, milestones)

### Indicator Data Collection
- [x] Create `varianceIndicators` array structure
- [x] Calculate variance for each task with effort data
- [x] Determine indicator position (X: right of bar + 8px, Y: centered)
- [x] Apply color and icon logic based on variance sign
- [x] Handle edge cases (no plan, milestones, zero variance)

### SVG Rendering
- [x] Add variance indicator group to chartGroup (after effort columns)
- [x] Implement D3 data join for batch rendering
- [x] Create indicator group with text and icon
- [x] Apply positioning transforms
- [x] Add basic styling (font size, colors)

### Testing Phase 1
- [ ] Verify indicators appear for all non-milestone tasks
- [ ] Check variance calculation accuracy
- [ ] Validate color coding (red/blue/green)
- [ ] Test with sample project data

## Phase 2: Visual Refinement

### Styled Badge/Pill Design
- [ ] Add background rectangle with rounded corners
- [ ] Implement border with color-matched stroke
- [ ] Add subtle shadow for depth (optional)
- [ ] Ensure text is centered in pill
- [ ] Set proper padding (4px vertical, 6px horizontal)

### Color Scheme Implementation
- [ ] Define VARIANCE_COLORS constant with all color values
- [ ] Apply background colors (red-100, blue-100, green-100)
- [ ] Apply border colors (red-500, blue-500, green-500)
- [ ] Apply text colors (red-600, blue-600, green-600)
- [ ] Add NO_PLAN color scheme (cyan/teal)

### Edge Case Visual Handling
- [ ] Implement cyan indicator for tasks with no planned effort
- [ ] Add warning icon (⚠️) for tasks with no baseline
- [ ] Handle very large variance (999+h display)
- [ ] Show "0h" with green for variance < 0.5h
- [ ] Skip indicator rendering for milestones

### Testing Phase 2
- [ ] Visual consistency check across all tasks
- [ ] Verify pill styling (background, border, shadow)
- [ ] Test edge cases (no plan, no baseline, large variance)
- [ ] Accessibility check (color contrast WCAG AA)

## Phase 3: Responsiveness & UX

### Zoom/Pan Behavior
- [ ] Verify indicators transform correctly with horizontal zoom
- [ ] Verify indicators scale with vertical zoom
- [ ] Implement hide logic when verticalScale < 0.7
- [ ] Test pan behavior (indicators stay with task bars)
- [ ] Ensure indicators clip properly at chart boundaries

### Interaction Handlers
- [ ] Add click handler to indicator (highlight task)
- [ ] Implement hover effect (change opacity or border)
- [ ] Add cursor style (pointer on hover)
- [ ] Connect to existing task highlight system

### Enhanced Tooltip
- [ ] Add tooltip to indicator element
- [ ] Show detailed breakdown (planned, actual, variance)
- [ ] Include warning messages for edge cases
- [ ] Format tooltip text for readability

### Collision Detection
- [ ] Check for overlap with right-side task labels
- [ ] Implement offset adjustment if overlap detected
- [ ] Maintain minimum 5px spacing between elements
- [ ] Handle positioning when label is inside vs. outside bar

### Testing Phase 3
- [ ] Test zoom in/out behavior (hide at low zoom)
- [ ] Test pan behavior (horizontal and vertical)
- [ ] Verify click-to-highlight functionality
- [ ] Check tooltip content and formatting
- [ ] Test collision detection with various label positions

## Phase 4: Polish & Testing

### Comprehensive Testing
- [ ] Test with small project (5-10 tasks)
- [ ] Test with medium project (20-50 tasks)
- [ ] Test with large project (100+ tasks)
- [ ] Test with various variance scenarios (all positive, all negative, mixed)
- [ ] Test with parent/child task hierarchies

### Performance Validation
- [ ] Measure render time for indicator group (<50ms target)
- [ ] Verify smooth zoom/pan with indicators visible
- [ ] Check memory usage with 100+ tasks
- [ ] Optimize if performance issues detected

### Edge Case Validation
- [ ] Tasks with zero effort (planned and actual)
- [ ] Tasks with only planned effort (no actual)
- [ ] Tasks with only actual effort (no planned)
- [ ] Parent tasks with rolled-up variance
- [ ] Tasks with very small variance (<0.5h)
- [ ] Tasks with very large variance (>100h)

### Accessibility
- [ ] Add ARIA labels to indicator elements
- [ ] Ensure keyboard navigation works (tab to indicator)
- [ ] Verify screen reader compatibility
- [ ] Test with high contrast mode
- [ ] Validate color is not only indicator (text shows sign)

### Documentation
- [ ] Add code comments explaining variance calculation
- [ ] Document color scheme rationale
- [ ] Add JSDoc comments to helper functions
- [ ] Update component README if exists

### Final Polish
- [ ] Code review and refactoring
- [ ] Remove debug console.log statements
- [ ] Ensure consistent naming conventions
- [ ] Verify TypeScript types are correct
- [ ] Format code with Prettier

## Next Steps

**Phase 1 COMPLETE** ✅

**Adjustments Made**:
1. ✅ Indicator now aligns with effort bars (top half of row) when effort columns shown
2. ✅ Indicator position follows end of actual effort columns (not task bar end)
   - Handles time logged outside task date range
   - Uses `actualEndDate` calculated from max effort date
3. ✅ Made indicator smaller:
   - Height: 20px → 14px
   - Font: 11px → 9px
   - Border: 1.5px → 1px
   - Adjusted padding and spacing

**Current Status**: Ready for user testing and feedback

**After Testing**: If approved, proceed to Phase 2 (visual refinement) or Phase 3 (responsiveness)

## Blockers

- None currently

## Notes

### Implementation Order
1. Data collection and calculation (Phase 1)
2. Basic rendering without styling (Phase 1)
3. Add styling and visual polish (Phase 2)
4. Add interactions and responsiveness (Phase 3)
5. Testing and refinement (Phase 4)

### Key Learnings from Effort Columns
- Batch rendering with D3 data join is much faster than individual appends
- Use refs for mutable state during event handlers (avoid closure issues)
- Clip paths are essential for clean boundaries
- Tooltips should show all relevant details, not just summary

### Design Decisions Made
- Always show indicators (independent of effort columns toggle)
- Position to right of bar (natural reading order)
- Use hours not percentage (more actionable)
- Color coding: red (over), blue (under), green (on-track)
- Round to 1 decimal place for readability

### Questions for User (if needed)
- Should indicators export to PDF/PNG? (Assume yes, Phase 2)
- Preferred indicator size? (Start with ~40px wide x 20px tall)
- Any specific variance thresholds for color coding? (Start with exact: >0, <0, =0)

---

**Last Updated**: 2025-11-10 02:35
**Status**: Ready to begin Phase 1
**Estimated Total Time**: 7-9 hours across 4 phases
