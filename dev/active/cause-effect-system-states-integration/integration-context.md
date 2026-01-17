# Cause & Effect ↔ System States Integration - Technical Context

## Relevant File Paths

### Database Schema
- **Prisma Schema:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/prisma/schema.prisma`
  - Existing: `SystemState`, `StateTransitionLink`, `CauseEffect`, `ComponentFailureLink`, `StateRiskOverride`
  - New: `FailureStateTransition` (to be added)

### Backend Services
- **System States Service:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/services/SystemStatesService.ts`
  - Add: `getStateWithFailures()`, `calculateStateRisk()`, `getStateDiagramWithFailures()`

- **Cause Effect Service:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/services/CauseEffectService.ts`
  - Add: `getFailureStateRisks()`, `linkFailureToComponent()`, `getFailuresByComponent()`

- **New Service:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/services/FailureStateTransitionService.ts`
  - CRUD operations for failure-state transitions

### Backend Routes
- **System States Routes:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/routes/system-states.routes.ts`
  - Add: `GET /:stateId/failures`, `GET /:stateId/risk-summary`, `GET /diagram`

- **Cause Effect Routes:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/routes/cause-effect.routes.ts`
  - Add: `GET /:failureId/state-risks`, `POST /:failureId/state-transition`

- **New Routes:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/routes/failure-state-transitions.routes.ts`
  - Full CRUD for failure state transitions

### Frontend Components - System States
- **Main Page:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/system-states/SystemStatesPage.tsx`
  - Enhance: Add failure edges to ReactFlow diagram

- **State Node:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/system-states/SystemStateNode.tsx`
  - Enhance: Add RPN badge display

- **New:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/system-states/StateSidebar.tsx`
  - Sidebar showing state failures and risk summary

- **New:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/system-states/FailureEdge.tsx`
  - Custom ReactFlow edge component for failure transitions

### Frontend Components - Cause & Effect
- **Main Page:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/pages/CauseEffectPage.tsx`
  - Enhance: Add component selector, state columns

- **New:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/cause-effect/ComponentSelector.tsx`
  - Smart component dropdown with hierarchical display

- **New:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/cause-effect/StateConfigModal.tsx`
  - Modal for configuring state-specific risks and transitions

- **New:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/cause-effect/StateChips.tsx`
  - Display state chips in grid column

### Hooks
- **System States:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/hooks/useSystemStates.ts`
  - Add: `useStateFailures()`, `useStateRiskSummary()`, `useStateDiagramWithFailures()`

- **Cause Effect:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/hooks/useCauseEffect.ts`
  - Add: `useFailureStateRisks()`, `useComponentFailureLink()`

---

## Architecture Decisions

### Decision 1: Extend Existing Tables vs Create New

**Decision:** Create new `FailureStateTransition` table

**Rationale:**
- Existing `StateTransitionLink` is for **normal** transitions (user-defined workflow)
- `StateRiskOverride` is for state-specific RPN values (risk context)
- Need separate table for **failure-triggered** transitions (error handling)
- Keeps concerns separated and queryable

**Alternative Considered:**
- Add `triggerType` enum to `StateTransitionLink` (NORMAL | FAILURE | RECOVERY)
- ❌ Rejected: Would pollute normal transition data with failure data

### Decision 2: Component Linking via Existing Table

**Decision:** Use existing `ComponentFailureLink` table

**Rationale:**
- Table already exists with proper foreign keys
- Just needs UI to populate it (was manual before)
- No schema changes needed

**Database Structure:**
```prisma
model ComponentFailureLink {
  id            String      @id
  componentId   String      // ← Already exists
  failureModeId String      // ← Already exists
  strength      Int?        // ← Link strength (1-10)
  notes         String?     // ← Additional context
  Component     Component   @relation(...)
  CauseEffect   CauseEffect @relation(...)
}
```

### Decision 3: State-Specific RPN via Existing Table

**Decision:** Use existing `StateRiskOverride` table

**Rationale:**
- Already implemented for state-specific risk overrides
- Just needs UI to populate and display
- Supports different S/O/D values per state

**Database Structure:**
```prisma
model StateRiskOverride {
  id                String          @id
  componentEffectId String          // ← Links to ComponentEffect
  stateId           String          // ← Links to SystemState
  severity          Int?            // ← State-specific S
  occurrence        Int?            // ← State-specific O
  detection         Int?            // ← State-specific D
  rpn               Int             // ← Calculated RPN
  rationale         String?         // ← Why different in this state
  ComponentEffect   ComponentEffect @relation(...)
  SystemState       SystemState     @relation(...)
}
```

**Note:** Current implementation uses `ComponentEffect`, but we can extend this pattern for `CauseEffect` directly.

### Decision 4: ReactFlow Edge Types

**Decision:** Use custom edge types for failure transitions

**Edge Types:**
- `normal` - Blue solid line (existing transitions)
- `failure` - Red dashed line (error transitions)
- `recovery` - Green dotted line (recovery transitions)
- `safety` - Purple dashed line (safety system response)

**Rationale:**
- Visual distinction clear at a glance
- Standard FMEA color conventions (red = risk)
- ReactFlow supports custom edge styling

**Implementation:**
```typescript
const edgeTypes = {
  normal: BaseEdge,
  failure: FailureEdge,    // Custom component with red dashed styling
  recovery: RecoveryEdge,  // Custom component with green dotted styling
  safety: SafetyEdge       // Custom component with purple dashed styling
}
```

### Decision 5: Navigation Strategy

**Decision:** Use React Router with query params for context

**Navigation Examples:**
```typescript
// From System States to Cause & Effect
navigate(`/cause-effect?filterState=${stateId}&highlight=${failureId}`)

