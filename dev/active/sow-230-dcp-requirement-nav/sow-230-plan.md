# sow-230: DCP ↔ Requirement Navigation

**SoW ID:** sow-230
**Wave:** 14.2 - Critical Cross-Navigation
**Priority:** P0 (Critical)
**Estimated Effort:** 2-3 hours
**Dependencies:** None

---

## Executive Summary

Add bidirectional navigation between DCPs and Requirements. Link design changes to the requirements they impact.

**User Story:**
As a FMEA engineer, I want to see which requirements a DCP affects, and which DCPs relate to a requirement, so that I can ensure design changes don't violate requirements and track requirement evolution.

---

## Implementation Phases

### Phase 1: DCPsPage → Requirements (1 hour)
Add RelatedEntitiesPanel showing requirements affected by the selected DCP.

### Phase 2: RequirementsPage → DCPs (1 hour)
Add RelatedEntitiesPanel showing DCPs related to the selected requirement.

### Phase 3: Testing (30-45 min)
E2E tests for DCP-requirement traceability.

---

## Success Criteria

- [ ] Click DCP → see affected requirements
- [ ] Click requirement → see related DCPs
- [ ] Show impact type (Improves/Affects/Violates)
- [ ] Highlight safety-critical requirements
- [ ] E2E tests pass

---

## Files to Modify

- `packages/frontend/src/pages/DCPsPage.tsx`
- `packages/frontend/src/pages/RequirementsPage.tsx`
- `packages/frontend/src/pages/DCPsPage.css`
- `packages/frontend/e2e/phase15-dcp-requirement-nav.spec.ts` (NEW)

---

## Technical Considerations

**Database:** Link table `DCPRequirementLink` (already exists)

**Note:**
- DCPsPage now has 2 panels (FailureModes, Requirements)
- RequirementsPage now has 3 panels (Components, FailureModes, DCPs)

---

## Estimated Timeline

**Total: 2-3 hours**
