# sow-235: Scenario ↔ Component Navigation

**SoW ID:** sow-235
**Wave:** 14.3 - High Priority Cross-Navigation
**Priority:** P1 (High)
**Estimated Effort:** 2-3 hours

---

## Executive Summary

Link scenarios to components. Track which components are involved in test scenarios.

---

## Implementation Phases

### Phase 1: ScenariosPage → Components (1 hour)
### Phase 2: ComponentsPage → Scenarios (1 hour)
### Phase 3: Testing (30-45 min)

---

## Success Criteria

- [ ] Bidirectional navigation works
- [ ] Show component hierarchy in scenarios
- [ ] E2E tests pass

---

## Files to Modify

- `packages/frontend/src/pages/ScenariosPage.tsx`
- `packages/frontend/src/pages/ComponentsPage.tsx`
- `packages/frontend/e2e/phase15-scenario-component-nav.spec.ts` (NEW)

**Database:** Link table `ScenarioComponent`

**Total: 2-3 hours**
