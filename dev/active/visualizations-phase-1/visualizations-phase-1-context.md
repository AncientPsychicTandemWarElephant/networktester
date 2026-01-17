# Visualizations Phase 1 - Context

## Project Information
**Project:** FMEASTUDIO
**Architecture:** Monorepo with pnpm workspaces
**Stack:** React 18 + TypeScript + Node.js + Express + PostgreSQL + Prisma + D3.js

## Relevant Files

### Backend
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/routes/visualizations.routes.ts` - NEW
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/services/visualizations.service.ts` - NEW

### Frontend
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/pages/VisualizationsPage.tsx` - NEW
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/viz/StateTransitionDiagram.tsx` - NEW
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/viz/RiskHeatmap.tsx` - NEW
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/viz/ComponentDependencyTree.tsx` - NEW
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/viz/FailureCascadeDiagram.tsx` - NEW
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/hooks/useVisualizations.ts` - NEW

### Shared Types
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/shared/src/types/visualizations.ts` - NEW

### Test Files
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/__tests__/visualizations.test.ts` - NEW
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/__tests__/VisualizationsPage.test.tsx` - NEW

## Key Decisions

### Decision 1: 4 Core Visualizations (Phase 1)
**Choice:** State Transition, Risk Heatmap, Component Tree, Failure Cascade
**Rationale:** Cover most important FMEA insights, balance effort vs value
**Alternatives:** 7 visualizations at once → Too much work for Phase 1

### Decision 2: D3.js + React Hybrid Approach
**Choice:** Use React-based libraries where available (Recharts for heatmap), D3.js for custom (state transition, cascade)
**Rationale:** Faster development with React libs, D3 for flexibility
**Alternatives:** Pure D3 → Steep learning curve; Pure React libs → Limited customization

### Decision 3: Interactive Features
**Choice:** Zoom, pan, hover tooltips, click drill-down
**Rationale:** Static visualizations less useful than interactive
**Alternatives:** Static images → Rejected: Not engaging

## Architecture Overview

### Visualization 1: State Transition Diagram
**Purpose:** Show how system moves between operational states
**Type:** Force-directed graph or state machine diagram
**Data:** Nodes = States, Edges = Transitions (from user stories)
**Interaction:** Click state → Filter stories/failures, Hover → Show transition count

### Visualization 2: Risk Heatmap
**Purpose:** Show RPN distribution across failures × states
**Type:** Matrix heatmap (grid with color intensity)
**Data:** Rows = Failures, Columns = States, Cells = RPN (color-coded)
**Interaction:** Click cell → Navigate to failure/state detail, Hover → Show RPN breakdown

### Visualization 3: Component Dependency Tree
**Purpose:** Show component hierarchy with risk overlay
**Type:** Tree layout (hierarchical structure)
**Data:** Nodes = Components (hierarchical), Color = Total RPN
**Interaction:** Click component → Navigate to detail, Hover → Show failures count

### Visualization 4: Failure Cascade Diagram
**Purpose:** Show how failures propagate through components
**Type:** Sankey diagram or cascade flow
**Data:** Flows from failures → components → states
**Interaction:** Hover flow → Highlight path, Click → Filter

## Shared Technical Decisions

**IMPORTANT:** This feature uses calculations and patterns defined in:
- `/home/nicktrevean/dev/active/SHARED_TECHNICAL_DECISIONS.md`
- RPN calculation logic
- Chart library (Recharts)
- Database indexing strategy

## API Contracts

### GET /api/visualizations/state-transitions

**Prisma Query Example:**
```typescript
async getStateTransitionData() {
  // Get all states
  const states = await prisma.systemState.findMany({
    where: { deletedAt: null },
    select: { id: true, name: true, colorCode: true }
  });

  // Get transitions from operational steps
  const transitions = await prisma.$queryRaw<Array<{
    sourceStateId: string;
    targetStateId: string;
    transitionCount: number;
  }>>`
    SELECT
      s1.id as "sourceStateId",
      s2.id as "targetStateId",
      COUNT(DISTINCT os1."userStoryId") as "transitionCount"
    FROM "OperationalStep" os1
    INNER JOIN "OperationalStep" os2
      ON os1."userStoryId" = os2."userStoryId"
      AND os2."sequenceNumber" = os1."sequenceNumber" + 1
    INNER JOIN "SystemState" s1 ON os1."stateId" = s1.id
    INNER JOIN "SystemState" s2 ON os2."stateId" = s2.id
    WHERE os1."deletedAt" IS NULL
      AND os2."deletedAt" IS NULL
    GROUP BY s1.id, s2.id
    HAVING COUNT(DISTINCT os1."userStoryId") > 0
  `;

  return {
    nodes: states.map(s => ({ id: s.id, name: s.name, color: s.colorCode })),
    edges: transitions.map(t => ({
      source: t.sourceStateId,
      target: t.targetStateId,
      count: Number(t.transitionCount)
    }))
  };
}
```

**Response:**
```json
{
  "nodes": [
    { "id": "uuid", "name": "IDLE", "color": "🟢" }
  ],
  "edges": [
    { "source": "uuid1", "target": "uuid2", "count": 5 }
  ]
}
```

### GET /api/visualizations/heatmap

**Prisma Query Example:**
```typescript
import { calculateBaseRPN } from '@/constants/rpnCalculations';