// From Cause & Effect to System States
navigate(`/system-states?highlightState=${stateId}&showFailures=true`)
```

**Rationale:**
- Preserves context in URL (shareable links)
- Browser back button works correctly
- Easy to implement with existing React Router setup

### Decision 6: Risk Aggregation Method

**Decision:** Sum of RPNs for state risk, with critical count

**Calculation:**
```typescript
function calculateStateRisk(failures: FailureMode[]): StateRisk {
  return {
    totalRPN: failures.reduce((sum, f) => sum + f.rpn, 0),
    averageRPN: failures.reduce((sum, f) => sum + f.rpn, 0) / failures.length,
    criticalCount: failures.filter(f => f.rpn > 200).length,
    highCount: failures.filter(f => f.rpn >= 121 && f.rpn <= 200).length,
    mediumCount: failures.filter(f => f.rpn >= 41 && f.rpn <= 120).length,
    lowCount: failures.filter(f => f.rpn <= 40).length
  }
}
```

**Rationale:**
- Sum gives total risk exposure
- Average gives per-failure risk
- Counts by risk level for prioritization
- Follows FMEA best practices

---

## Database Schema Changes

### New Table: FailureStateTransition

```prisma
model FailureStateTransition {
  id                String           @id @default(uuid())
  failureModeId     String
  fromStateId       String           // State where failure occurs
  toStateId         String           // State system transitions to
  transitionType    TransitionType
  isAutomatic       Boolean          @default(true)
  requiresReset     Boolean          @default(false)
  condition         String?          // Detection logic: "Current > 120A for 500ms"
  action            String?          // What happens: "Engage brake, stop motion"
  recoveryProcedure String?          // How to recover: "1. Check temp, 2. Reset fault"
  createdAt         DateTime         @default(now())
  updatedAt         DateTime         @updatedAt
  deletedAt         DateTime?

  CauseEffect       CauseEffect      @relation(fields: [failureModeId], references: [id], onDelete: Cascade)
  FromState         SystemState      @relation("FailureFrom", fields: [fromStateId], references: [id], onDelete: Cascade)
  ToState           SystemState      @relation("FailureTo", fields: [toStateId], references: [id], onDelete: Cascade)

  @@index([failureModeId])
  @@index([fromStateId])
  @@index([toStateId])
  @@index([deletedAt])
}

enum TransitionType {
  ERROR           // Failure detected → Fault state
  SAFETY          // Failure detected → Safety state
  RECOVERY        // Fault state → Normal state
  DEGRADED        // Failure detected → Reduced capability state
}
```

### Enhanced SystemState Model

```prisma
model SystemState {
  // ... existing fields ...

  // New relations
  FailureTransitionsFrom    FailureStateTransition[] @relation("FailureFrom")
  FailureTransitionsTo      FailureStateTransition[] @relation("FailureTo")
  StateRiskOverrides        StateRiskOverride[]
}
```

### Migration Strategy

```sql
-- Step 1: Create enum
CREATE TYPE "TransitionType" AS ENUM ('ERROR', 'SAFETY', 'RECOVERY', 'DEGRADED');

-- Step 2: Create table
CREATE TABLE "FailureStateTransition" (
  "id" TEXT NOT NULL PRIMARY KEY,
  "failureModeId" TEXT NOT NULL,
  "fromStateId" TEXT NOT NULL,
  "toStateId" TEXT NOT NULL,
  "transitionType" "TransitionType" NOT NULL,
  "isAutomatic" BOOLEAN NOT NULL DEFAULT true,
  "requiresReset" BOOLEAN NOT NULL DEFAULT false,
  "condition" TEXT,
  "action" TEXT,
  "recoveryProcedure" TEXT,
  "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "updatedAt" TIMESTAMP(3) NOT NULL,
  "deletedAt" TIMESTAMP(3),

  CONSTRAINT "FailureStateTransition_failureModeId_fkey"
    FOREIGN KEY ("failureModeId") REFERENCES "CauseEffect"("id") ON DELETE CASCADE,
  CONSTRAINT "FailureStateTransition_fromStateId_fkey"
    FOREIGN KEY ("fromStateId") REFERENCES "SystemState"("id") ON DELETE CASCADE,
  CONSTRAINT "FailureStateTransition_toStateId_fkey"
    FOREIGN KEY ("toStateId") REFERENCES "SystemState"("id") ON DELETE CASCADE
);

