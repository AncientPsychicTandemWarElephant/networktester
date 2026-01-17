# sow-226: Requirement ↔ Component Navigation

**SoW ID:** sow-226
**Wave:** 14.2 - Critical Cross-Navigation
**Priority:** P0 (Critical)
**Estimated Effort:** 2-3 hours
**Dependencies:** None (all pages exist)

---

## Executive Summary

Add bidirectional navigation between Requirements and Components. This enables traceability from requirements to implementation and vice versa.

**User Story:**
As a FMEA engineer, I want to click a requirement and see which components implement it, and click a component to see which requirements it satisfies, so that I can verify requirement coverage and component purpose.

---

## Implementation Phases

### Phase 1: RequirementsPage → Components (1 hour)

Add RelatedEntitiesPanel to show components that implement the selected requirement.

**Layout:**
```tsx
<RelatedEntitiesPanel
  sourceEntity={{ type: 'requirement', id: req.id, name: req.title }}
  targetEntityType="component"
  linkTable="RequirementComponentLink"
  title="Implementing Components"
  onNavigate={(comp) => navigate(`/components?id=${comp.id}`)}
/>
```

---

### Phase 2: ComponentsPage → Requirements (1 hour)

Add RelatedEntitiesPanel to show requirements satisfied by the selected component.

**Layout:**
```tsx
<RelatedEntitiesPanel
  sourceEntity={{ type: 'component', id: comp.id, name: comp.name }}
  targetEntityType="requirement"
  linkTable="RequirementComponentLink"
  title="Satisfied Requirements"
  onNavigate={(req) => navigate(`/requirements?id=${req.id}`)}
/>
```

---

### Phase 3: Testing (30-45 min)

**E2E Test Scenarios:**
1. Requirement → Components → Requirement (round-trip)
2. Component with multiple requirements
3. Requirement with no implementing components (empty state)

---

## Success Criteria

- [ ] Click requirement → see implementing components panel
- [ ] Click component in panel → navigate to ComponentsPage
- [ ] Click component → see satisfied requirements panel
- [ ] Click requirement in panel → navigate to RequirementsPage
- [ ] Panel shows count (e.g., "3 Implementing Components")
- [ ] Panel empty state shows "No components implement this requirement"
- [ ] E2E tests pass
- [ ] Keyboard navigation works

---

## Files to Modify

**Frontend:**
- `packages/frontend/src/pages/RequirementsPage.tsx`
- `packages/frontend/src/pages/RequirementsPage.css`
- `packages/frontend/src/pages/ComponentsPage.tsx` (add second panel)
- `packages/frontend/src/pages/ComponentsPage.css`

**Testing:**
- `packages/frontend/e2e/phase15-requirement-component-nav.spec.ts` (NEW)

---

## Technical Considerations

**Database:**
- Link table: `RequirementComponentLink` (already exists)
- Fields: requirementId, componentId

**Note:** ComponentsPage will have TWO RelatedEntitiesPanels:
1. Related Failure Modes (sow-225)
2. Related Requirements (sow-226)

Use tabbed interface or collapsible panels to avoid clutter.

---

## Estimated Timeline

- **Phase 1:** RequirementsPage (1h)
- **Phase 2:** ComponentsPage (1h)
- **Phase 3:** Testing (30-45min)

**Total: 2-3 hours**
