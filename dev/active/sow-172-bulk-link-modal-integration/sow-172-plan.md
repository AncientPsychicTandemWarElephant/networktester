# SoW-172: Bulk Entity Link Modal Integration

**Created:** 2025-11-25
**SoW Number:** sow-172
**Gap:** UX Enhancement (Post-Phase 14)
**Feature:** Integrate BulkEntityLinkModal into Pages
**Priority:** P1 (High)
**Estimated Effort:** 6-8 hours

---

## Executive Summary

**Problem:** The `BulkEntityLinkModal` component was built in Wave 11 (sow-214) and Wave 15.4 (sow-267) with complete functionality (search, multi-select, batch linking), but was never integrated into the actual pages. Users currently see `RelatedEntitiesPanel` showing linked entities but have **no way to create new links**.

**Solution:** Add "Link [Entity]" buttons to all pages that show `RelatedEntitiesPanel`, hooking up the existing `BulkEntityLinkModal` component to enable users to create entity relationships.

**Impact:**
- Enables 40+ user workflows currently blocked (linking components to failures, failures to requirements, etc.)
- Unlocks traceability features already built in backend
- Professional UX (empty state → user can take action)
- 100% code reuse (modal already exists and tested)

**Deliverable:** 18 pages updated with "Link" buttons + modal integration

---

## Scope

### In Scope ✅
- Add "Link Components" button to Cause & Effect page (failure modes)
- Add "Link Requirements" button to Cause & Effect page (failure modes)
- Add "Link Failure Modes" button to Requirements page
- Add "Link Components" button to Requirements page
- Add "Link Failure Modes" button to Mitigations page
- Add "Link Components" button to User Stories page
- Add "Link Failure Modes" button to User Stories page
- Add "Link Test Plans" button to Components page
- Add "Link Requirements" button to Components page
- Add modal state management (isOpen, entity type)
- Refresh panels after successful linking
- Toast notifications for success/failure
- Proper error handling

### Out of Scope ❌
- Modifying `BulkEntityLinkModal` component (already complete)
- Backend API changes (already complete)
- New link types (use existing relationships)
- Bulk unlinking UI (separate feature)

---

## Implementation Phases

### Phase 1: Analysis & Planning (1 hour)
**Goal:** Identify all pages using `RelatedEntitiesPanel` and plan integration points

**Tasks:**
- [x] Find all pages using `RelatedEntitiesPanel` (18 files found)
- [ ] For each page, identify which link types are needed
- [ ] Create integration matrix (page → entity types → button placements)
- [ ] Verify `BulkEntityLinkModal` props and behavior
- [ ] Review existing API endpoints for bulk linking

**Exit Criteria:**
- Complete matrix of all 18 pages and their link button requirements
- Verified that all needed entity type combinations are supported by modal

---

### Phase 2: Core Integration Pattern (2 hours)
**Goal:** Create reusable pattern for modal integration and implement in 1-2 pages

**Tasks:**
- [ ] Create modal state hook: `useEntityLinkModal()` for reusability
- [ ] Implement pattern in `CauseEffectPage.tsx` (highest priority)
  - [ ] Add "Link Components" button before `RelatedEntitiesPanel`
  - [ ] Add "Link Requirements" button before `RelatedEntitiesPanel`
  - [ ] Add modal state management
  - [ ] Handle modal open/close
  - [ ] Refresh panels on success
- [ ] Test in browser: create failure mode, link components, link requirements
- [ ] Verify toast notifications work
- [ ] Verify panel refreshes after linking

**Exit Criteria:**
- CauseEffectPage has working link buttons
- Modal opens, creates links, refreshes panels
- No TypeScript errors
- Pattern documented for other pages

---

### Phase 3: Rollout to All Pages (3-4 hours)
**Goal:** Apply pattern to remaining 17 pages

**Tasks:**
- [ ] `RequirementsPage.tsx` - Link failure modes, components
- [ ] `MitigationsPage.tsx` - Link failure modes
- [ ] `UserStoriesPage.tsx` - Link components, failure modes
- [ ] `ComponentsPage.tsx` - Link test plans, requirements
- [ ] `ScenariosPage.tsx` - Link DCPs, system states
- [ ] `SystemStatesPage.tsx` - Link scenarios, transitions
- [ ] `DCPManager.tsx` (component) - Link scenarios, mitigations
- [ ] `TemplateManager.tsx` - Link components (if applicable)
- [ ] `BaselineManager.tsx` - Link entities (if applicable)
- [ ] `CommissioningBoard.tsx` - Link components
- [ ] `RequirementsManager.tsx` (component) - Link failure modes
- [ ] Verify each page: button renders, modal works, links created

