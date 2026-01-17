# FMEASTUDIO Initial Design - Tasks

## Phase 1: Project Foundation & Database Schema
- [ ] Initialize frontend directory with Vite
- [ ] Configure Vite with React + TypeScript template
- [ ] Set up ESLint and Prettier for frontend
- [ ] Create frontend package.json with dependencies
- [ ] Initialize backend directory
- [ ] Set up Express server with TypeScript
- [ ] Configure TypeScript (tsconfig.json) for backend
- [ ] Set up ESLint and Prettier for backend
- [ ] Install and configure PostgreSQL locally
- [ ] Create database: `fmeastudio_dev`
- [ ] Initialize Prisma in backend
- [ ] Design Prisma schema with all core tables:
  - [ ] Projects table
  - [ ] UserStories table with parent/child relationships
  - [ ] RiskAssessments table with RPN calculation
  - [ ] CauseEffectLinks table
  - [ ] Mitigations table with type enum
  - [ ] OffRamps table with severity levels
- [ ] Add database indexes for performance
- [ ] Create initial Prisma migration
- [ ] Run migration and verify schema
- [ ] Generate Prisma Client
- [ ] Create database connection module
- [ ] Set up Express server structure (routes, middleware, services)
- [ ] Configure CORS middleware
- [ ] Set up Helmet security middleware
- [ ] Create global error handler middleware
- [ ] Set up Winston logger
- [ ] Create .env files for frontend and backend
- [ ] Test database connection
- [ ] Create seed script for development data

## Phase 1.5: SpaceX Requirements & Risk Import
- [ ] Extend Prisma schema with V&V Model tables
- [ ] Add high_level_requirements table to schema
- [ ] Add tests table (commissioning tests) to schema
- [ ] Add hlr_story_links table to schema
- [ ] Add hlr_risk_links table to schema
- [ ] Create migration for V&V Model tables
- [ ] Run migration and verify new schema
- [ ] Create RequirementsService.ts with business logic
- [ ] Build POST /api/projects/:id/requirements endpoint (bulk import)
- [ ] Build GET /api/projects/:id/requirements endpoint with filtering
- [ ] Build PUT /api/requirements/:id endpoint
- [ ] Build DELETE /api/requirements/:id endpoint
- [ ] Build GET /api/requirements/:id/coverage endpoint (shows linked stories/risks/tests)
- [ ] Create TestsService.ts with auto-generation logic
- [ ] Build POST /api/mitigations/:id/tests endpoint (creates 4 test templates)
- [ ] Build GET /api/mitigations/:id/tests endpoint
- [ ] Build PUT /api/tests/:id endpoint
- [ ] Build PATCH /api/tests/:id/execute endpoint (record execution results)
- [ ] Build GET /api/projects/:id/tests endpoint (all tests for project)
- [ ] Create JSON import file with 17 SpaceX requirements:
  - [ ] R-CH-001: Deploy into 14.75" and 16.5" diameter pipe
  - [ ] R-CH-002: Traverse up to 50 ft of pipe
  - [ ] R-CH-003: Remote control capability
  - [ ] R-CH-004: Stable support for grinding operations
  - [ ] R-CH-005: Carry grinding tool and inspection cameras
  - [ ] R-CH-006: Support modular add-ons
  - [ ] R-GR-001: Surface grinding precision of ±0.020 inches
  - [ ] R-GR-002: Define disk specifications
  - [ ] R-GR-003: Easy tooling replacement
  - [ ] R-GR-004: Minimize tool change frequency
  - [ ] R-GR-005: Dust extraction system
  - [ ] R-IN-001: High-resolution cameras
  - [ ] R-IN-002: Visibility of grinding area
  - [ ] R-IN-003: Integrated illumination
  - [ ] R-EN-001: Resist aluminium dust/debris
  - [ ] R-EN-002: Minimize maintenance downtime
  - [ ] R-OP-001: Adequate safety and stop functions
