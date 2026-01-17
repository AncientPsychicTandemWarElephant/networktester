# System State Thumbnails - Task Checklist

**Last Updated:** 2025-11-21 11:20 UTC
**Status:** Ready to start Phase 1

## Phase 1: Backend Storage (1-1.5 hours)

### Task 1.1: Create uploads directory
- [ ] Create `/packages/backend/uploads/thumbnails/` directory
- [ ] Add `.gitkeep` file to preserve directory in git
- [ ] Add `/uploads/*` to `.gitignore` (keep uploaded files out of git)

### Task 1.2: Verify/Update multer middleware
- [ ] Read `packages/backend/src/middleware/upload.middleware.ts`
- [ ] Verify `diskStorage` configuration (destination, filename)
- [ ] Verify file validation (MIME types, size limit)
- [ ] Verify UUID-based filename generation
- [ ] Test: Upload file via curl/Postman to verify middleware works

### Task 1.3: Implement uploadThumbnail service method
**File:** `packages/backend/src/services/systemStates.service.ts` (may need to create)

- [ ] Create service file if it doesn't exist
- [ ] Implement `uploadThumbnail(stateId: string, file: Express.Multer.File)`
  - [ ] Create Attachment record in database
  - [ ] Generate full URL (`http://BASE_URL/uploads/thumbnails/${filename}`)
  - [ ] Update SystemState.thumbnailId foreign key
  - [ ] Return `{ thumbnailId, thumbnailUrl }`
- [ ] Add error handling (file not found, state not found, etc.)

### Task 1.4: Configure static file serving
**File:** `packages/backend/src/index.ts`

- [ ] Add `app.use('/uploads', express.static('uploads'))` middleware
- [ ] Add CORS headers for `/uploads` route (allow 10.0.0.22 access)
- [ ] Test: Access `http://localhost:8001/uploads/thumbnails/test.jpg` (should serve file)

### Task 1.5: Implement deleteThumbnail service method
**File:** `packages/backend/src/services/systemStates.service.ts`

- [ ] Implement `deleteThumbnail(stateId: string)`
  - [ ] Find SystemState and get thumbnailId
  - [ ] Soft delete Attachment record (set deletedAt)
  - [ ] Set SystemState.thumbnailId to null
  - [ ] Optionally: Delete physical file from disk (or keep for audit)
- [ ] Return success response

### Task 1.6: Test Phase 1
- [ ] Test upload via curl/Postman:
  ```bash
  curl -F "file=@test.jpg" http://localhost:8001/api/system-states/{id}/thumbnail
  ```
- [ ] Verify Attachment record created in database
- [ ] Verify SystemState.thumbnailId updated
- [ ] Verify file exists in `/uploads/thumbnails/`
- [ ] Verify file accessible via `http://localhost:8001/uploads/thumbnails/{filename}`
- [ ] Test delete endpoint
- [ ] Verify Attachment soft deleted
- [ ] Verify SystemState.thumbnailId set to null

---

## Phase 2: Backend Retrieval (30 mins - 1 hour)

### Task 2.1: Update Prisma queries to include Attachment
**File:** `packages/backend/src/services/systemStates.service.ts`

