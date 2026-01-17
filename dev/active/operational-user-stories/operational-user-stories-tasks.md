# Operational User Stories - Tasks

## Phase 1: Database Schema & Backend API

### Database Setup
- [ ] Add UserStory model to `/packages/backend/prisma/schema.prisma`
- [ ] Add OperationalStep model to schema
- [ ] Add OffRamp model to schema
- [ ] Add MitigationLayer model to schema
- [ ] Add MitigationType enum (PREVENTIVE, DETECTIVE, CORRECTIVE)
- [ ] Add indexes and unique constraints
- [ ] Add cascade delete rules
- [ ] Create migration: `npx prisma migrate dev --name add-user-story-tables`
- [ ] Verify migration applied successfully
- [ ] Generate Prisma Client: `npx prisma generate`

### Backend Service Layer
- [ ] Create `/packages/backend/src/services/userStories.service.ts`
- [ ] Implement `getAllStories(filters?)` method
- [ ] Implement `getStoryById(id)` method with all relationships
- [ ] Implement `createStory(data)` method
- [ ] Implement `updateStory(id, data)` method
- [ ] Implement `deleteStory(id)` method (soft delete)
- [ ] Implement `createStep(storyId, data)` method
- [ ] Implement `updateStep(stepId, data)` method
- [ ] Implement `deleteStep(stepId)` method
- [ ] Implement `reorderSteps(storyId, sequenceMap)` method
- [ ] Implement `createOffRamp(stepId, data)` method
- [ ] Implement `deleteOffRamp(offRampId)` method
- [ ] Implement `createMitigation(offRampId, data)` method
- [ ] Implement `deleteMitigation(mitigationId)` method

### Backend Routes
- [ ] Create `/packages/backend/src/routes/userStories.routes.ts`
- [ ] Implement GET `/api/user-stories` route
- [ ] Implement GET `/api/user-stories/:id` route
- [ ] Implement POST `/api/user-stories` route
- [ ] Implement PUT `/api/user-stories/:id` route
- [ ] Implement DELETE `/api/user-stories/:id` route
- [ ] Implement POST `/api/user-stories/:id/steps` route
- [ ] Implement PUT `/api/steps/:id` route
- [ ] Implement DELETE `/api/steps/:id` route
- [ ] Implement POST `/api/steps/:id/reorder` route
- [ ] Implement POST `/api/steps/:id/off-ramps` route
- [ ] Implement DELETE `/api/off-ramps/:id` route
- [ ] Implement POST `/api/off-ramps/:id/mitigations` route
- [ ] Implement DELETE `/api/mitigations/:id` route
- [ ] Register routes in `/packages/backend/src/index.ts`

### Validation
- [ ] Add validation schemas to `/packages/backend/src/middleware/validation.ts`
- [ ] Create `createStorySchema`
- [ ] Create `updateStorySchema`
- [ ] Create `createStepSchema`
- [ ] Create `createOffRampSchema`
- [ ] Create `createMitigationSchema`
- [ ] Apply validation middleware to routes

### Backend Testing
- [ ] Create `/packages/backend/src/__tests__/userStories.test.ts`
- [ ] Test: GET all stories
- [ ] Test: GET single story with relationships
- [ ] Test: POST create story
- [ ] Test: PUT update story
- [ ] Test: DELETE soft delete story
- [ ] Test: POST create step
- [ ] Test: DELETE step (cascade to off-ramps)
- [ ] Test: POST create off-ramp
- [ ] Test: POST create mitigation
- [ ] Test: Step reordering logic
- [ ] Run tests: `npm test userStories.test.ts`
- [ ] Verify 85%+ coverage

## Phase 2: Story Builder UI

### Shared Types
- [ ] Create `/packages/shared/src/types/userStory.ts`
- [ ] Define `UserStory` interface
- [ ] Define `CreateStoryInput` type
- [ ] Create `/packages/shared/src/types/operationalStep.ts`
- [ ] Define `OperationalStep` interface
- [ ] Define `CreateStepInput` type
- [ ] Create `/packages/shared/src/types/offRamp.ts`
- [ ] Define `OffRamp` interface
- [ ] Define `MitigationLayer` interface
- [ ] Define `MitigationType` enum
- [ ] Export all types

