# System State Thumbnails - Implementation Plan

## Executive Summary

Add visual thumbnail support to SystemState nodes in the flowchart, allowing users to upload images that appear on the node cards. This enhances visual recognition and makes complex flowcharts easier to navigate.

**Estimated Time:** 3-4 hours
**Priority:** P2 (Nice to have, improves UX)
**Status:** Partially Implemented (API exists, needs completion)

## Current State Analysis

### What Exists ✅
1. **Database Schema** - `SystemState.thumbnailId` field exists, references `Attachment` table
2. **Backend Routes** - Upload and delete endpoints exist (`POST/DELETE /api/system-states/:id/thumbnail`)
3. **Frontend Upload Component** - `SystemStateThumbnailUpload.tsx` component with drag-and-drop
4. **API Client Fix** - FormData handling corrected (multipart/form-data support)

### What's Broken/Missing ❌
1. **Backend Service** - Upload handler doesn't save attachment record or update SystemState
2. **Thumbnail Retrieval** - API responses don't include thumbnail/Attachment data
3. **Node Display** - SystemStateNode doesn't show thumbnails
4. **URL Generation** - No static file serving for uploaded images

## Implementation Phases

### Phase 1: Backend Storage (1-1.5 hours)

**Goal:** Store uploaded files and create Attachment records

**Tasks:**
1. Implement `uploadThumbnail` service method
   - Save file to disk (`/uploads/thumbnails/{uuid}.{ext}`)
   - Create Attachment record with file metadata
   - Update SystemState.thumbnailId foreign key
   - Return thumbnail URL and ID

2. Configure static file serving
   - Add Express static middleware for `/uploads` directory
   - Set correct MIME types and caching headers
   - Add CORS headers for network access

3. Implement `deleteThumbnail` service method
   - Soft delete Attachment record
   - Set SystemState.thumbnailId to null
   - Optionally delete file from disk (or keep for audit)

**Files to Modify:**
- `packages/backend/src/services/systemStates.service.ts` (create if missing)
- `packages/backend/src/index.ts` (add static file middleware)
- `packages/backend/src/middleware/upload.middleware.ts` (verify multer config)

### Phase 2: Backend Retrieval (30 mins - 1 hour)

**Goal:** Include thumbnail data in API responses

**Tasks:**
1. Update Prisma queries to include Attachment relation
   ```typescript
   include: {
     Attachment: {
       select: {
         id: true,
         filename: true,
         filesize: true,
         mimetype: true,
         url: true,
       }
     }
   }
   ```

2. Map Attachment to flat response format
   ```typescript
   thumbnail: state.Attachment ? {
     id: state.Attachment.id,
     filename: state.Attachment.filename,
     url: state.Attachment.url,
   } : null
   ```

**Files to Modify:**
- `packages/backend/src/services/systemStates.service.ts`
- `packages/shared/src/types/systemStates.types.ts` (add thumbnail field to response type)

### Phase 3: Frontend Display (1-1.5 hours)

**Goal:** Show thumbnails on flowchart nodes

**Tasks:**
1. Update SystemStateNode to display thumbnail
   - Show thumbnail as background or top image
   - Handle missing thumbnails gracefully
   - Ensure proper aspect ratio (128x128 or responsive)
   - Add subtle border/shadow for polish

2. Update SystemStateModal to show current thumbnail
   - Pass thumbnail data to SystemStateThumbnailUpload component
   - Show thumbnail preview in modal
   - Handle delete and re-upload flows

3. Add loading states
   - Show spinner during upload
   - Show placeholder while loading
   - Handle upload errors gracefully

**Files to Modify:**
- `packages/frontend/src/components/system-states/SystemStateNode.tsx`
- `packages/frontend/src/components/system-states/SystemStateModal.tsx`
- `packages/frontend/src/components/system-states/SystemStateThumbnailUpload.tsx`
- `packages/shared/src/types/systemStates.types.ts`

### Phase 4: Testing & Polish (30 mins)

