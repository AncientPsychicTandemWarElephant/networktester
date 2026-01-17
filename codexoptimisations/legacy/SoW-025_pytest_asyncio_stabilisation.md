# SoW-025 – Pytest AsyncIO Stabilisation

**Status:** In Progress

## Goal
Make async pytest suites run with `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` without manual plugin tweaks while keeping `pytest-pudb` disabled.

## Tasks
- [ ] Load `pytest-asyncio` explicitly (e.g. via `pytest_plugins` in `wintestlab_v7/tests/conftest.py`) so autoload can remain disabled.
- [ ] Ensure coverage plugins (`pytest-cov`) load under the same conditions (adjust `pytest.ini`/`conftest.py`).
- [ ] Update helper docs/README with the canonical command once stable.
- [ ] Verify `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest wintestlab_v7/tests/test_workstream_05_performance.py::TestWorkstream05Performance::test_gpu_launch_fallback_disables_acceleration` passes.

## Definition of Done
1. Command above succeeds without extra env vars.
2. Coverage reports (HTML/XML/term) still generate.
3. Documentation updated with instructions.

## References
- `wintestlab_v7/pytest.ini`
- `wintestlab_v7/conftest.py`