-- Step 3: Create indexes
CREATE INDEX "FailureStateTransition_failureModeId_idx" ON "FailureStateTransition"("failureModeId");
CREATE INDEX "FailureStateTransition_fromStateId_idx" ON "FailureStateTransition"("fromStateId");
CREATE INDEX "FailureStateTransition_toStateId_idx" ON "FailureStateTransition"("toStateId");
CREATE INDEX "FailureStateTransition_deletedAt_idx" ON "FailureStateTransition"("deletedAt");
```

---

## API Contracts

### GET /api/system-states/:stateId/failures

**Response:**
```typescript
{
  stateId: "state-grinding-001",
  stateName: "Grinding",
  totalRPN: 450,
  failures: [
    {
      id: "failure-001",
      description: "Motor Overcurrent",
      category: "MACHINE",
      componentId: "motor-123",
      componentName: "Grinding Motor",
      severity: 9,
      occurrence: 6,
      detection: 3,
      rpn: 162,
      triggersTransitionTo: "Motor Fault",
      transitionType: "ERROR",
      isAutomatic: true
    },
    // ... more failures
  ]
}
```

### GET /api/cause-effects/:failureId/state-risks

**Response:**
```typescript
{
  failureId: "failure-001",
  description: "Motor Overcurrent",
  stateRisks: [
    {
      stateId: "state-grinding",
      stateName: "Grinding",
      severity: 9,
      occurrence: 6,
      detection: 3,
      rpn: 162,
      canOccur: true,
      rationale: "High load increases occurrence"
    },
    {
      stateId: "state-idle",
      stateName: "Idle",
      severity: 3,
      occurrence: 1,
      detection: 1,
      rpn: 3,
      canOccur: true,
      rationale: "Motor protected at low speed"
    }
  ],
  transitions: [
    {
      fromStateId: "state-grinding",
      toStateId: "state-motor-fault",
      transitionType: "ERROR",
      isAutomatic: true,
      condition: "Current > 120A for 500ms"
    }
  ]
}
```

### GET /api/system-states/diagram?includeFailures=true

**Response:**
```typescript
{
  nodes: [
    {
      id: "state-idle",
      name: "Idle",
      type: "IDLE",
      totalRPN: 45,
      criticalCount: 0,
      positionX: 100,
      positionY: 100
    },
    // ... more nodes
  ],
  edges: [
    // Normal transitions
    {
      id: "trans-001",
      source: "state-idle",
      target: "state-grinding",
      type: "normal",
      label: "Start"
    },
    // Failure transitions
    {
      id: "failure-trans-001",
      source: "state-grinding",
      target: "state-motor-fault",
      type: "failure",
      label: "Overcurrent",
      failureId: "failure-001",
      rpn: 162,
      transitionType: "ERROR"
    },
    // Recovery transitions
    {
      id: "recovery-trans-001",
      source: "state-motor-fault",
      target: "state-ready",
      type: "recovery",
      label: "Reset",
      requiresManual: true
    }
  ]
}
```

---

## Integration Points

### 1. React Query Hooks Integration

```typescript
// System States hooks
export function useStateFailures(stateId: string) {
  return useQuery({
    queryKey: ['state-failures', stateId],
    queryFn: () => api.get(`/system-states/${stateId}/failures`),
  })
}

export function useStateDiagramWithFailures(projectId: string) {
  return useQuery({
    queryKey: ['state-diagram-with-failures', projectId],
    queryFn: () => api.get(`/system-states/diagram?includeFailures=true`),
  })
}

// Cause & Effect hooks
export function useFailureStateRisks(failureId: string) {
  return useQuery({
    queryKey: ['failure-state-risks', failureId],
    queryFn: () => api.get(`/cause-effects/${failureId}/state-risks`),
  })
}

export function useComponentFailureLink() {
  return useMutation({
    mutationFn: (data: { failureId: string; componentId: string }) =>
      api.post(`/cause-effects/${data.failureId}/component-link`, data),
    onSuccess: () => queryClient.invalidateQueries(['cause-effects']),
  })
}
```

### 2. ReactFlow Integration

```typescript
// Custom edge components
import { BaseEdge, EdgeLabelRenderer, getBezierPath } from 'reactflow'

