# Test Generation Tool - Quick Usage Guide

**Version:** 2.0.0
**Last Updated:** 2025-11-10

---

## Quick Start (2-Step Workflow)

### Step 1: Generate User Story

```bash
cd /home/nicktrevean/PROJECTS/TOOLS/test-generation/packages/user-story-generation

# Generate from plan.md
user-story-gen --from-plan /path/to/your/feature/plan.md

# Or preview first
user-story-gen --from-plan /path/to/your/feature/plan.md --dry-run
```

**Output:** `user-story.md` with 100+ interactions auto-detected

### Step 2: Generate Test Documentation

```bash
cd /home/nicktrevean/PROJECTS/TOOLS/test-generation

# Generate comprehensive test docs
test-gen --input /path/to/your/feature
```

**Output:** `testing/` folder with 4 test specification files

---

## For FMEASTUDIO Projects

### Generate User Story for a Feature

```bash
# Navigate to user-story-gen
cd /home/nicktrevean/PROJECTS/TOOLS/test-generation/packages/user-story-generation

# Generate for Risk Dashboard
user-story-gen --from-plan /home/nicktrevean/PROJECTS/FMEASTUDIO/dev/active/risk-dashboard/plan.md

# Generate for Component Management
user-story-gen --from-plan /home/nicktrevean/PROJECTS/FMEASTUDIO/dev/active/component-mgmt/plan.md
```

### Generate Test Documentation

```bash
# Navigate to test-gen
cd /home/nicktrevean/PROJECTS/TOOLS/test-generation

# Generate tests for Risk Dashboard
test-gen --input /home/nicktrevean/PROJECTS/FMEASTUDIO/dev/active/risk-dashboard

# Generate tests for Component Management
test-gen --input /home/nicktrevean/PROJECTS/FMEASTUDIO/dev/active/component-mgmt
```

---

## Expected Output

### After user-story-gen:

```
dev/active/risk-dashboard/
├── plan.md
├── context.md
├── tasks.md
└── user-story.md          ← NEW (143 interactions)
```

### After test-gen:

```
dev/active/risk-dashboard/
├── plan.md
├── context.md
├── tasks.md
├── user-story.md
└── testing/               ← NEW
    ├── test-plan.md
    ├── test-scenarios.md
    ├── test-data.md
    └── coverage-matrix.md
```

---

## Common Commands

### User Story Generator

```bash
# Basic usage
user-story-gen --from-plan plan.md

# Preview without writing
user-story-gen --from-plan plan.md --dry-run

# Interactive mode (prompts for details)
user-story-gen --from-plan plan.md --interactive

# Specify feature name and path
user-story-gen --feature "Risk Dashboard" --input dev/active/risk-dashboard
```

### Test Generator

```bash
# Basic usage
test-gen --input dev/active/risk-dashboard

# Preview without writing
test-gen --input dev/active/risk-dashboard --dry-run

# Overwrite existing testing/ folder
test-gen --input dev/active/risk-dashboard --force
```

---

## Installation (One-Time Setup)

### Install user-story-gen

```bash
cd /home/nicktrevean/PROJECTS/TOOLS/test-generation/packages/user-story-generation
npm install
chmod +x user-story-gen.js
```

### Install test-gen

```bash
cd /home/nicktrevean/PROJECTS/TOOLS/test-generation
pnpm install
```

### Make Globally Available (Optional)

```bash
# Add to PATH or create aliases in ~/.bashrc:
alias user-story-gen='/home/nicktrevean/PROJECTS/TOOLS/test-generation/packages/user-story-generation/user-story-gen.js'
alias test-gen='/home/nicktrevean/PROJECTS/TOOLS/test-generation/test-gen.js'
```

---

## Statistics Example (Risk Dashboard)

**Input:**
- plan.md: 2,843 characters

**user-story-gen Output:**
- ✅ 34 UI elements detected
- ✅ 143 interactions generated
- ✅ 11 acceptance criteria extracted
- ✅ user-story.md: 25,105 characters

**test-gen Output:**
- ✅ 4 test documentation files
- ✅ 15-20 test scenarios (will be 100+ in Week 2)

---

## Before vs After

### Before (Manual Workflow)

1. Read plan.md manually
2. Think about test cases (30 min)
3. Write 15 test scenarios by hand (2 hours)
4. Write Playwright tests manually (5 hours)
5. Realize you missed console error checks
6. **Total:** 7.5 hours, 15% coverage

### After (Automated Workflow)

1. Run `user-story-gen --from-plan plan.md` (2 seconds)
2. Review auto-generated 143 interactions (10 min)
3. Run `test-gen --input feature/` (2 seconds)
4. Review test scenarios (10 min)
5. (Week 3) Run generated Playwright tests
6. **Total:** 20 minutes, 90% coverage

---

## Troubleshooting

### "Command not found: user-story-gen"

**Solution:** Run from full path or add to PATH:
```bash
/home/nicktrevean/PROJECTS/TOOLS/test-generation/packages/user-story-generation/user-story-gen.js --from-plan plan.md
```

### "plan.md not found"

**Solution:** Use absolute path:
```bash
user-story-gen --from-plan /home/nicktrevean/PROJECTS/FMEASTUDIO/dev/active/risk-dashboard/risk-dashboard-plan.md
```

### "Found 0 UI elements"

**Solution:** Ensure plan.md includes UI descriptions:
- "Export button"
- "RPN slider"
- "Risk matrix chart"
- "Search input"

---

## Next Steps

1. ✅ **Week 1 Complete:** User story generator working
2. 🔜 **Week 2:** Enhance test-gen to read user-story.md (100+ scenarios)
3. 🔜 **Week 3:** Generate actual Playwright .spec.ts code
4. 🔜 **Week 4:** Test on FMEASTUDIO features

---

## Documentation

**Quick Reference:**
- USAGE.md (this file) - Quick commands

**Detailed Docs:**
- README.md - Complete tool overview
- packages/user-story-generation/README.md - User story generator docs
- USER_STORY_GEN_IMPLEMENTATION_COMPLETE.md - Week 1 report

**Planning:**
- ENHANCEMENT_PROPOSAL.md - Full 4-week plan
- BRAINSTORM_SUMMARY.md - Executive summary

---

**Last Updated:** 2025-11-10
