# SoW: Entity Graph Page - Task Checklist

**Last Updated:** 2025-11-23 14:15
**Status:** READY TO START

## Task Checklist

### Phase 1: Page Setup & Route (30 mins)

#### Task 1.1: Create Page File
- [ ] Create `/packages/frontend/src/pages/EntityGraphPage.tsx`
- [ ] Add basic React component structure
- [ ] Import necessary dependencies (useState, useEffect, etc.)
- [ ] Add page header with title "Entity Relationship Graph"
- [ ] Add Breadcrumb component
- [ ] Export component as default

#### Task 1.2: Create Page Styles
- [ ] Create `/packages/frontend/src/pages/EntityGraphPage.css`
- [ ] Add container styles (.entity-graph-page)
- [ ] Add layout styles (header, content, sidebar)
- [ ] Add responsive breakpoints

#### Task 1.3: Register Route
- [ ] Open `/packages/frontend/src/App.tsx`
- [ ] Import EntityGraphPage component (add to imports at top)
- [ ] Add route after line 161: `<Route path="/entity-graph" element={<EntityGraphPage />} />`
- [ ] Save and verify no TypeScript errors

#### Task 1.4: Test Navigation
- [ ] Start frontend: `cd packages/frontend && pnpm dev`
- [ ] Open browser to http://localhost:4000 (or :4001)
- [ ] Click "Entity Graph" link in navigation
- [ ] **Verify:** No "No routes matched location" error
- [ ] **Verify:** Page renders with header visible
- [ ] **Verify:** Browser console has no errors

---

### Phase 2: Backend Endpoint (45-60 mins)

#### Task 2.1: Create Service File
- [ ] Create `/packages/backend/src/services/entityGraph.service.ts`
- [ ] Import Prisma client and ServiceError
- [ ] Add JSDoc header comment

#### Task 2.2: Implement getEntityGraph() Function
- [ ] Add function signature:
  ```typescript
  export async function getEntityGraph(
    projectId: string,
    filters?: { includeTypes?: string[], maxNodes?: number }
  ): Promise<{ nodes: GraphNode[], edges: GraphEdge[], stats: GraphStats }>
  ```
- [ ] Validate projectId (throw 400 if missing)
- [ ] Query project existence (throw 404 if not found)

#### Task 2.3: Query All Entities
- [ ] Query components: `prisma.component.findMany({ where: { projectId, deletedAt: null } })`
- [ ] Query failure modes: `prisma.causeEffect.findMany({ where: { projectId, type: 'FAILURE_MODE', deletedAt: null } })`
- [ ] Query root causes: `prisma.causeEffect.findMany({ where: { projectId, type: 'ROOT_CAUSE', deletedAt: null } })`
- [ ] Query mitigations: `prisma.mitigationAction.findMany({ where: { failure: { projectId }, deletedAt: null } })`
- [ ] Query requirements (if table exists)
- [ ] Query test plans (if table exists)
- [ ] Query user stories: `prisma.userStory.findMany({ where: { projectId, deletedAt: null } })`

#### Task 2.4: Query All Relationships
- [ ] Query component-failure links: `prisma.componentFailureLink.findMany(...)`
- [ ] Query failure-cause links: `prisma.failureCauseLink.findMany(...)`
- [ ] Query failure-cascade links: `prisma.failureCascadeLink.findMany(...)`
- [ ] Query mitigation-failure links (via failureId on MitigationAction)
- [ ] Query other link tables if they exist

#### Task 2.5: Transform to Graph Structure
- [ ] Create nodes array:
  ```typescript
  const nodes = [
    ...components.map(c => ({
      id: c.id,
      type: 'component',
      label: c.componentName,
      group: 'component',
      metadata: { level: c.level, status: c.status }
    })),
    ...failures.map(f => ({
      id: f.id,
      type: 'failure',
      label: f.description,
      group: 'failure',
      metadata: { rpn: f.rpn, severity: f.severity, category: f.category }
    })),
    // ... etc
  ]
  ```
