# SoW: Entity Graph Page - Technical Context

**Last Updated:** 2025-11-23 14:15

## Problem Context

**Discovery:**
- User navigated to Entity Graph tab and saw console error: "No routes matched location '/entity-graph'"
- Navigation.tsx has link at line 98: `<NavLink to="/entity-graph">`
- App.tsx has NO corresponding `<Route path="/entity-graph">` definition
- No EntityGraphPage component exists in codebase

**Why This Is Missing:**
- Phase 11 (D3.js Visualizations) included entity graph in original planning
- Navigation link was added anticipating the feature
- Feature was never implemented but phase marked "100% complete"
- Similar to Risk Assessment endpoints (also Phase 11, also missing)

## Relevant File Paths

**Frontend (To Be Created):**
```
/packages/frontend/src/pages/EntityGraphPage.tsx  (NEW FILE)
/packages/frontend/src/pages/EntityGraphPage.css  (NEW FILE)
/packages/frontend/src/components/EntityGraph/EntityGraphVisualization.tsx  (NEW FILE)
/packages/frontend/src/components/EntityGraph/EntityGraphFilters.tsx  (NEW FILE)
/packages/frontend/src/components/EntityGraph/EntityDetailPanel.tsx  (NEW FILE)
/packages/frontend/src/hooks/useEntityGraph.ts  (NEW FILE)
```

**Frontend (To Modify):**
```
/packages/frontend/src/App.tsx
  - Line 162: Add <Route path="/entity-graph" element={<EntityGraphPage />} />
```

**Backend (To Be Created):**
```
/packages/backend/src/routes/entityGraph.routes.ts  (NEW FILE)
/packages/backend/src/services/entityGraph.service.ts  (NEW FILE)
```

**Backend (To Modify):**
```
/packages/backend/src/index.ts
  - Register entityGraph router at /api/entity-graph
```

**Reference Files (Existing Patterns):**
```
/packages/frontend/src/pages/VisualizationsPage.tsx
  - Example of D3.js visualization page structure

/packages/backend/src/services/causeEffect.service.ts
  - Example of querying relationships via link tables
```

## Architecture Decisions

### Graph Data Structure

**Decision:** Use node-link graph model (nodes + edges arrays)

**Rationale:**
- Standard format for D3.js force simulation
- Easy to serialize to JSON
- Supports arbitrary metadata per node/edge
- Compatible with other graph libraries (Cytoscape, vis.js)

**Node Structure:**
```typescript
interface GraphNode {
  id: string                  // Entity ID (e.g., "comp_abc123")
  type: EntityType            // "component" | "failure" | "cause" | etc.
  label: string               // Display name
  group: string               // For D3 color grouping
  metadata: Record<string, any>  // Type-specific data
}
```

**Edge Structure:**
```typescript
interface GraphEdge {
  id: string                  // Unique edge ID
  source: string              // Source node ID
  target: string              // Target node ID
  type: RelationshipType      // "component-failure" | "failure-cause" | etc.
  label?: string              // Edge label (e.g., "causes", "mitigates")
  strength?: number           // Link strength (1-10)
}
```

### Force Simulation vs Other Layouts

**Decision:** Use D3.js force-directed layout as primary, offer alternatives

**Rationale:**
- Force-directed is most intuitive for general graphs
- Handles arbitrary graph structures
- Built-in collision detection
- Easy to implement with d3.forceSimulation

**Alternatives to offer:**
- **Hierarchical (Tree):** Good for component hierarchies, but fails for cyclic graphs
- **Radial:** Good for hub-and-spoke patterns (central failure with many causes)
- **Manual:** Let user drag nodes, freeze simulation

**Implementation:**
```typescript
const layouts = {
  force: () => d3.forceSimulation(nodes)
    .force('link', d3.forceLink(edges))
    .force('charge', d3.forceManyBody())
    .force('center', d3.forceCenter()),

  hierarchical: () => d3.tree()
    .size([width, height]),

  radial: () => d3.forceRadial(radius, centerX, centerY)
}
```

### Performance Strategy

**Decision:** Limit graph to 500 nodes, use SVG (not canvas)

**Rationale:**
- Most FMEA projects have < 200 entities
- SVG is easier for interactivity (hover, click, drag)
- SVG supports CSS styling
- If > 500 nodes, show warning and offer filtering

**Performance Optimizations:**
- Throttle force simulation ticks (60fps → 30fps)
- Use `simulation.alphaTarget(0)` to stop simulation when stable
- Memoize node/edge calculations
- Debounce search/filter inputs
- Lazy-load detail panel data

