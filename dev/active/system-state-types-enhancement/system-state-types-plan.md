# System State Types Enhancement - Implementation Plan

## Executive Summary

Enhance the SystemState model to support typed state nodes for robotic system documentation. This feature enables categorizing states by type (Starting, Idle, Operational, Transition, Maintenance, Fault, Safety, End), adds criticality levels, behavior flags, and auto-assigns visual styling based on state type. This supports operation manual generation, safety analysis (FMEA integration), and software logic documentation.

**Estimated Effort:** 8-12 hours
**Priority:** High
**Dependencies:** Existing SystemState model, Prisma schema
**Breaking Changes:** Schema migration required (adds new fields, removes colorCode)

---

## Implementation Phases

### Phase 1: Database Schema & Migration (2-3 hours)

**Goal:** Update Prisma schema and create migration

**Tasks:**
1. Update `packages/backend/prisma/schema.prisma`:
   - Add `StateType` enum (8 values)
   - Add `Criticality` enum (4 values)
   - Add `PermissionLevel` enum (5 values)
   - Remove `colorCode` field from `SystemState`
   - Add new fields: `stateType`, `criticality`, `requiresManualReset`, `expectedDuration`
   - Keep `powerLevel`, `motionLevel`, `toolEngaged`, `parentId` (hierarchy support)

2. Create and apply migration:
   ```bash
   npx prisma migrate dev --name add-state-types
   ```

3. Update seed data if needed

**Success Criteria:**
- Migration runs without errors
- Existing states preserved with default values
- TypeScript types regenerated (`npx prisma generate`)

---

### Phase 2: Shared Types & Backend Services (2-3 hours)

**Goal:** Update TypeScript types and backend API

**Tasks:**
1. Update `packages/shared/src/types/system-states.types.ts`:
   - Add `StateType`, `Criticality`, `PermissionLevel` enums
   - Add new fields to `SystemStateResponse`
   - Remove `colorCode` from request/response types

2. Update `packages/backend/src/services/SystemStatesService.ts`:
   - Update `toResponse()` to include new fields
   - Update validation logic for new fields
   - Set intelligent defaults (state type → criticality)

3. Add color mapping utility:
   - Create `packages/backend/src/utils/stateTypeColors.ts`
   - Map each StateType to background color
   - Export color constants

**Success Criteria:**
- Shared package builds successfully
- Backend service returns new fields
- API returns appropriate default values

---

### Phase 3: Frontend UI Components (3-4 hours)

**Goal:** Update UI to display and edit new fields

**Tasks:**
1. Update `packages/frontend/src/components/system-states/SystemStateForm.tsx`:
   - Remove colorCode input field
   - Add State Type dropdown (8 options)
   - Add Criticality dropdown (4 options)
   - Add "Requires Manual Reset" checkbox
   - Add "Expected Duration" text input
   - Keep Power Level, Motion Level, Tool Engaged fields
   - Add help text/tooltips for each field

2. Update `packages/frontend/src/components/system-states/SystemStateNode.tsx`:
   - Apply background color tint based on state type
   - Add state type badge in header
   - Add criticality badge if HIGH or CRITICAL
   - Add manual reset indicator icon
   - Add duration indicator
   - Keep existing thumbnail, name, description, power/motion badges

3. Update `packages/frontend/src/components/system-states/SystemStatesPage.tsx`:
   - Update filters to support state type filtering
   - Add legend/key showing state type colors

**Success Criteria:**
- Form includes all new fields with proper validation
- Nodes display with correct background colors
- State type badge visible on nodes
- Existing power/motion badges still work

---

### Phase 4: Testing & Documentation (1-2 hours)

**Goal:** Verify feature works end-to-end

**Tasks:**
1. Manual testing:
   - Create new state with each state type (8 types)
   - Verify colors apply correctly
   - Test criticality levels
   - Test manual reset flag
   - Test expected duration field
   - Verify existing states preserved after migration

2. Update documentation:
   - Add state type descriptions to CLAUDE.md
   - Document color scheme
   - Document field meanings

3. Commit changes:
   - Create feature branch: `feature/system-state-types`
   - Commit schema changes
   - Commit backend changes
   - Commit frontend changes
   - Create PR with screenshots

