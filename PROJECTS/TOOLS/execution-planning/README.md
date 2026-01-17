# Execution Planning System

**Version:** 1.0
**Created:** 2025-11-08
**Status:** Production-Ready Tool

---

## Overview

The **Execution Planning System** is a workflow orchestration tool that bridges the gap between high-level planning (Gaps → SoWs → Features) and actual code execution by coding agents.

**Purpose:** Define execution order, manage dependencies, enable parallel work via ccswarm.

**Key Features:**
- Wave-based execution planning (sequential or parallel)
- Dependency tracking and visualization
- State management (current wave, progress tracking)
- Scripts for workflow automation
- TUI integration for real-time monitoring

---

## When to Use This Tool

✅ **Use when:**
- You have multiple SoWs ready to execute
- Some SoWs can run in parallel, others must be sequential
- You need to track execution dependencies
- You want to visualize work order and progress
- Using ccswarm for parallel agent execution

❌ **Don't use when:**
- Single SoW with no dependencies (just execute it)
- Ad-hoc exploration or experimentation
- Planning phase (this is for EXECUTION planning, not feature planning)

---

## Core Concepts

### 1. Execution Plan

A **human-readable Markdown document** that defines:
- **Waves** - Groups of SoWs executed together
- **Mode** - Sequential (1 agent) or Parallel (multiple agents)
- **Dependencies** - What must complete before this wave starts
- **Rationale** - WHY this execution order
- **Exit Criteria** - Definition of done

**Location:** `.orchestrator/execution/plans/phase-N-execution.md`

### 2. Waves

A **wave** is a batch of SoWs executed together:

- **Sequential Wave** - One SoW at a time (dependencies, complex work)
- **Parallel Wave** - Multiple SoWs via ccswarm (independent work)

**Example:**
```
Wave 1: Foundation (Sequential)
  └─ sow-111 (creates schema needed by all)

Wave 2: Services (Parallel - 3 agents)
  ├─ sow-112 (Agent A - CRUD)
  ├─ sow-113 (Agent B - Updates)
  └─ sow-114 (Agent C - Frontend)
```

### 3. State Tracking

**current-wave.txt** - Simple text file with current wave ID
**progress.json** - Machine-readable state (waves, SoWs, timestamps)

**Location:** `.orchestrator/execution/state/`

### 4. Scripts

Automation scripts for workflow management:
- `next-available.sh` - Show current state
- `start-wave.sh` - Launch parallel agents
- `complete-sow.sh` - Mark SoW complete

**Location:** `.orchestrator/execution/scripts/`

---

## Folder Structure

```
.orchestrator/
├── execution/
│   ├── plans/
│   │   ├── TEMPLATE.md                  # Template for new plans
│   │   ├── phase-14-execution.md        # Phase 14 wave plan
│   │   └── phase-15-execution.md        # Future phases
│   │
│   ├── state/
│   │   ├── current-wave.txt             # "wave-2"
│   │   ├── progress.json                # Detailed state
│   │   ├── history.log                  # Completed waves
│   │   └── README.md                    # State file docs
│   │
│   └── scripts/
│       ├── next-available.sh            # Show execution status
│       ├── start-wave.sh                # Launch wave
│       ├── complete-sow.sh              # Mark SoW done
│       ├── update-progress.sh           # Update progress.json
│       └── README.md                    # Script documentation
│
└── monitor-dashboard.sh                 # TUI (reads execution plan)
```

---

## Execution Plan Format

### Template Structure

```markdown
# Phase N Execution Plan

**Author:** Work Planner Claude
**Created:** YYYY-MM-DD
**Analyzed:** [source docs]

## Analysis Summary
- X Gaps identified
- Y SoWs planned
- Z features in dev-docs
- Critical path: [description]
- Estimated: N hours (with parallelization: M hours wall time)

---

## Execution Waves

### Wave 1: [Name]
**Mode:** SEQUENTIAL | PARALLEL (N agents)
**Rationale:** [Why this execution order]
**Duration:** [estimate]
**Depends on:** [previous wave or "Nothing"]

#### SoWs in this wave:

1. **sow-NNN: GX-FY - Title** [→ Agent Slot A]
   - **Path:** `dev/active/sow-NNN-feature/`
   - **Depends on:** [other SoWs]
   - **Files affected:** [list key files]
   - **Estimated:** [hours]

#### Exit Criteria:
- [ ] [Criterion 1]
- [ ] [Criterion 2]
- [ ] Tests pass
- [ ] No merge conflicts

---

### Wave 2: [Name]
...

---

## Dependency Graph

```
[ASCII visualization of dependencies]
```
```