### React Query Hooks
- [ ] Create `/packages/frontend/src/hooks/useUserStories.ts`
- [ ] Implement `useStories(filters?)` hook
- [ ] Implement `useStory(id)` hook
- [ ] Implement `useCreateStory()` mutation
- [ ] Implement `useUpdateStory()` mutation
- [ ] Implement `useDeleteStory()` mutation
- [ ] Implement `useCreateStep()` mutation
- [ ] Implement `useDeleteStep()` mutation
- [ ] Implement `useReorderSteps()` mutation
- [ ] Implement `useCreateOffRamp()` mutation
- [ ] Implement `useDeleteOffRamp()` mutation
- [ ] Implement `useCreateMitigation()` mutation
- [ ] Implement `useDeleteMitigation()` mutation
- [ ] Add optimistic updates
- [ ] Add error handling with toast notifications

### Page Component
- [ ] Create `/packages/frontend/src/pages/UserStoriesPage.tsx`
- [ ] Create `/packages/frontend/src/pages/UserStoriesPage.css`
- [ ] Set up split-view layout (list + builder/flow)
- [ ] Add page header with title
- [ ] Add view toggle (Builder ↔ Flow)
- [ ] Add search/filter controls
- [ ] Handle loading state
- [ ] Handle error state
- [ ] Handle empty state

### Story List View
- [ ] Create `/packages/frontend/src/components/StoryListView.tsx`
- [ ] Display stories in list
- [ ] Show title, steps count, off-ramps count
- [ ] Show states used
- [ ] Highlight selected story
- [ ] Implement click to select/view
- [ ] Add [+ Add Story] button
- [ ] Handle empty list with guidance
- [ ] Show loading skeleton

### Story Builder Component
- [ ] Create `/packages/frontend/src/components/StoryBuilder.tsx`
- [ ] Display story info section (title, description, objective)
- [ ] Add [Edit Info] button
- [ ] Show steps section with list of steps
- [ ] Add [+ Add Step] button
- [ ] Implement drag-and-drop step reordering
- [ ] Add [Save] and [Cancel] buttons
- [ ] Handle dirty state (unsaved changes warning)

### Step Editor Component
- [ ] Create `/packages/frontend/src/components/StepEditor.tsx`
- [ ] Add description textarea
- [ ] Add state dropdown selector
- [ ] Add sequence number input (or auto-assign)
- [ ] Add duration input (optional)
- [ ] Add notes textarea (optional)
- [ ] Show validation errors inline
- [ ] Add [Save Step] button
- [ ] Handle create vs edit mode

### Step List with Drag-and-Drop
- [ ] Install react-beautiful-dnd or @dnd-kit/core
- [ ] Wrap step list with DragDropContext
- [ ] Make step items draggable
- [ ] Implement onDragEnd handler
- [ ] Update sequence numbers on reorder
- [ ] Call reorderSteps API
- [ ] Show drag handles on hover
- [ ] Visual feedback during drag

### Off-Ramp Editor Component
- [ ] Create `/packages/frontend/src/components/OffRampEditor.tsx`
- [ ] Show as modal or inline editor
- [ ] Add failure dropdown (multi-select)
- [ ] Add likelihood slider (1-10)
- [ ] Add impact textarea (optional)
- [ ] Display selected failures as chips
- [ ] Add [Remove] button per failure
- [ ] Add [Add Off-Ramp] button
- [ ] Show off-ramps list for selected step

### Mitigation Layer Editor
- [ ] Create `/packages/frontend/src/components/MitigationLayerEditor.tsx`
- [ ] Add type dropdown (Preventive/Detective/Corrective)
- [ ] Add description textarea
- [ ] Add effectiveness slider (1-10)
- [ ] Add implemented checkbox
- [ ] Display mitigations list per off-ramp
- [ ] Add [Add Mitigation] button
- [ ] Show mitigation type icons
- [ ] Add [Remove] button per mitigation

### Add/Edit Story Form
- [ ] Create add/edit story form
- [ ] Use React Hook Form + Yup validation
- [ ] Add title input (required, 5-200 chars)
- [ ] Add description textarea (required, 10-1000 chars)
- [ ] Add objective textarea (optional, max 500 chars)
- [ ] Show validation errors inline
- [ ] Add [Cancel] and [Save] buttons
- [ ] Handle optimistic update
- [ ] Show success toast

