# sow-244: E2E Tests for Cross-Entity Navigation

**SoW ID:** sow-244
**Wave:** 14.5 - Final Polish & Testing
**Priority:** P0 (Critical)
**Estimated Effort:** 3-4 hours

---

## Executive Summary

Comprehensive Playwright test suite for all Wave 14 cross-entity navigation features. Ensures production quality and prevents regressions.

**User Story:**
As a developer, I want comprehensive E2E tests for all navigation features, so that I can confidently deploy and maintain the system.

---

## Implementation Phases

### Phase 1: Navigation Tests (1.5 hours)

**30+ Test Scenarios:**

**Bidirectional Navigation Tests (14 pairs):**
1. Component ↔ FailureMode (sow-225)
2. Requirement ↔ Component (sow-226)
3. Requirement ↔ FailureMode (sow-227)
4. UserStory ↔ Component (sow-228)
5. DCP ↔ FailureMode (sow-229)
6. DCP ↔ Requirement (sow-230)
7. FailureMode → Mitigation (sow-231)
8. Commissioning ↔ Mitigation (sow-232)
9. Commissioning ↔ Requirement (sow-233)
10. Scenario ↔ Component (sow-235)
11. Scenario ↔ FailureMode (sow-236)
12. Scenario ↔ Baseline (sow-237)
13. Scenario ↔ Mitigation (sow-238)
14. FailureMode Cascade (sow-234)

**Multi-Hop Navigation Tests:**
- Component → FailureMode → Requirement → DCP (4 hops)
- UserStory → Component → FailureMode → Mitigation (4 hops)
- 10 different multi-hop paths

---

### Phase 2: Advanced Feature Tests (1 hour)

**Relationship Graph (sow-239):**
- Graph renders with 100+ nodes
- Click node → zoom to connections
- Filter by entity type
- Search highlights nodes
- Export to PNG

**Traceability Matrix (sow-240):**
- All 4 tabs render
- Color coding correct
- Export to Excel (4 sheets)
- Coverage calculation accurate

**Quick Nav Sidebar (sow-241):**
- Sidebar opens (Ctrl+B)
- Recent entities displayed
- Quick search works (Ctrl+K)
- Favorites persist

**Timeline View (sow-242):**
- Timeline renders events
- Date range filter works
- Click event → navigate

**Batch Editor (sow-243):**
- Bulk link entities
- Bulk unlink entities
- Progress indicator

---

### Phase 3: Accessibility Tests (30 min)

**Keyboard Navigation:**
- Tab through all interactive elements
- Enter to activate buttons
- Arrow keys for navigation
- Esc to close panels

**Screen Reader:**
- ARIA labels present
- Announcements for state changes
- Descriptive link text

---

### Phase 4: Performance Tests (30 min)

**Load Time Tests:**
- Relationship graph < 2s for 500 nodes
- Panel loads < 500ms
- No UI blocking during data fetch
- Smooth scrolling (60fps)

**Large Dataset Tests:**
- 1000+ entities
- 100x100 traceability matrix
- 500+ cascade nodes

---

### Phase 5: Polish & Documentation (30 min)

**Test Documentation:**
- Test plan document
- Coverage report
- Known issues/limitations
- Regression test strategy

---

## Success Criteria

- [ ] 85%+ test coverage for Wave 14 features
- [ ] All bidirectional navigation tests pass
- [ ] All multi-hop navigation tests pass
- [ ] All advanced feature tests pass
- [ ] All accessibility tests pass
- [ ] All performance tests meet targets
- [ ] No critical bugs
- [ ] Test execution time < 15 min

---

## Files to Create

**E2E Test Files:**
- `packages/frontend/e2e/wave14/01-bidirectional-navigation.spec.ts` (NEW)
- `packages/frontend/e2e/wave14/02-multi-hop-navigation.spec.ts` (NEW)
- `packages/frontend/e2e/wave14/03-relationship-graph.spec.ts` (NEW)
- `packages/frontend/e2e/wave14/04-traceability-matrix.spec.ts` (NEW)
- `packages/frontend/e2e/wave14/05-quick-nav-sidebar.spec.ts` (NEW)
- `packages/frontend/e2e/wave14/06-timeline-view.spec.ts` (NEW)
- `packages/frontend/e2e/wave14/07-batch-editor.spec.ts` (NEW)
- `packages/frontend/e2e/wave14/08-accessibility.spec.ts` (NEW)
- `packages/frontend/e2e/wave14/09-performance.spec.ts` (NEW)

**Test Fixtures:**
- `packages/frontend/e2e/fixtures/wave14-test-data.ts` (NEW)

**Documentation:**
- `docs/testing/WAVE_14_TEST_PLAN.md` (NEW)
- `docs/testing/WAVE_14_COVERAGE_REPORT.md` (NEW)

---

## Test Scenarios Summary

**Total Tests:** 85+

**Breakdown:**
- Bidirectional navigation: 28 tests (2 per pair × 14 pairs)
- Multi-hop navigation: 10 tests
- Advanced features: 25 tests
- Accessibility: 12 tests
- Performance: 10 tests

**Execution Time:** ~10-15 minutes (parallel execution)

---

## Technical Considerations

**Test Data:**
- Create comprehensive fixtures
- 100+ components, requirements, failures, etc.
- Pre-linked relationships for testing

**Playwright Best Practices:**
- Use Page Object Model
- Reusable navigation helpers
- Screenshot on failure
- Video recording for CI/CD

**CI/CD Integration:**
- Run on every PR
- Parallel test execution
- Coverage reporting
- Automatic retry on flaky tests

---

## Estimated Timeline

- **Phase 1:** Navigation tests (1.5h)
- **Phase 2:** Advanced features (1h)
- **Phase 3:** Accessibility (30min)
- **Phase 4:** Performance (30min)
- **Phase 5:** Documentation (30min)

**Total: 3-4 hours**
