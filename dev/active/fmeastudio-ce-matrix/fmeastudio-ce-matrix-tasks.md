# Cause & Effect Matrix - Tasks

## Phase 1: Database & Backend API ✅

### Database Schema
- [ ] Create Prisma schema for `components` table
  - [ ] Add fields: id, project_id, name, type, parent_component_id, position
  - [ ] Add constraints: UNIQUE(project_id, name), CHECK(id != parent_component_id)
  - [ ] Add indexes: project_id, parent_component_id
- [ ] Create Prisma schema for `cause_effect_links` table
  - [ ] Add core fields: cause_type, cause_description, cause_component_id
  - [ ] Add FMEA fields: category_5m, severity, occurrence, rpn (GENERATED)
  - [ ] Add commissioning fields: is_testable, test_procedure, verification_status
  - [ ] Add traceability: linked_risk_assessment_id, linked_requirement_id, etc.
  - [ ] Add indexes: (project_id, cause_type), (project_id, rpn DESC)
- [ ] Create Prisma schema for `cause_effects` junction table
  - [ ] Add fields: cause_link_id, affected_component_id, effect_description, expected_state
  - [ ] Add cascading support: is_cascading, triggers_cause_id
  - [ ] Add constraint: UNIQUE(cause_link_id, affected_component_id)
- [ ] Generate Prisma migration
- [ ] Test migration on development database
- [ ] Seed database with SpaceX robot components (from Excel file)

### TypeScript Types (Shared Package)
- [ ] Create `packages/shared/src/types/component.ts`
  - [ ] ComponentType enum (MECHANICAL, ELECTRICAL, SOFTWARE, etc.)
  - [ ] Component interface
  - [ ] ComponentWithChildren interface (for hierarchy)
  - [ ] CreateComponentDTO, UpdateComponentDTO
- [ ] Create `packages/shared/src/types/cause-effect.ts`
  - [ ] CauseType enum (COMMISSIONING_EVENT, FAILURE_MODE, OPERATOR_ACTION)
  - [ ] Category5M enum (Man, Machine, Material, Method, Measurement)
  - [ ] VerificationStatus enum (NOT_TESTED, IN_PROGRESS, PASS, FAIL, BLOCKED)
  - [ ] CauseEffectLink interface
  - [ ] CauseEffect interface
  - [ ] CauseEffectWithEffects interface (includes nested effects array)
  - [ ] CreateCauseEffectDTO, UpdateCauseEffectDTO
  - [ ] CommissioningMatrixData interface (for commissioning view)
  - [ ] FailureAnalysisData interface (for FMEA view)
- [ ] Create `packages/shared/src/constants/cause-types.ts`
  - [ ] RPN thresholds (CRITICAL > 200, HIGH 100-200, MEDIUM 50-100, LOW < 50)
  - [ ] Default component types
  - [ ] Verification status labels

### Backend Services
- [ ] Create `ComponentsService.ts`
  - [ ] `getComponents(projectId)` - Get all components with hierarchy
  - [ ] `getComponent(id)` - Get single component
  - [ ] `createComponent(data)` - Create new component
  - [ ] `updateComponent(id, data)` - Update component
  - [ ] `deleteComponent(id)` - Delete (check for dependencies first)
  - [ ] `getComponentHierarchy(projectId)` - Get tree structure
  - [ ] `reorderComponents(projectId, newOrder)` - Update positions
- [ ] Create `CauseEffectService.ts`
  - [ ] `getCauseEffectLinks(projectId, type?)` - Get all/filtered links
  - [ ] `getCauseEffectLink(id)` - Get single link with effects
  - [ ] `createCauseEffectLink(data)` - Create link + effects
  - [ ] `updateCauseEffectLink(id, data)` - Update link + effects
  - [ ] `deleteCauseEffectLink(id)` - Delete link (cascade to effects)
  - [ ] `getCommissioningMatrix(projectId)` - Format for table view
  - [ ] `getFailureAnalysisData(projectId)` - Format for 5Ms view
  - [ ] `calculateRPN(severity, occurrence)` - Validate calculation
  - [ ] `getCascadingChain(linkId)` - Get full cascade tree
  - [ ] `validateNoCycles(linkId, triggersId)` - Prevent circular cascades

