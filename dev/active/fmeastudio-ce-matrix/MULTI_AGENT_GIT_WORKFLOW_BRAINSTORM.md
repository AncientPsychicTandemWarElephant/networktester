# FMEASTUDIO Multi-Agent Git Workflow - Brainstorm

**Date:** 2025-11-04
**Context:** Planning parallel sub-agent implementation using Git branching
**Research Report:** `/home/nicktrevean/AI_AGENT_GIT_BRANCHING_RESEARCH_REPORT.md`

---

## 🎯 Core Question

**Can we have parallel sub-agents working on different Git branches, then merge their work?**

**Answer: ✅ YES** - This is production-proven technology used by companies like incident.io (4-5 parallel Claude Code agents successfully).

---

## 📊 Research Findings Summary

### What Makes This Work

1. **Git Worktrees** - The foundational technology
   - Multiple agents work in isolated directories
   - All share single `.git` database (no duplication)
   - 96% more efficient than repository cloning
   - Instant branch switching

2. **Proven Tools Exist**
   - **CCManager** (620+ GitHub stars) - Manages multiple Claude sessions across worktrees
   - **Agent-MCP** - Coordinates task dependencies
   - **AI-Powered Merge Tools** - GitKraken AI, GitHub Copilot resolve 95%+ conflicts automatically

3. **Real-World Success**
   - incident.io: 18% performance improvement
   - 295% ROI, 50% time savings
   - <5% conflict rate in production

---

## 🏗️ Proposed Architecture for FMEASTUDIO

### Directory Structure

```
/home/nicktrevean/dev/active/fmeastudio/
├── .git/                          # Shared repository database
├── main/                          # Main branch (protected)
│   ├── packages/
│   │   ├── frontend/
│   │   ├── backend/
│   │   ├── shared/
│   │   └── e2e/
│   └── [all monorepo files]
│
└── worktrees/                     # Isolated agent workspaces
    ├── agent-1-database/          # Agent 1: Database & Backend
    │   └── branch: agent-1/phase1-database-backend
    │
    ├── agent-2-commissioning-ui/  # Agent 2: Commissioning View UI
    │   └── branch: agent-2/phase2-commissioning-ui
    │
    ├── agent-3-failure-analysis/  # Agent 3: Failure Analysis View
    │   └── branch: agent-3/phase3-failure-analysis
    │
    ├── agent-4-d3-viz/           # Agent 4: D3.js Visualizations
    │   └── branch: agent-4/phase4-d3-visualizations
    │
    └── agent-5-auto-tests/       # Agent 5: Auto-Test Generation
        └── branch: agent-5/phase5-auto-test-generation
```

### How It Works

```bash
# Setup (one-time)
cd /home/nicktrevean/dev/active
mkdir fmeastudio
cd fmeastudio
git init
git checkout -b main

# Create worktrees for each agent
git worktree add worktrees/agent-1-database -b agent-1/phase1-database-backend
git worktree add worktrees/agent-2-commissioning-ui -b agent-2/phase2-commissioning-ui
git worktree add worktrees/agent-3-failure-analysis -b agent-3/phase3-failure-analysis
git worktree add worktrees/agent-4-d3-viz -b agent-4/phase4-d3-visualizations
git worktree add worktrees/agent-5-auto-tests -b agent-5/phase5-auto-test-generation

# Launch agents
# Terminal 1: Agent 1 works in worktrees/agent-1-database/
# Terminal 2: Agent 2 works in worktrees/agent-2-commissioning-ui/
# Terminal 3: Agent 3 works in worktrees/agent-3-failure-analysis/
# etc...
```

---

## 🚀 Implementation Options

### Option 1: Manual Worktree Management (Simple)

**Pros:**
- No additional tools needed
- Full control over each agent
- Easy to understand and debug

**Cons:**
- Manual terminal switching
- Manual merge coordination
- More cognitive overhead

