# SoW-172: Implementation Tasks

**Last Updated:** 2025-11-25
**Status:** ⏳ PLANNED

---

## Task Checklist

### Phase 1: Analysis & Planning (1 hour)

- [x] Find all pages using `RelatedEntitiesPanel` (18 files found)
- [ ] Analyze `CauseEffectPage.tsx` integration points (lines 646-707)
- [ ] Analyze `RequirementsPage.tsx` integration points
- [ ] Analyze `MitigationsPage.tsx` integration points
- [ ] Analyze `UserStoriesPage.tsx` integration points
- [ ] Analyze `ComponentsPage.tsx` integration points
- [ ] Analyze `RequirementsManager.tsx` integration points
- [ ] Create integration matrix (page → entity types → buttons)
- [ ] Verify `BulkEntityLinkModal` supports all entity type combinations
- [ ] Review `bulk-links.ts` API functions
- [ ] Document button placement pattern

**Exit Criteria:**
- [ ] Complete matrix of all pages and link button requirements
- [ ] Integration pattern documented
- [ ] Phase 1 analysis complete

---

### Phase 2: Core Integration Pattern (2 hours)

**2.1: Create Reusable Hook**
- [ ] Create `packages/frontend/src/hooks/useEntityLinkModal.ts`
- [ ] Implement modal state management (targetType, isOpen)
- [ ] Implement `openModal(targetType)` function
- [ ] Implement `closeModal()` function
- [ ] Add TypeScript types for modal state
- [ ] Test hook in isolation (if possible)

**2.2: Integrate into CauseEffectPage (P0 - Highest Priority)**
- [ ] Read `CauseEffectPage.tsx` (lines 1-800)
- [ ] Import `BulkEntityLinkModal` component
- [ ] Import `useEntityLinkModal` hook
- [ ] Add modal state: `const { modalState, openModal, closeModal } = useEntityLinkModal()`
- [ ] Locate "Related Components" section (lines ~646-667)
- [ ] Add "Link Components" button before `RelatedEntitiesPanel`
  - [ ] Button text: "+ Link Components"
  - [ ] onClick: `openModal('component')`
  - [ ] disabled: `!selectedFailureMode`
  - [ ] className: `"btn btn-secondary btn-sm mb-2"`
- [ ] Locate "Related Requirements" section (lines ~681-702)
- [ ] Add "Link Requirements" button before `RelatedEntitiesPanel`
  - [ ] Button text: "+ Link Requirements"
  - [ ] onClick: `openModal('requirement')`
  - [ ] disabled: `!selectedFailureMode`
- [ ] Add modal component at end of JSX (after all accordions)
  - [ ] Conditional rendering: `{modalState.isOpen && modalState.targetType && selectedFailureMode && ...}`
  - [ ] Props: isOpen={true}, onClose={closeModal}
  - [ ] sourceEntityType: "failureMode"
  - [ ] sourceEntityIds: `[selectedFailureMode.id]`
  - [ ] targetEntityType: `modalState.targetType`
  - [ ] onSuccess: refetch + closeModal + toast
- [ ] Handle React Query refetch after linking
  - [ ] Find existing React Query hooks for related entities
  - [ ] Call `refetch()` in modal's `onSuccess` callback
  - [ ] OR use `queryClient.invalidateQueries(['relatedEntities'])`

**2.3: Test CauseEffectPage Integration**
- [ ] Run `pnpm typecheck` (frontend)
- [ ] Start dev server: `pnpm dev`
- [ ] Navigate to Cause & Effect page in browser
- [ ] Create or select a failure mode
- [ ] Test "Link Components" button
  - [ ] Button appears and is enabled
  - [ ] Click button → modal opens
  - [ ] Search for components
  - [ ] Select 2-3 components
  - [ ] Click "Create Links"
  - [ ] Success toast appears
  - [ ] Modal closes
  - [ ] Panel refreshes with new links
- [ ] Test "Link Requirements" button
  - [ ] Same flow as components
- [ ] Test error cases
  - [ ] Button disabled when no failure mode selected
  - [ ] Try creating duplicate link → error toast
- [ ] Verify no console errors
- [ ] Verify TypeScript compilation clean

