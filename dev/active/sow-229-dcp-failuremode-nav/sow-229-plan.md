# sow-229: DCP ↔ FailureMode Navigation

**SoW ID:** sow-229
**Wave:** 14.2 - Critical Cross-Navigation
**Priority:** P0 (Critical)
**Estimated Effort:** 2-3 hours
**Dependencies:** None

---

## Executive Summary

Add bidirectional navigation between DCPs (Design Change Proposals) and Failure Modes. Link design changes to the failures they address.

**User Story:**
As a FMEA engineer, I want to see which failure modes a DCP addresses, and which DCPs address a failure mode, so that I can track design improvements and their impact on risk reduction.

---

## Implementation Phases

### Phase 1: DCPsPage → FailureModes (1 hour)
Add RelatedEntitiesPanel showing failure modes addressed by the selected DCP.

### Phase 2: CauseEffectPage → DCPs (1 hour)
Add RelatedEntitiesPanel showing DCPs that address the selected failure mode.

### Phase 3: Testing (30-45 min)
E2E tests for design change traceability.

---

## Success Criteria

- [ ] Click DCP → see addressed failure modes
- [ ] Click failure mode → see related DCPs
- [ ] Show DCP status (Proposed, Approved, Implemented)
- [ ] Show RPN reduction after DCP
- [ ] E2E tests pass

---

## Files to Modify

- `packages/frontend/src/pages/DCPsPage.tsx`
- `packages/frontend/src/pages/CauseEffectPage.tsx`
- `packages/frontend/src/pages/DCPsPage.css`
- `packages/frontend/e2e/phase15-dcp-failuremode-nav.spec.ts` (NEW)

---

## Technical Considerations

**Database:** Link table `DCPFailureLink` (already exists)

**Note:** CauseEffectPage now has 3 panels (Components, Requirements, DCPs).

---

## Estimated Timeline

**Total: 2-3 hours**
