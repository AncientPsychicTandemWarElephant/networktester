# Cause & Effect ↔ System States Integration - Task Checklist

## Phase 1: Database Schema & Backend APIs (4-5 hours)

### Task 1.1: Database Migration - New Table (1-2 hours)

- [ ] Open `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/prisma/schema.prisma`
- [ ] Add `TransitionType` enum with 4 values (ERROR, SAFETY, RECOVERY, DEGRADED)
- [ ] Add `FailureStateTransition` model with all fields from context.md
- [ ] Add relations to `SystemState` model (`FailureTransitionsFrom`, `FailureTransitionsTo`)
- [ ] Run `cd /home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend`
- [ ] Run `npx prisma migrate dev --name add-failure-state-transitions`
- [ ] Verify migration completes without errors
- [ ] Run `npx prisma generate` to regenerate TypeScript types
- [ ] Verify Prisma Client includes new table and enums

**Success Criteria:**
- Migration runs cleanly
- Database has `FailureStateTransition` table
- TypeScript types include `FailureStateTransition`, `TransitionType`

---

### Task 1.2: Backend Service - FailureStateTransitionService (1 hour)

- [ ] Create `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/services/FailureStateTransitionService.ts`
- [ ] Implement `create(data: CreateFailureStateTransitionInput)` method
- [ ] Implement `update(id: string, data: UpdateFailureStateTransitionInput)` method
- [ ] Implement `delete(id: string)` method (soft delete)
- [ ] Implement `findById(id: string)` method
- [ ] Implement `findByFailureMode(failureModeId: string)` method
- [ ] Implement `findByState(stateId: string)` method
- [ ] Implement `findByProject(projectId: string)` method
- [ ] Add validation logic for S/O/D ranges (1-10)
- [ ] Add audit logging for all mutations

**Success Criteria:**
- All CRUD methods work
- Soft deletes applied correctly
- Validation prevents invalid data

---

### Task 1.3: Backend Service Enhancements - SystemStatesService (1 hour)

- [ ] Open `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/services/SystemStatesService.ts`
- [ ] Add method `getStateWithFailures(stateId: string)`:
  - Include `FailureTransitionsFrom` with nested `CauseEffect` and `ToState`
  - Filter by `deletedAt: null`
  - Return state with array of failures
- [ ] Add method `calculateStateRisk(stateId: string)`:
  - Sum all failure RPNs in state
  - Count critical/high/medium/low failures
  - Return `{ totalRPN, criticalCount, highCount, mediumCount, lowCount }`
- [ ] Add method `getStateDiagramWithFailures(projectId: string)`:
  - Get all states for project
  - Get all failure transitions
  - Format as `{ nodes, edges }` for ReactFlow
  - Include normal edges + failure edges
  - Add risk summary to each node

**Success Criteria:**
- `getStateWithFailures()` returns correct nested data
- `calculateStateRisk()` aggregates RPNs correctly
- `getStateDiagramWithFailures()` includes all edge types

---

### Task 1.4: Backend Service Enhancements - CauseEffectService (1 hour)

- [ ] Open `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/services/CauseEffectService.ts`
- [ ] Add method `getFailureStateRisks(failureId: string)`:
  - Get all `StateRiskOverride` records for failure
  - Get all `FailureStateTransition` records for failure
  - Return array of state risks with transition info
- [ ] Add method `linkFailureToComponent(failureId: string, componentId: string, strength?: number, notes?: string)`:
  - Create `ComponentFailureLink` record
  - Validate both IDs exist
  - Return created link
- [ ] Add method `unlinkFailureFromComponent(failureId: string, componentId: string)`:
  - Soft delete `ComponentFailureLink` record
- [ ] Add method `getFailuresByComponent(componentId: string)`:
  - Query `ComponentFailureLink` table
  - Include full `CauseEffect` data
  - Return array of failures for component

**Success Criteria:**
- `getFailureStateRisks()` returns complete state context
- Component linking works bidirectionally
- Query by component returns correct failures

---

### Task 1.5: Backend Routes - New Endpoints (30-60 mins)