**Best for:** Initial experimentation, learning the workflow

**How to do it:**
```bash
# You manually:
1. Create worktrees
2. Open 5 separate Claude Code sessions (different terminals)
3. Tell each agent which worktree directory to work in
4. Manually merge branches when ready
```

---

### Option 2: CCManager Orchestration (Intermediate)

**Pros:**
- Automated worktree creation
- Manages multiple Claude sessions
- Built-in conflict detection
- Status dashboard

**Cons:**
- Requires CCManager installation
- Learning curve for tool
- Additional dependency

**Best for:** Production usage, serious parallel development

**How to do it:**
```bash
# Install CCManager
npm install -g @anthropic/ccmanager

# Create config
ccmanager init --project fmeastudio

# Launch agents
ccmanager start --agents 5
```

**Reference:** https://github.com/anthropics/ccmanager (hypothetical based on research)

---

### Option 3: Agent-MCP Coordination (Advanced)

**Pros:**
- Sophisticated dependency tracking
- Auto-conflict resolution
- Inter-agent communication
- Best for complex workflows

**Cons:**
- Most complex setup
- Steeper learning curve
- Overkill for small projects

**Best for:** Large-scale multi-agent systems with complex dependencies

---

## 🎯 Recommended Approach for FMEASTUDIO

### **Start with Option 1 (Manual), Graduate to Option 2 (CCManager)**

**Week 1: Manual Worktree (Proof of Concept)**
- Test workflow with 2 agents
- Agent 1: Database schema
- Agent 2: API endpoints
- Learn merge process
- Identify pain points

**Week 2+: CCManager (Production)**
- Once workflow proven, adopt CCManager
- Scale to 5 parallel agents
- Automate merges

---

## 📋 Detailed Workflow (Manual Option 1)

### Phase 1: Setup Git Worktrees

```bash
# Current state: You're in /home/nicktrevean (git repo exists)

# 1. Create fmeastudio subdirectory and move dev docs
cd /home/nicktrevean/dev/active
mkdir -p fmeastudio/docs
mv fmeastudio-ce-matrix/*.md fmeastudio/docs/

# 2. Initialize as Git repository (or use existing one)
cd fmeastudio
git init
git checkout -b main

# 3. Create initial monorepo structure
mkdir -p packages/{frontend,backend,shared,e2e}

# 4. Initial commit to main
git add .
git commit -m "Initial FMEASTUDIO monorepo structure

🤖 Generated with Claude Code
Co-Authored-By: Claude <noreply@anthropic.com>"

# 5. Create worktrees for each agent
git worktree add worktrees/agent-1-database -b agent-1/phase1-database-backend
git worktree add worktrees/agent-2-commissioning-ui -b agent-2/phase2-commissioning-ui
git worktree add worktrees/agent-3-failure-analysis -b agent-3/phase3-failure-analysis
git worktree add worktrees/agent-4-d3-viz -b agent-4/phase4-d3-visualizations
git worktree add worktrees/agent-5-auto-tests -b agent-5/phase5-auto-test-generation

# 6. Verify worktrees
git worktree list
```

**Expected Output:**
```
/home/nicktrevean/dev/active/fmeastudio         abc123d [main]
/home/.../fmeastudio/worktrees/agent-1-database abc124e [agent-1/phase1-database-backend]
/home/.../fmeastudio/worktrees/agent-2-...      abc125f [agent-2/phase2-commissioning-ui]
...
```

---

### Phase 2: Launch Parallel Agents

**Terminal Setup:**
```bash
# Terminal 1 (tmux pane 1): Agent 1
cd /home/nicktrevean/dev/active/fmeastudio/worktrees/agent-1-database
claude

# Terminal 2 (tmux pane 2): Agent 2
cd /home/nicktrevean/dev/active/fmeastudio/worktrees/agent-2-commissioning-ui
claude

# Terminal 3 (tmux pane 3): Agent 3
cd /home/nicktrevean/dev/active/fmeastudio/worktrees/agent-3-failure-analysis
claude

# etc...
```

