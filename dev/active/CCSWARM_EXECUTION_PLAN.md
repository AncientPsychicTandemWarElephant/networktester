# FMEASTUDIO Multi-Agent Parallel Implementation Plan

**Project**: FMEASTUDIO Phases 2-7 Implementation
**Methodology**: ccswarm Multi-Agent Parallel Development
**Timeline**: 6 weeks (with aggressive parallelization)
**Quality Standard**: 90%+ test coverage, comprehensive code review

---

## 🎯 Executive Summary

This plan orchestrates 8 independent coding agents using ccswarm to implement 7 features across parallel Git branches, with rigorous quality gates before merging to main. Each agent works in isolated worktrees, implementing features according to validated documentation, with mandatory peer review and automated testing before integration.

**Key Metrics**:
- **Total Implementation Time** (sequential): ~24 weeks
- **Parallelized Time** (this plan): 6 weeks
- **Time Savings**: 75% reduction
- **Agents Required**: 8 concurrent + 2 review agents
- **Quality Gates per Feature**: 4 stages
- **Estimated Lines of Code**: ~15,000 LOC

---

## 📚 Required Documentation for All Agents

**CRITICAL**: All agents MUST read these documents before starting implementation:

### 1. API Contracts (Primary Reference)
**Location**: `/home/nicktrevean/PROJECTS/FMEASTUDIO/CONTRACTS/`

All agents implementing features MUST follow the API contracts:

- **[shared-types-contract.md](../../PROJECTS/FMEASTUDIO/CONTRACTS/shared-types-contract.md)** - ⚠️ **READ FIRST**
  - All TypeScript types shared between frontend and backend
  - RPN calculation functions
  - FMEA enums and types
  - Required for ALL agents

- **[error-handling-contract.md](../../PROJECTS/FMEASTUDIO/CONTRACTS/error-handling-contract.md)** - ⚠️ **READ FIRST**
  - Standardized error responses
  - HTTP status codes
  - Error middleware patterns
  - Required for ALL agents

- **Feature-Specific Contracts** (read for your assigned feature):
  - `system-states-api-contract.md` - 6 endpoints (Agent-1-States)
  - `cause-effect-api-contract.md` - 17 endpoints (Agent-3-Risk)
  - `user-stories-api-contract.md` - 19 endpoints (Agent-5-Stories)
  - `risk-assessment-api-contract.md` - 9 endpoints (Agent-6-Dashboard)
  - `visualizations-api-contract.md` - 8 endpoints (Agent-7-Viz-P1)

**Purpose**: These contracts define EXACTLY what to build - request/response types, validation rules, error formats, React Query examples. Following these ensures frontend and backend agents stay in sync.

**Index**: See `/home/nicktrevean/PROJECTS/FMEASTUDIO/CONTRACTS/INDEX.md` for full overview.

### 2. Technical Decisions
- **[SHARED_TECHNICAL_DECISIONS.md](./SHARED_TECHNICAL_DECISIONS.md)** - RPN calculations, enums, constants
- **[IMPLEMENTATION_PATTERNS.md](./IMPLEMENTATION_PATTERNS.md)** - Code patterns from existing codebase
- **[SCHEMA_MAPPING.md](./SCHEMA_MAPPING.md)** - Exact field names in Prisma schema

### 3. Feature-Specific Documentation
Each feature has 3 files in its directory (e.g., `system-states-management/`):
- `*-plan.md` - Feature overview, requirements, acceptance criteria
- `*-context.md` - Design decisions, user flows, edge cases
- `*-tasks.md` - Implementation checklist, step-by-step guide

### 4. Additional Reference Documentation
**Location**: `/home/nicktrevean/PROJECTS/FMEASTUDIO/`

