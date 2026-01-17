# System States Management - Tasks

## Phase 1: Database Schema & Backend API

### Database Setup
- [ ] Add SystemState model to `/packages/backend/prisma/schema.prisma`
- [ ] Add indexes for sortOrder and deletedAt
- [ ] Add relationships (OperationalStep, StateRiskOverride, OffRamp) as comments for future
- [ ] Create migration: `npx prisma migrate dev --name add-system-state-table`
- [ ] Verify migration applied successfully
- [ ] Generate Prisma Client: `npx prisma generate`

### Backend Service Layer
- [ ] Create `/packages/backend/src/services/systemStates.service.ts`
- [ ] Implement `getAllStates(includeDeleted?: boolean)` method
- [ ] Implement `getStateById(id: string)` method
- [ ] Implement `createState(data: CreateStateInput)` method
- [ ] Implement `updateState(id: string, data: UpdateStateInput)` method
- [ ] Implement `deleteState(id: string, force?: boolean)` method (soft delete)
- [ ] Implement `getStateUsage(id: string)` method (check references)
- [ ] Add unique name validation (case-insensitive)
- [ ] Add soft delete query filter helper

### Backend Routes
- [ ] Create `/packages/backend/src/routes/systemStates.routes.ts`
- [ ] Implement GET `/api/system-states` route
- [ ] Implement GET `/api/system-states/:id` route
- [ ] Implement POST `/api/system-states` route
- [ ] Implement PUT `/api/system-states/:id` route
- [ ] Implement DELETE `/api/system-states/:id` route
- [ ] Implement GET `/api/system-states/:id/usage` route
- [ ] Register routes in `/packages/backend/src/index.ts`

### Validation
- [ ] Add SystemState validation schemas to `/packages/backend/src/middleware/validation.ts`
- [ ] Create `createStateSchema` (name, description, optional fields)
- [ ] Create `updateStateSchema` (all fields optional)
- [ ] Apply validation middleware to routes
- [ ] Test validation edge cases (long names, special chars, duplicates)

### Backend Testing
- [ ] Create `/packages/backend/src/__tests__/systemStates.test.ts`
- [ ] Write test: GET all states (empty, with data)
- [ ] Write test: GET single state (found, not found)
- [ ] Write test: POST create state (success, validation errors, duplicate name)
- [ ] Write test: PUT update state (success, not found, validation errors)
- [ ] Write test: DELETE soft delete (success, not found, in use)
- [ ] Write test: GET usage (state used, state not used)
- [ ] Run tests: `npm test systemStates.test.ts`
- [ ] Verify 90%+ coverage

## Phase 2: Frontend Components & UI

### Shared Types
- [ ] Create `/packages/shared/src/types/systemState.ts`
- [ ] Define `SystemState` interface
- [ ] Define `CreateStateInput` type
- [ ] Define `UpdateStateInput` type
- [ ] Define `StateUsage` type
- [ ] Export all types

### React Query Hooks
- [ ] Create `/packages/frontend/src/hooks/useSystemStates.ts`
- [ ] Implement `useStates()` hook (GET all)
- [ ] Implement `useState(id)` hook (GET single)
- [ ] Implement `useCreateState()` mutation
- [ ] Implement `useUpdateState()` mutation
- [ ] Implement `useDeleteState()` mutation
- [ ] Implement `useStateUsage(id)` hook
- [ ] Add optimistic updates for create/update/delete
- [ ] Add error handling with toast notifications

### Page Component
- [ ] Create `/packages/frontend/src/pages/SystemStatesPage.tsx`
- [ ] Create `/packages/frontend/src/pages/SystemStatesPage.css`
- [ ] Set up split-view layout (flex container)
- [ ] Add page header with title and description
- [ ] Add filter controls (if needed later)
- [ ] Add export button (placeholder for Phase 5)
- [ ] Handle loading state (skeleton)
- [ ] Handle error state (error message)
- [ ] Handle empty state (guidance with examples)

### List View Component
- [ ] Create `/packages/frontend/src/components/SystemStatesList.tsx`
- [ ] Display states in sortable list
- [ ] Show state name, color emoji, usage count
- [ ] Highlight selected state
- [ ] Implement click to select/view
- [ ] Add [+ Add State] button at top
- [ ] Add search/filter input (optional for MVP)
- [ ] Handle empty list with guidance
- [ ] Show loading skeleton

### Detail Panel Component
- [ ] Create `/packages/frontend/src/components/SystemStateDetail.tsx`
- [ ] Display state info (name, description, metadata)
- [ ] Show color emoji prominently
- [ ] Show optional metadata fields (power, motion, tool)
- [ ] Show usage statistics (stories, overrides, off-ramps)
- [ ] Add [Edit] button
- [ ] Add [Delete] button with confirmation
- [ ] Handle "no state selected" placeholder
- [ ] Switch to edit mode when [Edit] clicked

### Add/Edit Form Component
- [ ] Create `/packages/frontend/src/components/AddStateForm.tsx`
- [ ] Use React Hook Form + Yup validation
- [ ] Add name input (required, 1-50 chars, unique)
- [ ] Add description textarea (required, 10-500 chars)
- [ ] Add color picker dropdown (emoji selector: 🟢🟡🔴🔵⚪⚫)
- [ ] Add sortOrder number input (optional, auto if blank)
- [ ] Add powerLevel dropdown (optional: OFF/LOW/MEDIUM/HIGH)
- [ ] Add motionLevel dropdown (optional: STATIONARY/SLOW/FAST)
- [ ] Add toolEngaged checkbox (optional)
- [ ] Add notes textarea (optional)
- [ ] Show validation errors inline
- [ ] Add [Cancel] and [Save] buttons
- [ ] Handle optimistic update
- [ ] Show success toast on save
- [ ] Reset form after successful create

