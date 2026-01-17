# Component Page Enhancements - Implementation Plan

## Executive Summary

Make the Components page **actually usable** with:
1. **Working edit functionality** - Currently broken, can't edit existing components
2. **Visual hierarchy tree** - Modern styling with drag-and-drop reparenting
3. **Thumbnail attachments** - Visual identity for each component

**Goal:** Clean, simple component definition. Failure modes and other complexity live elsewhere.

**Estimated Effort:** 10-14 hours across 3 SoWs

---

## Gap Analysis

### Current State
- Components display in flat tree with basic indentation
- **Edit button exists but doesn't work properly**
- No visual representation of parent-child relationships
- No way to attach images/thumbnails
- Basic tree with no expand/collapse
- No drag-and-drop to reorganize

### Pain Points
1. **Cannot edit existing components** - Core functionality broken
2. **Hierarchy not intuitive** - Simple indentation doesn't show connections
3. **No visual identity** - Can't quickly identify components
4. **Static structure** - Can't drag to reparent components

---

## Proposed Solutions

### Feature 1: Working Edit Functionality (sow-200)
**Problem:** Cannot edit existing components at all
**Solution:** Fix edit functionality + add inline editing

- Fix existing edit modal (currently broken)
- Add double-click to edit name inline
- Dropdown for type/status changes
- Save on blur or Enter, cancel on Escape
- Optimistic updates with rollback on error

### Feature 2: Visual Hierarchy Tree with Drag-and-Drop (sow-201)
**Problem:** Relationships not clear, can't reorganize
**Solution:** Modern visual tree with drag-and-drop

- Collapsible/expandable nodes (click chevron)
- Visual connector lines between parent/child
- **Drag-and-drop to reparent components**
- Modern, pretty styling (shadows, smooth animations)
- Expand all / Collapse all buttons
- Remember expanded state in localStorage

### Feature 3: Component Thumbnails (sow-202)
**Problem:** No visual identification
**Solution:** Image attachments with preview

- Upload thumbnail per component (JPG, PNG, WebP)
- Display small preview in tree view
- Click to enlarge in modal
- Store in existing Attachment system
- Fallback icon by component type

---

## Implementation Phases

### Phase 1: Fix Edit + Inline Editing (sow-200) - 3-4 hours
1. **Fix the existing edit modal** (currently broken)
2. Add inline editing infrastructure
3. Implement editable name cell (double-click)
4. Add type/status dropdowns
5. Wire up mutation hooks with optimistic updates

### Phase 2: Visual Tree + Drag-and-Drop (sow-201) - 4-6 hours
1. Add collapse/expand state management
2. Implement visual connector lines (CSS)
3. Modern styling (shadows, hover effects, animations)
4. **Drag-and-drop to reparent components**
5. Add expand/collapse all controls
6. Persist state to localStorage

### Phase 3: Thumbnails (sow-202) - 3-4 hours
1. Extend Component model for thumbnailId
2. Add upload endpoint/hook
3. Create thumbnail preview component
4. Implement image modal viewer
5. Add fallback icons by type

---

## Technical Considerations

### Database Changes
```prisma
model Component {
  // Existing fields...
  thumbnailId  String?
  thumbnail    Attachment? @relation(fields: [thumbnailId], references: [id])
}
```

### API Endpoints
- `PATCH /api/components/:id` - Already exists, will use for inline edits
- `PATCH /api/components/:id` - Also use for parentId change (drag-drop reparent)
- `POST /api/components/:id/thumbnail` - New endpoint for thumbnail upload
- `DELETE /api/components/:id/thumbnail` - Remove thumbnail

### Frontend State
- Tree expanded state: `Map<string, boolean>` in localStorage
- Inline edit state: Local useState per cell
- Drag-and-drop state: HTML5 Drag and Drop or react-dnd
- Thumbnail upload: React Query mutation

### Performance
- Lazy load thumbnails (intersection observer)
- Virtualize large trees (>100 components)
- Debounce inline edit saves

### UI/UX Design Principles
- **Modern styling**: Subtle shadows, smooth transitions, hover effects
- **Visual hierarchy**: Clear connector lines, proper indentation
- **Intuitive drag-drop**: Clear drop targets, drag preview

---

## Success Criteria

- [ ] **Can actually edit existing components** (currently broken!)
- [ ] Can edit component name by double-clicking in tree
- [ ] Can change type/status via dropdown in tree
- [ ] **Can drag components to reparent them**
- [ ] Tree nodes can be collapsed/expanded
- [ ] Visual connector lines show hierarchy clearly
- [ ] Tree looks modern and pretty (shadows, animations)
- [ ] Can upload and view component thumbnail
- [ ] Thumbnail shows in tree view
- [ ] All edits optimistically update UI
- [ ] Errors show toast and rollback changes

---

## Dependencies

- Existing Attachment system (from Phase 13S)
- useComponents hook (already implemented)
- Backend PATCH endpoint (already exists)

---

## Risks & Mitigations

| Risk | Mitigation |
|------|------------|
| Inline edit conflicts with selection | Use double-click to edit, single-click to select |
| Drag-drop complexity | Use HTML5 Drag and Drop (native) or proven library (react-dnd) |
| Large thumbnails slow page | Generate 64x64 thumbnails on upload, lazy load |
| Deep nesting hard to read | Max depth indicator, auto-collapse deep nodes |

---

## Timeline

| SoW | Feature | Effort | Priority |
|-----|---------|--------|----------|
| sow-200 | Fix Edit + Inline Editing | 3-4h | P0 |
| sow-201 | Visual Tree + Drag-and-Drop | 4-6h | P0 |
| sow-202 | Component Thumbnails | 3-4h | P1 |

**Total: 10-14 hours**

Recommended execution order: sow-200 → sow-201 → sow-202

---

## What's NOT in Scope

Based on user feedback, these features belong in other parts of the app:
- Linked failure modes display → Visualizations tab
- Detailed component info → Detail panel can remain basic
- BOM import → Not needed
