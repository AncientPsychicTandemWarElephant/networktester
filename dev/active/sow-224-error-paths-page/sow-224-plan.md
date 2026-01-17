# sow-224: ErrorPathsPage Implementation Plan

**SoW ID:** sow-224
**Wave:** 14.1 - Missing Pages
**Priority:** P2 (Medium)
**Estimated Effort:** 2-4 hours
**Dependencies:** None

---

## Executive Summary

Create a standalone page for managing user story error paths. Currently, error paths are embedded within the UserStoriesPage flow editor, making it difficult to view/manage all error paths across the entire system.

**User Story:**
As a FMEA engineer, I want to view and manage all error paths across all user stories in one place, so that I can identify common error patterns, ensure coverage of failure scenarios, and link error paths to mitigations.

---

## Implementation Phases

### Phase 1: Backend API (1 hour)

**Tasks:**
1. Verify `ErrorPath` model in schema
2. Create `errorPaths.service.ts` with filtering
3. Create API routes `/api/v1/error-paths`
   - GET /api/v1/error-paths (list all, with filters)
   - GET /api/v1/error-paths/:id (get one)
   - PUT /api/v1/error-paths/:id (update)
   - DELETE /api/v1/error-paths/:id (delete)

**API Response Example:**
```typescript
interface ErrorPath {
  id: string;
  userStoryId: string;
  pathDescription: string;
  severity: number; // 1-10
  mitigationNotes?: string;
  createdAt: Date;
  userStory: {
    id: string;
    title: string;
    acceptanceCriteria: string;
  };
}
```

---

### Phase 2: Frontend Grid (1 hour)

**Tasks:**
1. Create `ErrorPathsPage.tsx` with AG Grid
2. Add columns: UserStory, PathDescription, Severity, Mitigation
3. Implement search and filter
4. Add detail panel for viewing/editing

**UI Layout:**
```
┌─────────────────────────────────────────────────┐
│  Error Paths                                    │
│  ┌─────────────┐  ┌──────────────┐             │
│  │ Search...   │  │ Severity ▼   │  [Export]   │
│  └─────────────┘  └──────────────┘             │
├─────────────────────────────────────────────────┤
│ User Story        │ Error Path      │ Severity │
├───────────────────┼─────────────────┼──────────┤
│ Login Flow        │ Invalid creds   │ 8        │
│ Checkout          │ Payment timeout │ 9        │
│ Registration      │ Email taken     │ 6        │
│ ... (more rows)                                 │
└─────────────────────────────────────────────────┘
```

---

### Phase 3: Visualization (Optional - 30 min)

**Tasks:**
1. Add mini flow diagram in detail panel
2. Use D3.js to show error path in context
3. Highlight error node in red

**Note:** Can skip if time is limited - visualization can be added later.

---

### Phase 4: Navigation Integration (30 min)

**Tasks:**
1. Add route: `/error-paths`
2. Add navigation link in sidebar
3. Link ErrorPathsPage ↔ UserStoriesPage
4. Add "View All Error Paths" button on UserStoriesPage

**Navigation Flow:**
```
UserStoriesPage
  → "View All Error Paths" button
  → ErrorPathsPage
  → Click row → navigate to UserStoriesPage with that story selected
```

---

## Success Criteria

- [ ] ErrorPathsPage renders with all error paths
- [ ] Filter by user story, severity works
- [ ] Click error path → navigates to UserStoriesPage
- [ ] Edit error path details (severity, mitigation notes)
- [ ] Delete error path with confirmation
- [ ] Export to CSV works
- [ ] Page loads in < 1s with 100+ error paths

---

## Files to Create/Modify

**Backend:**
- `packages/backend/src/services/errorPaths.service.ts` (NEW)
- `packages/backend/src/routes/errorPaths.ts` (NEW)

**Frontend:**
- `packages/frontend/src/pages/ErrorPathsPage.tsx` (NEW)
- `packages/frontend/src/pages/ErrorPathsPage.css` (NEW)
- `packages/frontend/src/hooks/useErrorPaths.ts` (NEW)
- `packages/frontend/src/api/errorPaths.ts` (NEW)

**Modified:**
- `packages/frontend/src/App.tsx` (add route)
- `packages/frontend/src/pages/UserStoriesPage.tsx` (add "View All Error Paths" button)

---

## Technical Considerations

**Database:**
- ErrorPath model already exists
- Fields: userStoryId, pathDescription, severity, mitigationNotes

**AG Grid:**
- Use existing AG Grid setup from other pages
- Enable inline editing for severity and mitigation notes
- Row click → navigate to UserStoriesPage

**Performance:**
- Paginate if > 1000 error paths
- Use React Query caching (5 min TTL)

**Accessibility:**
- Keyboard navigation
- ARIA labels
- Screen reader support

---

## Estimated Timeline

- **Phase 1:** Backend (1h)
- **Phase 2:** Frontend grid (1h)
- **Phase 3:** Visualization (optional, 30min)
- **Phase 4:** Navigation (30min)

**Total: 2-4 hours**

---

**Note:** This is an optional enhancement (P2). ErrorPath functionality exists within UserStoriesPage flow editor. This creates a standalone management view for power users who want to analyze error patterns across all user stories.