- [ ] Create edges array:
  ```typescript
  const edges = [
    ...compFailureLinks.map(l => ({
      id: `edge_cf_${l.id}`,
      source: l.componentId,
      target: l.causeEffectId,
      type: 'component-failure',
      label: 'can fail as',
      strength: l.strength || 5
    })),
    // ... etc
  ]
  ```

#### Task 2.6: Apply Filters
- [ ] If `filters.includeTypes` provided, filter nodes by type
- [ ] If `filters.maxNodes` provided, limit nodes array
- [ ] Filter edges to only include edges where both source and target nodes exist

#### Task 2.7: Calculate Stats
- [ ] Count total nodes and edges
- [ ] Count nodes by type
- [ ] Count edges by relationship type
- [ ] Return stats object

#### Task 2.8: Create Route File
- [ ] Create `/packages/backend/src/routes/entityGraph.routes.ts`
- [ ] Import express and service function
- [ ] Create router: `const router = express.Router()`
- [ ] Add GET `/data` route handler
- [ ] Parse query params (projectId, includeTypes, maxNodes)
- [ ] Call service function
- [ ] Return response: `{ success: true, data: graphData }`
- [ ] Add error handling (try/catch)
- [ ] Export router

#### Task 2.9: Register Router
- [ ] Open `/packages/backend/src/index.ts`
- [ ] Import entityGraph router
- [ ] Register router: `app.use('/api/entity-graph', entityGraphRouter)`
- [ ] Save file

#### Task 2.10: Test Backend Endpoint
- [ ] Ensure backend is running
- [ ] Test with curl:
  ```bash
  curl "http://localhost:8001/api/entity-graph/data?projectId=prj_01"
  ```
- [ ] Verify response has nodes, edges, stats
- [ ] Verify response format matches API contract
- [ ] Test with invalid projectId → verify 404
- [ ] Test with missing projectId → verify 400

---

### Phase 3: React Query Hook (15 mins)

#### Task 3.1: Create Hook File
- [ ] Create `/packages/frontend/src/hooks/useEntityGraph.ts`
- [ ] Import useQuery, axios, useProject
- [ ] Import types

#### Task 3.2: Implement useEntityGraph Hook
- [ ] Add hook function signature
- [ ] Get activeProject from ProjectContext
- [ ] Implement useQuery:
  ```typescript
  return useQuery({
    queryKey: ['entity-graph', activeProject?.id, filters],
    queryFn: async () => {
      const response = await axios.get(`${API_BASE_URL}/entity-graph/data`, {
        params: { projectId: activeProject?.id, ...filters }
      })
      return response.data.data
    },
    enabled: !!activeProject,
    staleTime: 5 * 60 * 1000  // 5 minutes
  })
  ```
- [ ] Export hook

#### Task 3.3: Test Hook in Page
- [ ] Open EntityGraphPage.tsx
- [ ] Import useEntityGraph hook
- [ ] Call hook: `const { data, isLoading, error } = useEntityGraph()`
- [ ] Add loading state: `{isLoading && <div>Loading graph...</div>}`
- [ ] Add error state: `{error && <div>Error: {error.message}</div>}`
- [ ] Add data display: `{data && <pre>{JSON.stringify(data, null, 2)}</pre>}`
- [ ] Open browser and verify data loads

---

### Phase 4: D3.js Network Visualization (90-120 mins)

#### Task 4.1: Create Visualization Component
- [ ] Create `/packages/frontend/src/components/EntityGraph/EntityGraphVisualization.tsx`
- [ ] Create `/packages/frontend/src/components/EntityGraph/EntityGraphVisualization.css`
- [ ] Import d3 library
- [ ] Add component props interface:
  ```typescript
  interface EntityGraphVisualizationProps {
    nodes: GraphNode[]
    edges: GraphEdge[]
    onNodeClick?: (node: GraphNode) => void
    onNodeHover?: (node: GraphNode | null) => void
    layout?: 'force' | 'hierarchical' | 'radial'
  }
  ```

#### Task 4.2: Set Up SVG Container
- [ ] Add useRef for SVG element
- [ ] Add useEffect to initialize D3
- [ ] Create SVG with viewBox for responsiveness
- [ ] Add group element for zoom/pan
- [ ] Set width/height from container