### Delete Confirmation
- [ ] Create delete confirmation modal
- [ ] Show warning: "Delete story and all steps/off-ramps?"
- [ ] Show count of affected data
- [ ] Add [Cancel] and [Delete] buttons
- [ ] Execute cascade delete on confirm
- [ ] Show success toast
- [ ] Clear selection after delete

### Empty States
- [ ] Empty story list: "No stories yet"
- [ ] Show examples: "Weld Grinding Operation", "Emergency Shutdown"
- [ ] Add [Create First Story] button
- [ ] Empty steps: "No steps yet, add first step"
- [ ] Empty off-ramps: "No failure points identified"

### Route Integration
- [ ] Add UserStoriesPage route to `/packages/frontend/src/App.tsx`
- [ ] Add route path: `/user-stories`
- [ ] Add to tab navigation (4th tab)
- [ ] Add tab icon (📖 or 🗂️)
- [ ] Test navigation from other tabs

## Phase 3: Story Flow Visualization

### Flow View Component
- [ ] Create `/packages/frontend/src/components/StoryFlowView.tsx`
- [ ] Set up flow diagram layout
- [ ] Option 1: Use react-flow library
- [ ] Option 2: Custom D3.js visualization
- [ ] Option 3: Simple HTML/CSS flow (MVP)
- [ ] Display states as swim lanes (horizontal rows)
- [ ] Display steps as boxes within lanes
- [ ] Show step sequence numbers
- [ ] Connect steps with arrows (flow direction)

### Flow Elements
- [ ] Step nodes: Show description, state, off-ramp count
- [ ] Off-ramp paths: Branching lines to failure icons
- [ ] Mitigation shields: Protective layer icons
- [ ] State transitions: Visual connections between states
- [ ] Add hover tooltips (show full details)
- [ ] Clickable nodes (click to edit step/off-ramp)

### Flow Interactions
- [ ] Zoom controls (zoom in/out)
- [ ] Pan controls (drag to move viewport)
- [ ] Auto-layout (arrange nodes automatically)
- [ ] Collapsible off-ramps (hide/show)
- [ ] Highlight path on hover
- [ ] Filter by state (show only selected state)

### Export Flow Diagram
- [ ] Add [Export as SVG] button
- [ ] Generate SVG from flow visualization
- [ ] Download file: `story-flow-{title}.svg`
- [ ] Add [Export as PNG] button (advanced)
- [ ] Convert SVG to PNG using canvas
- [ ] Download file: `story-flow-{title}.png`

### Flow Styling
- [ ] Apply state colors to swim lanes
- [ ] Color-code off-ramps by failure severity
- [ ] Use icons for mitigation types
- [ ] Responsive layout (handle long descriptions)
- [ ] Professional appearance (suitable for presentations)

## Phase 4: Testing & Polish

### Component Testing
- [ ] Create `/packages/frontend/src/__tests__/UserStoriesPage.test.tsx`
- [ ] Test: Page renders with loading state
- [ ] Test: Page renders with stories list
- [ ] Test: Toggle between Builder and Flow views
- [ ] Test: Click story shows builder
- [ ] Create `/packages/frontend/src/__tests__/StoryBuilder.test.tsx`
- [ ] Test: Builder displays story info
- [ ] Test: Add step works
- [ ] Test: Drag-and-drop reordering works
- [ ] Create `/packages/frontend/src/__tests__/StepEditor.test.tsx`
- [ ] Test: Editor validates inputs
- [ ] Test: Create step success
- [ ] Create `/packages/frontend/src/__tests__/OffRampEditor.test.tsx`
- [ ] Test: Link failure to step
- [ ] Test: Add mitigation layer
- [ ] Create `/packages/frontend/src/__tests__/StoryFlowView.test.tsx`
- [ ] Test: Flow renders correctly
- [ ] Test: Export SVG downloads
- [ ] Run tests: `npm test UserStoriesPage`

### Integration Testing
- [ ] Test full workflow: Create story → Add steps → Link failures → Visualize
- [ ] Test step reordering updates sequence correctly
- [ ] Test cascade delete (story → steps → off-ramps → mitigations)
- [ ] Test optimistic updates feel instant
- [ ] Test error handling
- [ ] Test dirty state (unsaved changes warning)

