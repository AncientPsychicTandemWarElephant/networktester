# Gap-SoW-Feature Planning System

**Version:** 1.0
**Created:** 2025-11-08
**Purpose:** Systematic planning workflow from problem identification to feature implementation

---

## Overview

This system provides a structured approach to planning complex software projects by breaking them down through three progressive levels of detail:

```
PHASE (e.g., "Workflow Enhancements")
  └─> GAP ANALYSIS (identify pain points)
       └─> SOW GENERATION (define work packages)
            └─> FEATURE DOCUMENTATION (implementation details)
                 └─> CODE IMPLEMENTATION
```

**Key Principle:** Each level adds more detail while maintaining traceability back to the original problem.

---

## The Three-Level System

### Level 1: Gap Analysis
**Purpose:** Identify what's missing or broken
**Output:** Gap descriptions with problem statements
**Time:** 1-2 hours for 5-7 gaps
**Owner:** Product/Planning team

### Level 2: SoW Generation
**Purpose:** Define discrete work packages
**Output:** Technical specifications for each SoW
**Time:** 2-4 hours per SoW (varies by complexity)
**Owner:** Technical architect

### Level 3: Feature Documentation
**Purpose:** Create implementation-ready dev-docs
**Output:** Plan/context/tasks files for developers
**Time:** 1-2 hours per SoW
**Owner:** Lead developer or agent

---

## When to Use This System

**✅ Use this system when:**
- Starting a new phase with multiple features
- Planning a major product enhancement
- Roadmap includes 10+ weeks of work
- Multiple developers will work in parallel
- Need to track dependencies between features

**❌ Don't use this system when:**
- Single feature or bug fix
- Work is < 20 hours total
- No parallel work needed
- Requirements are already crystal clear

---

## Complete Workflow

### Step 1: Gap Analysis (Week 0)

**Who:** Product manager, users, technical lead
**Duration:** 2-4 hours
**Output:** `docs/PHASE_X_GAP_ANALYSIS.md`

**Process:**
1. Gather user feedback and pain points
2. Review existing workflow and identify friction
3. Brainstorm solutions
4. Prioritize gaps (P0, P1, P2, P3)
5. Create GAP_INDEX.md

**Template:** `templates/GAP_ANALYSIS_TEMPLATE.md`

---

### Step 2: SoW Generation (Week 1-2)

**Who:** Technical architect or senior developer
**Duration:** 10-20 hours total (for full phase)
**Output:** `docs/sow/phase-X/gap-Y/sow-NNN-*.md` files

**Process:**
1. For each gap, identify 3-8 features
2. For each feature, create detailed SoW design doc
3. Include database schema, services, UI components
4. Estimate effort (2-3h per SoW recommended)
5. Document dependencies between SoWs
6. **IMPORTANT:** Update `docs/sow/SOW_INDEX.md` to mark Level 2 as ✅ complete

**Template:** `templates/SOW_DESIGN_TEMPLATE.md`

**⚠️ CRITICAL: Track Progress in SOW_INDEX.md**

After creating each SoW design doc, update the master registry:
```bash
# Edit docs/sow/SOW_INDEX.md
# Find the SoW row (e.g., sow-111)
# Change "Level 2" column from ⏳ to ✅
```

---

### Step 3: Feature Documentation (Week 2-3)

**Who:** Implementation team or coding agents
**Duration:** 1-2 hours per SoW
**Output:** `dev/active/sow-NNN-*/` directories with plan/context/tasks

**Process:**
1. Read SoW design doc from `docs/sow/phase-X/gap-Y/sow-NNN-*.md`
2. Create dev-docs folder: `dev/active/sow-NNN-name/`
3. Copy templates from `templates/FEATURE_DOCS_TEMPLATE/`
4. Generate 3 files: plan.md, context.md, tasks.md
5. Break down SoW into 5-10 concrete tasks
6. Identify files to create/modify
7. **IMPORTANT:** Update `docs/sow/SOW_INDEX.md` to mark Level 3 as ✅ complete
8. Ready for coding

