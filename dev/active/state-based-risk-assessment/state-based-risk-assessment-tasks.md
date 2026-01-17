# State-Based Risk Assessment - Tasks

## Phase 1: Database Schema & Backend API

### Database Setup
- [ ] Add Failure model to `/packages/backend/prisma/schema.prisma`
- [ ] Add ComponentEffect model to schema
- [ ] Add StateRiskOverride model to schema
- [ ] Add FailureCategory enum with all IEC 60812 categories
- [ ] Add indexes for category, deletedAt, foreign keys
- [ ] Add cascade delete rules (Failure → ComponentEffect, StateRiskOverride)
- [ ] Add RESTRICT rule for State deletion (prevent if overrides exist)
- [ ] Create migration: `npx prisma migrate dev --name add-failure-tables`
- [ ] Verify migration applied successfully
- [ ] Generate Prisma Client: `npx prisma generate`

### RPN Calculation Logic
- [ ] Create `/packages/backend/src/utils/rpnCalculator.ts`
- [ ] Implement `calculateBaseRPN(s: number, o: number, d: number): number`
- [ ] Implement `calculateStateRPN(failure, stateId): number` (base or override)
- [ ] Implement `getMaxRPN(failure): { maxRPN, maxRPNState }`
- [ ] Implement `getRPNSeverity(rpn: number): string` (Critical/High/Medium/Low)
- [ ] Add validation: S, O, D must be 1-10 integers
- [ ] Write unit tests for RPN calculator