**Success Criteria:**
- All 8 state types work correctly
- Colors display properly
- No regressions in existing functionality
- Documentation updated

---

## Timeline

**Total Estimated Time:** 8-12 hours

| Phase | Duration | Dependencies |
|-------|----------|--------------|
| Phase 1: Schema | 2-3 hours | None |
| Phase 2: Backend | 2-3 hours | Phase 1 complete |
| Phase 3: Frontend | 3-4 hours | Phase 2 complete |
| Phase 4: Testing | 1-2 hours | Phase 3 complete |

**Critical Path:** Schema → Backend → Frontend → Testing (sequential)

---

## Success Criteria

### Must Have (Phase 1):
- [x] 8 state types implemented (Starting, Idle, Operational, Transition, Maintenance, Fault, Safety, End)
- [x] Auto-assigned background colors by state type
- [x] Criticality levels (LOW, MEDIUM, HIGH, CRITICAL)
- [x] Requires Manual Reset flag
- [x] Expected Duration text field
- [x] ColorCode field removed
- [x] Existing hierarchy (parentId) preserved
- [x] Power Level, Motion Level, Tool Engaged fields kept

### Nice to Have (Future Phases):
- [ ] Entry/Exit Conditions (rich text fields)
- [ ] Safety Requirements documentation
- [ ] Operator Actions documentation
- [ ] Resource Requirements (tags)
- [ ] Permission Levels
- [ ] Transition enhancements (conditions, actions, duration)
- [ ] FMEA integration (link states to failure modes)
- [ ] Coverage analysis dashboard

---

## Risk Mitigation

**Risk 1: Data Loss During Migration**
- Mitigation: Backup database before migration
- Mitigation: Set sensible defaults for all existing states (stateType=OPERATIONAL)

**Risk 2: Color Scheme Not Visible**
- Mitigation: Use sufficient color contrast for accessibility
- Mitigation: Add text labels alongside colors (state type badge)

**Risk 3: Too Many Fields Overwhelming**
- Mitigation: Use collapsible sections in form
- Mitigation: Mark only State Type as required
- Mitigation: Provide intelligent defaults

---

## Future Enhancements (Phase 2+)

### Phase 2: Documentation Fields (4-6 hours)
- Entry Conditions (markdown)
- Exit Conditions (markdown)
- Safety Requirements (markdown)
- Operator Actions (markdown)
- Resource Requirements (string array tags)
- Permission Level (enum)

### Phase 3: Transition Enhancements (3-4 hours)
- Transition Condition (boolean logic)
- Transition Action (markdown)
- Transition Duration (text)
- Transition Type (Normal/Error/Emergency/Override)

### Phase 4: FMEA Integration (6-8 hours)
- Link states to failure modes
- Link states to causes
- Link states to mitigations
- Coverage analysis dashboard
- Orphaned items report

### Phase 5: Advanced Features (8-12 hours)
- Operation manual generation from state graph
- Safety validation reports
- State machine simulation
- Export to documentation formats (PDF, Markdown)

---

## Open Questions

1. **Default State Type:** Should existing states default to OPERATIONAL or require manual classification?
   - **Decision:** Default to OPERATIONAL, allow bulk edit for classification

2. **Criticality Auto-Assignment:** Should state type automatically suggest criticality?
   - **Decision:** Yes, with override capability
     - Safety → CRITICAL
     - Fault → HIGH
     - Operational → MEDIUM
     - Others → LOW

3. **Color Accessibility:** Should we support high-contrast mode?
   - **Decision:** Defer to Phase 2, add text labels for now

4. **Hierarchical State Colors:** Should child states inherit parent color or have own?
   - **Decision:** Own color, hierarchy is for organization not visual styling

---

## Related Documentation

- FMEA Studio Architecture: `/home/nicktrevean/PROJECTS/FMEASTUDIO/CLAUDE.md`
- Prisma Schema: `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/prisma/schema.prisma`
- Dev-Docs Tool: `/home/nicktrevean/PROJECTS/TOOLS/dev-docs/README.md`
- State Machine Theory: Wikipedia - Finite State Machine

---

**Last Updated:** 2025-11-21
**Status:** PLANNED
**Assigned To:** Claude (AI Assistant)
