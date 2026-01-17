# sow-241: Quick Navigation Sidebar

**SoW ID:** sow-241
**Wave:** 14.4 - Advanced Features
**Priority:** P2 (Medium)
**Estimated Effort:** 2-3 hours

---

## Executive Summary

Create a global collapsible sidebar for quick navigation. Shows recent entities, related entities, favorites, and quick search.

---

## Implementation Phases

### Phase 1: Sidebar Component (1 hour)
- Collapsible sidebar (Ctrl+B to toggle)
- Recent entities (last 10 viewed)
- Related to current entity
- Favorites/bookmarks
- Quick search (Ctrl+K)

### Phase 2: State Management (30 min)
- localStorage for recent entities
- localStorage for favorites
- Context API for current entity

### Phase 3: Keyboard Shortcuts (30 min)
- Ctrl+K: Focus search
- Ctrl+B: Toggle sidebar
- Esc: Close sidebar
- Arrow keys: Navigate results

### Phase 4: Testing (45 min)

---

## Success Criteria

- [ ] Sidebar slides out on all pages
- [ ] Shows last 10 viewed entities
- [ ] Shows related entities (context-aware)
- [ ] Quick search works (fuzzy)
- [ ] Favorites persist
- [ ] Keyboard shortcuts work
- [ ] E2E tests pass

---

## Files to Create

- `packages/frontend/src/components/QuickNavSidebar.tsx` (NEW)
- `packages/frontend/src/hooks/useQuickNav.ts` (NEW)
- `packages/frontend/src/contexts/QuickNavContext.tsx` (NEW)

---

## Estimated Timeline

**Total: 2-3 hours**
