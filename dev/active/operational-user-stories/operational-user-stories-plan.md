# Operational User Stories - Implementation Plan

## Executive Summary

Implement operational user stories (not JIRA-style tasks) that describe **how the system operates** through sequences of operational steps grouped by system states. Each step can have "off-ramps" - potential failures that could occur during that step, with mitigation layers to prevent or detect those failures. This provides the operational context for FMEA and enables failure analysis in real-world usage scenarios.

## Goals

- Enable users to create operational stories (e.g., "Weld Grinding Operation", "Emergency Shutdown Procedure")
- Define operational steps grouped by system states (e.g., IDLE → DEPLOYMENT → GRINDING → RETRACTION)
- Link failures to specific steps via "off-ramps" (potential failure points)
- Add mitigation layers (preventive/detective controls) to reduce off-ramp likelihood
- Visualize story flow with state transitions and failure points
- Support scenario-based risk analysis (which failures occur in which operational context)

## Implementation Phases

### Phase 1: Database Schema & Backend API
**Goal:** Create UserStory, OperationalStep, OffRamp, and MitigationLayer tables

**Tasks:**
- [ ] Add UserStory model to Prisma schema
- [ ] Add OperationalStep model (linked to story and state)
- [ ] Add OffRamp model (step → failure linkage)
- [ ] Add MitigationLayer model (controls to prevent off-ramps)
- [ ] Add MitigationType enum (Preventive, Detective, Corrective)
- [ ] Create and run migrations
- [ ] Implement user story service layer (CRUD operations)
- [ ] Create API routes for stories, steps, off-ramps, mitigations
- [ ] Add validation middleware
- [ ] Write backend unit tests

**Estimated Time:** 5 hours

### Phase 2: Story Builder UI
**Goal:** Build story creation and editing interface

**Tasks:**
- [ ] Create UserStoriesPage component structure
- [ ] Implement StoryListView component
- [ ] Create StoryBuilder component (step editor)
- [ ] Implement StepEditor component (add/edit/reorder steps)
- [ ] Add state selector for each step
- [ ] Create OffRampEditor component (link failures to steps)
- [ ] Implement MitigationLayerEditor component
- [ ] Add drag-and-drop step reordering
- [ ] Add step templates (common sequences)
- [ ] Implement story validation (all steps have states, no orphaned off-ramps)

**Estimated Time:** 5 hours

### Phase 3: Story Flow Visualization
**Goal:** Build visual representation of story flow

**Tasks:**
- [ ] Create StoryFlowView component
- [ ] Visualize steps as timeline/flowchart
- [ ] Show state transitions between steps
- [ ] Highlight off-ramps (failure points)
- [ ] Display mitigation layers as protective shields
- [ ] Add interactive hover (show details)
- [ ] Enable click to edit step/off-ramp
- [ ] Export flow diagram as image (SVG/PNG)

**Estimated Time:** 4 hours

### Phase 4: Testing & Polish
**Goal:** Ensure usability and data integrity

**Tasks:**
- [ ] Write component tests for Story Builder
- [ ] Write integration tests for CRUD workflows
- [ ] Test step reordering logic
- [ ] Test off-ramp linkage accuracy
- [ ] E2E tests for complete story creation
- [ ] Accessibility audit
- [ ] Performance testing with complex stories (20+ steps)
- [ ] Cross-browser testing

**Estimated Time:** 2 hours

## Technical Considerations

### Architecture Changes
- **New database tables:** UserStory, OperationalStep, OffRamp, MitigationLayer
- **Complex relationships:** Story → Steps → OffRamps → Failures, Steps → States
- **Ordered data:** Steps have sequence number for ordering
- **Hierarchical data:** Mitigation layers nested under off-ramps
- **Visualization:** D3.js or similar for flow diagram

### Dependencies
- **Requires:** System States (steps reference states)
- **Requires:** Failures (off-ramps reference failures)
- **Used by:** Risk Assessment Dashboard (story-based risk analysis)
- **Used by:** Visualizations (story flow diagrams)
- **Used by:** Component Hierarchy (show which stories use component)

### Risks
- **Risk:** Step reordering complexity (drag-and-drop state management)
  - **Mitigation:** Use battle-tested library (react-beautiful-dnd or dnd-kit)
- **Risk:** Complex story flows hard to visualize (20+ steps, 50+ off-ramps)
  - **Mitigation:** Pagination, collapsible sections, zoom controls
- **Risk:** Data integrity - orphaned off-ramps if failure/state deleted
  - **Mitigation:** Cascade delete rules, usage warnings

### Performance Implications
- Story list query simple (paginated if needed)
- Story detail query joins Steps, OffRamps, MitigationLayers (use eager loading)
- Flow visualization rendering may be slow with large stories (lazy rendering)
- Consider caching complex query results

### Security Considerations
- Single-user app, no auth concerns
- Validate step sequence numbers are unique within story
- Sanitize user input (story titles, step descriptions)
- Validate foreign keys (stateId, failureId) exist

## Success Criteria
- [ ] Users can create, edit, delete operational stories
- [ ] Users can add operational steps to stories with state assignments
- [ ] Users can link failures to steps via off-ramps
- [ ] Users can add mitigation layers to off-ramps
- [ ] Step reordering works smoothly (drag-and-drop)
- [ ] Story flow visualizes clearly (states, transitions, off-ramps)
- [ ] Export flow diagram to image format
- [ ] Search and filter stories by state, component, failure
- [ ] 85%+ test coverage

## Timeline
- **Estimated Duration:** 12-16 hours
- **Target Completion:** Week 3 (after State-Based Risk Assessment)
- **Dependencies:** System States, Failures (State-Based Risk)

## Testing Strategy
- **Unit Tests:** Service layer methods, off-ramp linkage logic
- **Component Tests:** Story Builder, Step Editor, Flow View in isolation
- **Integration Tests:** Full story creation workflow with all relationships
- **E2E Tests:** Complete user journey (create story → add steps → link off-ramps → visualize)
- **Manual Testing:** Drag-and-drop reordering, flow visualization with real data

**Coverage Goal:** 85%+ for critical paths (story creation, off-ramp linkage)

## Documentation Requirements
- User guide for creating operational stories
- Examples of common operational sequences by industry
- Explain off-ramp concept with examples
- Document mitigation layer types (Preventive vs Detective)
- API documentation for story endpoints

---
**Created:** 2025-11-06
**Status:** Planning → Ready for Implementation (after State-Based Risk)
**Project:** FMEASTUDIO
**Priority:** Medium-High (Core Workflow Feature)
