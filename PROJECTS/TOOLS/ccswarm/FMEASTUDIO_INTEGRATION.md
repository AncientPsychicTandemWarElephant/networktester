# ccswarm + FMEASTUDIO Integration Guide

**Project:** FMEASTUDIO Cause & Effect Matrix
**Location:** `/home/nicktrevean/dev/active/fmeastudio`
**Current Status:** 2-agent PoC complete, ready for 5-agent production

---

## Current Project State

### Completed (Agents 1-2)
✅ **Agent 1:** Database schema + Shared types (branch: `agent-1/phase1-database-backend`)
✅ **Agent 2:** REST API endpoints (branch: `agent-2/phase1-api-endpoints`)
✅ **Merged to main:** Both agents' work integrated successfully
✅ **Conflicts:** 0% (clean merges)

### Planned (Agents 3-5)
⏳ **Agent 3:** Commissioning View UI (Material-UI DataGrid)
⏳ **Agent 4:** Failure Analysis View (5Ms categories)
⏳ **Agent 5:** D3.js Visualizations (fishbone + flow diagrams)

---

## Git Worktree Structure

```
/home/nicktrevean/dev/active/fmeastudio/
├── .git/                          # Shared repository
├── main/                          # Main branch (protected)
├── worktrees/
│   ├── agent-1-database/          # ✅ Completed
│   │   └── branch: agent-1/phase1-database-backend
│   ├── agent-2-api/               # ✅ Completed
│   │   └── branch: agent-2/phase1-api-endpoints
│   ├── agent-3-commissioning-ui/  # ⏳ To be created
│   ├── agent-4-failure-analysis/  # ⏳ To be created
│   └── agent-5-d3-viz/           # ⏳ To be created
└── packages/
    ├── frontend/                  # React + Material-UI + D3.js
    ├── backend/                   # Express + Prisma + PostgreSQL
    ├── shared/                    # TypeScript types
    └── e2e/                       # Playwright tests
```

---

## Using ccswarm with FMEASTUDIO

### Launch ccswarm

```bash
cd /home/nicktrevean/dev/active/fmeastudio
ccswarm start
```

**Expected TUI Display:**
```
┌─────────────────────────────────────────────────┐
│ ccswarm - FMEASTUDIO Project                   │
├─────────────────────────────────────────────────┤
│ ✅ agent-1-database        [COMPLETED] 100%    │
│    Branch: agent-1/phase1-database-backend     │
│    Status: Merged to main                      │
│                                                 │
│ ✅ agent-2-api             [COMPLETED] 100%    │
│    Branch: agent-2/phase1-api-endpoints        │
│    Status: Merged to main                      │
│                                                 │
│ ⏳ agent-3-commissioning   [PENDING]           │
│    Suggested: Phase 2 - Commissioning View UI  │
│                                                 │
│ ⏳ agent-4-failure         [PENDING]           │
│    Suggested: Phase 3 - Failure Analysis View  │
│                                                 │
│ ⏳ agent-5-viz             [PENDING]           │
│    Suggested: Phase 4 - D3.js Visualizations   │
├─────────────────────────────────────────────────┤
│ Suggestion: Launch Agents 3, 4, 5 in parallel? │
│ [Y] Yes  [N] No  [C] Customize  [?] Help       │
└─────────────────────────────────────────────────┘
```

---

## Week 2: Launching Agents 3, 4, 5

### Automated Workflow (with ccswarm)

**Step 1: Accept Suggestion**
```
Press 'Y' in ccswarm TUI
```

**Step 2: ccswarm Auto-Creates Everything**
```
ccswarm automatically:
1. Creates 3 new Git worktrees:
   - worktrees/agent-3-commissioning-ui → agent-3/phase2-commissioning-ui
   - worktrees/agent-4-failure-analysis → agent-4/phase3-failure-analysis
   - worktrees/agent-5-d3-viz → agent-5/phase4-d3-visualizations

2. Launches 3 Claude Code sessions (one per worktree)

3. Loads agent instructions from:
   - docs/SINGLE_USER_ACTION_PLAN.md
   - docs/fmeastudio-ce-matrix-tasks.md

4. Monitors all 3 agents in real-time

5. Detects conflicts automatically

6. Suggests merge order when complete:
   "Merge Agent 3 first (no dependencies)"
   "Then Agent 4 (depends on Agent 3 types)"
   "Then Agent 5 (depends on Agent 3 components)"
```

