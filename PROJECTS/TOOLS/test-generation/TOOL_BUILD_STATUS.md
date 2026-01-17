# Test-Generation Tool - Build Status

**Started:** 2025-11-09
**Status:** 🟡 IN PROGRESS - MVP Phase 1

---

## What's Been Built

### ✅ Core CLI (test-gen.js)
- Command-line interface with `commander`
- Options: `--input`, `--dry-run`, `--force`
- File validation and error handling
- Pretty output with `chalk` and `ora`
- 7-step execution flow

### ✅ Extractor (lib/extractor.js)
- `extractTestRequirements()` - Main extraction function
- `extractFeatures()` - Extracts features from plan.md
- `extractSuccessCriteria()` - Extracts success criteria checklist
- `extractTestingTasks()` - Extracts Phase 4 testing tasks
- `extractDataModels()` - Extracts data models from context.md
- `extractAPIs()` - Extracts API endpoints from context.md
- `extractTestingPhase()` - Extracts coverage target, frameworks, duration

### ⏳ TODO - Remaining Lib Files

**lib/generator.js** - Generate test scenarios from requirements
- `generateTestScenarios(requirements)` →  Array of scenario objects
- Converts success criteria → Given/When/Then scenarios
- Assigns priorities (P0/P1/P2/P3)
- Suggests test file paths
- Target: 15-20 scenarios per feature

**lib/templates.js** - Render markdown templates
- `renderTemplate(templateName, data)` → string
- Templates:
  - `test-plan` - Test strategy (from Phase 4)
  - `test-scenarios` - Given/When/Then scenarios
  - `test-data` - Test fixtures (typical/minimal/large)
  - `coverage-matrix` - Feature → Test traceability

**lib/coverage.js** - Generate coverage matrix
- `generateCoverageMatrix(requirements, scenarios)` → coverage object
- Maps features → scenarios
- Maps success criteria → tests
- Tracks coverage percentage
- Lists gaps

---

## File Structure (Current)

```
/PROJECTS/TOOLS/test-generation/
├── package.json               ✅ Created
├── test-gen.js                ✅ Created (CLI entry point)
├── lib/
│   ├── extractor.js           ✅ Created
│   ├── generator.js           ⏳ TODO
│   ├── templates.js           ⏳ TODO
│   └── coverage.js            ⏳ TODO
├── templates/
│   ├── test-plan.md           ⏳ TODO
│   ├── test-scenarios.md      ⏳ TODO
│   ├── test-data.md           ⏳ TODO
│   └── coverage-matrix.md     ⏳ TODO
├── examples/
│   ├── input/                 ⏳ TODO (example dev-docs)
│   └── output/                ⏳ TODO (expected output)
├── README.md                  ⏳ TODO
└── QUICK_START.md             ⏳ TODO
```

---

## Next Steps

### Option A: Continue Building MVP Now
**Steps:**
1. Create `lib/generator.js` (scenario generation logic)
2. Create `lib/templates.js` (markdown rendering)
3. Create `lib/coverage.js` (coverage matrix)
4. Create 4 markdown templates
5. Create README.md + QUICK_START.md
6. Test on existing dev-docs (risk-assessment-dashboard)
7. Update FMEASTUDIO CLAUDE.md with tool docs

**Time:** ~4-6 hours remaining

### Option B: Pause and Get Approval
**Review what's built so far:**
- CLI structure and flow
- Extraction logic
- File organization

**Then proceed** with generator, templates, coverage after approval

---

## Tool Design Decisions Made

1. **CLI-first approach** - Simple `test-gen --input path` interface
2. **4 separate markdown files** - Easier to navigate than one huge file
3. **Extraction uses regex** - Simple pattern matching (no AST parsing)
4. **Dry-run mode** - Preview before writing files
5. **Force flag** - Allows overwriting existing testing/ folders
6. **Node.js ESM modules** - Modern import/export syntax
7. **Minimal dependencies** - Only commander, chalk, ora
8. **No test framework detection** - Assumes Playwright for MVP

---

## Integration Points

### With Gap-SoW-Feature Planning
- Runs after Level 3 (Feature Documentation)
- Reads from `dev/active/sow-NNN-name/`
- Creates `dev/active/sow-NNN-name/testing/`

### With Dev-Docs System
- Extends 3-file system (plan, context, tasks)
- Adds 4th folder with 4 test files
- Does NOT modify original dev-docs

### With FMEASTUDIO Project
- Will be used to generate tests for all 10 existing features
- Will be used for 7 backfilled Phase 1-7 features
- Target: 250-300 test scenarios total

---

## Success Criteria for MVP

MVP is complete when:
- [x] CLI accepts `--input` and validates directory
- [x] Extractor reads plan.md and extracts Phase 4 + criteria
- [ ] Generator creates 15-20 Given/When/Then scenarios
- [ ] Templates render all 4 markdown files correctly
- [ ] Coverage matrix maps features → scenarios
- [ ] Tool runs in < 5 seconds
- [ ] Dry-run mode works correctly
- [ ] README and QUICK_START docs complete
- [ ] Successfully tested on 1-2 real dev-docs folders

---

**Current Progress:** 35% complete (2/7 core files done)
**Estimated Time Remaining:** 4-6 hours for MVP