- [ ] Extract 32 risks from Appendix B of SpaceX Concept Proposal PDF
- [ ] Create JSON import file with 32 SpaceX risks (failure modes, S/O/D ratings)
- [ ] Write bulk import script for requirements
- [ ] Write bulk import script for risks
- [ ] Run import scripts and verify data in database
- [ ] Create export endpoint: POST /api/projects/:id/export/requirements-report
- [ ] Create export endpoint: GET /api/projects/:id/export/commissioning-tests
- [ ] Create export endpoint: GET /api/projects/:id/export/v-model-matrix
- [ ] Implement V-Model matrix calculation logic (Requirements ↔ Tests coverage)
- [ ] Create RequirementLinkage validation middleware
- [ ] Add warning system for unlinked user stories/risks
- [ ] Create Zod validation schemas for requirements
- [ ] Create Zod validation schemas for tests
- [ ] Write unit tests for requirements API endpoints
- [ ] Write unit tests for tests API endpoints
- [ ] Write unit tests for auto-test-generation logic
- [ ] Write unit tests for requirement linkage validation
- [ ] Create RequirementsList.tsx component (frontend)
- [ ] Create RequirementDetail.tsx component (frontend)
- [ ] Create RequirementCoverageWidget.tsx component (dashboard widget)
- [ ] Create TestExecutionPanel.tsx component (frontend)
- [ ] Create VModelMatrix.tsx component (visualization)
- [ ] Build requirement coverage dashboard (which HLRs are fully covered)
- [ ] Implement "unlinked work" warning UI component
- [ ] Add requirement selector to user story form (link story to HLRs)
- [ ] Add requirement selector to risk assessment form (link risk to HLRs)
- [ ] Test import workflow end-to-end
- [ ] Verify all 17 requirements imported correctly
- [ ] Verify all 32 risks imported correctly
- [ ] Test requirement coverage calculation
- [ ] Test auto-test-generation for mitigations

## Phase 2: User Stories Management
- [ ] Create UserStory Prisma model validation
- [ ] Build POST /api/projects/:id/stories endpoint
- [ ] Build GET /api/projects/:id/stories endpoint with filtering
- [ ] Build PUT /api/stories/:id endpoint
- [ ] Build DELETE /api/stories/:id endpoint
- [ ] Create UserStoriesService.ts with business logic
- [ ] Add status workflow validation (draft → active → complete → archived)
- [ ] Create Zod validation schemas for user stories
- [ ] Write unit tests for user story API endpoints
- [ ] Create UserStoryForm.tsx component
- [ ] Build UserStoryList.tsx component with table view
- [ ] Create UserStoryCard.tsx component
- [ ] Build UserStoryDetail.tsx component
- [ ] Add user story editing modal
- [ ] Implement story status dropdown/workflow UI
- [ ] Create story tagging UI (tags input component)
- [ ] Build search/filter controls for stories
- [ ] Add sorting functionality (by priority, sequence, date)
- [ ] Implement pagination for large story lists
- [ ] Set up React Query for user story data fetching
- [ ] Add optimistic updates for story mutations
- [ ] Create loading states and skeletons
- [ ] Add error handling and toast notifications
- [ ] Write integration tests for user story CRUD

## Phase 3: FMEA Risk Assessment Engine
- [ ] Create RiskAssessment Prisma model
- [ ] Design RPN calculation logic (S × O × D)
- [ ] Build POST /api/risks endpoint
- [ ] Build GET /api/stories/:storyId/risks endpoint
- [ ] Build PUT /api/risks/:id endpoint
- [ ] Build DELETE /api/risks/:id endpoint
- [ ] Create FMEAService.ts with RPN calculation
- [ ] Implement RPN threshold classification logic (Critical/High/Medium/Low)
- [ ] Add Zod validation for FMEA inputs (1-10 range checks)
- [ ] Write unit tests for RPN calculation edge cases
- [ ] Create RiskAssessmentForm.tsx component
- [ ] Build severity rating input (1-10 slider with labels)
- [ ] Build occurrence rating input (1-10 slider with labels)
- [ ] Build detection rating input (1-10 slider with labels)
- [ ] Add real-time RPN calculation preview in UI
- [ ] Create RPN badge component with color coding
- [ ] Build RiskAssessmentList.tsx with table view
- [ ] Add sorting by RPN (highest risk first)
- [ ] Implement filtering by risk level
- [ ] Create RiskAssessmentDetail.tsx component
- [ ] Build risk history tracking view
- [ ] Create risk summary dashboard widget
- [ ] Add risk trend chart (risk over time)
- [ ] Implement bulk risk assessment import (CSV)
- [ ] Write integration tests for FMEA workflows
- [ ] Add RPN threshold alerts/notifications

