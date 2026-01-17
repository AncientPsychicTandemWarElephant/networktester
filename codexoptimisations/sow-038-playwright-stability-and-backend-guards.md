# SOW 038 – Playwright Stability & Backend Data Hardening

## Background
After SOW‑037 the Playwright diagnostic still reports:

- `locator.click: Timeout … element is not stable` when clicking the first client card (`data-type="client"`). The D3 force simulation continues to nudge nodes, so Playwright never sees a stable element. Our automation helper currently returns as soon as nodes exist, without waiting for `window.simulationReady` to resolve.
- `Failed to fetch backend data: TypeError: Cannot read properties of undefined (reading 'label')` when iterating backend nodes. Some backend payloads do not populate `node.data` or `node.position`. The fallback throws before `useFallbackData()` is invoked.

These issues block Playwright from finishing and mask backend compatibility problems.

## Goal
Make the initialization resilient both for tests and for unexpected backend data by ensuring:
1. The automation helper only returns once the D3 simulation has settled, so Playwright can click nodes without getting “element not stable”.
2. Backend node ingestion tolerates missing `data`, `data.label`, or `position` objects without throwing.

## Scope
- `frontend/public/tech-tree.html`
- `codexoptimisations/runtime-diagnostic-test.cjs` (if extra waits are needed)

## Deliverables
1. **Simulation Readiness Hook**
   - Update `window.TechTreeAutomation.waitForReady` to await `window.simulationReady` (or the new settlement promise) before resolving.
   - Provide a helper `waitForSimulationSettled()` that Playwright and WinTestLab can call directly if needed.
   - Consider marking `document.body.dataset.simulationSettled = 'true'` once settled for easier diagnostics.

2. **Backend Data Guards**
   - When iterating `allBackendNodes` in `fetchBackendData()` ensure we guard against `node.data`, `node.data.label`, and `node.position` being undefined.
   - Provide sensible defaults (`title: node.id`, `x/y: node.position?.x ?? defaultX` etc.) so malformed rows don’t crash the pipeline.
   - Log a warning (behind `devLog`) when fields are missing to aid debugging.

3. **Playwright Diagnostic Update**
   - After changes, rerun `node codexoptimisations/runtime-diagnostic-test.cjs` and attach the new report path.
   - Verify the element stability timeout is resolved and the backend fetch error no longer appears.

## Testing & Verification
- `node codexoptimisations/runtime-diagnostic-test.cjs`
- `python3 scripts/run_wintestlab_tech_tree_test.py`
- Optional manual check: reload the page and confirm nodes snap into place after a brief settle period; console should no longer show the backend `label` error.

## Guardrails
- Do not disable the simulation entirely; just wait for the existing settlement promise.
- Keep `window.simulationReady` semantics intact (other code may rely on it).
- Avoid mutating backend payloads beyond adding defaults; if data is missing, fill from fallback rather than throwing.

## Reporting
In the completion report include:
- How `waitForReady` now waits for `simulationReady`.
- Examples of backend rows that previously failed and how they are handled now.
- Playwright diagnostic summary demonstrating the absence of the stability timeout and backend fetch error.