**Exit Criteria:**
- All 18 pages have link buttons integrated
- All entity type combinations tested
- No regressions in existing functionality
- TypeScript compilation clean

---

### Phase 4: Testing & Polish (1-2 hours)
**Goal:** Comprehensive testing and UX polish

**Tasks:**
- [ ] Manual E2E test: Create links between all major entity types
- [ ] Test empty states: "No links" → click button → create link → panel updates
- [ ] Test error cases: API failure, validation errors
- [ ] Test edge cases: Linking to itself, duplicate links
- [ ] Verify toast notifications are consistent across pages
- [ ] Check accessibility: keyboard navigation, ARIA labels
- [ ] Verify mobile responsive (modal + buttons)
- [ ] Run typecheck across frontend
- [ ] Update TODO comments if any existed for this feature

**Exit Criteria:**
- All E2E workflows tested and working
- No console errors or warnings
- Professional UX across all pages
- TypeScript compilation clean

---

## Technical Approach

### Modal State Management Pattern

**Option A: Local State (RECOMMENDED)**
```typescript
// Inside each page component
const [showLinkModal, setShowLinkModal] = useState<{
  type: 'component' | 'requirement' | 'failureMode' | null;
  isOpen: boolean;
}>({ type: null, isOpen: false });
```

**Option B: Custom Hook (Reusable)**
```typescript
// hooks/useEntityLinkModal.ts
export function useEntityLinkModal() {
  const [modalState, setModalState] = useState({ type: null, isOpen: false });

  const openModal = (type) => setModalState({ type, isOpen: true });
  const closeModal = () => setModalState({ type: null, isOpen: false });

  return { modalState, openModal, closeModal };
}
```

**Decision:** Use **Option B** (custom hook) for consistency and reusability

---

### Button Placement Pattern

```tsx
{/* Pattern for each RelatedEntitiesPanel section */}
<div className="accordion-section">
  <button
    className="accordion-header"
    onClick={() => toggleSection('components')}
  >
    Related Components
    {expandedSections.components ? ' ▼' : ' ▶'}
  </button>

  {expandedSections.components && (
    <div className="accordion-content">
      {/* NEW: Link button */}
      <button
        onClick={() => openLinkModal('component')}
        className="link-button"
        disabled={!selectedFailureMode}
      >
        + Link Components
      </button>

      {/* Existing panel */}
      <RelatedEntitiesPanel
        sourceEntityType="failureMode"
        sourceEntityId={selectedFailureMode?.id || ''}
        targetEntityType="component"
        title=""
        maxItems={10}
        emptyMessage="No components linked to this failure mode"
      />
    </div>
  )}
</div>

{/* Modal at end of component */}
{showLinkModal.isOpen && selectedFailureMode && (
  <BulkEntityLinkModal
    isOpen={true}
    onClose={closeLinkModal}
    sourceEntityType="failureMode"
    sourceEntityIds={[selectedFailureMode.id]}
    targetEntityType={showLinkModal.type}
    onSuccess={() => {
      refetchRelatedEntities();
      closeLinkModal();
    }}
  />
)}
```

---

### Integration Matrix

| Page | Primary Entity | Link Buttons Needed | Priority |
|------|----------------|---------------------|----------|
| CauseEffectPage | Failure Mode | Components, Requirements | **P0** |
| RequirementsPage | Requirement | Failure Modes, Components | **P1** |
| MitigationsPage | Mitigation | Failure Modes | **P1** |
| UserStoriesPage | User Story | Components, Failure Modes | **P1** |
| ComponentsPage | Component | Test Plans, Requirements | **P1** |
| ScenariosPage | Scenario | DCPs, System States | P2 |
| SystemStatesPage | System State | Scenarios, Transitions | P2 |
| DCPManager | DCP | Scenarios, Mitigations | P2 |
| CommissioningBoard | Commissioning | Components | P2 |
| TemplateManager | Template | Components | P3 |
| BaselineManager | Baseline | (TBD) | P3 |
| RequirementsManager | Requirement | Failure Modes | P1 |

**Total:** 12 pages × ~2 link types each = 24 integration points

---

## Success Criteria

### Functional Requirements ✅
- [ ] Users can click "Link [Entity]" button on any page with `RelatedEntitiesPanel`
- [ ] `BulkEntityLinkModal` opens with correct source/target entity types
- [ ] Users can search and select entities to link
- [ ] Links are created successfully via API
- [ ] `RelatedEntitiesPanel` refreshes and shows new links
- [ ] Toast notifications appear for success/failure
- [ ] Empty states now have actionable "Link" button

