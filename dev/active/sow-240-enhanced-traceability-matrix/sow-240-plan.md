# sow-240: Enhanced Traceability Matrix

**SoW ID:** sow-240
**Wave:** 14.4 - Advanced Features
**Priority:** P1 (High)
**Estimated Effort:** 3-4 hours

---

## Executive Summary

Enhance existing CoverageMatrixPage with multiple entity combination tabs. Currently shows only Requirements ↔ Components. Add 3 new tabs for complete traceability.

**User Story:**
As a FMEA engineer, I want to view traceability matrices for different entity combinations, so that I can verify complete coverage and identify gaps.

---

## Implementation Phases

### Phase 1: Multi-Tab Matrix Page (1.5 hours)

**Add Tabs to CoverageMatrixPage:**
1. Requirements ↔ Components (existing)
2. Requirements ↔ Failure Modes (NEW)
3. Components ↔ Test Plans (NEW)
4. Failure Modes ↔ Mitigations (NEW)

**Tab Layout:**
```tsx
<Tabs>
  <Tab label="Requirements ↔ Components">
    <MatrixGrid rows={requirements} cols={components} />
  </Tab>
  <Tab label="Requirements ↔ Failures">
    <MatrixGrid rows={requirements} cols={failureModes} />
  </Tab>
  <Tab label="Components ↔ Tests">
    <MatrixGrid rows={components} cols={testPlans} />
  </Tab>
  <Tab label="Failures ↔ Mitigations">
    <MatrixGrid rows={failureModes} cols={mitigations} />
  </Tab>
</Tabs>
```

---

### Phase 2: Matrix Features (1 hour)

**Color Coding:**
- Green: Full coverage (all linked)
- Yellow: Partial coverage
- Red: No coverage (gap)

**Cell Content:**
- Checkmark: Link exists
- X: No link
- Number: Link count (if multiple)

**Export:**
- Export all tabs to Excel (multi-sheet)
- Each tab becomes a worksheet
- Include coverage summary

---

### Phase 3: Coverage Metrics (30 min)

**Add Summary Panel:**
- Total coverage %
- Gaps count
- Most/least covered entities
- Coverage by priority

**Example:**
```
Requirements Coverage: 85%
  - P0 Requirements: 100%
  - P1 Requirements: 80%
  - P2 Requirements: 60%

Gaps: 15 requirements not implemented
Most covered: REQ-001 (5 components)
Least covered: REQ-042 (0 components)
```

---

### Phase 4: Testing (45 min)

E2E tests for all matrix tabs and export functionality.

---

## Success Criteria

- [ ] 4 matrix tabs render correctly
- [ ] Color coding by coverage level
- [ ] Cell click → navigate to entity
- [ ] Export to Excel (4 sheets)
- [ ] Coverage summary accurate
- [ ] Performance < 2s for 100x100 matrix
- [ ] E2E tests pass

---

## Files to Modify

**Frontend:**
- `packages/frontend/src/pages/CoverageMatrixPage.tsx` (enhance existing)
- `packages/frontend/src/components/MatrixGrid.tsx` (make reusable)
- `packages/frontend/src/hooks/useCoverageMatrix.ts` (add new combos)

**Backend:**
- `packages/backend/src/services/coverageMatrix.service.ts` (add new matrix types)

**Testing:**
- `packages/frontend/e2e/phase15-enhanced-traceability-matrix.spec.ts` (NEW)

---

## Technical Considerations

**Database Queries:**
- Query link tables for each combination
- Calculate coverage percentages
- Group by priority

**Excel Export:**
- Use xlsx library (already available)
- Create workbook with 4 sheets
- Apply cell styles (colors)

**Performance:**
- Cache matrix data (5 min TTL)
- Virtual scrolling for large matrices
- Lazy load tabs (only active tab fetches data)

---

## Estimated Timeline

- **Phase 1:** Multi-tab (1.5h)
- **Phase 2:** Features (1h)
- **Phase 3:** Metrics (30min)
- **Phase 4:** Testing (45min)

**Total: 3-4 hours**
