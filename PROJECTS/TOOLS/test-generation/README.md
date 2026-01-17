# Test Generation Tool

**Version:** 2.0.0
**Purpose:** Automatically generate comprehensive user stories and test documentation from dev-docs (plan.md)
**Integration:** Works with gap-sow-feature-planning workflow

---

## Overview

The Test Generation Tool consists of **2 complementary tools**:

1. **`user-story-gen`** (NEW) - Generates comprehensive user stories with interaction matrices
2. **`test-gen`** - Creates test documentation from user stories and plan.md

### Recommended Workflow

```bash
# Step 1: Generate user story with interaction matrix
user-story-gen --from-plan dev/active/risk-dashboard/plan.md

# Step 2: Review and customize user-story.md
# (Edit workflows, add missing details)

# Step 3: Generate comprehensive test documentation
test-gen --input dev/active/risk-dashboard --mode comprehensive
```

---

## Tool 1: User Story Generator (user-story-gen)

**NEW!** Auto-generates comprehensive user stories from plan.md with exhaustive interaction coverage.

### What It Generates

```
dev/active/risk-dashboard/
├── plan.md                     (input)
└── user-story.md              ← NEW (auto-generated)
    ├── User Story (As a/I want/So that)
    ├── Acceptance Criteria (11)
    ├── User Interactions Matrix (143 interactions!)
    ├── Workflows (multi-step user tasks)
    ├── Edge Cases (15 pre-populated)
    ├── Error States (8 pre-populated)
    └── Data Validation (auto-detected rules)
```

### Quick Start

```bash
# Install dependencies
cd packages/user-story-generation
npm install

# Generate user story from plan.md
user-story-gen --from-plan dev/active/risk-dashboard/plan.md

# Output:
# ✔ Found 34 UI elements
# ✔ Generated 143 possible interactions
# ✔ Extracted 11 acceptance criteria
# 📄 user-story.md created!
```

### Key Features

- **Auto-detects UI elements** from plan.md (buttons, inputs, charts, cards, grids)
- **Generates 100+ interactions** for comprehensive coverage
- **Categorizes by priority** (P1/P2/P3) and type (primary/accessibility/validation)
- **Pre-populates edge cases** (empty state, max data, network errors)
- **Ready for test-gen** to generate 100+ test scenarios

**Full Documentation:** See `packages/user-story-generation/README.md`

---

## Tool 2: Test Generator (test-gen)

The Test Generation Tool creates a `testing/` folder with 4 test specification files by extracting test requirements from dev-docs (plan.md, context.md, tasks.md).

### What It Generates

```
dev/active/sow-111-project-model/
├── plan.md
├── context.md
├── tasks.md
└── testing/                    ← NEW (auto-generated)
    ├── test-plan.md            Test strategy from plan.md Phase 4
    ├── test-scenarios.md       15-20 Given/When/Then scenarios
    ├── test-data.md            Test fixtures (typical/minimal/large)
    └── coverage-matrix.md      Feature → Test traceability
```

---

## Installation

```bash
cd /home/nicktrevean/PROJECTS/TOOLS/test-generation
pnpm install

# Make globally available (optional)
pnpm link --global
```

---

## Usage

### Basic Usage

```bash
# Generate test docs for a feature
test-gen --input dev/active/risk-assessment-dashboard

# Preview without writing files
test-gen --input dev/active/risk-assessment-dashboard --dry-run

# Overwrite existing testing/ folder
test-gen --input dev/active/risk-assessment-dashboard --force
```

### Examples

```bash
# Generate tests for existing dev-docs
test-gen --input ~/dev/active/operational-user-stories

# Preview what would be generated
test-gen --input ~/dev/active/risk-assessment-dashboard --dry-run

# Force regeneration (useful if plan.md was updated)
test-gen --input ~/dev/active/fmeastudio-ce-matrix --force
```

---

## How It Works

### Step 1: Extract Requirements