**Template:** `templates/FEATURE_DOCS_TEMPLATE/`

**⚠️ CRITICAL: Track Progress in SOW_INDEX.md**

After completing feature docs for each SoW, update the master registry:
```bash
# Edit docs/sow/SOW_INDEX.md
# Find the SoW row (e.g., sow-111)
# Change "Level 3" column from ⏳ to ✅
```

This ensures all documentation work is properly tracked and visible to the team.

---

### Step 4: Implementation (Week 3+)

**Who:** Developers or coding agents
**Duration:** As estimated in SoWs
**Output:** Production code

**Process:**
1. Create git worktree for SoW
2. Follow dev-docs tasks checklist
3. Implement feature
4. Test and commit
5. Update tasks.md as you progress
6. Merge when complete

---

## Master Registry: SOW_INDEX.md

**⚠️ CRITICAL FOR TRACKING**

The `docs/sow/SOW_INDEX.md` file is the **single source of truth** for tracking all SoW work across all three documentation levels.

**Location:** `docs/sow/SOW_INDEX.md`

**What it tracks:**
- Level 1: Gap Analysis status (✅ when GAP_INDEX.md created)
- Level 2: SoW Design Docs status (✅ when design doc created)
- Level 3: Feature Docs status (✅ when plan/context/tasks created)
- Implementation status (🟡 Active, ✅ Done)

**When to update:**
1. ✅ After creating Gap Analysis → Mark Level 1 complete
2. ✅ After each SoW design doc → Mark that SoW's Level 2 complete
3. ✅ After each feature doc set → Mark that SoW's Level 3 complete
4. 🟡 When starting implementation → Mark SoW as Active
5. ✅ When merging code → Mark SoW as Done

**Example SOW_INDEX.md entry:**
```markdown
| ID | Feature ID | Title | Level 2 | Level 3 | Implementation | Effort |
|----|------------|-------|---------|---------|----------------|--------|
| sow-111 | G0-F1 | Project Model | ✅ | ✅ | ⏳ Planned | 2-3h |
```

**Why this matters:**
- Prevents duplicate work
- Shows overall progress at a glance
- Helps coordinate parallel work
- Documents what's complete vs pending

---

## File Structure

```
PROJECT_ROOT/
├── docs/
│   ├── PHASE_X_GAP_ANALYSIS.md           # Gap brainstorm
│   └── sow/
│       ├── SOW_INDEX.md                   # ⚠️ MASTER REGISTRY (update this!)
│       └── phase-X/
│           ├── GAP_INDEX.md               # Phase overview
│           └── gap-Y/
│               ├── GAP_Y_OVERVIEW.md      # Gap summary
│               └── sow-NNN-*.md           # Individual SoW specs
│
├── dev/
│   ├── active/
│   │   └── sow-NNN-feature-name/
│   │       ├── plan.md                    # Implementation plan
│   │       ├── context.md                 # Technical context
│   │       └── tasks.md                   # Task checklist
│   ├── completed/                         # Finished SoWs
│   └── archive/                           # Old SoWs (>30 days)
│
└── worktrees/
    └── sow-NNN-feature-name/              # Git worktree for coding
```

---

## Templates Location

All templates are in: `/home/nicktrevean/PROJECTS/TOOLS/gap-sow-feature-planning/templates/`

- `GAP_ANALYSIS_TEMPLATE.md` - For Step 1
- `GAP_INDEX_TEMPLATE.md` - For organizing gaps
- `SOW_DESIGN_TEMPLATE.md` - For Step 2
- `FEATURE_DOCS_TEMPLATE/` - For Step 3
  - `plan.md`
  - `context.md`
  - `tasks.md`

---

## Best Practices

