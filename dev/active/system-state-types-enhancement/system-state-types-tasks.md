# System State Types Enhancement - Task Checklist

## Phase 1: Database Schema & Migration

### Task 1.1: Update Prisma Schema
- [ ] Open `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/prisma/schema.prisma`
- [ ] Add `StateType` enum with 8 values (STARTING, IDLE, OPERATIONAL, TRANSITION, MAINTENANCE, FAULT, SAFETY, END)
- [ ] Add `Criticality` enum with 4 values (LOW, MEDIUM, HIGH, CRITICAL)
- [ ] Add `PermissionLevel` enum with 5 values (AUTOMATIC, OPERATOR, SUPERVISOR, MAINTENANCE, ENGINEERING)
- [ ] In `SystemState` model, remove `colorCode String?` field
- [ ] In `SystemState` model, add `stateType StateType @default(OPERATIONAL)`
- [ ] In `SystemState` model, add `criticality Criticality @default(MEDIUM)`
- [ ] In `SystemState` model, add `requiresManualReset Boolean @default(false)`
- [ ] In `SystemState` model, add `expectedDuration String?`
- [ ] Verify `powerLevel`, `motionLevel`, `toolEngaged`, `parentId` fields remain unchanged

### Task 1.2: Create and Apply Migration
- [ ] Run `cd /home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend`
- [ ] Run `npx prisma migrate dev --name add-state-types`
- [ ] Verify migration completes without errors
- [ ] Check that existing states have default values (stateType=OPERATIONAL, criticality=MEDIUM)
- [ ] Run `npx prisma generate` to regenerate TypeScript types
- [ ] Verify Prisma Client includes new enums

**Success Criteria:**
- Migration runs cleanly
- Database has new columns
- Existing data preserved with sensible defaults
- TypeScript types updated

---

## Phase 2: Shared Types & Backend Services

### Task 2.1: Update Shared TypeScript Types
- [ ] Open `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/shared/src/types/system-states.types.ts`
- [ ] Add `StateType` enum export (8 values)
- [ ] Add `Criticality` enum export (4 values)
- [ ] Add `PermissionLevel` enum export (5 values) - for future use
- [ ] Remove `colorCode` field from `SystemStateResponse` interface
- [ ] Add `stateType: StateType` to `SystemStateResponse`
- [ ] Add `criticality: Criticality` to `SystemStateResponse`
- [ ] Add `requiresManualReset: boolean` to `SystemStateResponse`
- [ ] Add `expectedDuration: string | null` to `SystemStateResponse`
- [ ] Remove `colorCode` from `CreateSystemStateRequest`
- [ ] Add optional fields to `CreateSystemStateRequest`: `stateType?`, `criticality?`, `requiresManualReset?`, `expectedDuration?`
- [ ] Remove `colorCode` from `UpdateSystemStateRequest`
- [ ] Add optional fields to `UpdateSystemStateRequest`

### Task 2.2: Build Shared Package
- [ ] Run `cd /home/nicktrevean/PROJECTS/FMEASTUDIO/packages/shared`
- [ ] Run `pnpm build`
- [ ] Verify build succeeds without TypeScript errors
- [ ] Verify enums are exported correctly

### Task 2.3: Create State Type Color Utility
- [ ] Create file `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/utils/stateTypeColors.ts`
- [ ] Export `STATE_TYPE_COLORS` constant mapping StateType to hex colors:
  ```typescript
  export const STATE_TYPE_COLORS = {
    STARTING: '#dcfce7',     // Light green
    IDLE: '#f3f4f6',         // Light gray
    OPERATIONAL: '#dbeafe',  // Light blue
    TRANSITION: '#fef3c7',   // Light yellow
    MAINTENANCE: '#fed7aa',  // Light orange
    FAULT: '#fee2e2',        // Light red
    SAFETY: '#f3e8ff',       // Light purple
    END: '#e5e7eb',          // Medium gray
  }
  ```
- [ ] Export helper function `getStateTypeColor(stateType: StateType): string`

### Task 2.4: Create Criticality Helper
- [ ] Create file `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/utils/criticalityHelpers.ts`
- [ ] Export function `getDefaultCriticality(stateType: StateType): Criticality`
- [ ] Logic: SAFETY → CRITICAL, FAULT → HIGH, OPERATIONAL/MAINTENANCE/TRANSITION → MEDIUM, others → LOW

### Task 2.5: Update Backend Service
- [ ] Open `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/services/SystemStatesService.ts`
- [ ] In `toResponse()` method, remove `colorCode` mapping
- [ ] In `toResponse()` method, add mappings for: `stateType`, `criticality`, `requiresManualReset`, `expectedDuration`
- [ ] In `create()` method, if `criticality` not provided, auto-suggest using `getDefaultCriticality()`
- [ ] In `update()` method, allow updating new fields
- [ ] Remove validation for `colorCode`
- [ ] Add validation: `stateType` must be valid enum value
- [ ] Add validation: `criticality` must be valid enum value
- [ ] Add validation: `expectedDuration` is optional string

