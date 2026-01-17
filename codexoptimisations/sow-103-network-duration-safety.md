# SoW-103 – Harden ASSERT_NETWORK Duration Handling

## Objective
Eliminate runtime crashes when network assertions evaluate requests without completed responses by normalising duration values and providing clear error messages.

## Current Issue
`ActionOrchestrator._assert_network` compares `duration_ms` against thresholds. When `ForensicDataCollector.get_network_requests()` returns entries without responses (duration `None`), Python raises `TypeError: '<' not supported between instances of 'NoneType' and 'int'`.

## Detailed Tasks
1. **Collector Normalisation** (`core/forensics/collector.py`)
   - Modify `get_network_requests()` to populate each summary entry with:
     - `duration_ms`: numeric (use `None` internally but include `has_response` flag).
     - `has_response`: boolean.
     - Optionally `missing_reason`: string for debugging.
   - When a response is missing, set `duration_ms` to `None` and explicitly include the flag instead of leaving it absent.

2. **Action Logic Guardrails** (`actions/__init__.py`)
   - Update `_assert_network` to:
     - Filter out entries where `has_response` is false when evaluating `duration_under`.
     - If no entry with completed response exists, raise an `AssertionError` with message `"No completed responses matching '<pattern>' to evaluate duration"`.
     - Accept optional predicate flag `allow_incomplete=true` to treat missing duration as failure with descriptive message rather than skipping silently.
   - Ensure existing behaviours (`url_contains`, `status_code`) continue to work unchanged.

3. **Tests** (`tests/test_actions_session_network.py`)
   - Add cases covering:
     - `duration_under` with `has_response=False` => `AssertionError` (message check, not `TypeError`).
     - Mixed entries (one with response, one without) => the response entry is used.
     - Optional `allow_incomplete=true` behaves per spec (fail with message).
   - Ensure tests run without `pytest-mock`.

4. **Documentation**
   - Update helper README (assertion section) noting that duration checks require completed responses and show sample failure output.

5. **Regression Check**
   - Run the session-network tests with `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` to confirm no plugin dependency.

## Definition of Done
- No `TypeError` occurs when running `ASSERT_NETWORK` against payloads with in-flight requests.
- Tests covering the new guardrail logic pass.
- README mentions behaviour and includes an example error message.
- Optional manual run: execute a payload that triggers network assertions during page load and capture the resulting failure message.

## Evidence to Supply
- `wintestlab_v7/artifacts/assert_network_duration_tests.log`
- README/doc diff referencing new behaviour
- (Optional) Manual log from Windows run showing graceful failure message