function FailureEdge({ id, sourceX, sourceY, targetX, targetY, label, data }) {
  const [edgePath, labelX, labelY] = getBezierPath({
    sourceX,
    sourceY,
    targetX,
    targetY,
  })

  return (
    <>
      <BaseEdge
        id={id}
        path={edgePath}
        style={{
          stroke: '#ef4444',
          strokeWidth: 2,
          strokeDasharray: '5,5'
        }}
      />
      <EdgeLabelRenderer>
        <div
          style={{
            position: 'absolute',
            transform: `translate(-50%, -50%) translate(${labelX}px,${labelY}px)`,
            background: '#fee2e2',
            padding: '4px 8px',
            borderRadius: 4,
            fontSize: 11,
            fontWeight: 600,
            color: '#991b1b',
            pointerEvents: 'all',
            cursor: 'pointer'
          }}
          onClick={() => handleEdgeClick(data.failureId)}
        >
          {label} (RPN: {data.rpn})
        </div>
      </EdgeLabelRenderer>
    </>
  )
}
```

### 3. AG Grid Integration

```typescript
// State chips cell renderer
function StateChipsCellRenderer(params: ICellRendererParams) {
  const states = params.value as StateRisk[]

  return (
    <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap' }}>
      {states.map(state => (
        <Chip
          key={state.stateId}
          label={state.stateName}
          size="small"
          className={getRiskClass(state.rpn)}
          onClick={() => navigateToState(state.stateId)}
        />
      ))}
    </div>
  )
}

// Component selector cell editor
class ComponentSelectorEditor implements ICellEditorComp {
  private eInput: HTMLSelectElement

  init(params: ICellEditorParams) {
    this.eInput = document.createElement('select')
    // Populate with components from params.data.projectId
    fetchComponents(params.data.projectId).then(components => {
      components.forEach(c => {
        const option = document.createElement('option')
        option.value = c.id
        option.text = c.componentName
        this.eInput.appendChild(option)
      })
    })
  }

  getValue() {
    return this.eInput.value
  }

  // ... other ICellEditorComp methods
}
```

---

## Performance Considerations

### Database Queries

**Optimized query for state failures:**
```typescript
// Service method
async getStateWithFailures(stateId: string) {
  return await prisma.systemState.findUnique({
    where: { id: stateId },
    include: {
      FailureTransitionsFrom: {
        include: {
          CauseEffect: {
            include: {
              ComponentFailureLink: {
                include: { Component: true }
              }
            }
          },
          ToState: true
        },
        where: { deletedAt: null }
      }
    }
  })
}
```

**Caching Strategy:**
- Cache state diagram with failures (invalidate on failure/state changes)
- Cache component list per project (invalidate on component changes)
- Cache state risk summaries (recalculate on RPN changes)

### Frontend Rendering

**ReactFlow performance:**
- Limit failure edges to visible viewport
- Use `useMemo` for edge calculations
- Implement edge clustering for dense graphs (50+ edges)

**AG Grid performance:**
- Virtual scrolling (built-in)
- Row pagination (100 rows per page)
- Lazy load component selector options

---

## Color Scheme

### Risk Levels (Shared across both tabs)
```css
.risk-badge.critical {
  background: #fee2e2;
  color: #991b1b;
  border: 1px solid #fecaca;
}

.risk-badge.high {
  background: #fed7aa;
  color: #92400e;
  border: 1px solid #fdba74;
}

.risk-badge.medium {
  background: #fef3c7;
  color: #78350f;
  border: 1px solid #fde68a;
}

.risk-badge.low {
  background: #dcfce7;
  color: #166534;
  border: 1px solid #bbf7d0;
}
```

### Edge Types
```typescript
const edgeColors = {
  normal: '#3b82f6',    // Blue
  failure: '#ef4444',   // Red
  safety: '#8b5cf6',    // Purple
  recovery: '#10b981',  // Green
  degraded: '#f59e0b'   // Orange
}
```

---

## Testing Strategy

### Unit Tests
- `SystemStatesService.calculateStateRisk()` - RPN aggregation
- `CauseEffectService.getFailureStateRisks()` - State-specific RPN retrieval
- Risk classification logic (critical/high/medium/low)

### Integration Tests
- POST `/api/failure-state-transitions` - Create transition link
- GET `/api/system-states/:id/failures` - Returns correct failures
- GET `/api/cause-effects/:id/state-risks` - Returns state-specific RPNs

### E2E Tests (Playwright)
- Navigate from System States to Cause & Effect
- Click state node → See failure list in sidebar
- Click failure edge → Jump to Cause & Effect tab
- Add failure → Configure states → Verify edges appear
- Select component from dropdown → Verify component linked
- Configure state-specific RPN → Verify different values per state

---

**Last Updated:** 2025-11-21
**Review Status:** Draft
**Technical Debt:** None identified (leverages existing tables where possible)
