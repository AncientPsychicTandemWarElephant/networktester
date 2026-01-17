# SoW-102 – Persist Assertion & Evaluate Evidence in Forensic Bundles

## Objective
Record every assertion and evaluate result executed during deep tests so investigations contain `assertions.json` evidence and console summaries match the action outcomes.

## Scope
Applies to:
- `PROJECTS/WINTESTLAB/wintestlab_v7/core/test_executor_v7_enhanced.py`
- `PROJECTS/WINTESTLAB/wintestlab_v7/actions/__init__.py`
- `PROJECTS/WINTESTLAB/wintestlab_v7/core/forensics/collector.py`
- Forensic output directories under `\10.0.0.24\SharedFolder\WinTestLab\Test Results` (Windows) or local artefacts.

## Detailed Tasks
1. **Accumulator in Test Executor**
   - In `_execute_deep_actions`, collect `ActionResult` objects (including their `data`) before converting to dict.
   - After the chain completes (success or failure), call a new helper `_persist_action_results(investigation_id, action_results)`.
   - Ensure `_execute_legacy_test` calls also invoke persistence when actions run.

2. **Forensic Collector Interface**
   - Add `record_assertions(investigation_id: str, results: List[Dict[str, Any]])` to `ForensicDataCollector`.
   - Store artefacts in `investigation.output_dir / "assertions" / "assertions.json"` with schema:
     ```json
     {
       "investigation_id": "...",
       "generated_at": "ISO-8601",
       "entries": [
         {
           "index": 0,
           "action_type": "assert",
           "predicate": {...},
           "passed": true,
           "message": "...",
           "duration_ms": 123,
           "timestamp": 1699999999.123
         }
       ],
       "summary": {
         "total": 3,
         "passed": 2,
         "failed": 1
       }
     }
     ```
   - Include evaluate entries (`action_type = "evaluate"`) capturing expression and result.
   - Use `_sanitize_context` or equivalent to drop non-serialisable objects (e.g., Playwright handles).

3. **Final-State Hook**
   - When `_capture_final_state` runs, include a brief assertion summary (counts + path to artefact) in the final-state dictionary and manifest (optional but strongly recommended).

4. **Failure Handling**
   - If persistence fails, log an error but do not crash the main test (best-effort). Include context to make debugging easy.

5. **Tests**
   - Unit tests: create a fake collector and assert `record_assertions` writes the expected JSON (use `tmp_path`).
   - Integration smoke (can be synchronous): run a minimal test using `pytest` or a scripted call that writes to a temp directory, verifying the file contents include expected entries and summary counts.
   - Ensure tests run with `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` and without Playwright installed by mocking.

6. **Manual Verification (Windows host)**
   - Execute a real payload (`wintestlab_helper/payloads/tech_tree/assert_node_counts.json`) after deploying the updated server.
   - Confirm the resulting investigation folder contains `assertions/assertions.json` with accurate data.

7. **Documentation**
   - Update README/usage guide to explain:
     - Location of `assertions.json`
     - Example entry layout
     - How assertion failures appear in artefacts vs CLI output

## Definition of Done
- Automated tests for assertion persistence pass and run in CI.
- Running the tech-tree assertion payload on Windows produces `assertions/assertions.json` with correct counts and detail.
- Final-state JSON includes an `assertions_summary` (or similar) referencing totals and file path.
- README (or docs) mention the artefact and show an example snippet.
- Completion report links to the manual run folder and attaches the artefact path.

## Evidence to Supply
- `wintestlab_v7/artifacts/assertions_smoke/investigation/assertions.json`
- `wintestlab_v7/artifacts/assertions_tests.log`
- Documentation diff highlighting new section on assertion evidence
- Log or screenshot from Windows run confirming artefact generation

*Do not mark complete until both automated and live runs produce the expected artefact.*
