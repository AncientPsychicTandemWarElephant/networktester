# Gap-SoW-Feature Planning - Quick Start Guide

**For:** Quickly starting a new phase using the three-level planning system

---

## TL;DR

```bash
# Phase planning workflow
Gap Analysis (2-4h)
  → SoW Generation (20-40h for full phase)
    → Feature Documentation (1-2h per SoW when ready to code)
      → Implementation (2-3h per SoW)
```

---

## Step 1: Gap Analysis (Week 0)

**Time:** 2-4 hours
**Who:** Product manager + technical lead

```bash
# Copy template
cd /home/nicktrevean/PROJECTS/[PROJECT]/
cp /home/nicktrevean/PROJECTS/TOOLS/gap-sow-feature-planning/templates/GAP_ANALYSIS_TEMPLATE.md \
   docs/PHASE_X_GAP_ANALYSIS.md

# Fill in:
# 1. Identify 5-10 gaps (pain points)
# 2. Prioritize (P0, P1, P2, P3)
# 3. Document dependencies
# 4. Estimate effort per gap
```

**Output:** `docs/PHASE_X_GAP_ANALYSIS.md`

---

## Step 2: Create GAP_INDEX.md

```bash
# Copy template
cp /home/nicktrevean/PROJECTS/TOOLS/gap-sow-feature-planning/templates/GAP_INDEX_TEMPLATE.md \
   docs/sow/phase-X/GAP_INDEX.md

# Fill in:
# 1. List all gaps
# 2. Show dependencies (critical path)
# 3. Create roadmap (Month 1, 2, 3)
# 4. Define success metrics
```

**Output:** `docs/sow/phase-X/GAP_INDEX.md`

**⚠️ IMPORTANT:** After creating GAP_INDEX.md, update `docs/sow/SOW_INDEX.md`:
- Mark Phase X as "Planning Started"
- Update Level 1 status to ✅ for the phase

---

## Step 3: SoW Generation (Week 1-2)

**Time:** 20-40 hours (for full phase)
**Who:** Technical architect

**For each gap (repeat 5-10 times):**

```bash
# Create gap directory
mkdir -p docs/sow/phase-X/gap-Y

# For each feature in the gap (repeat 3-8 times):
cp /home/nicktrevean/PROJECTS/TOOLS/gap-sow-feature-planning/templates/SOW_DESIGN_TEMPLATE.md \
   docs/sow/phase-X/gap-Y/sow-NNN-gY-fZ-feature-name.md

# Fill in (refer to Phase 14 SoWs for examples):
# 1. Executive summary with use case
# 2. User story with acceptance criteria
# 3. Database schema (Prisma models)
# 4. Backend service (TypeScript class)
# 5. API routes (Express endpoints)
# 6. Frontend component (React + MUI)
# 7. Implementation phases
# 8. Success criteria
# 9. Dependencies
```

**Output:** 40-50 SoW design documents in `docs/sow/phase-X/gap-*/`

**Example Reference:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/docs/sow/phase-14/`

---

## Step 4: Feature Documentation (As Needed)

**Time:** 1-2 hours per SoW
**Who:** Developer or coding agent
**When:** Right before implementing a SoW

```bash
# For SoW you're about to implement:
SOW_NUM=111
SOW_NAME="g0-f1-project-model"

# Create dev-docs folder
mkdir -p dev/active/sow-${SOW_NUM}-${SOW_NAME}

