# Cross-Linking Navigation - Tasks

## Phase 1: Global Search Infrastructure

### Backend Search Service
- [ ] Create `/packages/backend/src/services/search.service.ts`
- [ ] Implement `globalSearch(query: string, filters?)` method
- [ ] Search Components table (name, description)
- [ ] Search Failures table (name, description, cause, effect)
- [ ] Search SystemStates table (name, description)
- [ ] Search UserStories table (title, description)
- [ ] Add full-text search indexes (PostgreSQL)
- [ ] Rank results by relevance
- [ ] Limit results per entity type

### Backend Search Routes
- [ ] Create `/packages/backend/src/routes/search.routes.ts`
- [ ] Implement GET `/api/search` route
- [ ] Add query validation
- [ ] Register route in `/packages/backend/src/index.ts`

### Backend Testing
- [ ] Create `/packages/backend/src/__tests__/search.test.ts`
- [ ] Test: Search finds components
- [ ] Test: Search finds failures
- [ ] Test: Search finds states
- [ ] Test: Search finds stories
- [ ] Test: Search handles no results
- [ ] Test: Search handles special characters
- [ ] Run tests: `npm test search.test.ts`

### Frontend Global Search Component
- [ ] Create `/packages/frontend/src/components/GlobalSearch.tsx`
- [ ] Add search input in app header
- [ ] Implement debounced search (300ms delay)
- [ ] Display results dropdown (grouped by entity type)
- [ ] Add keyboard navigation (arrow keys, Enter)
- [ ] Add keyboard shortcut (Cmd+K / Ctrl+K to focus)
- [ ] Highlight search term in results
- [ ] Click result → Navigate to detail view
- [ ] Add "No results found" message
- [ ] Add loading spinner

### Search Hooks
- [ ] Create `/packages/frontend/src/hooks/useSearch.ts`
- [ ] Implement `useGlobalSearch(query)` hook
- [ ] Debounce search input
- [ ] Cache recent searches (React Query)

## Phase 2: Navigation Patterns & URL State

### Breadcrumbs Component
- [ ] Create `/packages/frontend/src/components/Breadcrumbs.tsx`
- [ ] Generate breadcrumbs from current route
- [ ] Show: Home > Tab Name > Entity Name
- [ ] Add click handler (navigate to breadcrumb level)
- [ ] Add to app layout (below header)
- [ ] Style breadcrumbs (chevrons, hover states)

### Navigation Helpers Enhancement
- [ ] Open `/packages/frontend/src/utils/navigationHelpers.ts`
- [ ] Add `navigateWithFilters(path, filters, navigate)` helper
- [ ] Add `buildURLWithParams(path, params)` helper
- [ ] Add `parseFiltersFromURL()` helper
- [ ] Add `navigateBack(navigate, fallbackPath)` helper
- [ ] Add TypeScript types for all helpers

### URL State Management
- [ ] Add `useURLFilters()` custom hook
- [ ] Read filters from URL search params
- [ ] Write filters to URL search params
- [ ] Sync filters with component state
- [ ] Preserve filters on navigation

### Recently Viewed Items
- [ ] Create `/packages/frontend/src/hooks/useRecentlyViewed.ts`
- [ ] Track viewed items (localStorage)
- [ ] Store: entity type, id, name, timestamp
- [ ] Limit to 20 recent items
- [ ] Add `addRecentItem(type, id, name)` function
- [ ] Add `getRecentItems()` function
- [ ] Display recent items in global search dropdown (if empty query)

### Quick Navigation Shortcuts
- [ ] Add keyboard shortcuts component
- [ ] Cmd+1 → Component Hierarchy
- [ ] Cmd+2 → System States
- [ ] Cmd+3 → Cause & Effect
- [ ] Cmd+4 → User Stories
- [ ] Cmd+5 → Risk Dashboard
- [ ] Cmd+6 → Visualizations
- [ ] Show shortcuts in help modal (Cmd+?)

## Phase 3: Related Items Panels

### Related Items Component
- [ ] Create `/packages/frontend/src/components/RelatedItemsPanel.tsx`
- [ ] Create reusable panel component
- [ ] Add sections: Failures, Stories, Components, States
- [ ] Show top 3-5 items per section
- [ ] Add "View all (N) →" link
- [ ] Click item → Navigate to detail
- [ ] Handle empty state (no related items)

### Add to Component Detail
- [ ] Open ComponentDetailPanel component
- [ ] Add "Related Failures" section (top 3 by RPN)
- [ ] Add "Related Stories" section (top 3 by usage)
- [ ] Add "Risk Summary" section (by state)
- [ ] Add "Quick Actions" section (navigation buttons)
- [ ] Fetch related data from `/api/components/:id/related` (already implemented)

