# sow-239: Entity Relationship Graph - Context

**Last Updated:** 2025-11-22

---

## Relevant File Paths

**Frontend:**
- `/packages/frontend/src/pages/RelationshipGraphPage.tsx` (NEW)
- `/packages/frontend/src/components/RelationshipGraph.tsx` (NEW)
- `/packages/frontend/src/hooks/useEntityRelationshipGraph.ts` (NEW)

**D3.js Reference:**
- `/packages/frontend/src/components/NetworkGraph.tsx` (Phase 11 - similar pattern)
- `/packages/frontend/src/components/FailureCascadeGraph.tsx` (sow-234 - force layout)

**Backend:**
- `/packages/backend/src/routes/relationshipGraph.ts` (NEW)
- `/packages/backend/src/services/relationshipGraph.service.ts` (NEW)

---

## Architecture Decisions

### Canvas vs SVG Rendering

**Decision:** Use SVG for < 500 nodes, Canvas for ≥ 500 nodes

**Rationale:**
- SVG: Better interactions, hover, tooltips, accessibility
- Canvas: Better performance for large graphs
- Implement both, switch based on node count

---

### Force Layout Strategy

**Charge Force:** -500 (repulsion between nodes)
**Link Distance:** 100px (edge length)
**Collision Force:** Radius 30px (prevent overlap)
**Center Force:** Keep graph centered

**Alpha Decay:** 0.02 (simulation stabilizes slowly)

---

## API Design

### GET /api/v1/relationship-graph

**Query Params:**
- `projectId`: string (required)
- `entityTypes`: string[] (optional - filter entity types)
- `relationshipTypes`: string[] (optional - filter link types)

**Response:**
```typescript
{
  nodes: Array<{
    id: string;
    label: string;
    type: 'component' | 'failuremode' | 'requirement' | 'userstory' | 'dcp' | 'mitigation' | 'scenario' | 'commissioning';
    metadata: {
      createdAt: Date;
      updatedAt: Date;
      rpn?: number; // For failure modes
      status?: string; // For DCPs, mitigations
    };
  }>;
  links: Array<{
    source: string;
    target: string;
    type: 'ComponentFailureLink' | 'RequirementComponentLink' | ...;
    bidirectional: boolean;
  }>;
  stats: {
    totalNodes: number;
    totalLinks: number;
    nodesByType: Record<string, number>;
    linksByType: Record<string, number>;
  };
}
```

---

## Node Colors

```typescript
const nodeColors = {
  component: '#2196F3',     // Blue
  failuremode: '#F44336',   // Red
  requirement: '#4CAF50',   // Green
  userstory: '#9C27B0',     // Purple
  dcp: '#FF9800',           // Orange
  mitigation: '#FFEB3B',    // Yellow
  scenario: '#00BCD4',      // Teal
  commissioning: '#795548'  // Brown
};
```

---

## Edge Styles

```typescript
const edgeStyles = {
  ComponentFailureLink: { stroke: '#666', strokeWidth: 2 },
  RequirementComponentLink: { stroke: '#999', strokeWidth: 1, strokeDasharray: '5,5' },
  // ... etc
};
```

---

## Interactions

**Click Node:**
1. Zoom to node (scale 2x)
2. Highlight connected nodes
3. Dim non-connected nodes
4. Show detail panel with entity info

**Click Edge:**
1. Show relationship details
2. Offer navigation to source or target

**Hover Node:**
1. Show tooltip (name, type, metadata)
2. Highlight node outline

**Drag Node:**
1. Fix node position
2. Update force simulation
3. Show "pinned" indicator

**Double-Click Node:**
1. Navigate to entity page

---

## Mini-Map

**Position:** Bottom-right corner
**Size:** 150x150px
**Features:**
- Shows entire graph
- Current viewport highlighted
- Click to pan main view

---

## Performance Optimizations

**For 100-500 nodes:**
- SVG rendering
- Standard force simulation
- All interactions enabled

**For 500-1000 nodes:**
- Switch to Canvas rendering
- Reduce force simulation quality
- Limit hover effects

**For > 1000 nodes:**
- Canvas rendering only
- Simplified force layout
- Pagination/clustering recommended

---

**Last Updated:** 2025-11-22
