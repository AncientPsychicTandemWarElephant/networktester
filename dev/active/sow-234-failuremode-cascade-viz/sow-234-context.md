# sow-234: FailureMode Cascade Visualization - Context

**Last Updated:** 2025-11-22

---

## Relevant File Paths

**Frontend:**
- `/packages/frontend/src/pages/CauseEffectPage.tsx`
- `/packages/frontend/src/components/FailureCascadeGraph.tsx` (NEW)
- `/packages/frontend/src/hooks/useFailureCascade.ts` (NEW)

**D3.js Reference (Phase 11):**
- `/packages/frontend/src/components/NetworkGraph.tsx` (similar pattern)
- `/packages/frontend/src/components/FishboneDiagram.tsx` (D3 reference)

**Database:**
- `/packages/backend/prisma/schema.prisma` - FailureCascadeLink table

---

## Link Table: FailureCascadeLink

```prisma
model FailureCascadeLink {
  id                String      @id @default(uuid())
  sourceFail ureId   String
  targetFailureId   String
  likelihood        Int?        // 1-10 (how likely cascade occurs)
  createdAt         DateTime    @default(now())

  sourceFailure     CauseEffect @relation("CascadeSource", fields: [sourceFailureId], references: [id])
  targetFailure     CauseEffect @relation("CascadeTarget", fields: [targetFailureId], references: [id])

  @@unique([sourceFailureId, targetFailureId])
}
```

---

## API Contracts

### GET /api/v1/cause-effects/:id/cascade

**Response:**
```typescript
{
  nodes: CauseEffect[];        // All failures in cascade
  links: FailureCascadeLink[]; // All cascade links
  cumulativeRPN: number;       // Sum of all RPNs in path
  maxDepth: number;            // Longest cascade path
}
```

---

## D3.js Implementation Pattern

**Reference:** Phase 11 NetworkGraph component

```tsx
const FailureCascadeGraph: React.FC<Props> = ({ rootFailureId }) => {
  const { data } = useFailureCascade(rootFailureId);

  useEffect(() => {
    const svg = d3.select(svgRef.current);

    // Force simulation
    const simulation = d3.forceSimulation(data.nodes)
      .force("link", d3.forceLink(data.links))
      .force("charge", d3.forceManyBody().strength(-300))
      .force("center", d3.forceCenter(width / 2, height / 2));

    // Render nodes and links
    // Add zoom behavior
    // Add click handlers
  }, [data]);

  return <svg ref={svgRef} />;
};
```

---

## Node Rendering

**Size:** Based on RPN
```tsx
const nodeRadius = (d) => Math.sqrt(d.rpn / Math.PI) * 2;
```

**Color:** Based on Severity
```tsx
const nodeColor = (d) => {
  if (d.severity >= 8) return '#d32f2f'; // Red (critical)
  if (d.severity >= 5) return '#ff9800'; // Orange (high)
  return '#4caf50'; // Green (low)
};
```

**Labels:** Failure mode name (truncated)

---

## Interactions

- **Click node:** Navigate to that failure mode
- **Hover node:** Show tooltip (name, RPN, severity)
- **Hover path:** Highlight cascade chain
- **Zoom/pan:** Standard D3 zoom behavior

---

**Last Updated:** 2025-11-22