#### Task 4.3: Initialize Force Simulation
- [ ] Create d3.forceSimulation with nodes
- [ ] Add forceLink for edges (id: d => d.id, distance: 100)
- [ ] Add forceManyBody for repulsion (strength: -300)
- [ ] Add forceCenter to center graph
- [ ] Add forceCollide to prevent overlap (radius: 30)
- [ ] Add tick handler to update positions

#### Task 4.4: Render Edges
- [ ] Select all edge elements
- [ ] Bind edges data
- [ ] Enter selection: append 'line' elements
- [ ] Set stroke color based on edge type
- [ ] Set stroke width (1-3px)
- [ ] Add edge labels if needed

#### Task 4.5: Render Nodes
- [ ] Select all node elements
- [ ] Bind nodes data
- [ ] Enter selection: append 'circle' elements
- [ ] Set radius (20px base, scale by node importance)
- [ ] Set fill color based on node type:
  ```typescript
  const nodeColors = {
    component: '#3B82F6',
    failure: '#EF4444',
    cause: '#F97316',
    mitigation: '#10B981',
    requirement: '#8B5CF6',
    testPlan: '#F59E0B',
    userStory: '#06B6D4'
  }
  ```
- [ ] Add stroke (white border)

#### Task 4.6: Add Node Labels
- [ ] Append 'text' elements for each node
- [ ] Set text content to node.label
- [ ] Position text below node (dy: 25)
- [ ] Set font size (12px)
- [ ] Set text-anchor: middle
- [ ] Hide labels by default, show on hover/zoom

#### Task 4.7: Implement Drag Behavior
- [ ] Create d3.drag() behavior
- [ ] On drag start: fix node position (d.fx = d.x), restart simulation
- [ ] On drag: update node position (d.fx = event.x)
- [ ] On drag end: unfix node (d.fx = null), stop simulation
- [ ] Apply drag behavior to nodes

#### Task 4.8: Implement Zoom Behavior
- [ ] Create d3.zoom() behavior
- [ ] Set scale extent (0.1 to 10)
- [ ] On zoom: apply transform to group element
- [ ] Apply zoom behavior to SVG
- [ ] Add programmatic zoom controls (+/- buttons)

#### Task 4.9: Implement Hover Effects
- [ ] On mouse enter node: highlight node (increase radius 1.2x)
- [ ] Highlight connected edges (change color to blue)
- [ ] Highlight connected nodes (add glow effect)
- [ ] Show node label
- [ ] Call onNodeHover callback
- [ ] On mouse leave: reset styles

#### Task 4.10: Implement Click Handler
- [ ] On node click: call onNodeClick callback
- [ ] Prevent event propagation
- [ ] Add visual feedback (pulse animation)

#### Task 4.11: Update Positions on Tick
- [ ] In tick handler, update edge positions:
  ```typescript
  edges.attr('x1', d => d.source.x)
       .attr('y1', d => d.source.y)
       .attr('x2', d => d.target.x)
       .attr('y2', d => d.target.y)
  ```
- [ ] Update node positions:
  ```typescript
  nodes.attr('cx', d => d.x)
       .attr('cy', d => d.y)
  ```
- [ ] Update label positions

---

### Phase 5: Filters & Controls (30-45 mins)

#### Task 5.1: Create Filters Component
- [ ] Create `/packages/frontend/src/components/EntityGraph/EntityGraphFilters.tsx`
- [ ] Add component props interface
- [ ] Create filter controls container

#### Task 5.2: Add Entity Type Toggles
- [ ] Add checkbox/toggle for each entity type
- [ ] Show count per type (e.g., "Components (25)")
- [ ] On toggle: update visibleTypes state
- [ ] Pass visibleTypes to visualization

#### Task 5.3: Add Search Input
- [ ] Add search text input
- [ ] Debounce search input (300ms)
- [ ] Filter nodes by label matching search query
- [ ] Highlight matching nodes in visualization

#### Task 5.4: Add Layout Selector
- [ ] Add dropdown with layout options:
  - Force-Directed (default)
  - Hierarchical (tree)
  - Radial (hub-spoke)
- [ ] On change: update layout state
- [ ] Pass layout to visualization

