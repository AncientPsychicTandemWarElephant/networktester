# Visualizations Phase 2 - Context (OPTIONAL)

## Project Information
**Project:** FMEASTUDIO
**Architecture:** Monorepo with pnpm workspaces
**Stack:** React 18 + TypeScript + Node.js + Express + PostgreSQL + Prisma + D3.js

**STATUS:** OPTIONAL - Implement only if time allows after completing all core features

## Relevant Files

### Backend
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/services/visualizations.service.ts` - ENHANCE: Add Phase 2 methods
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/routes/visualizations.routes.ts` - ENHANCE: Add Phase 2 routes

### Frontend
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/pages/VisualizationsPage.tsx` - ENHANCE: Add 3 new tabs
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/viz/NetworkGraph.tsx` - NEW
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/viz/StoryFlowTimeline.tsx` - NEW
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/viz/RiskFlowSankey.tsx` - NEW

### Shared Types
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/shared/src/types/visualizations.ts` - ENHANCE: Add Phase 2 types

## Key Decisions

### Decision 1: Optional Feature
**Choice:** Mark as optional, implement only if time allows
**Rationale:** Phase 1 visualizations cover core needs, Phase 2 is nice-to-have
**Alternatives:** Make required → Rejected: Would delay MVP

### Decision 2: 3 Advanced Visualizations
**Choice:** Network Graph, Story Flow Timeline, Risk Flow Sankey
**Rationale:** Provide unique insights beyond Phase 1, useful for presentations
**Alternatives:** More visualizations → Rejected: Diminishing returns

## Architecture Overview

### Visualization 5: Network Graph
**Purpose:** Show interconnections between all entities
**Type:** Force-directed graph with entity types
**Data:** Nodes = Components + Failures + States + Stories, Edges = Relationships
**Interaction:** Filter by entity type, click node → Navigate, zoom/pan

### Visualization 6: Story Flow Timeline
**Purpose:** Show operational story as horizontal timeline with branches
**Type:** Gantt-style timeline with off-ramps
**Data:** Timeline = Operational steps (chronological), Branches = Off-ramps to failures
**Interaction:** Scrub timeline, hover for details, click to edit

### Visualization 7: Risk Flow Sankey
**Purpose:** Show multi-dimensional risk flow (failure → component → state → severity)
**Type:** Multi-level Sankey diagram
**Data:** Flow from failures through components and states to severity levels
**Interaction:** Hover flow → Highlight path, click → Filter

## API Contracts

### GET /api/visualizations/network-graph
**Response:**
```json
{
  "nodes": [
    { "id": "uuid", "name": "Grinding Head", "type": "component", "rpn": 1240 },
    { "id": "uuid", "name": "Loss of 72V Power", "type": "failure", "rpn": 450 }
  ],
  "edges": [
    { "source": "uuid1", "target": "uuid2", "type": "affects", "weight": 450 }
  ]
}
```

### GET /api/visualizations/story-flow-timeline/:storyId
**Response:**
```json
{
  "story": { "id": "uuid", "title": "Weld Grinding Operation" },
  "timeline": [
    {
      "stepId": "uuid",
      "sequence": 1,
      "description": "Initialize",
      "state": "IDLE",
      "startTime": 0,
      "duration": 5,
      "offRamps": [
        { "failureId": "uuid", "failureName": "Sensor Drift", "likelihood": 3 }
      ]
    }
  ]
}
```

### GET /api/visualizations/risk-flow-sankey
**Response:**
```json
{
  "nodes": [
    { "id": "uuid", "name": "Loss of 72V Power", "level": "failure" },
    { "id": "uuid", "name": "Grinding Head", "level": "component" },
    { "id": "uuid", "name": "GRINDING", "level": "state" },
    { "id": "uuid", "name": "Critical", "level": "severity" }
  ],
  "links": [
    { "source": "uuid1", "target": "uuid2", "value": 450 }
  ]
}
```

## Integration Points
- **All previous phases:** Aggregates data from all entities

## Dependencies
- **D3.js:** d3-force (network graph), d3-sankey (Sankey diagram)
- **Timeline library:** vis-timeline or custom D3 implementation

## Technical Constraints
- Complex visualizations may be slow (> 3s render)
- Network graph with 100+ nodes may need simplification
- Export quality critical for presentations

## Known Issues / Gotchas
- Network graph layout unstable with many nodes (force simulation converges slowly)
- Timeline layout complex with many overlapping off-ramps
- Sankey layout requires careful tuning for readability

## References
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/VISUALIZATIONS_PAGE_DESIGN.md` - Phase 2 design

---
**Last Updated:** 2025-11-06 18:15
**Status:** OPTIONAL - Defer to post-MVP