### Delete Confirmation
- [ ] Create delete confirmation modal
- [ ] Fetch usage stats when delete clicked
- [ ] Show warning if state is used: "Cannot delete. Used in 2 stories and 5 overrides."
- [ ] Show [View Usage] button that navigates to affected items
- [ ] Show [Cancel] and [Delete Anyway] buttons
- [ ] If not used, show simple "Are you sure?" confirmation
- [ ] Execute soft delete on confirm
- [ ] Show success toast
- [ ] Clear selection after delete

### Empty State
- [ ] Design empty state component
- [ ] Show helpful message: "No system states defined yet"
- [ ] Show examples: IDLE, DEPLOYMENT, GRINDING, RETRACTION
- [ ] Show brief description of each example
- [ ] Add [Add First State] CTA button

### Route Integration
- [ ] Add SystemStatesPage route to `/packages/frontend/src/App.tsx`
- [ ] Add route path: `/system-states`
- [ ] Add to tab navigation (2nd tab after Component Hierarchy)
- [ ] Add tab icon (state machine icon or ⚙️ gear)
- [ ] Test navigation from other tabs

## Phase 3: Testing & Polish

### Component Testing
- [ ] Create `/packages/frontend/src/__tests__/SystemStatesPage.test.tsx`
- [ ] Test: Page renders with loading state
- [ ] Test: Page renders with empty state
- [ ] Test: Page renders with states list
- [ ] Test: Click state selects and shows detail
- [ ] Test: Click Add State shows form
- [ ] Test: Form validation works
- [ ] Test: Create state success flow
- [ ] Test: Edit state success flow
- [ ] Test: Delete state with usage warning
- [ ] Test: Delete state success
- [ ] Run tests: `npm test SystemStatesPage`

### Integration Testing
- [ ] Test full CRUD workflow: Create → View → Edit → Delete
- [ ] Test sorting (drag-drop or manual sortOrder)
- [ ] Test search/filter (if implemented)
- [ ] Test optimistic updates feel instant
- [ ] Test error handling (network errors, validation errors)
- [ ] Test delete protection (state in use)

### E2E Testing
- [ ] Create `/packages/FMEASTUDIO/tests/e2e/systemStates.spec.ts`
- [ ] Test: Navigate to System States page
- [ ] Test: Add new state "GRINDING"
- [ ] Test: View state details
- [ ] Test: Edit state description
- [ ] Test: Try to delete (show in-use warning)
- [ ] Test: Create another state "IDLE"
- [ ] Test: Delete unused state successfully
- [ ] Run E2E: `npm run test:e2e`

### Validation Edge Cases
- [ ] Test name with spaces: "Emergency Stop"
- [ ] Test name with underscores: "High_Speed_Operation"
- [ ] Test name with hyphens: "Pre-Deployment"
- [ ] Test very long name (49 chars)
- [ ] Test duplicate name (case variations)
- [ ] Test description too short (<10 chars)
- [ ] Test description very long (500 chars)
- [ ] Test all validation error messages display correctly

### UI/UX Testing
- [ ] Test with 1 state (minimal)
- [ ] Test with 5 states (typical)
- [ ] Test with 20+ states (high volume)
- [ ] Test long state names (truncation/wrapping)
- [ ] Test long descriptions (scrolling)
- [ ] Test color emojis render correctly
- [ ] Test responsive design (desktop, tablet)

### Accessibility Audit
- [ ] Keyboard navigation works (Tab, Enter, Esc)
- [ ] Focus indicators visible
- [ ] Screen reader announces state selection
- [ ] Form labels properly associated
- [ ] Error messages announced
- [ ] Color not sole indicator (emojis + text)
- [ ] ARIA attributes where needed

### Performance Testing
- [ ] Measure page load time (< 100ms target)
- [ ] Measure CRUD operation time (< 200ms target)
- [ ] Test with 50 states (edge case)
- [ ] Check for memory leaks (React DevTools Profiler)
- [ ] Verify optimistic updates feel instant

### Cross-Browser Testing
- [ ] Chrome (latest)
- [ ] Firefox (latest)
- [ ] Safari (latest)
- [ ] Edge (latest)
- [ ] Test emoji rendering across browsers

## Documentation

- [ ] Add JSDoc comments to service methods
- [ ] Add PropTypes or TypeScript interfaces to components
- [ ] Add inline code comments for complex logic
- [ ] Update API documentation (Swagger/OpenAPI)
- [ ] Create user guide: "How to Define System States"
- [ ] Add examples to empty state guidance

## Code Review & Quality

- [ ] Self code review (check for TODOs, console.logs)
- [ ] TypeScript type checking passes: `npm run typecheck`
- [ ] Linting passes: `npm run lint`
- [ ] Formatting applied: `npm run format`
- [ ] No console errors/warnings in browser
- [ ] No network errors in DevTools
- [ ] Check bundle size impact (< 50KB added)

## Next Steps

1. **Immediate:** Start Phase 1 - Create Prisma schema and migration
2. **Then:** Build backend API service and routes
3. **Then:** Build frontend components and page
4. **Then:** Write tests and polish

## Completed Tasks Summary

[Tasks will be checked off as completed during implementation]

## Blockers

None currently

## Notes & Discoveries

- Consider adding state templates in future (common patterns like IDLE, ACTIVE, EMERGENCY)
- Color picker could be enhanced with custom hex colors (defer to Phase 2 enhancement)
- Sort order drag-and-drop would improve UX (defer if time-constrained)
- State machine diagram in visualizations will reference these states

---
**Last Updated:** 2025-11-06 15:30
**Progress:** 0/101 tasks completed (0%)
**Estimated Completion:** 13 hours (Week 1)
