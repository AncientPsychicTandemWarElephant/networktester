# SoW-034 – Integration Module Alignment & Isolation Artefact

**Status:** Planned (0%)

## Motivation
SoW-031’s guard scripts still reference `test_browser_pool_lifecycle.py`, which doesn’t exist, causing import failures unrelated to Playwright. The isolation log artefact (`artifacts/integration_suite_isolated.log`) is also missing, so there is no proof that the integration suite runs Playwright-free. This SoW repairs the module references and produces the required evidence.

## Deliverables & Tasks
- [ ] **Module Alignment**
  - Create a real `wintestlab_v7/tests/test_browser_pool_lifecycle.py` (or update the guard script and matrix to point to existing modules). The new module should cover the lifecycle scenarios currently claimed in `WORKSTREAM_20_MATRIX.md`.
  - Update `wintestlab_v7/tests/test_playwright_import_guard.py` and `scripts/verify_pytest_commands.py` to reference the correct module list.
  - Ensure `WORKSTREAM_20_MATRIX.md` matches the actual files.
- [ ] **Isolation Evidence**
  - Run `scripts/run_integration_suite_isolated.sh` and capture the log at `wintestlab_v7/artifacts/integration_suite_isolated.log` showing a successful Playwright-free run.
  - Update the script to exit on missing artefacts and include a timestamp in the log header.
- [ ] **Documentation Updates**
  - Reference the log artefact and updated module list in `TESTING_COMPLETE_REPORT.md`, `DEPLOYMENT_RUNBOOK.md`, and `OPERATOR_GUIDE.md`.
  - Update `SOW_STATUS.md` entries for SoW-020/022/026/031 once evidence is in place.

## Definition of Done
1. `pytest wintestlab_v7/tests/test_playwright_import_guard.py -q` passes without referencing missing modules.
2. `scripts/run_integration_suite_isolated.sh` exits 0 and produces `artifacts/integration_suite_isolated.log` containing a green run (include command line and summary).
3. `WORKSTREAM_20_MATRIX.md` accurately lists existing test modules and their scenarios.
4. Documentation references the log artefact and the updated module(s) so operators know how to repeat the isolation check.

## References
- `wintestlab_v7/tests/test_playwright_import_guard.py`
- `wintestlab_v7/tests/WORKSTREAM_20_MATRIX.md`
- `wintestlab_v7/scripts/run_integration_suite_isolated.sh`
- `wintestlab_v7/artifacts/integration_suite_isolated.log`
- `wintestlab_v7/TESTING_COMPLETE_REPORT.md`
- `codexoptimisation/DEPLOYMENT_RUNBOOK.md`
