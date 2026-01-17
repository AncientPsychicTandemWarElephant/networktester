# SoW-172: Context & Technical Details

**Last Updated:** 2025-11-25

---

## Quick Reference

**SoW:** sow-172
**Feature:** Integrate BulkEntityLinkModal into Pages
**Priority:** P1 (High)
**Files to Modify:** 18 pages + 1 new hook
**Estimated:** 6-8 hours

---

## Critical Context

### The Discovery

**What happened:** User reported they can see "no links" in the side panel but have no way to create links.

**Root cause analysis:**
1. `BulkEntityLinkModal` was built in Wave 11 (sow-214) and Wave 15.4 (sow-267)
2. Modal has complete functionality: search, multi-select, batch linking
3. Backend API (`createBulkLinks`) is fully implemented and tested
4. **BUT:** Modal was never imported or used in any pages
5. `RelatedEntitiesPanel` only displays links (read-only)
6. No "Add Link" or "Link [Entity]" button exists anywhere

**Impact:** ~40 user workflows are blocked (cannot link components to failures, failures to requirements, etc.)

---

## Architecture Decisions

### Why This Wasn't Integrated

**Historical context:**
- **Wave 11 (sow-214):** Created `BulkEntityLinkModal` as reusable component
- **Wave 15.4 (sow-267):** Enhanced modal with search and multi-select
- **Integration step:** Was planned but never executed

**Likely reason:** Different SoWs handled different parts:
- Backend team: Built bulk linking API
- Component team: Built `BulkEntityLinkModal` in isolation
- Page team: Built pages with `RelatedEntitiesPanel` (read-only)
- **Integration team:** Never assigned this task

### Decision: Use Existing Modal (No Changes)

**Why not modify `BulkEntityLinkModal`?**
- ✅ Already feature-complete (search, multi-select, batch operations)
- ✅ Already tested in isolation
- ✅ Follows existing design patterns
- ✅ 100% code reuse

**What we're adding:**
- Buttons to trigger modal
- Modal state management in each page
- React Query cache invalidation after linking

---

## Relevant File Paths

### Component to Integrate (DO NOT MODIFY)
```
packages/frontend/src/components/BulkEntityLinkModal.tsx
```
**What it does:**
- Multi-select checkbox list
- Live search filtering
- Batch link creation via API
- Success/error handling with toasts
- Loading states

**Props:**
```typescript
interface BulkEntityLinkModalProps {
  isOpen: boolean;
  onClose: () => void;
  sourceEntityType: EntityType;
  sourceEntityIds: string[];
  targetEntityType: EntityType;
  onSuccess?: () => void;
}
```

---

### Display Component (DO NOT MODIFY)
```
packages/frontend/src/components/RelatedEntitiesPanel.tsx
```
**What it does:**
- Displays linked entities (read-only)
- Shows entity cards with name, description, status
- Pagination support
- Empty state message
- Uses React Query to fetch related entities

**Props:**
```typescript
interface RelatedEntitiesPanelProps {
  sourceEntityType: EntityType;
  sourceEntityId: string;
  targetEntityType: EntityType;
  title: string;
  maxItems?: number;
  emptyMessage?: string;
}
```

---

### Pages to Modify (18 total)

**High Priority (P0-P1):**
```
packages/frontend/src/pages/CauseEffectPage.tsx
packages/frontend/src/pages/RequirementsPage.tsx
packages/frontend/src/pages/MitigationsPage.tsx
packages/frontend/src/pages/UserStoriesPage.tsx
packages/frontend/src/pages/ComponentsPage.tsx
packages/frontend/src/components/requirements/RequirementsManager.tsx
```

**Medium Priority (P2):**
```
packages/frontend/src/pages/ScenariosPage.tsx
packages/frontend/src/pages/SystemStatesPage.tsx
packages/frontend/src/components/dcp/DCPManager.tsx
packages/frontend/src/pages/CommissioningBoard.tsx
```

**Low Priority (P3):**
```
packages/frontend/src/pages/TemplateManager.tsx
packages/frontend/src/pages/BaselineManager.tsx
```

---