Reads `plan.md` and extracts:
- Feature name and description
- Success criteria (from "Success Criteria" section)
- Testing tasks (from "Phase 4: Testing" section)
- Coverage target, frameworks, duration

Reads `context.md` (optional) and extracts:
- Data models (for test fixtures)
- API endpoints (for integration tests)

### Step 2: Generate Scenarios

Converts success criteria into Given/When/Then test scenarios:

**Input (plan.md):**
```markdown
## Success Criteria
- [ ] Users can create projects
- [ ] Dashboard loads in < 2s
- [ ] Export to PDF preserves layout
```

**Output (test-scenarios.md):**
```markdown
### Scenario 1: User Creates Project
**Given:** User is logged in
**When:** User fills project form and clicks "Create"
**Then:**
- [ ] Project created in database
- [ ] User redirected to project detail page
- [ ] Success toast appears
**Priority:** P0 (Critical)
**Test File:** packages/frontend/e2e/01-project-crud.spec.ts
```

### Step 3: Assign Priorities

- **P0 (Critical):** Must-have functionality (login, auth, data loss prevention)
- **P1 (High):** Core features (CRUD, search, main workflows)
- **P2 (Medium):** Nice-to-have (export, import, enhancements)
- **P3 (Low):** Optional (future features)

### Step 4: Generate Test Plan

Creates test strategy document with:
- Test phases (Smoke → Core → Full Coverage)
- Priority breakdown
- Framework details (Playwright, Jest, Vitest)
- Execution instructions

### Step 5: Generate Test Data

Creates test data specification with:
- Fixtures for each data model (typical, minimal, large)
- Seed data script templates
- Cleanup strategies

### Step 6: Generate Coverage Matrix

Maps features → test scenarios:

| Feature ID | Feature | Test Scenarios | Coverage | Status |
|------------|---------|----------------|----------|--------|
| F1 | User Login | S001, S002 | 0% | ❌ Not Covered |
| F2 | Dashboard | S003, S004, S005 | 0% | ❌ Not Covered |

---

## CLI Options

```
Options:
  -V, --version        output the version number
  -i, --input <path>   Path to dev-docs folder (e.g., dev/active/sow-111-name) (required)
  --dry-run            Preview output without writing files
  --force              Overwrite existing testing/ folder
  -h, --help           display help for command
```

---

## Output Files

### 1. test-plan.md

**Purpose:** Test strategy and execution plan

**Contains:**
- Test phases (Smoke, Core, Full Coverage)
- Priority breakdown (P0/P1/P2/P3)
- Framework setup (Playwright, Jest)
- Success criteria
- Execution instructions

### 2. test-scenarios.md

**Purpose:** Detailed test cases in Given/When/Then format

**Contains:**
- 15-20 test scenarios
- Scenario ID, priority, test type
- Given/When/Then assertions
- Suggested test file path
- Implementation status

### 3. test-data.md

**Purpose:** Test data fixtures and seed scripts

**Contains:**
- Test fixtures (typical, minimal, large)
- Data model examples
- Seed data scripts
- Cleanup strategies

### 4. coverage-matrix.md

**Purpose:** Feature → Test traceability matrix

**Contains:**
- Feature list with coverage %
- Scenario mapping
- Coverage gaps
- Update instructions

---

## Integration with Workflow

### Gap-SoW-Feature Planning

```
Level 1: Gap Analysis → docs/PHASE_X_GAP_ANALYSIS.md
Level 2: SoW Generation → docs/sow/phase-X/gap-Y/sow-NNN-*.md
Level 3: Feature Docs → dev/active/sow-NNN-name/{plan.md, context.md, tasks.md}
         ↓
    [test-gen tool]
         ↓
    Output: dev/active/sow-NNN-name/testing/{4 files}
```

### Dev-Docs System

The test-gen tool **extends** the dev-docs 3-file system by adding a 4th `testing/` folder. It does NOT modify the original plan.md, context.md, or tasks.md files.

---

## Best Practices

### 1. Write Detailed Success Criteria

