# sow-232: Commissioning ↔ Mitigation Navigation

**SoW ID:** sow-232
**Wave:** 14.3 - High Priority Cross-Navigation
**Priority:** P1 (High)
**Estimated Effort:** 2-3 hours
**Dependencies:** None

---

## Executive Summary

Link commissioning activities to mitigation actions. Track which commissioning tasks verify mitigation effectiveness.

**User Story:**
As a FMEA engineer, I want to link commissioning activities to mitigations, so that I can ensure mitigations are verified during commissioning.

---

## Implementation Phases

### Phase 1: CommissioningBoard → Mitigations (1 hour)
Add RelatedEntitiesPanel showing mitigations verified by commissioning activity.

### Phase 2: MitigationsPage → Commissioning (1 hour)
Add RelatedEntitiesPanel showing commissioning activities that verify the mitigation.

### Phase 3: Testing (30-45 min)
E2E tests for commissioning-mitigation verification tracking.

---

## Success Criteria

- [ ] Click commissioning activity → see related mitigations
- [ ] Click mitigation → see verification activities
- [ ] Show verification status
- [ ] E2E tests pass

---

## Files to Modify

- `packages/frontend/src/pages/CommissioningBoard.tsx`
- `packages/frontend/src/pages/MitigationsPage.tsx`
- `packages/frontend/e2e/phase15-commissioning-mitigation-nav.spec.ts` (NEW)

---

## Technical Considerations

**Database:** Link table `CommissioningActivityMitigation`

---

## Estimated Timeline

**Total: 2-3 hours**