### Key Sections Explained

**Analysis Summary**
- High-level overview of what's being executed
- Total scope and critical path

**Execution Waves**
- Each wave = one execution batch
- Mode determines parallelization
- Rationale explains WHY (crucial for future reference)

**SoWs in this wave**
- Individual work items
- Dependencies explicitly stated
- File conflicts avoided by design

**Exit Criteria**
- Checklist of "done" conditions
- Prevents incomplete waves
- Ensures quality gates

**Dependency Graph**
- Visual representation
- Easy to understand flow
- Identifies critical path

---

## State File Formats

### current-wave.txt

Simple text file with current wave ID:

```
wave-2
```

**Usage:** Easy to read/write from scripts

### progress.json

Detailed machine-readable state:

```json
{
  "phase": 14,
  "current_wave": "wave-2",
  "total_waves": 7,
  "total_sows": 50,
  "started_at": "2025-11-08T12:00:00Z",

  "waves": {
    "wave-1": {
      "name": "Foundation",
      "status": "completed",
      "started_at": "2025-11-08T12:00:00Z",
      "completed_at": "2025-11-08T14:30:00Z",
      "sows": {
        "sow-111": {
          "status": "completed",
          "started_at": "2025-11-08T12:00:00Z",
          "completed_at": "2025-11-08T14:30:00Z",
          "agent": "sequential"
        }
      }
    },

    "wave-2": {
      "name": "Multi-Project Services",
      "status": "active",
      "mode": "parallel",
      "started_at": "2025-11-08T15:00:00Z",
      "sows": {
        "sow-112": {
          "status": "active",
          "started_at": "2025-11-08T15:00:00Z",
          "agent": "A"
        },
        "sow-113": {
          "status": "active",
          "started_at": "2025-11-08T15:00:00Z",
          "agent": "B"
        },
        "sow-114": {
          "status": "active",
          "started_at": "2025-11-08T15:00:00Z",
          "agent": "C"
        }
      }
    }
  }
}
```

**Usage:** Scripts read/write, TUI displays

---

## Scripts

### `next-available.sh`

**Purpose:** Show current execution status

**Usage:**
```bash
.orchestrator/execution/scripts/next-available.sh
```

**Output:**
```
📋 EXECUTION STATUS - Phase 14

Current Wave: wave-2 (ACTIVE)
Progress: 1/7 waves complete (14%)

✅ Wave 1: Foundation - Complete
   └─ sow-111 ✅ (completed 2025-11-08 14:30)

🟡 Wave 2: Multi-Project Services - IN PROGRESS
   ├─ sow-112 🟡 Agent A (started 15:00)
   ├─ sow-113 🟡 Agent B (started 15:00)
   └─ sow-114 🟡 Agent C (started 15:00)

🔒 Wave 3: FMEA Wizard - BLOCKED
   └─ Waiting for Wave 2 to complete

💡 NEXT ACTIONS:
   - Monitor Wave 2 agents (check worktrees)
   - Once all 3 complete, run: ./start-wave.sh wave-3
```

---

### `start-wave.sh`

**Purpose:** Launch agents for a wave

**Usage:**
```bash
.orchestrator/execution/scripts/start-wave.sh wave-2 [--force]
```

**Behavior:**
1. Check dependencies (block if previous wave incomplete)
2. Create git worktrees for parallel SoWs
3. Launch ccswarm agents (if parallel wave)
4. Update state files
5. Display monitoring instructions

**Flags:**
- `--force` - Skip dependency checks (use with caution)