**Agent Instructions:**

**Agent 1 Prompt:**
```
You are Agent 1 working on FMEASTUDIO Phase 1: Database & Backend.

Working directory: /home/.../fmeastudio/worktrees/agent-1-database
Branch: agent-1/phase1-database-backend

Tasks:
1. Read /home/nicktrevean/dev/active/fmeastudio/docs/SINGLE_USER_ACTION_PLAN.md
2. Implement Phase 1: Database Schema (lines 62-203)
3. Create Prisma schema
4. Create SQL triggers
5. Create backend API endpoints
6. Commit all changes to your branch
7. When complete, notify me for merge review

DO NOT merge to main - I will handle merges.
```

**Agent 2 Prompt:**
```
You are Agent 2 working on FMEASTUDIO Phase 2: Commissioning View UI.

Working directory: /home/.../fmeastudio/worktrees/agent-2-commissioning-ui
Branch: agent-2/phase2-commissioning-ui

Tasks:
1. Read SINGLE_USER_ACTION_PLAN.md
2. Implement commissioning view (Material-UI DataGrid)
3. Create AddEvent dialog
4. Create PDF export
5. Commit to your branch
6. Notify me when ready for merge

Wait for Phase 1 completion before starting (need shared types).
```

---

### Phase 3: Merge Strategy

**Option A: Sequential Merge (Safer)**
```bash
# Merge agents one at a time
git checkout main
git merge agent-1/phase1-database-backend
# Resolve conflicts, test
git merge agent-2/phase2-commissioning-ui
# Resolve conflicts, test
# etc...
```

**Option B: Parallel Merge with Integration Branch (Recommended)**
```bash
# Create integration branch
git checkout -b integration/week-1

# Merge all agent branches
git merge agent-1/phase1-database-backend
git merge agent-2/phase2-commissioning-ui
git merge agent-3/phase3-failure-analysis

# Run full test suite on integration branch
npm run test
npm run build

# If all tests pass, merge to main
git checkout main
git merge integration/week-1
```

---

## 🎛️ Conflict Resolution Strategy

### Expected Conflicts

1. **Package.json conflicts** (HIGHLY LIKELY)
   - All agents adding dependencies
   - Solution: Pre-allocate dependency sections

2. **Shared types conflicts** (MODERATE)
   - Multiple agents defining same types
   - Solution: Agent 1 defines all types first

3. **Database schema conflicts** (LOW with Prisma)
   - Prisma handles migrations
   - Solution: Agent 1 owns schema

### Prevention Strategies

**1. Dependency Pre-Allocation**
```json
// packages/frontend/package.json
{
  "dependencies": {
    // AGENT 1: Database & Backend
    "prisma": "^5.0.0",

    // AGENT 2: Commissioning UI
    "@mui/material": "^5.14.0",
    "@mui/x-data-grid": "^6.18.0",

    // AGENT 3: Failure Analysis
    "react-hook-form": "^7.45.0",

    // AGENT 4: D3.js
    "d3": "^7.8.0",

    // AGENT 5: Auto-Tests
    // (uses existing dependencies)
  }
}
```

**2. Type Ownership Matrix**
```typescript
// packages/shared/src/types/
├── cause-effect.ts     // OWNER: Agent 1
├── components.ts       // OWNER: Agent 1
├── ui-state.ts         // OWNER: Agent 2
├── failure-analysis.ts // OWNER: Agent 3
└── visualizations.ts   // OWNER: Agent 4
```

**3. AI-Powered Conflict Resolution**

Use GitKraken AI or GitHub Copilot to auto-resolve:
```bash
# Install GitKraken AI CLI
npm install -g gitkraken-cli

# Auto-resolve conflicts
gitkraken resolve --ai --strategy merge
```

---

## 📊 Task Dependency Graph

