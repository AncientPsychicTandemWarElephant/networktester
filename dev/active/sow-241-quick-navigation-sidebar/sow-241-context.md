# sow-241: Quick Navigation Sidebar - Context

**Last Updated:** 2025-11-22

---

## Relevant File Paths

- `/packages/frontend/src/components/QuickNavSidebar.tsx` (NEW)
- `/packages/frontend/src/hooks/useQuickNav.ts` (NEW)
- `/packages/frontend/src/contexts/QuickNavContext.tsx` (NEW)
- `/packages/frontend/src/App.tsx` (add sidebar globally)

---

## localStorage Schema

```typescript
// Recent entities
localStorage.setItem('fmea-recent-entities', JSON.stringify([
  { id: '123', type: 'component', name: 'Engine', viewedAt: Date },
  // ... max 10 entities
]));

// Favorites
localStorage.setItem('fmea-favorites', JSON.stringify([
  { id: '456', type: 'requirement', name: 'REQ-001' },
]));
```

---

## Keyboard Shortcuts

- **Ctrl+K:** Open search, focus input
- **Ctrl+B:** Toggle sidebar
- **Esc:** Close sidebar/search
- **Arrow Up/Down:** Navigate results
- **Enter:** Navigate to selected entity

---

**Last Updated:** 2025-11-22
