# SOW 040 – Simulation Readiness for Playwright & Diagnostics

## Background
Even after SOW‑038, `runtime-diagnostic-test.cjs` still times out clicking the first client card because Playwright deems it “not stable”. The D3 force simulation is still running when the script attempts the click. Our automation helpers expose `window.simulationReady`, but `TechTreeAutomation.waitForReady()` (and the diagnostic script) never await it, so tests interact with nodes while they are still moving.

## Goal
Ensure both automation helpers and the Playwright diagnostic wait for the D3 simulation to settle before interacting with nodes. This removes the remaining “element not stable” timeout and aligns automated tests with real user behaviour.

## Scope
- `frontend/public/tech-tree.html` (TechTreeAutomation helpers)
- `codexoptimisations/runtime-diagnostic-test.cjs`

## Deliverables
1. Update `TechTreeAutomation.waitForReady` to resolve only after `window.simulationReady` (or `window.createNewSimulationSettlement`) resolves. Provide a dedicated helper `waitForSimulationSettled()` that external scripts can call.
2. In `runtime-diagnostic-test.cjs`, call `await page.evaluate(() => window.TechTreeAutomation?.waitForSimulationSettled?.())` (with a timeout guard) before performing any clicks.
3. Optionally expose a data attribute (e.g., `document.body.dataset.simulationSettled = 'true'`) once settled to aid debugging.
4. Document the change in the helper’s comments so future SOWs know it’s async.

## Testing & Verification
- `node codexoptimisations/runtime-diagnostic-test.cjs` should complete without the “element is not stable” timeout.
- `python3 scripts/run_wintestlab_tech_tree_test.py` should still pass (the helper is now async but returns the same truthy value).
- Manual smoke: reload the page and ensure there are no new delays (settlement wait should be imperceptible once the simulation finishes).

## Guardrails
- Do not block the ready event indefinitely—honour existing timeouts and reject with a descriptive error if `simulationReady` never resolves.
- Keep helper backwards compatible: consumers calling `await waitForReady()` should continue to work.
- Avoid changing simulation parameters; only wait for the existing `window.simulationReady` promise.

## Reporting
In the completion note, include:
- How the helper now awaits settlement.
- The new diagnostic output showing the absence of the “element not stable” error.
- Confirmation that WinTestLab still passes.