### Validation (Yup)
- [ ] Create `packages/backend/src/validators/component.validator.ts`
  - [ ] createComponentSchema (name required, type enum validation)
  - [ ] updateComponentSchema
- [ ] Create `packages/backend/src/validators/cause-effect.validator.ts`
  - [ ] createCauseEffectSchema (cause_type required, conditional fields)
  - [ ] updateCauseEffectSchema
  - [ ] Validate: If FAILURE_MODE, require category_5m + severity + occurrence
  - [ ] Validate: Severity/Occurrence between 1-10
  - [ ] Validate: effects array not empty

### REST API Routes
- [ ] Create `packages/backend/src/routes/components.ts`
  - [ ] GET /api/projects/:projectId/components
  - [ ] GET /api/components/:id
  - [ ] POST /api/projects/:projectId/components
  - [ ] PUT /api/components/:id
  - [ ] DELETE /api/components/:id
  - [ ] PUT /api/projects/:projectId/components/reorder
- [ ] Create `packages/backend/src/routes/cause-effect.ts`
  - [ ] GET /api/projects/:projectId/cause-effect
  - [ ] GET /api/projects/:projectId/cause-effect/commissioning-matrix
  - [ ] GET /api/projects/:projectId/cause-effect/failure-analysis
  - [ ] GET /api/cause-effect/:id
  - [ ] POST /api/projects/:projectId/cause-effect
  - [ ] PUT /api/cause-effect/:id
  - [ ] DELETE /api/cause-effect/:id
  - [ ] GET /api/cause-effect/:id/cascade-chain

### Unit Tests
- [ ] Write ComponentsService tests
  - [ ] Test hierarchy queries
  - [ ] Test delete with dependency check
  - [ ] Test reorder logic
- [ ] Write CauseEffectService tests
  - [ ] Test RPN calculation
  - [ ] Test commissioning matrix formatting
  - [ ] Test failure analysis grouping (5Ms)
  - [ ] Test cascade chain traversal
  - [ ] Test cycle detection

---

## Phase 2: Commissioning View UI 🔄

### Base Component
- [ ] Create `CommissioningView.tsx` component
  - [ ] Material-UI DataGrid setup
  - [ ] Fetch components and commissioning events via React Query
  - [ ] Transform data into grid format (components as columns)
  - [ ] Add loading state with skeleton
  - [ ] Add error handling with retry button

### Grid Configuration
- [ ] Configure DataGrid columns
  - [ ] First column: Event description (frozen, 250px wide)
  - [ ] Dynamic columns: One per component (150px each)
  - [ ] Column headers: Component name + type icon
  - [ ] Column sorting: By component position
- [ ] Configure DataGrid rows
  - [ ] One row per commissioning event
  - [ ] Row ID: cause_effect_link.id
  - [ ] Custom cell renderer for effects

### Custom Cell Component
- [ ] Create `ComponentEffectCell.tsx`
  - [ ] Display expected state text ("Off", "Stops", etc.)
  - [ ] Color-code by verification status:
    - ✅ Green: PASS
    - 🔴 Red: FAIL
    - 🟡 Yellow: IN_PROGRESS
    - ⚪ Gray: NOT_TESTED
  - [ ] Inline editing: Click → Editable text field
  - [ ] Dropdown suggestions: Common states ("Off", "Stops", "Retracts", "-")
  - [ ] Save on blur, cancel on Escape
  - [ ] Show loading spinner during save
  - [ ] Optimistic update via React Query