async getHeatmapData() {
  const failures = await prisma.failure.findMany({
    where: { deletedAt: null },
    select: {
      id: true,
      name: true,
      baseSeverity: true,
      baseOccurrence: true,
      baseDetection: true,
      stateRiskOverrides: {
        where: { deletedAt: null },
        select: {
          stateId: true,
          severity: true,
          occurrence: true,
          detection: true
        }
      }
    }
  });

  const states = await prisma.systemState.findMany({
    where: { deletedAt: null },
    select: { id: true, name: true, colorCode: true },
    orderBy: { sortOrder: 'asc' }
  });

  // Build matrix: for each failure × state combination
  const matrix = [];
  for (const failure of failures) {
    for (const state of states) {
      // Check if override exists for this state
      const override = failure.stateRiskOverrides.find(
        sro => sro.stateId === state.id
      );

      const rpn = override
        ? calculateBaseRPN(override.severity, override.occurrence, override.detection)
        : calculateBaseRPN(failure.baseSeverity, failure.baseOccurrence, failure.baseDetection);

      matrix.push({
        failureId: failure.id,
        stateId: state.id,
        rpn
      });
    }
  }

  return {
    failures: failures.map(f => ({ id: f.id, name: f.name })),
    states: states.map(s => ({ id: s.id, name: s.name })),
    matrix
  };
}
```

**Response:**
```json
{
  "failures": [ { "id": "uuid", "name": "Loss of 72V Power" } ],
  "states": [ { "id": "uuid", "name": "GRINDING" } ],
  "matrix": [
    { "failureId": "uuid", "stateId": "uuid", "rpn": 150 }
  ]
}
```

### GET /api/visualizations/component-tree

**Prisma Query Example:**
```typescript
import { calculateBaseRPN } from '@/constants/rpnCalculations';

async getComponentTreeData() {
  // Get all components with their failures
  const components = await prisma.component.findMany({
    where: { deletedAt: null },
    include: {
      componentEffects: {
        where: { deletedAt: null },
        include: {
          failure: {
            select: {
              baseSeverity: true,
              baseOccurrence: true,
              baseDetection: true
            }
          }
        }
      }
    }
  });

  // Build tree structure and calculate RPN
  function buildTree(parentId: string | null): any[] {
    return components
      .filter(c => c.parentId === parentId)
      .map(component => {
        // Calculate total RPN for this component
        const componentRPN = component.componentEffects.reduce((sum, ce) => {
          const { failure } = ce;
          const rpn = calculateBaseRPN(
            ce.severityOverride || failure.baseSeverity,
            failure.baseOccurrence,
            failure.baseDetection
          );
          return sum + rpn;
        }, 0);

        // Recursively build children
        const children = buildTree(component.id);

        // Sum children's RPN
        const childrenRPN = children.reduce((sum, child) => sum + child.totalRPN, 0);

        return {
          id: component.id,
          name: component.name,
          totalRPN: componentRPN + childrenRPN,
          children: children.length > 0 ? children : undefined
        };
      });
  }

  const tree = buildTree(null)[0]; // Assume single root
  return { tree };
}
```

**Response:**
```json
{
  "tree": {
    "id": "uuid",
    "name": "Robot System",
    "totalRPN": 3850,
    "children": [
      { "id": "uuid", "name": "Grinding Module", "totalRPN": 1240 }
    ]
  }
}
```

### GET /api/visualizations/cascade

**Prisma Query Example:**
```typescript
import { calculateBaseRPN, getRPNSeverity } from '@/constants/rpnCalculations';