**Alternative for Large Graphs:**
- Switch to canvas rendering (via `react-force-graph`)
- Implement clustering (group similar nodes)
- Offer "focus mode" (show only 1-hop neighbors of selected node)

### Backend Data Fetching Strategy

**Decision:** Build full graph server-side, return as single JSON payload

**Rationale:**
- Simpler than streaming nodes/edges separately
- Enables server-side filtering/aggregation
- Reduces frontend complexity
- Graph changes infrequently (can cache)

**Query Strategy:**
```typescript
// 1. Fetch all entities in project
const components = await prisma.component.findMany({ where: { projectId } })
const failures = await prisma.causeEffect.findMany({ where: { projectId, type: 'FAILURE_MODE' } })
const causes = await prisma.causeEffect.findMany({ where: { projectId, type: 'ROOT_CAUSE' } })
// ... etc

// 2. Fetch all link tables
const componentFailureLinks = await prisma.componentFailureLink.findMany({ where: { component: { projectId } } })
const failureCauseLinks = await prisma.failureCauseLink.findMany({ where: { failure: { projectId } } })
// ... etc

// 3. Transform to graph structure
const nodes = [
  ...components.map(c => ({ id: c.id, type: 'component', label: c.componentName, ... })),
  ...failures.map(f => ({ id: f.id, type: 'failure', label: f.description, ... })),
  ...causes.map(c => ({ id: c.id, type: 'cause', label: c.description, ... })),
]

const edges = [
  ...componentFailureLinks.map(l => ({ source: l.componentId, target: l.causeEffectId, type: 'component-failure', ... })),
  ...failureCauseLinks.map(l => ({ source: l.failureId, target: l.causeId, type: 'failure-cause', ... })),
]
```

**Caching:**
- Cache graph data for 5 minutes (changes infrequently)
- Invalidate cache on entity/relationship mutations
- Use React Query staleTime: 5 minutes

## Database Schema

**Entity Tables (Already Exist):**
- `Component` - System components
- `CauseEffect` (type: FAILURE_MODE) - Failure modes
- `CauseEffect` (type: ROOT_CAUSE) - Root causes
- `MitigationAction` - Mitigation strategies
- `Requirement` - Requirements (if table exists)
- `TestPlan` - Test plans (if table exists)
- `UserStory` - User stories

**Link Tables (Already Exist):**
- `ComponentFailureLink` - Component → Failure relationships
- `FailureCauseLink` - Failure → Cause relationships
- `FailureCascadeLink` - Failure → Failure cascades
- `MitigationAction` (has failureId FK) - Mitigation → Failure
- (Other link tables may exist)

**No New Tables Needed** - Use existing schema.

## API Contracts

### Endpoint: Get Entity Graph

**Request:**
```
GET /api/entity-graph/data?projectId=prj_01&includeTypes=component,failure,cause&maxNodes=500
```

**Query Parameters:**
- `projectId` (required): UUID of project
- `includeTypes` (optional): Comma-separated list of entity types to include
- `maxNodes` (optional): Limit number of nodes (default: 500)

**Response:**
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
          "componentType": "Electrical",
          "status": "verified",
          "level": 2
        }
      },
      {
        "id": "fail_def456",
        "type": "failure",
        "label": "Motor overheating",
        "group": "failure",
        "metadata": {
          "category": "MACHINE",
          "severity": 10,
          "occurrence": 5,
          "detection": 3,
          "rpn": 150,
          "riskLevel": "critical"
        }
      },
      {
        "id": "cause_ghi789",
        "type": "cause",
        "label": "Bearing wear",
        "group": "cause",
        "metadata": {
          "category": "MACHINE"
        }
      },
      {
        "id": "mit_jkl012",
        "type": "mitigation",
        "label": "Regular lubrication schedule",
        "group": "mitigation",
        "metadata": {
          "effectivenessScore": 8,
          "implementationStatus": "completed"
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
      },
      {
        "id": "edge_2",
        "source": "fail_def456",
        "target": "cause_ghi789",
        "type": "failure-cause",
        "label": "caused by",
        "strength": 9
      },
      {
        "id": "edge_3",
        "source": "mit_jkl012",
        "target": "fail_def456",
        "type": "mitigation-failure",
        "label": "mitigates",
        "strength": 7
      }
    ],
    "stats": {
      "totalNodes": 45,
      "totalEdges": 78,
      "byType": {
        "component": 12,
        "failure": 18,
        "cause": 10,
        "mitigation": 5
      },
      "byRelationshipType": {
        "component-failure": 25,
        "failure-cause": 30,
        "mitigation-failure": 18,
        "failure-cascade": 5
      }
    }
  }
}
```

**Error Responses:**
- 400: Missing projectId or invalid parameters
- 404: Project not found
- 500: Database query error

## Integration Points

**D3.js Force Simulation:**
```typescript
// Initialize simulation
const simulation = d3.forceSimulation(nodes)
  .force('link', d3.forceLink(edges)
    .id(d => d.id)
    .distance(100)
    .strength(0.5)
  )
  .force('charge', d3.forceManyBody()
    .strength(-300)
  )
  .force('center', d3.forceCenter(width / 2, height / 2))
  .force('collision', d3.forceCollide()
    .radius(30)
  )
  .on('tick', () => {
    // Update node and edge positions
    updatePositions()
  })