### E2E Testing
- [ ] Create `/packages/FMEASTUDIO/tests/e2e/userStories.spec.ts`
- [ ] Test: Navigate to User Stories page
- [ ] Test: Create new story "Weld Grinding Operation"
- [ ] Test: Add step 1 "Initialize" in IDLE state
- [ ] Test: Add step 2 "Deploy" in DEPLOYMENT state
- [ ] Test: Add step 3 "Grind" in GRINDING state
- [ ] Test: Add off-ramp "Loss of 72V Power" to step 3
- [ ] Test: Add mitigation "Redundant power supply"
- [ ] Test: Reorder steps (drag-and-drop)
- [ ] Test: Switch to Flow view
- [ ] Test: Verify flow diagram displays
- [ ] Test: Export flow as SVG
- [ ] Test: Delete story
- [ ] Run E2E: `npm run test:e2e`

### Validation Tests
- [ ] Test: Title too short (<5 chars)
- [ ] Test: Description too short (<10 chars)
- [ ] Test: Duplicate sequence numbers (should block)
- [ ] Test: Likelihood out of range (0, 11)
- [ ] Test: Effectiveness out of range
- [ ] Test: All validation error messages display

### UI/UX Testing
- [ ] Test with 1 story (minimal)
- [ ] Test with 10 stories (typical)
- [ ] Test with 30 steps in one story (complex)
- [ ] Test with 50 off-ramps in one story (edge case)
- [ ] Test long story titles (truncation)
- [ ] Test long step descriptions (wrapping)
- [ ] Test responsive design
- [ ] Test flow diagram with complex story

### Accessibility Audit
- [ ] Keyboard navigation works
- [ ] Focus indicators visible
- [ ] Screen reader announces story selection
- [ ] Drag-and-drop keyboard accessible
- [ ] Form labels properly associated
- [ ] Error messages announced
- [ ] ARIA attributes where needed

### Performance Testing
- [ ] Measure page load time (< 200ms)
- [ ] Measure story load time (< 500ms)
- [ ] Measure step reorder time (< 100ms, optimistic)
- [ ] Measure flow render time (< 1s)
- [ ] Test with 50 stories (edge case)
- [ ] Test with 30 steps story (complex)
- [ ] Check for memory leaks
- [ ] Verify drag-and-drop feels smooth

### Cross-Browser Testing
- [ ] Chrome (latest)
- [ ] Firefox (latest)
- [ ] Safari (latest)
- [ ] Edge (latest)
- [ ] Test drag-and-drop across browsers
- [ ] Test flow visualization rendering

## Documentation

- [ ] Add JSDoc to service methods
- [ ] Add PropTypes/interfaces to components
- [ ] Document off-ramp concept
- [ ] Document mitigation types
- [ ] Update API documentation
- [ ] Create user guide: "How to Create Operational Stories"
- [ ] Add examples by industry (robotics, automotive, medical)

## Code Review & Quality

- [ ] TypeScript type checking passes: `npm run typecheck`
- [ ] Linting passes: `npm run lint`
- [ ] Formatting applied: `npm run format`
- [ ] No console errors in browser
- [ ] No unused imports or variables
- [ ] Check bundle size impact
- [ ] Verify all tests pass: `npm test`

## Next Steps

1. **Immediate:** Start Phase 1 - Create Prisma schema and migration
2. **Then:** Build backend API
3. **Then:** Build story builder UI
4. **Then:** Build flow visualization
5. **Finally:** Write tests and polish

## Completed Tasks Summary

[Tasks will be checked off as completed during implementation]

## Blockers

- **Hard Blocker:** Must complete System States (Phase 2) first
- **Hard Blocker:** Must complete State-Based Risk (Phase 3) first

## Notes & Discoveries

- Drag-and-drop library choice impacts complexity (react-beautiful-dnd vs dnd-kit)
- Flow visualization could be simplified for MVP (HTML/CSS instead of D3)
- Consider step templates for common sequences (future enhancement)
- Mitigation effectiveness could auto-adjust off-ramp likelihood (future)
- Export to PDF for presentations (future enhancement)

---
**Last Updated:** 2025-11-06 17:15
**Progress:** 0/130 tasks completed (0%)
**Estimated Completion:** 12-16 hours (Week 3)
