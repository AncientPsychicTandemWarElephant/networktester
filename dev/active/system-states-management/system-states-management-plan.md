# System States Management - Implementation Plan

## 🔗 API Contract (REQUIRED READING)

**⚠️ CRITICAL**: Before implementing this feature, read the complete API contract:

**[System States API Contract](/home/nicktrevean/PROJECTS/FMEASTUDIO/CONTRACTS/system-states-api-contract.md)**

This contract defines:
- ✅ **6 API endpoints** with exact request/response formats
- ✅ **TypeScript types** to import from `@fmeastudio/shared`
- ✅ **Validation rules** (e.g., name 1-50 chars, unique)
- ✅ **Error responses** (404, 409, 422 formats)
- ✅ **React Query hook examples**
- ✅ **Business rules** (e.g., can't delete if used in stories)

**Also Read**:
- [Shared Types Contract](/home/nicktrevean/PROJECTS/FMEASTUDIO/CONTRACTS/shared-types-contract.md) - All shared TypeScript types
- [Error Handling Contract](/home/nicktrevean/PROJECTS/FMEASTUDIO/CONTRACTS/error-handling-contract.md) - Standard error patterns

**Implementation Rule**: Your code MUST match the contract exactly. The contract is the source of truth.

---

## Executive Summary

Implement user-defined operational states (IDLE, DEPLOYMENT, GRINDING, RETRACTION, etc.) as the foundation for state-based FMEA. This feature enables users to define how their system operates and provides the groundwork for context-dependent risk assessment where the same failure has different RPN values in different operational states.

## Goals

- Enable users to create and manage custom operational states for their system
- Provide optional metadata (power level, motion level, tool engagement) for context
- Track state usage across user stories and risk overrides to prevent accidental deletion
- Create foundation for state-based risk assessment (Phase 3)
- Deliver clean, intuitive UI with split-view layout (list + details)

## Implementation Phases

### Phase 1: Database Schema & Backend API
**Goal:** Create SystemState table and CRUD API endpoints

**Tasks:**
- [ ] Add SystemState model to Prisma schema with proper indexes
- [ ] Create and run migration
- [ ] Implement backend routes (GET, POST, PUT, DELETE)
- [ ] Add validation middleware (Yup schemas)
- [ ] Implement soft delete support
- [ ] Add usage tracking endpoint (check if state is used in stories/overrides)
- [ ] Write unit tests for API endpoints
- [ ] Test with Postman/Insomnia

**Estimated Time:** 4 hours

### Phase 2: Frontend Components & UI
**Goal:** Build split-view page with state list and detail panel

**Tasks:**
- [ ] Create SystemStatesPage component structure
- [ ] Implement state list view (left panel)
- [ ] Implement state detail panel (right panel)
- [ ] Create AddStateForm component with validation
- [ ] Create EditStateForm component
- [ ] Implement color picker for state visual coding
- [ ] Add sort order drag-and-drop reordering
- [ ] Implement delete confirmation with usage check
- [ ] Add React Query hooks for data fetching/mutations
- [ ] Implement optimistic updates for better UX
- [ ] Add loading states and error handling
- [ ] Create empty state guidance with examples

**Estimated Time:** 6.5 hours

### Phase 3: Testing & Polish
**Goal:** Ensure reliability and user experience quality

**Tasks:**
- [ ] Write component tests (StatesList, StateDetail, Forms)
- [ ] Write integration tests (CRUD workflows)
- [ ] Write E2E tests (complete user journey)
- [ ] Test validation edge cases
- [ ] Test with long state names
- [ ] Test with many states (20+)
- [ ] Accessibility audit (keyboard navigation, screen readers)
- [ ] Performance testing
- [ ] Cross-browser testing

**Estimated Time:** 2.5 hours

## Technical Considerations

### Architecture Changes
- **New database table:** SystemState with fields for name, description, metadata, soft delete
- **New API routes:** `/api/system-states` with full CRUD operations
- **New frontend page:** SystemStatesPage in tab navigation (2nd tab after Component Hierarchy)
- **Usage tracking:** Prevent deletion if state is referenced in OperationalStep or StateRiskOverride

### Dependencies
- **Backend:**
  - Prisma ORM (existing)
  - Yup validation (existing)
  - Express (existing)
- **Frontend:**
  - React 18 (existing)
  - React Query (existing)
  - React Hook Form (existing)
  - Yup validation (existing)

### Risks
- **Risk:** Users might create too many states making UI cluttered
  - **Mitigation:** Add guidance on typical state count (4-8 states), show examples
- **Risk:** State deletion could break existing data
  - **Mitigation:** Usage tracking endpoint, block deletion if state is used, show affected items
- **Risk:** Sort order conflicts if multiple users (future)
  - **Mitigation:** Single-user MVP, document for future enhancement

### Performance Implications
- Minimal - small table, simple queries
- State list query uses index on sortOrder
- Usage check query uses indexes on foreign keys

### Security Considerations
- Single-user app, no auth required
- Input validation prevents injection attacks
- Soft deletes prevent accidental data loss

## Success Criteria
- [ ] Users can create, edit, and delete system states
- [ ] States display in sortable list with visual indicators
- [ ] Optional metadata fields work correctly
- [ ] Cannot delete states that are in use (shows usage warning)
- [ ] Empty state shows helpful examples
- [ ] All validation rules enforced
- [ ] 90%+ test coverage
- [ ] Loads in < 100ms on network

## Timeline
- **Estimated Duration:** 13 hours
- **Target Completion:** Week 1 of implementation phase
- **Dependencies:** None (foundation feature)

## Testing Strategy
- **Unit Tests:** API endpoints, validation logic
- **Component Tests:** React components in isolation
- **Integration Tests:** Full CRUD workflows
- **E2E Tests:** User journey from creation to deletion
- **Manual Testing:** Browser testing, accessibility testing

**Coverage Goal:** 90%+ for critical paths

## Documentation Requirements
- API endpoint documentation (OpenAPI/Swagger)
- Component prop documentation (TypeScript interfaces)
- User guide for creating states (in-app help)
- Examples of common state definitions

---
**Created:** 2025-11-06
**Status:** Planning → Ready for Implementation
**Project:** FMEASTUDIO
**Priority:** High (Foundation Feature)