### Add to Failure Detail
- [ ] Open FailureDetailPanel component
- [ ] Add "Affected Components" section (list with links)
- [ ] Add "State Overrides" section (top 3 by RPN)
- [ ] Add "Off-Ramps" section (which steps reference this failure)
- [ ] Add "Quick Actions" (View in Matrix, View Dashboard)

### Add to State Detail
- [ ] Create StateDetailPanel component (if not exists)
- [ ] Add "Operational Steps" section (which steps use this state)
- [ ] Add "Risk Overrides" section (failures with overrides in this state)
- [ ] Add "Stories" section (which stories use this state)
- [ ] Add "Quick Actions" (View Dashboard, View Visualizations)

### Add to Story Detail
- [ ] Open StoryDetailPanel component
- [ ] Add "Components Used" section (from steps)
- [ ] Add "Failures Referenced" section (from off-ramps)
- [ ] Add "States Used" section (from steps)
- [ ] Add "Quick Actions" (View Flow, View Components)

## Phase 4: Testing & Polish

### Component Testing
- [ ] Create `/packages/frontend/src/__tests__/GlobalSearch.test.tsx`
- [ ] Test: Search renders
- [ ] Test: Typing triggers search
- [ ] Test: Results display correctly
- [ ] Test: Keyboard navigation works
- [ ] Test: Click result navigates
- [ ] Create `/packages/frontend/src/__tests__/Breadcrumbs.test.tsx`
- [ ] Test: Breadcrumbs render
- [ ] Test: Breadcrumbs update on navigation
- [ ] Test: Click breadcrumb navigates
- [ ] Run tests: `npm test`

### Integration Testing
- [ ] Test: Filter propagation (Component → C&E)
- [ ] Test: Filter propagation (Failure → Dashboard)
- [ ] Test: Filter propagation (State → Stories)
- [ ] Test: Breadcrumb accuracy across tabs
- [ ] Test: Recently viewed items persist
- [ ] Test: URL params persist on refresh

### E2E Testing
- [ ] Create `/packages/FMEASTUDIO/tests/e2e/navigation.spec.ts`
- [ ] Test: Global search finds entities
- [ ] Test: Navigate from component to failures (filtered)
- [ ] Test: Breadcrumbs show correct path
- [ ] Test: Back button preserves filters
- [ ] Test: Recently viewed items work
- [ ] Test: Keyboard shortcuts work
- [ ] Run E2E: `npm run test:e2e`

### Navigation Flow Testing
- [ ] Test flow: Component → Failures → Failure Detail → Back
- [ ] Test flow: Dashboard → Critical Failure → Component → Stories
- [ ] Test flow: Search → Component → Risk Summary → Heatmap
- [ ] Test filter preservation throughout flows
- [ ] Test breadcrumbs accuracy throughout flows

### Accessibility Audit
- [ ] Keyboard navigation works for search
- [ ] Focus management on navigation
- [ ] Screen reader announces search results
- [ ] Breadcrumbs keyboard accessible
- [ ] Skip to content link works

### Performance Testing
- [ ] Search completes in < 500ms
- [ ] Navigation feels instant (optimistic updates)
- [ ] URL param updates don't flicker
- [ ] Recently viewed loads quickly

### Cross-Browser Testing
- [ ] Chrome: Test all navigation flows
- [ ] Firefox: Test all navigation flows
- [ ] Safari: Test all navigation flows
- [ ] Edge: Test all navigation flows

## Documentation

- [ ] Create user guide: "Navigating FMEASTUDIO"
- [ ] Document keyboard shortcuts
- [ ] Document URL param conventions
- [ ] Document search syntax

## Code Review & Quality

- [ ] TypeScript type checking passes
- [ ] Linting passes
- [ ] Formatting applied
- [ ] No console errors
- [ ] Check bundle size impact

## Next Steps

1. **Immediate:** Build global search backend
2. **Then:** Build search UI and breadcrumbs
3. **Then:** Add related items panels
4. **Finally:** Test navigation flows

## Completed Tasks Summary

[Tasks will be checked off during implementation]

## Blockers

- **Hard Blocker:** Must complete all previous phases

## Notes

- Consider fuzzy search for better UX
- URL params convention: camelCase (e.g., `componentId`, `failureId`)
- Search indexing may need optimization for large datasets
- Related items queries could be cached

---
**Last Updated:** 2025-11-06 18:00
**Progress:** 0/80 tasks completed (0%)
**Estimated Completion:** 6-8 hours (Week 6)
