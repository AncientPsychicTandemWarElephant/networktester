# sow-234: FailureMode Cascade Visualization

**SoW ID:** sow-234
**Wave:** 14.3 - High Priority Cross-Navigation
**Priority:** P1 (High)
**Estimated Effort:** 3-4 hours

---

## Executive Summary

Visualize failure cascades using D3.js network graph. Show how one failure can trigger others, with cumulative RPN tracking.

**User Story:**
As a FMEA engineer, I want to visualize failure cascade chains, so that I can identify critical failure paths and understand cumulative risk.

---

## Implementation Phases

### Phase 1: CauseEffectPage Cascade Tab (1.5 hours)

Add "Failure Cascade" tab to CauseEffectPage showing D3.js network graph:
- Nodes = Failure modes
- Edges = Cascade links
- Node size = RPN value
- Node color = Severity
- Interactive: click node to navigate

---

### Phase 2: D3.js Network Graph (1.5 hours)

**Features:**
- Force-directed layout
- Zoom/pan controls
- Highlight cascade path
- Show cumulative RPN
- Mini-map for large cascades

**Visualization:**
```
Engine Overheating (RPN: 120)
  ↓
  → Oil Pressure Loss (RPN: 90)
      ↓
      → Bearing Failure (RPN: 200)
          ↓
          → Shaft Seizure (RPN: 250)

Total Cascade RPN: 660
```

---

### Phase 3: Testing (30-45 min)

E2E tests for cascade graph interactions.

---

## Success Criteria

- [ ] Cascade graph renders correctly
- [ ] Click node → navigate to that failure
- [ ] Show cumulative RPN along path
- [ ] Zoom/pan works
- [ ] Color coding by severity
- [ ] E2E tests pass

---

## Files to Create/Modify

**Frontend:**
- `packages/frontend/src/components/FailureCascadeGraph.tsx` (NEW)
- `packages/frontend/src/pages/CauseEffectPage.tsx` (add tab)
- `packages/frontend/src/hooks/useFailureCascade.ts` (NEW)

**Testing:**
- `packages/frontend/e2e/phase15-failure-cascade-viz.spec.ts` (NEW)

---

## Technical Considerations

**Database:** Link table `FailureCascadeLink`

**D3.js:**
- Use force-directed layout (d3.forceSimulation)
- SVG rendering with zoom behavior
- Reuse patterns from Phase 11 visualizations

**Performance:**
- Limit cascade depth to 5 levels
- Virtual rendering for > 100 nodes

---

## Estimated Timeline

- **Phase 1:** Cascade tab (1.5h)
- **Phase 2:** D3.js graph (1.5h)
- **Phase 3:** Testing (30-45min)

**Total: 3-4 hours**
