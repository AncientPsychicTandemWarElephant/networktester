# SoW: Entity Relationship Graph Page

**Created:** 2025-11-23
**Status:** PLANNED
**Estimated Time:** 3-4 hours
**Priority:** P2 (Medium) - Navigation link exists but page is missing

## Executive Summary

The Navigation component has a link to `/entity-graph` (line 98 of Navigation.tsx), but no corresponding Route exists in App.tsx, causing a "No routes matched location" error. This SoW implements the Entity Graph page - an interactive D3.js network visualization showing relationships between all entities in the FMEA system (Components, Failures, Causes, Mitigations, Requirements, etc.).

## Problem Statement

**Current Issue:**
- Navigation has "Entity Graph" link with 🕸️ icon
- Clicking link shows blank page with console error: "No routes matched location '/entity-graph'"
- No Route defined in App.tsx for `/entity-graph`
- No EntityGraphPage component exists

**Root Cause:**
- Phase 11 (D3.js Visualizations) included entity graph in planning but never implemented
- Navigation link was added anticipating the feature
- Feature was marked complete before implementation

**Impact:**
- Broken navigation link creates poor user experience
- Users cannot visualize entity relationships
- Missing key FMEA analysis tool for understanding system complexity

## What is the Entity Graph?

The Entity Graph is an interactive network visualization that shows:

**Nodes (Entities):**
- Components (blue circles)
- Failure Modes (red circles)
- Root Causes (orange circles)
- Mitigations (green circles)
- Requirements (purple circles)
- Test Plans (yellow circles)
- User Stories (cyan circles)

**Edges (Relationships):**
- Component → Failure Mode (solid line)
- Failure → Root Cause (dashed line)
- Failure → Mitigation (arrow line)
- Requirement → Component (dotted line)
- Test Plan → Failure (arrow line)
- And more...

**Interactions:**
- Hover node → highlight connected nodes and edges
- Click node → show detail panel with entity information
- Drag nodes → reposition graph manually
- Zoom/pan → navigate large graphs
- Filter by entity type (toggle visibility)
- Search nodes by name
- Export graph as PNG/SVG

## Implementation Phases

### Phase 1: Page Setup & Route (30 mins)

**Tasks:**
- [ ] Create `/packages/frontend/src/pages/EntityGraphPage.tsx`
- [ ] Add basic page structure with header, breadcrumb, filters
- [ ] Add Route in App.tsx: `<Route path="/entity-graph" element={<EntityGraphPage />} />`
- [ ] Add page-specific CSS file
- [ ] Test navigation link works (no more 404)

**Deliverables:**
- Empty EntityGraphPage with proper layout
- Route registered and working
- Page accessible from Navigation

### Phase 2: Backend Endpoint (45-60 mins)

**Tasks:**
- [ ] Create `/packages/backend/src/routes/entityGraph.routes.ts`
- [ ] Create service function `getEntityGraph(projectId, filters?)`
- [ ] Query all entities and relationships from database
- [ ] Build graph data structure:
  ```typescript
  {
    nodes: [
      { id: 'comp_1', type: 'component', label: 'Motor Assembly', data: {...} },
      { id: 'fail_1', type: 'failure', label: 'Overheating', data: {...} },
      // ...
    ],
    edges: [
      { source: 'comp_1', target: 'fail_1', type: 'causes', strength: 8 },
      // ...
    ]
  }
  ```
- [ ] Add endpoint: `GET /api/entity-graph/data?projectId=...`
- [ ] Register router in index.ts
- [ ] Test with curl

**API Response Format:**
```json
{
  "success": true,
  "data": {
    "nodes": [
      {
        "id": "comp_abc123",
        "type": "component",
        "label": "Electric Motor",
        "group": "component",
        "metadata": {
          "status": "verified",
          "riskLevel": "high"
        }
      },
      {
        "id": "fail_def456",
        "type": "failure",
        "label": "Motor overheating",
        "group": "failure",
        "metadata": {
          "severity": 10,
          "occurrence": 5,
          "rpn": 150
        }
      }
    ],
    "edges": [
      {
        "id": "edge_1",
        "source": "comp_abc123",
        "target": "fail_def456",
        "type": "component-failure",
        "label": "can fail as",
        "strength": 8
      }
    ],
    "stats": {
      "totalNodes": 125,
      "totalEdges": 243,
      "byType": {
        "component": 25,
        "failure": 40,
        "cause": 30,
        "mitigation": 15,
        "requirement": 10,
        "testPlan": 5
      }
    }
  }
}
```

### Phase 3: React Query Hook (15 mins)

**Tasks:**
- [ ] Create `/packages/frontend/src/hooks/useEntityGraph.ts`
- [ ] Add `useEntityGraph(projectId, filters?)` hook
- [ ] Use React Query for data fetching and caching
- [ ] Add loading/error states

