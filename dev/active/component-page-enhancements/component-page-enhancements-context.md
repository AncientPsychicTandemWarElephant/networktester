# Component Page Enhancements - Technical Context

**Last Updated:** 2025-11-19

---

## Relevant File Paths

### Frontend Components
- `packages/frontend/src/components/components-mgmt/ComponentsPage.tsx` - Main page
- `packages/frontend/src/components/components-mgmt/ComponentHierarchyGrid.tsx` - Tree view
- `packages/frontend/src/components/components-mgmt/ComponentForm.tsx` - Create/edit form (investigate why edit is broken)

### Hooks
- `packages/frontend/src/hooks/useComponents.ts` - Component CRUD hooks
- `packages/frontend/src/hooks/useAttachments.ts` - Attachment upload hooks (if exists)

### Backend
- `packages/backend/src/routes/component.routes.ts` - Component API endpoints
- `packages/backend/src/services/component.service.ts` - Component business logic
- `packages/backend/prisma/schema.prisma` - Database schema

### Shared Types
- `packages/shared/src/types/index.ts` - Component type definitions
- `packages/shared/src/types/dtos.ts` - CreateComponentDTO, UpdateComponentDTO

---

## Architecture Decisions

### Why Fix Edit + Add Inline Editing?
- **Current state**: Edit button exists but is broken - user can't edit at all
- **First priority**: Fix the existing modal edit
- **Then enhance**: Add inline editing for speed
- **Decision**: Fix modal first, then add inline for name/type/status

### Why CSS Connector Lines Instead of D3/Canvas?
- **Simplicity**: CSS `::before`/`::after` pseudo-elements are sufficient
- **Performance**: No additional render cycles or canvas overhead
- **Maintainability**: Standard CSS, easy to theme
- **Decision**: Use CSS borders with proper positioning, avoid D3 complexity

### Why Drag-and-Drop for Reparenting?
- **User request**: "make it so i can drag and move them around"
- **Intuitive**: Standard tree interaction pattern
- **Powerful**: Quickly reorganize component structure
- **Decision**: Use HTML5 Drag and Drop API or react-dnd library

### Why Store Thumbnail as Attachment Reference?
- **Reuse existing system**: Attachment table already handles file storage
- **Flexibility**: Can add more attachments later without schema changes
- **Consistency**: Same upload flow as other attachments
- **Decision**: Add `thumbnailId` FK to Component, point to Attachment

### Why localStorage for Tree State?
- **No server round-trip**: Instant restore on page reload
- **User preference**: Expand state is personal, not shared
- **Simplicity**: No backend changes needed
- **Decision**: Store `{[componentId]: boolean}` in localStorage

---

## Database Schema Changes

### Component Model Update
```prisma
model Component {
  id                 String              @id @default(uuid())
  projectId          String
  componentName      String
  componentType      ComponentType
  description        String?
  verificationStatus VerificationStatus  @default(NOT_STARTED)
  parentId           String?
  depth              Int                 @default(0)

  // NEW: Thumbnail attachment
  thumbnailId        String?
  thumbnail          Attachment?         @relation(fields: [thumbnailId], references: [id])

  // Existing relations...
  parent             Component?          @relation("ComponentHierarchy", fields: [parentId], references: [id])
  children           Component[]         @relation("ComponentHierarchy")
  // ...
}
```

---

## API Contracts

### Existing Endpoints (will reuse)
```typescript
// Update component (for inline edits)
PATCH /api/components/:id
Body: { name?: string, type?: string, verificationStatus?: string }
Response: { success: true, data: Component }
```

### New Endpoints

```typescript
// Upload thumbnail
POST /api/components/:id/thumbnail
Content-Type: multipart/form-data
Body: { file: File }
Response: {
  success: true,
  data: {
    thumbnailId: string,
    thumbnailUrl: string
  }
}

// Remove thumbnail
DELETE /api/components/:id/thumbnail
Response: { success: true }
```

---

## Integration Points

### With Attachment System
- Use existing `POST /api/attachments` for file upload
- Store returned attachment ID in Component.thumbnailId
- Use existing file serving for thumbnail URLs

### With React Query Cache
- `useComponents` query key: `['components', projectId]`
- Invalidate on inline edit success
- Optimistic updates for immediate feedback

### With Toast Notifications
- Success: "Component updated", "Thumbnail uploaded"
- Error: "Failed to update component", "Upload failed"

---

## Component Type Icons (Fallback for No Thumbnail)

```typescript
const COMPONENT_TYPE_ICONS: Record<ComponentType, string> = {
  SYSTEM: '🏗️',      // Building/system
  SUBSYSTEM: '⚙️',   // Gear/mechanism
  COMPONENT: '🔧',   // Wrench/part
  PART: '📦',        // Package/item
}
```

---

## CSS Classes for Tree Connectors

```css
.tree-node {
  position: relative;
}

.tree-node::before {
  content: '';
  position: absolute;
  left: 12px;
  top: 0;
  height: 100%;
  border-left: 1px solid #e5e7eb;
}

.tree-node::after {
  content: '';
  position: absolute;
  left: 12px;
  top: 50%;
  width: 12px;
  border-top: 1px solid #e5e7eb;
}

.tree-node:last-child::before {
  height: 50%;
}
```

---

## State Management

### Tree Expand State
```typescript
// localStorage key
const TREE_STATE_KEY = 'fmea-component-tree-state'

// Type
type TreeExpandState = Record<string, boolean>

// Initial state: all collapsed or all expanded?
// Decision: Expand first level only by default
```

### Inline Edit State
```typescript
interface InlineEditState {
  editingId: string | null
  editingField: 'name' | 'type' | 'status' | null
  originalValue: string
}
```

---

## Performance Considerations

### Thumbnail Loading
- Generate 64x64 thumbnails server-side on upload
- Use `loading="lazy"` attribute on img tags
- Consider Intersection Observer for virtualized lists

### Large Trees
- If >100 components, implement virtualization
- Consider react-window or similar
- For now, rely on collapse to reduce visible nodes

### Inline Edit Debouncing
- Debounce save by 300ms after typing stops
- Show "Saving..." indicator
- No debounce for dropdown changes (instant save)

---

## Testing Notes

### Unit Tests Needed
- TreeNode expand/collapse
- Inline edit save/cancel
- Thumbnail upload flow
- Tree state persistence

### E2E Tests Needed
- Create component with thumbnail
- Inline edit name
- Expand/collapse tree
- Delete component with children warning

---

## Dependencies

### NPM Packages (already installed)
- `react-hot-toast` - Notifications
- `@tanstack/react-query` - Data fetching

### May Need
- `react-dropzone` - Drag-drop file upload (or use native input)
- Image resizing library for thumbnail generation (backend)

---

## Notes

- The ComponentHierarchyGrid already builds a tree structure, just needs visual connectors
- Attachment system exists from Phase 13S, reuse for thumbnails
- Drag-drop reparenting is core feature, not stretch goal
- Keep Components page simple - just clear component definition
- Failure modes and other complexity should live in visualizations/other tabs