### Task 2.6: Test Backend API
- [ ] Start backend: `cd /home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend && pnpm dev`
- [ ] Test GET `/api/system-states` - verify response includes new fields
- [ ] Test POST `/api/system-states` with new fields - verify creation works
- [ ] Test POST without `criticality` - verify auto-suggestion works
- [ ] Test PUT `/api/system-states/:id` - verify updates work

**Success Criteria:**
- Shared package builds successfully
- Backend service returns new fields in responses
- Create/update operations handle new fields correctly
- Auto-suggestion for criticality works

---

## Phase 3: Frontend UI Components

### Task 3.1: Update System State Form
- [ ] Open `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/system-states/SystemStateForm.tsx`
- [ ] Remove colorCode input field (lines ~136-165)
- [ ] Import `StateType`, `Criticality` from `@fmeastudio/shared`
- [ ] Add State Type dropdown field after description:
  - Label: "State Type"
  - Options: STARTING, IDLE, OPERATIONAL, TRANSITION, MAINTENANCE, FAULT, SAFETY, END
  - Default: OPERATIONAL
  - Required field
- [ ] Add Criticality dropdown field:
  - Label: "Criticality"
  - Options: LOW, MEDIUM, HIGH, CRITICAL
  - Default: Auto-suggested by state type (use helper function)
  - Optional field
  - Help text: "Auto-suggested based on state type. Override if needed."
- [ ] Add "Requires Manual Reset" checkbox:
  - Label: "Requires Manual Reset"
  - Help text: "Check if this state requires operator/technician intervention to exit"
- [ ] Add "Expected Duration" text input:
  - Label: "Expected Duration"
  - Placeholder: "e.g., 2 seconds, 5 minutes, indefinite"
  - Optional field
- [ ] Keep existing fields: Power Level, Motion Level, Tool Engaged (but remove Tool Engaged per user request)
- [ ] Add onChange handler for State Type that auto-suggests Criticality
- [ ] Update form submission to include new fields
- [ ] Update form validation

### Task 3.2: Update System State Node Display
- [ ] Open `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/system-states/SystemStateNode.tsx`
- [ ] Import state type color mapping (copy from backend or create frontend version)
- [ ] Apply background color based on `state.stateType`:
  ```tsx
  backgroundColor: STATE_TYPE_COLORS[state.stateType] || '#ffffff'
  ```
- [ ] Remove colorCode icon display (lines ~89-106)
- [ ] Add state type badge at top of node:
  ```tsx
  <div style={{ fontSize: 11, fontWeight: 600, color: '#6b7280', marginBottom: 8 }}>
    {state.stateType}
  </div>
  ```
- [ ] Add criticality badge if HIGH or CRITICAL:
  ```tsx
  {(state.criticality === 'HIGH' || state.criticality === 'CRITICAL') && (
    <span style={{ padding: '2px 6px', borderRadius: 4, fontSize: 10, fontWeight: 600, backgroundColor: '#fef3c7', color: '#92400e' }}>
      ⚠️ {state.criticality}
    </span>
  )}
  ```
- [ ] Add manual reset indicator if true:
  ```tsx
  {state.requiresManualReset && (
    <span style={{ padding: '2px 6px', borderRadius: 4, fontSize: 10, fontWeight: 600, backgroundColor: '#fee2e2', color: '#991b1b' }}>
      🔒 Manual Reset Required
    </span>
  )}
  ```
- [ ] Add duration indicator if present:
  ```tsx
  {state.expectedDuration && (
    <span style={{ fontSize: 10, color: '#6b7280' }}>
      ⏱️ {state.expectedDuration}
    </span>
  )}
  ```
- [ ] Keep existing power/motion badges
- [ ] Adjust spacing/layout for new badges

### Task 3.3: Update System States Page
- [ ] Open `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/system-states/SystemStatesPage.tsx`
- [ ] Add state type filter dropdown in toolbar
- [ ] Add color legend showing state type colors (modal or sidebar)
- [ ] Update filters to support state type filtering
- [ ] No changes needed to flowchart canvas (nodes handle their own rendering)

### Task 3.4: Update TypeScript Imports
- [ ] Verify all components import enums from `@fmeastudio/shared`
- [ ] Fix any TypeScript errors related to removed `colorCode` field
- [ ] Run `cd /home/nicktrevean/PROJECTS/FMEASTUDIO && pnpm typecheck` to verify

### Task 3.5: Test Frontend UI
- [ ] Start frontend: `cd /home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend && pnpm dev`
- [ ] Open http://localhost:4001/system-states
- [ ] Create new state with each state type - verify colors work
- [ ] Test auto-suggestion of criticality when changing state type
- [ ] Test manual reset checkbox
- [ ] Test expected duration input
- [ ] Verify existing states display correctly with default values
- [ ] Verify power/motion badges still work
- [ ] Verify thumbnail upload still works

**Success Criteria:**
- Form displays all new fields with proper labels and help text
- State type dropdown has 8 options
- Criticality auto-suggests based on state type
- Nodes display with correct background colors
- State type badge visible on nodes
- High/critical criticality shows warning badge
- Manual reset indicator shows when applicable
- No TypeScript errors