async getCascadeData() {
  // Get all failures with their component effects
  const failures = await prisma.failure.findMany({
    where: { deletedAt: null },
    include: {
      componentEffects: {
        where: { deletedAt: null },
        include: {
          component: { select: { id: true, name: true } }
        }
      },
      stateRiskOverrides: {
        where: { deletedAt: null },
        include: {
          state: { select: { id: true, name: true } }
        }
      }
    }
  });

  const nodes: any[] = [];
  const links: any[] = [];
  const addedNodes = new Set<string>();

  for (const failure of failures) {
    const failureId = `failure-${failure.id}`;

    // Add failure node
    if (!addedNodes.has(failureId)) {
      const baseRPN = calculateBaseRPN(failure.baseSeverity, failure.baseOccurrence, failure.baseDetection);
      nodes.push({
        id: failureId,
        name: failure.name,
        type: 'failure',
        rpn: baseRPN
      });
      addedNodes.add(failureId);
    }

    // Add component nodes and links
    for (const ce of failure.componentEffects) {
      const componentId = `component-${ce.component.id}`;

      if (!addedNodes.has(componentId)) {
        nodes.push({
          id: componentId,
          name: ce.component.name,
          type: 'component'
        });
        addedNodes.add(componentId);
      }

      // Link failure → component
      const rpn = calculateBaseRPN(
        ce.severityOverride || failure.baseSeverity,
        failure.baseOccurrence,
        failure.baseDetection
      );

      links.push({
        source: failureId,
        target: componentId,
        value: rpn
      });
    }

    // Add state nodes and links (from component → state)
    for (const sro of failure.stateRiskOverrides) {
      const stateId = `state-${sro.state.id}`;

      if (!addedNodes.has(stateId)) {
        nodes.push({
          id: stateId,
          name: sro.state.name,
          type: 'state'
        });
        addedNodes.add(stateId);
      }

      // For each component affected by this failure, link component → state
      for (const ce of failure.componentEffects) {
        const componentId = `component-${ce.component.id}`;
        const stateRPN = calculateBaseRPN(sro.severity, sro.occurrence, sro.detection);

        links.push({
          source: componentId,
          target: stateId,
          value: stateRPN
        });
      }
    }
  }

  return { nodes, links };
}
```

**Response:**
```json
{
  "nodes": [
    { "id": "failure-uuid", "name": "Loss of 72V Power", "type": "failure", "rpn": 80 },
    { "id": "component-uuid", "name": "Grinding Head", "type": "component" },
    { "id": "state-uuid", "name": "GRINDING", "type": "state" }
  ],
  "links": [
    { "source": "failure-uuid", "target": "component-uuid", "value": 80 },
    { "source": "component-uuid", "target": "state-uuid", "value": 150 }
  ]
}
```

## Integration Points
- **All previous phases:** Aggregates data from States, Failures, Components, Stories

## Dependencies
- **d3** - D3.js library for custom visualizations
- **recharts** - React charting library (for heatmap)
- **react-flow** - Optional, for flowchart-style diagrams
- **html-to-image** - Convert visualizations to PNG

## Technical Constraints
- Visualizations load in < 2s
- Interactive (60fps pan/zoom)
- Export preserves quality

## Known Issues / Gotchas
- D3.js has steep learning curve
- Large graphs (100+ nodes) may be slow
- SVG export quality depends on browser

## References
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/VISUALIZATIONS_PAGE_DESIGN.md` - Complete design

---
**Last Updated:** 2025-11-06 17:45
**Status:** Ready for Implementation