### Add Event Dialog
- [ ] Create `AddCommissioningEventDialog.tsx`
  - [ ] Trigger: "Add Event" button above grid
  - [ ] Form fields:
    - [ ] Event description (required, text area)
    - [ ] Related component (optional, dropdown)
    - [ ] Is testable? (checkbox, default true)
    - [ ] Test procedure (text area, conditional on testable)
  - [ ] Component effects section:
    - [ ] List all components as rows
    - [ ] Each row: Component name + effect input
    - [ ] Blank = no effect, "-" = explicitly no change
  - [ ] React Hook Form + Yup validation
  - [ ] Submit: Create cause_effect_link + all effects
  - [ ] Success: Close dialog, show toast, grid auto-refreshes

### Add Component Dialog
- [ ] Create `AddComponentDialog.tsx`
  - [ ] Trigger: "Add Component" button
  - [ ] Form fields:
    - [ ] Component name (required, unique validation)
    - [ ] Type (dropdown: MECHANICAL, ELECTRICAL, etc.)
    - [ ] Parent component (optional, dropdown for hierarchy)
    - [ ] Description (optional, text area)
  - [ ] Validation: Name must be unique within project
  - [ ] Submit: Create component, grid adds new column
  - [ ] Success: Close dialog, show toast

### PDF Export
- [ ] Create `packages/frontend/src/utils/pdf-export-commissioning.ts`
  - [ ] Generate table matching SpaceX R1 sheet format
  - [ ] Landscape orientation (A4 or Letter)
  - [ ] Component columns (headers rotated 45° if >10 components)
  - [ ] Color-coded cells (green/red/gray)
  - [ ] Header: Project name, date, revision
  - [ ] Footer: Sign-off section, page numbers
  - [ ] Use jsPDF library
- [ ] Add "Export PDF" button to CommissioningView
  - [ ] Click → Generate PDF → Download
  - [ ] Show loading indicator during generation
  - [ ] Handle errors gracefully

### React Query Integration
- [ ] Create `packages/frontend/src/hooks/useCEMatrix.ts`
  - [ ] `useComponents(projectId)` - Fetch components
  - [ ] `useCommissioningMatrix(projectId)` - Fetch commissioning data
  - [ ] `useCreateCauseEffect()` - Mutation for adding events
  - [ ] `useUpdateCauseEffect()` - Mutation for editing
  - [ ] `useDeleteCauseEffect()` - Mutation for deleting
  - [ ] `useCreateComponent()` - Mutation for adding components
  - [ ] Optimistic updates for all mutations
  - [ ] Invalidate queries on success

### State Management (Zustand)
- [ ] Create `packages/frontend/src/stores/ceMatrixStore.ts`
  - [ ] selectedCells: Set<string> (for multi-select editing)
  - [ ] editMode: boolean
  - [ ] viewMode: 'commissioning' | 'failure' | 'visualization'
  - [ ] filters: { verificationStatus, componentType }
  - [ ] Actions: toggleCell, setEditMode, setFilters

### E2E Tests
- [ ] Create `packages/e2e/tests/ce-matrix/commissioning-view.spec.ts`
  - [ ] Test: Load commissioning view, verify grid renders
  - [ ] Test: Add new commissioning event via dialog
  - [ ] Test: Edit effect cell inline, verify save
  - [ ] Test: Add new component, verify column appears
  - [ ] Test: Export PDF, verify download
  - [ ] Test: Filter by verification status
  - [ ] Test: Delete event, verify removal

---

## Phase 3: Failure Analysis View

### Base Component
- [ ] Create `FailureAnalysisView.tsx`
  - [ ] Accordion layout with 5 sections (5Ms categories)
  - [ ] Fetch failure modes via React Query
  - [ ] Group by category_5m
  - [ ] Sort by RPN (highest first) within each group
  - [ ] Expand/collapse accordion sections

