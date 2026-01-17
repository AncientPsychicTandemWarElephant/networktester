# sow-237: Scenario ↔ Baseline Navigation

**SoW ID:** sow-237
**Wave:** 14.3 - High Priority Cross-Navigation
**Priority:** P1 (High)
**Estimated Effort:** 2-3 hours

---

## Executive Summary

Link scenarios to baselines. Track which baseline version scenarios test against.

---

## Implementation Phases

### Phase 1: ScenariosPage → Baselines (1 hour)
### Phase 2: BaselineManager → Scenarios (1 hour)
### Phase 3: Testing (30-45 min)

---

## Success Criteria

- [ ] Bidirectional navigation works
- [ ] Show baseline version compatibility
- [ ] E2E tests pass

---

## Files to Modify

- `packages/frontend/src/pages/ScenariosPage.tsx`
- `packages/frontend/src/pages/BaselineManager.tsx`
- `packages/frontend/e2e/phase15-scenario-baseline-nav.spec.ts` (NEW)

**Database:** Use versions table or create ScenarioBaseline link

**Total: 2-3 hours**