**Exit Criteria:**
- [ ] `useEntityLinkModal` hook created and working
- [ ] CauseEffectPage has 2 working link buttons
- [ ] Modal opens, creates links, refreshes panels
- [ ] No TypeScript or runtime errors
- [ ] Pattern documented for reuse

---

### Phase 3: Rollout to All Pages (3-4 hours)

**High Priority Pages (P1)**

**3.1: RequirementsPage.tsx**
- [ ] Read file and locate `RelatedEntitiesPanel` usage
- [ ] Import `BulkEntityLinkModal` and `useEntityLinkModal`
- [ ] Add modal state management
- [ ] Add "Link Failure Modes" button
  - [ ] sourceEntityType: "requirement"
  - [ ] targetEntityType: "failureMode"
- [ ] Add "Link Components" button
  - [ ] sourceEntityType: "requirement"
  - [ ] targetEntityType: "component"
- [ ] Add modal component with proper props
- [ ] Handle refetch after linking
- [ ] Test in browser
- [ ] Verify TypeScript compilation

**3.2: MitigationsPage.tsx**
- [ ] Read file and locate `RelatedEntitiesPanel` usage
- [ ] Import `BulkEntityLinkModal` and `useEntityLinkModal`
- [ ] Add modal state management
- [ ] Add "Link Failure Modes" button
  - [ ] sourceEntityType: "mitigation"
  - [ ] targetEntityType: "failureMode"
- [ ] Add modal component with proper props
- [ ] Handle refetch after linking
- [ ] Test in browser
- [ ] Verify TypeScript compilation

**3.3: UserStoriesPage.tsx**
- [ ] Read file and locate `RelatedEntitiesPanel` usage
- [ ] Import `BulkEntityLinkModal` and `useEntityLinkModal`
- [ ] Add modal state management
- [ ] Add "Link Components" button
  - [ ] sourceEntityType: "userStory"
  - [ ] targetEntityType: "component"
- [ ] Add "Link Failure Modes" button (if panel exists)
  - [ ] sourceEntityType: "userStory"
  - [ ] targetEntityType: "failureMode"
- [ ] Add modal component with proper props
- [ ] Handle refetch after linking
- [ ] Test in browser
- [ ] Verify TypeScript compilation

**3.4: ComponentsPage.tsx**
- [ ] Read file and locate `RelatedEntitiesPanel` usage
- [ ] Import `BulkEntityLinkModal` and `useEntityLinkModal`
- [ ] Add modal state management
- [ ] Add "Link Test Plans" button
  - [ ] sourceEntityType: "component"
  - [ ] targetEntityType: "testPlan"
- [ ] Add "Link Requirements" button
  - [ ] sourceEntityType: "component"
  - [ ] targetEntityType: "requirement"
- [ ] Add modal component with proper props
- [ ] Handle refetch after linking
- [ ] Test in browser
- [ ] Verify TypeScript compilation

**3.5: RequirementsManager.tsx (Component)**
- [ ] Read file and locate `RelatedEntitiesPanel` usage
- [ ] Import `BulkEntityLinkModal` and `useEntityLinkModal`
- [ ] Add modal state management
- [ ] Add "Link Failure Modes" button
  - [ ] sourceEntityType: "requirement"
  - [ ] targetEntityType: "failureMode"
- [ ] Add modal component with proper props
- [ ] Handle refetch after linking
- [ ] Test in browser
- [ ] Verify TypeScript compilation

**Medium Priority Pages (P2)**

**3.6: ScenariosPage.tsx**
- [ ] Analyze `RelatedEntitiesPanel` usage
- [ ] Determine link types needed (DCPs, System States)
- [ ] Import and integrate `BulkEntityLinkModal`
- [ ] Add appropriate link buttons
- [ ] Test integration

**3.7: SystemStatesPage.tsx**
- [ ] Analyze `RelatedEntitiesPanel` usage
- [ ] Determine link types needed (Scenarios, Transitions)
- [ ] Import and integrate `BulkEntityLinkModal`
- [ ] Add appropriate link buttons
- [ ] Test integration

**3.8: DCPManager.tsx (Component)**
- [ ] Analyze `RelatedEntitiesPanel` usage
- [ ] Determine link types needed (Scenarios, Mitigations)
- [ ] Import and integrate `BulkEntityLinkModal`
- [ ] Add appropriate link buttons
- [ ] Test integration

