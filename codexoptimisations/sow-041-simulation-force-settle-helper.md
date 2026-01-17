# SOW 041 – Force-Settle Helper for D3 Simulation

## Background
After SOW‑040 the automation flow waits for `window.simulationReady`, but headless Chromium rarely lets the force simulation reach the alpha threshold, so Playwright still times out (“element not stable”). We need a deterministic way to freeze the simulation once layout is acceptable, especially for diagnostic/test contexts.

## Goal
Expose a test-friendly helper that can stop the D3 simulation and fix node positions, then update automation/diagnostic scripts to invoke it as a last resort. This should only run when explicitly enabled (e.g., when `window.__TEST_MODE__` is true or when called by automation), so normal browsing won’t be affected.

## Scope
- `frontend/public/tech-tree.html` – add `forceSimulationSettle()` helper and optionally a config flag
- `codexoptimisations/runtime-diagnostic-test.cjs` – call the helper if the simulation hasn’t settled after the current wait logic
- (Optional) `scripts/run_wintestlab_tech_tree_test.py` – expose the helper through `TechTreeAutomation` for future tests

## Deliverables
1. A safe global method, e.g., `window.TechTreeAutomation.forceSimulationSettle = () => { … }`, which:
   - Sets all nodes’ `vx/vy` to 0
   - Calls `simulation.stop()` and `simulation.alpha(0)`
   - Reapplies the current transform (`updateAllNodes()` / `refreshD3DataBinding()`)
   - Resolves/recreates the `simulationReady` promise accordingly
2. Diagnostic script update: after the existing wait, if “element not stable” persists, run `await page.evaluate(() => window.TechTreeAutomation?.forceSimulationSettle?.())` before attempting the click again.
3. Add developer logging behind `__DEV_LOGS__` so we can see when the helper is invoked.

## Testing & Verification
- `node codexoptimisations/runtime-diagnostic-test.cjs` should complete without the 30s timeout.
- `python3 scripts/run_wintestlab_tech_tree_test.py` should still pass (even if the helper isn’t used).
- Manual check: toggling the helper in the console should stop node movement without breaking interactions.

## Guardrails
- Ensure the helper is only called on demand; do not stop the simulation for normal users.
- Preserve the ability to restart the simulation (e.g., if `simulation.restart()` is called later).
- Clearly document in comments that the helper is for automated testing / diagnostics.

## Reporting
Completion notes should include:
- Confirmation that the helper stops node motion and the diagnostic click now succeeds.
- Updated Playwright diagnostic summary showing the timeout resolved.
- Any side-effects observed when calling the helper (e.g., if subsequent layout interactions need to restart the simulation).