### Failure Mode Card
- [ ] Create `FailureModeCard.tsx`
  - [ ] Display: Cause description (heading)
  - [ ] Display: RPN chip (color-coded by threshold)
  - [ ] Display: Severity, Occurrence (chips with labels)
  - [ ] Display: Affected components list with effects
  - [ ] Display: Linked risk assessment (clickable link)
  - [ ] Display: Linked mitigation (if exists, with status)
  - [ ] Show cascading effects indicator (if cascading)
  - [ ] Hover: Show full cascade chain in tooltip
  - [ ] Actions: Edit, Delete, Link to Mitigation

### RPN Color Utility
- [ ] Create `packages/frontend/src/utils/rpn-colors.ts`
  - [ ] `getRPNColor(rpn)` function
    - RPN > 200: 'error' (red)
    - RPN 100-200: 'warning' (orange)
    - RPN 50-100: 'info' (blue)
    - RPN < 50: 'success' (green)
  - [ ] `getRPNSeverity(rpn)` - Return MUI Chip color prop

### Add Failure Mode Dialog
- [ ] Create `AddFailureModeDialog.tsx`
  - [ ] Trigger: "Add Failure Mode" button
  - [ ] Form fields:
    - [ ] Failure description (required, text area)
    - [ ] Category 5M (required, dropdown with icons)
    - [ ] Related component (optional, dropdown)
    - [ ] Severity (required, slider 1-10 with labels)
    - [ ] Occurrence (required, slider 1-10 with labels)
    - [ ] Show calculated RPN (read-only, color-coded)
  - [ ] Component effects section (same as commissioning)
  - [ ] Option: "Create linked risk assessment" (checkbox, default true)
  - [ ] Submit: Create failure mode + optionally create risk assessment
  - [ ] Success: Close dialog, accordion auto-expands to new item

### Risk Assessment Integration
- [ ] Create `packages/backend/src/services/RiskAssessmentIntegration.ts`
  - [ ] `createRiskFromFailureMode(failureMode)` - Auto-create skeleton
  - [ ] `syncRPNToRiskAssessment(linkId)` - Update risk when C&E changes
  - [ ] `breakLink(linkId)` - Confirm dialog, unlink but keep both
- [ ] Add to CauseEffectService:
  - [ ] On createCauseEffectLink (FAILURE_MODE) → Auto-create risk if requested
  - [ ] On updateCauseEffectLink → Sync RPN to linked risk
  - [ ] On deleteCauseEffectLink → Warn about orphaning risk assessment

### Filters and Sorting
- [ ] Add filter controls to FailureAnalysisView
  - [ ] RPN range slider (0-1000)
  - [ ] Component multi-select
  - [ ] Category checkboxes (5Ms)
  - [ ] "Show only unmitigated" toggle
- [ ] Add sort controls
  - [ ] Sort by RPN (high to low / low to high)
  - [ ] Sort by category
  - [ ] Sort by component

### Cascade Chain Visualization
- [ ] Create `CascadeChainTooltip.tsx`
  - [ ] Hover over "cascading" indicator → Show chain
  - [ ] Format: Cause → Effect 1 → Cause 2 → Effect 2 → ...
  - [ ] Highlight current failure in chain
  - [ ] Click: Expand full chain in dialog

### E2E Tests
- [ ] Create `packages/e2e/tests/ce-matrix/failure-analysis.spec.ts`
  - [ ] Test: Load failure analysis view, verify 5Ms accordion
  - [ ] Test: Add failure mode, verify RPN calculation
  - [ ] Test: Auto-create risk assessment from failure mode
  - [ ] Test: Filter by RPN range
  - [ ] Test: Sort by RPN
  - [ ] Test: View cascade chain tooltip

---

## Phase 4: D3.js Visualization

### Fishbone Diagram
- [ ] Create `FishboneDiagram.tsx`
  - [ ] SVG container with responsive sizing (ResizeObserver)
  - [ ] Main spine (horizontal line)
  - [ ] 5 branches (one per 5M category, angled 30° from spine)
  - [ ] Sub-branches (failure modes, perpendicular to category branch)
  - [ ] Node circles (sized by RPN, colored by threshold)
  - [ ] Labels (category names, failure mode descriptions)
  - [ ] Legend (RPN color scale)

