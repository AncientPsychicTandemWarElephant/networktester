# SoW-172 Implementation Checklist (Context-Safe)

**Purpose:** Survive context compaction during linear implementation
**Created:** 2025-11-25
**Status:** IN PROGRESS

---

## Critical Context (DO NOT LOSE!)

### The Problem
- **BulkEntityLinkModal component EXISTS** (520 lines, fully functional)
- **useEntityLinkModal hook EXISTS** (50 lines)
- **10 pages have RelatedEntitiesPanel** (read-only "No links found" display)
- **ZERO pages have BulkEntityLinkModal integrated** (no way to CREATE links!)
- **User Impact:** ~40 blocked workflows

### Integration Pattern
```typescript
// 1. Add imports
import { BulkEntityLinkModal } from '../components/BulkEntityLinkModal';
import { useEntityLinkModal } from '../hooks/useEntityLinkModal';

// 2. Add hook after existing hooks
const { modalState, openModal, closeModal } = useEntityLinkModal();

// 3. Add button BEFORE RelatedEntitiesPanel
<Button onClick={() => openModal('targetEntityType')}>Link X</Button>

// 4. Add modal at end of JSX
{modalState.isOpen && modalState.targetType && selectedEntity && (
  <BulkEntityLinkModal
    isOpen={true}
    onClose={closeModal}
    sourceEntityType="sourceType"
    sourceEntityId={selectedEntity.id}
    targetEntityType={modalState.targetType}
    onLinksCreated={handleRefetch}
  />
)}

// 5. Add refetch callback
const handleRefetch = () => {
  queryClient.invalidateQueries({ queryKey: ['entities'] });
  closeModal();
};
```

---

## Page 1: CauseEffectPage.tsx ✅ COMPLETE

**File:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/pages/CauseEffectPage.tsx`
**Priority:** P0 (CRITICAL)
**Buttons:** 2 (Link Components, Link Requirements)

- [x] Read current file structure
- [x] Add imports at top
- [x] Add useEntityLinkModal hook
- [x] Find "Related Components" panel section
- [x] Add "Link Components" button BEFORE panel
- [x] Find "Related Requirements" panel section
- [x] Add "Link Requirements" button BEFORE panel
- [x] Add handleLinksCreated callback
- [x] Add modal component at end of JSX
- [x] Verify syntax (no missing brackets)
- [x] Test compilation (pnpm typecheck)

**Status:** ✅ COMPLETE (verified TypeScript clean)

---

## Page 2: UserStoriesPage.tsx ✅ COMPLETE

**File:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/pages/UserStoriesPage.tsx`
**Priority:** P1
**Buttons:** 2 (Link Requirements, Link Test Cases)

- [x] Read current file structure
- [x] Add imports at top
- [x] Add useEntityLinkModal hook after existing hooks
- [x] Find RelatedEntitiesPanel for requirements
- [x] Add "Link Requirements" button BEFORE panel
- [x] Find RelatedEntitiesPanel for test cases
- [x] Add "Link Test Cases" button BEFORE panel
- [x] Add handleLinksCreated callback
- [x] Add modal component at end of JSX (before closing tags)
- [x] Verify selectedUserStory is available
- [x] Test compilation (pnpm typecheck)

**Status:** ✅ COMPLETE (verified TypeScript clean)

---

## Page 3: ComponentsPage.tsx ✅ COMPLETE

**File:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/components-mgmt/ComponentsPage.tsx`
**Priority:** P1
**Buttons:** 2 (Link Requirements, Link Failure Modes)

- [x] Read current file structure
- [x] Add imports at top
- [x] Add useEntityLinkModal hook after existing hooks
- [x] Find RelatedEntitiesPanel for requirements
- [x] Add "Link Requirements" button BEFORE panel
- [x] Find RelatedEntitiesPanel for failure modes
- [x] Add "Link Failure Modes" button BEFORE panel
- [x] Add handleLinksCreated callback
- [x] Add modal component at end of JSX
- [x] Verify selectedComponent is available
- [x] Test compilation (pnpm typecheck)

**Status:** ✅ COMPLETE (verified TypeScript clean)

---

## Page 4: MitigationsPage.tsx ✅ COMPLETE

**File:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/pages/MitigationsPage.tsx`
**Priority:** P1
**Buttons:** 3 (Link Failure Modes, Link Requirements, Link Test Cases)

