# Component Hierarchy Enhancements - Tasks

## Phase 1: Backend API Extensions

### Create Related Data Endpoint
- [ ] Create GET `/api/components/:id/related` route in `/packages/backend/src/routes/components.routes.ts`
- [ ] Add route to Express router
- [ ] Test route registration with Postman

### Risk Summary Service Method
- [ ] Add `getComponentRelated(id: string)` method to `/packages/backend/src/services/components.service.ts`
- [ ] Implement risk summary calculation logic
- [ ] Aggregate RPN by state (when Phase 3 data exists)
- [ ] Calculate totalRPN, avgRPN, maxRPN per state
- [ ] Count failures by severity (critical, high, medium)
- [ ] Return placeholder data if Phase 3 not implemented yet

### Failures Query
- [ ] Query ComponentEffect table for failures affecting this component
- [ ] Sort by maxRPN descending
- [ ] Limit to top 3 for preview
- [ ] Include failure name, category, base RPN, max RPN, max RPN state
- [ ] Return total count for "View all" link

### User Stories Query
- [ ] Query OperationalStep table for stories using this component
- [ ] Group by user story
- [ ] Get list of states used in each story
- [ ] Count off-ramps per story
- [ ] Limit to top 3 for preview
- [ ] Return total count for "View all" link

### States Referenced Query
- [ ] Get distinct states from ComponentEffect table for this component
- [ ] Get distinct states from OperationalStep table for this component
- [ ] Merge and deduplicate
- [ ] Include state id, name, color
- [ ] Sort by sortOrder

### Response Assembly
- [ ] Combine all data into single response object
- [ ] Match response schema from context.md
- [ ] Handle case where component not found (404)
- [ ] Handle database errors gracefully (500)
- [ ] Add proper TypeScript types

### Validation & Error Handling
- [ ] Validate component ID is valid UUID format
- [ ] Check component exists before querying related data
- [ ] Handle includeDeleted query parameter
- [ ] Return appropriate error messages

### Backend Testing
- [ ] Add tests to `/packages/backend/src/__tests__/components.test.ts`
- [ ] Test: GET related data for component with failures
- [ ] Test: GET related data for component with no failures
- [ ] Test: GET related data for component not found (404)
- [ ] Test: Risk summary calculation accuracy
- [ ] Test: Top 3 limiting works correctly
- [ ] Run tests: `npm test components.test.ts`

## Phase 2: Frontend Enhancements

### Shared Types
- [ ] Create `/packages/shared/src/types/componentRelated.ts`
- [ ] Define `ComponentRelatedData` interface
- [ ] Define `RiskSummary` interface
- [ ] Define `RiskByState` interface
- [ ] Define `FailurePreview` interface
- [ ] Define `UserStoryPreview` interface
- [ ] Define `StateReference` interface
- [ ] Export all types

### React Query Hook
- [ ] Add `useComponentRelated(id: string)` to `/packages/frontend/src/hooks/useComponents.ts`
- [ ] Configure React Query with proper cache key
- [ ] Add error handling
- [ ] Add loading state
- [ ] Enable refetch on window focus
- [ ] Set staleTime appropriately

### Navigation Helpers
- [ ] Create `/packages/frontend/src/utils/navigationHelpers.ts`
- [ ] Implement `navigateToCauseEffect(componentId: string, navigate: NavigateFunction)`
- [ ] Implement `navigateToRiskProfile(componentId: string, navigate: NavigateFunction)`
- [ ] Implement `navigateToUserStories(componentId: string, navigate: NavigateFunction)`
- [ ] Implement `navigateToVisualizations(componentId: string, navigate: NavigateFunction)`
- [ ] Use React Router's `useNavigate` hook
- [ ] Pass componentId via URL params (e.g., `?componentId=123`)

### Risk Summary Card Component
- [ ] Create `/packages/frontend/src/components/RiskSummaryCard.tsx`
- [ ] Display base RPN prominently
- [ ] Display total failures count
- [ ] Show state breakdown (collapsible)
- [ ] For each state: name, color emoji, totalRPN, criticalCount
- [ ] Use visual indicators (color coding)
- [ ] Handle empty state (no risk data yet)
- [ ] Show "Coming Soon" if Phase 3 not implemented
- [ ] Add expand/collapse interaction
- [ ] Style with card design

### Quick Actions Bar Component
- [ ] Create `/packages/frontend/src/components/QuickActionsBar.tsx`
- [ ] Add "View Failures (N) →" button
- [ ] Add "View Risk Profile →" button
- [ ] Add "View Stories (N) →" button
- [ ] Add "Visualize →" button
- [ ] Use navigationHelpers on click
- [ ] Show counts in button labels
- [ ] Disable buttons if no data (e.g., 0 failures)
- [ ] Style as horizontal button bar

### Related Items Preview Component
- [ ] Create `/packages/frontend/src/components/RelatedItemsPreview.tsx`
- [ ] Create "Top Failures" section
- [ ] Display top 3 failures with name, category, RPN
- [ ] Show max RPN and which state it occurs in
- [ ] Add "View all (8) →" link at bottom
- [ ] Create "Related Stories" section
- [ ] Display top 3 stories with title, states used
- [ ] Show off-ramp count per story
- [ ] Add "View all (3) →" link at bottom
- [ ] Handle empty state (no failures/stories yet)
- [ ] Style as two-column preview layout

### Update Component Detail Panel
- [ ] Open `/packages/frontend/src/pages/ComponentHierarchy.tsx`
- [ ] Find ComponentDetailPanel component
- [ ] Add useComponentRelated hook
- [ ] Pass component ID to hook
- [ ] Add RiskSummaryCard below basic info
- [ ] Add QuickActionsBar below risk summary
- [ ] Add RelatedItemsPreview below quick actions
- [ ] Handle loading state (show skeleton)
- [ ] Handle error state (show error message)
- [ ] Maintain existing functionality

