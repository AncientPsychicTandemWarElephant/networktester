# sow-225: Component ↔ FailureMode Navigation - Context

**Last Updated:** 2025-11-22
**Status:** Ready for Implementation

---

## Relevant File Paths

**Frontend Pages:**
- `/packages/frontend/src/pages/ComponentsPage.tsx` - Add RelatedEntitiesPanel
- `/packages/frontend/src/pages/CauseEffectPage.tsx` - Add RelatedEntitiesPanel
- `/packages/frontend/src/pages/ComponentsPage.css` - Split-panel layout
- `/packages/frontend/src/pages/CauseEffectPage.css` - Split-panel layout

**Shared Component:**
- `/packages/frontend/src/components/RelatedEntitiesPanel.tsx` - Already exists from Phase 15

**Database:**
- `/packages/backend/prisma/schema.prisma` - ComponentFailureLink table (verified exists)

**Testing:**
- `/packages/frontend/e2e/phase15-component-failuremode-nav.spec.ts` - NEW

---

## Architecture Decisions

### Why RelatedEntitiesPanel Pattern?

**Decision:** Use RelatedEntitiesPanel component for all cross-entity navigation

**Rationale:**
- Consistent UX across all navigation pairs
- Reusable component reduces code duplication
- Built-in features: pagination, search, lazy loading
- React Query integration for caching
- Already implemented and tested in Phase 15 Waves 1-13

**Benefits:**
- Implement 14 navigation pairs with same pattern
- Less testing needed (component already tested)
- Faster development (1-2 hours per SoW)

---

### Split-Panel Layout Strategy

**Decision:** Use CSS Grid split-panel layout (70% grid, 30% panel)

**Rationale:**
- Grid remains primary focus (left side)
- Panel shows related entities (right side)
- Panel collapses when no entity selected
- Responsive: stacks vertically on mobile

**CSS Pattern:**
```css
.split-panel-layout {
  display: grid;
  grid-template-columns: 70% 30%;
  gap: 1rem;
}

@media (max-width: 768px) {
  .split-panel-layout {
    grid-template-columns: 1fr;
  }
}
```

---

### Link Table: ComponentFailureLink

**Database Schema (Verified):**
```prisma
model ComponentFailureLink {
  id            String      @id @default(uuid())
  componentId   String
  causeEffectId String
  createdAt     DateTime    @default(now())

  component     Component   @relation(fields: [componentId], references: [id])
  causeEffect   CauseEffect @relation(fields: [causeEffectId], references: [id])

  @@unique([componentId, causeEffectId])
}
```

**No migrations needed** - table already exists!

---

## API Contracts

**Existing Endpoints (Phase 15):**

### GET /api/v1/components/:id/failure-modes

**Response:**
```typescript
{
  failureModes: CauseEffect[];
  total: number;
}
```

### GET /api/v1/cause-effects/:id/components

**Response:**
```typescript
{
  components: Component[];
  total: number;
}
```

**Note:** These endpoints already implemented in Phase 15. No backend changes needed!

---

## Integration Points

### ComponentsPage Integration

**Add to imports:**
```tsx
import { RelatedEntitiesPanel } from '../components/RelatedEntitiesPanel';
```

**Add state:**
```tsx
const [selectedComponent, setSelectedComponent] = useState<Component | null>(null);
```

**Add handler:**
```tsx
const handleRowClick = (event: any) => {
  setSelectedComponent(event.data);
};
```

**Add to layout:**
```tsx
<div className="split-panel-layout">
  <div className="grid-panel">
    <AGGridReact onRowClicked={handleRowClick} ... />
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
      title="Related Failure Modes"
      onNavigate={(fm) => navigate(`/cause-effect?id=${fm.id}`)}
    />
  )}
</div>
```

---

### CauseEffectPage Integration

**Same pattern, reversed:**
```tsx
<RelatedEntitiesPanel
  sourceEntity={{
    type: 'failuremode',
    id: selectedFailureMode.id,
    name: selectedFailureMode.failureMode
  }}
  targetEntityType="component"
  linkTable="ComponentFailureLink"
  title="Related Components"
  onNavigate={(comp) => navigate(`/components?id=${comp.id}`)}
/>
```

---

## Dependencies

**npm packages:**
- None (all existing)

**Internal Dependencies:**
- RelatedEntitiesPanel component (Phase 15)
- useRelatedEntities hook (Phase 15)
- React Query (already used)

---

## Performance Considerations

**Lazy Loading:**
- Panel only fetches data when component selected
- React Query caches results (5 min TTL)
- Avoids loading all relationships upfront

**Virtual Scrolling:**
- AG Grid handles large datasets efficiently
- Panel uses virtual scrolling if > 100 related entities

**Navigation Performance:**
- Navigate with URL params: `/cause-effect?id=123`
- Target page pre-selects entity (instant feedback)

---

## Testing Strategy

**E2E Tests (Playwright):**

**Test 1: Forward Navigation**
1. Navigate to /components
2. Click component "Engine"
3. Verify RelatedEntitiesPanel appears
4. Verify panel shows "5 Related Failure Modes"
5. Click failure mode "Overheating"
6. Verify navigation to /cause-effect?id=xyz
7. Verify "Overheating" selected

**Test 2: Reverse Navigation**
1. Navigate to /cause-effect
2. Click failure mode "Overheating"
3. Verify RelatedEntitiesPanel appears
4. Verify panel shows "2 Related Components"
5. Click component "Engine"
6. Verify navigation to /components?id=abc
7. Verify "Engine" selected

**Test 3: Multi-hop Navigation**
1. Component A → Failure Mode X → Component B → Failure Mode Y
2. Verify each hop works correctly
3. Verify selected entity persists across navigation

**Coverage Target:** 85%+

---

## Notes

- ComponentFailureLink table created in Phase 8.0 (Foundation Fixes)
- RelatedEntitiesPanel component implemented in Phase 15
- This is the first of 14 cross-entity navigation pairs
- Pattern will be replicated for SoWs 226-238
- No backend work needed (endpoints exist)
- Estimated time: 2-3 hours (frontend only)

---

**Last Updated:** 2025-11-22