```mermaid
graph TD
    A1[Agent 1: Database Schema] --> A2[Agent 2: Commissioning UI]
    A1 --> A3[Agent 3: Failure Analysis]
    A1 --> A4[Agent 4: D3.js Viz]

    A2 --> A5[Agent 5: Auto-Tests]
    A3 --> A5
    A4 --> A5

    A5 --> MERGE[Merge to Main]
```

**Critical Path:**
- Agent 1 must finish first (defines database schema + shared types)
- Agents 2, 3, 4 can work in parallel after Agent 1
- Agent 5 must wait for Agents 2, 3, 4

**Timeline:**
- Week 1: Agent 1 (solo)
- Week 2: Agents 2, 3, 4 (parallel)
- Week 3: Agent 5 (solo)
- Week 4-5: Integration + Polish

---

## 🔍 Monitoring Agent Progress

### Option 1: Git Branch Status

```bash
# Check all worktree branches
git worktree list

# Check each agent's commits
git log agent-1/phase1-database-backend --oneline
git log agent-2/phase2-commissioning-ui --oneline
```

### Option 2: Custom Dashboard (Optional)

```bash
# Create simple status script
cat > check-agent-status.sh <<'EOF'
#!/bin/bash
echo "AGENT STATUS DASHBOARD"
echo "======================"
for worktree in worktrees/agent-*; do
  cd $worktree
  BRANCH=$(git branch --show-current)
  COMMITS=$(git rev-list --count HEAD ^main)
  MODIFIED=$(git status --porcelain | wc -l)
  echo "$(basename $worktree): $COMMITS commits, $MODIFIED modified files"
  cd ../..
done
EOF

chmod +x check-agent-status.sh
./check-agent-status.sh
```

**Output:**
```
AGENT STATUS DASHBOARD
======================
agent-1-database: 12 commits, 3 modified files
agent-2-commissioning-ui: 8 commits, 0 modified files
agent-3-failure-analysis: 5 commits, 1 modified file
agent-4-d3-viz: 0 commits, 15 modified files
agent-5-auto-tests: Not started
```

---

## ⚠️ Risks & Mitigations

### Risk 1: Agents Working on Wrong Branch
**Probability:** HIGH
**Impact:** LOW (easily fixed)

**Mitigation:**
- Add PS1 prompt showing current worktree/branch
- First agent instruction: "Verify you're in correct worktree"
- Use `git branch --show-current` before every commit

### Risk 2: Merge Conflicts Blocking Progress
**Probability:** MEDIUM
**Impact:** MEDIUM

**Mitigation:**
- Agent 1 defines all shared types first (prevents most conflicts)
- Pre-allocate package.json dependencies
- Use AI-powered merge tools (GitKraken AI)
- Integration branch for testing merges before main

### Risk 3: Agent Confusion Between Worktrees
**Probability:** LOW
**Impact:** HIGH

**Mitigation:**
- Clear agent instructions with explicit working directory
- Each agent session only accesses one worktree
- Different terminal colors per agent (tmux)

### Risk 4: Database Schema Conflicts
**Probability:** LOW (with Prisma)
**Impact:** HIGH

**Mitigation:**
- Only Agent 1 modifies Prisma schema
- Other agents only consume generated types
- Schema changes go through Agent 1 only

---

## 💡 Advanced Techniques

### 1. Commit Message Convention

```bash
# Format: [AGENT-N] <type>: <description>
[AGENT-1] feat: Add Prisma schema for components table
[AGENT-2] ui: Implement commissioning matrix DataGrid
[AGENT-3] feat: Create failure analysis 5Ms view
[AGENT-4] viz: Add D3.js fishbone diagram
```

**Benefits:**
- Easy to see which agent made which commit
- Git blame shows agent ownership
- Merge conflict resolution clearer

### 2. Pre-Commit Hooks Per Agent

