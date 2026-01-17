# SoW Management System

**Version:** 1.0.0
**Created:** 2025-11-08
**Purpose:** Organize and manage Statements of Work (SoWs) across project phases and features

---

## Overview

The SoW Management System provides a structured approach to organizing work across:
- **Phases** (major product iterations)
- **Gaps** (workflow pain points to solve)
- **Features** (user-facing capabilities)
- **SoWs** (individual work items, 2-3 hours each)

### Key Benefits

✅ **Clear Hierarchy** - Phases → Gaps → Features → SoWs
✅ **Tracking** - Master registry shows all work at a glance
✅ **Lifecycle Management** - PLANNED → ACTIVE → COMPLETED → ARCHIVED
✅ **Parallel Work** - Multiple teams can work on different SoWs simultaneously
✅ **Context Preservation** - Design docs stay permanent, dev-docs lifecycle-managed
✅ **Git Integration** - Each SoW gets its own worktree/branch

---

## Folder Structure

```
YOUR_PROJECT/
├── docs/sow/                          # Permanent design documentation
│   ├── SOW_INDEX.md                   # Master registry of all SoWs
│   ├── phase-14/
│   │   ├── GAP_INDEX.md              # Overview of all gaps in this phase
│   │   └── gap-0/
│   │       ├── GAP_0_OVERVIEW.md     # Gap analysis and architecture
│   │       └── sow-111-g0-f1-project-model.md  # Individual SoW spec
│   └── phase-15/
│       └── ...
│
├── dev/                               # Lifecycle-managed dev-docs
│   ├── active/                        # Currently being worked on
│   │   └── sow-111-g0-f1-to-f4/
│   │       ├── plan.md
│   │       ├── context.md
│   │       └── tasks.md
│   ├── completed/                     # Recently completed (< 30 days)
│   │   └── sow-101-f3-api-routes/
│   └── archive/                       # Older completed work
│       ├── phase-13/
│       └── phase-14/
│
├── worktrees/                         # Temporary git worktrees
│   └── sow-111-g0-f1/                # Deleted after merge
│
└── scripts/                           # Automation scripts
    ├── start-sow.sh
    ├── complete-sow.sh
    └── archive-old-sows.sh
```

---

## SoW Numbering Convention

### Format: `sow-NNN: GX-FY - Title`

**Example:** `sow-111: G0-F1 - Project Model & Migration`

**Components:**
- `sow-NNN` - Sequential number (global across project)
- `GX` - Gap number (0-9+)
- `FY` - Feature number within gap (1-9+)
- `Title` - Brief description

### Number Allocation

Reserve ranges for each gap/phase:

```
001-010  Phase 1-7    Foundation
011-040  Phase 8-11   Core features
041-080  Phase 12-13  Dashboard
081-110  Phase 13S    Advanced
111-114  Gap 0        Multi-project (4 SoWs)
115-122  Gap 1        FMEA Wizard (8 SoWs)
123-127  Gap 2        Completeness (5 SoWs)
128-200  Gaps 3-7     Reserved
201-250  Phase 15     Future
```

---

## SoW Lifecycle States

### State Diagram

```
PLANNED ──start-sow.sh──> ACTIVE ──complete-sow.sh──> COMPLETED ──30 days──> ARCHIVED
   ↓                         ↓                            ↓                      ↓
docs/sow/              dev/active/                 dev/completed/         dev/archive/
(permanent)           + worktrees/                  (no worktree)          (permanent)
```

### State Details

#### PLANNED
**Location:** `/docs/sow/phase-X/gap-Y/`
**Contains:** Design docs, analysis, SoW specs
**Purpose:** What to build and why
**Lifespan:** Permanent (never deleted)

#### ACTIVE
**Location:** `/dev/active/sow-NNN-feature/`
**Contains:** plan.md, context.md, tasks.md (dev-docs)
**Worktree:** `/worktrees/sow-NNN-feature/` (git worktree)
**Branch:** `feature/category/sow-NNN-feature`
**Purpose:** Implementation in progress
**Lifespan:** Until completion (hours to days)

#### COMPLETED
**Location:** `/dev/completed/sow-NNN-feature/`
**Contains:** Final dev-docs (archived state)
**Worktree:** Deleted
**Branch:** Merged and optionally deleted
**Purpose:** Recent reference (troubleshooting)
**Lifespan:** 30 days

#### ARCHIVED
**Location:** `/dev/archive/phase-X/sow-NNN-feature/`
**Contains:** Final dev-docs
**Purpose:** Historical record
**Lifespan:** Permanent

---

## Quick Start

### 1. Set Up Your Project