---

## Phase 4: Testing & Documentation

### Task 4.1: Manual Testing Checklist
- [ ] **Test 1:** Create "Power On" state (STARTING) - verify light green background
- [ ] **Test 2:** Create "Ready" state (IDLE) - verify light gray background
- [ ] **Test 3:** Create "Grinding" state (OPERATIONAL) - verify light blue background
- [ ] **Test 4:** Create "Tool Change" state (TRANSITION) - verify light yellow background
- [ ] **Test 5:** Create "Calibration" state (MAINTENANCE) - verify light orange background
- [ ] **Test 6:** Create "Motor Fault" state (FAULT) - verify light red background, HIGH criticality auto-suggested
- [ ] **Test 7:** Create "E-Stop Active" state (SAFETY) - verify light purple background, CRITICAL criticality auto-suggested
- [ ] **Test 8:** Create "Shutdown Complete" state (END) - verify medium gray background
- [ ] **Test 9:** Edit existing state - verify can change state type and criticality
- [ ] **Test 10:** Create state with manual reset checkbox - verify indicator shows on node
- [ ] **Test 11:** Create state with expected duration - verify displays on node
- [ ] **Test 12:** Upload thumbnail to state - verify still works
- [ ] **Test 13:** Create hierarchical states (parent/child) - verify hierarchy preserved
- [ ] **Test 14:** Set power/motion levels - verify badges display
- [ ] **Test 15:** Filter states by type - verify filter works

### Task 4.2: Bug Fixes
- [ ] Fix any bugs discovered during testing
- [ ] Verify no regressions in existing functionality
- [ ] Test on network IP (http://10.0.0.22:4001) for CORS issues

### Task 4.3: Update Documentation
- [ ] Update `/home/nicktrevean/PROJECTS/FMEASTUDIO/CLAUDE.md`:
  - Add state type descriptions
  - Document color scheme
  - Add field meanings
  - Update architecture notes
- [ ] Add inline code comments where needed
- [ ] Create screenshots showing:
  - Form with new fields
  - Nodes with different state types and colors
  - State type legend

### Task 4.4: Git Workflow
- [ ] Create feature branch: `git checkout -b feature/system-state-types`
- [ ] Stage changes: `git add .`
- [ ] Commit schema changes: `git commit -m "feat(schema): Add state types, criticality, and behavior fields"`
- [ ] Commit backend changes: `git commit -m "feat(backend): Support state type classification and auto-suggestions"`
- [ ] Commit frontend changes: `git commit -m "feat(frontend): Display state types with color coding and badges"`
- [ ] Push branch: `git push origin feature/system-state-types`
- [ ] Create pull request with:
  - Description of changes
  - Screenshots of UI
  - Migration notes
  - Breaking changes (colorCode removed)

**Success Criteria:**
- All 15 test cases pass
- No TypeScript errors
- No console errors in browser
- Documentation updated
- Changes committed and pushed
- PR created

---

## Next Steps (After Phase 1 Complete)

### Phase 2: Documentation Fields (Future)
- [ ] Add `entryConditions` markdown field
- [ ] Add `exitConditions` markdown field
- [ ] Add `safetyRequirements` markdown field
- [ ] Add `operatorActions` markdown field
- [ ] Add `resourceRequirements` string array field
- [ ] Add `permissionLevel` enum field
- [ ] Update UI to support rich text editing (markdown)

### Phase 3: Transition Enhancements (Future)
- [ ] Add `condition` field to StateTransition
- [ ] Add `action` field to StateTransition
- [ ] Add `duration` field to StateTransition
- [ ] Add `transitionType` enum to StateTransition
- [ ] Update UI to display transition details

### Phase 4: FMEA Integration (Future)
- [ ] Link states to failure modes
- [ ] Link states to causes
- [ ] Link states to mitigations
- [ ] Create coverage analysis dashboard
- [ ] Create orphaned items report
- [ ] Generate operation manual from state graph

---

## Blockers

**Current Blockers:** None

**Potential Blockers:**
- If migration fails, may need to manually fix database schema
- If shared package build fails, check for circular dependencies
- If colors don't display, check CSS specificity issues

---

## Notes

### Decisions Made
- ✅ Remove colorCode field (user confirmed)
- ✅ Use background tint for state type colors (user confirmed)
- ✅ Keep hierarchy support via parentId (user confirmed)
- ✅ Keep power/motion/tool fields (user confirmed, but remove toolEngaged later)
- ✅ Auto-suggest criticality based on state type

### Open Questions
- When should toolEngaged be removed? (Not in Phase 1 per user)
- Should we add batch edit for classifying existing states?
- Should color legend be a modal or permanent sidebar?

---

**Last Updated:** 2025-11-21 14:20
**Status:** READY TO START
**Estimated Time:** 8-12 hours
**Next Action:** Begin Phase 1, Task 1.1 (Update Prisma Schema)
