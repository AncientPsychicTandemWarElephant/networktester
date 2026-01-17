# sow-227: Requirement ↔ FailureMode Navigation

**SoW ID:** sow-227
**Wave:** 14.2 - Critical Cross-Navigation
**Priority:** P0 (Critical)
**Estimated Effort:** 2-3 hours
**Dependencies:** None

---

## Executive Summary

Add bidirectional navigation between Requirements and Failure Modes. This enables tracking which failure modes could violate requirements and which requirements are affected by failures.

**User Story:**
As a FMEA engineer, I want to see which failure modes could violate a requirement, and which requirements are affected by a failure mode, so that I can ensure critical requirements have adequate failure coverage.

---

## Implementation Phases

### Phase 1: RequirementsPage → FailureModes (1 hour)

Add RelatedEntitiesPanel showing failure modes that could violate the selected requirement.

### Phase 2: CauseEffectPage → Requirements (1 hour)

Add RelatedEntitiesPanel showing requirements affected by the selected failure mode.

### Phase 3: Testing (30-45 min)

E2E tests for bidirectional navigation and safety-critical requirement tracking.

---

## Success Criteria

- [ ] Click requirement → see related failure modes
- [ ] Click failure mode → see affected requirements
- [ ] Panel shows severity/RPN of failures
- [ ] Empty state: "No failure modes violate this requirement"
- [ ] E2E tests pass

---

## Files to Modify

- `packages/frontend/src/pages/RequirementsPage.tsx`
- `packages/frontend/src/pages/CauseEffectPage.tsx`
- `packages/frontend/src/pages/RequirementsPage.css`
- `packages/frontend/src/pages/CauseEffectPage.css`
- `packages/frontend/e2e/phase15-requirement-failuremode-nav.spec.ts` (NEW)

---

## Technical Considerations

**Database:** Link table `RequirementFailureLink` (already exists)

**Note:** CauseEffectPage will accumulate multiple panels (Components, Requirements, Mitigations).

---

## Estimated Timeline

**Total: 2-3 hours**