- [x] Read current file structure
- [x] Add imports at top
- [x] Add useEntityLinkModal hook after existing hooks
- [x] Find RelatedEntitiesPanel for failure modes
- [x] Add "Link Failure Modes" button BEFORE panel
- [x] Find RelatedEntitiesPanel for requirements
- [x] Add "Link Requirements" button BEFORE panel
- [x] Find RelatedEntitiesPanel for test cases
- [x] Add "Link Test Cases" button BEFORE panel
- [x] Add handleLinksCreated callback
- [x] Add modal component at end of JSX
- [x] Verify selectedMitigation is available
- [x] Test compilation (pnpm typecheck)

**Status:** ✅ COMPLETE (verified TypeScript clean)

---

## Page 5: RequirementsPage.tsx ✅ COMPLETE

**File:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/pages/RequirementsPage.tsx`
**Priority:** P1
**Buttons:** 4 (Link Components, Link Failure Modes, Link Mitigations, Link Test Cases)

- [x] Read current file structure
- [x] Add imports at top
- [x] Add useEntityLinkModal hook after existing hooks
- [x] Find RelatedEntitiesPanel for components
- [x] Add "Link Components" button BEFORE panel
- [x] Find RelatedEntitiesPanel for failure modes
- [x] Add "Link Failure Modes" button BEFORE panel
- [x] Find RelatedEntitiesPanel for mitigations
- [x] Add "Link Mitigations" button BEFORE panel
- [x] Find RelatedEntitiesPanel for test cases
- [x] Add "Link Test Cases" button BEFORE panel
- [x] Add handleLinksCreated callback
- [x] Add modal component at end of JSX
- [x] Verify selectedRequirement is available
- [x] Test compilation (pnpm typecheck)

**Status:** ✅ COMPLETE (verified TypeScript clean)

---

## Page 6: RequirementsManager.tsx ✅ COMPLETE (NO WORK NEEDED)

**File:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/requirements/RequirementsManager.tsx`
**Priority:** P1
**NOTE:** This is a table component, not a detail page - NO RelatedEntitiesPanel present!

- [x] Read current file structure
- [x] Check if component receives props from parent
- [x] Verified: RequirementsManager is just a table/grid component
- [x] Verified: RequirementsPage.tsx already has ALL modal integration
- [x] Verified: No RelatedEntitiesPanel components in RequirementsManager
- [x] Conclusion: No work needed - parent page handles all linking

**Status:** ✅ COMPLETE (no integration needed - table component only)

---

## Final Validation ✅ COMPLETE

- [x] Run TypeScript validation on ALL modified files
- [x] Verify 0 errors introduced by changes (48 pre-existing errors in other files)
- [x] Check all imports resolve correctly
- [x] Verify modal props match BulkEntityLinkModal interface
- [x] All 13 buttons present across 5 pages
- [x] All 5 modals integrated
- [ ] Update SOW_INDEX.md with verified completion
- [ ] Create completion summary with evidence

**Status:** ✅ COMPLETE (TypeScript validation passed for all modified files)

---

## Files to Update After Completion

1. `/home/nicktrevean/PROJECTS/FMEASTUDIO/docs/sow/SOW_INDEX.md`
   - Mark sow-214 as ✅ COMPLETE
   - Update completion percentage

2. `/home/nicktrevean/dev/active/sow-172-bulk-link-modal-integration/sow-172-tasks.md`
   - Mark all tasks complete

3. `/home/nicktrevean/dev/active/sow-172-bulk-link-modal-integration/SOW-172-COMPLETE-SUMMARY.md`
   - Update with VERIFIED completion status

---

## Quick Reference: Entity Types

- `component` - System components
- `failureMode` - Failure modes (causeEffect)
- `requirement` - Requirements
- `mitigation` - Mitigation actions
- `testCase` - Test cases
- `userStory` - User stories

---

## If Context Compacts, Resume From:

**Last Completed Page:** Check checklist above
**Next Action:** Continue with next unchecked page
**Integration Pattern:** See "Critical Context" section at top
**Verification:** Run `pnpm typecheck` after each page

---

**Last Updated:** 2025-11-25
**Progress:** 5/5 pages complete (100%)
