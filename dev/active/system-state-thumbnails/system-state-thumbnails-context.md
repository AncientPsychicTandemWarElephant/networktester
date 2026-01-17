# System State Thumbnails - Technical Context

**Last Updated:** 2025-11-21

## Relevant File Paths

### Backend
- `packages/backend/src/routes/system-states.routes.ts` - Routes with thumbnail endpoints (lines 200-253)
- `packages/backend/src/services/systemStates.service.ts` - Service layer (MISSING - needs creation)
- `packages/backend/src/middleware/upload.middleware.ts` - Multer config for file uploads
- `packages/backend/src/index.ts` - Express app (needs static file middleware)
- `packages/backend/prisma/schema.prisma` - SystemState and Attachment models
- `packages/backend/uploads/thumbnails/` - Storage directory (CREATE)

### Frontend
- `packages/frontend/src/components/system-states/SystemStateNode.tsx` - Flowchart node display
- `packages/frontend/src/components/system-states/SystemStateModal.tsx` - Edit modal
- `packages/frontend/src/components/system-states/SystemStateThumbnailUpload.tsx` - Upload component
- `packages/frontend/src/hooks/useSystemStates.ts` - API hooks (lines 104-142)
- `packages/frontend/src/api/client.ts` - HTTP client (FormData support added)

### Shared
- `packages/shared/src/types/systemStates.types.ts` - TypeScript types (needs thumbnail field)

## Architecture Decisions

### Why Local File Storage?
**Decision:** Store uploaded files in `/uploads/thumbnails/` directory on disk

**Rationale:**
1. **Simple** - No cloud dependencies, no S3 setup, no auth
2. **Fast** - Local disk I/O faster than database BLOBs
3. **Backup-friendly** - Include `/uploads` in backup strategy
4. **Single-user** - No multi-tenancy concerns
5. **Network-accessible** - Works fine with `0.0.0.0` binding

**Alternatives Considered:**
- Database BLOBs - Rejected (slower, bloats database)
- Cloud storage (S3/Azure) - Rejected (overkill for single-user)

### Why Not Image Optimization?
**Decision:** Store original uploaded images without resizing

**Rationale:**
1. **Network is fast** - 10.0.0.22 network speeds are good enough
2. **Storage is cheap** - 5MB limit × 100 states = 500MB max (trivial)
3. **Simplicity** - No sharp dependency, no processing pipeline
4. **Future-proof** - Can add optimization later without breaking changes

**Note:** If performance becomes an issue, add sharp library to generate 128x128 and 256x256 thumbnails on upload.

### Filename Strategy
**Decision:** Use UUID for filename, preserve extension

```typescript
const uniqueFilename = `${uuidv4()}.${extension}`;
// Example: a1b2c3d4-e5f6-7890-abcd-ef1234567890.jpg
```

**Rationale:**
1. **Collision-free** - UUIDs guarantee uniqueness
2. **Security** - No user-controlled filenames (prevents path traversal)
3. **Simple** - No need to sanitize or validate filenames
4. **Extension preserved** - Needed for MIME type detection

### URL Generation Strategy
**Decision:** Generate absolute URLs with API base URL

```typescript
const thumbnailUrl = `${API_BASE_URL.replace('/api', '')}/uploads/thumbnails/${filename}`;
// Localhost: http://localhost:8001/uploads/thumbnails/abc.jpg
// Network:   http://10.0.0.22:8001/uploads/thumbnails/abc.jpg
```

**Rationale:**
1. **Network-accessible** - Works from any device on LAN
2. **Auto-detects** - Frontend already detects localhost vs network
3. **Future-proof** - Can switch to CDN later by changing URL generation

## Database Schema

### SystemState Model
```prisma
model SystemState {
  id           String      @id @default(uuid())
  name         String
  // ... other fields ...
  thumbnailId  String?     // Foreign key to Attachment
  Attachment   Attachment? @relation(fields: [thumbnailId], references: [id])
}
```

### Attachment Model
```prisma
model Attachment {
  id              String   @id @default(uuid())
  filename        String   // Original filename (user upload)
  storedFilename  String   // UUID-based filename on disk
  filesize        Int      // Bytes
  mimetype        String   // image/jpeg, image/png, etc.
  url             String   // Full URL to file
  entityType      String   // "SystemState", "Component", etc.
  entityId        String   // Foreign key to SystemState.id
  createdAt       DateTime @default(now())
  deletedAt       DateTime? // Soft delete
}
```

**Note:** Check actual schema in `prisma/schema.prisma` - fields may differ

## API Response Format

### SystemStateResponse (Current)
```typescript
{
  id: string;
  name: string;
  description: string | null;
  colorCode: string | null;
  // ... other fields ...
  positionX: number | null;
  positionY: number | null;
  // thumbnailId: string | null;  // EXISTS in DB, NOT in response
  // thumbnail: { ... };           // MISSING - needs to be added
}
```

