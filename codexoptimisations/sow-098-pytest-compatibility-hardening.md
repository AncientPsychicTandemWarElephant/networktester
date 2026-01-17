# SoW-098 – Pytest Harness Compatibility for Advanced Action Tests

## Objective
Ensure the new action unit tests run under vanilla `pytest` without requiring optional plugins such as `pytest-mock`, so CI and coding agents can execute the suite in minimal environments.

## Current Findings
- `wintestlab_v7/tests/test_actions_drag.py` and `.../test_actions_zoom.py` patch `asyncio.sleep` via `pytest.mock.patch`, which only exists when the `pytest-mock` plugin is installed. On a stock pytest install the tests crash before running.
- Similar patterns may exist elsewhere; we need to standardise on `unittest.mock.patch` or local helpers.

## Deliverables
1. **Test Refactor**
   - Replace `pytest.mock.patch` usage with `unittest.mock.patch` (or explicit monkeypatch fixtures) across the action test modules.
   - Audit other tests touched by the new SoWs for hidden `pytest.mock` dependencies.
2. **Regression Coverage**
   - Run the action test modules with `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` to prove they pass without external plugins; capture the log.
3. **Documentation**
   - Note in `wintestlab_v7/TESTING_COMPLETE_REPORT.md` (or relevant README) that the tests rely only on stdlib mocking.

## Definition of Done
- `pytest wintestlab_v7/tests/test_actions_drag.py` and the full suite succeed in an environment without `pytest-mock` installed.
- Evidence log stored at `wintestlab_v7/artifacts/pytest_no_plugins.log` showing a green run.
- Code review confirms no lingering `pytest.mock` references.

## Evidence to Supply
- `wintestlab_v7/artifacts/pytest_no_plugins.log`
- Diff removing `pytest.mock` imports/calls.
