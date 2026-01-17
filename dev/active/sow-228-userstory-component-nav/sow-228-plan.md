# sow-228: UserStory ↔ Component Navigation

**SoW ID:** sow-228
**Wave:** 14.2 - Critical Cross-Navigation
**Priority:** P0 (Critical)
**Estimated Effort:** 2-3 hours
**Dependencies:** None

---

## Executive Summary

Add bidirectional navigation between User Stories and Components. Link user workflows to the components they interact with.

**User Story:**
As a FMEA engineer, I want to see which components are involved in a user story, and which user stories use a component, so that I can understand component usage and user workflow coverage.

---

## Implementation Phases

### Phase 1: UserStoriesPage → Components (1 hour)
Add RelatedEntitiesPanel showing components involved in the selected user story.

### Phase 2: ComponentsPage → UserStories (1 hour)
Add RelatedEntitiesPanel showing user stories that use the selected component.

### Phase 3: Testing (30-45 min)
E2E tests for bidirectional navigation.

---

## Success Criteria

- [ ] Click user story → see involved components
- [ ] Click component → see related user stories
- [ ] Panel shows component hierarchy
- [ ] Empty state handled
- [ ] E2E tests pass

---

## Files to Modify

- `packages/frontend/src/pages/UserStoriesPage.tsx`
- `packages/frontend/src/pages/ComponentsPage.tsx`
- `packages/frontend/src/pages/UserStoriesPage.css`
- `packages/frontend/e2e/phase15-userstory-component-nav.spec.ts` (NEW)

---

## Technical Considerations

**Database:** Link table `ComponentStoryLink` (already exists!)

---

## Estimated Timeline

**Total: 2-3 hours**