### Fishbone Interactions
- [ ] Zoom and pan controls
  - [ ] Mouse wheel: Zoom in/out
  - [ ] Drag: Pan diagram
  - [ ] Shift+Drag: Rectangle zoom (select area)
  - [ ] Reset button: Return to default view
- [ ] Node interactions
  - [ ] Hover: Show tooltip (RPN, severity, occurrence)
  - [ ] Click: Open detail panel (right sidebar)
  - [ ] Double-click: Zoom to branch
- [ ] Export controls
  - [ ] Export to SVG button
  - [ ] Export to PNG button (via canvas)
  - [ ] Copy to clipboard

### Flow Diagram (Cause → Effect Chains)
- [ ] Create `FlowDiagram.tsx`
  - [ ] Directed graph layout (D3 force simulation or hierarchical)
  - [ ] Nodes: Causes (circles) and Effects (squares)
  - [ ] Edges: Arrows showing cause → effect direction
  - [ ] Color-code nodes by type:
    - Blue: Commissioning events
    - Orange/Red: Failure modes (by RPN)
    - Green: Effects with no further cascade
  - [ ] Edge thickness: Represents severity (thicker = more severe)

### Flow Diagram Interactions
- [ ] Path highlighting
  - [ ] Hover node: Highlight all upstream and downstream paths
  - [ ] Show cascade depth (number of levels)
- [ ] Node interactions
  - [ ] Click: Open detail panel
  - [ ] Double-click: Collapse/expand cascade subtree
- [ ] Layout controls
  - [ ] Force-directed vs hierarchical layout toggle
  - [ ] Adjust spacing slider
  - [ ] Group by component toggle

### D3.js Utilities (from PROJECTREPORTER)
- [ ] Create `packages/frontend/src/utils/d3-zoom.ts`
  - [ ] `createZoomBehavior(svg, options)` - Reusable zoom setup
  - [ ] `handleRectangleZoom(svg, selection)` - Shift+drag zoom
  - [ ] `resetZoom(svg, transition)` - Animate back to default
- [ ] Create `packages/frontend/src/utils/d3-export.ts`
  - [ ] `exportSVG(svgRef)` - Download SVG file
  - [ ] `exportPNG(svgRef, options)` - Convert to PNG via canvas
  - [ ] `exportPDF(svgRef, options)` - Use svg2pdf.js

### Detail Panel
- [ ] Create `VisualizationDetailPanel.tsx`
  - [ ] Slide-in panel (right side, 400px wide)
  - [ ] Show selected node/edge details
  - [ ] For causes: Description, RPN, effects list, linked items
  - [ ] For effects: Expected state, cascading info
  - [ ] Actions: Edit, Delete, Navigate to linked items
  - [ ] Close button (X in corner)

### E2E Tests
- [ ] Create `packages/e2e/tests/ce-matrix/visualization.spec.ts`
  - [ ] Test: Fishbone diagram renders all 5M branches
  - [ ] Test: Click node, detail panel opens
  - [ ] Test: Zoom in/out with mouse wheel
  - [ ] Test: Export SVG, verify download
  - [ ] Test: Flow diagram shows cascading paths
  - [ ] Test: Hover path highlights upstream/downstream

---

## Phase 5: Auto-Test Generation

### Test Template System
- [ ] Create `packages/backend/src/services/TestGenerationService.ts`
  - [ ] `generateTestsFromCommissioningEvent(linkId)` - Auto-create tests
  - [ ] Template structure:
    - Test name: "[Event Description] - [Component Name]"
    - Preconditions: Extract from cause description
    - Action: "Trigger [event]"
    - Expected result: "[Component] should [expected state]"
    - Pass criteria: "State matches expected"
  - [ ] One test per affected component
  - [ ] Mark as auto-generated (flag in tests table)