// Drag behavior
const drag = d3.drag()
  .on('start', (event, d) => {
    if (!event.active) simulation.alphaTarget(0.3).restart()
    d.fx = d.x
    d.fy = d.y
  })
  .on('drag', (event, d) => {
    d.fx = event.x
    d.fy = event.y
  })
  .on('end', (event, d) => {
    if (!event.active) simulation.alphaTarget(0)
    d.fx = null
    d.fy = null
  })

// Zoom behavior
const zoom = d3.zoom()
  .scaleExtent([0.1, 10])
  .on('zoom', (event) => {
    g.attr('transform', event.transform)
  })
```

**React Component Structure:**
```typescript
<EntityGraphPage>
  <Breadcrumb />
  <PageHeader title="Entity Relationship Graph" />

  <EntityGraphFilters
    visibleTypes={visibleTypes}
    onToggleType={handleToggleType}
    searchQuery={searchQuery}
    onSearch={handleSearch}
    layout={layout}
    onLayoutChange={handleLayoutChange}
  />

  <EntityGraphVisualization
    nodes={filteredNodes}
    edges={filteredEdges}
    onNodeClick={handleNodeClick}
    onNodeHover={handleNodeHover}
    layout={layout}
  />

  {selectedNode && (
    <EntityDetailPanel
      node={selectedNode}
      onClose={() => setSelectedNode(null)}
      onNavigate={(type, id) => navigate(`/${type}s/${id}`)}
    />
  )}

  <GraphLegend
    nodeColors={nodeColors}
    edgeTypes={edgeTypes}
  />