#### Task 5.5: Add Zoom Controls
- [ ] Add zoom in button (+)
- [ ] Add zoom out button (-)
- [ ] Add reset zoom button
- [ ] Wire up to D3 zoom behavior

#### Task 5.6: Add Stats Display
- [ ] Show total nodes count
- [ ] Show total edges count
- [ ] Show filtered count (if filters applied)
- [ ] Update stats in real-time

#### Task 5.7: Add Legend
- [ ] Create legend component
- [ ] Show color for each entity type with label
- [ ] Show edge type styles (solid, dashed, arrow)
- [ ] Position legend in bottom-right corner

---

### Phase 6: Detail Panel & Export (30 mins)

#### Task 6.1: Create Detail Panel Component
- [ ] Create `/packages/frontend/src/components/EntityGraph/EntityDetailPanel.tsx`
- [ ] Add slide-in panel CSS (from right side)
- [ ] Add props: node, onClose, onNavigate

#### Task 6.2: Display Selected Node Details
- [ ] Show node label as heading
- [ ] Show node type badge
- [ ] Show type-specific metadata:
  - Component: level, status, type
  - Failure: severity, occurrence, detection, RPN, category
  - Cause: category
  - Mitigation: effectiveness score, status
- [ ] Format metadata nicely (labels + values)

#### Task 6.3: Show Connected Entities
- [ ] Calculate connected nodes (find edges with source or target = node.id)
- [ ] Group by entity type
- [ ] Display as expandable list
- [ ] Show relationship type (e.g., "Causes: 3 failures")

#### Task 6.4: Add Navigation Button
- [ ] Add "View Full Details" button
- [ ] On click: call onNavigate(node.type, node.id)
- [ ] Navigate to entity detail page (e.g., /components/comp_123)

#### Task 6.5: Add Close Button
- [ ] Add X button in top-right corner
- [ ] On click: call onClose()
- [ ] Add keyboard shortcut (Escape key)

#### Task 6.6: Implement PNG Export
- [ ] Add "Export as PNG" button
- [ ] Install html2canvas if needed: `pnpm add html2canvas @types/html2canvas`
- [ ] On click:
  ```typescript
  const svg = document.querySelector('.entity-graph-svg')
  html2canvas(svg).then(canvas => {
    const link = document.createElement('a')
    link.download = 'entity-graph.png'
    link.href = canvas.toDataURL()
    link.click()
  })
  ```

#### Task 6.7: Implement SVG Export
- [ ] Add "Export as SVG" button
- [ ] On click:
  ```typescript
  const svg = document.querySelector('.entity-graph-svg')
  const serializer = new XMLSerializer()
  const svgString = serializer.serializeToString(svg)
  const blob = new Blob([svgString], { type: 'image/svg+xml' })
  const link = document.createElement('a')
  link.download = 'entity-graph.svg'
  link.href = URL.createObjectURL(blob)
  link.click()
  ```

---

### Phase 7: Testing & Polish (30 mins)

#### Task 7.1: Test Empty Project
- [ ] Create or use empty project in Prisma Studio
- [ ] Navigate to /entity-graph
- [ ] Verify "No entities to display" message
- [ ] Verify no JavaScript errors

#### Task 7.2: Test Small Project (5-10 entities)
- [ ] Create test data: 3 components, 5 failures, 2 causes
- [ ] Create test links between entities
- [ ] Navigate to /entity-graph
- [ ] Verify nodes render with correct colors
- [ ] Verify edges connect correct nodes
- [ ] Verify layout looks reasonable

#### Task 7.3: Test Interactions
- [ ] Hover over node → verify highlight and label show
- [ ] Click node → verify detail panel opens
- [ ] Drag node → verify node moves and edges follow
- [ ] Zoom in/out → verify graph scales correctly
- [ ] Pan graph → verify graph moves

#### Task 7.4: Test Filters
- [ ] Toggle entity type off → verify nodes disappear
- [ ] Toggle entity type on → verify nodes reappear
- [ ] Enter search query → verify matching nodes highlighted
- [ ] Clear search → verify all nodes visible
- [ ] Change layout → verify graph rearranges