### Test Templates
- [ ] Create test template for E-Stop event
  - [ ] Example: "E-Stop Activation - Juicebox should power off"
  - [ ] Preconditions: "System running normally"
  - [ ] Action: "Press E-Stop button"
  - [ ] Expected: "Juicebox powers off within 500ms"
- [ ] Create test template for power loss event
- [ ] Create test template for network timeout event

### Test Execution Integration
- [ ] Link tests back to C&E matrix
  - [ ] Add `linked_cause_effect_id` to tests table
  - [ ] When test executes → Update `verification_status` in C&E link
  - [ ] Status flow: NOT_TESTED → IN_PROGRESS → PASS/FAIL/BLOCKED
- [ ] Sync mechanism:
  - [ ] Test PASS → C&E verification_status = PASS
  - [ ] Test FAIL → C&E verification_status = FAIL + copy failure notes
  - [ ] Test BLOCKED → C&E verification_status = BLOCKED

### Bulk Test Generation
- [ ] Create `BulkTestGenerationDialog.tsx`
  - [ ] Trigger: "Generate Tests" button on CommissioningView
  - [ ] Show preview: List of tests that will be created
  - [ ] Options: Include only testable events, filter by component
  - [ ] Confirm → Create all tests in batch
  - [ ] Show progress: "Creating test 5/20..."
  - [ ] Success: Navigate to Tests module showing new tests

### Retest Workflow
- [ ] Add retest functionality to FailureModeCard
  - [ ] Show "Retest Required" badge if verification_status = FAIL
  - [ ] "Schedule Retest" button → Creates retest task
  - [ ] Retest task includes: Original test ID, corrective action notes
  - [ ] On retest PASS → Update C&E matrix verification_status

### E2E Tests
- [ ] Create `packages/e2e/tests/ce-matrix/auto-test-generation.spec.ts`
  - [ ] Test: Create commissioning event, verify tests auto-generated
  - [ ] Test: Execute test, verify C&E verification status updates
  - [ ] Test: Bulk generate tests for all events
  - [ ] Test: Retest workflow after failure

---

## Next Steps

1. **Immediate:** Start Phase 1 - Create Prisma schema for components table
2. **Reference:** Import SpaceX components from Excel file (`271 008 003 REV1.xlsx`)
3. **Coordination:** Ensure components table is complete before starting cause_effect_links (foreign key dependency)

## Blockers

- None currently

## Notes

- **Boss Priority:** Commissioning view (Phase 2) is critical - demo to boss after Week 3
- **SpaceX Example:** Use R1 sheet format as reference for commissioning PDF export
- **Component Import:** May need to manually create initial components from SpaceX Excel (parsing complex)
- **RPN Formula:** Database calculates RPN automatically (S × O), no manual override allowed
- **Cascade Depth:** Limit to 10 levels in UI to prevent infinite loops from database cycles
- **Performance:** Consider pagination if >100 events (unlikely but plan for it)

## Implementation Order Rationale

**Why Phase 1 first (Database):**
- Backend API needed for all UI work
- Type definitions in shared package used by frontend
- Can test services independently before UI

**Why Phase 2 before Phase 3 (Commissioning before Failure Analysis):**
- Boss demo happens Week 3, needs commissioning view
- Commissioning simpler (no RPN calculations)
- Builds confidence before tackling complex failure analysis

**Why Phase 4 after Phase 2-3 (Visualizations last):**
- Requires both commissioning and failure data to be interesting
- D3.js is "nice to have", table views are "must have"
- Can develop in parallel once Phase 1 is complete

**Why Phase 5 last (Auto-Tests):**
- Depends on Tests module being implemented
- Integration feature, not core C&E functionality
- Can be added incrementally (start with manual tests)

---

**Last Updated:** 2025-11-04
**Status:** Tasks Defined, Ready to Start Phase 1
