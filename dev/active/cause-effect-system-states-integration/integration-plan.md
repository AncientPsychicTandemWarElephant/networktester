# Cause & Effect ↔ System States Integration - Implementation Plan

## Executive Summary

Integrate the Cause & Effect tab with the System States tab to create a unified view of system behavior and failure modes. This enhancement links FMEA risk analysis with state machine visualization, enabling users to see **what can go wrong** (failures) in the context of **when it happens** (states) and **how the system responds** (transitions).

**Estimated Effort:** 14-18 hours
**Priority:** High
**Dependencies:** Existing System States (Phase 10), Existing Cause & Effect (Phase 8)
**Breaking Changes:** None (additive only)

---

## Problem Statement

### Current Limitations

**System States Tab:**
- Shows intended system behavior (state machine diagram)
- No visibility into what failures can occur in each state
- No representation of failure-triggered transitions
- Missing risk context for states

**Cause & Effect Tab:**
- Shows failure modes and risk analysis (FMEA)
- No context for when/where failures occur in system operation
- No link to state transitions triggered by failures
- Component selection is manual text entry (typo-prone)

**User Pain Points:**
1. "Which failures can occur during Grinding state?" → Must manually cross-reference
2. "Where does Motor Fault state get triggered from?" → No visibility
3. "What's the total risk exposure in this state?" → Must calculate manually
4. "Which component is affected?" → Manual typing, no validation

---

## Solution Overview

### Core Concept: "Two Views, One Model"

Both tabs visualize and interact with the same underlying data in complementary ways:

- **System States Tab** = State machine with failure overlay (visual, operational focus)
- **Cause & Effect Tab** = FMEA grid with state context (analytical, risk focus)

### Key Enhancements

1. **Smart Component Linking** - Dropdown selector instead of manual text entry
2. **State-Specific RPN** - Different risk values per state (already partially implemented via `StateRiskOverride`)
3. **Failure State Transitions** - Track how failures trigger state changes
4. **Bidirectional Navigation** - Jump between tabs with context preserved
5. **Effect Cascade Chains** - Multi-component impact visualization

---

## Implementation Phases

### Phase 1: Database Schema & Backend APIs (4-5 hours)

**1.1 New Database Table: FailureStateTransition (1-2 hours)**

Add table to link failures to state transitions:

```prisma
model FailureStateTransition {
  id                String           @id @default(uuid())
  failureModeId     String
  fromStateId       String           // State where failure occurs
  toStateId         String           // State system transitions to
  transitionType    TransitionType
  isAutomatic       Boolean          @default(true)
  condition         String?          // "Current > 120A for 500ms"
  action            String?          // What happens during transition
  recoveryProcedure String?          // How to recover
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

**1.2 Backend Service Enhancements (1-2 hours)**

Add methods to existing services:

- `SystemStatesService`:
  - `getStateWithFailures(stateId)` - Get all failures that can occur in a state
  - `getStateDiagramWithFailures(projectId)` - Get state diagram with failure overlays
  - `calculateStateRisk(stateId)` - Calculate total RPN for a state

- `CauseEffectService`:
  - `getFailureStateRisks(failureId)` - Get state-specific RPN values
  - `linkFailureToComponent(failureId, componentId, strength, notes)` - Link to component
  - `getFailuresByComponent(componentId)` - Get all failures affecting a component

**1.3 New API Endpoints (1 hour)**

```typescript
// System States endpoints
GET    /api/system-states/:stateId/failures          // Get failures in state
GET    /api/system-states/:stateId/risk-summary      // Get risk metrics
GET    /api/system-states/diagram?includeFailures=true  // Diagram with overlays

// Cause & Effect endpoints
GET    /api/cause-effects/:failureId/state-risks     // Get state-specific RPNs
POST   /api/cause-effects/:failureId/state-transition  // Link to state transition
GET    /api/cause-effects/by-component/:componentId  // Filter by component

// New FailureStateTransition endpoints
GET    /api/failure-state-transitions/project/:projectId
POST   /api/failure-state-transitions
PUT    /api/failure-state-transitions/:id
DELETE /api/failure-state-transitions/:id
```

**Success Criteria:**
- Migration runs without errors
- All endpoints return correct data
- TypeScript types generated
- Tests pass (if applicable)

---

### Phase 2: System States Tab Enhancement (4-5 hours)

**2.1 ReactFlow Diagram Enhancement (2-3 hours)**

Add failure edges to state diagram:

```typescript
// packages/frontend/src/components/system-states/SystemStatesPage.tsx

interface FailureEdge {
  id: string
  source: string  // fromStateId
  target: string  // toStateId
  type: 'failure' | 'recovery' | 'safety'
  label: string   // Failure description
  failureId: string
  rpn: number
}