### Technical Requirements ✅
- [ ] TypeScript compilation clean (0 errors)
- [ ] No new console errors or warnings
- [ ] Follows existing code patterns in pages
- [ ] Uses existing `BulkEntityLinkModal` component (no modifications)
- [ ] React Query cache invalidated after linking
- [ ] Error handling: API failures, network errors

### UX Requirements ✅
- [ ] Button styling consistent across pages
- [ ] Modal animations smooth
- [ ] Loading states during link creation
- [ ] Keyboard accessible (Tab, Enter, Esc)
- [ ] Mobile responsive
- [ ] Professional empty state → action flow

---

## Files to Create/Modify

### New Files (1)
- [ ] `packages/frontend/src/hooks/useEntityLinkModal.ts` - Reusable modal state hook

### Modified Files (18)
**High Priority (P0-P1):**
- [ ] `packages/frontend/src/pages/CauseEffectPage.tsx` - Link components, requirements
- [ ] `packages/frontend/src/pages/RequirementsPage.tsx` - Link failure modes, components
- [ ] `packages/frontend/src/pages/MitigationsPage.tsx` - Link failure modes
- [ ] `packages/frontend/src/pages/UserStoriesPage.tsx` - Link components, failure modes
- [ ] `packages/frontend/src/pages/ComponentsPage.tsx` - Link test plans, requirements
- [ ] `packages/frontend/src/components/requirements/RequirementsManager.tsx` - Link failure modes

**Medium Priority (P2):**
- [ ] `packages/frontend/src/pages/ScenariosPage.tsx` - Link DCPs, system states
- [ ] `packages/frontend/src/pages/SystemStatesPage.tsx` - Link scenarios
- [ ] `packages/frontend/src/components/dcp/DCPManager.tsx` - Link scenarios, mitigations
- [ ] `packages/frontend/src/pages/CommissioningBoard.tsx` - Link components

**Low Priority (P3):**
- [ ] `packages/frontend/src/pages/TemplateManager.tsx` - Link components
- [ ] `packages/frontend/src/pages/BaselineManager.tsx` - Link entities

### Files to Read (for reference)
- [x] `packages/frontend/src/components/BulkEntityLinkModal.tsx` - Understand props and API
- [x] `packages/frontend/src/components/RelatedEntitiesPanel.tsx` - Understand usage pattern
- [ ] `packages/frontend/src/api/bulk-links.ts` - Understand API functions

---

## Testing Strategy

### Manual Testing Checklist

**Test 1: Cause & Effect Page (P0)**
- [ ] Navigate to Cause & Effect
- [ ] Create failure mode
- [ ] Click "Link Components" button
- [ ] Search for component, select 2-3 items
- [ ] Click "Create Links"
- [ ] Verify success toast appears
- [ ] Verify `RelatedEntitiesPanel` refreshes and shows linked components
- [ ] Repeat for "Link Requirements"

**Test 2: Requirements Page (P1)**
- [ ] Navigate to Requirements
- [ ] Create requirement
- [ ] Click "Link Failure Modes" button
- [ ] Select failure modes, create links
- [ ] Verify panel updates

**Test 3: Error Handling**
- [ ] Attempt to create duplicate link → verify error toast
- [ ] Kill backend API → verify network error handling
- [ ] Click button with no selected entity → verify button disabled

**Test 4: Accessibility**
- [ ] Tab to "Link" button → press Enter → modal opens
- [ ] Search box has focus when modal opens
- [ ] Tab through checkboxes → Space to toggle
- [ ] Press Esc → modal closes

**Test 5: Mobile Responsive**
- [ ] Resize browser to mobile width
- [ ] Verify button doesn't overflow
- [ ] Verify modal is usable on mobile

---

## Dependencies

### Existing Components (Already Built)
- ✅ `BulkEntityLinkModal` (Wave 11: sow-214, Wave 15.4: sow-267)
- ✅ `RelatedEntitiesPanel` (displays linked entities)
- ✅ Backend API: `createBulkLinks()` (bulk-links.ts)

### External Dependencies
- React Query (for cache invalidation)
- React Hot Toast (for notifications)
- Existing page components (CauseEffectPage, etc.)

### No Blockers
All dependencies are complete and working. This is purely integration work.

---

## Risk Assessment

### Low Risk ✅
- **Code reuse:** 100% (modal already exists)
- **Pattern proven:** Similar integration exists in some pages
- **API stable:** Bulk linking API already tested
- **Scope limited:** Just adding buttons + modal state