```bash
# Copy this tool to your project
cp -r /PROJECTS/TOOLS/sow-management ~/my-project/.sow-tools

# Create folder structure
mkdir -p docs/sow dev/{active,completed,archive} worktrees scripts

# Copy templates
cp .sow-tools/templates/SOW_INDEX.md docs/sow/
cp .sow-tools/templates/GAP_INDEX.md docs/sow/phase-X/
cp .sow-tools/scripts/*.sh scripts/
chmod +x scripts/*.sh
```

### 2. Create Your First Gap

```bash
# 1. Create gap folder
mkdir -p docs/sow/phase-14/gap-0

# 2. Write gap analysis
cat > docs/sow/phase-14/gap-0/GAP_0_OVERVIEW.md << 'EOF'
# Gap 0: Multi-Project Support

**Problem:** App has no concept of projects...
**Solution:** Add Project model as top-level container...
**Features:** 4 features (sow-111 to sow-114)
EOF

# 3. Update registries
# Edit docs/sow/SOW_INDEX.md
# Edit docs/sow/phase-14/GAP_INDEX.md
```

### 3. Start Working on a SoW

```bash
# Start sow-111
./scripts/start-sow.sh sow-111

# This creates:
# - /dev/active/sow-111-g0-f1-project-model/
# - /worktrees/sow-111-g0-f1-project-model/
# - feature/multi-project/sow-111-g0-f1-project-model branch
```

### 4. Complete a SoW

```bash
# Complete sow-111
./scripts/complete-sow.sh sow-111

# This:
# - Moves dev-docs to /dev/completed/
# - Deletes worktree
# - Updates SOW_INDEX.md status
```

### 5. Archive Old SoWs

```bash
# Auto-archive SoWs completed > 30 days ago
./scripts/archive-old-sows.sh
```

---

## File Templates

### SOW_INDEX.md Template

```markdown
# SoW Index - Master Registry

**Last Updated:** YYYY-MM-DD
**Total SoWs:** X
**Active SoWs:** Y
**Completed:** Z

## Phase 14: Workflow Enhancements (SoW 111-200)

### Gap 0: Multi-Project Support (SoW 111-114)

| ID | Feature ID | Title | Status | Owner | Effort | Started | Completed |
|----|------------|-------|--------|-------|--------|---------|-----------|
| sow-111 | G0-F1 | Project Model & Migration | ⏳ Planned | - | 2-3h | - | - |
| sow-112 | G0-F2 | Project CRUD Service | ⏳ Planned | - | 2-3h | - | - |
```

### GAP_INDEX.md Template

```markdown
# Phase 14: Workflow Enhancements - Gap Index

**Total Gaps:** 7
**Total SoWs:** 47
**Status:** Planning complete

## Gap 0: Multi-Project Support

**SoW Range:** 111-114 (4 SoWs)
**Effort:** 8-12 hours
**Priority:** P0 - BLOCKER
**Status:** ⏳ Ready to start
```

### Dev-Docs Template (plan.md)

```markdown
# SoW-111: G0-F1 - Project Model & Migration

**Implementation Plan**

## Executive Summary
[1-2 paragraphs: what, why, how]

## Implementation Phases
1. Phase 1: Database Schema (1h)
2. Phase 2: Migration (0.5h)
3. Phase 3: Testing (0.5h)

## Success Criteria
- [ ] Prisma migration applied
- [ ] All tests pass
```

---

## Scripts Reference

### start-sow.sh

**Usage:** `./scripts/start-sow.sh sow-111`

**What it does:**
1. Creates `/dev/active/sow-111-feature/` with dev-docs templates
2. Creates git worktree at `/worktrees/sow-111-feature/`
3. Creates feature branch `feature/category/sow-111-feature`
4. Updates SOW_INDEX.md status to ACTIVE

**Options:**
- `-b, --branch NAME` - Custom branch name
- `-c, --category CAT` - Custom category (default: feature name)

### complete-sow.sh

**Usage:** `./scripts/complete-sow.sh sow-111`

**What it does:**
1. Moves `/dev/active/sow-111-feature/` → `/dev/completed/`
2. Deletes worktree `/worktrees/sow-111-feature/`
3. Updates SOW_INDEX.md:
   - Status → COMPLETED
   - Completed date → today
4. Optionally prompts to merge branch

**Options:**
- `--keep-worktree` - Don't delete worktree
- `--merge` - Auto-merge branch to main

### archive-old-sows.sh

**Usage:** `./scripts/archive-old-sows.sh [--days N]`

**What it does:**
1. Finds SoWs in `/dev/completed/` older than N days (default: 30)
2. Moves to `/dev/archive/phase-X/`
3. Updates SOW_INDEX.md status to ARCHIVED

**Options:**
- `--days N` - Archive after N days (default: 30)
- `--dry-run` - Show what would be archived without doing it

---

## Integration with Dev-Docs System

The SoW Management System uses the [dev-docs system](../dev-docs/README.md) for implementation tracking.