**Good:**
```markdown
- [ ] Users can create projects with name, description, and owner
- [ ] Dashboard loads in < 2s with 50+ items
- [ ] Export to PDF preserves layout, includes charts as images
```

**Avoid:**
```markdown
- [ ] Feature works
- [ ] Good performance
- [ ] Export works
```

### 2. Include Phase 4: Testing Section

```markdown
## Phase 4: Testing & Polish (2-3 hours)

Tasks:
- E2E tests for dashboard workflows
- Performance testing with large datasets
- Accessibility audit
- 85%+ test coverage

Success Criteria:
- Dashboard loads in < 2s
- All KPIs calculate correctly
```

### 3. Update Coverage Matrix

As you implement tests, update `coverage-matrix.md`:

```markdown
| F1 | User Login | S001, S002 | 100% | ✅ Complete |
```

---

## Troubleshooting

### "Input directory not found"

**Problem:** Path doesn't exist or is relative

**Solution:** Use absolute path or run from project root:
```bash
test-gen --input /home/nicktrevean/dev/active/feature-name
# or
test-gen --input dev/active/feature-name  # from ~/
```

### "plan.md not found"

**Problem:** Dev-docs folder doesn't follow naming convention

**Expected structure:**
```
dev/active/risk-assessment-dashboard/
├── risk-assessment-dashboard-plan.md
├── risk-assessment-dashboard-context.md
└── risk-assessment-dashboard-tasks.md
```

### "testing/ folder already exists"

**Problem:** Tool won't overwrite existing testing/ folder by default

**Solution:** Use `--force` flag:
```bash
test-gen --input dev/active/feature-name --force
```

---

## Examples

See `/home/nicktrevean/PROJECTS/TOOLS/test-generation/examples/` for:
- Example dev-docs input
- Expected output files

---

## Roadmap

### Week 1: User Story Generator ✅ (COMPLETE)
- ✅ Created `user-story-gen` CLI tool
- ✅ Auto-detects UI elements from plan.md
- ✅ Generates interaction matrix (100+ interactions)
- ✅ Pre-populates edge cases and error states
- ✅ Comprehensive documentation

**Result:** 143 interactions auto-detected for Risk Dashboard (vs 15 manual scenarios)

### Week 2: Enhanced Test Generator (IN PROGRESS)
- [ ] Update `test-gen` to read user-story.md
- [ ] Generate 100+ test scenarios from interaction matrix
- [ ] Add workflow test generation
- [ ] Enhanced scenario templates

**Expected:** 100+ test scenarios vs current 15

### Week 3: Playwright Code Generator (PLANNED)
- [ ] Generate actual .spec.ts files
- [ ] Auto-include ErrorDetector in all tests
- [ ] Generate test data fixtures
- [ ] Template-based code generation

**Expected:** Ready-to-run Playwright tests from user stories

### Week 4: FMEASTUDIO Integration (PLANNED)
- [ ] Test on Risk Dashboard feature
- [ ] Test on Component Management feature
- [ ] Bug fixes and refinements
- [ ] Production deployment

**Expected:** Tool validated on real features

---

## Contributing

This tool is part of the FMEASTUDIO project tooling ecosystem.

**Related Tools:**
- `/PROJECTS/TOOLS/gap-sow-feature-planning/` - Creates dev-docs
- `/PROJECTS/TOOLS/dev-docs/` - Dev-docs 3-file system
- `/PROJECTS/TOOLS/sow-management/` - SoW lifecycle management

---

## License

MIT

---

**Documentation:**
- README.md (this file) - Complete documentation
- packages/user-story-generation/README.md - User Story Generator docs
- USER_STORY_GEN_IMPLEMENTATION_COMPLETE.md - Week 1 completion report
- ENHANCEMENT_PROPOSAL.md - 4-week implementation plan
- BRAINSTORM_SUMMARY.md - Executive summary

**Last Updated:** 2025-11-10 (v2.0.0 - User Story Generator added)
