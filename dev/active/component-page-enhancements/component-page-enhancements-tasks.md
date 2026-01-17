# Component Page Enhancements - Task Checklist

**Last Updated:** 2025-11-19

---

## SoW-200: Fix Edit + Inline Editing (3-4 hours)

### Setup
- [ ] Read existing ComponentHierarchyGrid.tsx
- [ ] Read ComponentForm.tsx (modal form)
- [ ] Read useComponents hooks
- [ ] **Investigate why edit is currently broken**

### Fix Existing Edit
- [ ] Debug handleEdit function in ComponentsPage.tsx
- [ ] Ensure editingComponent state is set correctly
- [ ] Verify ComponentForm receives the component data
- [ ] Fix any issues with form population

### Add Inline Editing
- [ ] Create EditableCell component for name field
- [ ] Add double-click handler to trigger edit mode
- [ ] Implement input field with focus management
- [ ] Add save on blur and Enter key
- [ ] Add cancel on Escape key
- [ ] Create dropdown components for type/status
- [ ] Wire up useUpdateComponent mutation
- [ ] Add optimistic update to avoid flicker
- [ ] Add error handling with rollback
- [ ] Add "Saving..." loading indicator

### Testing
- [ ] Test edit via modal (the fix)
- [ ] Test inline edit name flow
- [ ] Test dropdown selection
- [ ] Test cancel behavior
- [ ] Test error rollback

---

## SoW-201: Visual Tree + Drag-and-Drop (4-6 hours)

### State Management
- [ ] Create useTreeExpandState hook
- [ ] Implement localStorage persistence
- [ ] Add expand/collapse individual node
- [ ] Add expand all / collapse all functions
- [ ] Default: expand first level only

### Visual Design (Modern & Pretty)
- [ ] Add chevron icons for expand/collapse
- [ ] Design connector line CSS
- [ ] Add proper indentation
- [ ] Style hover states with shadow/highlight
- [ ] Add smooth expand/collapse animation
- [ ] Add card-like styling to nodes
- [ ] Subtle shadows and rounded corners

### Drag-and-Drop Reparenting
- [ ] Add drag source to tree nodes
- [ ] Add drop target indicators
- [ ] Implement visual feedback during drag
- [ ] Update parentId on drop
- [ ] Update backend with new parentId
- [ ] Recalculate depth for component and children
- [ ] Show drop preview (where it will land)
- [ ] Prevent invalid drops (drop on self, circular)

### Implementation
- [ ] Update TreeNode component with connectors
- [ ] Add chevron toggle button
- [ ] Add expand/collapse all buttons to toolbar
- [ ] Implement collapse animation

### Testing
- [ ] Test expand/collapse
- [ ] Test state persistence
- [ ] Test drag-and-drop reparenting
- [ ] Test with deep nesting
- [ ] Test invalid drop prevention

---

## SoW-202: Component Thumbnails (3-4 hours)

### Backend
- [ ] Add thumbnailId to Component schema
- [ ] Create Prisma migration
- [ ] Add thumbnail upload endpoint
- [ ] Add thumbnail delete endpoint
- [ ] Integrate with Attachment system
- [ ] Generate 64x64 thumbnail on upload

### Frontend - Upload
- [ ] Create ThumbnailUpload component
- [ ] Add file input with preview
- [ ] Add upload mutation hook
- [ ] Show upload progress
- [ ] Handle errors

### Frontend - Display
- [ ] Add thumbnail preview to tree nodes
- [ ] Add fallback icon by component type
- [ ] Create image modal viewer
- [ ] Add click-to-enlarge
- [ ] Add lazy loading

### Testing
- [ ] Test upload flow
- [ ] Test display in tree
- [ ] Test modal viewer
- [ ] Test fallback icons

---

## Next Steps

1. **Start with sow-200** - Fix the broken edit + add inline editing
2. Then sow-201 - Visual tree with drag-and-drop (biggest impact)
3. Finally sow-202 - Thumbnails for visual identity

---

## Blockers

- None currently

---

## Notes

- **Priority #1**: Fix the broken edit functionality - user can't even edit!
- Drag-and-drop is core to the experience - not a stretch goal
- Visual tree connectors can use pure CSS, no need for D3
- Thumbnail system can reuse existing Attachment infrastructure
- Keep it simple - just clear component definition, failure modes live elsewhere