</EntityGraphPage>
```

## Dependencies

**Frontend Packages (Already Installed):**
- `d3` (v7.8+) - Core D3.js library
- `@types/d3` - TypeScript definitions
- `react` - UI framework
- `react-router-dom` - Navigation
- `@tanstack/react-query` - Data fetching
- `axios` - HTTP client

**Frontend Packages (May Need to Install):**
- `html2canvas` - For PNG export
  ```bash
  cd packages/frontend
  pnpm add html2canvas @types/html2canvas
  ```

**Backend Packages (Already Installed):**
- `@prisma/client` - Database access
- `express` - HTTP routing

## Testing Strategy

**Unit Tests (Optional):**
- Test graph data transformation logic
- Test filter/search functions
- Test node/edge validation

**Integration Tests:**
- Test backend endpoint returns valid graph data
- Test React Query hook fetches and caches data
- Test D3.js simulation initializes without errors

**Manual Browser Tests:**
1. **Empty Project:**
   - Navigate to /entity-graph with no entities
   - Verify "No entities to display" message

2. **Small Project (5-10 entities):**
   - Verify nodes render with correct colors
   - Verify edges connect correct nodes
   - Test hover highlights connections
   - Test click shows detail panel
   - Test drag repositions node
   - Test zoom in/out

3. **Medium Project (50-100 entities):**
   - Verify layout is readable
   - Test filter by entity type
   - Test search by name
   - Verify performance (smooth interaction)

4. **Large Project (200+ entities):**
   - Verify performance warning if > 500
   - Test layout alternatives (hierarchical, radial)
   - Verify no browser lag/freeze

5. **Export:**
   - Test PNG export downloads file
   - Test SVG export downloads file
   - Verify exported image quality

6. **Accessibility:**
   - Test keyboard navigation (Tab to controls)
   - Test screen reader announcements
   - Verify ARIA labels present

## Known Issues / Gotchas

**Issue 1: Edge Crossings**
- **Problem:** Dense graphs have many overlapping edges (hard to read)
- **Solution:** Offer hierarchical/radial layouts for dense graphs
- **Workaround:** Add "focus mode" to show only 1-hop neighbors

**Issue 2: Node Overlap**
- **Problem:** Collision detection isn't perfect, nodes can overlap
- **Solution:** Tune collision force radius and charge strength
- **Workaround:** Allow manual drag to separate overlapping nodes

**Issue 3: Force Simulation Performance**
- **Problem:** Simulation can lag with 500+ nodes
- **Solution:** Throttle tick rate (30fps instead of 60fps)
- **Alternative:** Use `react-force-graph` with WebGL canvas rendering

**Issue 4: Circular Dependencies**
- **Problem:** Graphs with cycles (A→B→C→A) can be confusing
- **Solution:** Add visual indicator for cycles (dashed edges)
- **Alternative:** Offer DAG (directed acyclic graph) mode

**Issue 5: Export Quality**
- **Problem:** html2canvas can have rendering artifacts
- **Solution:** Use native SVG serialization for vector export
- **Alternative:** Offer "Download as SVG" as primary export method

## Security Considerations

**Input Validation:**
- Validate projectId is valid UUID
- Validate maxNodes is reasonable integer (< 1000)
- Sanitize includeTypes parameter

**Authorization:**
- Single-user app, no auth needed (per CLAUDE.md)
- In production, verify user owns projectId

**Data Exposure:**
- Graph exposes all entity relationships in project
- No sensitive data included in graph (just labels, types)

## Performance Considerations

**Backend Query Performance:**
- Querying all entities + links can be slow for large projects
- **Optimization:** Add database indexes on foreign keys
- **Optimization:** Use Prisma `select` to fetch only needed fields
- **Optimization:** Implement server-side caching (5 minutes)

**Frontend Rendering Performance:**
- SVG rendering can be slow with 500+ nodes
- **Optimization:** Use `requestAnimationFrame` for simulation updates
- **Optimization:** Throttle tick updates (30fps instead of 60fps)
- **Optimization:** Implement virtual clipping (only render visible nodes)

**Expected Performance:**
- 50 nodes, 100 edges: Smooth (60fps)
- 200 nodes, 400 edges: Acceptable (30fps)
- 500 nodes, 1000 edges: Sluggish (15fps)
- 1000+ nodes: Not recommended (use filtering)

## Styling & Design

**Color Palette:**
```css
--node-component: #3B82F6;    /* blue */
--node-failure: #EF4444;       /* red */
--node-cause: #F97316;         /* orange */
--node-mitigation: #10B981;    /* green */
--node-requirement: #8B5CF6;   /* purple */
--node-testplan: #F59E0B;      /* yellow */
--node-userstory: #06B6D4;     /* cyan */

--edge-default: #94A3B8;       /* gray */
--edge-highlight: #3B82F6;     /* blue */
--edge-critical: #EF4444;      /* red (high RPN) */
```

**Node Sizes:**
- Base radius: 20px
- Scale by importance (component/failure larger than cause/mitigation)
- Hover: Increase radius by 1.2x

**Edge Styles:**
- Solid line: Direct relationship (component-failure)
- Dashed line: Indirect relationship (failure-cause)
- Arrow: Directional relationship (mitigation→failure)
- Thickness: Proportional to link strength (1-10)

## Historical Context

**Why Was This Missed?**
- Phase 11 (D3.js Visualizations) focused on Fishbone and Tree diagrams
- Entity Graph was listed in plan but deprioritized
- Navigation link added anticipating future implementation
- Phase marked complete before all visualizations implemented

**Related Missing Features:**
- Risk Assessment endpoints (also Phase 11, also missing)
- Coverage Matrix visualization (Phase 10, missing)
- Pareto Analysis chart (Phase 9, missing)

**Lessons Learned:**
- Don't add navigation links until feature is implemented
- Mark phases complete only after all planned features done
- Maintain checklist of visualization types per phase

## Future Enhancements (Out of Scope)

**Not Implementing Now:**
- **3D Graph:** Use `force-graph-3d` for immersive visualization
- **Time Travel:** Show graph evolution over time (slider)
- **Graph Diff:** Compare two project versions side-by-side
- **Community Detection:** Auto-cluster related nodes
- **Shortest Path:** Highlight path between two selected nodes
- **Graph Algorithms:** Centrality, betweenness, PageRank scores
- **Collaboration:** Multi-user editing with conflict resolution
- **Export Formats:** GraphML, GEXF, DOT for Gephi/Graphviz
- **Layout Algorithms:** Sugiyama, Kamada-Kawai, Fruchterman-Reingold
- **Animation:** Smooth transitions when adding/removing nodes

**Might Add Later:**
- Node grouping/clustering by module
- Mini-map for large graphs
- Tooltip with full entity details on hover
- Undo/redo for manual layout changes
- Save custom layouts per project
- Edge bundling for dense graphs