### SystemStateResponse (Target)
```typescript
{
  id: string;
  name: string;
  // ... other fields ...
  thumbnail: {
    id: string;
    filename: string;  // Original name (for display)
    url: string;       // Full URL to access image
  } | null;
}
```

## Multer Configuration

Current configuration (verify in `upload.middleware.ts`):
```typescript
const storage = multer.diskStorage({
  destination: './uploads/thumbnails/',
  filename: (req, file, cb) => {
    const ext = path.extname(file.originalname);
    const filename = `${uuidv4()}${ext}`;
    cb(null, filename);
  }
});

const upload = multer({
  storage,
  limits: { fileSize: 5 * 1024 * 1024 }, // 5MB
  fileFilter: (req, file, cb) => {
    const allowedTypes = ['image/jpeg', 'image/png', 'image/webp'];
    if (allowedTypes.includes(file.mimetype)) {
      cb(null, true);
    } else {
      cb(new Error('Invalid file type'));
    }
  }
});
```

## Integration Points

### 1. Frontend → Backend Upload
```typescript
// Frontend: useSystemStates.ts
const formData = new FormData();
formData.append('file', file);

const response = await api.post(`/system-states/${id}/thumbnail`, formData);
// API client now handles FormData correctly (multipart/form-data)
```

### 2. Backend → Disk Storage
```typescript
// Backend: systemStates.service.ts (TO BE IMPLEMENTED)
async uploadThumbnail(stateId: string, file: Express.Multer.File) {
  // 1. Create Attachment record
  const attachment = await prisma.attachment.create({
    data: {
      filename: file.originalname,
      storedFilename: file.filename,
      filesize: file.size,
      mimetype: file.mimetype,
      url: `${BASE_URL}/uploads/thumbnails/${file.filename}`,
      entityType: 'SystemState',
      entityId: stateId,
    }
  });

  // 2. Update SystemState.thumbnailId
  await prisma.systemState.update({
    where: { id: stateId },
    data: { thumbnailId: attachment.id }
  });

  return {
    thumbnailId: attachment.id,
    thumbnailUrl: attachment.url
  };
}
```

### 3. Backend → Frontend Response
```typescript
// Backend: Include Attachment in query
const state = await prisma.systemState.findUnique({
  where: { id },
  include: {
    Attachment: {
      select: {
        id: true,
        filename: true,
        url: true,
      }
    }
  }
});

// Map to response format
return {
  ...state,
  thumbnail: state.Attachment || null
};
```

### 4. Frontend → Node Display
```typescript
// Frontend: SystemStateNode.tsx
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
  />
)}
```

## Dependencies

Already Installed:
- `multer` - File upload middleware
- `uuid` - Unique ID generation
- `express` - Static file serving (built-in)

No New Dependencies Needed! ✅

## Error Handling Strategy

### Upload Errors
- **File too large** → 400 "File must be less than 5MB"
- **Invalid type** → 400 "Only JPG, PNG, WebP allowed"
- **No file** → 400 "No file uploaded"
- **Disk full** → 500 "Failed to save file"

### Retrieval Errors
- **File not found** → Return null thumbnail, don't crash
- **Invalid URL** → Frontend shows placeholder image
- **Network error** → Retry with exponential backoff

### Delete Errors
- **Already deleted** → Return success (idempotent)
- **File locked** → Log warning, soft delete record anyway

## Testing Strategy

### Manual Testing Checklist
1. Upload JPG (1MB) → Should work
2. Upload PNG (3MB) → Should work
3. Upload WebP (2MB) → Should work
4. Upload GIF → Should fail (not supported)
5. Upload 10MB JPG → Should fail (too large)
6. Upload, then delete → Should remove from node
7. Upload, delete, re-upload → Should work
8. Refresh page → Thumbnail should persist
9. Access from 10.0.0.22 → Thumbnail should load
10. Multiple states with different thumbnails → All should display

### Automated Testing (Future)
- E2E test with Playwright
- Upload mock image file
- Verify thumbnail appears on node
- Verify thumbnail persists after refresh

## Known Limitations

1. **No image optimization** - Stores original size
2. **No CDN** - Direct file serving from Express
3. **No progress indicator** - Just spinner (file size limited to 5MB)
4. **No cropping** - User must crop before upload
5. **No preview before upload** - Shows immediately after selection

All limitations are acceptable for single-user MVP.

## Future Enhancements

1. **Image optimization** - Generate 128x128 thumbnails with sharp
2. **Drag-and-drop reordering** - Visual thumbnail gallery
3. **Bulk upload** - Upload thumbnails for multiple states
4. **Image cropping** - Built-in crop tool
5. **Cloud storage** - S3/Azure support for production deployment

## Last Updated: 2025-11-21

Context created after fixing FormData handling in API client. Ready for backend implementation.