- **brainstorming/** - Design documents (read for context)
  - See `brainstorming/INDEX.md` for guide
- **schema/** - Database schema documentation
  - See `schema/INDEX.md` for guide
- **architecture/** - Implementation summaries
  - See `architecture/INDEX.md` for guide

### Documentation Reading Order for Agents

**Before starting any work:**
1. ✅ Read your assigned API contract (e.g., `system-states-api-contract.md`)
2. ✅ Read `shared-types-contract.md` - contains all shared types you'll use
3. ✅ Read `error-handling-contract.md` - standard error patterns
4. ✅ Read your feature's `*-plan.md` and `*-context.md`
5. ✅ Read `IMPLEMENTATION_PATTERNS.md` - see existing code patterns
6. ✅ Skim `SHARED_TECHNICAL_DECISIONS.md` - reference as needed

**During implementation:**
- Reference the API contract constantly
- Use types from `@fmeastudio/shared` package
- Follow error handling patterns exactly as documented
- Check `SCHEMA_MAPPING.md` for exact field names

---

## 📊 Dependency Analysis

### Dependency Graph

```
Phase 2: System States Management
         ├──> Phase 3: State-Based Risk Assessment
         │              ├──> Phase 4: Operational User Stories
         │              │              ├──> Phase 5: Risk Assessment Dashboard
         │              │              │              ├──> Phase 6: Visualizations Phase 1
         │              │              │              │              ├──> Phase 7: Cross-Linking Navigation
         │              │              │              │              └──> Phase 8: Visualizations Phase 2
         │              │              └──────────────┴──────────────┘
         │              └──────────────────────────────┘
         └──> Component Hierarchy Enhancements (partial dependency)
```

### Critical Path

1. **System States** (Week 1) - BLOCKING all other features
2. **State-Based Risk** (Week 2) - BLOCKING User Stories, Dashboard, Visualizations
3. **User Stories** (Week 3) - BLOCKING Dashboard, Visualizations
4. **Dashboard + Viz P1** (Week 4-5) - Can run in parallel
5. **Cross-Linking + Viz P2** (Week 6) - Can run in parallel

---

## 🔀 Parallel Execution Strategy

### Wave 1: Foundation (Week 1)
**Goal**: Establish base data model

| Agent | Feature | Branch | Dependencies | Estimated Time |
|-------|---------|--------|--------------|----------------|
| **Agent-1-States** | System States Management | `feature/system-states` | None | 5-7 days |
| **Agent-2-Schema** | Database Migration (NEW tables) | `feature/schema-migration` | None | 2-3 days |

**Parallel Work**: Agent-2 can create schema migration while Agent-1 implements System States UI/API.

**Deliverables**:
- System States CRUD complete
- SystemState, StateRiskOverride, ComponentEffect, OperationalStep, OffRamp, MitigationLayer tables created
- Migration tested and verified

**Code Cleanup** (see [CODE_RETIREMENT_STRATEGY.md](./CODE_RETIREMENT_STRATEGY.md)):
- ✅ No cleanup needed (greenfield feature)
- ✅ Verify no orphaned imports
- ✅ Run dead code detector

**Quality Gate 1**: Both features must pass before Wave 2 starts

---

### Wave 2: Core FMEA Features (Week 2-3)
**Goal**: Implement state-based FMEA and component enhancements

| Agent | Feature | Branch | Dependencies | Estimated Time |
|-------|---------|--------|--------------|----------------|
| **Agent-3-Risk** | State-Based Risk Assessment | `feature/state-based-risk` | Wave 1 complete | 7-10 days |
| **Agent-4-Components** | Component Hierarchy Enhancements | `feature/component-enhancements` | Wave 1 complete | 5-7 days |
| **Agent-10-Cleanup** | Code Retirement (Wave 2) | `feature/wave2-cleanup` | Wave 2 features complete | 2-3 days |

**Parallel Work**: Agents 3 & 4 work simultaneously, Agent-10 starts after both complete

**Deliverables**:
- C&E Matrix with state-specific S.O.D
- Component detail panels with risk summaries
- Related items preview
- Navigation helpers

**Code Cleanup** (see [CODE_RETIREMENT_STRATEGY.md](./CODE_RETIREMENT_STRATEGY.md)):
- ❌ **DEPRECATE**: ComponentFailureLink table (replaced by ComponentEffect)
- 📝 Tag old table/code with deprecation warnings
- 📋 Create data migration script: ComponentFailureLink → ComponentEffect
- ✅ Run migration on staging, validate data integrity
- 📚 Create migration guide for users
- ⏳ Schedule removal for Week 4 (2 weeks post-launch)

**Quality Gate 2**: Both features AND cleanup tasks must pass before Wave 3 starts

---

### Wave 3: Operational Features (Week 3-4)
**Goal**: User stories and workflows

| Agent | Feature | Branch | Dependencies | Estimated Time |
|-------|---------|--------|--------------|----------------|
| **Agent-5-Stories** | Operational User Stories | `feature/user-stories` | Wave 2 complete | 7-10 days |
| **Agent-10-Cleanup** | Code Retirement (Wave 3) | `feature/wave3-cleanup` | Wave 3 features complete | 3-4 days |

**Deliverables**:
- Story builder with drag-and-drop steps
- Off-ramp management
- Mitigation layers
- Flow visualization (basic)

**Code Cleanup** (see [CODE_RETIREMENT_STRATEGY.md](./CODE_RETIREMENT_STRATEGY.md)):
- ❌ **REPLACE**: Old UserStoriesPage.tsx → New Operational User Stories
- ❌ **REPLACE**: Old userStory.routes.ts → New operational user stories API
- ❌ **DEPRECATE**: MitigationAction table → MitigationLayer table
- ❌ **DEPRECATE**: AcceptanceCriteria table → OperationalStep paradigm
- 🎌 Deploy with feature flag (gradual rollout)
- 📊 Track adoption metrics (old vs new version usage)
- 📋 Create data migration guide (manual process due to paradigm shift)
- 🗄️ Archive old UserStoriesPage → `_deprecated/` folder
- ⏳ Remove old code Week 5 (2 weeks post-launch)

**Quality Gate 3**: Must pass before Wave 4 starts

---

### Wave 4: Analytics & Visualizations (Week 4-5)
**Goal**: Dashboard and advanced visualizations

| Agent | Feature | Branch | Dependencies | Estimated Time |
|-------|---------|--------|--------------|----------------|
| **Agent-6-Dashboard** | Risk Assessment Dashboard | `feature/dashboard` | Wave 3 complete | 7-10 days |
| **Agent-7-Viz-P1** | Visualizations Phase 1 | `feature/visualizations-p1` | Wave 3 complete | 10-12 days |
| **Agent-10-Cleanup** | Code Retirement (Wave 4) | `feature/wave4-cleanup` | Wave 4 features complete | 3-4 days |

**Parallel Work**: Agents 6 & 7 work simultaneously, Agent-10 starts after both complete

**Deliverables**:
- Dashboard with 7 KPI sections
- 4 interactive D3 visualizations
- Export functionality (PDF/Excel)

**Code Cleanup** (see [CODE_RETIREMENT_STRATEGY.md](./CODE_RETIREMENT_STRATEGY.md)):
- ❌ **MERGE**: RiskAssessmentPage.tsx → RiskDashboardPage.tsx (consolidated)
- ❌ **MERGE**: ExecutiveDashboard.tsx → RiskDashboardPage.tsx (consolidated)
- ❌ **DEPRECATE**: CompletenessDashboard.tsx (feature sunset, no replacement)
- ❌ **MERGE**: riskAnalytics.routes.ts → analytics.routes.ts
- ❌ **MERGE**: executiveDashboard.routes.ts → analytics.routes.ts
- ❌ **MERGE**: sankeyDiagram.routes.ts → visualizations.routes.ts
- ❌ **MERGE**: flowDiagram.routes.ts → visualizations.routes.ts
- ❌ **MERGE**: paretoAnalysis.routes.ts → analytics.routes.ts
- 🔀 Add route redirects: `/risk-assessment` → `/dashboard`, `/executive-dashboard` → `/dashboard`
- 📢 Show consolidation notice to users
- 🗄️ Archive old dashboard pages
- 📊 **Execute Wave 2 cleanup**: Remove ComponentFailureLink (2 weeks passed)
- ⏳ Remove old dashboards Week 6 (2 weeks post-launch)

**Quality Gate 4**: Both features AND cleanup tasks must pass before Wave 5 starts

---

### Wave 5: Navigation & Polish (Week 6)
**Goal**: Cross-linking and advanced features

| Agent | Feature | Branch | Dependencies | Estimated Time |
|-------|---------|--------|--------------|----------------|
| **Agent-8-Navigation** | Cross-Linking Navigation | `feature/cross-linking` | Wave 4 complete | 5-7 days |
| **Agent-9-Viz-P2** | Visualizations Phase 2 (OPTIONAL) | `feature/visualizations-p2` | Wave 4 complete | 7-10 days |
| **Agent-10-Cleanup** | Code Retirement (Wave 5) | `feature/wave5-cleanup` | Wave 5 features complete | 2-3 days |

**Parallel Work**: Agents 8 & 9 work simultaneously, Agent-10 starts after both complete

**Deliverables**:
- Global search
- Breadcrumbs
- Recently viewed
- Filter propagation
- Advanced visualizations (optional)

**Code Cleanup** (see [CODE_RETIREMENT_STRATEGY.md](./CODE_RETIREMENT_STRATEGY.md)):
- ❌ **MERGE**: fishbone.routes.ts → visualizations.routes.ts
- 🧹 Remove fishbone.routes.ts
- 📦 Run dependency pruner (remove unused npm packages)
- 🔍 Run dead code detector (verify no orphaned code)
- 📊 **Execute Wave 3 cleanup**: Remove old UserStoriesPage, MitigationAction (2 weeks passed)
- ✅ Verify all redirects working
- ✅ Verify no broken links in docs

**Quality Gate 5**: Final integration testing

---

### Wave 6: Final Cleanup Sprint (Week 7)
**Goal**: Complete code retirement, final polish

| Agent | Feature | Branch | Dependencies | Estimated Time |
|-------|---------|--------|--------------|----------------|
| **Agent-10-Cleanup** | Final Code Retirement | `feature/final-cleanup` | All waves complete | 3-5 days |

**Deliverables**: Clean, organized codebase with zero deprecated code

**Cleanup Tasks** (see [CODE_RETIREMENT_STRATEGY.md](./CODE_RETIREMENT_STRATEGY.md)):
- 📊 **Execute Wave 4 cleanup**: Remove old dashboard pages, routes (2 weeks passed)
- 🗑️ Remove ALL `_deprecated` folders permanently
- 🗑️ Remove ALL `.deprecated.*` files
- 📦 Final dependency prune (remove all unused packages)
- 🔍 Run deprecation detector → Should show ZERO results
- 📊 Generate final cleanup report
- 📚 Update all documentation (remove references to old features)
- 🏷️ Git tag: `v2.0-migration-complete`
- 📈 Measure improvements:
  - Bundle size reduction (target: -15-20%)
  - Build time improvement (target: -10-15%)
  - Test suite speed (target: -10-15%)
- ✅ Verify all quality gates:
  - Zero deprecated code markers
  - Zero old routes accessible
  - Zero orphaned files
  - 100% documentation accuracy

**Success Criteria**:
- ✅ Main branch contains ONLY new code
- ✅ All old features fully replaced/merged
- ✅ All data migrated successfully
- ✅ Bundle size reduced by 15-20%
- ✅ No user-reported issues with missing features
- ✅ Documentation 100% accurate

**Quality Gate 6**: Production readiness review

---

## 🏗️ ccswarm Configuration

### Repository Structure

```
FMEASTUDIO/
├── .git/
├── .ccswarm/
│   ├── config.yaml                    # ccswarm configuration
│   ├── agents/                        # Agent definitions
│   │   ├── agent-1-states.yaml
│   │   ├── agent-2-schema.yaml
│   │   ├── agent-3-risk.yaml
│   │   ├── agent-4-components.yaml
│   │   ├── agent-5-stories.yaml
│   │   ├── agent-6-dashboard.yaml
│   │   ├── agent-7-viz-p1.yaml
│   │   ├── agent-8-navigation.yaml
│   │   └── agent-9-viz-p2.yaml
│   ├── workflows/                     # Automated workflows
│   │   ├── pre-commit-checks.yaml
│   │   ├── code-review-checklist.yaml
│   │   └── integration-test.yaml
│   └── quality-gates/                 # Quality gate definitions
│       ├── wave-1-gate.yaml
│       ├── wave-2-gate.yaml
│       ├── wave-3-gate.yaml
│       ├── wave-4-gate.yaml
│       └── wave-5-gate.yaml
└── worktrees/
    ├── agent-1-states/                # Git worktree for Agent 1
    ├── agent-2-schema/
    ├── agent-3-risk/
    ├── agent-4-components/
    ├── agent-5-stories/
    ├── agent-6-dashboard/
    ├── agent-7-viz-p1/
    ├── agent-8-navigation/
    └── agent-9-viz-p2/
```

### Agent Configuration Example

**File**: `.ccswarm/agents/agent-1-states.yaml`

```yaml
agent:
  id: agent-1-states
  name: "System States Management Agent"
  type: fullstack-developer

assignment:
  feature: "System States Management"
  branch: "feature/system-states"
  worktree: "worktrees/agent-1-states"

documentation:
  plan: "/home/nicktrevean/dev/active/system-states-management/system-states-management-plan.md"
  context: "/home/nicktrevean/dev/active/system-states-management/system-states-management-context.md"
  tasks: "/home/nicktrevean/dev/active/system-states-management/system-states-management-tasks.md"
  shared_decisions: "/home/nicktrevean/dev/active/SHARED_TECHNICAL_DECISIONS.md"
  schema_mapping: "/home/nicktrevean/dev/active/SCHEMA_MAPPING.md"
  implementation_patterns: "/home/nicktrevean/dev/active/IMPLEMENTATION_PATTERNS.md"

constraints:
  - "Must follow IMPLEMENTATION_PATTERNS.md conventions"
  - "Must use correct field names from SCHEMA_MAPPING.md"
  - "Must achieve 90%+ test coverage"
  - "Must pass all pre-commit hooks"
  - "Must update documentation if deviations occur"

dependencies:
  blocking: []  # No dependencies for Wave 1
  blocked_by: []

quality_gates:
  - type: "unit-tests"
    threshold: 90
  - type: "integration-tests"
    threshold: 85
  - type: "code-review"
    reviewers: ["agent-reviewer-1", "agent-reviewer-2"]
  - type: "documentation-check"
    required: true

reporting:
  daily_standup: true
  blockers_channel: "#ccswarm-blockers"
  pr_ready_channel: "#ccswarm-pr-ready"
```

---

## 🔍 Quality Gate Process

### Stage 1: Pre-Commit (Automated)
**Runs on**: Every commit to agent branch

```yaml
# .ccswarm/workflows/pre-commit-checks.yaml
name: Pre-Commit Quality Checks

on:
  - commit
  - push

checks:
  - name: "TypeScript Type Check"
    command: "pnpm type-check"
    fail_on_error: true

  - name: "ESLint"
    command: "pnpm lint"
    fail_on_error: true
    auto_fix: true

  - name: "Prettier"
    command: "pnpm format:check"
    fail_on_error: true
    auto_fix: true

  - name: "Unit Tests"
    command: "pnpm test:unit"
    fail_on_error: true
    coverage_threshold: 80

  - name: "Schema Validation"
    command: "npx prisma validate"
    fail_on_error: true

  - name: "Build Check"
    command: "pnpm build"
    fail_on_error: true
```

**Action on Failure**: Commit rejected, agent must fix issues

---

### Stage 2: PR Creation (Semi-Automated)
**Runs when**: Agent completes feature and creates PR

```yaml
# .ccswarm/workflows/pr-creation-checks.yaml
name: Pull Request Creation Checks

on:
  - pull_request_opened

checks:
  - name: "All Pre-Commit Checks"
    runs: pre-commit-checks.yaml

  - name: "Integration Tests"
    command: "pnpm test:integration"
    fail_on_error: true
    coverage_threshold: 85

  - name: "E2E Tests"
    command: "pnpm test:e2e"
    fail_on_error: true

  - name: "Documentation Compliance Check"
    script: |
      # Verify implementation matches design docs
      python3 .ccswarm/scripts/verify-design-compliance.py \
        --feature $FEATURE_NAME \
        --branch $BRANCH_NAME \
        --plan-doc $PLAN_DOC \
        --context-doc $CONTEXT_DOC
    fail_on_error: true

  - name: "Code Quality Metrics"
    script: |
      # Check complexity, duplication, maintainability
      pnpm analyze:quality
    thresholds:
      complexity: 10
      duplication: 5
      maintainability: 65

  - name: "Bundle Size Check"
    script: |
      pnpm analyze:bundle
    thresholds:
      frontend_max: 500kb

  - name: "Performance Benchmarks"
    script: |
      pnpm test:performance
    thresholds:
      api_response_time: 300ms
      page_load_time: 2s
```

**Action on Failure**: PR blocked, agent must address issues

---

### Stage 3: Code Review (Human-in-Loop + AI)
**Runs when**: PR passes Stage 2

#### AI Review Agent: Code Reviewer

```yaml
# .ccswarm/agents/agent-reviewer-1.yaml
agent:
  id: agent-reviewer-1
  name: "Code Review Agent 1"
  type: code-reviewer

review_criteria:
  - name: "Design Compliance"
    description: "Verify implementation matches design docs"
    checklist:
      - "All API endpoints match context.md specifications"
      - "Database schema matches Prisma models in docs"
      - "UI components match wireframes/descriptions"
      - "Error handling follows SHARED_TECHNICAL_DECISIONS.md"
      - "Field names use SCHEMA_MAPPING.md corrections"

  - name: "Code Quality"
    description: "Assess code maintainability and best practices"
    checklist:
      - "DRY principle: No code duplication > 5 lines"
      - "Single Responsibility: Functions < 50 lines"
      - "TypeScript: Strict mode enabled, no 'any' types"
      - "Error handling: All async functions have try-catch"
      - "Logging: Appropriate logging at key points"
      - "Comments: Complex logic is documented"

  - name: "Testing Coverage"
    description: "Verify comprehensive test coverage"
    checklist:
      - "Unit tests: 90%+ line coverage"
      - "Integration tests: All API endpoints tested"
      - "E2E tests: Critical user flows tested"
      - "Edge cases: Error scenarios tested"
      - "Mocks: Proper mocking of external dependencies"

  - name: "Security"
    description: "Check for common vulnerabilities"
    checklist:
      - "No SQL injection vulnerabilities"
      - "No XSS vulnerabilities"
      - "Input validation on all API endpoints"
      - "No hardcoded secrets or credentials"
      - "Proper authentication/authorization checks"

  - name: "Performance"
    description: "Assess performance characteristics"
    checklist:
      - "Database queries use indexes"
      - "No N+1 query problems"
      - "Large lists use pagination"
      - "Heavy computations are cached"
      - "Frontend renders efficiently (no unnecessary re-renders)"

  - name: "Documentation"
    description: "Verify documentation is updated"
    checklist:
      - "API documentation updated (if new endpoints)"
      - "README updated (if new setup required)"
      - "Inline code comments for complex logic"
      - "Type definitions exported for shared types"

output:
  format: "markdown"
  location: "PR comment"
  severity_levels: ["BLOCKER", "CRITICAL", "MAJOR", "MINOR", "INFO"]
```

#### AI Review Agent: Architecture Reviewer

```yaml
# .ccswarm/agents/agent-reviewer-2.yaml
agent:
  id: agent-reviewer-2
  name: "Architecture Review Agent"
  type: architect-reviewer

review_criteria:
  - name: "Architectural Consistency"
    description: "Verify adherence to project architecture"
    checklist:
      - "Service layer pattern followed (IMPLEMENTATION_PATTERNS.md)"
      - "Route handler pattern followed"
      - "React Query hooks pattern followed"
      - "API client pattern followed"
      - "File structure matches project conventions"
      - "No circular dependencies introduced"

  - name: "Database Design"
    description: "Assess database schema changes"
    checklist:
      - "Migration is reversible (down migration exists)"
      - "Indexes added for foreign keys"
      - "Indexes added for frequently queried fields"
      - "Soft delete pattern maintained"
      - "Cascade rules are appropriate"
      - "No breaking changes to existing schema"

  - name: "API Design"
    description: "Evaluate API interface quality"
    checklist:
      - "RESTful conventions followed"
      - "Consistent response format"
      - "Appropriate HTTP status codes"
      - "Pagination for list endpoints"
      - "Filter/sort query params documented"
      - "API versioning considered (if breaking change)"

  - name: "Frontend Architecture"
    description: "Assess React component structure"
    checklist:
      - "Component composition (not too large)"
      - "Props are typed (no implicit any)"
      - "State management appropriate (local vs React Query)"
      - "Side effects in useEffect, not render"
      - "Memoization used appropriately (useMemo, useCallback)"
      - "Accessibility: ARIA labels, keyboard navigation"

  - name: "Integration Points"
    description: "Verify integration with existing features"
    checklist:
      - "No conflicts with existing routes"
      - "Shared types properly exported/imported"
      - "Cross-feature navigation works"
      - "State synchronization handled correctly"
      - "Breaking changes documented with migration path"

output:
  format: "markdown"
  location: "PR comment"
  architectural_concerns: true
  suggest_refactoring: true
```

#### Code Review Workflow

```mermaid
graph TD
    A[PR Created] --> B[Automated Checks Pass?]
    B -->|No| C[Agent Fixes Issues]
    C --> A
    B -->|Yes| D[AI Reviewer 1: Code Quality]
    D --> E[AI Reviewer 2: Architecture]
    E --> F{All Reviews Pass?}
    F -->|No| G[Agent Addresses Feedback]
    G --> A
    F -->|Yes| H[Human Review Request]
    H --> I{Human Approves?}
    I -->|No| J[Human Requests Changes]
    J --> G
    I -->|Yes| K[Merge to Main]
    K --> L[Deploy to Staging]
    L --> M[Automated Smoke Tests]
    M -->|Pass| N[Ready for Production]
    M -->|Fail| O[Hotfix Branch]
    O --> G
```

---

### Stage 4: Integration Testing (Automated)
**Runs after**: PR merged to main

```yaml
# .ccswarm/workflows/integration-test.yaml
name: Post-Merge Integration Tests

on:
  - merge_to_main

tests:
  - name: "Full Test Suite"
    command: "pnpm test:all"
    fail_on_error: true

  - name: "Database Migration Test"
    script: |
      # Test migration on clean database
      npm run db:reset
      npm run db:migrate
      npm run db:seed
      npm run test:db

  - name: "Cross-Feature Integration"
    script: |
      # Test interactions between features
      pnpm test:integration:cross-feature

  - name: "Smoke Tests (Critical Paths)"
    script: |
      pnpm test:smoke

  - name: "Performance Regression"
    script: |
      pnpm test:performance:regression
    baseline: "previous_main"

notifications:
  on_failure:
    - type: "slack"
      channel: "#ccswarm-alerts"
      message: "🚨 Integration tests failed on main branch"
    - type: "rollback"
      automatic: false
      require_approval: true
```

---

## ⚡ Pragmatic Wave Completion Workflow

**Philosophy**: Ship fast, learn fast, iterate. Test what matters, not what we think matters.

This is the **recommended workflow** for completing each wave. It balances speed with quality, focusing on integration testing over comprehensive unit testing.

---

### Step 0: Git Worktree Setup (BEFORE Launching Agents)

**⚠️ CRITICAL**: Do this BEFORE launching any Task agents!

**Goal**: Set up isolated Git worktrees so agents commit directly to the real filesystem

**Why This Matters**: Task agents work in isolated sandboxes. If you don't set up worktrees first, agents will generate code that stays in their sandbox and you'll have to manually recreate all their files. With proper worktrees, agents commit directly to real branches that you can review and merge.

```bash
# 1. Create Git worktrees for this wave
cd /home/nicktrevean/PROJECTS/FMEASTUDIO

# Create backend worktree
git worktree add worktrees/wave-{N}-backend feature/wave-{N}-backend

# Create frontend worktree
git worktree add worktrees/wave-{N}-frontend feature/wave-{N}-frontend
```

**What This Does**:
- Creates isolated working directories at `worktrees/wave-{N}-{backend|frontend}`
- Each worktree is on its own branch (`feature/wave-{N}-{backend|frontend}`)
- Agents can work directly in these directories
- Commits go to real Git branches, not isolated sandboxes

**Example (Wave 2)**:
```bash
git worktree add worktrees/wave-2-backend feature/wave-2-risk-backend
git worktree add worktrees/wave-2-frontend feature/wave-2-risk-frontend
```

**Launching Agents with Worktrees**:
When you launch Task agents, they will automatically detect the worktree and work directly on the filesystem:

```typescript
// Agent prompt should specify the worktree path
Task({
  subagent_type: 'backend-developer',
  prompt: `Create service in /home/nicktrevean/PROJECTS/FMEASTUDIO/worktrees/wave-2-backend/packages/backend/src/services/MyService.ts

  When complete, commit your changes to the feature/wave-2-risk-backend branch.`
})
```

**Success Criteria**:
- ✅ Worktrees created at `worktrees/wave-{N}-{backend|frontend}`
- ✅ Each on dedicated branch
- ✅ Ready for agents to work directly on filesystem

---

### Step 1: Smoke Test Backend (30 minutes)

**Goal**: Verify agent code actually runs without critical bugs

```bash
# Navigate to backend worktree
cd /home/nicktrevean/PROJECTS/FMEASTUDIO/worktrees/{wave-name}-backend

# Install packages (link workspace)
pnpm install

# Start backend
cd packages/backend
pnpm dev  # Runs on :8001

# Quick curl tests of each service group
curl http://localhost:8001/api/{endpoint-1}
curl http://localhost:8001/api/{endpoint-2}
# etc.
```

**Success Criteria**:
- ✅ Backend starts without crashes
- ✅ All endpoints return responses (200 or valid error)
- ✅ No syntax errors or missing imports
- ✅ Basic CRUD operations work (can POST, GET, PUT, DELETE)

**⚠️ CRITICAL: If Any Tests Fail**

**DO NOT PROCEED TO MERGE.** Stop immediately and fix bugs:

1. **Identify Root Cause** (5-15 min)
   - Read error messages carefully
   - Check validator schemas vs. database schema
   - Check service logic vs. API contracts
   - Common issues:
     - ID format mismatches (UUID vs custom IDs)
     - Missing environment variables (.env not copied to worktree)
     - Type mismatches (enums, validation rules)
     - Missing Prisma client generation

2. **Fix Bugs Immediately** (30 min - 2 hours)
   - Edit files directly in worktree
   - Re-run smoke tests after each fix
   - Keep iterating until all tests pass
   - **Philosophy**: Fix now while context is fresh, not later

3. **Re-Test Completely** (10-15 min)
   - Test ALL endpoints again from scratch
   - Don't skip any - bugs compound
   - Document what was fixed for later reference

**Why Fix Immediately?**
- Agent code is fresh in memory - easier to debug
- Prevents technical debt accumulation
- Ensures frontend has stable APIs to work against
- Saves hours of debugging later when context is lost

**Real Example (Wave 2):**
- Found: Validators expected UUIDs, database used custom IDs
- Fixed: Updated 3 validator files to accept both formats
- Time: 45 minutes (would have taken 3+ hours later)

---

### Step 2: Merge Backend to Main (15 minutes)

**Goal**: Integrate backend so frontend can work against real APIs

```bash
# Return to main project
cd /home/nicktrevean/PROJECTS/FMEASTUDIO

# Checkout base branch
git checkout {base-branch}

# Merge backend branch
git merge feature/{wave-name}-backend

# Resolve conflicts (should be minimal with isolated worktrees)
git mergetool  # If needed

# Push to remote
git push origin {base-branch}
```

**Success Criteria**:
- ✅ Merge completes with no/minimal conflicts
- ✅ Backend still runs after merge
- ✅ All routes registered in index.ts

**Why Merge Early**: ccswarm is about velocity. Get backend integrated so we can discover real issues during frontend development.

---

### Step 3: Implement Frontend (6-10 hours)

**Goal**: Build UI that consumes the backend APIs

**Options**:
- **Option A**: Human implements directly (faster for simple UIs)
- **Option B**: Launch frontend agent with detailed plan
- **Option C**: Hybrid - human creates hooks, agent builds components

**Recommended**: Human implementation for speed, following Wave 1 patterns

**Tasks**:
1. Fix/create React Query hooks (2-3 hours)
2. Build form components (2-3 hours)
3. Build display components (1-2 hours)
4. Create main page/layout (1-2 hours)
5. Integration and polish (1-2 hours)

**Success Criteria**:
- ✅ All hooks import types from `@fmeastudio/shared`
- ✅ Optimistic updates working
- ✅ Toast notifications on success/error
- ✅ No TypeScript errors
- ✅ UI functional end-to-end

---

### Step 4: Integration Testing (1 hour)

**Goal**: Verify complete user flows work end-to-end

**Test Critical Paths**:
```markdown
### Example for Wave 2 (Cause & Effect)
1. Create failure mode
   - ✅ Form validates input
   - ✅ Backend creates record
   - ✅ UI updates optimistically
   - ✅ Toast shows success
   - ✅ Record appears in list

2. Link component to failure
   - ✅ Modal opens with components list
   - ✅ Can set base S.O.D values
   - ✅ RPN calculates correctly
   - ✅ Component effect saved

3. Add state override
   - ✅ Can override S.O.D per state
   - ✅ Shows comparison (base vs override)
   - ✅ New RPN calculated correctly
   - ✅ Delta displayed with color

4. Delete protection
   - ✅ Can't delete if in use
   - ✅ Modal shows usage count
   - ✅ Can delete if not in use
```

**Tools**:
- Manual testing in browser
- Chrome DevTools Network tab
- React Query DevTools
- Console for errors

**Success Criteria**:
- ✅ All critical paths work end-to-end
- ✅ No console errors
- ✅ Data persists correctly
- ✅ Edge cases handled gracefully

---

### Step 5: Merge Frontend and Document (30 minutes)

**Goal**: Complete the wave and document what was built

```bash
# Merge frontend branch
git checkout {base-branch}
git merge feature/{wave-name}-frontend
git push origin {base-branch}

# Create completion report
vi WAVE_{N}_COMPLETION_REPORT.md
```

**Completion Report Template**:
```markdown
# Wave {N} Completion Report

**Wave**: {Wave Name}
**Date**: {Date}
**Status**: ✅ Complete

## Implementation Summary

### Backend
- **Endpoints**: {count}
- **Services**: {list}
- **Routes**: {list}
- **LOC**: {total lines}

### Frontend
- **Hooks**: {list}
- **Components**: {list}
- **Pages**: {list}
- **LOC**: {total lines}

## Quality Metrics

- **Smoke Tests**: ✅ Passed
- **Integration Tests**: ✅ {count} flows tested
- **TypeScript Errors**: 0
- **Console Errors**: 0

## Known Issues

{List any non-critical bugs to address later}

## Deferred Work

- Comprehensive unit tests (90%+ coverage)
- E2E test automation
- Performance benchmarks
- Accessibility audit

## Next Wave Dependencies

{What future waves depend on this work}
```

---

### Step 6: Comprehensive Testing (4-6 hours, DEFERRED)

**Goal**: Achieve 90%+ test coverage once feature stabilizes

**When to Do This**:
- After 1-2 weeks of usage
- Before production deployment
- When feature is stable (no major changes expected)

**Why Defer**:
- Writing tests for code we haven't used yet is inefficient
- Integration testing catches most real bugs
- Tests are easier to write once you know what matters
- Faster to ship and learn, then test comprehensively

**What to Test Later**:
1. Backend unit tests (90%+ coverage)
2. Frontend component tests
3. E2E test automation
4. Performance benchmarks
5. Accessibility compliance

---

### Workflow Summary

```
Agent Completes → Smoke Test (30m) → Merge Backend (15m)
  → Build Frontend (6-10h) → Integration Test (1h)
  → Merge & Document (30m) → [Defer Tests] → Next Wave
```

**Total Time**: ~8-12 hours (vs ~20-30 hours with comprehensive testing first)

**Philosophy**:
- ✅ Ship working features fast
- ✅ Learn from real usage
- ✅ Fix bugs as discovered
- ✅ Test comprehensively when stable
- ✅ Iterate based on feedback

**This workflow is designed for ccswarm velocity while maintaining quality through integration testing and real-world usage.**

---

## 🎓 Lessons Learned: Common Agent Bugs

Based on real ccswarm execution, here are common bugs agents introduce and how to fix them:

### 1. ID Format Mismatches (Wave 2)

**Problem**: Validators use strict UUID validation, but database generates custom IDs (comp_..., ce_...)

**Symptoms**:
```json
{"field":"componentId","message":"Must be a valid UUID","value":"comp_1762485150475_m8cvord"}
```

**Fix**:
```typescript
// WRONG: Strict UUID-only validation
const uuidSchema = yup.string().uuid('Must be a valid UUID');

// RIGHT: Accept both UUID and custom ID formats
const idSchema = yup
  .string()
  .required()
  .min(1, 'ID cannot be empty')
  .max(100, 'ID is too long');
```

**Files to Check**: All `*.validator.ts` files

---

### 2. Missing Environment Variables

**Problem**: `.env` file not copied to Git worktree

**Symptoms**:
```
error: Environment variable not found: DATABASE_URL
```

**Fix**:
```bash
cp /path/to/main/.env /path/to/worktree/packages/backend/.env
```

**Prevention**: Always copy `.env` files when setting up worktrees

---

### 3. Missing Prisma Client Generation

**Problem**: Prisma Client not generated after schema changes

**Symptoms**:
```
Cannot find module '@prisma/client'
```

**Fix**:
```bash
cd packages/backend
npx prisma generate
```

---

### 4. Type Enum Mismatches

**Problem**: Validator expects different enum values than database schema

**Symptoms**:
```json
{"field":"type","message":"Invalid component type","value":"ACTUATOR"}
```

**Fix**: Check `schema.prisma` for correct enum values:
```prisma
enum ComponentType {
  SYSTEM
  SUBSYSTEM
  COMPONENT
  PART
}
```

Then update validator to use correct values.

---

### 5. Port Already in Use

**Problem**: Previous backend process still running

**Symptoms**:
```
Error: listen EADDRINUSE: address already in use 0.0.0.0:8001
```

**Fix**:
```bash
lsof -ti:8001 | xargs kill -9
```

---

## 📋 Bug-Fix Checklist

When smoke tests fail, work through this checklist:

- [ ] Check server startup logs for errors
- [ ] Verify `.env` file exists in worktree
- [ ] Run `npx prisma generate`
- [ ] Check validator schemas match database schema
- [ ] Test with curl/Postman - check request/response formats
- [ ] Review agent's implementation against API contract
- [ ] Check for missing imports or type errors
- [ ] Kill any processes on port 8001
- [ ] Re-run ALL smoke tests after fixing

**Golden Rule**: Fix all bugs before merging. Technical debt compounds.

---

## 📝 Code Review Checklists

### Backend Review Checklist

```markdown
## Backend Code Review Checklist

### Design Compliance
- [ ] All API endpoints match `[feature]-context.md` specifications
- [ ] Request/response schemas match documented JSON examples
- [ ] Validation rules match documented constraints
- [ ] Error responses follow SHARED_TECHNICAL_DECISIONS.md format
- [ ] Field names use SCHEMA_MAPPING.md corrections (e.g., `componentName` not `name`)

### Database
- [ ] Prisma queries use correct table names (CauseEffect not Failure)
- [ ] Prisma queries use correct field names from schema
- [ ] Filters include `deletedAt: null` for soft delete
- [ ] Indexes exist for foreign keys
- [ ] Indexes exist for frequently queried fields
- [ ] Migration has both `up` and `down` functions
- [ ] Migration tested on clean database

### Service Layer
- [ ] Service class follows IMPLEMENTATION_PATTERNS.md structure
- [ ] Methods throw errors (not return null)
- [ ] Unique constraint checks use `mode: 'insensitive'`
- [ ] Soft delete uses `deletedAt` timestamp
- [ ] Complex queries have comments explaining logic

### Route Handlers
- [ ] Try-catch in every async route handler
- [ ] Response format: `{ success: boolean, data?: any, error?: string }`
- [ ] HTTP status codes: 200 OK, 201 Created, 204 No Content, 404 Not Found, 409 Conflict, 422 Validation, 500 Server Error
- [ ] Query params parsed and validated
- [ ] Error messages parse for appropriate status codes

### Testing
- [ ] Unit tests: 90%+ coverage
- [ ] Integration tests: All endpoints tested
- [ ] Edge cases: Empty results, duplicates, not found, invalid input
- [ ] Mocks: External dependencies properly mocked
- [ ] Test data: Uses factories or fixtures

### Security
- [ ] Input validation on all endpoints
- [ ] No SQL injection vulnerabilities (use Prisma parameterized queries)
- [ ] No sensitive data in logs
- [ ] Authentication checks where required
- [ ] Authorization checks where required

### Performance
- [ ] Queries use `select` to limit fields
- [ ] Queries use `take` to limit results
- [ ] Expensive operations are cached
- [ ] No N+1 query patterns
- [ ] Response time < 300ms for typical requests
```

---

### Frontend Review Checklist

```markdown
## Frontend Code Review Checklist

### Design Compliance
- [ ] Components match UI descriptions in `[feature]-context.md`
- [ ] User flows match documented interaction patterns
- [ ] URL routing matches specified paths
- [ ] Query params match documented conventions

### React Components
- [ ] Components follow IMPLEMENTATION_PATTERNS.md structure
- [ ] Components < 300 lines (extract subcomponents if larger)
- [ ] Props are typed (interface or type definition)
- [ ] No `any` types (use proper TypeScript)
- [ ] Loading states handled
- [ ] Error states handled
- [ ] Empty states handled

### React Query Hooks
- [ ] Query key factory pattern followed
- [ ] Hooks use correct query key
- [ ] Mutations invalidate appropriate queries
- [ ] `enabled` flag for conditional queries
- [ ] `staleTime` set appropriately
- [ ] Error handling in `onError` callbacks

### API Client
- [ ] Uses shared `apiClient` instance
- [ ] API methods return typed responses
- [ ] Error handling in API layer
- [ ] No hardcoded URLs (use base URL from config)

### State Management
- [ ] React Query for server state
- [ ] useState for local UI state
- [ ] No unnecessary global state
- [ ] URL params for shareable state (filters, selections)

### Testing
- [ ] Component tests: Render, interactions, edge cases
- [ ] Custom hook tests: All hook functionality
- [ ] E2E tests: Critical user flows
- [ ] Accessibility tests: ARIA labels, keyboard navigation

### Accessibility
- [ ] Semantic HTML elements
- [ ] ARIA labels for icons and actions
- [ ] Keyboard navigation works
- [ ] Focus management (modals, dropdowns)
- [ ] Color contrast meets WCAG AA

### Performance
- [ ] Large lists use virtualization
- [ ] Images lazy loaded
- [ ] Expensive calculations use `useMemo`
- [ ] Callback functions use `useCallback`
- [ ] No unnecessary re-renders (React DevTools profiler)
```

---

### Integration Review Checklist

```markdown
## Integration Review Checklist

### Cross-Feature Compatibility
- [ ] No route conflicts with existing features
- [ ] Shared types exported from `@fmeastudio/shared`
- [ ] Navigation links work correctly
- [ ] Filter propagation via URL params works
- [ ] Breadcrumbs update correctly

### Database Integrity
- [ ] Foreign key relationships valid
- [ ] Cascade rules don't cause unintended deletions
- [ ] Soft delete pattern consistent
- [ ] No orphaned records created

### API Consistency
- [ ] Response format consistent with existing APIs
- [ ] Error format consistent
- [ ] Pagination pattern consistent (if applicable)
- [ ] Query param conventions consistent

### Documentation
- [ ] API docs updated (if new endpoints)
- [ ] README updated (if new setup steps)
- [ ] CHANGELOG updated
- [ ] Migration guide (if breaking changes)
```

---

## 📅 Detailed Timeline

### Week 1: Foundation
**Days 1-2**: Setup & Wave 1 Start
- Set up ccswarm worktrees
- Configure agents
- Agent-1-States: System States backend
- Agent-2-Schema: Create migration script

**Days 3-5**: Wave 1 Implementation
- Agent-1-States: System States frontend
- Agent-2-Schema: Test migration, add seed data

**Days 6-7**: Wave 1 Quality Gate
- Pre-commit checks pass
- Code review (AI + Human)
- Integration tests
- Merge to main

---

### Week 2: Core FMEA (Part 1)
**Days 1-2**: Wave 2 Start
- Agent-3-Risk: C&E Matrix backend
- Agent-4-Components: Component Related API

**Days 3-5**: Wave 2 Implementation
- Agent-3-Risk: C&E Matrix frontend
- Agent-4-Components: Risk Summary Card, Quick Actions

**Days 6-7**: Wave 2 Quality Gate
- Reviews and testing
- Address feedback

---

### Week 3: Core FMEA (Part 2) + User Stories Start
**Days 1-3**: Wave 2 Completion
- Final fixes from review
- Merge to main
- Agent-5-Stories: User Stories backend starts

**Days 4-7**: Wave 3 Implementation
- Agent-5-Stories: Story Builder UI
- Agent-5-Stories: Drag-and-drop implementation

---

### Week 4: User Stories Complete + Analytics Start
**Days 1-2**: Wave 3 Completion
- Agent-5-Stories: Off-ramps and mitigations
- Agent-5-Stories: Quality gate

**Days 3-5**: Wave 4 Start
- Agent-5-Stories: Merge to main
- Agent-6-Dashboard: Analytics backend
- Agent-7-Viz-P1: Visualization data endpoints

**Days 6-7**: Wave 4 Implementation
- Agent-6-Dashboard: KPI components
- Agent-7-Viz-P1: D3 visualizations

---

### Week 5: Analytics & Visualizations
**Days 1-4**: Wave 4 Implementation
- Agent-6-Dashboard: All 7 dashboard sections
- Agent-7-Viz-P1: All 4 visualizations

**Days 5-7**: Wave 4 Quality Gate
- Reviews and testing
- Performance benchmarks
- Address feedback

---

### Week 6: Navigation & Final Integration
**Days 1-2**: Wave 5 Start
- Wave 4 merge to main
- Agent-8-Navigation: Global search backend
- Agent-9-Viz-P2: Advanced viz backend (optional)

**Days 3-5**: Wave 5 Implementation
- Agent-8-Navigation: Search UI, breadcrumbs, navigation
- Agent-9-Viz-P2: Network graph, timeline viz

**Days 6-7**: Final Integration
- Wave 5 quality gate
- Full system integration tests
- Production readiness review

---

## 🤖 Agent Assignments & Responsibilities

### Agent 1: States Agent
**Agent ID**: `agent-1-states`
**Type**: `fullstack-developer`
**Feature**: System States Management
**Estimated LOC**: 2,000

**Responsibilities**:
1. Backend:
   - Create SystemStatesService
   - Create system-states.routes.ts
   - Create validation schemas
   - Write unit tests (90%+ coverage)

2. Frontend:
   - Create SystemStatesPage component
   - Create state list + detail view
   - Create state form (create/edit)
   - Implement drag-and-drop sorting
   - Create useSystemStates React Query hooks

3. Testing:
   - Unit tests: Service methods
   - Integration tests: API endpoints
   - E2E tests: CRUD operations
   - E2E tests: Drag-and-drop

4. Documentation:
   - API endpoint documentation
   - Update CHANGELOG.md

---

### Agent 2: Schema Agent
**Agent ID**: `agent-2-schema`
**Type**: `database-administrator`
**Feature**: Database Migration (NEW Tables)
**Estimated LOC**: 500

**Responsibilities**:
1. Schema Design:
   - Create SystemState, StateRiskOverride, ComponentEffect models
   - Create OperationalStep, OffRamp, MitigationLayer models
   - Add relation fields to existing models

2. Migration:
   - Write migration script
   - Write rollback script
   - Create seed data for testing

3. Testing:
   - Test migration on clean database
   - Test rollback
   - Verify foreign key constraints
   - Verify indexes created

4. Documentation:
   - Migration guide
   - Schema diagram update

---

### Agent 3: Risk Agent
**Agent ID**: `agent-3-risk`
**Type**: `fullstack-developer`
**Feature**: State-Based Risk Assessment
**Estimated LOC**: 2,500

**Responsibilities**:
1. Backend:
   - Enhance CauseEffectService with state overrides
   - Create stateRiskOverrides.routes.ts
   - RPN calculation with state overrides
   - Unit tests (90%+)

2. Frontend:
   - Enhance CauseEffectPage with Matrix view
   - State-specific S.O.D input
   - Matrix heatmap component
   - View toggle (List ↔ Matrix)
   - useStateRiskOverrides hooks

3. Testing:
   - Unit: RPN calculation logic
   - Integration: API endpoints
   - E2E: Matrix CRUD operations
   - E2E: View toggle

4. Documentation:
   - RPN calculation examples
   - Matrix view usage

---

### Agent 4: Components Agent
**Agent ID**: `agent-4-components`
**Type**: `fullstack-developer`
**Feature**: Component Hierarchy Enhancements
**Estimated LOC**: 1,800

**Responsibilities**:
1. Backend:
   - Add getComponentRelated() to ComponentsService
   - Add /api/components/:id/related route
   - Calculate component path
   - Unit tests

2. Frontend:
   - Create RiskSummaryCard component
   - Create QuickActionsBar component
   - Create RelatedItemsPreview component
   - Create navigationHelpers.ts
   - Enhance ComponentHierarchy page

3. Testing:
   - Unit: Related data aggregation
   - Integration: Related endpoint
   - E2E: Navigation to other tabs
   - E2E: Filter propagation

4. Documentation:
   - Navigation helpers usage
   - Cross-linking examples

---

### Agent 5: Stories Agent
**Agent ID**: `agent-5-stories`
**Type**: `fullstack-developer`
**Feature**: Operational User Stories
**Estimated LOC**: 3,000

**Responsibilities**:
1. Backend:
   - Create UserStoriesService, OperationalStepsService
   - Create OffRampsService, MitigationLayersService
   - Create all CRUD routes
   - Step reordering endpoint
   - Unit tests (90%+)

2. Frontend:
   - Create UserStoriesPage
   - Create StoryBuilder component
   - Implement drag-and-drop steps (@dnd-kit/core)
   - Create OffRampManager component
   - Create MitigationLayersList component
   - All React Query hooks

3. Testing:
   - Unit: Service methods
   - Integration: All endpoints
   - E2E: Story builder flow
   - E2E: Drag-and-drop
   - E2E: Off-ramp management

4. Documentation:
   - Story builder guide
   - Off-ramp workflow

---

### Agent 6: Dashboard Agent
**Agent ID**: `agent-6-dashboard`
**Type**: `fullstack-developer`
**Feature**: Risk Assessment Dashboard
**Estimated LOC**: 2,200

**Responsibilities**:
1. Backend:
   - Create AnalyticsService
   - Create analytics.routes.ts (6 endpoints)
   - KPI calculation logic
   - Pareto, by-component, by-state aggregations
   - Unit tests

2. Frontend:
   - Create RiskDashboardPage
   - Create KPICards component
   - Create ParetoChart component (Recharts)
   - Create RiskByComponentChart
   - Create RiskByStateChart
   - Create CriticalFailuresTable
   - Create MitigationEffectivenessChart
   - Export utilities (PDF, Excel)

3. Testing:
   - Unit: Aggregation logic
   - Integration: All endpoints
   - E2E: Dashboard rendering
   - E2E: Export functionality
   - Performance: Rendering < 2s

4. Documentation:
   - Dashboard user guide
   - Export formats

---

### Agent 7: Visualizations P1 Agent
**Agent ID**: `agent-7-viz-p1`
**Type**: `fullstack-developer`
**Feature**: Visualizations Phase 1
**Estimated LOC**: 3,500

**Responsibilities**:
1. Backend:
   - Create VisualizationsService
   - Create visualizations.routes.ts (4 endpoints)
   - State transitions data query
   - Heatmap data query
   - Component tree data query
   - Cascade data query
   - Unit tests

2. Frontend:
   - Create VisualizationsPage
   - Create StateTransitionDiagram (D3 force graph)
   - Create RiskHeatmap (Recharts or custom)
   - Create ComponentDependencyTree (D3 tree layout)
   - Create FailureCascadeDiagram (D3 Sankey or custom)
   - SVG export functionality

3. Testing:
   - Unit: Data transformation
   - Integration: Endpoints
   - E2E: Each visualization renders
   - E2E: Interactions (zoom, hover, click)
   - Performance: Render < 3s

4. Documentation:
   - Visualization guide
   - Interaction patterns

---

### Agent 8: Navigation Agent
**Agent ID**: `agent-8-navigation`
**Type**: `fullstack-developer`
**Feature**: Cross-Linking Navigation
**Estimated LOC**: 1,500

**Responsibilities**:
1. Backend:
   - Create globalSearch.service.ts
   - Create search.routes.ts
   - Multi-entity search query
   - Search scoring/ranking
   - Unit tests

2. Frontend:
   - Create GlobalSearch component (header)
   - Create Breadcrumbs component
   - Create useRecentlyViewed hook
   - Implement keyboard shortcut (Cmd+K)
   - Update all pages with breadcrumbs
   - Update all detail pages with filter params

3. Testing:
   - Unit: Search ranking
   - Integration: Search endpoint
   - E2E: Global search flow
   - E2E: Filter propagation
   - E2E: Breadcrumb navigation

4. Documentation:
   - Search usage guide
   - Filter param conventions

---

### Agent 9: Visualizations P2 Agent (Optional)
**Agent ID**: `agent-9-viz-p2`
**Type**: `fullstack-developer`
**Feature**: Visualizations Phase 2
**Estimated LOC**: 2,500

**Responsibilities**:
1. Backend:
   - Add 3 new viz endpoints
   - Network graph data
   - Story timeline data
   - Risk flow Sankey data

2. Frontend:
   - NetworkGraph component (D3 force)
   - StoryFlowTimeline component
   - RiskFlowSankey component
   - Export functionality

3. Testing:
   - Unit, integration, E2E tests
   - Performance benchmarks

4. Documentation:
   - Advanced viz guide

---

### Agent 10: Cleanup Agent
**Agent ID**: `agent-10-cleanup`
**Type**: `refactoring-specialist`
**Feature**: Code Retirement & Migration
**Estimated LOC**: -5,000 (code removal)

**Responsibilities**:

**Wave 2 Cleanup (Week 3)**:
1. Deprecation Tagging:
   - Add `@deprecated` markers to ComponentFailureLink usage
   - Add deprecation warnings to old API endpoints
   - Update API docs with migration guide

2. Data Migration:
   - Create migration script: ComponentFailureLink → ComponentEffect
   - Test migration on staging database
   - Validate data integrity (count verification, orphan check)
   - Create rollback script

3. Documentation:
   - Write migration guide for developers
   - Update schema documentation

**Wave 3 Cleanup (Week 4)**:
1. Feature Deprecation:
   - Add deprecation notices to old UserStoriesPage
   - Deploy feature flag for gradual rollout
   - Track adoption metrics (old vs new usage)

2. Code Archival:
   - Move old UserStoriesPage → `_deprecated/`
   - Move old userStory.routes.ts → `_deprecated/`

3. Migration Guide:
   - Create user migration guide (old → new paradigm)
   - Publish tutorial videos/docs

**Wave 4 Cleanup (Week 5)**:
1. Dashboard Consolidation:
   - Add route redirects
   - Show consolidation notices to users
   - Archive old dashboard pages

2. Execute Wave 2 Cleanup:
   - Remove ComponentFailureLink table (2 weeks post-deprecation)
   - Remove old query logic
   - Update tests

**Wave 5 Cleanup (Week 6)**:
1. Route Cleanup:
   - Merge fishbone.routes.ts → visualizations.routes.ts
   - Remove old route files

2. Execute Wave 3 Cleanup:
   - Remove old UserStoriesPage (2 weeks post-deprecation)
   - Remove MitigationAction table
   - Remove AcceptanceCriteria table (if unused)

3. Dependency Pruning:
   - Run `npx depcheck` on all packages
   - Remove unused dependencies

**Wave 6: Final Cleanup (Week 7)**:
1. Execute Wave 4 Cleanup:
   - Remove old dashboard pages (2 weeks post-deprecation)
   - Remove old analytics routes

2. Final Sweep:
   - Remove ALL `_deprecated` folders
   - Remove ALL `.deprecated.*` files
   - Run dead code detector (should be zero)
   - Run deprecation detector (should be zero)

3. Validation:
   - Verify bundle size reduction
   - Verify build time improvement
   - Verify test suite speed improvement
   - Generate metrics report

4. Documentation:
   - Update all docs (remove old feature references)
   - Create v2.0 migration complete announcement

5. Git Housekeeping:
   - Tag: `v2.0-migration-complete`
   - Create archive branch: `archive/v1.0`

**Testing**:
- Migration scripts tested on staging
- Rollback procedures documented and tested
- Data integrity validation after each migration
- Zero production incidents from code removal

**Documentation**:
- Migration guides for users
- Deprecation timeline documentation
- Final cleanup report

---

## 🛡️ Risk Mitigation

### Risk 1: Agent Blocked by Dependencies
**Likelihood**: Medium
**Impact**: High (delays waves)

**Mitigation**:
- Daily standup: Agents report blockers
- Early integration: Merge Wave 1 features ASAP
- Parallel work: Agents can start docs/tests while waiting

**Contingency**:
- Reassign agent to non-blocked feature
- Create mock data for testing

---

### Risk 2: Quality Gate Failures
**Likelihood**: Medium
**Impact**: Medium (rework time)

**Mitigation**:
- Pre-commit checks catch issues early
- AI reviewers provide fast feedback
- Clear documentation reduces interpretation errors

**Contingency**:
- Agent works with reviewer to fix issues
- Extend wave deadline if needed

---

### Risk 3: Integration Conflicts
**Likelihood**: Low
**Impact**: High (merge conflicts, data corruption)

**Mitigation**:
- Worktrees keep branches isolated
- Frequent rebasing from main
- Integration tests on main catch issues

**Contingency**:
- Dedicated integration agent resolves conflicts
- Rollback if critical issue found

---

### Risk 4: Performance Regression
**Likelihood**: Low
**Impact**: Medium

**Mitigation**:
- Performance benchmarks in quality gate
- Database indexes verified
- Bundle size checks

**Contingency**:
- Performance optimization sprint
- Database query optimization

---

### Risk 5: Documentation Drift
**Likelihood**: Medium
**Impact**: Medium (confusion, tech debt)

**Mitigation**:
- Agents must update docs if implementation differs
- Documentation check in quality gate
- AI reviewer checks for doc updates

**Contingency**:
- Documentation sprint at end
- Agent retrospective to improve docs

---

## 📊 Success Metrics

### Code Quality
- ✅ Unit test coverage: 90%+
- ✅ Integration test coverage: 85%+
- ✅ E2E test coverage: Critical paths 100%
- ✅ Code complexity: Cyclomatic complexity < 10
- ✅ Code duplication: < 5%
- ✅ TypeScript strict mode: Enabled, no `any`

### Performance
- ✅ API response time: < 300ms (95th percentile)
- ✅ Page load time: < 2s
- ✅ Bundle size: < 500kb frontend
- ✅ Database queries: < 500ms

### Process
- ✅ PR merge time: < 2 days average
- ✅ Code review turnaround: < 4 hours
- ✅ Build success rate: > 95%
- ✅ Quality gate pass rate: > 80% first attempt

### Delivery
- ✅ On-time delivery: All waves within schedule
- ✅ Feature completeness: 100% of requirements
- ✅ Bug escape rate: < 5% to production
- ✅ Documentation coverage: 100% of features

---

## 🚀 Getting Started

### Prerequisites
1. ccswarm installed and configured
2. FMEASTUDIO repository cloned
3. All validation documents reviewed (SCHEMA_MAPPING.md, IMPLEMENTATION_PATTERNS.md)
4. Main branch stable and tested

### Setup Steps

#### 1. Create Git Worktrees
```bash
cd /home/nicktrevean/PROJECTS/FMEASTUDIO

# Create worktree directory
mkdir -p worktrees

# Create worktrees for each agent
git worktree add worktrees/agent-1-states -b feature/system-states
git worktree add worktrees/agent-2-schema -b feature/schema-migration
git worktree add worktrees/agent-3-risk -b feature/state-based-risk
git worktree add worktrees/agent-4-components -b feature/component-enhancements
git worktree add worktrees/agent-5-stories -b feature/user-stories
git worktree add worktrees/agent-6-dashboard -b feature/dashboard
git worktree add worktrees/agent-7-viz-p1 -b feature/visualizations-p1
git worktree add worktrees/agent-8-navigation -b feature/cross-linking
git worktree add worktrees/agent-9-viz-p2 -b feature/visualizations-p2

# Verify worktrees
git worktree list
```

#### 2. Configure ccswarm
```bash
# Copy agent configs
cp /home/nicktrevean/dev/active/.ccswarm-configs/* .ccswarm/agents/

# Verify configuration
ccswarm config validate

# Start ccswarm orchestrator
ccswarm start --config .ccswarm/config.yaml
```

#### 3. Launch Wave 1
```bash
# Start Agent 1 (System States)
ccswarm agent start agent-1-states \
  --worktree worktrees/agent-1-states \
  --docs /home/nicktrevean/dev/active/system-states-management

# Start Agent 2 (Schema Migration)
ccswarm agent start agent-2-schema \
  --worktree worktrees/agent-2-schema \
  --docs /home/nicktrevean/dev/active/MISSING_SCHEMA_TABLES.prisma

# Monitor agents
ccswarm dashboard
```

#### 4. Monitor Progress
```bash
# View all agent statuses
ccswarm status

# View specific agent logs
ccswarm logs agent-1-states --follow

# View quality gate results
ccswarm gates status

# View merge queue
ccswarm merge-queue
```

---

## 📋 Daily Workflow

### Morning Standup (Automated)
- Each agent reports: What I did yesterday, What I'm doing today, Any blockers
- Review quality gate status
- Review merge queue
- Identify and address blockers

### During Development
- Agents commit frequently (pre-commit checks run)
- Agents push to branch daily (CI runs)
- Agents communicate via PR comments, Slack

### End of Day
- Agents create PR if feature complete
- Review agents prioritize PRs by wave order
- Human review scheduled for next morning

### End of Wave
- Integration testing on main
- Retrospective: What worked, what didn't
- Adjust timeline if needed

---

## 📚 Appendix

### A. ccswarm Command Reference

```bash
# Agent management
ccswarm agent start <agent-id>
ccswarm agent stop <agent-id>
ccswarm agent status <agent-id>
ccswarm agent logs <agent-id>

# Quality gates
ccswarm gate run <gate-id>
ccswarm gate status <gate-id>
ccswarm gate override <gate-id> --reason "emergency fix"

# Merge queue
ccswarm merge queue
ccswarm merge approve <pr-id>
ccswarm merge reject <pr-id> --reason "failed quality gate"

# Monitoring
ccswarm dashboard
ccswarm metrics
ccswarm health-check
```

### B. Troubleshooting Guide

**Issue**: Agent stuck/not responding
**Solution**:
```bash
ccswarm agent restart <agent-id>
ccswarm logs <agent-id> --last 100
```

**Issue**: Merge conflict
**Solution**:
```bash
cd worktrees/<agent-worktree>
git fetch origin main
git rebase origin/main
# Resolve conflicts manually
ccswarm agent resume <agent-id>
```

**Issue**: Quality gate false positive
**Solution**:
```bash
# Review gate results
ccswarm gate status <gate-id>
# If legitimate, override with reason
ccswarm gate override <gate-id> --reason "false positive: <explanation>"
```

---

## 🎯 Conclusion

This plan enables **parallel development of 8 features across 6 weeks** with rigorous quality controls, reducing total implementation time by **75%** compared to sequential development.

**Key Success Factors**:
1. Clear documentation (SCHEMA_MAPPING, IMPLEMENTATION_PATTERNS, feature docs)
2. Isolated worktrees prevent conflicts
3. Automated quality gates catch issues early
4. AI code reviewers provide fast, consistent feedback
5. Human oversight ensures quality standards

**Next Steps**:
1. Review and approve this plan
2. Set up ccswarm infrastructure
3. Create worktrees
4. Launch Wave 1 agents
5. Monitor and adapt as needed

---

**Plan Version**: 1.0
**Last Updated**: 2025-11-06 19:45
**Status**: Ready for Execution
