# sow-224: ErrorPathsPage - Task Checklist

**Last Updated:** 2025-11-22
**Status:** Not Started

---

## Task Checklist

### Backend Tasks

- [ ] **Task 1:** Verify ErrorPath model in schema.prisma
  - Check model exists with all required fields
  - Confirm userStoryId foreign key relationship

- [ ] **Task 2:** Create errorPaths.service.ts
  - getAllErrorPaths(filters) function
  - getErrorPathById(id) function
  - updateErrorPath(id, data) function
  - deleteErrorPath(id) function

- [ ] **Task 3:** Create API routes in errorPaths.ts
  - GET /api/v1/error-paths (with search, filter)
  - GET /api/v1/error-paths/:id
  - PUT /api/v1/error-paths/:id
  - DELETE /api/v1/error-paths/:id

- [ ] **Task 4:** Test API endpoints with Postman/curl
  - Verify list returns all error paths
  - Verify search works
  - Verify severity filter works
  - Verify update works
  - Verify delete works

---

### Frontend Tasks

- [ ] **Task 5:** Create ErrorPathsPage.tsx skeleton
  - Page layout with header
  - Search bar component
  - Severity filter dropdown
  - Empty AG Grid

- [ ] **Task 6:** Configure AG Grid columns
  - User Story (with link)
  - Path Description
  - Severity (editable, 1-10)
  - Mitigation Notes (editable)
  - Actions (delete button)

- [ ] **Task 7:** Implement error paths grid with React Query
  - useErrorPaths hook
  - Loading state
  - Empty state
  - Error state

- [ ] **Task 8:** Implement search functionality
  - Debounced search input (300ms)
  - Filter error paths by description
  - Update URL params with search term

- [ ] **Task 9:** Implement severity filter
  - Dropdown: All, High (7-10), Medium (4-6), Low (1-3)
  - Filter error paths by selected range
  - Update URL params with severity

- [ ] **Task 10:** Implement row click navigation
  - Click error path row → navigate to UserStoriesPage
  - Pass userStoryId as route param
  - Show toast on navigation

- [ ] **Task 11:** Implement inline editing
  - Edit severity in grid (number input 1-10)
  - Edit mitigation notes (text area)
  - Auto-save on change (debounced)

- [ ] **Task 12:** Implement delete functionality
  - Delete button in Actions column
  - Confirmation dialog
  - Optimistic update in React Query

- [ ] **Task 13:** Create useErrorPaths.ts hook
  - React Query hook for fetching error paths
  - Search and filter params
  - Caching (5 min TTL)

- [ ] **Task 14:** Create API client in errorPaths.ts
  - fetchErrorPaths(filters)
  - fetchErrorPathById(id)
  - updateErrorPath(id, data)
  - deleteErrorPath(id)

---

### Integration Tasks

- [ ] **Task 15:** Add route to App.tsx
  - Path: /error-paths
  - Component: ErrorPathsPage

- [ ] **Task 16:** Add navigation link to sidebar/header
  - Under "User Stories" section
  - Label: "Error Paths"
  - Icon: Warning icon

- [ ] **Task 17:** Add "View All Error Paths" button to UserStoriesPage
  - Position: Header toolbar near flow editor
  - Navigate to /error-paths

---

### Testing Tasks

- [ ] **Task 18:** Write E2E test: Navigate to error paths page
  - Navigate to /error-paths
  - Verify error paths render
  - Verify count is > 0

- [ ] **Task 19:** Write E2E test: Search error paths
  - Type "timeout" in search
  - Verify filtered results
  - Verify non-matching error paths hidden

- [ ] **Task 20:** Write E2E test: Filter by severity
  - Select "High (7-10)" severity
  - Verify only high severity error paths shown
  - Select "All" → verify all error paths shown

- [ ] **Task 21:** Write E2E test: Click error path
  - Click error path row
  - Verify navigation to UserStoriesPage
  - Verify correct user story selected

- [ ] **Task 22:** Write E2E test: Edit severity
  - Click severity cell
  - Change value to 9
  - Verify update saved
  - Refresh page → verify persisted

- [ ] **Task 23:** Write E2E test: Delete error path
  - Click delete button
  - Confirm in dialog
  - Verify error path removed
  - Verify total count updated

---

### Polish Tasks

- [ ] **Task 24:** Style ErrorPathsPage.css
  - Grid responsive layout
  - Header toolbar styling
  - Empty state illustration

- [ ] **Task 25:** Add loading states
  - Skeleton rows while fetching
  - Spinner during updates
  - Disabled state during operations

- [ ] **Task 26:** Add error handling
  - API error toast messages
  - Retry failed requests
  - Validation errors in inline editing

- [ ] **Task 27:** Polish grid UX
  - Hover effects on rows
  - Severity badge colors (red/yellow/green)
  - Tooltip on hover (full description)

---

## Next Steps

1. Start with **Task 1-4** (Backend setup)
2. Test backend with Postman
3. Move to **Task 5-14** (Frontend components)
4. Integrate with **Task 15-17**
5. Test thoroughly with **Task 18-23**
6. Polish with **Task 24-27**

---

## Blockers

- None identified yet

---

## Notes

- Reference UserStoriesPage.tsx for error path creation workflow
- Reference CauseEffectPage.tsx for AG Grid inline editing
- Severity scale: 1-10 (same as FailureMode severity)
- Consider adding "Error Pattern Analysis" feature (P3 future)

---

**Task Completion:** 0/27 (0%)
**Estimated Time Remaining:** 2-4 hours
