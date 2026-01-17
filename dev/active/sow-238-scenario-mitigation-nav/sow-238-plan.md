# sow-238: Scenario ↔ Mitigation Navigation

**SoW ID:** sow-238
**Wave:** 14.3 - High Priority Cross-Navigation
**Priority:** P1 (High)
**Estimated Effort:** 2-3 hours

---

## Executive Summary

Link scenarios to mitigations. Track which mitigations are tested in scenarios.

---

## Implementation Phases

### Phase 1: ScenariosPage → Mitigations (1 hour)
### Phase 2: MitigationsPage → Scenarios (1 hour)
### Phase 3: Testing (30-45 min)

---

## Success Criteria

- [ ] Bidirectional navigation works
- [ ] Show mitigation test status
- [ ] Show effectiveness validation
- [ ] E2E tests pass

---

## Files to Modify

- `packages/frontend/src/pages/ScenariosPage.tsx`
- `packages/frontend/src/pages/MitigationsPage.tsx`
- `packages/frontend/e2e/phase15-scenario-mitigation-nav.spec.ts` (NEW)

**Database:** Link table `ScenarioMitigation`

**Total: 2-3 hours**