### New File to Create
```
packages/frontend/src/hooks/useEntityLinkModal.ts
```
**Purpose:** Reusable modal state management
**Exports:**
- `useEntityLinkModal()` hook
- Returns: `{ modalState, openModal, closeModal }`

---

## API Functions (DO NOT MODIFY)

### Bulk Links API
```
packages/frontend/src/api/bulk-links.ts
```

**Key functions:**
```typescript
// Fetch available entities to link
fetchAvailableEntities(
  sourceType: EntityType,
  targetType: EntityType,
  projectId?: string
): Promise<AvailableEntity[]>

// Create bulk links
createBulkLinks(
  sourceType: EntityType,
  sourceIds: string[],
  targetType: EntityType,
  targetIds: string[]
): Promise<BulkOperationResult>

// Get relationship type (for display)
getRelationshipType(
  sourceType: EntityType,
  targetType: EntityType
): string
```

**Supported entity types:**
```typescript
type EntityType =
  | 'component'
  | 'testPlan'
  | 'requirement'
  | 'failureMode'
  | 'userStory'
  | 'commissioning'
  | 'mitigation'
  | 'scenario'
  | 'dcp'
  | 'systemState'
  | 'template'
  | 'baseline'
```

---

## Integration Points by Page

### 1. CauseEffectPage.tsx (P0 - HIGHEST PRIORITY)

**Current usage of `RelatedEntitiesPanel`:** Lines 646-707
```typescript
// Related Components section (lines 646-667)
<RelatedEntitiesPanel
  sourceEntityType="failureMode"
  sourceEntityId={selectedFailureMode.id}
  targetEntityType="component"
  title=""
  maxItems={10}
  emptyMessage="No components linked to this failure mode"
/>

// Related Requirements section (lines 681-702)
<RelatedEntitiesPanel
  sourceEntityType="failureMode"
  sourceEntityId={selectedFailureMode.id}
  targetEntityType="requirement"
  title=""
  maxItems={10}
  emptyMessage="No requirements linked to this failure mode"
/>
```

**What to add:**
1. Import `BulkEntityLinkModal`
2. Add modal state: `const [linkModal, setLinkModal] = useState({ type: null, isOpen: false })`
3. Add "Link Components" button before first panel (line ~650)
4. Add "Link Requirements" button before second panel (line ~685)
5. Add modal component at end of JSX with conditional rendering
6. Handle modal open/close
7. Refetch panels after successful linking

**Button placement:**
```tsx
{expandedSections.components && (
  <div className="accordion-content">
    {/* NEW: Add this button */}
    <button
      onClick={() => setLinkModal({ type: 'component', isOpen: true })}
      className="btn btn-secondary btn-sm mb-2"
      disabled={!selectedFailureMode}
    >
      + Link Components
    </button>

    {/* Existing panel */}
    <RelatedEntitiesPanel ... />
  </div>
)}
```

---

### 2. RequirementsPage.tsx (P1)

**Current usage:** Lines TBD (need to analyze)
**Link types needed:**
- Link Failure Modes (failureMode)
- Link Components (component)

---

### 3. MitigationsPage.tsx (P1)

**Current usage:** Lines TBD
**Link types needed:**
- Link Failure Modes (failureMode)

---

### 4. UserStoriesPage.tsx (P1)

**Current usage:** Lines TBD
**Link types needed:**
- Link Components (component)
- Link Failure Modes (failureMode)

---

### 5. ComponentsPage.tsx (P1)

**Current usage:** Lines TBD
**Link types needed:**
- Link Test Plans (testPlan)
- Link Requirements (requirement)

---

## Technical Patterns

### Pattern A: Modal State Hook (Recommended)

**Create reusable hook:**
```typescript
// hooks/useEntityLinkModal.ts
import { useState, useCallback } from 'react';
import { EntityType } from '../api/bulk-links';

interface ModalState {
  targetType: EntityType | null;
  isOpen: boolean;
}

export function useEntityLinkModal() {
  const [modalState, setModalState] = useState<ModalState>({
    targetType: null,
    isOpen: false,
  });

  const openModal = useCallback((targetType: EntityType) => {
    setModalState({ targetType, isOpen: true });
  }, []);

  const closeModal = useCallback(() => {
    setModalState({ targetType: null, isOpen: false });
  }, []);

  return { modalState, openModal, closeModal };
}
```

