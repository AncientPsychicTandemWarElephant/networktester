# sow-239: Entity Relationship Graph

**SoW ID:** sow-239
**Wave:** 14.4 - Advanced Features
**Priority:** P1 (High)
**Estimated Effort:** 4-5 hours

---

## Executive Summary

Create a full-screen D3.js force-directed graph showing ALL entity relationships across the entire FMEA system. This visualization provides a "bird's eye view" of the entire data model.

**User Story:**
As a FMEA engineer, I want to visualize all entity relationships in one interactive graph, so that I can understand the complete system structure and identify relationship gaps.

---

## Implementation Phases

### Phase 1: New Page - RelationshipGraphPage (2 hours)

**Features:**
- Full-screen D3.js canvas
- Force-directed graph layout
- Nodes colored by entity type
- Edges labeled with relationship type
- Interactive zoom/pan
- Mini-map for navigation

**Node Types:**
- Components (blue)
- FailureModes (red)
- Requirements (green)
- UserStories (purple)
- DCPs (orange)
- Mitigations (yellow)
- Scenarios (teal)
- Commissioning (brown)

**Edge Types:**
- ComponentFailureLink
- RequirementComponentLink
- RequirementFailureLink
- DCPFailureLink
- DCPRequirementLink
- ScenarioComponent
- ScenarioFailure
- etc.

---

### Phase 2: D3.js Force Graph (1.5 hours)

**Force Layout:**
```tsx
const simulation = d3.forceSimulation(nodes)
  .force("link", d3.forceLink(links).distance(100))
  .force("charge", d3.forceManyBody().strength(-500))
  .force("center", d3.forceCenter(width / 2, height / 2))
  .force("collision", d3.forceCollide().radius(30));
```

**Interactions:**
- Click node → zoom to that entity's connections
- Click edge → navigate to source or target
- Drag node → reposition
- Search → highlight matching entities

---

### Phase 3: Filters & Controls (1 hour)

**Side Panel:**
- Entity type filter (checkboxes)
- Relationship type filter
- Search box (fuzzy search)
- Zoom controls (+/- buttons)
- Reset view button
- Export graph as PNG

**Legend:**
- Node colors by entity type
- Edge styles by relationship type

---

### Phase 4: Testing (30-45 min)

E2E tests for graph interactions and performance.

---

## Success Criteria

- [ ] Graph renders with 100+ nodes
- [ ] All entity types shown with correct colors
- [ ] Click node → zooms to connections
- [ ] Click edge → navigates to entity
- [ ] Filter by entity type works
- [ ] Search highlights entities
- [ ] Zoom/pan smooth (60fps)
- [ ] Mini-map shows current view
- [ ] Export to PNG works
- [ ] Performance < 2s for 500 nodes
- [ ] E2E tests pass

---

## Files to Create

**Frontend:**
- `packages/frontend/src/pages/RelationshipGraphPage.tsx` (NEW)
- `packages/frontend/src/pages/RelationshipGraphPage.css` (NEW)
- `packages/frontend/src/components/RelationshipGraph.tsx` (NEW - D3 component)
- `packages/frontend/src/hooks/useEntityRelationshipGraph.ts` (NEW - React Query)

**Backend:**
- `packages/backend/src/routes/relationshipGraph.ts` (NEW)
- `packages/backend/src/services/relationshipGraph.service.ts` (NEW)

**Testing:**
- `packages/frontend/e2e/phase15-relationship-graph.spec.ts` (NEW)

---

## Technical Considerations

**Database Queries:**
- Query ALL link tables
- Join with entity names
- Return unified graph structure

**API Response:**
```typescript
{
  nodes: Array<{
    id: string;
    label: string;
    type: 'component' | 'failuremode' | 'requirement' | ...;
    data: any; // Original entity data
  }>;
  links: Array<{
    source: string; // Node ID
    target: string; // Node ID
    type: string; // Link table name
  }>;
}
```

**Performance:**
- Cache graph data (10 min TTL)
- Virtual rendering for > 500 nodes
- Quadtree for collision detection
- WebWorker for force simulation (optional)

**D3.js Patterns:**
- Use enter/update/exit pattern
- Debounce simulation ticks
- Optimize SVG rendering
- Use Canvas for > 1000 nodes

---

## Estimated Timeline

- **Phase 1:** New page (2h)
- **Phase 2:** D3.js graph (1.5h)
- **Phase 3:** Filters (1h)
- **Phase 4:** Testing (30-45min)

**Total: 4-5 hours**