**3.9: CommissioningBoard.tsx**
- [ ] Analyze `RelatedEntitiesPanel` usage
- [ ] Determine link types needed (Components)
- [ ] Import and integrate `BulkEntityLinkModal`
- [ ] Add appropriate link buttons
- [ ] Test integration

**Low Priority Pages (P3) - Optional**

**3.10: TemplateManager.tsx**
- [ ] Analyze if linking is needed
- [ ] Integrate if applicable

**3.11: BaselineManager.tsx**
- [ ] Analyze if linking is needed
- [ ] Integrate if applicable

**Exit Criteria:**
- [ ] All P0-P1 pages (6 pages) have link buttons
- [ ] All link buttons tested and working
- [ ] No TypeScript errors across all modified files
- [ ] React Query cache invalidation working

---

### Phase 4: Testing & Polish (1-2 hours)

**4.1: Comprehensive E2E Testing**
- [ ] Test all entity type combinations
  - [ ] Component ↔ Failure Mode
  - [ ] Failure Mode ↔ Requirement
  - [ ] Failure Mode ↔ Mitigation
  - [ ] User Story ↔ Component
  - [ ] Component ↔ Test Plan
  - [ ] Component ↔ Requirement
  - [ ] (Plus 10+ other combinations)
- [ ] Test empty state workflow
  - [ ] Entity with no links → panel shows empty message
  - [ ] Click "Link" button → create links
  - [ ] Panel updates with new links
  - [ ] Empty state gone
- [ ] Test error handling
  - [ ] Try duplicate link → error toast
  - [ ] Kill backend → network error toast
  - [ ] Invalid entity ID → error handling
- [ ] Test edge cases
  - [ ] Link entity to itself (if allowed)
  - [ ] Create 50+ links at once
  - [ ] Search with special characters
  - [ ] Empty search results

**4.2: Accessibility Testing**
- [ ] Keyboard navigation
  - [ ] Tab to "Link" button → Enter opens modal
  - [ ] Tab through modal checkboxes → Space toggles
  - [ ] Esc closes modal
  - [ ] Focus returns to button after close
- [ ] Screen reader testing (if possible)
  - [ ] Button announces: "Link components to failure mode"
  - [ ] Modal announces: "Select components to link"
  - [ ] Selection count announces: "3 components selected"
- [ ] Verify ARIA labels
  - [ ] Buttons have aria-label
  - [ ] Modal has aria-modal="true"
- [ ] Color contrast (use browser DevTools)

**4.3: Mobile Responsive Testing**
- [ ] Resize browser to mobile width (375px)
- [ ] Verify buttons don't overflow
- [ ] Verify modal is usable on mobile
- [ ] Test touch interactions

**4.4: Code Quality**
- [ ] Run typecheck: `cd packages/frontend && pnpm typecheck`
- [ ] Check console for errors/warnings
- [ ] Review code for consistency
  - [ ] Button styling consistent across pages
  - [ ] Modal prop usage consistent
  - [ ] Error handling consistent
- [ ] Remove debug console.log statements
- [ ] Update any TODO comments related to linking
- [ ] Check for unused imports

**4.5: Documentation**
- [ ] Update `BulkEntityLinkModal.tsx` JSDoc with usage examples
- [ ] Add inline comments for complex logic
- [ ] Update CHANGELOG.md with new feature
- [ ] Document the pattern in code review

**Exit Criteria:**
- [ ] All manual E2E tests passing
- [ ] No accessibility violations
- [ ] Mobile responsive verified
- [ ] TypeScript compilation clean (0 errors)
- [ ] No console errors in production build
- [ ] Code review ready

---

## Next Steps (Immediate)

**What to do next:**
1. [ ] Complete Phase 1 analysis (analyze all 6 P1 pages)
2. [ ] Create integration matrix spreadsheet
3. [ ] Review `BulkEntityLinkModal.tsx` props and API
4. [ ] Start Phase 2: Create `useEntityLinkModal` hook
5. [ ] Implement CauseEffectPage integration

**Blocked by:** Nothing - ready to start immediately

---

## Blockers (None Currently)

**No blockers identified.**

All dependencies are complete:
- ✅ BulkEntityLinkModal component exists
- ✅ Backend bulk linking API ready
- ✅ RelatedEntitiesPanel component works
- ✅ React Query setup in pages

