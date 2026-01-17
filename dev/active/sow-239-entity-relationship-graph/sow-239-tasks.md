# sow-239: Entity Relationship Graph - Task Checklist

**Last Updated:** 2025-11-22
**Status:** Not Started

---

## Task Checklist

### Phase 1: Backend API (1 hour)

- [ ] **Task 1:** Create relationshipGraph.service.ts
  - Function: getAllEntityRelationships(projectId, filters)
  - Query all link tables
  - Build unified nodes/links structure

- [ ] **Task 2:** Create API route /api/v1/relationship-graph
  - GET endpoint with filters
  - Return nodes + links + stats

- [ ] **Task 3:** Test API with Postman
  - Verify response structure
  - Test with 100+ entities

---

### Phase 2: Frontend Page (1 hour)

- [ ] **Task 4:** Create RelationshipGraphPage.tsx skeleton
  - Full-screen layout
  - Side panel for filters
  - Graph container div

- [ ] **Task 5:** Create useEntityRelationshipGraph.ts hook
  - React Query hook
  - Cache (10 min TTL)
  - Loading/error states

- [ ] **Task 6:** Add route to App.tsx
  - Path: /relationships/graph
  - Add to sidebar navigation

---

### Phase 3: D3.js Graph Component (1.5 hours)

- [ ] **Task 7:** Create RelationshipGraph.tsx component
  - SVG container with responsive width/height
  - D3 ref for direct manipulation

- [ ] **Task 8:** Implement force simulation
  - forceSimulation with nodes
  - forceLink, forceManyBody, forceCenter, forceCollide
  - Alpha decay: 0.02

- [ ] **Task 9:** Render nodes (circles)
  - Color by entity type
  - Size based on connection count
  - Labels with entity name

- [ ] **Task 10:** Render edges (lines)
  - Different styles by link type
  - Arrows for directed relationships

- [ ] **Task 11:** Add zoom/pan behavior
  - d3.zoom() with limits (0.1x to 10x)
  - Smooth transitions

- [ ] **Task 12:** Add node interactions
  - Click: zoom to node connections
  - Hover: show tooltip
  - Drag: reposition node
  - Double-click: navigate to entity page

- [ ] **Task 13:** Add edge interactions
  - Click: show relationship details
  - Hover: highlight edge

---

### Phase 4: Filters & Controls (1 hour)

- [ ] **Task 14:** Create filter panel component
  - Entity type checkboxes (8 types)
  - Relationship type checkboxes
  - Apply filters button

- [ ] **Task 15:** Implement search box
  - Fuzzy search by entity name
  - Highlight matching nodes
  - Pan to first match

- [ ] **Task 16:** Add zoom controls
  - +/- buttons
  - Reset view button
  - Fit to screen button

- [ ] **Task 17:** Create legend component
  - Node colors by type
  - Edge styles by relationship

- [ ] **Task 18:** Add mini-map
  - 150x150px canvas
  - Show entire graph
  - Current viewport highlight
  - Click to pan

- [ ] **Task 19:** Implement export to PNG
  - html2canvas for SVG → PNG
  - Download button

---

### Phase 5: Polish & Testing (45 min)

- [ ] **Task 20:** Add loading skeleton
  - Show while fetching data
  - Animate simulation start

- [ ] **Task 21:** Add empty state
  - "No entities found" message
  - Prompt to create entities

- [ ] **Task 22:** Optimize performance
  - Test with 500 nodes
  - Implement Canvas fallback if needed
  - Debounce simulation ticks

- [ ] **Task 23:** Create E2E test file
- [ ] **Task 24:** Test: Graph renders correctly
- [ ] **Task 25:** Test: Click node zooms to connections
- [ ] **Task 26:** Test: Filter by entity type works
- [ ] **Task 27:** Test: Search highlights nodes
- [ ] **Task 28:** Test: Export to PNG works
- [ ] **Task 29:** Run all tests

---

**Task Completion:** 0/29 (0%)
**Estimated Time Remaining:** 4-5 hours
