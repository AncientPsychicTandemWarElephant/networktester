# System State Thumbnails Feature

**Status:** Ready to implement
**Estimated Time:** 3-4 hours
**Priority:** P2 (Nice to have)

## Quick Start

This feature adds visual thumbnail support to SystemState nodes in the flowchart.

### Files Created

1. **system-state-thumbnails-plan.md** - Full implementation plan with phases
2. **system-state-thumbnails-context.md** - Technical context and architecture decisions
3. **system-state-thumbnails-tasks.md** - Detailed task checklist

### Implementation Order

1. **Phase 1:** Backend Storage (1-1.5h) - Save files, create Attachment records
2. **Phase 2:** Backend Retrieval (0.5-1h) - Include thumbnails in API responses
3. **Phase 3:** Frontend Display (1-1.5h) - Show thumbnails on flowchart nodes
4. **Phase 4:** Testing & Polish (0.5h) - Verify everything works

### Current Status

✅ **Already Done:**
- Database schema (SystemState.thumbnailId, Attachment table)
- Backend routes (POST/DELETE /api/system-states/:id/thumbnail)
- Frontend upload component (SystemStateThumbnailUpload.tsx)
- API client FormData support

❌ **Needs Implementation:**
- Backend service methods (uploadThumbnail, deleteThumbnail)
- Static file serving configuration
- Include Attachment in Prisma queries
- Display thumbnails on SystemStateNode

### Quick Commands

```bash
# Start implementing
cd /home/nicktrevean/PROJECTS/FMEASTUDIO

# Create uploads directory
mkdir -p packages/backend/uploads/thumbnails
echo '*' > packages/backend/uploads/.gitignore
echo '!.gitignore' >> packages/backend/uploads/.gitignore

# Test upload (after implementing Phase 1)
curl -F "file=@test.jpg" http://localhost:8001/api/system-states/{id}/thumbnail

# View uploaded files
ls -lah packages/backend/uploads/thumbnails/
```

### Success Criteria

- ✅ User can drag-and-drop image to upload
- ✅ Thumbnail appears on flowchart node
- ✅ Thumbnail persists across refreshes
- ✅ User can delete and replace thumbnail
- ✅ Works on network (10.0.0.22:8001)

### Next Steps

1. Read `system-state-thumbnails-plan.md` for full context
2. Follow tasks in `system-state-thumbnails-tasks.md`
3. Mark tasks complete as you go
4. Test after each phase

---

**Created:** 2025-11-21
**Location:** `/home/nicktrevean/dev/active/system-state-thumbnails/`