### Backend Service Layer
- [ ] Create `/packages/backend/src/services/failures.service.ts`
- [ ] Implement `getAllFailures(filters?: FailureFilters)` method
- [ ] Implement `getFailureById(id: string)` method
- [ ] Implement `createFailure(data: CreateFailureInput)` method
- [ ] Implement `updateFailure(id: string, data: UpdateFailureInput)` method
- [ ] Implement `deleteFailure(id: string, force?: boolean)` method (soft delete)
- [ ] Implement `getFailureUsage(id: string)` method (check if used in stories)
- [ ] Implement `createStateOverride(failureId, data)` method
- [ ] Implement `deleteStateOverride(overrideId)` method
- [ ] Implement `getMatrixData()` method (optimized for matrix view)
- [ ] Add unique name validation (warn on duplicates, don't block)
- [ ] Add soft delete query filter helper

### Backend Routes
- [ ] Create `/packages/backend/src/routes/failures.routes.ts`
- [ ] Implement GET `/api/failures` route
- [ ] Implement GET `/api/failures/:id` route
- [ ] Implement POST `/api/failures` route
- [ ] Implement PUT `/api/failures/:id` route
- [ ] Implement DELETE `/api/failures/:id` route
- [ ] Implement POST `/api/failures/:id/overrides` route
- [ ] Implement DELETE `/api/failures/:id/overrides/:overrideId` route
- [ ] Implement GET `/api/failures/matrix` route
- [ ] Register routes in `/packages/backend/src/index.ts`

### Validation
- [ ] Add Failure validation schemas to `/packages/backend/src/middleware/validation.ts`
- [ ] Create `createFailureSchema` (all required fields)
- [ ] Create `updateFailureSchema` (all fields optional)
- [ ] Create `createOverrideSchema` (S, O, D validation)
- [ ] Apply validation middleware to routes
- [ ] Test validation edge cases (S/O/D out of range, missing fields)

### Backend Testing
- [ ] Create `/packages/backend/src/__tests__/rpnCalculator.test.ts`
- [ ] Test: Calculate base RPN (8 × 2 × 5 = 80)
- [ ] Test: Calculate state RPN with override
- [ ] Test: Calculate state RPN without override (falls back to base)
- [ ] Test: Get max RPN across all states
- [ ] Test: RPN severity classification
- [ ] Create `/packages/backend/src/__tests__/failures.test.ts`
- [ ] Test: GET all failures (empty, with data, with filters)
- [ ] Test: GET single failure (found, not found, with overrides)
- [ ] Test: POST create failure (success, validation errors)
- [ ] Test: PUT update failure (success, not found)
- [ ] Test: DELETE soft delete (success, in use warning)
- [ ] Test: POST create override (success, duplicate error)
- [ ] Test: DELETE override (success, not found)
- [ ] Test: GET matrix data (correct structure)
- [ ] Run tests: `npm test failures.test.ts`
- [ ] Verify 90%+ coverage on RPN calculation

## Phase 2: List View UI

### Shared Types
- [ ] Create `/packages/shared/src/types/failure.ts`
- [ ] Define `Failure` interface
- [ ] Define `CreateFailureInput` type
- [ ] Define `UpdateFailureInput` type
- [ ] Define `ComponentEffect` interface
- [ ] Define `StateRiskOverride` interface
- [ ] Define `FailureCategory` enum (matches backend)
- [ ] Define `FailureFilters` type
- [ ] Export all types
- [ ] Create `/packages/shared/src/types/rpn.ts`
- [ ] Define `RPNCalculation` type
- [ ] Define `RPNSeverity` type
- [ ] Export RPN types

### React Query Hooks
- [ ] Create `/packages/frontend/src/hooks/useFailures.ts`
- [ ] Implement `useFailures(filters?)` hook (GET all)
- [ ] Implement `useFailure(id)` hook (GET single)
- [ ] Implement `useCreateFailure()` mutation
- [ ] Implement `useUpdateFailure()` mutation
- [ ] Implement `useDeleteFailure()` mutation
- [ ] Implement `useCreateOverride()` mutation
- [ ] Implement `useDeleteOverride()` mutation
- [ ] Implement `useMatrixData()` hook (GET matrix)
- [ ] Add optimistic updates for create/update/delete
- [ ] Add error handling with toast notifications
- [ ] Add cache invalidation on mutations

### Frontend RPN Utils
- [ ] Create `/packages/frontend/src/utils/rpnUtils.ts`
- [ ] Implement `calculateRPN(s, o, d)` (matches backend)
- [ ] Implement `getRPNColor(rpn)` (red/orange/yellow/green)
- [ ] Implement `getRPNSeverity(rpn)` (Critical/High/Medium/Low)
- [ ] Implement `formatRPN(rpn)` (display formatting)

### Page Component
- [ ] Create `/packages/frontend/src/pages/CauseEffectPage.tsx`
- [ ] Create `/packages/frontend/src/pages/CauseEffectPage.css`
- [ ] Set up page layout (header, view toggle, content area)
- [ ] Add page header with title and description
- [ ] Add view toggle button (List ↔ Matrix)
- [ ] Manage view state (localStorage persistence)
- [ ] Add search input (filter by name, description, cause, effect)
- [ ] Add category filter dropdown
- [ ] Add component filter dropdown (multi-select)
- [ ] Add RPN range filter (min/max sliders)
- [ ] Handle loading state (skeleton)
- [ ] Handle error state (error message)
- [ ] Handle empty state (guidance with examples)

### List View Component
- [ ] Create `/packages/frontend/src/components/FailureListView.tsx`
- [ ] Display failures in list (sortable)
- [ ] Show failure name, category, base RPN
- [ ] Show risk severity badge (color-coded)
- [ ] Show affected components count
- [ ] Show state overrides count
- [ ] Highlight selected failure
- [ ] Implement click to select/view
- [ ] Add [+ Add Failure] button at top
- [ ] Add search/filter controls
- [ ] Handle empty list with guidance
- [ ] Show loading skeleton
- [ ] Implement infinite scroll or pagination (if > 50 failures)

### Detail Panel Component
- [ ] Create `/packages/frontend/src/components/FailureDetailPanel.tsx`
- [ ] Display failure info (name, description, category)
- [ ] Show cause and effect sections
- [ ] Show current controls
- [ ] Display base risk (S, O, D, RPN) with visual indicators
- [ ] Show affected components list (with links to components)
- [ ] Show state overrides list
- [ ] For each override: state name, color, S, O, D, RPN, rationale
- [ ] Highlight max RPN state
- [ ] Add [Edit] button
- [ ] Add [Delete] button with confirmation
- [ ] Add [Add Override] button
- [ ] Handle "no failure selected" placeholder
- [ ] Switch to edit mode when [Edit] clicked

### Add/Edit Failure Form
- [ ] Create `/packages/frontend/src/components/AddFailureForm.tsx`
- [ ] Use React Hook Form + Yup validation
- [ ] Add name input (required, 5-200 chars)
- [ ] Add description textarea (required, 10-1000 chars)
- [ ] Add category dropdown (required, IEC 60812 categories)
- [ ] Add subcategory input (optional, 1-100 chars)
- [ ] Add cause textarea (required, 10-1000 chars)
- [ ] Add effect textarea (required, 10-1000 chars)
- [ ] Add current controls textarea (optional, max 1000 chars)
- [ ] Add base severity input (required, 1-10, slider or number)
- [ ] Add base occurrence input (required, 1-10, slider or number)
- [ ] Add base detection input (required, 1-10, slider or number)
- [ ] Display calculated base RPN in real-time
- [ ] Add affected components multi-select (optional)
- [ ] Add notes textarea (optional)
- [ ] Show validation errors inline
- [ ] Add [Cancel] and [Save] buttons
- [ ] Handle optimistic update
- [ ] Show success toast on save
- [ ] Reset form after successful create

### State Override Editor
- [ ] Create `/packages/frontend/src/components/StateOverrideEditor.tsx`
- [ ] Show as modal or inline editor
- [ ] Display base S, O, D values for comparison
- [ ] Add state dropdown (select which state to override)
- [ ] Add severity input (1-10, slider or number)
- [ ] Add occurrence input (1-10, slider or number)
- [ ] Add detection input (1-10, slider or number)
- [ ] Display calculated override RPN in real-time
- [ ] Show RPN diff: base RPN → override RPN
- [ ] Add rationale textarea (optional, explain why different)
- [ ] Add [Cancel] and [Save Override] buttons
- [ ] Validate: cannot create duplicate override for same state
- [ ] Show success toast on save
- [ ] Update detail panel immediately

### Delete Confirmation
- [ ] Create delete confirmation modal
- [ ] Fetch usage stats when delete clicked
- [ ] Show warning if failure is used: "Used in 3 user stories. Cannot delete."
- [ ] Show [View Usage] button that navigates to affected stories
- [ ] Show [Cancel] and [Force Delete] buttons
- [ ] If not used, show simple "Are you sure?" confirmation
- [ ] Execute soft delete on confirm
- [ ] Show success toast
- [ ] Clear selection after delete

### Empty State
- [ ] Design empty state component
- [ ] Show helpful message: "No failure modes defined yet"
- [ ] Show examples by category:
  - ELECTRICAL: "Loss of 72V Power", "Sensor Drift"
  - MECHANICAL: "Bearing Wear", "Seal Failure"
  - SOFTWARE: "Algorithm Timeout", "Memory Overflow"
- [ ] Add [Add First Failure] CTA button
- [ ] Show brief FMEA methodology explanation

### Route Integration
- [ ] Add CauseEffectPage route to `/packages/frontend/src/App.tsx`
- [ ] Add route path: `/cause-effect`
- [ ] Add to tab navigation (3rd tab after System States)
- [ ] Add tab icon (⚠️ warning or ⚡ lightning)
- [ ] Test navigation from other tabs
- [ ] Test URL params for filtering (e.g., `?componentId=123`)

## Phase 3: Matrix View UI

### Matrix View Component
- [ ] Create `/packages/frontend/src/components/MatrixView.tsx`
- [ ] Set up responsive grid layout
- [ ] Header row: "Failure" column + one column per state
- [ ] Data rows: one row per failure
- [ ] First column: failure name, category, base RPN
- [ ] State columns: RPN cell (color-coded)
- [ ] Cells show RPN value
- [ ] Color code: Critical (red), High (orange), Medium (yellow), Low (green)
- [ ] Visual indicator if override exists (e.g., ⚙️ icon)
- [ ] Hover tooltip: show S, O, D values
- [ ] Click cell to open quick edit modal

### RPN Cell Component
- [ ] Create reusable RPNCell component
- [ ] Display RPN number
- [ ] Apply background color based on severity
- [ ] Show override indicator if applicable
- [ ] Tooltip on hover (S, O, D breakdown)
- [ ] Click handler to open editor
- [ ] Handle empty cell (no override, show base RPN)

### Quick Edit Modal
- [ ] Create modal that opens on cell click
- [ ] Display failure name and state name
- [ ] Show base S, O, D values
- [ ] If override exists: pre-populate S, O, D inputs
- [ ] If no override: show empty inputs (placeholder = base values)
- [ ] Add S, O, D inputs (1-10)
- [ ] Display calculated RPN in real-time
- [ ] Add rationale textarea
- [ ] Add [Remove Override] button (if override exists)
- [ ] Add [Cancel] and [Save] buttons
- [ ] Handle optimistic update
- [ ] Update cell immediately on save

### Matrix Features
- [ ] Add column sorting (sort failures by RPN in selected state)
- [ ] Add row totals (sum of all state RPNs)
- [ ] Add column totals (sum of all failure RPNs in that state)
- [ ] Add average RPN per state (shown in footer)
- [ ] Add highlight on hover (row and column)
- [ ] Add sticky header (stays visible when scrolling)
- [ ] Add horizontal scroll (if many states)
- [ ] Consider virtualization if > 50 failures

### Export Functionality
- [ ] Add [Export to CSV] button
- [ ] Generate CSV with headers: Failure, Base RPN, State1 RPN, State2 RPN, ...
- [ ] Download file: `fmea-matrix-{date}.csv`
- [ ] Add [Export to Excel] button (advanced)
- [ ] Use xlsx library to create Excel file
- [ ] Preserve cell colors in Excel
- [ ] Add formulas for totals/averages
- [ ] Download file: `fmea-matrix-{date}.xlsx`

### Matrix Filters
- [ ] Add "Show only overrides" toggle
- [ ] Add "Show only critical" toggle (RPN > 200)
- [ ] Add "Show only high" toggle (RPN 100-200)
- [ ] Add category filter (same as list view)
- [ ] Add component filter (same as list view)
- [ ] Sync filters between List and Matrix views

## Phase 4: Testing & Polish

### Component Testing
- [ ] Create `/packages/frontend/src/__tests__/CauseEffectPage.test.tsx`
- [ ] Test: Page renders with loading state
- [ ] Test: Page renders with empty state
- [ ] Test: Page renders with failures list
- [ ] Test: Toggle between List and Matrix views
- [ ] Test: Click failure selects and shows detail
- [ ] Test: Search filters failures correctly
- [ ] Test: Category filter works
- [ ] Test: Create `/packages/frontend/src/__tests__/FailureListView.test.tsx`
- [ ] Test: List renders with failures
- [ ] Test: Click failure shows detail panel
- [ ] Test: Add button opens form
- [ ] Create `/packages/frontend/src/__tests__/MatrixView.test.tsx`
- [ ] Test: Matrix renders grid correctly
- [ ] Test: Cells show correct RPN values
- [ ] Test: Color coding accurate
- [ ] Test: Click cell opens quick edit
- [ ] Create `/packages/frontend/src/__tests__/StateOverrideEditor.test.tsx`
- [ ] Test: Editor displays base values
- [ ] Test: Calculates RPN in real-time
- [ ] Test: Saves override correctly
- [ ] Test: Validation works (S/O/D range)
- [ ] Run tests: `npm test CauseEffectPage`

### Integration Testing
- [ ] Test full CRUD workflow: Create → View → Edit → Delete
- [ ] Test override workflow: Create failure → Add override → View in matrix → Edit override → Delete override
- [ ] Test component linking: Create failure → Link components → View from component detail
- [ ] Test search and filter combinations
- [ ] Test optimistic updates feel instant
- [ ] Test error handling (network errors, validation errors)
- [ ] Test delete protection (failure in use)

### E2E Testing
- [ ] Create `/packages/FMEASTUDIO/tests/e2e/causeEffect.spec.ts`
- [ ] Test: Navigate to Cause & Effect page
- [ ] Test: Add new failure "Loss of 72V Power"
- [ ] Test: Set base S=8, O=2, D=5 (RPN=80)
- [ ] Test: View failure details
- [ ] Test: Add state override for "GRINDING" state
- [ ] Test: Set override S=10, O=3, D=5 (RPN=150)
- [ ] Test: Switch to Matrix view
- [ ] Test: Verify base RPN and override RPN display correctly
- [ ] Test: Export to CSV downloads file
- [ ] Test: Delete failure successfully
- [ ] Run E2E: `npm run test:e2e`

### RPN Calculation Testing
- [ ] Test: Base RPN calculation (S × O × D)
- [ ] Test: Override RPN calculation
- [ ] Test: Fallback to base when no override
- [ ] Test: Max RPN across states
- [ ] Test: RPN severity classification:
  - Critical: RPN > 200
  - High: RPN 100-200
  - Medium: RPN 40-99
  - Low: RPN < 40
- [ ] Test: Edge cases (S=1, O=1, D=1 → RPN=1)
- [ ] Test: Max case (S=10, O=10, D=10 → RPN=1000)

### Validation Edge Cases
- [ ] Test: Name too short (<5 chars)
- [ ] Test: Name very long (200 chars)
- [ ] Test: Description too short (<10 chars)
- [ ] Test: S/O/D out of range (0, 11, -1)
- [ ] Test: S/O/D non-integer (5.5, "abc")
- [ ] Test: Duplicate failure name (allow with warning)
- [ ] Test: Duplicate override for same state (block)
- [ ] Test: All validation error messages display correctly

### UI/UX Testing
- [ ] Test with 1 failure (minimal)
- [ ] Test with 10 failures (typical)
- [ ] Test with 50+ failures (high volume)
- [ ] Test with 1 state (minimal)
- [ ] Test with 10 states (typical)
- [ ] Test Matrix with 50 failures × 10 states (500 cells)
- [ ] Test long failure names (truncation/wrapping)
- [ ] Test long descriptions (scrolling)
- [ ] Test responsive design (desktop, tablet)
- [ ] Test horizontal scroll in matrix (many states)

### Accessibility Audit
- [ ] Keyboard navigation works (Tab, Enter, Esc)
- [ ] Focus indicators visible
- [ ] Screen reader announces failure selection
- [ ] Form labels properly associated
- [ ] Error messages announced
- [ ] Color not sole indicator (use text + color)
- [ ] ARIA attributes where needed
- [ ] Matrix cells keyboard navigable

### Performance Testing
- [ ] Measure page load time (< 200ms target)
- [ ] Measure CRUD operation time (< 300ms target)
- [ ] Measure matrix render time (< 500ms target)
- [ ] Test with 100 failures (edge case)
- [ ] Test with 20 states (edge case)
- [ ] Check for memory leaks (React DevTools Profiler)
- [ ] Verify optimistic updates feel instant
- [ ] Test export performance (should complete in < 2s)

### Cross-Browser Testing
- [ ] Chrome (latest)
- [ ] Firefox (latest)
- [ ] Safari (latest)
- [ ] Edge (latest)
- [ ] Test matrix layout across browsers
- [ ] Test export downloads work

## Documentation

- [ ] Add JSDoc comments to service methods
- [ ] Add PropTypes or TypeScript interfaces to components
- [ ] Add inline code comments for RPN calculation logic
- [ ] Update API documentation (Swagger/OpenAPI)
- [ ] Create user guide: "How to Define Failure Modes"
- [ ] Document IEC 60812 categories with examples
- [ ] Explain state override concept with examples
- [ ] Add FAQ: "When should I override S/O/D for a state?"

## Code Review & Quality

- [ ] Self code review (check for TODOs, console.logs)
- [ ] TypeScript type checking passes: `npm run typecheck`
- [ ] Linting passes: `npm run lint`
- [ ] Formatting applied: `npm run format`
- [ ] No console errors/warnings in browser
- [ ] No network errors in DevTools
- [ ] Check bundle size impact (< 100KB added)
- [ ] Verify all tests pass: `npm test`

## Next Steps

1. **Immediate:** Start Phase 1 - Create Prisma schema and migration
2. **Then:** Build backend API service and routes
3. **Then:** Build list view UI
4. **Then:** Build matrix view UI
5. **Finally:** Write tests and polish

## Completed Tasks Summary

[Tasks will be checked off as completed during implementation]

## Blockers

- **Hard Blocker:** Must complete System States (Phase 2) first
- **Hard Blocker:** Component Hierarchy must exist (already done)

## Notes & Discoveries

- Consider adding "Recommended Actions" field to failure mode (future enhancement)
- Matrix view could have "freeze column" feature (advanced)
- Could add RPN trend tracking over time (Phase 13S)
- Consider bulk import from CSV for migrating existing FMEA data
- Template library for common failures by industry (future)

---
**Last Updated:** 2025-11-06 17:00
**Progress:** 0/150 tasks completed (0%)
**Estimated Completion:** 15-18 hours (Week 2)