**Usage in pages:**
```typescript
// Inside CauseEffectPage component
const { modalState, openModal, closeModal } = useEntityLinkModal();

// Button click handler
<button onClick={() => openModal('component')}>
  + Link Components
</button>

// Modal rendering
{modalState.isOpen && modalState.targetType && selectedFailureMode && (
  <BulkEntityLinkModal
    isOpen={true}
    onClose={closeModal}
    sourceEntityType="failureMode"
    sourceEntityIds={[selectedFailureMode.id]}
    targetEntityType={modalState.targetType}
    onSuccess={() => {
      refetchRelatedComponents();
      closeModal();
    }}
  />
)}
```

---

### Pattern B: React Query Cache Invalidation

**Problem:** After creating links, `RelatedEntitiesPanel` doesn't automatically refresh

**Solution:** Call `refetch()` on the panel's query

**Implementation:**
```typescript
// In CauseEffectPage, if using React Query
const { data: relatedComponents, refetch: refetchComponents } = useQuery(
  ['relatedEntities', selectedFailureMode?.id, 'component'],
  () => fetchRelatedEntities(...)
);

// In modal onSuccess callback
onSuccess={() => {
  refetchComponents(); // ← Refresh the panel
  closeModal();
  toast.success('Links created successfully');
}}
```

**Alternative:** Use `queryClient.invalidateQueries()`
```typescript
const queryClient = useQueryClient();

onSuccess={() => {
  queryClient.invalidateQueries(['relatedEntities']);
  closeModal();
}}
```

---

## Database Schema (Reference Only)

**Entity linking is handled via join tables in the backend:**

```prisma
// Examples of link tables (already exist)
model ComponentFailureLink {
  id           String      @id @default(cuid())
  componentId  String
  failureModeId String
  component    Component   @relation(...)
  failureMode  CauseEffect @relation(...)
  createdAt    DateTime    @default(now())
}

model FailureRequirementLink {
  id             String      @id @default(cuid())
  failureModeId  String
  requirementId  String
  failureMode    CauseEffect @relation(...)
  requirement    Requirement @relation(...)
  createdAt      DateTime    @default(now())
}
```

**We don't touch the backend - all APIs are ready**

---

## Common Pitfalls

### Pitfall 1: Modal doesn't open
**Cause:** `isOpen` prop not set to `true` or conditional rendering wrong
**Fix:** Use `{modalState.isOpen && <BulkEntityLinkModal isOpen={true} ... />}`

### Pitfall 2: Panel doesn't refresh
**Cause:** Forgot to call `refetch()` or `invalidateQueries()` in `onSuccess`
**Fix:** Add refetch call in modal's `onSuccess` callback

### Pitfall 3: Button enabled when no entity selected
**Cause:** Button not disabled when `selectedEntity` is null
**Fix:** `disabled={!selectedFailureMode}`

### Pitfall 4: TypeScript errors on entity types
**Cause:** Entity type mismatch between source and target
**Fix:** Use correct `EntityType` values from `bulk-links.ts`

### Pitfall 5: Duplicate links created
**Cause:** Backend doesn't prevent duplicates
**Fix:** Backend already handles this - returns 409 Conflict, modal shows error toast

---

## Testing Notes

### Manual Test Cases

**Test 1: Happy Path**
1. Navigate to Cause & Effect page
2. Create a failure mode (or select existing)
3. Click "Link Components" button
4. Modal opens with component list
5. Search for "Motor" → list filters
6. Select 2 components
7. Click "Create Links" button
8. Success toast appears
9. Modal closes
10. Panel refreshes and shows 2 linked components

**Test 2: Empty State**
1. Navigate to Cause & Effect page
2. Create failure mode with no existing links
3. Panel shows "No components linked to this failure mode"
4. Click "Link Components" button
5. Link components
6. Panel now shows linked components (empty state gone)