- [ ] Create `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/routes/failure-state-transitions.routes.ts`
- [ ] Implement `GET /api/failure-state-transitions/project/:projectId`
- [ ] Implement `POST /api/failure-state-transitions`
- [ ] Implement `PUT /api/failure-state-transitions/:id`
- [ ] Implement `DELETE /api/failure-state-transitions/:id`
- [ ] Open `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/routes/system-states.routes.ts`
- [ ] Add route `GET /api/system-states/:stateId/failures`
- [ ] Add route `GET /api/system-states/:stateId/risk-summary`
- [ ] Add route `GET /api/system-states/diagram` (accepts `?includeFailures=true` query param)
- [ ] Open `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/routes/cause-effect.routes.ts`
- [ ] Add route `GET /api/cause-effects/:failureId/state-risks`
- [ ] Add route `POST /api/cause-effects/:failureId/component-link`
- [ ] Add route `DELETE /api/cause-effects/:failureId/component-link/:componentId`
- [ ] Add route `GET /api/cause-effects/by-component/:componentId`
- [ ] Register new routes in `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/index.ts`
- [ ] Test all endpoints with Postman or curl

**Success Criteria:**
- All endpoints return 200 OK with valid data
- POST/PUT/DELETE endpoints mutate data correctly
- Error responses (400/404/500) handled properly

---

## Phase 2: System States Tab Enhancement (4-5 hours)

### Task 2.1: ReactFlow Failure Edges (2-3 hours)

- [ ] Open `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/system-states/SystemStatesPage.tsx`
- [ ] Create custom edge component `FailureEdge.tsx`:
  - Red dashed line styling (`stroke: #ef4444, strokeDasharray: '5,5'`)
  - Label with failure description and RPN
  - Click handler to navigate to Cause & Effect tab
- [ ] Create custom edge component `RecoveryEdge.tsx`:
  - Green dotted line styling (`stroke: #10b981, strokeDasharray: '3,3'`)
  - Label with "Recovery" or custom text
- [ ] Create custom edge component `SafetyEdge.tsx`:
  - Purple dashed line styling (`stroke: #8b5cf6, strokeDasharray: '5,5'`)
  - Label with safety action
- [ ] Update ReactFlow initialization to include custom edge types:
  ```typescript
  const edgeTypes = {
    failure: FailureEdge,
    recovery: RecoveryEdge,
    safety: SafetyEdge
  }
  ```
- [ ] Fetch failure transitions from API using `useStateDiagramWithFailures(projectId)`
- [ ] Map failure transitions to ReactFlow edges:
  ```typescript
  const failureEdges = failureTransitions.map(ft => ({
    id: `failure-${ft.id}`,
    source: ft.fromStateId,
    target: ft.toStateId,
    type: ft.transitionType.toLowerCase(),
    label: `${ft.CauseEffect.description} (${ft.CauseEffect.rpn})`,
    data: { failureId: ft.failureModeId, rpn: ft.CauseEffect.rpn }
  }))
  ```
- [ ] Merge normal edges + failure edges into single array for ReactFlow
- [ ] Test: Create failure transition → Verify red dashed edge appears
- [ ] Test: Click failure edge → Verify navigation to Cause & Effect tab

**Success Criteria:**
- Failure edges render with correct styling (red dashed)
- Edge labels show failure description + RPN
- Clicking edge navigates to Cause & Effect with context
- Performance acceptable with 50+ edges

---

### Task 2.2: State Node Risk Badges (1 hour)

- [ ] Open `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/system-states/SystemStateNode.tsx`
- [ ] Add risk badge to node header:
  ```typescript
  {state.totalRPN > 0 && (
    <span className={`risk-badge ${getRiskClass(state.totalRPN)}`}>
      RPN: {state.totalRPN}
    </span>
  )}
  ```
- [ ] Add critical count indicator (optional):
  ```typescript
  {state.criticalCount > 0 && (
    <span className="critical-indicator">
      🔴 {state.criticalCount} critical
    </span>
  )}
  ```
- [ ] Update CSS for risk badges (use shared color scheme from context.md)
- [ ] Test: States with failures show badges
- [ ] Test: Badge colors match risk level (critical=red, high=orange, etc.)

**Success Criteria:**
- Risk badges visible on all states with failures
- Badge colors correct per risk level
- Hover shows tooltip with breakdown (optional)

---

### Task 2.3: State Sidebar with Failure List (1-2 hours)