### Gap Analysis
- ✅ Focus on user pain points, not solutions
- ✅ Prioritize ruthlessly (not everything is P0)
- ✅ Each gap should be independently valuable
- ❌ Don't mix problems and solutions
- ❌ Don't create gaps for technical debt (separate backlog)

### SoW Generation
- ✅ Keep SoWs to 2-3 hours each
- ✅ Include complete technical specs (schema, services, UI)
- ✅ Document dependencies explicitly
- ✅ Provide use cases and user stories
- ❌ Don't create SoWs > 4 hours (break them down)
- ❌ Don't skip database schema design
- ❌ Don't forget success criteria

### Feature Documentation
- ✅ Break SoW into 5-10 concrete tasks
- ✅ List every file to create/modify
- ✅ Include architecture decisions in context.md
- ✅ Update tasks.md as you work
- ❌ Don't duplicate SoW content (reference it)
- ❌ Don't create tasks like "implement feature" (too vague)

---

## Effort Estimates

### Gap Analysis
- **5-7 gaps:** 2-4 hours
- **10+ gaps:** 4-8 hours
- **Includes:** brainstorming, prioritization, documentation

### SoW Generation
- **Per SoW:** 0.5-1 hour (design doc creation)
- **Per gap:** 2-4 hours (if 4-6 SoWs per gap)
- **Full phase (40-50 SoWs):** 20-40 hours
- **Includes:** technical design, schema design, dependency mapping

### Feature Documentation
- **Per SoW:** 1-2 hours (dev-docs creation)
- **Full phase (40-50 SoWs):** 40-100 hours
- **Includes:** task breakdown, file identification, context documentation

### Implementation
- **As estimated in SoWs:** Typically 2-3 hours per SoW
- **Full phase:** 80-150 hours (depends on complexity)

**Total Phase Lifecycle:** 140-300 hours from gap analysis to completion

---

## Example: Phase 14 (FMEA Studio)

### Gap Analysis Results
- 7 gaps identified (Gap 0 - Gap 7)
- Effort: ~3 hours
- Output: `docs/sow/phase-14/GAP_INDEX.md`

### SoW Generation Results
- 47 SoWs created (sow-111 to sow-157)
- Effort: ~30 hours (detailed technical specs)
- Output: 47 markdown files in `docs/sow/phase-14/gap-*/`

### Feature Documentation (Next Step)
- 47 dev-docs folders to create
- Estimated effort: 47-94 hours
- Output: `dev/active/sow-NNN-*/` with 3 files each

### Implementation (Future Step)
- Estimated: 94-141 hours
- Using ccswarm: ~60-90 hours (parallel execution)

**Total Phase 14:** ~180-270 hours from gap analysis to production

---

## Integration with Other Systems

### SoW Management System
The SoW Management System (`/PROJECTS/TOOLS/sow-management/`) handles:
- SoW lifecycle (planned → active → completed → archived)
- Git worktree creation
- Progress tracking

**This planning system creates the SoWs; SoW Management executes them.**

### Dev-Docs System
The Dev-Docs System (`/PROJECTS/TOOLS/dev-docs/`) provides:
- Three-file structure (plan, context, tasks)
- Progress tracking during implementation
- Context preservation across sessions

**This planning system creates dev-docs; Dev-Docs System manages them during coding.**

### Execution Planning System
The Execution Planning System (`.orchestrator/execution/`) defines:
- Wave-based execution order
- Parallel vs sequential execution
- Dependency resolution
- State tracking

**This planning system creates the work; Execution Planning orchestrates how to do it.**

---

## Quick Start Guide

### For Your First Phase

**Day 1: Gap Analysis**
```bash
# 1. Brainstorm gaps with team
# 2. Use template
cp /home/nicktrevean/PROJECTS/TOOLS/gap-sow-feature-planning/templates/GAP_ANALYSIS_TEMPLATE.md \
   docs/PHASE_X_GAP_ANALYSIS.md

# 3. Fill in gaps, prioritize
# 4. Create GAP_INDEX.md
```

