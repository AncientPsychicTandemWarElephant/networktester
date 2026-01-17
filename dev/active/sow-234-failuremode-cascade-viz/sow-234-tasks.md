# sow-234: FailureMode Cascade Visualization - Task Checklist

**Last Updated:** 2025-11-22
**Status:** Not Started

---

## Task Checklist

### Phase 1: CauseEffectPage Cascade Tab (1.5 hours)

- [ ] **Task 1:** Add "Cascade" tab to CauseEffectPage
  - Use Material-UI Tabs component
  - Tabs: Details | Cascade | Related Entities

- [ ] **Task 2:** Create useFailureCascade.ts React Query hook
  - Fetch cascade data from API
  - Cache results (5 min TTL)

- [ ] **Task 3:** Add FailureCascadeGraph component to tab
  - Pass rootFailureId prop
  - Handle loading/error states

---

### Phase 2: D3.js Network Graph (1.5 hours)

- [ ] **Task 4:** Create FailureCascadeGraph.tsx component skeleton
  - SVG container with ref
  - Width/height responsive

- [ ] **Task 5:** Implement D3.js force simulation
  - forceSimulation with nodes
  - forceLink for edges
  - forceManyBody for repulsion
  - forceCenter for centering

- [ ] **Task 6:** Render nodes (circles)
  - Size based on RPN
  - Color based on severity
  - Labels with failure mode name

- [ ] **Task 7:** Render links (arrows)
  - SVG paths with arrowheads
  - Stroke width based on likelihood

- [ ] **Task 8:** Add zoom/pan behavior
  - d3.zoom() behavior
  - Zoom limits (0.5x to 3x)

- [ ] **Task 9:** Add node click handlers
  - Navigate to clicked failure mode
  - Update URL param

- [ ] **Task 10:** Add hover tooltips
  - Show: Name, RPN, Severity, Occurrence, Detection
  - Position tooltip near cursor

- [ ] **Task 11:** Add cumulative RPN display
  - Calculate total RPN along highlighted path
  - Show in header: "Total Cascade RPN: 660"

---

### Phase 3: Testing (30-45 min)

- [ ] **Task 12:** Create E2E test file
- [ ] **Task 13:** Test: Cascade graph renders
- [ ] **Task 14:** Test: Click node navigation works
- [ ] **Task 15:** Test: Zoom/pan works
- [ ] **Task 16:** Test: Tooltip shows on hover
- [ ] **Task 17:** Test: Cumulative RPN calculation
- [ ] **Task 18:** Run all tests

---

**Task Completion:** 0/18 (0%)
**Estimated Time Remaining:** 3-4 hours