## Phase 4: Cause & Effect Matrix
- [ ] Create CauseEffectLink Prisma model
- [ ] Build POST /api/cause-effect-links endpoint
- [ ] Build GET /api/projects/:projectId/cause-effect-links endpoint
- [ ] Build PUT /api/cause-effect-links/:id endpoint
- [ ] Build DELETE /api/cause-effect-links/:id endpoint
- [ ] Implement cycle detection algorithm (prevent circular dependencies)
- [ ] Create CauseEffectService.ts
- [ ] Add impact weight calculation logic
- [ ] Create Zod validation for cause-effect links
- [ ] Write unit tests for cycle detection
- [ ] Create CauseEffectForm.tsx component
- [ ] Build cause input with category dropdown (5Ms: Man, Machine, Material, Method, Measurement)
- [ ] Build effect input field
- [ ] Add impact weight slider (1-10)
- [ ] Create CauseEffectMatrix.tsx component (table view)
- [ ] Build matrix filtering by category
- [ ] Add matrix search functionality
- [ ] Create cause-effect relationship visualization (simple list view)
- [ ] Implement matrix export to CSV
- [ ] Add matrix export to PDF (future)
- [ ] Write integration tests for cause-effect workflows

## Phase 5: Mitigation Tracking System
- [ ] Create Mitigation Prisma model with type field
- [ ] Build POST /api/mitigations endpoint
- [ ] Build GET /api/risks/:riskId/mitigations endpoint
- [ ] Build PUT /api/mitigations/:id endpoint
- [ ] Build DELETE /api/mitigations/:id endpoint
- [ ] Create MitigationService.ts
- [ ] Implement mitigation type taxonomy (mechanical, software, procedural)
- [ ] Add mitigation effectiveness rating logic
- [ ] Create Zod validation for mitigations
- [ ] Write unit tests for mitigation service
- [ ] Create MitigationForm.tsx component
- [ ] Build mitigation type selector (radio buttons or dropdown)
- [ ] Add mitigation description textarea
- [ ] Build implementation status dropdown (planned → in_progress → implemented → verified)
- [ ] Create effectiveness rating input
- [ ] Add owner/assignee field
- [ ] Add target date picker
- [ ] Create MitigationList.tsx component
- [ ] Build mitigation status workflow UI
- [ ] Add filtering by type and status
- [ ] Create mitigation library view (reusable mitigations)
- [ ] Implement mitigation assignment notifications
- [ ] Add mitigation verification checklist
- [ ] Create mitigation effectiveness dashboard widget
- [ ] Write integration tests for mitigation workflows

## Phase 6: Off-Ramp & Error Path Tracking
- [ ] Create OffRamp Prisma model
- [ ] Build POST /api/off-ramps endpoint
- [ ] Build GET /api/stories/:storyId/off-ramps endpoint
- [ ] Build PUT /api/off-ramps/:id endpoint
- [ ] Build DELETE /api/off-ramps/:id endpoint
- [ ] Create OffRampService.ts
- [ ] Add severity classification logic (minor/major/critical)
- [ ] Link off-ramps to recovery mitigations
- [ ] Create Zod validation for off-ramps
- [ ] Write unit tests for off-ramp service
- [ ] Create OffRampForm.tsx component
- [ ] Build trigger condition input
- [ ] Add severity selector
- [ ] Create recovery mitigation selector (dropdown of mitigations)
- [ ] Build OffRampList.tsx component
- [ ] Add filtering by severity
- [ ] Create off-ramp status workflow (identified → mitigated → resolved)
- [ ] Build off-ramp analytics view (frequency, patterns)
- [ ] Add off-ramp resolution tracking
- [ ] Write integration tests for off-ramp workflows