- [ ] Create `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/system-states/StateSidebar.tsx`
- [ ] Create sidebar component with sections:
  - State name and type
  - Risk summary (total RPN, critical/high/medium/low counts)
  - List of failures in this state (top 10 by RPN)
  - Normal transitions (in/out)
  - Failure transitions (in/out)
  - Quick actions ("Add Failure", "View in Cause & Effect")
- [ ] Hook up sidebar to state node click event in `SystemStatesPage.tsx`:
  ```typescript
  const [selectedState, setSelectedState] = useState<SystemState | null>(null)

  const handleNodeClick = (event, node) => {
    setSelectedState(node.data.state)
  }
  ```
- [ ] Fetch failure data with `useStateFailures(selectedState.id)` hook
- [ ] Render failures as list with:
  - Description
  - RPN badge
  - "View →" button to jump to Cause & Effect
- [ ] Add "View All in Cause & Effect Tab" button:
  ```typescript
  onClick={() => navigate(`/cause-effect?filterState=${selectedState.id}`)}
  ```
- [ ] Test: Click state → Sidebar opens
- [ ] Test: Click "View →" → Navigates to failure in Cause & Effect tab
- [ ] Test: Close sidebar → State deselected

**Success Criteria:**
- Sidebar opens when clicking state node
- Failure list accurate and sortable by RPN
- Navigation buttons work correctly
- Sidebar responsive (mobile-friendly)

---

## Phase 3: Cause & Effect Tab Enhancement (4-5 hours)

### Task 3.1: Smart Component Selector (2 hours)

- [ ] Create `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/cause-effect/ComponentSelector.tsx`
- [ ] Implement hierarchical dropdown using `react-select`:
  - Fetch components with `useComponents(projectId)` hook
  - Build tree structure with indentation based on `depth`
  - Format options: `"└─ Motor Bearings (COMPONENT)"`
  - Support search/filter
  - Support keyboard navigation
- [ ] Add "Recently Used" section at top (optional)
- [ ] Add component thumbnail preview on hover (optional)
- [ ] Update `CauseEffectModal` to use `ComponentSelector` instead of text input:
  ```typescript
  <ComponentSelector
    projectId={currentProjectId}
    value={formData.componentId}
    onChange={(id) => setFormData(prev => ({ ...prev, componentId: id }))}
    placeholder="Select component from project..."
  />
  ```
- [ ] Add hidden input to store `componentId` for form submission
- [ ] Test: Dropdown shows all components
- [ ] Test: Hierarchy visible (indentation)
- [ ] Test: Search filters correctly
- [ ] Test: Selection saves component ID

**Success Criteria:**
- Component selector shows hierarchical tree
- Search/filter works
- Selection links to `ComponentFailureLink` table
- No manual text entry needed

---

### Task 3.2: Grid Columns - "Occurs In States" & "Triggers Transition" (1 hour)

- [ ] Open `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/pages/CauseEffectPage.tsx`
- [ ] Add new column after "Description":
  ```typescript
  {
    headerName: 'Component',
    field: 'component.componentName',
    width: 150,
    valueGetter: (params) => params.data.ComponentFailureLink?.[0]?.Component?.componentName || '—'
  }
  ```
- [ ] Add new column after "RPN":
  ```typescript
  {
    headerName: 'Occurs In States',
    field: 'stateRisks',
    width: 200,
    cellRenderer: StateChipsCellRenderer,  // Create this component
    filter: false
  }
  ```
- [ ] Add new column after "Occurs In States":
  ```typescript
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
  ```
- [ ] Create cell renderer component `StateChipsCellRenderer.tsx`:
  - Render state names as chips (max 3 visible, "+ N more")
  - Click chip → Navigate to System States tab with state highlighted
  - Use risk colors for chip backgrounds
- [ ] Update data fetching to include nested `stateRisks` and `triggersTransition` data
- [ ] Test: Grid displays component names correctly
- [ ] Test: State chips render and are clickable
- [ ] Test: Transition badge shows target state name

**Success Criteria:**
- All new columns render correctly
- State chips clickable and navigate properly
- Component column populated from link table
- No performance degradation

---

### Task 3.3: State Configuration Modal (1-2 hours)

- [ ] Create `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/cause-effect/StateConfigModal.tsx`
- [ ] Design modal UI with sections:
  - Header: "Configure State Behavior for: [Failure Description]"
  - List of all project states with checkboxes
  - For each enabled state:
    - S/O/D inputs (1-10)
    - Calculated RPN display
    - "Triggers Transition To" dropdown
    - "Transition Type" dropdown (ERROR/SAFETY/DEGRADED)
    - "Automatic" checkbox
