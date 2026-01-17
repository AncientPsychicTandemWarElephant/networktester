# sow-231: FailureMode → Mitigation Navigation

**SoW ID:** sow-231
**Wave:** 14.3 - High Priority Cross-Navigation
**Priority:** P1 (High)
**Estimated Effort:** 2-3 hours
**Dependencies:** None

---

## Executive Summary

Add navigation from Failure Modes to Mitigations. Show mitigation actions that address each failure mode with status and effectiveness tracking.

**User Story:**
As a FMEA engineer, I want to see all mitigation actions for a failure mode, including their status and effectiveness, so that I can track risk reduction efforts.

---

## Implementation Phases

### Phase 1: CauseEffectPage → Mitigations (1.5 hours)

Add RelatedEntitiesPanel showing mitigations for the selected failure mode.

**Additional Features:**
- Show mitigation status (Planned, In Progress, Complete)
- Show effectiveness rating
- Show RPN before/after mitigation
- Color code by status

---

### Phase 2: Testing (45 min)

E2E tests for mitigation tracking and RPN reduction verification.

---

## Success Criteria

- [ ] Click failure mode → see related mitigations
- [ ] Show mitigation status badges
- [ ] Show effectiveness rating (1-5 stars)
- [ ] Show RPN reduction (before → after)
- [ ] Click mitigation → navigate to MitigationsPage
- [ ] Empty state: "No mitigations planned"
- [ ] E2E tests pass

---

## Files to Modify

- `packages/frontend/src/pages/CauseEffectPage.tsx`
- `packages/frontend/src/pages/CauseEffectPage.css`
- `packages/frontend/e2e/phase15-failuremode-mitigation-nav.spec.ts` (NEW)

---

## Technical Considerations

**Database:** MitigationAction model has `causeEffectId` foreign key (already exists)

**CauseEffectPage Panels (4 total now):**
1. Related Components
2. Affected Requirements
3. Related DCPs
4. Mitigations ← NEW

**Custom Display:**
- Mitigation panel needs custom rendering (not just RelatedEntitiesPanel)
- Show status, effectiveness, RPN delta
- Group by status (Planned/In Progress/Complete)

---

## Estimated Timeline

**Total: 2-3 hours**