#### Task 7.5: Test Detail Panel
- [ ] Click node → verify detail panel shows correct data
- [ ] Verify metadata displays correctly for each entity type
- [ ] Click "View Full Details" → verify navigation works
- [ ] Click X or Escape → verify panel closes

#### Task 7.6: Test Export
- [ ] Click "Export as PNG" → verify PNG file downloads
- [ ] Open PNG file → verify graph is visible
- [ ] Click "Export as SVG" → verify SVG file downloads
- [ ] Open SVG file in browser → verify graph is scalable

#### Task 7.7: Test Medium Project (50+ entities)
- [ ] Use or create project with 50+ entities
- [ ] Navigate to /entity-graph
- [ ] Verify layout is readable (nodes not too crowded)
- [ ] Verify interaction performance is smooth
- [ ] Test filters to reduce clutter

#### Task 7.8: Test Large Project (200+ entities)
- [ ] Use or create project with 200+ entities
- [ ] Navigate to /entity-graph
- [ ] If > 500 nodes, verify warning message displays
- [ ] Verify performance is acceptable
- [ ] If sluggish, add note for future optimization

#### Task 7.9: Browser Console Check
- [ ] Open DevTools → Console tab
- [ ] Navigate to /entity-graph
- [ ] Verify no errors or warnings
- [ ] Verify React Query shows cached data

#### Task 7.10: Accessibility Check
- [ ] Tab through controls → verify focus indicators
- [ ] Test keyboard shortcuts (Escape to close panel)
- [ ] Check ARIA labels on buttons
- [ ] Verify screen reader announcements (test with NVDA/JAWS if possible)

---

## Completion Checklist

- [ ] Route `/entity-graph` registered in App.tsx
- [ ] Backend endpoint `/api/entity-graph/data` returns valid graph data
- [ ] React Query hook fetches and caches data
- [ ] D3.js visualization renders nodes and edges
- [ ] Force simulation positions nodes automatically
- [ ] Nodes colored by entity type
- [ ] Edges styled by relationship type
- [ ] Hover highlights connected nodes/edges
- [ ] Click node opens detail panel
- [ ] Drag nodes repositions graph
- [ ] Zoom/pan works smoothly
- [ ] Entity type filters toggle visibility
- [ ] Search filters nodes by name
- [ ] Layout selector changes graph layout
- [ ] Detail panel shows entity metadata
- [ ] "View Full Details" navigates to entity page
- [ ] Export to PNG works
- [ ] Export to SVG works
- [ ] Empty state handled gracefully
- [ ] Performance acceptable for 200+ nodes
- [ ] No console errors
- [ ] TypeScript compilation passes

## Blockers

_Document any blockers encountered during implementation:_

- None identified yet

## Notes

_Add notes during implementation:_

- **2025-11-23 14:15:** Dev-docs created, ready to start Phase 1

## Test Data Setup

_Document test data created for testing:_

**Test Project ID:** (to be filled)

**Test Entities:**
- Components: (count, IDs)
- Failures: (count, IDs)
- Causes: (count, IDs)
- Mitigations: (count, IDs)

**Test Relationships:**
- Component-Failure: (count)
- Failure-Cause: (count)
- Mitigation-Failure: (count)

## Time Tracking

_Track actual time spent per phase:_

- **Phase 1:** ___ minutes (target: 30)
- **Phase 2:** ___ minutes (target: 45-60)
- **Phase 3:** ___ minutes (target: 15)
- **Phase 4:** ___ minutes (target: 90-120)
- **Phase 5:** ___ minutes (target: 30-45)
- **Phase 6:** ___ minutes (target: 30)
- **Phase 7:** ___ minutes (target: 30)
- **Total:** ___ minutes (target: 270-330)

## Next Steps After Completion

1. [ ] Update this task file with completion timestamp
2. [ ] Move dev-docs to `~/dev/completed/` directory
3. [ ] Update CLAUDE.md Phase 11 status (confirm truly 100% complete)
4. [ ] Take screenshot of working Entity Graph for documentation
5. [ ] Consider writing E2E tests for Entity Graph page
6. [ ] Add Entity Graph to user onboarding tour
