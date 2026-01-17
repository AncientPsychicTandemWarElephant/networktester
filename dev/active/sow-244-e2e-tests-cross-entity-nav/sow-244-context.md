# sow-244: E2E Tests for Cross-Entity Navigation - Context

**Last Updated:** 2025-11-22

---

## Relevant File Paths

**Test Files (NEW):**
- `/packages/frontend/e2e/wave14/01-bidirectional-navigation.spec.ts`
- `/packages/frontend/e2e/wave14/02-multi-hop-navigation.spec.ts`
- `/packages/frontend/e2e/wave14/03-relationship-graph.spec.ts`
- `/packages/frontend/e2e/wave14/04-traceability-matrix.spec.ts`
- `/packages/frontend/e2e/wave14/05-quick-nav-sidebar.spec.ts`
- `/packages/frontend/e2e/wave14/06-timeline-view.spec.ts`
- `/packages/frontend/e2e/wave14/07-batch-editor.spec.ts`
- `/packages/frontend/e2e/wave14/08-accessibility.spec.ts`
- `/packages/frontend/e2e/wave14/09-performance.spec.ts`

**Test Fixtures:**
- `/packages/frontend/e2e/fixtures/wave14-test-data.ts`

**Existing Reference:**
- `/packages/frontend/e2e/` (existing test structure)

---

## Test Data Strategy

**Fixtures Required:**
- 100 Components (hierarchical tree)
- 50 Requirements (P0/P1/P2 mix)
- 80 Failure Modes (linked to components)
- 30 DCPs (various statuses)
- 40 Mitigations (linked to failures)
- 20 User Stories
- 25 Scenarios
- 15 Commissioning Activities

**Link Relationships:**
- 200+ ComponentFailureLink
- 150+ RequirementComponentLink
- 120+ RequirementFailureLink
- 80+ DCPFailureLink
- 60+ ScenarioComponent
- etc.

---

## Test Organization

### Page Object Model

**Example:**
```typescript
// pages/ComponentsPage.ts
export class ComponentsPage {
  async selectComponent(name: string) { ... }
  async verifyRelatedFailureModesPanel() { ... }
  async clickFailureModeInPanel(name: string) { ... }
}

// pages/CauseEffectPage.ts
export class CauseEffectPage {
  async selectFailureMode(name: string) { ... }
  async verifyRelatedComponentsPanel() { ... }
}
```

### Reusable Helpers

```typescript
// helpers/navigation.ts
export async function testBidirectionalNav(
  page: Page,
  sourceType: string,
  targetType: string
) {
  // Generic bidirectional nav test
}

export async function testMultiHopNav(
  page: Page,
  path: string[]
) {
  // Generic multi-hop test
}
```

---

## Performance Test Targets

**Graph Rendering:**
- 100 nodes: < 500ms
- 500 nodes: < 2s
- 1000 nodes: < 5s

**Panel Loading:**
- < 500ms for panel data fetch
- < 100ms for panel render

**Matrix Rendering:**
- 50x50: < 500ms
- 100x100: < 2s

**No UI Blocking:**
- UI remains responsive during data fetch
- Skeleton loaders shown
- No frozen interface

---

## Accessibility Test Coverage

**WCAG AA Compliance:**
- Keyboard navigation (all features)
- Screen reader announcements
- Focus management
- Color contrast (4.5:1 minimum)
- ARIA labels and roles
- Alternative text for images

---

## CI/CD Integration

**GitHub Actions Workflow:**
```yaml
name: Wave 14 E2E Tests
on: [pull_request]
jobs:
  e2e:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-node@v2
      - run: pnpm install
      - run: pnpm test:e2e:wave14
      - uses: actions/upload-artifact@v2
        if: failure()
        with:
          name: playwright-screenshots
          path: test-results/
```

---

## Coverage Targets

**Overall:** 85%+ for Wave 14 features
**Breakdown:**
- Navigation: 90%+ (critical path)
- Advanced features: 80%+
- Accessibility: 100% (WCAG AA)
- Performance: 100% (all targets met)

---

**Last Updated:** 2025-11-22
