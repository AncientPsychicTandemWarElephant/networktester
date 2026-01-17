# sow-225: Component ↔ FailureMode Navigation

**SoW ID:** sow-225
**Wave:** 14.2 - Critical Cross-Navigation
**Priority:** P0 (Critical)
**Estimated Effort:** 2-3 hours
**Dependencies:** None (all pages exist)

---

## Executive Summary

Add bidirectional navigation between Components and Failure Modes using the RelatedEntitiesPanel pattern from Phase 15. This is the most critical navigation pair in FMEA analysis.

**User Story:**
As a FMEA engineer, I want to click a component and see all its failure modes, and click a failure mode to see which components it affects, so that I can quickly navigate the core FMEA relationship.

---

## Implementation Phases

### Phase 1: ComponentsPage → FailureModes (1 hour)

**Add RelatedEntitiesPanel to ComponentsPage:**

```tsx
// ComponentsPage.tsx
import { RelatedEntitiesPanel } from '../components/RelatedEntitiesPanel';

const [selectedComponent, setSelectedComponent] = useState<Component | null>(null);

// Add to grid config
const handleRowClick = (row: any) => {
  setSelectedComponent(row.data);
};

// Add to layout
<div className="split-panel-layout">
  <div className="grid-panel">
    <AGGridReact onRowClicked={handleRowClick} />
  </div>

  {selectedComponent && (
    <RelatedEntitiesPanel
      sourceEntity={{
        type: 'component',
        id: selectedComponent.id,
        name: selectedComponent.name
      }}
      targetEntityType="failuremode"
      linkTable="ComponentFailureLink"
      onNavigate={(failureMode) => navigate(`/cause-effect?id=${failureMode.id}`)}
    />
  )}
</div>
```

---

### Phase 2: CauseEffectPage → Components (1 hour)

**Add RelatedEntitiesPanel to CauseEffectPage:**

```tsx
// CauseEffectPage.tsx
import { RelatedEntitiesPanel } from '../components/RelatedEntitiesPanel';

const [selectedFailureMode, setSelectedFailureMode] = useState<CauseEffect | null>(null);

// Add to layout
{selectedFailureMode && (
  <RelatedEntitiesPanel
    sourceEntity={{
      type: 'failuremode',
      id: selectedFailureMode.id,
      name: selectedFailureMode.failureMode
    }}
    targetEntityType="component"
    linkTable="ComponentFailureLink"
    onNavigate={(component) => navigate(`/components?id=${component.id}`)}
  />
)}
```

---

### Phase 3: Testing (30-45 min)

**E2E Test Scenarios:**

1. **Forward Navigation (Component → FailureMode):**
   - Navigate to ComponentsPage
   - Click component "Engine" → verify 5 failure modes shown
   - Click failure mode "Overheating" → navigate to CauseEffectPage

2. **Reverse Navigation (FailureMode → Component):**
   - Navigate to CauseEffectPage
   - Click failure mode "Overheating" → verify 2 components shown
   - Click component "Engine" → navigate to ComponentsPage

3. **Multi-hop Navigation:**
   - Component A → FailureMode X → Component B → FailureMode Y (3 hops)

---

## Success Criteria

- [ ] Click component → see related failure modes panel
- [ ] Click failure mode in panel → navigate to CauseEffectPage
- [ ] Click failure mode → see related components panel
- [ ] Click component in panel → navigate to ComponentsPage
- [ ] Panel shows count (e.g., "5 Related Failure Modes")
- [ ] Panel empty state shows "No failure modes linked"
- [ ] E2E tests pass (3 scenarios)
- [ ] Keyboard navigation works (Tab, Enter)

---

## Files to Modify

**Frontend:**
- `packages/frontend/src/pages/ComponentsPage.tsx` (add RelatedEntitiesPanel)
- `packages/frontend/src/pages/CauseEffectPage.tsx` (add RelatedEntitiesPanel)
- `packages/frontend/src/pages/ComponentsPage.css` (split-panel layout)
- `packages/frontend/src/pages/CauseEffectPage.css` (split-panel layout)

**Testing:**
- `packages/frontend/e2e/phase15-component-failuremode-nav.spec.ts` (NEW)

---

## Technical Considerations

**Database:**
- Link table: `ComponentFailureLink` (already exists)
- Fields: componentId, causeEffectId

**RelatedEntitiesPanel:**
- Already exists from Phase 15 Waves 1-13
- Supports pagination, search, filtering
- Auto-fetches related entities via React Query

**Performance:**
- Panel lazy-loads (only when component selected)
- React Query caches results (5 min TTL)
- Virtual scrolling if > 100 items

**Accessibility:**
- ARIA labels for panel
- Keyboard navigation (Tab, Enter, Esc)
- Screen reader announcements

---

## Estimated Timeline

- **Phase 1:** ComponentsPage (1h)
- **Phase 2:** CauseEffectPage (1h)
- **Phase 3:** Testing (30-45min)

**Total: 2-3 hours**

---

## Design Pattern

This SoW follows the **Phase 15 Cross-Tab Navigation Pattern:**

1. Add state for selected entity
2. Add handleRowClick handler to grid
3. Add RelatedEntitiesPanel component
4. Add split-panel CSS layout
5. Wire up onNavigate handler
6. Test bidirectional navigation

**Reusable for all 14 navigation pairs in Wave 14.2-14.3!**
