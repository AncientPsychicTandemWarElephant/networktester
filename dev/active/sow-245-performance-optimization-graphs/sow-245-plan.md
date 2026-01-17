# sow-245: Performance Optimization for Complex Graphs

**SoW ID:** sow-245
**Wave:** 14.5 - Final Polish & Testing
**Priority:** P1 (High)
**Estimated Effort:** 2-3 hours

---

## Executive Summary

Optimize performance for large datasets and complex visualizations. Ensure smooth UX with 1000+ nodes, large matrices, and heavy relationship graphs.

**User Story:**
As a user, I want the UI to remain responsive with large datasets, so that I can work with complex FMEA systems without performance degradation.

---

## Implementation Phases

### Phase 1: Graph Rendering Optimization (1 hour)

**Relationship Graph (sow-239):**
- Implement Canvas fallback for > 500 nodes
- Use WebWorker for force simulation
- Quadtree for collision detection
- Debounce simulation ticks (60fps)
- Virtual rendering for labels

**Failure Cascade Graph (sow-234):**
- Limit cascade depth to 5 levels
- Lazy load branches (expand on demand)
- Cache cascade calculations

---

### Phase 2: Data Loading Optimization (45 min)

**Virtual Scrolling:**
- Implement for RelatedEntitiesPanel (> 100 items)
- Implement for large grids (> 1000 rows)
- Use react-window or react-virtualized

**Lazy Loading:**
- Only fetch active tab data (traceability matrix)
- Only fetch visible relationships (panels collapsed)
- Infinite scroll for long lists

**React Query Caching:**
- Increase TTL for static data (10 min)
- Reduce TTL for dynamic data (1 min)
- Invalidate cache on mutations

---

### Phase 3: Query Optimization (30 min)

**Database Queries:**
- Add indexes to link tables
- Optimize JOIN queries (select only needed fields)
- Use database pagination (LIMIT/OFFSET)
- Batch requests (multiple entities at once)

**Example:**
```sql
-- Before (slow)
SELECT * FROM ComponentFailureLink
  JOIN Component ON ...
  JOIN CauseEffect ON ...;

-- After (fast)
SELECT
  ComponentFailureLink.id,
  Component.name,
  CauseEffect.failureMode
FROM ComponentFailureLink
INNER JOIN Component ON ...
INNER JOIN CauseEffect ON ...
WHERE ComponentFailureLink.componentId = ?
LIMIT 100;
```

---

### Phase 4: Testing & Benchmarking (45 min)

**Performance Tests:**
- Render 1000-node graph (target < 5s)
- Load 100x100 matrix (target < 2s)
- Panel with 500 items (target < 500ms)
- 10-hop navigation (target < 1s total)

**Profiling:**
- Chrome DevTools Performance tab
- React DevTools Profiler
- Lighthouse audit (Performance score > 90)

**Load Testing:**
- Concurrent users (simulate 10 users)
- Stress test (1000+ entities)

---

## Success Criteria

- [ ] Graph renders in < 2s for 500 nodes
- [ ] Graph renders in < 5s for 1000 nodes
- [ ] Panel loads in < 500ms (100 items)
- [ ] Matrix renders in < 2s (100x100)
- [ ] No UI blocking during data fetch
- [ ] Smooth scrolling (60fps)
- [ ] Memory usage < 500MB
- [ ] Lighthouse Performance score > 90
- [ ] All performance tests pass

---

## Files to Modify

**Frontend:**
- `packages/frontend/src/components/RelationshipGraph.tsx` (Canvas fallback)
- `packages/frontend/src/components/FailureCascadeGraph.tsx` (Lazy loading)
- `packages/frontend/src/components/RelatedEntitiesPanel.tsx` (Virtual scrolling)
- `packages/frontend/src/pages/CoverageMatrixPage.tsx` (Lazy tab loading)

**Backend:**
- `packages/backend/src/services/*.service.ts` (Query optimization)
- `packages/backend/prisma/schema.prisma` (Add indexes)

**Testing:**
- `packages/frontend/e2e/performance-benchmarks.spec.ts` (NEW)

---

## Performance Targets

| Feature | Target | Current | Optimization |
|---------|--------|---------|--------------|
| Relationship Graph (500 nodes) | < 2s | ? | Canvas + WebWorker |
| Relationship Graph (1000 nodes) | < 5s | ? | Virtual rendering |
| Panel Load (100 items) | < 500ms | ? | Virtual scrolling |
| Matrix Render (100x100) | < 2s | ? | Lazy tab loading |
| Navigation (10 hops) | < 1s | ? | Cache + prefetch |

---

## Technical Considerations

**Canvas vs SVG:**
- SVG: Better for < 500 nodes (interactions, accessibility)
- Canvas: Better for ≥ 500 nodes (performance)
- Implement both, switch dynamically

**WebWorker for Force Simulation:**
```typescript
// Main thread
const worker = new Worker('force-simulation.worker.ts');
worker.postMessage({ nodes, links });
worker.onmessage = (e) => {
  updateNodePositions(e.data);
};

// Worker thread
self.onmessage = (e) => {
  const simulation = d3.forceSimulation(e.data.nodes);
  // Run simulation, send positions back
  self.postMessage(simulation.nodes());
};
```

**Database Indexes:**
```sql
CREATE INDEX idx_component_failure_component ON ComponentFailureLink(componentId);
CREATE INDEX idx_component_failure_causeeffect ON ComponentFailureLink(causeEffectId);
-- ... add indexes for all foreign keys
```

---

## Estimated Timeline

- **Phase 1:** Graph optimization (1h)
- **Phase 2:** Data loading (45min)
- **Phase 3:** Query optimization (30min)
- **Phase 4:** Testing (45min)

**Total: 2-3 hours**