- [ ] Add `include: { Attachment: { select: { ... } } }` to all queries
- [ ] Update `findUnique` queries (single state)
- [ ] Update `findMany` queries (list states)
- [ ] Update `create` queries (shouldn't include thumbnail initially)
- [ ] Update `update` queries (preserve thumbnail)

### Task 2.2: Map Attachment to response format
**File:** `packages/backend/src/services/systemStates.service.ts`

- [ ] Create helper function `mapStateToResponse(state)`
- [ ] Map `state.Attachment` to `thumbnail` field:
  ```typescript
  thumbnail: state.Attachment ? {
    id: state.Attachment.id,
    filename: state.Attachment.filename,
    url: state.Attachment.url,
  } : null
  ```
- [ ] Apply mapping to all service methods

### Task 2.3: Update TypeScript types
**File:** `packages/shared/src/types/systemStates.types.ts`

- [ ] Add `thumbnail` field to `SystemStateResponse`:
  ```typescript
  thumbnail?: {
    id: string;
    filename: string;
    url: string;
  } | null;
  ```
- [ ] Verify types compile (`pnpm typecheck`)

### Task 2.4: Test Phase 2
- [ ] Upload thumbnail via curl/Postman
- [ ] GET `/api/system-states/{id}` → Verify response includes `thumbnail` object
- [ ] GET `/api/system-states?projectId={id}` → Verify all states include thumbnails
- [ ] Delete thumbnail
- [ ] GET state again → Verify `thumbnail: null`

---

## Phase 3: Frontend Display (1-1.5 hours)

### Task 3.1: Update SystemStateNode to display thumbnail
**File:** `packages/frontend/src/components/system-states/SystemStateNode.tsx`

- [ ] Extract `thumbnail` from `state.thumbnail`
- [ ] Add thumbnail image at top of node:
  ```typescript
  {thumbnail && (
    <img
      src={thumbnail.url}
      alt={state.name}
      style={{
        width: '100%',
        height: 80,
        objectFit: 'cover',
        borderRadius: '12px 12px 0 0',
      }}
      onError={(e) => {
        e.currentTarget.style.display = 'none'; // Hide if load fails
      }}
    />
  )}
  ```
- [ ] Adjust node layout to accommodate thumbnail
- [ ] Test: Verify thumbnail displays correctly on flowchart

### Task 3.2: Update SystemStateModal to show current thumbnail
**File:** `packages/frontend/src/components/system-states/SystemStateModal.tsx`

- [ ] Pass `currentThumbnail` prop to `SystemStateThumbnailUpload`:
  ```typescript
  <SystemStateThumbnailUpload
    systemStateId={state.id}
    currentThumbnail={state.thumbnail}
  />
  ```
- [ ] Verify modal shows thumbnail preview
- [ ] Test upload, delete, re-upload flows

### Task 3.3: Update SystemStateThumbnailUpload component
**File:** `packages/frontend/src/components/system-states/SystemStateThumbnailUpload.tsx`

- [ ] Verify `currentThumbnail` prop handling
- [ ] Show thumbnail preview when `currentThumbnail` exists
- [ ] Show upload area when `currentThumbnail` is null
- [ ] Handle upload success: refresh React Query cache
- [ ] Handle delete success: refresh React Query cache

### Task 3.4: Update useSystemStates hook
**File:** `packages/frontend/src/hooks/useSystemStates.ts`

- [ ] Verify `useUploadSystemStateThumbnail` invalidates correct queries
- [ ] Verify `useDeleteSystemStateThumbnail` invalidates correct queries
- [ ] Add optimistic updates (optional):
  ```typescript
  onSuccess: (data, variables) => {
    queryClient.setQueryData(['system-states', variables.systemStateId], (old) => ({
      ...old,
      thumbnail: data
    }));
  }
  ```

### Task 3.5: Test Phase 3
- [ ] Open SystemStateModal
- [ ] Upload thumbnail image
- [ ] Verify thumbnail appears in modal preview
- [ ] Close and reopen modal → Thumbnail should persist
- [ ] Verify thumbnail appears on flowchart node
- [ ] Delete thumbnail → Verify it disappears from node
- [ ] Refresh page → Verify thumbnail persists (or absence persists)

---

## Phase 4: Testing & Polish (30 mins)

### Task 4.1: Test various image formats
- [ ] Upload JPG (1MB) → Should work
- [ ] Upload PNG (3MB) → Should work
- [ ] Upload WebP (2MB) → Should work
- [ ] Upload GIF → Should fail with error message
- [ ] Upload PDF → Should fail with error message
- [ ] Upload 10MB JPG → Should fail with "File too large" error

### Task 4.2: Test display scenarios
- [ ] Node with thumbnail → Should show image
- [ ] Node without thumbnail → Should show normal card
- [ ] Square image (1:1) → Should display correctly
- [ ] Portrait image (3:4) → Should crop to fit
- [ ] Landscape image (16:9) → Should crop to fit
- [ ] Very large image (5000x5000) → Should load and display

### Task 4.3: Test network access
- [ ] Access frontend from network (http://10.0.0.22:4001)
- [ ] Upload thumbnail
- [ ] Verify thumbnail URL uses network IP (10.0.0.22:8001)
- [ ] Verify thumbnail loads correctly
- [ ] Test on different device on same network

### Task 4.4: Error handling
- [ ] Disconnect network → Verify graceful failure
- [ ] Delete file from disk manually → Verify node doesn't crash
- [ ] Upload while backend is down → Verify error message
- [ ] Concurrent uploads → Verify no race conditions

### Task 4.5: Polish
- [ ] Add loading spinner during upload
- [ ] Add success toast on upload
- [ ] Add error toast on failure
- [ ] Adjust node styling with thumbnail vs without
- [ ] Ensure thumbnail doesn't break node layout
- [ ] Test with 5+ states with different thumbnails

---

## Next Steps

After completing all tasks:
1. [ ] Mark feature as complete
2. [ ] Move dev-docs to `/dev/completed/`
3. [ ] Add feature to changelog
4. [ ] Consider future enhancements (image optimization, cropping, etc.)

---

## Blockers

None currently. All prerequisites are in place:
- ✅ Database schema exists
- ✅ Backend routes exist
- ✅ Frontend upload component exists
- ✅ FormData handling fixed
- ✅ Multer middleware configured

---

## Notes

- Remember to test on network (10.0.0.22) not just localhost
- CORS must allow network access to `/uploads` directory
- File size limit is 5MB (configurable in multer middleware)
- Thumbnails use soft deletes (can be restored if needed)
- Original uploaded files are kept (no optimization yet)

**Last Updated:** 2025-11-21 11:20 UTC