## Phase 7: D3.js Visualization - User Story Flow Charts
- [ ] Research D3.js force-directed graph patterns
- [ ] Review CLAUDETECHMAP tech-tree implementation for reference
- [ ] Install d3 npm package (^7.8.5)
- [ ] Create UserStoryFlowChart.tsx component
- [ ] Set up SVG container with responsive sizing
- [ ] Build GET /api/projects/:projectId/graph endpoint
- [ ] Create VisualizationService.ts to aggregate graph data
- [ ] Transform database data to D3 graph format (nodes + edges)
- [ ] Implement D3 force simulation setup
- [ ] Create node rendering logic:
  - [ ] User story nodes (circles with labels)
  - [ ] Status-based color coding (draft=gray, active=blue, complete=green)
  - [ ] Size based on priority
- [ ] Create edge rendering logic:
  - [ ] Story flow edges (solid lines)
  - [ ] Off-ramp edges (dashed red lines)
  - [ ] Mitigation recovery edges (green arrows)
- [ ] Implement D3 zoom behavior
- [ ] Add pan functionality (drag on background)
- [ ] Create node drag behavior
- [ ] Build tooltips with rich content (title, description, RPN)
- [ ] Add node click selection with highlights
- [ ] Implement layout algorithm (force-directed with custom forces)
- [ ] Optimize force simulation parameters (link distance, charge strength)
- [ ] Add minimap for large graphs (optional)
- [ ] Implement SVG export functionality
- [ ] Add PNG export (using canvas conversion)
- [ ] Test performance with 100+ node graphs
- [ ] Optimize rendering for 500+ nodes (consider canvas fallback)
- [ ] Add graph legend (node types, edge types)
- [ ] Create graph controls panel (layout options, filters)
- [ ] Write tests for visualization data transformation

## Phase 8: D3.js Visualization - Cause & Effect Diagrams
- [ ] Research fishbone/Ishikawa diagram layouts
- [ ] Create CauseEffectDiagram.tsx component
- [ ] Design fishbone diagram SVG structure
- [ ] Implement main backbone line rendering
- [ ] Create category branches (5Ms) rendering
- [ ] Build cause node positioning algorithm
- [ ] Add effect node at diagram head
- [ ] Implement cause-to-effect link rendering (with arrows)
- [ ] Add link weight visualization (line thickness)
- [ ] Create category color coding
- [ ] Add interactive node selection
- [ ] Implement filtering by category with animation
- [ ] Build diagram editing mode (drag to reposition)
- [ ] Add impact path highlighting (hover to show chain)
- [ ] Create alternative view: matrix layout
- [ ] Create alternative view: network graph layout
- [ ] Add view switcher controls
- [ ] Implement diagram export (SVG, PNG)
- [ ] Test performance with 50+ cause-effect links
- [ ] Add diagram legend and labels
- [ ] Write tests for diagram rendering

## Phase 9: Dashboard & Analytics
- [ ] Create Dashboard.tsx main component
- [ ] Design dashboard layout (grid system)
- [ ] Build risk metrics summary card:
  - [ ] Total projects count
  - [ ] Total RPN score across all risks
  - [ ] High-risk items count (RPN > 100)
  - [ ] Critical-risk items count (RPN > 200)
- [ ] Create mitigation coverage card:
  - [ ] Percentage of risks with mitigations
  - [ ] Mitigations by status breakdown
- [ ] Build off-ramps metrics card:
  - [ ] Total off-ramps detected
  - [ ] Off-ramps resolved vs open
  - [ ] Average resolution time
- [ ] Implement risk trend chart (line chart showing RPN over time)
- [ ] Create risk distribution chart (histogram by RPN ranges)
- [ ] Build risk heat map (by user story)
- [ ] Add user story completion funnel chart
- [ ] Create mitigation effectiveness chart (scatter plot)
- [ ] Build cause category breakdown (pie chart)
- [ ] Add top risks table (sorted by RPN)
- [ ] Create recent activity feed
- [ ] Implement customizable dashboard widgets (drag-drop layout)
- [ ] Add date range selector for analytics
- [ ] Create data export functionality (Excel, CSV, PDF)
- [ ] Build printable report view
- [ ] Add report scheduling (future: email reports)
- [ ] Write tests for analytics calculations