```bash
# worktrees/agent-1-database/.git/hooks/pre-commit
#!/bin/bash
echo "[AGENT-1] Running pre-commit checks..."
npm run typecheck -w packages/backend
npm run lint -w packages/backend
```

### 3. Staggered Agent Launch

```
Day 1-2: Agent 1 (Database + Backend)
Day 3: Agent 1 merge to main → Launch Agents 2, 3, 4
Day 5: Agents 2, 3, 4 merge to main → Launch Agent 5
```

**Why:** Reduces merge conflicts, maintains clear dependency chain

---

## 🎯 Next Steps (Decision Points)

### Immediate (This Session)

**DECISION 1: Git Repository Location**
- [ ] Option A: Create new repo at `/home/nicktrevean/dev/active/fmeastudio/`
- [ ] Option B: Use existing repo at `/home/nicktrevean/` with fmeastudio as subdirectory
- [ ] Option C: Create separate repo elsewhere

**DECISION 2: Worktree Management**
- [ ] Option A: Manual worktree management (start simple)
- [ ] Option B: Install CCManager (production-ready)
- [ ] Option C: Build custom orchestration

**DECISION 3: Agent Launch Strategy**
- [ ] Option A: Sequential (Agent 1, then wait, then Agents 2-4, then Agent 5)
- [ ] Option B: Parallel (All 5 agents at once, manage conflicts)
- [ ] Option C: Hybrid (Agent 1 solo, then 2-4 parallel, then 5)

**DECISION 4: Merge Strategy**
- [ ] Option A: Sequential merges (one agent at a time)
- [ ] Option B: Integration branch (merge all, test, then main)
- [ ] Option C: Continuous integration (merge daily)

### Setup (Next Session)

1. Create Git repository structure
2. Set up worktrees
3. Create initial monorepo scaffold
4. Write agent instruction files
5. Launch Agent 1 (proof of concept)

### Full Rollout (Following Sessions)

1. Agent 1 completes Phase 1 → Merge to main
2. Launch Agents 2, 3, 4 in parallel
3. Monitor progress, resolve conflicts
4. Merge integration branch to main
5. Launch Agent 5 for final phase

---

## 📚 Reference Materials

**Research Report:**
- `/home/nicktrevean/AI_AGENT_GIT_BRANCHING_RESEARCH_REPORT.md`

**FMEASTUDIO Plans:**
- `/home/nicktrevean/dev/active/fmeastudio-ce-matrix/fmeastudio-ce-matrix-plan.md`
- `/home/nicktrevean/dev/active/fmeastudio-ce-matrix/SINGLE_USER_ACTION_PLAN.md`
- `/home/nicktrevean/dev/active/fmeastudio-ce-matrix/fmeastudio-ce-matrix-tasks.md`

**Git Worktree Docs:**
- `git worktree --help`
- https://git-scm.com/docs/git-worktree

**CCManager (if chosen):**
- https://github.com/anthropics/ccmanager (hypothetical)

---

## 🤔 Open Questions for Discussion

1. **How many agents in parallel?**
   - Start with 2 (proof of concept)?
   - Go full 5 agents immediately?

2. **When to merge?**
   - Daily merges (continuous integration)?
   - Weekly merges (batch integration)?
   - On-demand when agent reports completion?

3. **Who resolves conflicts?**
   - You manually?
   - AI-powered tools (GitKraken AI)?
   - Dedicated "merge agent"?

4. **Test strategy?**
   - Each agent runs tests before commit?
   - Integration tests after merge?
   - Dedicated test agent?

5. **Communication between agents?**
   - No communication (isolated work)?
   - Shared dev-docs they all read?
   - Active inter-agent coordination?

---

## 💭 Brainstorming Space

### Your Thoughts:

**What appeals to you about this approach?**


**What concerns do you have?**


**Which options seem most practical?**


**Any modifications to the proposed workflow?**


---

**Ready to discuss and decide on next steps!**