**Key Differences:**
- **Design docs** (in `/docs/sow/`) = WHAT and WHY
- **Dev-docs** (in `/dev/`) = HOW and PROGRESS

**Workflow:**
1. Write design docs in `/docs/sow/phase-X/gap-Y/`
2. Run `start-sow.sh` to create dev-docs in `/dev/active/`
3. Dev-docs reference design docs (don't duplicate!)
4. Update `tasks.md` as you work
5. Run `complete-sow.sh` when done

---

## Best Practices

### Naming Conventions

✅ **Good:**
- `sow-111-g0-f1-project-model`
- `sow-115-g1-f1-wizard-welcome`
- `sow-123-g2-f1-completeness-dashboard`

❌ **Bad:**
- `feature-111` (no context)
- `multi-project-support` (no SoW number)
- `111` (not self-documenting)

### SoW Sizing

**Target:** 2-3 hours per SoW (one focused work session)

**Too small:** `sow-111: Add button` (15 minutes)
**Too large:** `sow-111: Rewrite entire frontend` (40 hours)
**Just right:** `sow-111: Project model & migration` (2-3 hours)

### Branch Naming

**Pattern:** `feature/category/sow-NNN-brief-name`

**Examples:**
- `feature/multi-project/sow-111-g0-f1-project-model`
- `feature/wizard/sow-115-g1-f1-welcome-screen`
- `feature/completeness/sow-123-g2-f1-dashboard`

**Categories:**
- Core domain area (multi-project, wizard, etc.)
- Keeps related branches grouped in git log
- Easy to find all work for a feature set

### Registry Updates

**When to update SOW_INDEX.md:**
- ✅ SoW state changes (PLANNED → ACTIVE → COMPLETED)
- ✅ Owner assigned
- ✅ Dates updated (started, completed)
- ✅ New SoWs added

**When to update GAP_INDEX.md:**
- ✅ Gap priority changes
- ✅ Gap blocked/unblocked
- ✅ Effort estimate refined
- ✅ New gaps discovered

---

## Troubleshooting

### "SoW directory already exists"

**Problem:** `/dev/active/sow-111-feature/` already exists

**Solution:**
```bash
# Check if work is in progress
ls /dev/active/sow-111-feature/

# If it's old/abandoned, remove it
rm -rf /dev/active/sow-111-feature/
./scripts/start-sow.sh sow-111
```

### "Worktree already exists"

**Problem:** Git worktree wasn't cleaned up

**Solution:**
```bash
# List worktrees
git worktree list

# Remove old worktree
git worktree remove worktrees/sow-111-feature

# Try again
./scripts/start-sow.sh sow-111
```

### "Can't find SoW in registry"

**Problem:** SOW_INDEX.md doesn't have entry for sow-111

**Solution:**
```bash
# Add entry manually
vim docs/sow/SOW_INDEX.md

# Add row:
# | sow-111 | G0-F1 | Project Model | ⏳ Planned | - | 2-3h | - | - |
```

---

## Migration Guide

### Migrating Existing Project

If you have an existing project without SoW organization:

**Step 1: Create folder structure**
```bash
mkdir -p docs/sow dev/{active,completed,archive} scripts
```

**Step 2: Identify existing work**
```bash
# List all feature branches
git branch -a | grep feature/

# Map to SoW numbers (decide numbering)
# feature/wizard → sow-115 to sow-122
# feature/dashboard → sow-123 to sow-127
```

**Step 3: Create registries**
```bash
# Copy templates
cp .sow-tools/templates/SOW_INDEX.md docs/sow/
cp .sow-tools/templates/GAP_INDEX.md docs/sow/phase-X/

# Fill in existing work
vim docs/sow/SOW_INDEX.md
```

**Step 4: Move documentation**
```bash
# Move design docs
mv docs/wizard/ docs/sow/phase-14/gap-1/

# Rename dev-docs (if using dev-docs system)
mv dev/active/wizard/ dev/active/sow-115-g1-f1-wizard-welcome/
```

---

## Examples

See `/examples/` directory for:
- Complete SOW_INDEX.md example
- Complete GAP_INDEX.md example
- Sample dev-docs for a full SoW
- Example git workflow

---

## Version History

- **1.0.0** (2025-11-08) - Initial release
  - Folder structure defined
  - Registry templates created
  - Lifecycle scripts implemented
  - Documentation completed

---

## License

MIT License - Use freely in your projects

---

## Contributing

This tool is maintained at `/PROJECTS/TOOLS/sow-management/`

**Improvements welcome:**
- Additional scripts
- Better templates
- Integration with other tools
- Bug fixes

---

**Created by:** FMEAstudio Project Team
**Last Updated:** 2025-11-08
**Repository:** `/PROJECTS/TOOLS/sow-management/`
