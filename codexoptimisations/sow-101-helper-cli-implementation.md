# SoW-101 – Helper CLI Feature Implementation (Upgrade `wintestlab_helper.send_payload`)

## Objective
Deliver the helper CLI upgrades that were scoped but never implemented in SoW-099 so agents can:
- Apply viewport/device overrides without editing JSON payloads manually.
- Dry-run payload validation from the CLI.
- Receive clear success/failure summaries (including assertion results) with correct exit codes.

## Prerequisites
- WinTestLab helper module located under `PROJECTS/WINTESTLAB/wintestlab_helper/`.
- Existing payload examples in `wintestlab_helper/payloads/tech_tree/`.
- Python 3.10+ environment with `pytest` available for helper tests.

## Detailed Tasks
1. **Argument Parsing Enhancements** (`wintestlab_helper/send_payload.py`)
   - Add new CLI flags:
     - `--viewport WIDTHxHEIGHT`
     - `--device DEVICE_NAME` (aliases a set of viewport + DPR presets stored in a helper mapping)
     - `--validate-only`
     - `--timeout SECONDS` (optional override for websocket receive loop)
   - Refactor argument parsing into a helper to simplify testing (`parse_args()` returning a namespace).

2. **Payload Mutation Utilities** (new module `wintestlab_helper/utils.py`)
   - Implement `apply_viewport(payload, width, height, dpr=None)` and `apply_device(payload, name)` (pull presets from a `DEVICES` dict; include Desktop 1440×900, MacBook Pro 14, iPad Pro, Pixel 6).
   - Provide `ensure_config(payload)` helper that creates `payload["config"]` if missing and merges overrides without clobbering existing keys.
   - Expose `summarise_results(messages)` which consumes websocket responses and returns `(passed: bool, summary: str, assertion_failures: List[str])`.

3. **Validation Mode**
   - `--validate-only` should:
     - Load and normalise payload (apply viewport/device if requested).
     - Perform schema sanity checks: ensure `type` in {`execute_deep_test`, `test_request`}, ensure `config` contains `url`, ensure `actions` is a list when present.
     - Print a concise success message (`"Payload valid"`) and exit `0`.
     - On failure, print each error and exit `1`.
   - No websocket connection attempted when `--validate-only` is set.

4. **Result Handling & Exit Codes**
   - Wrap websocket send/receive loop so that:
     - The CLI prints a compact progress log (`<- type=status message=...`).
     - When a final message arrives (`test_result`, `deep_test_result`, or `investigation_completed`), parse `result` structure and extract action results (look for `results`, `actions`, or `assertions`).
     - If any action has `success=False` or `data.passed=False`, print each failure reason and exit with status `1`.
     - On success, print a final summary such as `"PASS: 3 assertions, 0 failures"` and exit `0`.
     - Timeouts should surface as `"ERROR: timed out waiting for server"` with exit `2`.

5. **Automated Tests** (`wintestlab_helper/tests/test_send_payload_cli.py`)
   - Use `pytest` with `monkeypatch` to stub `websockets.connect` and emulate server responses (success & failure cases).
   - Cover:
     - Argument parsing (`--viewport`, `--device`, invalid dimensions, conflicting overrides).
     - `--validate-only` success/failure.
     - Assertion failure path (mock response sets `success=False`).
     - Timeout path (mock `asyncio.wait_for` raising `asyncio.TimeoutError`).
   - Ensure tests run with `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`.

6. **Documentation & Artefacts**
   - Update `wintestlab_helper/payloads/tech_tree/README.md` with:
     - Examples using `--viewport`, `--device`, `--validate-only`.
     - Screenshot or sample output highlighting assertion failure summary.
   - Generate CLI help capture:
     - `python -m wintestlab_helper.send_payload --help > wintestlab_helper/artifacts/send_payload_help.txt`
   - Produce sample validation log and assertion failure log under `wintestlab_helper/artifacts/`.

## Definition of Done
- Command `python -m wintestlab_helper.send_payload --payload ... --viewport 1366x768 --validate-only` prints “Payload valid” and exits `0`.
- Command with an invalid viewport format exits `1` and prints a useful error message.
- Running against a mocked assertion failure exits `1` with a summary like `FAIL: selector_text (expected ‘Foo’, got ‘Bar’)`.
- Helper tests (`pytest wintestlab_helper/tests/test_send_payload_cli.py`) pass without optional plugins.
- README documents the new options and includes command snippets.
- Artefacts (`send_payload_help.txt`, `validation_example.log`, `assertion_failure_example.log`) are present.

## Evidence to Supply
- `wintestlab_helper/artifacts/send_payload_help.txt`
- `wintestlab_helper/artifacts/send_payload_tests.log` (pytest output)
- `wintestlab_helper/artifacts/assertion_failure_example.log`
- README diff or commit reference showing documentation update
- Optional: short screen capture or text snippet demonstrating assertion failure summary

*Do not mark this SoW complete until all evidence files are present and referenced in the completion report.*