---

## Notes

### Discovery Notes
- Found 18 files using `RelatedEntitiesPanel`
- Modal was built in Wave 11 (sow-214) but never integrated
- This is purely integration work - no new features to build

### Technical Decisions Made
- **Decision 1:** Use custom hook `useEntityLinkModal()` for reusability
- **Decision 2:** Button placement BEFORE `RelatedEntitiesPanel`
- **Decision 3:** Button format: "+ Link [Entity Type]"
- **Decision 4:** Use React Query `refetch()` for cache invalidation

### Risks Identified
- **Risk 1:** TypeScript strict typing may cause errors in some pages
  - *Mitigation:* Use proper typing for modal state
- **Risk 2:** React Query cache may not refresh automatically
  - *Mitigation:* Explicitly call `refetch()` or `invalidateQueries()`

### Questions Raised
1. ✅ **Q: Does modal support all entity type combinations?**
   - **A:** YES - Verified in `bulk-links.ts`, all 12 entity types supported

2. ⏳ **Q: Should we add bulk unlinking in this SoW?**
   - **A:** NO - Out of scope, separate SoW

3. ⏳ **Q: Do all 18 pages need buttons or just P0-P1?**
   - **A:** START WITH P0-P1 (6 pages), expand to P2-P3 if time permits

---

## Files Modified (Running List)

### New Files Created
- [x] `packages/frontend/src/hooks/useEntityLinkModal.ts` - NOT YET CREATED

### Files Modified (0/18)
- [ ] `packages/frontend/src/pages/CauseEffectPage.tsx`
- [ ] `packages/frontend/src/pages/RequirementsPage.tsx`
- [ ] `packages/frontend/src/pages/MitigationsPage.tsx`
- [ ] `packages/frontend/src/pages/UserStoriesPage.tsx`
- [ ] `packages/frontend/src/pages/ComponentsPage.tsx`
- [ ] `packages/frontend/src/components/requirements/RequirementsManager.tsx`
- [ ] `packages/frontend/src/pages/ScenariosPage.tsx` (P2)
- [ ] `packages/frontend/src/pages/SystemStatesPage.tsx` (P2)
- [ ] `packages/frontend/src/components/dcp/DCPManager.tsx` (P2)
- [ ] `packages/frontend/src/pages/CommissioningBoard.tsx` (P2)
- [ ] `packages/frontend/src/pages/TemplateManager.tsx` (P3)
- [ ] `packages/frontend/src/pages/BaselineManager.tsx` (P3)

---

## Progress Tracking

### Time Spent
- **Phase 1:** 0 hours (est. 1 hour)
- **Phase 2:** 0 hours (est. 2 hours)
- **Phase 3:** 0 hours (est. 3-4 hours)
- **Phase 4:** 0 hours (est. 1-2 hours)
- **Total:** 0 / 6-8 hours

### Completion %
- **Overall:** 0% (0/18 pages integrated)
- **Phase 1:** 10% (analysis started, not complete)
- **Phase 2:** 0% (not started)
- **Phase 3:** 0% (not started)
- **Phase 4:** 0% (not started)

### Status
**Current Phase:** Phase 1 (Analysis & Planning)
**Next Milestone:** Complete integration matrix and verify modal props
**Blocked:** No
**On Track:** Yes (just starting)

---

## Testing Results (Not Yet Started)

### Manual Tests Passed (0/20)
- [ ] CauseEffectPage - Link Components
- [ ] CauseEffectPage - Link Requirements
- [ ] RequirementsPage - Link Failure Modes
- [ ] RequirementsPage - Link Components
- [ ] MitigationsPage - Link Failure Modes
- [ ] UserStoriesPage - Link Components
- [ ] ComponentsPage - Link Test Plans
- [ ] ComponentsPage - Link Requirements
- ... (20 total test scenarios)

### Accessibility Tests Passed (0/5)
- [ ] Keyboard navigation works
- [ ] Screen reader compatible
- [ ] Color contrast OK
- [ ] Focus management correct
- [ ] ARIA labels present

### Browser Compatibility (0/3)
- [ ] Chrome
- [ ] Firefox
- [ ] Safari

---

**Last Updated:** 2025-11-25
**Tasks Owner:** TBD
**Next Review:** After Phase 1 complete
