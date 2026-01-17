# State-Based Risk Assessment - Implementation Plan

## Executive Summary

Implement the Cause & Effect page with state-based risk overrides - the core innovation of this FMEA system. This feature enables context-dependent risk assessment where the same failure mode can have different Severity, Occurrence, and Detection ratings (and thus different RPN values) depending on which operational state the system is in. For example, "Loss of 72V Power" might have RPN 30 in IDLE state but RPN 150 in GRINDING state.

## Goals

- Create comprehensive failure mode database with component relationships
- Enable dual view modes: List view (detail-focused) and Matrix view (comparison-focused)
- Implement state-based risk overrides (S, O, D values can vary by state)
- Calculate and display both base RPN and state-specific RPN
- Support all IEC 60812 failure categories and subcategories
- Enable bulk import/export for efficiency
- Provide risk severity indicators and visual coding

## Implementation Phases

### Phase 1: Database Schema & Backend API
**Goal:** Create Failure, ComponentEffect, and StateRiskOverride tables with relationships

**Tasks:**
- [ ] Add Failure model to Prisma schema (base failure modes)
- [ ] Add ComponentEffect model (which components are affected)
- [ ] Add StateRiskOverride model (state-specific S/O/D values)
- [ ] Add FailureCategory enum (IEC 60812 categories)
- [ ] Create and run migrations
- [ ] Implement failure service layer (CRUD operations)
- [ ] Implement RPN calculation logic (base + overrides)
- [ ] Create API routes for failures
- [ ] Add validation middleware
- [ ] Write backend unit tests

**Estimated Time:** 6 hours

### Phase 2: List View UI
**Goal:** Build detail-oriented list view for managing failures

**Tasks:**
- [ ] Create CauseEffectPage component structure
- [ ] Implement FailureListView component
- [ ] Create FailureDetailPanel component
- [ ] Implement AddFailureForm with all IEC fields
- [ ] Add component multi-select for affected components
- [ ] Create StateOverrideEditor component
- [ ] Implement RPN calculation display (base + per state)
- [ ] Add risk severity badges (Critical/High/Medium/Low)
- [ ] Implement search and filter controls
- [ ] Add empty state guidance

**Estimated Time:** 5 hours

### Phase 3: Matrix View UI
**Goal:** Build comparison-oriented matrix view for risk analysis

**Tasks:**
- [ ] Create MatrixView component
- [ ] Implement responsive table/grid layout
- [ ] Show failures as rows, states as columns
- [ ] Display RPN values in cells (color-coded)
- [ ] Add row/column totals and averages
- [ ] Implement cell click to edit override
- [ ] Add quick edit modal for S/O/D values
- [ ] Show visual diff (base vs override)
- [ ] Add export to CSV/Excel functionality
- [ ] Implement sorting (by RPN, by state, by component)

**Estimated Time:** 4 hours

### Phase 4: Testing & Polish
**Goal:** Ensure accuracy of RPN calculations and usability

**Tasks:**
- [ ] Write component tests for List and Matrix views
- [ ] Write integration tests for CRUD workflows
- [ ] Test RPN calculation accuracy (base + overrides)
- [ ] Test state override propagation
- [ ] E2E tests for complete user journey
- [ ] Test bulk import/export
- [ ] Accessibility audit
- [ ] Performance testing with large datasets
- [ ] Cross-browser testing

**Estimated Time:** 3 hours

## Technical Considerations

### Architecture Changes
- **New database tables:** Failure, ComponentEffect, StateRiskOverride
- **Complex relationships:** Failure → ComponentEffect → Component, Failure → StateRiskOverride → SystemState
- **Calculated fields:** RPN is computed from S × O × D, not stored
- **View state management:** Toggle between List/Matrix views without losing filters
- **Bulk operations:** Import CSV, export to Excel

### Dependencies
- **Requires:** System States (must exist to create overrides)
- **Requires:** Component Hierarchy (to link failures to components)
- **Used by:** Risk Assessment Dashboard (aggregates RPN data)
- **Used by:** User Stories (off-ramps reference failures)
- **Used by:** Visualizations (heatmaps, cascades use RPN data)

### Risks
- **Risk:** RPN calculation complexity with nested overrides
  - **Mitigation:** Clear logic: base values, then override if state-specific exists
- **Risk:** Matrix view performance with 50+ failures × 10+ states
  - **Mitigation:** Virtualization, lazy loading, pagination
- **Risk:** Data integrity - orphaned overrides if state deleted
  - **Mitigation:** Cascade delete rules, usage checking before state deletion

### Performance Implications
- Matrix view with 50 failures × 10 states = 500 cells (manageable)
- RPN calculation is lightweight (S × O × D multiplication)
- May need indexed queries on componentId, stateId for filtering
- Consider memoization for repeated RPN calculations

### Security Considerations
- Single-user app, no auth concerns
- Validate S/O/D values are 1-10 range
- Sanitize failure descriptions (prevent XSS)
- Validate component/state IDs exist before creating relationships

## Success Criteria
- [ ] Users can create, edit, delete failure modes with full IEC 60812 fields
- [ ] Users can link failures to multiple affected components
- [ ] Users can override S/O/D values for specific states
- [ ] RPN calculation is accurate (base and state-specific)
- [ ] List view shows detailed failure information
- [ ] Matrix view shows cross-state comparison clearly
- [ ] Visual indicators (color, badges) highlight high-risk items
- [ ] Search and filter work across all failure fields
- [ ] Export to CSV/Excel preserves all data
- [ ] 90%+ test coverage on RPN calculation logic

## Timeline
- **Estimated Duration:** 15-18 hours
- **Target Completion:** Week 2 (after System States)
- **Dependencies:** System States (foundation), Component Hierarchy (existing)

## Testing Strategy
- **Unit Tests:** RPN calculation logic, state override resolution
- **Component Tests:** List view, Matrix view, forms in isolation
- **Integration Tests:** CRUD workflows, override propagation
- **E2E Tests:** Complete user journey (create failure → add overrides → view in matrix)
- **Manual Testing:** Matrix view with real data, export functionality

**Coverage Goal:** 90%+ for RPN calculation and override logic

## Documentation Requirements
- Document IEC 60812 category mapping
- Explain RPN calculation algorithm (base + override precedence)
- User guide for creating failures and state overrides
- API documentation for failure endpoints
- Examples of common failure modes for each category

---
**Created:** 2025-11-06
**Status:** Planning → Ready for Implementation (after System States)
**Project:** FMEASTUDIO
**Priority:** High (Core Feature - State-Based Innovation)
