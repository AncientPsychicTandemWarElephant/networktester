# SoW-097 – Wire Network Collector Events Into ASSERT_NETWORK

## Objective
Make the `ASSERT_NETWORK` action actually useful by exposing real request metadata from the forensic network collector so predicates can evaluate live traffic instead of an empty list.

## Current Findings
- `ActionOrchestrator._assert_network` (PROJECTS/WINTESTLAB/wintestlab_v7/actions/__init__.py:738) looks for `self.forensic_collector.network_requests`, but `ForensicDataCollector` never defines or populates that attribute.
- `NetworkCollector` captures data internally (`self.requests`, `self.responses`) but does not publish a summarised buffer the orchestrator can consume between captures.
- As a result, every `ASSERT_NETWORK` action fails in production regardless of the payload predicates.

## Deliverables
1. **Forensic Collector Plumbing**
   - Add a lightweight buffer on `ForensicDataCollector` (e.g., `network_snapshot`) that is updated whenever `NetworkCollector.collect()` runs.
   - Expose a `get_network_requests()` method returning recent request summaries (URL, status, duration, timestamp).
2. **Network Collector Hook**
   - Ensure `NetworkCollector.collect()` pushes a serialisable summary of `self.requests`/`self.responses` into the forensic collector (respect capture config, limit to the last N entries).
   - Include duration calculations so predicates like `duration_under` operate correctly.
3. **Action Orchestrator Update**
   - Replace the `hasattr(..., 'network_requests')` logic with calls to the new accessor; handle `None` gracefully with a clear error message when network diagnostics are disabled.
4. **Tests & QA**
   - Add unit tests covering `ForensicDataCollector.get_network_requests()` (mock collector injection) and `_assert_network` using the real accessor.
   - Add/extend integration smoke (`wintestlab_v7/tests/test_actions_session_network.py`) to cover a happy-path `ASSERT_NETWORK` with populated snapshots.
5. **Documentation & Artefacts**
   - Update helper README to state that network assertions rely on forensic collectors being registered.
   - Produce artefact log demonstrating a passing network assertion (`wintestlab_v7/artifacts/network_assertion_pass.log`).

## Definition of Done
- `ASSERT_NETWORK` succeeds in a headed tech-tree run where API calls occur (supply payload + artefact).
- Unit/integration tests covering the new plumbing pass under the Playwright-free isolation job and full suite.
- Failure mode when network data is unavailable yields a descriptive error and test failure (documented in tests).

## Evidence to Supply
- `wintestlab_v7/artifacts/network_assertion_pass.log`
- Updated tests & logs under `wintestlab_v7/tests`.
- README diff referencing the dependency on registered collectors.