# Copy templates
cp /home/nicktrevean/PROJECTS/TOOLS/gap-sow-feature-planning/templates/FEATURE_DOCS_TEMPLATE/* \
   dev/active/sow-${SOW_NUM}-${SOW_NAME}/

# Fill in 3 files:
# 1. plan.md - Implementation phases, timeline
# 2. context.md - Architecture decisions, technical details
# 3. tasks.md - Concrete checklist of work
```

**Output:** `dev/active/sow-NNN-name/` with 3 files

---

## Step 5: Implementation

**Time:** 2-3 hours per SoW
**Who:** Developer or coding agent

```bash
# Create git worktree (optional but recommended)
git worktree add worktrees/sow-${SOW_NUM}-${SOW_NAME} -b feature/sow-${SOW_NUM}

# Work in worktree
cd worktrees/sow-${SOW_NUM}-${SOW_NAME}

# Follow tasks.md checklist:
# 1. Database schema
# 2. Backend service
# 3. API routes
# 4. Frontend component
# 5. Testing

# Update tasks.md as you go
# Mark tasks complete with ✅

# When done:
git add .
git commit -m "feat(sow-${SOW_NUM}): implement ${SOW_NAME}"
git push

# Return to main directory
cd ../..

# Merge if successful
git merge --no-ff feature/sow-${SOW_NUM}

# Clean up
git worktree remove worktrees/sow-${SOW_NUM}-${SOW_NAME}
```

---

## Sizing Guidelines

### Small Phase (1-2 weeks)
- **Gaps:** 2-3
- **SoWs:** 5-10
- **Effort:** 10-20 hours total
- **Skip:** Gap analysis (just inline)
- **Do:** SoW design docs + dev-docs

### Medium Phase (1-2 months)
- **Gaps:** 5-7
- **SoWs:** 20-40
- **Effort:** 40-80 hours total
- **Do:** Full gap analysis, all SoW docs
- **Optional:** Dev-docs (only for complex SoWs)

### Large Phase (2-3 months) ← Like Phase 14
- **Gaps:** 7-10
- **SoWs:** 40-60
- **Effort:** 100+ hours total
- **Do:** Everything (gap analysis, all SoWs, all dev-docs)
- **Critical:** Needed for parallel execution

---

## Common Patterns

### Pattern 1: Sequential Gaps
```
Gap 0 (BLOCKER) → Gap 1 → Gap 2 → Gap 3
```
- Work on one gap at a time
- Complete all SoWs in Gap 0 before Gap 1
- Simple, predictable, but slower

### Pattern 2: Parallel After Foundation
```
Gap 0 (BLOCKER) ─┬─> Gap 1 (parallel)
                 ├─> Gap 2 (parallel)
                 └─> Gap 3 (parallel)
```
- Gap 0 creates foundation (e.g., database models)
- Gaps 1-3 build on foundation (can run in parallel)
- Faster, requires coordination

### Pattern 3: Wave-Based
```
Wave 1: Gap 0 (sequential)
Wave 2: Gap 1 + Gap 2 (parallel)
Wave 3: Gap 3 + Gap 4 + Gap 5 (parallel)
```
- Best for large phases
- Maximizes parallelization
- Requires execution planning (see .orchestrator/execution/)

---

## Tools Reference

| Tool | Purpose | Location |
|------|---------|----------|
| **Gap-SoW-Feature Planning** | Planning workflow | `/PROJECTS/TOOLS/gap-sow-feature-planning/` |
| **SoW Management** | SoW lifecycle | `/PROJECTS/TOOLS/sow-management/` |
| **Dev-Docs** | Context preservation | `/PROJECTS/TOOLS/dev-docs/` |
| **Execution Planning** | Parallelization | `.orchestrator/execution/` |

---

## Example: Phase 14 Timeline

**Week 0:** Gap analysis (3 hours)
- Identified 7 gaps
- Created GAP_INDEX.md

**Week 1-2:** SoW generation (30 hours)
- Created 47 SoW design docs
- Full technical specifications

**Week 3:** Feature docs (not started yet)
- Will create 47 dev-docs folders
- 1-2h per SoW = 47-94 hours

**Week 4-12:** Implementation (estimated 100+ hours)
- Using ccswarm for parallel execution
- ~60-90 hours with parallelization

**Total:** ~180-270 hours from gap analysis to production

---

## Quick Checklist

Starting a new phase? Check these off:

### Planning Phase
- [ ] Gap analysis document created
- [ ] GAP_INDEX.md created with all gaps
- [ ] Dependencies mapped (critical path identified)
- [ ] Success metrics defined

### SoW Generation Phase
- [ ] Directory structure created: `docs/sow/phase-X/gap-*/`
- [ ] SoW design doc for each feature (40-50 docs)
- [ ] Each SoW has: schema, service, API, UI, tests
- [ ] Dependencies documented (depends on, blocks)
- [ ] Effort estimated (2-3h per SoW)

### Feature Documentation Phase
- [ ] Dev-docs created for first SoW to implement
- [ ] plan.md filled out (phases, timeline)
- [ ] context.md filled out (architecture, decisions)
- [ ] tasks.md filled out (concrete checklist)

### Implementation Phase
- [ ] Git worktree created
- [ ] Following tasks.md checklist
- [ ] Updating tasks.md as you go
- [ ] Tests passing
- [ ] Merged to main when complete

---

## Need Help?

**Full documentation:** `/PROJECTS/TOOLS/gap-sow-feature-planning/README.md`

**Templates:**
- Gap Analysis: `templates/GAP_ANALYSIS_TEMPLATE.md`
- GAP Index: `templates/GAP_INDEX_TEMPLATE.md`
- SoW Design: `templates/SOW_DESIGN_TEMPLATE.md`
- Feature Docs: `templates/FEATURE_DOCS_TEMPLATE/`

**Real Example:** Phase 14 in FMEA Studio
- Gap analysis: `docs/sow/phase-14/GAP_INDEX.md`
- SoW designs: `docs/sow/phase-14/gap-*/sow-*.md`
- 47 complete SoW design docs to reference

---

**Last Updated:** 2025-11-08