### Potential Issues
1. **TypeScript errors:** Some pages may have strict typing
   - *Mitigation:* Use proper typing for modal state
2. **Cache invalidation:** React Query cache may not refresh
   - *Mitigation:* Use `refetch()` or `invalidateQueries()`
3. **UX inconsistency:** Button styling varies by page
   - *Mitigation:* Use consistent CSS class across all pages

---

## Timeline

**Total Effort:** 6-8 hours

| Phase | Duration | Cumulative |
|-------|----------|------------|
| Phase 1: Analysis & Planning | 1 hour | 1 hour |
| Phase 2: Core Pattern (2 pages) | 2 hours | 3 hours |
| Phase 3: Rollout (16 pages) | 3-4 hours | 6-7 hours |
| Phase 4: Testing & Polish | 1-2 hours | **7-9 hours** |

**Recommended Schedule:**
- **Day 1 (3 hours):** Phase 1 + Phase 2 → CauseEffectPage working
- **Day 2 (4 hours):** Phase 3 → All pages updated
- **Day 3 (1 hour):** Phase 4 → Testing and polish

---

## Rollout Strategy

### Option A: All at Once (RECOMMENDED)
- Implement all 18 pages in one SoW
- Single PR with all changes
- Comprehensive testing at end

**Pros:** Consistent UX across app, one review
**Cons:** Larger PR, more testing

### Option B: Phased Rollout
- **Phase 1:** P0 pages (CauseEffectPage)
- **Phase 2:** P1 pages (Requirements, Mitigations, User Stories, Components)
- **Phase 3:** P2-P3 pages (rest)

**Pros:** Smaller PRs, faster feedback
**Cons:** Inconsistent UX during rollout, 3 reviews

**Decision:** **Option A** (all at once) - This feature is small enough to do in one go

---

## Documentation Updates

- [ ] Update `BulkEntityLinkModal.tsx` JSDoc with usage examples
- [ ] Add section to user guide: "Linking Entities"
- [ ] Update CHANGELOG.md with new feature
- [ ] Update any TODO comments that mentioned this feature

---

## Related Work

**Built in Previous Phases:**
- Wave 11 (sow-214): BulkEntityLinkModal component created
- Wave 15.4 (sow-267): Enhanced modal with search and multi-select
- Phase 8-11: Backend bulk linking APIs

**Future Enhancements (Out of Scope):**
- Bulk unlinking UI (separate SoW)
- Link strength indicators
- Relationship graphs
- AI-suggested links

---

## Questions to Resolve

1. ✅ **Does `BulkEntityLinkModal` support all entity type combinations?**
   - YES - Supports all entity types via `fetchAvailableEntities()` and `createBulkLinks()`

2. ✅ **Where should buttons appear: inside or before `RelatedEntitiesPanel`?**
   - **BEFORE** - Buttons should appear above panel for visibility

3. ⏳ **Should we add bulk unlinking in this SoW?**
   - **NO** - Out of scope, separate feature

4. ⏳ **Do all 18 pages need link buttons, or just high-priority ones?**
   - **START WITH P0-P1** (6 pages), then P2-P3 if time permits

---

## Acceptance Criteria

**Definition of Done:**

### Must Have ✅
- [ ] All P0-P1 pages (6 pages) have "Link [Entity]" buttons
- [ ] `BulkEntityLinkModal` opens and creates links successfully
- [ ] `RelatedEntitiesPanel` refreshes after linking
- [ ] Toast notifications work
- [ ] TypeScript compilation clean
- [ ] No console errors
- [ ] Manual E2E testing complete

### Should Have ✅
- [ ] All 18 pages have link buttons (P0-P3)
- [ ] Consistent button styling across pages
- [ ] Error handling for API failures
- [ ] Keyboard accessible

### Nice to Have 🎯
- [ ] Accessibility audit (WCAG AA)
- [ ] Mobile responsive verified
- [ ] Empty state UX polished
- [ ] Animation transitions smooth

---

## Next Steps After Completion

1. Create E2E tests for linking workflows (separate SoW)
2. Implement bulk unlinking UI (separate SoW)
3. Add link strength visualization (Phase 13.5)
4. User guide documentation

---

**SoW Owner:** TBD
**Reviewer:** TBD
**Target Completion:** TBD

**Related SoWs:**
- sow-214: BulkEntityLinkModal Creation (Wave 11)
- sow-267: BulkEntityLinkModal Enhancements (Wave 15.4)
- sow-TBD: E2E Tests for Entity Linking
- sow-TBD: Bulk Unlinking UI

---

**Status:** ⏳ PLANNED
**Last Updated:** 2025-11-25