**Goal:** Ensure reliable operation

**Tasks:**
1. Test upload/delete flows
   - Upload various image formats (JPG, PNG, WebP)
   - Test 5MB size limit
   - Verify file validation
   - Test delete and re-upload

2. Test display scenarios
   - Node with thumbnail
   - Node without thumbnail
   - Thumbnail aspect ratios (square, portrait, landscape)
   - Network images (10.0.0.22:8001)

3. Error handling
   - Network failures
   - Invalid file types
   - Oversized files
   - Missing files on disk

## Technical Considerations

### File Storage Strategy
- **Option A (Recommended):** Store in `/uploads/thumbnails/` directory
  - Simple, fast, no external dependencies
  - Works for single-user, network-accessible setup
  - Backup included with database backups

- **Option B:** Store in database as BLOB
  - Simpler deployment, no file management
  - Increases database size
  - Slower performance for large images

**Decision:** Option A (local file storage)

### URL Generation
```typescript
const thumbnailUrl = `${API_BASE_URL.replace('/api', '')}/uploads/thumbnails/${filename}`;
// Example: http://10.0.0.22:8001/uploads/thumbnails/abc-123.jpg
```

### Image Optimization
- **Current:** Store original uploaded file
- **Future Enhancement:** Generate thumbnails (128x128, 256x256) using sharp library
- **Not Needed Now:** Single-user app, network is fast, storage is cheap

### Security Considerations
- Validate file types (image/jpeg, image/png, image/webp)
- Validate file size (max 5MB)
- Sanitize filenames (use UUID, keep extension)
- No user-controlled paths (prevent directory traversal)

## Success Criteria

- [ ] User can upload image via drag-and-drop or file picker
- [ ] Thumbnail appears on SystemStateNode in flowchart
- [ ] Thumbnail persists across page refreshes
- [ ] User can delete and replace thumbnail
- [ ] Thumbnail works on network (10.0.0.22:8001)
- [ ] Invalid files show clear error messages
- [ ] Multiple system states can have different thumbnails

## API Contract

### Upload Thumbnail
```
POST /api/system-states/:id/thumbnail
Content-Type: multipart/form-data

Body: { file: File }

Response: {
  success: true,
  data: {
    thumbnailId: "uuid-here",
    thumbnailUrl: "http://10.0.0.22:8001/uploads/thumbnails/uuid.jpg"
  }
}
```

### Delete Thumbnail
```
DELETE /api/system-states/:id/thumbnail

Response: {
  success: true,
  message: "Thumbnail deleted successfully"
}
```

### Get System State (includes thumbnail)
```
GET /api/system-states/:id

Response: {
  success: true,
  data: {
    id: "uuid",
    name: "State Name",
    ...
    thumbnail: {
      id: "uuid",
      filename: "original-name.jpg",
      url: "http://10.0.0.22:8001/uploads/thumbnails/uuid.jpg"
    } | null
  }
}
```

## Dependencies

- **multer** - Already installed (file upload middleware)
- **uuid** - Already installed (filename generation)
- **Express static** - Built-in (file serving)
- **sharp** (Optional) - Image optimization (future enhancement)

## Rollout Plan

1. **Phase 1-2:** Backend implementation (test with curl/Postman)
2. **Phase 3:** Frontend implementation (test in browser)
3. **Phase 4:** End-to-end testing and polish
4. **Deploy:** No deployment needed (localhost/network only)

## Estimated Timeline

```
Phase 1: Backend Storage          1.0-1.5 hours
Phase 2: Backend Retrieval        0.5-1.0 hours
Phase 3: Frontend Display         1.0-1.5 hours
Phase 4: Testing & Polish         0.5 hours
-------------------------------------------
Total:                            3-4.5 hours
```

## Notes

- This is a **P2 feature** - nice to have but not critical
- Database schema and routes already exist (saves 1-2 hours)
- Single-user app simplifies auth and permissions
- Network-accessible (10.0.0.22) requires CORS and static file config