### Styles for New Sections
- [ ] Open `/packages/frontend/src/pages/ComponentHierarchy.css`
- [ ] Add styles for .risk-summary-card
- [ ] Add styles for .quick-actions-bar
- [ ] Add styles for .related-items-preview
- [ ] Add responsive breakpoints
- [ ] Ensure consistent spacing with existing detail panel
- [ ] Add hover states for buttons
- [ ] Add transition animations

### Empty States & Placeholders
- [ ] Add empty state for "No risk data yet"
- [ ] Add empty state for "No failures affecting this component"
- [ ] Add empty state for "Not used in any stories yet"
- [ ] Show helpful messages with next steps
- [ ] Consider adding links to create failures/stories

### Loading & Error States
- [ ] Add skeleton loader for risk summary card
- [ ] Add skeleton loader for related items
- [ ] Show loading spinner on navigation
- [ ] Display error message if API fails
- [ ] Add retry button on error
- [ ] Handle timeout gracefully

## Phase 3: Testing

### Component Tests
- [ ] Create `/packages/frontend/src/__tests__/RiskSummaryCard.test.tsx`
- [ ] Test: Renders with risk data
- [ ] Test: Shows empty state when no data
- [ ] Test: Expand/collapse works
- [ ] Test: Displays state breakdown correctly
- [ ] Create tests for QuickActionsBar
- [ ] Test: Buttons navigate correctly
- [ ] Test: Buttons show correct counts
- [ ] Test: Buttons disabled when no data
- [ ] Create tests for RelatedItemsPreview
- [ ] Test: Shows top 3 failures
- [ ] Test: Shows "View all" link with correct count
- [ ] Test: Empty state when no failures
- [ ] Run component tests: `npm test RiskSummaryCard`

### Integration Tests
- [ ] Test full flow: Select component → View related data
- [ ] Test: Click "View Failures" navigates to C&E with filter
- [ ] Test: Click "View Risk Profile" navigates to dashboard
- [ ] Test: Navigation preserves component ID in URL
- [ ] Test: Back button returns to correct state
- [ ] Test: Related data refetches when switching components

### E2E Tests
- [ ] Create `/packages/FMEASTUDIO/tests/e2e/cross-linking.spec.ts`
- [ ] Test: Navigate to Component Hierarchy
- [ ] Test: Select component in tree
- [ ] Test: Risk summary card displays
- [ ] Test: Click "View Failures" button
- [ ] Test: Verify navigated to C&E page
- [ ] Test: Verify C&E page filtered by componentId
- [ ] Test: Navigate back to Component Hierarchy
- [ ] Test: Component still selected
- [ ] Run E2E tests: `npm run test:e2e`

### Validation Tests
- [ ] Test with component that has 0 failures
- [ ] Test with component that has 50+ failures (performance)
- [ ] Test with component that has very long name
- [ ] Test with component in 10+ states
- [ ] Test navigation with special characters in IDs
- [ ] Test URL param parsing edge cases

### Backward Compatibility Tests
- [ ] Test: Existing component tree still works
- [ ] Test: Add component functionality unchanged
- [ ] Test: Edit component functionality unchanged
- [ ] Test: Delete component functionality unchanged
- [ ] Test: No regressions in existing features
- [ ] Verify no console errors or warnings

### UI/UX Testing
- [ ] Test with component with no related data
- [ ] Test with component with all related data
- [ ] Test responsive design (detail panel width)
- [ ] Test long failure names (truncation)
- [ ] Test many states in risk breakdown (scrolling)
- [ ] Test color contrast (accessibility)

### Performance Testing
- [ ] Measure related data endpoint response time (< 200ms)
- [ ] Measure UI render time with large datasets
- [ ] Check for memory leaks when switching components
- [ ] Verify optimistic updates feel instant
- [ ] Test with 50+ failures (should still be fast)

### Cross-Browser Testing
- [ ] Chrome: Test all navigation flows
- [ ] Firefox: Test all navigation flows
- [ ] Safari: Test all navigation flows
- [ ] Edge: Test all navigation flows
- [ ] Verify emoji rendering in all browsers

## Documentation

- [ ] Add JSDoc to navigationHelpers functions
- [ ] Add PropTypes/interfaces to new components
- [ ] Document API endpoint in Swagger/OpenAPI
- [ ] Update Component Hierarchy user guide
- [ ] Add code comments for complex logic

## Code Review & Quality

- [ ] TypeScript type checking passes: `npm run typecheck`
- [ ] Linting passes: `npm run lint`
- [ ] Formatting applied: `npm run format`
- [ ] No console errors in browser
- [ ] No unused imports or variables
- [ ] Check bundle size impact (should be minimal)

## Next Steps

1. **Immediate:** Start Phase 1 - Add related data endpoint
2. **Then:** Build frontend components
3. **Then:** Test cross-linking navigation flows
4. **Finally:** Polish UI and user experience

## Completed Tasks Summary

[Tasks will be checked off as completed during implementation]

## Blockers

- **Soft Blocker:** Risk summary will show placeholder until Phase 3 (State-Based Risk) is implemented
- **Soft Blocker:** User stories preview will show empty until Phase 4 (User Stories) is implemented

## Notes & Discoveries

- Consider caching related data to avoid repeated queries
- URL params approach enables shareable filtered views
- Navigation helpers could be extracted to shared utils package
- May want to add breadcrumbs to show navigation path

---
**Last Updated:** 2025-11-06 16:45
**Progress:** 0/90 tasks completed (0%)
**Estimated Completion:** 4 hours (Week 1, after System States)
