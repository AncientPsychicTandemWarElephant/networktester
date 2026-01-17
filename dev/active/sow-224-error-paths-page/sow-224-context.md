# sow-224: ErrorPathsPage - Context

**Last Updated:** 2025-11-22
**Status:** Ready for Implementation

---

## Relevant File Paths

**Database:**
- `/packages/backend/prisma/schema.prisma` - ErrorPath model exists

**Existing Similar Pages (Reference):**
- `/packages/frontend/src/pages/UserStoriesPage.tsx` - Error paths currently embedded here
- `/packages/frontend/src/pages/CauseEffectPage.tsx` - Similar grid layout
- `/packages/frontend/src/pages/MitigationsPage.tsx` - Reference for mitigation linking

**Services to Create:**
- `/packages/backend/src/services/errorPaths.service.ts`
- `/packages/backend/src/routes/errorPaths.ts`

---

## Architecture Decisions

### Why Separate from UserStoriesPage?

**Decision:** Create standalone ErrorPathsPage instead of keeping embedded in flow editor

**Rationale:**
- UserStoriesPage flow editor focuses on happy path + error branches
- Error path management across ALL stories requires different view
- Allows filtering, sorting, bulk operations on error paths
- Enables pattern identification (common error scenarios)
- Avoids cluttering flow editor with management features

**Use Cases:**
- View all timeout errors across system
- Find error paths with severity > 8
- Link error paths to mitigations
- Export error paths for documentation

---

### ErrorPath vs FailureMode Relationship

**Decision:** Keep ErrorPath separate from FailureMode/CauseEffect

**Rationale:**
- ErrorPath = software/user interaction errors (user stories)
- FailureMode = hardware/component failures (FMEA analysis)
- Different severity scales, different contexts
- Error paths focus on UX/software robustness
- Failure modes focus on physical system reliability

**Future Enhancement:** Could link ErrorPath → FailureMode for hybrid analysis

---

### Visualization Strategy

**Decision:** Optional mini flow diagram in detail panel

**Rationale:**
- Main ErrorPathsPage is grid-based (fast, scalable)
- Flow diagram useful for single error path context
- Can skip visualization in initial implementation (P2)
- D3.js already available from Phase 11

**Flow:**
```
User clicks error path row
  → Detail panel opens
  → Shows: UserStory context + error path description
  → Optional: Mini flow diagram highlighting error branch
```

---

## Database Schema

**Existing Model (Verified):**
```prisma
model ErrorPath {
  id                 String   @id @default(uuid())
  userStoryId        String
  pathDescription    String
  severity           Int      // 1-10 (10 = critical)
  mitigationNotes    String?
  createdAt          DateTime @default(now())
  updatedAt          DateTime @updatedAt

  userStory          UserStory @relation(fields: [userStoryId], references: [id])
}
```

**No migrations needed** - model already exists!

---

## API Contracts

### GET /api/v1/error-paths

**Query Params:**
- `userStoryId`: string (optional) - Filter by user story
- `minSeverity`: number (optional) - Filter by min severity
- `search`: string (optional) - Search path description

**Response:**
```typescript
{
  errorPaths: ErrorPath[];
  total: number;
}
```

---

### PUT /api/v1/error-paths/:id

**Request Body:**
```typescript
{
  severity?: number;
  mitigationNotes?: string;
}
```

**Response:**
```typescript
{
  errorPath: ErrorPath;
}
```

---

## Integration Points

### UserStoriesPage Integration

**Add button:**
```tsx
<button onClick={() => navigate('/error-paths')}>
  View All Error Paths
</button>
```

**Position:** Near flow editor, in header toolbar

---

### Navigation

**Routes:**
- `/error-paths` → ErrorPathsPage

**Sidebar:**
- Add under "User Stories" section
- Icon: Warning/Error icon

---

## Dependencies

**npm packages:**
- None (use existing Material-UI, AG Grid, React Query)

**Internal:**
- `useUserStories` hook (for user story names)

---

## Performance Considerations

**Large Error Path Lists:**
- Use React Query caching (5 min TTL)
- Server-side pagination if > 1000 error paths
- Debounce search (300ms)

**Grid Performance:**
- AG Grid handles 10,000+ rows efficiently
- Virtual scrolling enabled by default
- Row grouping by user story if needed

---

## Testing Strategy

**E2E Tests (Playwright):**
1. Navigate to ErrorPathsPage
2. Verify all error paths displayed
3. Filter by severity → verify results
4. Search for "timeout" → verify results
5. Click error path → verify navigation to UserStoriesPage
6. Edit severity → verify update
7. Delete error path → verify removed

**Unit Tests:**
- ErrorPath service CRUD operations
- Search/filter logic

---

## Notes

- ErrorPath model already exists (created in Phase 10)
- Error paths are currently created/managed via UserStoriesPage flow editor
- This page provides aggregate view across all user stories
- Consider adding "Error Pattern Analysis" feature in future (P3)

---

**Last Updated:** 2025-11-22
