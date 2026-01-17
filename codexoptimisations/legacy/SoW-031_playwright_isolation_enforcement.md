# SoW-031 – Playwright-Free Integration Enforcement

**Status:** Planned (0%)

## Motivation
Despite prior work, multiple test modules still import `playwright.async_api`, and there is no automated guard ensuring the integration suite runs without Playwright installed. This SoW delivers the isolation tooling and evidence needed to close SoW-020/022/026.

## Deliverables & Tasks
- [ ] **Import Audit & Refactor**
  - Remove direct `playwright.*` imports from all tests except the mock utility module.
  - Where real browser coverage is required (e.g., smoke tests), gate them behind markers (`@pytest.mark.requires_playwright`) and exclude them from the integration suite default selection.
- [ ] **Isolation Script**
  - Add `scripts/run_integration_suite_isolated.sh` performing:
    1. `pip uninstall -y playwright` (unless already absent).
    2. `pytest -k "workstream_20" -vv --maxfail=1` plus any additional integration modules.
    3. Restoring Playwright if it was originally present.
    - Script writes logs to `artifacts/integration_suite_isolated.log` and exits non-zero on failure.
- [ ] **Scenario Matrix & Docs**
  - Create/refresh `wintestlab_v7/tests/WORKSTREAM_20_MATRIX.md` enumerating each scenario ID, purpose, and associated test names.
  - Update `TESTING_COMPLETE_REPORT.md` and `OPERATOR_GUIDE.md` with instructions for running the isolation script and interpreting the log.
- [ ] **Automated Guard**
  - Add `tests/test_playwright_import_guard.py` ensuring that importing integration modules without Playwright installed succeeds (i.e., mocks take over) and that attempting to `import playwright` raises `ImportError` during the isolated run.

## Definition of Done
1. `rg "from playwright" wintestlab_v7/tests` only matches `tests/utils/playwright_mocks.py` (verify via CI guard).
2. `scripts/run_integration_suite_isolated.sh` exits 0 on a machine without Playwright and produces `artifacts/integration_suite_isolated.log` showing a green run.
3. `pytest wintestlab_v7/tests/test_playwright_import_guard.py -q` passes before and after uninstalling Playwright.
4. Documentation references the isolation script and links to both the scenario matrix and the latest isolated run log.

## References
- `wintestlab_v7/tests/test_workstream_20_integration.py`
- `wintestlab_v7/tests/test_workstream_20_integration_comprehensive.py`
- `wintestlab_v7/tests/utils/playwright_mocks.py`
- `wintestlab_v7/tests/WORKSTREAM_20_MATRIX.md`
- `wintestlab_v7/tests/test_playwright_import_guard.py`
- `scripts/run_integration_suite_isolated.sh`
- `artifacts/integration_suite_isolated.log`
- `wintestlab_v7/TESTING_COMPLETE_REPORT.md`
- `codexoptimisation/OPERATOR_GUIDE.md`