---

### `complete-sow.sh`

**Purpose:** Mark SoW as complete, update state

**Usage:**
```bash
.orchestrator/execution/scripts/complete-sow.sh sow-112
```

**Behavior:**
1. Mark SoW as complete in progress.json
2. Record completion timestamp
3. Check if entire wave is complete
4. If wave complete, prompt to start next wave
5. Update TUI state

---

## Workflow

### Step 1: Create Execution Plan

**Who:** Work Planner Claude

**Process:**
1. Analyze dev-docs features after planning session
2. Identify dependencies between SoWs
3. Group SoWs into waves (sequential vs parallel)
4. Write execution plan using template
5. Document rationale for each wave

**Output:** `.orchestrator/execution/plans/phase-N-execution.md`

---

### Step 2: Initialize State

**Who:** Work Planner or Developer

**Process:**
```bash
# Create initial state files
echo "wave-1" > .orchestrator/execution/state/current-wave.txt

# Initialize progress.json
cat > .orchestrator/execution/state/progress.json <<EOF
{
  "phase": 14,
  "current_wave": "wave-1",
  "total_waves": 7,
  "waves": {}
}
EOF
```

---

### Step 3: Execute Waves

**Who:** Developer + Coding Agents

**Process:**

**Sequential Wave:**
```bash
# Check what's next
./next-available.sh

# Work on the SoW manually or with one agent
# (normal dev workflow)

# Mark complete
./complete-sow.sh sow-111
```

**Parallel Wave:**
```bash
# Launch all agents in parallel
./start-wave.sh wave-2

# ccswarm TUI opens, monitor agents

# As agents complete, mark SoWs done
./complete-sow.sh sow-112
./complete-sow.sh sow-113
./complete-sow.sh sow-114
```

---

### Step 4: Monitor Progress

**Who:** Developer

**Tools:**
- `next-available.sh` - Current status
- TUI dashboard - Real-time visualization
- `progress.json` - Detailed state

---

## TUI Integration

The execution plan enables enhanced TUI visualization:

```
╔═══════════════════════════════════════════════════════════╗
║ FMEA STUDIO - SOW ORCHESTRATOR - Phase 14                ║
╠═══════════════════════════════════════════════════════════╣
║ EXECUTION: Wave 2/7 (14% complete) │ 3 agents active     ║
╠═══════════════════════════════════════════════════════════╣
║                                                           ║
║ WAVE 1: Foundation ✅ COMPLETE                            ║
║   └─ sow-111 ✅ (2.5h)                                    ║
║                                                           ║
║ WAVE 2: Services 🟡 IN PROGRESS (3 parallel agents)      ║
║                                                           ║
║   ✅ sow-111 ──┬──> 🟡 sow-112 (Agent A - 1.5h elapsed)   ║
║                ├──> 🟡 sow-113 (Agent B - 1.5h elapsed)   ║
║                └──> 🟡 sow-114 (Agent C - 1.5h elapsed)   ║
║                                                           ║
║ WAVE 3: Wizard 🔒 BLOCKED (waiting for Wave 2)           ║
║                                                           ║
╠═══════════════════════════════════════════════════════════╣
║ Time Saved: 3.0h (parallel execution)                    ║
╚═══════════════════════════════════════════════════════════╝
```

**TUI reads:**
- Execution plan (waves, dependencies, names)
- State files (current wave, progress)
- Dev-docs filesystem (active/completed status)

---

## Design Decisions

### Hybrid Markdown + JSON

**Why:** Balance human readability with machine parseability

- **Execution Plan (Markdown)** - Human-written, captures WHY
- **State Files (JSON)** - Machine-written, captures WHEN
- Best of both worlds

### Wave-Based Execution

**Why:** Natural unit for parallelization

- Groups independent SoWs together
- Clear start/end boundaries
- Easy to visualize dependencies

### Manual State Updates

**Why:** Explicit control, easier debugging

- Scripts update state (not automatic hooks)
- Developer confirms each state change
- Prevents race conditions

### Warn + Override Pattern

**Why:** Safety by default, flexibility when needed

