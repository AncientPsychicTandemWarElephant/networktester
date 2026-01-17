# sow-236: Scenario ↔ FailureMode Navigation

**SoW ID:** sow-236
**Wave:** 14.3 - High Priority Cross-Navigation
**Priority:** P1 (High)
**Estimated Effort:** 2-3 hours

---

## Executive Summary

Link scenarios to failure modes. Track which failure modes are tested in scenarios.

---

## Implementation Phases

### Phase 1: ScenariosPage → FailureModes (1 hour)
### Phase 2: CauseEffectPage → Scenarios (1 hour)
### Phase 3: Testing (30-45 min)

---

## Success Criteria

- [ ] Bidirectional navigation works
- [ ] Show test coverage for failure modes
- [ ] E2E tests pass

---

## Files to Modify

- `packages/frontend/src/pages/ScenariosPage.tsx`
- `packages/frontend/src/pages/CauseEffectPage.tsx`
- `packages/frontend/e2e/phase15-scenario-failuremode-nav.spec.ts` (NEW)

**Database:** Link table `ScenarioFailure`

**Total: 2-3 hours**
