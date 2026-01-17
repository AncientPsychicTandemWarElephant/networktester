# SOW 043 – WinTestLab Headed Diagnostics

## Background
Headless Playwright runs continue to time out with “element is not stable” because D3’s force layout never really settles in headless Chromium. WinTestLab already exercises the same flows using full browsers and passes reliably. To eliminate the noisy false positives we will shift the runtime diagnostic pipeline from headless Playwright to WinTestLab’s headed environment.

## Goal
Retire `runtime-diagnostic-test.cjs` in favour of a WinTestLab-driven diagnostic that loads the page in a real browser, captures console/network output, and produces the same Markdown/JSON reports.

## Prerequisites / References
- Existing WinTestLab scripts live in `scripts/` (see `run_wintestlab_tech_tree_test.py` for the websocket pattern).
- WinTestLab websocket endpoint: `ws://10.0.0.21:8765`.
- WinTestLab mirrors results under `\\10.0.0.24\SharedFolder\WinTestLab\Test Results\<run_id>`.
- Current Playwright diagnostic drops reports in `codexoptimisations/diagnostic-reports/`; the new workflow should do the same so planning agents can diff results.

## Scope
- `codexoptimisations/runtime-diagnostic-test.cjs` (deprecated → wrap with guidance).
- New WinTestLab runtime diagnostic script.
- Documentation updates (plan.md / README snippet) so future agents know how to invoke the new flow.

## Deliverables
1. **New WinTestLab script** – Add `scripts/run_wintestlab_runtime_diagnostic.py` that:
   - Connects to `ws://10.0.0.21:8765` and sends a `test_request` similar to the existing tech-tree runner.
   - Loads `http://10.0.0.24:4004/tech-tree.html` and waits for readiness (include an explicit wait action).
   - Executes a series of actions mirroring the old Playwright steps:
     1. Capture initial screenshot.
     2. Evaluate JS to collect global state (node counts, `simulationReady`, etc.).
     3. Toggle developer mode (click button) and screenshot.
     4. Alt+click a tech node to open the edit popup, record scrollbar info, close it.
     5. Alt+click a client node to open the storyboard, record visibility info, close it.
     6. Gather console logs and network events emitted via WinTestLab `log` messages.
   - Post-process the result payload into JSON/Markdown under `codexoptimisations/diagnostic-reports/` using the existing schema (`summary`, `errors`, `warnings`, `consoleMessages`, `networkIssues`, `performanceMetrics`, `screenshots`).
   - Reference the WinTestLab result location (e.g., include `results_location` / run ID in the JSON).
2. **Wrapper / deprecation notice** – Update `codexoptimisations/runtime-diagnostic-test.cjs` so that when invoked it either:
   - Calls `python3 scripts/run_wintestlab_runtime_diagnostic.py`, or
   - Prints a clear message (“Runtime diagnostics now run through WinTestLab. Execute `python3 scripts/run_wintestlab_runtime_diagnostic.py`.”).
   This keeps existing automation from silently failing.
3. **Documentation** – Add a short “Runtime Diagnostics” section to `plan.md` or README explaining:
   - How to run the new script (command, expected runtime).
   - Where reports land locally (`codexoptimisations/diagnostic-reports/`) and where the WinTestLab artifact lives (shared folder path).
   - Any prerequisites (WinTestLab service must be reachable; WS endpoint `ws://10.0.0.21:8765`).

## Testing & Verification
- Run `python3 scripts/run_wintestlab_runtime_diagnostic.py` locally. Confirm:
  - The CLI prints WinTestLab action logs.
  - JSON and Markdown reports appear under `codexoptimisations/diagnostic-reports/` with the expected structure.
  - The report references the WinTestLab result directory/run ID.
- (Optional) Trigger a known warning (e.g., toggle dev logs) to ensure console capture works.
- The old Playwright script should now politely redirect users to the new workflow when run.

## Guardrails
- Do not remove or modify existing WinTestLab E2E scripts; reuse helper functions where possible.
- Keep report filenames and schema identical to the Playwright version so downstream tooling doesn’t break.
- Document the WinTestLab dependency—if the websocket endpoint is down, fail with a helpful error.

## Reporting
Provide a completion note covering:
- The path/command for the new WinTestLab diagnostic script.
- Confirmation that the old Playwright runner now points to the new workflow.
- Snippet from the generated Markdown report showing the absence of the Playwright “element not stable” timeout (and any new fields like run ID).