// Edge styling
const edgeStyles = {
  normal: { stroke: '#3b82f6', strokeWidth: 2, strokeDasharray: '0' },
  failure: { stroke: '#ef4444', strokeWidth: 2, strokeDasharray: '5,5' },
  recovery: { stroke: '#10b981', strokeWidth: 2, strokeDasharray: '3,3' },
  safety: { stroke: '#8b5cf6', strokeWidth: 2, strokeDasharray: '5,5' }
}
```

**2.2 State Node Risk Badge (1 hour)**

Add RPN badge to each state node:

```typescript
// packages/frontend/src/components/system-states/SystemStateNode.tsx

<div className="state-node">
  <div className="state-header">
    <h3>{state.name}</h3>
    {state.totalRPN > 0 && (
      <span className={`risk-badge ${getRiskClass(state.totalRPN)}`}>
        RPN: {state.totalRPN}
      </span>
    )}
  </div>
  {/* ... rest of node ... */}
</div>
```

**2.3 State Sidebar with Failure List (1 hour)**

Add sidebar when clicking a state node:

```typescript
// packages/frontend/src/components/system-states/StateSidebar.tsx

interface StateSidebarProps {
  state: SystemState
  failures: FailureMode[]
  onClose: () => void
  onNavigateToCauseEffect: (failureId: string) => void
}

<div className="state-sidebar">
  <h3>{state.name} State</h3>

  <div className="risk-summary">
    <p>Total RPN: {state.totalRPN}</p>
    <p>Critical: {state.criticalCount}</p>
    <p>High: {state.highCount}</p>
  </div>

  <h4>Failures in this state ({failures.length}):</h4>
  <ul>
    {failures.map(f => (
      <li key={f.id}>
        <span>{f.description}</span>
        <span className={`risk-badge ${getRiskClass(f.rpn)}`}>
          {f.rpn}
        </span>
        <button onClick={() => onNavigateToCauseEffect(f.id)}>
          View →
        </button>
      </li>
    ))}
  </ul>

  <button onClick={() => navigate(`/cause-effect?filterState=${state.id}`)}>
    View All in Cause & Effect Tab
  </button>
</div>
```

**Success Criteria:**
- Failure edges render correctly (red dashed lines)
- State nodes show RPN badges
- Clicking state opens sidebar with failure list
- "View in Cause & Effect" navigation works
- No performance degradation with 50+ states

---

### Phase 3: Cause & Effect Tab Enhancement (4-5 hours)

**3.1 Smart Component Selector (2 hours)**

Replace manual text input with dropdown:

```typescript
// packages/frontend/src/components/cause-effect/ComponentSelector.tsx

interface ComponentSelectorProps {
  projectId: string
  value: string | null
  onChange: (componentId: string) => void
  multiple?: boolean
}

<Select
  options={components}
  value={value}
  onChange={onChange}
  formatOptionLabel={(component) => (
    <div style={{ paddingLeft: `${component.depth * 16}px` }}>
      {component.depth > 0 && '└─ '}
      {component.componentName}
      <span className="component-type">({component.componentType})</span>
    </div>
  )}
  placeholder="Select component from project..."
  isSearchable
  isClearable
/>
```

**3.2 Grid Columns: "Occurs In States" & "Triggers Transition" (1 hour)**

Add new columns to AG Grid:

```typescript
// packages/frontend/src/pages/CauseEffectPage.tsx

const columnDefs: ColDef<CauseEffect>[] = [
  // ... existing columns ...
  {
    headerName: 'Component',
    field: 'component.componentName',
    width: 150,
    filter: 'agTextColumnFilter',
    cellRenderer: (params) => params.value || '—'
  },
  {
    headerName: 'Occurs In States',
    field: 'stateRisks',
    width: 180,
    cellRenderer: (params) => (
      <StateChips
        states={params.value}
        onClick={(stateId) => navigate(`/system-states?highlight=${stateId}`)}
      />
    )
  },
  {
    headerName: 'Triggers Transition',
    field: 'triggersTransition',
    width: 150,
    cellRenderer: (params) => (
      params.value ? (
        <span className="transition-badge">
          → {params.value.toStateName}
        </span>
      ) : '—'
    )
  }
]
```

**3.3 State Configuration Modal (1-2 hours)**

Modal for configuring state behavior:

```typescript
// packages/frontend/src/components/cause-effect/StateConfigModal.tsx