- Scripts warn if dependencies incomplete
- `--force` flag allows override
- Useful for edge cases

---

## Benefits

1. **Clear Strategy** - Know exactly what to work on next
2. **Parallel Execution** - Reduce wall-clock time significantly
3. **Prevents Conflicts** - Parallel waves designed to avoid file conflicts
4. **Historical Record** - Documents WHY decisions were made
5. **Flexible** - Easy to adjust plan as requirements change

---

## Common Use Cases

### Use Case 1: Sequential Foundation Work

**Scenario:** First SoW creates schema needed by all others

**Solution:**
```markdown
### Wave 1: Schema Foundation
**Mode:** SEQUENTIAL
**Rationale:** Creates database models needed by all services

1. sow-111: Project Model & Migration
   - Blocks: All other Gap 0 work
```

---

### Use Case 2: Independent Services

**Scenario:** Multiple CRUD services, no shared code

**Solution:**
```markdown
### Wave 2: CRUD Services
**Mode:** PARALLEL (3 agents)
**Rationale:** Independent routes, no conflicts

1. sow-112: Project CRUD → Agent A
2. sow-113: Component CRUD → Agent B
3. sow-114: User CRUD → Agent C
```

---

### Use Case 3: Complex Feature with Sub-Tasks

**Scenario:** Large feature broken into dependent SoWs

**Solution:**
```markdown
### Wave 3: Wizard - Sequential Sub-Tasks
**Mode:** SEQUENTIAL
**Rationale:** Each SoW builds on previous

1. sow-115: Wizard Schema (foundation)
2. sow-116: Wizard Engine (needs schema)
3. sow-117: Wizard UI (needs engine)
```

---

## Troubleshooting

### Problem: Wave dependencies unclear

**Solution:** Add dependency graph to execution plan

### Problem: State files out of sync

**Solution:** Manually edit `progress.json` or regenerate from plan

### Problem: ccswarm agents conflicting

**Solution:** Review file ownership in wave definition, ensure no overlap

### Problem: Lost track of progress

**Solution:** Run `next-available.sh` to see current state

---

## Integration with Other Tools

### SoW Management System
- Execution plans reference SoWs by ID
- Uses dev-docs folder structure
- Complements SoW lifecycle (planned → active → completed)

### ccswarm
- Parallel waves use ccswarm for multi-agent execution
- Agent slots map to ccswarm worktrees
- Scripts can launch ccswarm automatically

### Dev-Docs System
- Execution plan references feature paths
- SoWs in waves correspond to dev-docs folders
- State tracking integrates with lifecycle

### TUI Dashboard
- Reads execution plan for visualization
- Shows current wave + dependencies
- Displays progress in real-time

---

## Future Enhancements

**Potential improvements (not yet implemented):**

1. **Auto-Generated Plans** - Parse dev-docs to suggest waves
2. **Dependency Validation** - Detect circular dependencies
3. **Time Tracking** - Actual vs estimated time per wave
4. **Hooks Integration** - Auto-update state on git commit
5. **Multi-Phase Views** - See all phases in one dashboard

---

## Examples

See `.orchestrator/execution/EXECUTION_PLANNING_SYSTEM_PROPOSAL.md` for detailed examples including:
- Complete Phase 14 execution plan
- All wave structures
- Full dependency graphs
- Script output examples
- TUI mockups

---

## Quick Start

1. **Create execution plan** using template
2. **Initialize state files** (current-wave.txt, progress.json)
3. **Run `next-available.sh`** to see status
4. **Execute waves** (manual or via `start-wave.sh`)
5. **Mark complete** with `complete-sow.sh`
6. **Monitor** via TUI dashboard

---

## Reference

- **Proposal:** `.orchestrator/execution/EXECUTION_PLANNING_SYSTEM_PROPOSAL.md`
- **Project Docs:** `CLAUDE.md` (Execution Planning System section)
- **Tool Location:** `/PROJECTS/TOOLS/execution-planning/`

---

**END OF DOCUMENTATION**

Version 1.0 - 2025-11-08
