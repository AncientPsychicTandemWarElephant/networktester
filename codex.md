# Codex Workflow Guide – Planner (GPT-5) & Coder (Claude)

## Roles
- **Planner (GPT-5 Codex)** – manages SoW definitions, plan/status alignment, verification scripts, and review feedback. Responsible for keeping `codexoptimisation/plan.md` and `SOW_STATUS.md` authoritative and for calling out incomplete work.
- **Coder (Claude)** – implements SoW tasks, writes/updates code and documentation, executes required commands/tests, and provides evidence artifacts.

## Workflow Steps
1. **SoW Definition or Update**
   - Planner drafts/updates SoW files under `codexoptimisation/` with explicit deliverables, definition of done, evidence, and references.
   - Planner updates `codexoptimisation/plan.md` and `SOW_STATUS.md` to reflect new workstreams.
2. **Implementation Phase**
   - Coder completes the SoW tasks, touching only the files listed in the brief.
   - All commands/tests run using `python3` (not `python`) with Playwright uninstalled when verifying isolation.
   - Evidence artifacts go to `wintestlab_v7/artifacts/` or `wintestlab_v7/reports/` as specified.
3. **Verification & Review**
   - Coder runs required scripts (e.g., `python3 wintestlab_v7/scripts/verify_pytest_commands.py`, `./scripts/run_integration_suite_isolated.sh`).
   - Planner re-runs verification (`python3 wintestlab_v7/scripts/check_sow_status.py --strict`) and inspects evidence logs.
   - Planner checks documentation updates for canonical commands and artifact references.
4. **Status Alignment**
   - Once verification passes, planner updates `plan.md` and `SOW_STATUS.md` to mark the SoW complete with evidence paths.
   - `check_sow_status.py --strict` must return success before signing off.

## Key Nuances & Lessons

- **Codex planner tip:** Always rewrite `codexoptimisation/plan.md` (and any SoW files you update) to disk before asking the coding agent to read them; use `python3 - <<'PY'` or a proper write perf, then double-check with `stat`/`head` so the agent sees fresh content.
- **Playwright Isolation** – Core modules import Playwright; guard them with lazy imports or stubs so `verify_pytest_commands.py` can run without Playwright. Integration tests should rely on mocks and mark real-browser suites with `@pytest.mark.requires_playwright`.
- **Documentation Hygiene** – Remove any mention of `PYTEST_DISABLE_PLUGIN_AUTOLOAD`. Canonical command: `pytest ... -p no:pudb`. All docs must link to the generated evidence (e.g., `pytest_asyncio_smoke.txt`, `integration_suite_isolated.log`).
- **Evidence Consistency** – Each SoW must specify artifact names; the coder must produce them exactly. Planner rejects SoWs without green evidence.
- **Status Tooling** – `python3 wintestlab_v7/scripts/check_sow_status.py --strict` is the arbiter. Do not mark SoW complete until it reports alignment.
- **Communication Loop** – Planner requests follow-up SoWs when verification fails; coder revises implementation until checks pass.

## Quick Reference
- Verify commands succeed: `python3 wintestlab_v7/scripts/verify_pytest_commands.py`
- Isolation run: `./wintestlab_v7/scripts/run_integration_suite_isolated.sh`
- Status check: `python3 wintestlab_v7/scripts/check_sow_status.py --strict`
- Evidence directory: `wintestlab_v7/artifacts/`
- Docs to update: `codexoptimisation/DEPLOYMENT_RUNBOOK.md`, `codexoptimisation/OPERATOR_GUIDE.md`, `wintestlab_v7/TESTING_COMPLETE_REPORT.md`
- QA dashboard: view consolidated test status at `http://10.0.0.24:4004/qa-dashboard.html` (source: `docs/testing/QA_TEST_DASHBOARD.html`, publish by copying to `frontend/public/qa-dashboard.html`)

### Tech Tree Debug Aids (2025-10-08)
- Anchor manager facade lives in `frontend/public/tech-tree.html` (`AnchorManager`). Always use its helpers rather than calling `addClientConnectionDot` directly.
- Enable anchor/mutation logging in the browser with:
  ```js
  window.__DEV_LOGS__ = true;
  window.enableMutationTelemetry();
  window.enableAnchorStrictMode(); // optional: throws on invalid anchors
  ```
- Inspect recent mutation records via `console.table(window.dumpRecentMutations({ limit: 5 }))`.
- Automation helper `TechTreeAutomation.createLink(sourceId, targetId, { sourceAnchor, targetAnchor })` now routes through the validated LinkCreator API; anchors auto-resolve when omitted.

Following this workflow keeps planner and coder in sync, maintains reproducible evidence, and prevents premature completion claims.

## WinTestLab Helper CLI (V7.11.9)

- Location (Linux VM): `~/PROJECTS/WINTESTLAB`
- Quick-start overview: `./wintestlab-helper --print`
- Interactive menu (smoke, stress sweep, walkthrough, docs): `./wintestlab-helper`
- Headed smoke (Google): `./wintestlab-helper --run smoke --url https://www.google.com --screenshot smoke.png`
- Known-good stress suite: `./wintestlab-helper --run stress --stress-iterations 1`
- Visual walkthrough demo (Wikipedia): `./wintestlab-helper --run walkthrough --hold-after 10`
- Diagnostics output: `\\\\10.0.0.24\\SharedFolder\\WinTestLab\\Test Results\\INV_ID/`
  - Contains video recordings, console/network/performance logs, DOM snapshots, and `diagnostics_index.json`
- Windows console now uses coloured/emoji logging; long-term logs reside in `C:\WinTest\WinTestLab V7.11.9\wintestlab.log`
