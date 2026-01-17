# SoW-096 – Session Hooks & Network Instrumentation Actions

## Objective
Add high-level actions that manipulate local/session storage, clear caches, and assert network responses so WinTestLab payloads can prep tech-tree state and validate backend communication during runs.

## Current Gaps
- Payloads must rely on raw `EVALUATE` snippets to seed `localStorage` or clear caches; there is no reusable action or helper guidance.
- Network collectors throw serialization errors and there is no per-request assertion surface (status codes, timing thresholds).
- Agents lack canned payloads for cache clearing + reload workflows that tech-tree debugging requires.

## Deliverables
1. **Session Actions**: Introduce `LOCAL_STORAGE_SET`, `LOCAL_STORAGE_CLEAR`, `SESSION_STORAGE_SET`, `RELOAD_PAGE`, `CLEAR_CACHE` action handlers that wrap Playwright APIs/JS and record outcomes.
2. **Network Assertions**: Provide `ASSERT_NETWORK` action allowing expectations on recent requests (e.g., `url_contains`, `status==200`, `duration_ms < 500`). Integrate with forensic network collector so assertions operate on captured HAR-style metadata.
3. **Collector Fixes**: Resolve existing serialization errors in `network_collector.py` (`'dict' object is not callable`, `'Page' is not JSON serializable`) and ensure saved artefacts are UTF-8 safe & JSON friendly.
4. **Helper Recipes**: New payloads for seeding tech-tree data and verifying API responses (`preload_dataset.json`, `assert_link_api.json`). README sections explaining session hooks + network assertions.
5. **Tests**: Unit tests covering session actions (mock `page.evaluate`), network assertions (mock collector buffer), and regression coverage preventing serialization regressions.

## Implementation Checklist
- [ ] Extend `PROJECTS/WINTESTLAB/wintestlab_v7/actions/__init__.py` with new session and network action types/handlers.
- [ ] Patch `PROJECTS/WINTESTLAB/wintestlab_v7/core/forensics/collectors/network_collector.py` to capture request metadata safely (no callable collisions, ensure JSON serialization) and expose data for assertions.
- [ ] Update `EnhancedTestExecutorV7` to make recent network events available to assertion actions (e.g., via shared buffer).
- [ ] Add helper payload examples + documentation; ensure helper CLI can surface failing network assertions.
- [ ] Write tests in `PROJECTS/WINTESTLAB/wintestlab_v7/tests/test_actions_session_network.py` and `.../tests/test_network_collector_serialization.py`.
- [ ] Verify on Windows that running `preload_dataset.json` seeds local storage, reloads page, and saved artefacts show the expected state.

## Definition of Done
- Tech-tree run using `preload_dataset.json` results in the page loading with seeded dataset (validated via assertion) and no collector serialization errors.
- `ASSERT_NETWORK` action can fail gracefully when status code mismatches, producing readable error details.
- Test suite passes, new tests enforce serialization guardrails.
- Documentation teaches agents how to use the new actions and interpret network assertion output.

## Evidence to Supply
- Artefact folder showing seeded storage: `PROJECTS/WINTESTLAB/wintestlab_v7/artifacts/preload_dataset/investigation/assertions.json`
- Network assertion failure log: `.../artifacts/network_assertion_failure.log`
- Updated payload files under `wintestlab_helper/payloads/tech_tree/`
- Collector unit-test log proving serialization fix.