- [ ] Fetch project states with `useSystemStates(projectId)` hook
- [ ] Implement state enable/disable toggle:
  ```typescript
  const [enabledStates, setEnabledStates] = useState<Set<string>>(new Set())
  ```
- [ ] Implement state-specific risk inputs:
  ```typescript
  const [stateRisks, setStateRisks] = useState<Record<string, StateRisk>>({})
  ```
- [ ] Calculate RPN in real-time as S/O/D values change
- [ ] Save button handler:
  - POST to `/api/cause-effects/:failureId/state-risks` (bulk create/update)
  - POST to `/api/failure-state-transitions` (for each transition)
  - Invalidate React Query cache
  - Close modal
- [ ] Add "Configure States" button to `CauseEffectModal` form:
  ```typescript
  <Button
    type="button"
    variant="secondary"
    onClick={() => setShowStateConfig(true)}
  >
    Configure State Behavior
  </Button>
  ```
- [ ] Test: Modal opens from failure form
- [ ] Test: Enable/disable states
- [ ] Test: RPN calculates correctly
- [ ] Test: Save creates state risks and transitions
- [ ] Test: Close modal without saving → No changes persisted

**Success Criteria:**
- Modal UI intuitive and responsive
- State risk configuration saves correctly
- Transition configuration saves correctly
- Real-time RPN calculation works
- Form validation prevents invalid data

---

## Phase 4: React Query Hooks (1 hour)

### Task 4.1: System States Hooks

- [ ] Open `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/hooks/useSystemStates.ts`
- [ ] Add hook `useStateFailures(stateId: string)`:
  ```typescript
  export function useStateFailures(stateId: string) {
    return useQuery({
      queryKey: ['state-failures', stateId],
      queryFn: () => api.get(`/system-states/${stateId}/failures`),
      enabled: !!stateId
    })
  }
  ```
- [ ] Add hook `useStateRiskSummary(stateId: string)`:
  ```typescript
  export function useStateRiskSummary(stateId: string) {
    return useQuery({
      queryKey: ['state-risk-summary', stateId],
      queryFn: () => api.get(`/system-states/${stateId}/risk-summary`),
      enabled: !!stateId
    })
  }
  ```
- [ ] Add hook `useStateDiagramWithFailures(projectId: string)`:
  ```typescript
  export function useStateDiagramWithFailures(projectId: string) {
    return useQuery({
      queryKey: ['state-diagram-with-failures', projectId],
      queryFn: () => api.get(`/system-states/diagram?includeFailures=true`),
      enabled: !!projectId
    })
  }
  ```

---

### Task 4.2: Cause & Effect Hooks

- [ ] Open `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/hooks/useCauseEffect.ts`
- [ ] Add hook `useFailureStateRisks(failureId: string)`:
  ```typescript
  export function useFailureStateRisks(failureId: string) {
    return useQuery({
      queryKey: ['failure-state-risks', failureId],
      queryFn: () => api.get(`/cause-effects/${failureId}/state-risks`),
      enabled: !!failureId
    })
  }
  ```
- [ ] Add mutation `useComponentFailureLink()`:
  ```typescript
  export function useComponentFailureLink() {
    const queryClient = useQueryClient()
    return useMutation({
      mutationFn: (data: { failureId: string; componentId: string; strength?: number }) =>
        api.post(`/cause-effects/${data.failureId}/component-link`, data),
      onSuccess: () => {
        queryClient.invalidateQueries(['cause-effects'])
      }
    })
  }
  ```
- [ ] Add hook `useFailuresByComponent(componentId: string)`:
  ```typescript
  export function useFailuresByComponent(componentId: string) {
    return useQuery({
      queryKey: ['failures-by-component', componentId],
      queryFn: () => api.get(`/cause-effects/by-component/${componentId}`),
      enabled: !!componentId
    })
  }
  ```

**Success Criteria:**
- All hooks work correctly
- Data fetches on component mount
- Mutations invalidate cache properly
- TypeScript types inferred correctly

---

## Phase 5: Testing & Polish (2-3 hours)

### Task 5.1: E2E Tests (Playwright)