<Modal title="Configure State Behavior">
  <h4>Select states where this failure can occur:</h4>

  {projectStates.map(state => (
    <div key={state.id} className="state-config-row">
      <Checkbox
        checked={isStateEnabled(state.id)}
        onChange={(enabled) => toggleState(state.id, enabled)}
        label={state.name}
      />

      {isStateEnabled(state.id) && (
        <div className="state-risk-inputs">
          <Input
            label="S"
            type="number"
            min={1}
            max={10}
            value={getStateSeverity(state.id)}
            onChange={(val) => setStateSeverity(state.id, val)}
          />
          <Input label="O" type="number" min={1} max={10} />
          <Input label="D" type="number" min={1} max={10} />
          <div className="calculated-rpn">
            RPN: {calculateStateRPN(state.id)}
          </div>

          <Select
            label="Triggers Transition To"
            options={transitionableStates}
            value={getTransitionTarget(state.id)}
            onChange={(target) => setTransitionTarget(state.id, target)}
          />

          <Select
            label="Transition Type"
            options={['ERROR', 'SAFETY', 'DEGRADED']}
          />

          <Checkbox label="Automatic" />
        </div>
      )}
    </div>
  ))}

  <Button onClick={handleSave}>Save Configuration</Button>
</Modal>
```

**Success Criteria:**
- Component selector shows hierarchical tree
- "Occurs In States" column shows state chips
- Clicking chip navigates to System States tab
- State configuration modal saves correctly
- Grid filters by component

---

### Phase 4: Effect Cascade Visualization (Optional - 4-6 hours)

**4.1 Cascade Data Model & Backend (2 hours)**

See context.md for full schema details.

**4.2 Cascade Chain Editor UI (2-3 hours)**

See context.md for UI components.

**4.3 Cascade Visualizations (2-3 hours)**

- Tree view (vertical)
- Sankey diagram (flow)
- Network graph (D3.js force-directed)

**Success Criteria:**
- Users can define multi-step cascades
- Visualizations render correctly
- Cascade RPN calculations accurate
- Performance acceptable with 10+ cascade levels

---

## Testing Strategy

### Unit Tests
- Service methods for state risk calculations
- RPN aggregation logic
- Component selector filtering

### Integration Tests
- API endpoints return correct data
- State-specific RPN overrides work
- Failure transitions save correctly

### E2E Tests (Playwright)
```typescript
test('System States shows failure edges', async ({ page }) => {
  await page.goto('/system-states')
  await expect(page.locator('.edge-failure')).toBeVisible()
  await expect(page.locator('.edge-failure')).toHaveCSS('stroke', 'rgb(239, 68, 68)')
})

test('Navigate from System States to Cause & Effect', async ({ page }) => {
  await page.goto('/system-states')
  await page.click('.state-node')  // Click state
  await page.click('text=View in Cause & Effect')
  await expect(page).toHaveURL(/\/cause-effect/)
})

test('Component selector shows project components', async ({ page }) => {
  await page.goto('/cause-effect')
  await page.click('text=+ Add Failure Mode')
  await page.click('#component-selector')
  await expect(page.locator('.component-option')).toHaveCount(10) // 10 components in test project
})
```

---

## Rollout Plan

### Phase 1: Backend Foundation (Week 1)
- Database migration
- API endpoints
- Service methods

### Phase 2: System States Enhancement (Week 2)
- Failure edges
- Risk badges
- State sidebar

### Phase 3: Cause & Effect Enhancement (Week 3)
- Component selector
- State columns
- State config modal

### Phase 4: Polish & Testing (Week 4)
- Bidirectional navigation
- Performance optimization
- E2E test coverage
- User documentation

---

## Success Metrics

**Before Integration:**
- Component selection: Manual text entry (error-prone)
- State-failure visibility: 0% (must cross-reference manually)
- Navigation: No linking between tabs
- Risk context: State RPN unknown

**After Integration:**
- Component selection: Dropdown with validation (95% accuracy)
- State-failure visibility: 100% (visual diagram + grid columns)
- Navigation: Bidirectional with context (click to jump)
- Risk context: Real-time state RPN calculations

**Target Metrics:**
- Click through rate from System States → Cause & Effect: 40%+
- Component linking adoption: 80%+ of new failures
- State configuration usage: 60%+ of new failures
- User satisfaction: 4.5+/5.0

---

## Future Enhancements (Out of Scope)

- Real-time simulation of failure scenarios
- AI-suggested failure modes based on state type
- Automated test case generation from failure transitions
- Integration with external FMEA tools (Excel import/export)
- Time-based predictive analysis (failure probability over time)

---

**Last Updated:** 2025-11-21
**Status:** READY FOR IMPLEMENTATION
**Assigned To:** [Agent/Developer]
**Estimated Duration:** 14-18 hours (can be parallelized across 2-3 agents)