**Test 3: Error Handling**
1. Kill backend API (stop server)
2. Try to create links
3. Error toast appears: "Failed to create links"
4. Modal stays open (doesn't close on error)

**Test 4: Duplicate Links**
1. Create links between FM-001 and C-001
2. Try to link FM-001 to C-001 again
3. Backend returns 409 Conflict
4. Error toast appears: "Some links already exist"

---

## Dependencies & Blockers

### ✅ No Blockers
All dependencies are complete:
- ✅ `BulkEntityLinkModal` component (Wave 11, Wave 15.4)
- ✅ Backend bulk linking API (Phase 8-11)
- ✅ `RelatedEntitiesPanel` component (Phase 8)
- ✅ React Query setup in all pages
- ✅ Toast notification system

### External Libraries Used
- `@tanstack/react-query` - Data fetching and cache management
- `react-hot-toast` - Toast notifications
- React hooks (useState, useCallback, useMemo)

---

## Performance Considerations

### Minimal Impact ✅
- **Bundle size:** No new dependencies (100% code reuse)
- **Rendering:** Modal only renders when open (conditional)
- **Network:** API calls only when user clicks "Create Links"
- **React Query cache:** Standard invalidation pattern

### Optimization Opportunities
- Could add debouncing to search in modal (already implemented)
- Could add virtual scrolling for 1000+ entities (not needed for MVP)

---

## Accessibility Considerations

### Requirements (WCAG AA)
- [ ] Buttons have aria-label: `aria-label="Link components to this failure mode"`
- [ ] Modal has aria-modal: Already in `BulkEntityLinkModal`
- [ ] Focus trap in modal: Already implemented
- [ ] Esc key closes modal: Already implemented
- [ ] Keyboard navigation: Tab through checkboxes
- [ ] Screen reader announces: "X components selected"

**Most accessibility is already handled by `BulkEntityLinkModal`**

---

## UI/UX Decisions

### Button Styling
**Decision:** Use existing button classes for consistency
```tsx
className="btn btn-secondary btn-sm mb-2"
```

**Alternatives considered:**
- Icon-only button (❌ not accessible)
- Floating action button (❌ not in design system)
- Dropdown menu (❌ too complex)

### Button Text
**Format:** `+ Link [Target Entity Type]`
**Examples:**
- "+ Link Components"
- "+ Link Requirements"
- "+ Link Failure Modes"

**Why this format:**
- Clear action (Link)
- Clear target (what you're linking to)
- Consistent with existing "+" prefix for create actions

### Button Placement
**Decision:** Before `RelatedEntitiesPanel`, inside accordion content

**Why:**
- Visible immediately when accordion expands
- Associated with the panel it affects
- Standard pattern for "Add to list" actions

---

## Code Style Guidelines

### Import Order
```typescript
// 1. React
import React, { useState, useCallback } from 'react';

// 2. Third-party
import { useQuery, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';

// 3. Components
import { BulkEntityLinkModal } from '../components/BulkEntityLinkModal';
import { RelatedEntitiesPanel } from '../components/RelatedEntitiesPanel';

// 4. Hooks
import { useEntityLinkModal } from '../hooks/useEntityLinkModal';

// 5. Types
import { EntityType } from '../api/bulk-links';
```

### Naming Conventions
- Modal state hook: `useEntityLinkModal()`
- Modal state variable: `modalState`
- Open handler: `openModal(targetType)`
- Close handler: `closeModal()`

---

## Related Documentation

**Wave 11 (sow-214):** BulkEntityLinkModal Creation
**Wave 15.4 (sow-267):** BulkEntityLinkModal Enhancements

**See also:**
- `BulkEntityLinkModal.tsx` JSDoc comments
- `bulk-links.ts` API documentation
- `RelatedEntitiesPanel.tsx` usage examples

---

## Questions & Answers

**Q: Why not modify `BulkEntityLinkModal` to add the button inside?**
**A:** Modal is a reusable component used across app. Button placement varies by page.

**Q: Should we add "Unlink" functionality in this SoW?**
**A:** No - out of scope. Separate SoW for bulk unlinking UI.

**Q: What if a page needs to link to multiple entity types?**
**A:** Multiple buttons, one modal state. Modal's `targetType` prop handles this.

**Q: Do we need E2E tests for this feature?**
**A:** Yes, but in a separate testing SoW. Manual testing for this SoW.

---

**Last Updated:** 2025-11-25
**Context Owner:** TBD
