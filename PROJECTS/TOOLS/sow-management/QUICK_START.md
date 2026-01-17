# SoW Management System - Quick Start Guide

## 5-Minute Setup

### 1. Copy Tool to Your Project

```bash
cd ~/my-project
cp -r /PROJECTS/TOOLS/sow-management .sow-tools
```

### 2. Create Folder Structure

```bash
mkdir -p docs/sow dev/{active,completed,archive} worktrees scripts
```

### 3. Copy Templates

```bash
cp .sow-tools/templates/SOW_INDEX.md docs/sow/
cp .sow-tools/templates/GAP_INDEX.md docs/sow/phase-14/
```

### 4. Copy Scripts

```bash
cp .sow-tools/scripts/*.sh scripts/
chmod +x scripts/*.sh
```

### 5. Customize SOW_INDEX.md

```bash
vim docs/sow/SOW_INDEX.md
# Update phase names, SoW ranges, etc.
```

## Daily Workflow

### Starting Work on a SoW

```bash
# Start sow-111
./scripts/start-sow.sh sow-111

# This creates:
# - /dev/active/sow-111-feature-name/
# - /worktrees/sow-111-feature-name/
# - feature/category/sow-111 branch
```

### Working on the SoW

```bash
# Go to worktree
cd worktrees/sow-111-feature-name

# Code, commit, repeat
git add .
git commit -m "Implement feature"

# Update tasks as you go
vim ../dev/active/sow-111-feature-name/sow-111-feature-name-tasks.md
```

### Completing the SoW

```bash
# Return to project root
cd ~/my-project

# Complete the SoW
./scripts/complete-sow.sh sow-111

# Merge the branch
git merge --no-ff feature/category/sow-111
```

### Monthly Cleanup

```bash
# Archive SoWs completed > 30 days ago
./scripts/archive-old-sows.sh

# Or dry-run first
./scripts/archive-old-sows.sh --dry-run
```

## Folder Layout After Setup

```
my-project/
├── docs/sow/
│   ├── SOW_INDEX.md              ← Master registry
│   └── phase-14/
│       ├── GAP_INDEX.md          ← Phase overview
│       └── gap-0/
│           └── sow-111-spec.md   ← SoW design docs
│
├── dev/
│   ├── active/
│   │   └── sow-111-feature/      ← Currently working on
│   ├── completed/
│   │   └── sow-101-feature/      ← Done, not yet archived
│   └── archive/
│       └── phase-13/
│           └── sow-090-feature/  ← Archived
│
├── worktrees/
│   └── sow-111-feature/          ← Git worktree (temp)
│
└── scripts/
    ├── start-sow.sh
    ├── complete-sow.sh
    └── archive-old-sows.sh
```

## SoW Numbering

Format: `sow-NNN: GX-FY - Title`

Example: `sow-111: G0-F1 - Project Model & Migration`

- `sow-111` = Sequential number
- `G0` = Gap 0
- `F1` = Feature 1 within gap
- Title = Brief description

## Status States

- ⏳ **Planned** - Design done, not started
- 🔒 **Blocked** - Waiting on dependencies
- 🟡 **Active** - Currently working on
- ✅ **Done** - Completed and merged
- 📦 **Archived** - Old, moved to archive

## Common Commands

```bash
# Start SoW with custom branch
./scripts/start-sow.sh sow-111 -b feature/custom-branch

# Complete but keep worktree
./scripts/complete-sow.sh sow-111 --keep-worktree

# Complete and auto-merge
./scripts/complete-sow.sh sow-111 --merge

# Archive after 60 days instead of 30
./scripts/archive-old-sows.sh --days 60
```

## Troubleshooting

### "Directory already exists"
```bash
# Remove old directory
rm -rf dev/active/sow-111-feature
./scripts/start-sow.sh sow-111
```

### "Worktree already exists"
```bash
# Remove old worktree
git worktree remove worktrees/sow-111-feature
./scripts/start-sow.sh sow-111
```

### "Can't find SoW in registry"
```bash
# Add to SOW_INDEX.md manually
vim docs/sow/SOW_INDEX.md
```

## Full Documentation

See `/PROJECTS/TOOLS/sow-management/README.md` for complete documentation.

---

**Created:** 2025-11-08
**Tool Location:** `/PROJECTS/TOOLS/sow-management/`
