# sow-233: Commissioning ↔ Requirement Navigation

**SoW ID:** sow-233
**Wave:** 14.3 - High Priority Cross-Navigation
**Priority:** P1 (High)
**Estimated Effort:** 2-3 hours

---

## Executive Summary

Link commissioning activities to requirements. Track which commissioning tasks verify requirement compliance.

---

## Implementation Phases

### Phase 1: CommissioningBoard → Requirements (1 hour)
### Phase 2: RequirementsPage → Commissioning (1 hour)
### Phase 3: Testing (30-45 min)

---

## Success Criteria

- [ ] Bidirectional navigation works
- [ ] Show verification status
- [ ] Highlight safety requirements
- [ ] E2E tests pass

---

## Files to Modify

- `packages/frontend/src/pages/CommissioningBoard.tsx`
- `packages/frontend/src/pages/RequirementsPage.tsx`
- `packages/frontend/e2e/phase15-commissioning-requirement-nav.spec.ts` (NEW)

**Database:** Link table `CommissioningActivityRequirement`

**Total: 2-3 hours**