**Hook Signature:**
```typescript
export function useEntityGraph(filters?: EntityGraphFilters) {
  const { activeProject } = useProject()

  return useQuery({
    queryKey: ['entity-graph', activeProject?.id, filters],
    queryFn: async () => {
      const response = await axios.get(`${API_BASE_URL}/entity-graph/data`, {
        params: { projectId: activeProject?.id, ...filters }
      })
      return response.data.data
    },
    enabled: !!activeProject,
    staleTime: 60000
  })
}
```

### Phase 4: D3.js Network Visualization (90-120 mins)

**Tasks:**
- [ ] Create `/packages/frontend/src/components/EntityGraph/EntityGraphVisualization.tsx`
- [ ] Set up D3.js force simulation
- [ ] Render nodes as SVG circles with colors by type
- [ ] Render edges as SVG lines (styled by type)
- [ ] Add zoom/pan behavior
- [ ] Add drag behavior for nodes
- [ ] Add hover effects (highlight connected nodes)
- [ ] Add click handler (show detail panel)
- [ ] Implement force layout parameters (charge, link distance, etc.)
- [ ] Add node labels (show on hover or zoom)

**D3.js Force Simulation:**
```typescript
const simulation = d3.forceSimulation(nodes)
  .force('link', d3.forceLink(edges).id(d => d.id).distance(100))
  .force('charge', d3.forceManyBody().strength(-300))
  .force('center', d3.forceCenter(width / 2, height / 2))
  .force('collision', d3.forceCollide().radius(30))
```

**Node Styling:**
```typescript
const nodeColors = {
  component: '#3B82F6',    // blue
  failure: '#EF4444',      // red
  cause: '#F97316',        // orange
  mitigation: '#10B981',   // green
  requirement: '#8B5CF6',  // purple
  testPlan: '#F59E0B',     // yellow
  userStory: '#06B6D4'     // cyan
}
```

### Phase 5: Filters & Controls (30-45 mins)

**Tasks:**
- [ ] Add entity type toggle buttons (show/hide by type)
- [ ] Add search input (filter nodes by name)
- [ ] Add layout algorithm selector (force-directed, hierarchical, radial)
- [ ] Add edge type filter (show only specific relationship types)
- [ ] Add zoom controls (+/- buttons, reset)
- [ ] Add legend showing node colors and edge types
- [ ] Add stats display (X nodes, Y edges)

**Filter UI:**
```typescript
<div className="graph-controls">
  <div className="entity-filters">
    <button onClick={() => toggleType('component')}>
      Components (25) {visibleTypes.has('component') ? '✓' : '○'}
    </button>
    <button onClick={() => toggleType('failure')}>
      Failures (40) {visibleTypes.has('failure') ? '✓' : '○'}
    </button>
    {/* ... */}
  </div>

  <input
    type="search"
    placeholder="Search entities..."
    onChange={handleSearch}
  />

  <select value={layout} onChange={handleLayoutChange}>
    <option value="force">Force-Directed</option>
    <option value="hierarchical">Hierarchical</option>
    <option value="radial">Radial</option>
  </select>
</div>
```

### Phase 6: Detail Panel & Export (30 mins)

**Tasks:**
- [ ] Create detail panel component (slide-in from right)
- [ ] Show selected entity details (name, type, metadata, relationships)
- [ ] Add "View Full Details" link (navigate to entity detail page)
- [ ] Add export button (download as PNG or SVG)
- [ ] Implement PNG export using html2canvas
- [ ] Implement SVG export (serialize SVG element)

**Detail Panel:**
```typescript
{selectedNode && (
  <div className="detail-panel">
    <h3>{selectedNode.label}</h3>
    <div className="entity-type">{selectedNode.type}</div>

    <div className="metadata">
      {/* Show type-specific metadata */}
      {selectedNode.type === 'failure' && (
        <>
          <div>Severity: {selectedNode.metadata.severity}</div>
          <div>RPN: {selectedNode.metadata.rpn}</div>
        </>
      )}
    </div>

    <div className="relationships">
      <h4>Connected To:</h4>
      <ul>
        {getConnectedNodes(selectedNode.id).map(node => (
          <li key={node.id}>{node.label}</li>
        ))}
      </ul>
    </div>

    <button onClick={() => navigate(`/${selectedNode.type}s/${selectedNode.id}`)}>
      View Full Details
    </button>
  </div>
)}
```

### Phase 7: Testing & Polish (30 mins)

**Tasks:**
- [ ] Test with empty project (show "No entities to display")
- [ ] Test with small project (5-10 entities)
- [ ] Test with medium project (50-100 entities)
- [ ] Test with large project (200+ entities) - verify performance
- [ ] Test all entity type filters
- [ ] Test search functionality
- [ ] Test node drag and zoom
- [ ] Test detail panel navigation
- [ ] Test export (PNG and SVG)
- [ ] Verify responsive layout
- [ ] Check console for errors