## Phase 10: Testing, Polish & Documentation
- [ ] Write E2E tests with Playwright:
  - [ ] User story creation flow
  - [ ] Risk assessment workflow
  - [ ] Mitigation assignment flow
  - [ ] Visualization rendering
- [ ] Perform load testing with 1000+ user stories
- [ ] Test with 5000+ risk assessments (pagination, performance)
- [ ] Run accessibility audit with axe-core
- [ ] Test keyboard navigation throughout app
- [ ] Verify screen reader compatibility
- [ ] Test color contrast ratios (WCAG AA)
- [ ] Cross-browser testing (Chrome, Firefox, Safari, Edge)
- [ ] Mobile responsiveness testing (tablet, phone)
- [ ] Security audit:
  - [ ] SQL injection testing (Prisma protects, but verify)
  - [ ] XSS testing in user inputs
  - [ ] CSRF protection verification
  - [ ] Rate limiting on API endpoints
- [ ] Performance optimization:
  - [ ] Bundle size analysis and reduction
  - [ ] Lazy loading for large components
  - [ ] Database query optimization (EXPLAIN ANALYZE)
  - [ ] Caching strategy review
- [ ] UI/UX polish:
  - [ ] Consistent spacing and typography
  - [ ] Loading states for all async operations
  - [ ] Error messages user-friendly
  - [ ] Empty states with helpful guidance
  - [ ] Confirm dialogs for destructive actions
- [ ] Create user documentation:
  - [ ] Getting started guide
  - [ ] FMEA methodology primer
  - [ ] Tutorial: Creating your first risk assessment
  - [ ] Video walkthrough (screencast)
- [ ] Write API documentation:
  - [ ] OpenAPI/Swagger spec generation
  - [ ] Example requests and responses
  - [ ] Error code reference
- [ ] Create developer documentation:
  - [ ] Architecture overview diagram
  - [ ] Database ER diagram
  - [ ] Contributing guidelines
  - [ ] Local development setup guide
- [ ] Write deployment documentation:
  - [ ] Docker setup instructions
  - [ ] Environment variables reference
  - [ ] Database backup procedures
  - [ ] Monitoring and logging setup
- [ ] Final bug bash and fixes
- [ ] Performance profiling and optimization

## Next Steps

1. **Immediate:** Start with Phase 1 - Set up project foundation
2. **First task:** Initialize frontend with Vite + React + TypeScript
3. **Second task:** Set up backend with Express + TypeScript

## Completed Tasks Summary

_No tasks completed yet. This is the initial planning phase._

## Blockers

None currently. Ready to begin implementation.

## Notes & Discoveries

### Design Decisions Made
- Using separate frontend/backend structure (not monorepo initially for simplicity)
- PostgreSQL + Prisma for database (strong relational data requirements)
- D3.js for all visualizations (proven in CLAUDETECHMAP)
- Standard FMEA methodology (Severity × Occurrence × Detection)

### Key Insights
- Off-ramps concept is unique - visualizing error paths from user stories is innovative
- Mitigation taxonomy (mechanical/software/procedural) aligns with ISO 12100 safety engineering
- Need to handle cyclic dependencies in cause-effect links carefully
- Performance critical for D3.js with large graphs (plan for 500+ nodes)

### Questions to Resolve
- Authentication/multi-user support in initial release? (Defer to v2)
- Real-time collaboration via WebSocket? (Defer to v2)
- Cloud deployment target (AWS, Vercel, Railway)? (TBD)
- PDF export library choice (puppeteer vs jsPDF)? (TBD)

---
**Last Updated:** 2025-11-04 02:45:00
**Progress:** 0/310+ tasks completed (0%)
**Project:** FMEASTUDIO
**Location:** /home/nicktrevean/PROJECTS/FMEASTUDIO
**Dev Docs:** ~/dev/active/fmeastudio-initial-design/
**Requirements Source:** /srv/sambashare/FMEASTUDIO/Project Input/271 008 005 SpaceX Concept Proposal[SIGNED] (1).pdf
