# Cause & Effect Matrix - Implementation Plan

## Executive Summary

Implement a dual-purpose Cause & Effect (C&E) matrix that serves both commissioning logic verification (boss's preference) and FMEA failure analysis (safety engineering). Single unified data model with three distinct UI views from the same data.

**Key Innovation:** Reconciles traditional "IF-THEN" commissioning logic (press button → system responds) with probabilistic "WHAT-IF" failure analysis (component fails → cascading effects) using a single database schema.

**🎯 UPDATED FOR SINGLE-USER USAGE**
- Removed multi-user concurrency features (optimistic locking, WebSocket notifications)
- Simplified implementation - focus on data integrity and performance
- Estimated timeline: **4-5 weeks** (reduced from 8 weeks)

## Implementation Phases

### Phase 1: Database Schema & Backend API (Week 1-2)

**Components System:**
- Create `components` table for system parts (Juicebox, Grinding Head, Robot Arm, PLC, Network, etc.)
- Support hierarchical structure (parent_component_id for subsystems)
- Categorize by type (MECHANICAL, ELECTRICAL, SOFTWARE, NETWORK)

**Cause-Effect Links:**
- Create `cause_effect_links` table with dual-mode support
- `cause_type` discriminator: COMMISSIONING_EVENT | FAILURE_MODE | OPERATOR_ACTION
- For commissioning: Test procedures, verification status
- For failures: Severity, Occurrence, RPN (auto-calculated)
- Traceability: Link to requirements, user stories, risk assessments

**Effects Tracking:**
- Create `cause_effects` junction table (one cause → many component effects)
- Track expected state per component ("Off", "Stops", "Retracts", "Error state")
- Flag cascading effects (effect triggers another cause)

**Backend Services:**
- ComponentsService (CRUD, hierarchy queries)
- CauseEffectService (dual-mode CRUD, RPN calculations, effect chains)
- REST API with Yup validation

### Phase 2: Commissioning View UI (Week 3)

**Boss's Preferred View** - Traditional commissioning logic matrix

**Implementation:**
- Material-UI DataGrid with components as columns
- Commissioning events as rows (E-Stop Activation, Loss of 72V, Network Timeout, etc.)
- Cell values show expected effect ("Off", "Stops", "Retracts", etc.)
- Color-coded cells: ✅ Testable, 🟢 Verified, 🔴 Failed, ⚪ Not Tested
- Inline editing of effects with dropdown/autocomplete
- "Add Event" form with event description + component effects
- "Add Component" dialog for new system parts
- Export to PDF button (boss needs this for sign-off)

**Data Flow:**
- React Query for server state (simple refetch, no optimistic updates needed)
- Zustand for UI state (selected cells, edit mode)
- ~~Optimistic updates~~ ❌ REMOVED - single user doesn't need this
- Sync verification status from test execution module

**Integration Points:**
- Link events to commissioning tests
- Track verification status from test results
- Link to requirements for traceability

### Phase 3: Failure Analysis View (Week 4)

**Safety Engineer's View** - FMEA-focused failure analysis

**Implementation:**
- Accordion/Card layout grouped by 5Ms categories:
  - 🔧 Machine (equipment failures)
  - 👤 Man (operator errors)
  - 📦 Material (material defects)
  - 📋 Method (process failures)
  - 📏 Measurement (sensor/detection failures)
- Each failure mode shows:
  - Cause description
  - Affected components + effects
  - RPN with color-coded chip (🔴 >200, 🟠 100-200, 🔵 50-100, 🟢 <50)
  - Linked risk assessment
  - Linked mitigation (if exists)
  - Cascading effect chain visualization
- Sorting: By RPN (highest risk first), by category, by component
- Filters: RPN range slider, component selector, category checkboxes

**Auto-Integration:**
- Create failure mode → Auto-create skeleton risk assessment (1:1 link)
- Risk assessment updates → Sync RPN back to C&E matrix
- Mitigation created → Link appears in failure mode card

### Phase 4: D3.js Visualization (Week 5)

**Two Diagram Types:**

**1. Fishbone Diagram (Ishikawa):**
- 5Ms as main branches
- Failure modes as sub-branches
- Color-coded by RPN
- Hover: Show full details + RPN
- Click node: Open detail panel with mitigation status
- Zoom/pan controls
- Export to SVG/PNG

**2. Flow Diagram (Cause → Effect Chains):**
- Directed graph showing cascading effects
- Commissioning events in blue
- Failure modes in orange/red (by RPN)
- Edges show cause → effect relationships
- Highlight paths on hover
- Click edge: Show effect details
- Support complex chains (10+ levels deep for SpaceX robot)

**D3.js Patterns (from PROJECTREPORTER):**
- ResizeObserver for responsive sizing
- Dual zoom controls (horizontal + vertical independent scaling)
- Shift+Drag for rectangle zoom
- Mouse wheel zoom
- Export to SVG (boss may want this printed)
- Export to PDF via svg2pdf.js

### Phase 5: Auto-Test Generation (Week 6)

**Commissioning Test Generation:**
- For each commissioning event → Generate test procedure
- Test includes:
  - Preconditions (system state required)
  - Action steps (press button, cycle power, etc.)
  - Expected results (one per affected component)
  - Pass/Fail criteria
- Test format matches existing test execution module
- Link back to C&E matrix for status updates

**Verification Tracking:**
- Test execution updates C&E matrix verification_status
- NOT_TESTED → IN_PROGRESS → PASS/FAIL/BLOCKED
- Failed tests show in dashboard as high priority
- Retest workflow: Fix issue → Schedule retest → Update status

## Technical Considerations

### Database Performance (UPDATED FOR SINGLE USER)
- Compound indexes on (project_id, cause_type) for fast filtering
- Index on (project_id, rpn DESC) for failure analysis sorting
- ~~GENERATED ALWAYS AS for RPN~~ ❌ CHANGED - Use trigger instead (easier to modify)
- ~~Cascading deletes~~ ❌ CHANGED - Use RESTRICT + soft deletes (prevent accidental data loss)

### Type Safety
- Prisma schema with strict types
- TypeScript interfaces in packages/shared (Date as string for JSON serialization)
- Yup validation schemas for API requests (shared between frontend/backend)
- React Hook Form + Yup for frontend validation

### ~~Real-time Updates~~ ❌ REMOVED (Single User)
- ~~WebSocket subscriptions~~ - Not needed (no other users to notify)
- ~~Optimistic updates~~ - Not needed (can just refetch after save)
- ~~Conflict resolution~~ - Not needed (no concurrent edits)
- ~~"Someone else edited this" warnings~~ - Not needed

### Data Import
- Import SpaceX components from Excel file (271 008 003 REV1)
- Parse R1 sheet for commissioning events
- Parse R0 sheet for detailed failure modes
- CSV import for bulk component addition

### PDF Export Requirements
- Boss wants traditional commissioning matrix format (table)
- Include project header, date, revision
- Color-coded cells like UI
- Landscape orientation for wide matrices (50+ components)
- Sign-off section at bottom

## Success Criteria

### Functional Requirements
- ✅ Boss can view traditional commissioning matrix (table with components as columns)
- ✅ Boss can export commissioning matrix to PDF for sign-off
- ✅ Safety engineers can analyze failure modes grouped by 5Ms
- ✅ RPN auto-calculates and color-codes correctly
- ✅ C&E failure modes integrate with risk assessments (no duplication)
- ✅ Commissioning events auto-generate test procedures
- ✅ Test execution updates C&E matrix verification status
- ✅ All C&E data links back to high-level requirements (traceability)
- ✅ D3.js visualizations are interactive and exportable
- ✅ Multi-user support (WebSocket updates)

### Performance Requirements
- ✅ Matrix renders 50+ components in <2 seconds
- ✅ Filtering/sorting happens in <500ms
- ✅ D3.js handles complex cause chains (10+ levels) smoothly
- ✅ PDF generation completes in <5 seconds

### User Experience
- ✅ Boss immediately recognizes traditional commissioning format
- ✅ Engineers can quickly identify highest-risk failures (RPN sorting)
- ✅ Adding events/failures is intuitive (form validation helps)
- ✅ Inline editing feels natural (like Excel but better)
- ✅ Export process is one-click

## Risk Mitigation

### Risk 1: Boss Rejects UI Format
**Mitigation:** Start with commissioning view first, get boss approval early (Week 3)
**Fallback:** If boss wants pure Excel, build Excel export instead of PDF

### Risk 2: Complex Cascading Effects Hard to Visualize
**Mitigation:** Use D3.js hierarchical layouts, test with SpaceX data early
**Fallback:** Limit cascade depth in UI, provide "expand more" controls

### Risk 3: RPN Calculation Bugs
**Mitigation:** Database calculates RPN (GENERATED ALWAYS AS), write comprehensive tests
**Fallback:** Manual RPN entry with validation warnings

### Risk 4: Data Migration from Excel
**Mitigation:** Build robust Excel parser, validate against known SpaceX file
**Fallback:** Manual entry for initial project, improve parser later

## Dependencies

**External:**
- Material-UI v7 (@mui/material, @mui/x-data-grid)
- D3.js v7.9.0
- svg2pdf.js + jspdf (PDF export)
- React Hook Form + Yup (forms)
- React Query (server state)
- Zustand (client state)

**Internal:**
- Requirements module (for traceability)
- User Stories module (for linking)
- Risk Assessments module (1:1 integration)
- Mitigations module (for linking)
- Tests module (auto-generation + status sync)
- Dashboard module (for RPN alerts)

## Estimated Timeline (UPDATED FOR SINGLE USER)

- **Week 1:** Database + Backend (Phase 1) - **Simplified (no concurrency)**
- **Week 2:** Commissioning View (Phase 2) → **Boss Demo Here**
- **Week 3:** Failure Analysis View (Phase 3)
- **Week 4:** D3.js Visualizations (Phase 4)
- **Week 5:** Auto-Test Generation (Phase 5) + Polish

**Total: 4-5 weeks** (full-time equivalent)

**Removed from Timeline:**
- ❌ WebSocket infrastructure setup (Week 7)
- ❌ Multi-user testing scenarios (Week 8)
- ❌ Conflict resolution UI (Week 7)
- ❌ Optimistic locking implementation (Week 1)

## Reference Materials

- SpaceX Excel file: `/srv/sambashare/FMEASTUDIO/Project Input/271 008 003 REV1 Cause and Effect Matrix.xlsx`
- Architecture review: `~/dev/active/fmeastudio-initial-design/architecture-review.md`
- C&E design doc: `~/dev/active/fmeastudio-initial-design/cause-effect-matrix-design.md`
- PROJECTREPORTER D3.js patterns: `/home/nicktrevean/PROJECTS/PROJECTREPORTER/packages/frontend/src/components/GanttChart.tsx`
- CELOXISCLAUDE Material-UI patterns: `/home/nicktrevean/PROJECTS/CELOXISCLAUDE/packages/frontend/`

---

**Last Updated:** 2025-11-04
**Status:** Planning Complete, Ready for Implementation