**Step 3: Monitor Progress**
```
Dashboard updates every 500ms showing:
- Lines of code written per agent
- Commits made per agent
- Files modified per agent
- Estimated completion time
- Resource usage (CPU, memory)
```

**Step 4: Auto-Merge (when complete)**
```
ccswarm suggests:
"All agents complete. Safe to merge.
 Suggested order:
 1. agent-3/phase2-commissioning-ui (no conflicts detected)
 2. agent-4/phase3-failure-analysis (no conflicts detected)
 3. agent-5/phase4-d3-visualizations (no conflicts detected)

 Merge all? [Y/n]"

Press 'Y' → ccswarm auto-merges all to main
```

**Total Time:** 2 minutes setup + automated monitoring + 1 minute merge
**vs Manual:** 20 minutes setup + constant monitoring + 10 minutes merge

**Time Saved:** ~27 minutes (90% faster)

---

## Agent Task Assignments

### Agent 3: Commissioning View UI
**Branch:** `agent-3/phase2-commissioning-ui`
**Duration:** 1-2 days
**Tasks:**
- Create `packages/frontend/src/components/CommissioningView/`
- Material-UI DataGrid with dynamic columns
- Flattened data structure (from Agent 2's API)
- Add Event dialog
- PDF export functionality
- Integration tests

**Dependencies:**
- ✅ Agent 1: Shared types available
- ✅ Agent 2: API endpoint `/commissioning-matrix` ready

**ccswarm will:**
- Auto-inject shared types into Agent 3's context
- Monitor for type mismatches
- Run security scan on PDF export code

---

### Agent 4: Failure Analysis View
**Branch:** `agent-4/phase3-failure-analysis`
**Duration:** 1-2 days
**Tasks:**
- Create `packages/frontend/src/components/FailureAnalysis/`
- 5Ms categorization (Man, Machine, Material, Method, Measurement)
- RPN color-coding (red >200, orange 100-200, blue 50-100, green <50)
- Accordion/Card layout
- Filtering and sorting
- Risk assessment integration

**Dependencies:**
- ✅ Agent 1: CauseEffectLink types available
- ✅ Agent 2: API endpoint `/failure-modes` ready
- ⚠️  May depend on Agent 3's UI components (ccswarm will detect)

**ccswarm will:**
- Detect if Agent 4 uses Agent 3's components
- Suggest: "Agent 4 depends on Agent 3 - merge Agent 3 first"

---

### Agent 5: D3.js Visualizations
**Branch:** `agent-5/phase4-d3-visualizations`
**Duration:** 1-2 days
**Tasks:**
- Create `packages/frontend/src/components/Visualizations/`
- Fishbone diagram (Ishikawa - 5Ms as branches)
- Flow diagram (cause → effect chains)
- Interactive zoom/pan controls
- SVG/PNG export
- Integration with Commissioning and Failure views

**Dependencies:**
- ✅ Agent 1: Types available
- ⚠️  May depend on Agent 3's components for data
- ⚠️  May depend on Agent 4's RPN color scheme

**ccswarm will:**
- Analyze dependencies
- Suggest merge order: Agent 3 → Agent 4 → Agent 5

---

## ccswarm Advanced Features for FMEASTUDIO

### 1. Security Scanning

**Automatic OWASP Top 10 Scan:**
```
Agent 3 creates PDF export:

ccswarm Security Agent scans:
✅ XSS: SAFE (no user-controlled content in PDF)
✅ Injection: SAFE (server-side generation)
⚠️  File Size Limit: MISSING
   Suggestion: Add max PDF size check (10 MB)
⚠️  Rate Limiting: MISSING
   Suggestion: Limit PDF exports to 10/hour

Apply fixes? [Y/n]
```

### 2. Task Prediction

**After Agents 3-5 Complete:**
```
ccswarm analyzes project:

Completed:
✅ Phase 1: Database + Backend (100%)
✅ Phase 2: UI Layer (100%)

Detected Missing:
❌ Unit tests for UI components
❌ E2E tests for workflows
❌ API documentation

Suggestions:
🤖 Next: Launch testing agents
   - Agent 6: Unit tests (Jest + React Testing Library)
   - Agent 7: E2E tests (Playwright)
   - Agent 8: API docs (OpenAPI/Swagger)

Launch testing suite? [Y/n]
```

### 3. Conflict Detection

**Example Scenario:**
```
Agent 3 and Agent 4 both modify:
packages/shared/src/types/cause-effect.ts

ccswarm detects conflict:
⚠️  CONFLICT DETECTED
   File: packages/shared/src/types/cause-effect.ts
   Agent 3: Added CommissioningMatrixRow type
   Agent 4: Added FailureAnalysisCard type

   Both changes compatible (no overlap).
   Merge strategy: Accept both changes.

   Auto-resolve? [Y/n]
```

---

## Performance Expectations

### With ccswarm (5 Agents)
- **Memory:** 50-100 MB total
- **CPU:** 0-5% idle, 10-20% when agents active
- **Startup:** 1-2 seconds
- **Agent Launch:** <1 second per agent

### Monitoring Dashboard Shows:
```
Agent 3: CPU 15% | Memory 18 MB | Files: 12 | Lines: 847
Agent 4: CPU 12% | Memory 15 MB | Files: 9  | Lines: 623
Agent 5: CPU 18% | Memory 22 MB | Files: 15 | Lines: 1,024

Total: CPU 45% | Memory 55 MB | Lines: 2,494
```

---

## Merge Strategy (ccswarm Suggested)

### Order of Merges

```
1. Agent 3: Commissioning View UI
   Reason: No dependencies on Agent 4 or 5
   Command: Press 'm' on Agent 3 in TUI

2. Agent 4: Failure Analysis View
   Reason: May use Agent 3's UI components
   Command: Press 'm' on Agent 4 in TUI

3. Agent 5: D3.js Visualizations
   Reason: May use Agent 3 and 4's data structures
   Command: Press 'm' on Agent 5 in TUI
```

**ccswarm auto-detects this order by analyzing:**
- Import statements
- Type dependencies
- File modifications

---

## Boss Demo Preparation (Week 3)

### Checklist (ccswarm Tracks)

```
ccswarm Dashboard shows:
┌─────────────────────────────────────────────────┐
│ Boss Demo Readiness: 85%                       │
├─────────────────────────────────────────────────┤
│ ✅ Database schema deployed                    │
│ ✅ API endpoints working                       │
│ ✅ Commissioning view rendering               │
│ ✅ PDF export functional                      │
│ ⚠️  Need: Seed SpaceX components (50 items)   │
│ ⚠️  Need: Create 20 commissioning events      │
│ ⏳ Pending: Test with boss's Excel file        │
├─────────────────────────────────────────────────┤
│ Suggested Action: Run seed script              │
│ Command: npm run seed:spacex                   │
└─────────────────────────────────────────────────┘
```

---

## Troubleshooting

### ccswarm Not Detecting Worktrees

**Problem:** Dashboard shows "No worktrees found"

**Solution:**
```bash
# Verify worktrees exist
cd /home/nicktrevean/dev/active/fmeastudio
git worktree list

# Force re-scan
ccswarm init --force

# Check .git/worktrees/
ls -la .git/worktrees/
```

### Agent Launch Fails

**Problem:** Claude Code doesn't start in worktree

**Solution:**
```bash
# Verify Claude Code is installed
claude --version

# Check worktree is valid
cd worktrees/agent-3-commissioning-ui
git status  # Should show clean working directory

# Manually launch to test
claude
```

---

## Next Steps After ccswarm Setup

1. ✅ ccswarm installed and tested
2. 🚀 Launch Agents 3, 4, 5 (Week 2)
3. 📊 Monitor progress in dashboard
4. 🔀 Merge all agents when complete
5. 🎉 Boss demo (Week 3)

---

**Integration Status:** Ready for production use
**Expected Timeline:** 2-3 weeks (Agents 3-5 → Demo)
**Risk Level:** Low (PoC proved 0% conflicts)