**Week 1: SoW Generation**
```bash
# For each gap:
# 1. Identify 4-6 features
# 2. For each feature, create SoW design doc
cp /home/nicktrevean/PROJECTS/TOOLS/gap-sow-feature-planning/templates/SOW_DESIGN_TEMPLATE.md \
   docs/sow/phase-X/gap-Y/sow-NNN-feature-name.md

# 3. Fill in all sections (use Phase 14 SoWs as reference)
# 4. Document dependencies
```

**Week 2: Feature Documentation**
```bash
# For each SoW ready to implement:
# 1. Create dev-docs folder
mkdir -p dev/active/sow-NNN-feature-name

# 2. Copy templates
cp /home/nicktrevean/PROJECTS/TOOLS/gap-sow-feature-planning/templates/FEATURE_DOCS_TEMPLATE/* \
   dev/active/sow-NNN-feature-name/

# 3. Fill in plan, context, tasks
# 4. Start coding
```

---

## Common Patterns

### Small Phase (1-2 weeks, 10-20 hours)
- 2-3 gaps
- 5-10 SoWs
- Skip formal gap analysis (just document gaps inline)
- Create SoW design docs
- Optionally skip dev-docs (small enough to hold in memory)

### Medium Phase (1-2 months, 40-80 hours)
- 5-7 gaps
- 20-40 SoWs
- Full gap analysis (use template)
- Detailed SoW design docs
- Dev-docs for complex SoWs only

### Large Phase (2-3 months, 100+ hours)
- 7-10 gaps
- 40-60 SoWs
- Full gap analysis with user research
- Complete SoW design docs for ALL features
- Dev-docs for ALL SoWs (critical for parallelization)
- Execution planning for wave coordination

---

## Success Metrics

### Gap Analysis Success
- [ ] All team members understand the problems
- [ ] Gaps are prioritized (P0, P1, P2, P3)
- [ ] Each gap has clear business value
- [ ] Dependencies between gaps identified

### SoW Generation Success
- [ ] Each SoW is 2-3 hours (testable, focused)
- [ ] Database schema complete
- [ ] Services and UI components specified
- [ ] Dependencies documented
- [ ] Success criteria clear

### Feature Documentation Success
- [ ] Tasks are concrete and actionable
- [ ] Every file to touch is listed
- [ ] Architecture decisions documented
- [ ] Can start coding immediately without questions

### Implementation Success
- [ ] All SoWs completed
- [ ] All tests pass
- [ ] Documentation updated
- [ ] Features deployed to production

---

## Troubleshooting

### "Gap analysis feels overwhelming"
- Start with top 3 pain points
- Don't overthink it
- You can add gaps later

### "SoWs are too large (>4 hours)"
- Break into sub-features
- Each SoW should be independently testable
- Aim for 2-3 hour chunks

### "Too much documentation overhead"
- For small projects, skip gap analysis
- Always create SoW design docs (critical for quality)
- Dev-docs optional for simple features

### "Losing context between levels"
- Always reference parent documents
- Use consistent naming (sow-NNN in all places)
- Keep GAP_INDEX.md and SOW_INDEX.md updated

### "Dependencies are confusing"
- Use dependency graphs (Mermaid diagrams)
- Update GAP_INDEX.md with critical path
- Mark blockers clearly (🔒 BLOCKED)

---

## References

### Related Systems
- **SoW Management:** `/PROJECTS/TOOLS/sow-management/`
- **Dev-Docs:** `/PROJECTS/TOOLS/dev-docs/`
- **Execution Planning:** `.orchestrator/execution/`

### Example Implementations
- **Phase 14:** `docs/sow/phase-14/` (47 SoWs, all 3 levels complete)
- **FMEA Studio:** Real-world example of full system usage

### Templates
- All in: `/PROJECTS/TOOLS/gap-sow-feature-planning/templates/`

---

**Last Updated:** 2025-11-08
**Maintained By:** Planning Team
**Version:** 1.0
