# SoW-099 – Helper CLI Enhancements for Advanced Actions & Assertions

## Objective
Bring `wintestlab_helper.send_payload` and related helper tooling up to parity with the new action capabilities so coding agents can drive viewport overrides, scenario shortcuts, and assertion-aware exit codes directly from the CLI.

## Current Findings
- `wintestlab_helper/send_payload.py` still only supports `--keep-open/--hold-after`; there are no flags for viewport/device overrides, schema validation, or assertion result summarisation.
- When assertions fail, the helper simply prints raw JSON and exits 0, making failures easy to miss.
- README/usage docs reference new actions but the CLI does not assist in building or validating payloads.

## Deliverables
1. **CLI Upgrades**
   - Add optional flags: `--viewport WIDTHxHEIGHT`, `--device DEVICE_NAME`, `--inject ASSERTION_SUMMARY`, etc., which mutate the payload before dispatch.
   - Parse test results to detect failing assertions (`success=false`, `data.passed=false`), print a concise summary, and exit with non-zero status.
   - Provide a `--validate-only` mode that loads the payload and reports schema issues without contacting the server.
2. **Helper Library Hooks**
   - Create reusable utilities (e.g., in `wintestlab_helper/templates.py`) for applying viewport/device overrides and verifying payload structure.
3. **Documentation & Examples**
   - Update `wintestlab_helper/payloads/tech_tree/README.md` with CLI usage snippets covering the new flags.
   - Add a troubleshooting section that describes how assertion failures appear in the CLI output.
4. **Tests/Verification**
   - Add lightweight unit tests (or an integration script under `wintestlab_helper/tests/`) for argument parsing and exit code behaviour using mocked websockets.

## Definition of Done
- Running `python -m wintestlab_helper.send_payload --payload ... --viewport 1440x900` applies the override and reports success/failure with clear messaging.
- Assertion failures surface as non-zero exit status with a concise summary.
- README reflects the new options and examples.
- Tests for the argument parsing and failure handling pass.

## Evidence to Supply
- CLI help output (`wintestlab_helper/artifacts/send_payload_help.txt`).
- Sample failure log showing formatted assertion summary.
- Unit test log (if applicable) demonstrating coverage.