## Success Criteria

- [ ] Route `/entity-graph` exists and renders without errors
- [ ] Backend endpoint returns graph data with nodes and edges
- [ ] D3.js visualization renders interactive network graph
- [ ] Nodes colored by entity type
- [ ] Edges styled by relationship type
- [ ] Hover shows node labels and highlights connections
- [ ] Click node shows detail panel
- [ ] Drag nodes repositions graph
- [ ] Zoom/pan works smoothly
- [ ] Entity type filters toggle node visibility
- [ ] Search filters nodes by name
- [ ] Export to PNG works
- [ ] Export to SVG works
- [ ] Performance acceptable for 200+ node graphs
- [ ] No console errors

## Technical Considerations

**D3.js Force Simulation:**
- Use `d3.forceSimulation` for automatic layout
- Tune force parameters for good visual distribution
- Use `d3.drag` for node dragging
- Use `d3.zoom` for pan/zoom
- Throttle simulation ticks for better performance

**Performance Optimization:**
- Limit nodes to 500 max (add pagination if needed)
- Use canvas rendering for large graphs (instead of SVG)
- Implement virtual scrolling for detail panel lists
- Debounce search input
- Memoize filter calculations

**Database Queries:**
- Query all link tables: ComponentFailureLink, FailureCauseLink, etc.
- Include soft delete filter (`deletedAt: null`)
- Use Prisma `include` to fetch related data efficiently
- Consider caching graph data (changes infrequently)

**Accessibility:**
- Use semantic HTML for controls
- Add ARIA labels to buttons and SVG elements
- Support keyboard navigation (Tab to focus nodes)
- Provide screen reader friendly node/edge descriptions
- Add skip link to bypass visualization

## Dependencies

**Frontend:**
- `d3` (already installed) - Network visualization
- `html2canvas` (may need install) - PNG export
- React Query - Data fetching
- React Router - Navigation

**Backend:**
- Prisma - Database queries
- Express - Routing

**Optional:**
- `react-force-graph` - Alternative to raw D3.js (easier but less flexible)
- `cytoscape` - Another graph library option

## Files to Create/Modify

**Create:**
- `/packages/frontend/src/pages/EntityGraphPage.tsx` (~300 lines)
- `/packages/frontend/src/pages/EntityGraphPage.css` (~150 lines)
- `/packages/frontend/src/components/EntityGraph/EntityGraphVisualization.tsx` (~400 lines)
- `/packages/frontend/src/components/EntityGraph/EntityGraphFilters.tsx` (~150 lines)
- `/packages/frontend/src/components/EntityGraph/EntityDetailPanel.tsx` (~200 lines)
- `/packages/frontend/src/hooks/useEntityGraph.ts` (~50 lines)
- `/packages/backend/src/routes/entityGraph.routes.ts` (~100 lines)
- `/packages/backend/src/services/entityGraph.service.ts` (~250 lines)

**Modify:**
- `/packages/frontend/src/App.tsx` (add 1 route, +3 lines)
- `/packages/backend/src/index.ts` (register router, +2 lines)

**Total New Code:** ~1,600 lines

## Estimated Timeline

- **Phase 1:** 30 mins (page setup)
- **Phase 2:** 45-60 mins (backend endpoint)
- **Phase 3:** 15 mins (React Query hook)
- **Phase 4:** 90-120 mins (D3.js visualization)
- **Phase 5:** 30-45 mins (filters & controls)
- **Phase 6:** 30 mins (detail panel & export)
- **Phase 7:** 30 mins (testing)

**Total: 3-4.5 hours**

## Risk Assessment

**Medium Risk:**
- D3.js force simulation can be tricky to tune (charge, distance parameters)
- Performance issues with large graphs (200+ nodes)
- Complex edge crossing in dense graphs (hard to read)

**Mitigation:**
- Start with simple force layout, iterate based on testing
- Add node limit warning for graphs > 500 nodes
- Offer alternative layouts (hierarchical, radial) for dense graphs
- Consider using `react-force-graph` library for faster implementation

## Future Enhancements (Out of Scope)

**Not Implementing Now:**
- 3D graph visualization (use `force-graph-3d`)
- Graph clustering/grouping by module
- Shortest path highlighting between two nodes
- Time-based animation (show graph evolution over time)
- Graph diff (compare two project versions)
- Community detection algorithms
- Export to Cytoscape/Gephi formats
- Real-time collaboration (multiple users editing graph)

## Notes

- Entity Graph is a power-user feature for system complexity analysis
- Most users will use simpler visualizations (fishbone, tree)
- Graph is read-only (no editing relationships)
- Focus on clarity over completeness for dense graphs
- Provide "View in Fishbone" / "View in Tree" alternatives
