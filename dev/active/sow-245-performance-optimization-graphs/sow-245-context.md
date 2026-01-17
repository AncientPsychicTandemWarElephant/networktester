# sow-245: Performance Optimization for Complex Graphs - Context

**Last Updated:** 2025-11-22

---

## Relevant File Paths

**Frontend:**
- `/packages/frontend/src/components/RelationshipGraph.tsx`
- `/packages/frontend/src/components/FailureCascadeGraph.tsx`
- `/packages/frontend/src/components/RelatedEntitiesPanel.tsx`
- `/packages/frontend/src/pages/CoverageMatrixPage.tsx`

**Backend:**
- `/packages/backend/src/services/relationshipGraph.service.ts`
- `/packages/backend/src/services/coverageMatrix.service.ts`
- `/packages/backend/prisma/schema.prisma`

---

## Performance Profiling Tools

**Chrome DevTools:**
- Performance tab: Record timeline
- Memory tab: Heap snapshots
- Network tab: API request timing

**React DevTools:**
- Profiler: Component render time
- Components: Re-render tracking

**Lighthouse:**
- Performance audit
- Target score: > 90

---

## Optimization Strategies

### 1. Canvas Rendering for Large Graphs

**When to use:**
- Node count ≥ 500
- Dynamic threshold based on device performance

**Implementation:**
```typescript
const useCanvas = nodes.length >= 500 || isLowEndDevice();

return useCanvas ?
  <CanvasGraph nodes={nodes} links={links} /> :
  <SVGGraph nodes={nodes} links={links} />;
```

### 2. Virtual Scrolling

**Libraries:**
- react-window (lightweight)
- react-virtualized (feature-rich)

**Implementation:**
```typescript
import { FixedSizeList } from 'react-window';

<FixedSizeList
  height={600}
  itemCount={items.length}
  itemSize={50}
  width="100%"
>
  {({ index, style }) => (
    <div style={style}>{items[index]}</div>
  )}
</FixedSizeList>
```

### 3. Database Indexes

**Add indexes for all foreign keys:**
```sql
CREATE INDEX idx_component_failure_component ON ComponentFailureLink(componentId);
CREATE INDEX idx_component_failure_causeeffect ON ComponentFailureLink(causeEffectId);
CREATE INDEX idx_requirement_component_requirement ON RequirementComponentLink(requirementId);
CREATE INDEX idx_requirement_component_component ON RequirementComponentLink(componentId);
-- ... (add for all 10+ link tables)
```

### 4. React Query Optimization

```typescript
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000, // 5 min cache for static data
      cacheTime: 10 * 60 * 1000, // 10 min in memory
      refetchOnWindowFocus: false,
    },
  },
});
```

---

## Benchmarking

**Measure Before Optimization:**
1. Record baseline metrics
2. Identify bottlenecks
3. Prioritize optimizations
4. Measure after each change

**Metrics to Track:**
- Time to Interactive (TTI)
- First Contentful Paint (FCP)
- Largest Contentful Paint (LCP)
- Total Blocking Time (TBT)
- Cumulative Layout Shift (CLS)

---

**Last Updated:** 2025-11-22