- [ ] Create `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/e2e/cause-effect-integration.spec.ts`
- [ ] Write test: "System States shows failure edges"
- [ ] Write test: "Click state node opens sidebar with failures"
- [ ] Write test: "Click failure edge navigates to Cause & Effect"
- [ ] Write test: "Navigate from Cause & Effect to System States"
- [ ] Write test: "Component selector shows project components"
- [ ] Write test: "Configure state behavior saves correctly"
- [ ] Write test: "State chips in grid are clickable"
- [ ] Run tests: `cd packages/frontend && pnpm test:e2e`
- [ ] Fix any failing tests

---

### Task 5.2: TypeScript Type Checking

- [ ] Run `cd /home/nicktrevean/PROJECTS/FMEASTUDIO && pnpm typecheck`
- [ ] Fix any TypeScript errors in:
  - `SystemStatesPage.tsx`
  - `CauseEffectPage.tsx`
  - `ComponentSelector.tsx`
  - `StateConfigModal.tsx`
  - Service files
- [ ] Verify all hook types are correct

---

### Task 5.3: Performance Testing

- [ ] Test with 100+ states in diagram
- [ ] Test with 50+ failure edges
- [ ] Test with 500+ failures in Cause & Effect grid
- [ ] Profile ReactFlow rendering (Chrome DevTools)
- [ ] Profile AG Grid rendering
- [ ] Optimize if needed (memoization, pagination, virtualization)

---

### Task 5.4: UI Polish

- [ ] Add loading spinners for async operations
- [ ] Add error boundaries for components
- [ ] Add toast notifications for success/error
- [ ] Add tooltips for help text
- [ ] Responsive design (mobile/tablet)
- [ ] Accessibility (ARIA labels, keyboard navigation)

---

### Task 5.5: Documentation

- [ ] Update `/home/nicktrevean/PROJECTS/FMEASTUDIO/CLAUDE.md`:
  - Add section describing integration
  - Document new tables and relationships
  - Note completed enhancements
- [ ] Create user guide (optional):
  - How to link failures to components
  - How to configure state-specific risks
  - How to navigate between tabs

---

## Success Checklist

- [ ] **Database:** Migration applied, new table exists
- [ ] **Backend:** All endpoints return correct data
- [ ] **System States Tab:** Failure edges render with correct styling
- [ ] **System States Tab:** State nodes show risk badges
- [ ] **System States Tab:** Sidebar opens with failure list
- [ ] **System States Tab:** Navigation to Cause & Effect works
- [ ] **Cause & Effect Tab:** Component selector shows hierarchical tree
- [ ] **Cause & Effect Tab:** Grid shows "Occurs In States" column
- [ ] **Cause & Effect Tab:** Grid shows "Triggers Transition" column
- [ ] **Cause & Effect Tab:** State config modal saves correctly
- [ ] **Cause & Effect Tab:** Navigation to System States works
- [ ] **Bidirectional:** Clicking state in System States → filters Cause & Effect
- [ ] **Bidirectional:** Clicking state chip in Cause & Effect → highlights System States
- [ ] **Tests:** All E2E tests pass
- [ ] **TypeScript:** No type errors
- [ ] **Performance:** No degradation with large datasets

---

## Blockers

**Current Blockers:** None

**Potential Blockers:**
- ReactFlow performance with 100+ edges → May need edge clustering
- AG Grid performance with nested data → May need flattened structure
- State config modal complexity → May need simplified UX

---

## Notes

### Implementation Order
1. Backend first (database, services, routes) - can be done in parallel with frontend
2. System States tab enhancements
3. Cause & Effect tab enhancements
4. Integration testing and polish

### Decisions Made
- ✅ Use existing `ComponentFailureLink` table (no new table needed)
- ✅ Use existing `StateRiskOverride` table for state-specific RPN
- ✅ Create new `FailureStateTransition` table for failure-triggered transitions
- ✅ Custom ReactFlow edges for visual distinction (red dashed = failure)
- ✅ Hierarchical component selector (no manual text entry)

### Open Questions
- Should we add batch edit for linking existing failures to components?
- Should we add AI-suggested failures based on component type?
- Should we export state diagram with failures as PDF/image?

---

**Last Updated:** 2025-11-21
**Status:** READY TO START
**Estimated Time:** 14-18 hours
**Next Action:** Begin Phase 1, Task 1.1 (Database Migration)
