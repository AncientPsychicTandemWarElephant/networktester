# SoW-095 – Assertion & Evidence Bridge for Tech-Tree Automation

## Objective
Close the loop between scripted actions and validation by introducing structured assertion actions, capturing `evaluate` results, and wiring them into forensic artefacts so agents can prove tech-tree state without manual log parsing.

## Current Gaps
- `EVALUATE` results are discarded; payload authors cannot use return values in reports or success criteria.
- No action type exists for expressing assertions (e.g., ensure node count matches expectation, console log is clean, tooltip text equals value).
- Forensic collector attachments for action outcomes are opaque; there’s no JSON section summarising key checks.

## Deliverables
1. **Action Extensions**: Add `ASSERT` action type supporting predicates:
   - `js_true`: expression returns truthy
   - `selector_text`: selector text equals expected
   - `selector_count`: count equals expected
   - `no_console_errors`: introspect recent `page.console` events
2. **Evaluate Result Capture**: Modify `ActionResult` to include optional `data` payload (JSON-serialisable) with evaluate return values and assertion details; feed into feedback stream and forensic collector.
3. **Forensic Updates**: Persist structured assertion summaries under each investigation (e.g., `assertions.json` plus embed in final-state capture).
4. **Helper Enhancements**: Add payload templates (`assert_node_counts.json`, `assert_no_console_errors.json`) and update CLI to pretty-print assertion failures.
5. **Tests**: Unit tests verifying success/failure paths, including console error detection and output formatting. Ensure Playwright-free isolates are still green by mocking console events.
6. **Docs**: Document assertion grammar, return payload schema, and troubleshooting guidance in helper README and WinTestLab usage guide.

## Implementation Checklist
- [ ] Update `PROJECTS/WINTESTLAB/wintestlab_v7/actions/__init__.py` to define `ASSERT`, extend `ActionResult` with `data`, and integrate forensic capture.
- [ ] Hook `EnhancedTestExecutorV7` to forward evaluate results and assertion summaries to both feedback stream and collector.
- [ ] Augment collector to write `assertions.json` (UTF-8 safe) alongside investigation metadata.
- [ ] Improve helper CLI output to flag assertion failures with non-zero exit codes.
- [ ] Create regression tests in `PROJECTS/WINTESTLAB/wintestlab_v7/tests/test_actions_assertions.py` for each predicate.
- [ ] Provide documentation updates and example payloads.

## Definition of Done
- Headed tech-tree run using `assert_node_counts.json` produces a passing artefact with `assertions.json` listing evaluated checks and their statuses.
- Intentional failure scenario yields non-zero exit, descriptive console output, and stored failure details.
- Test suite passes; new tests cover both evaluate data capture and assertion reporting.
- Docs clearly teach agents how to author assertions and interpret results.

## Evidence to Supply
- Passing artefact: `PROJECTS/WINTESTLAB/wintestlab_v7/artifacts/assertions_pass/investigation/assertions.json`
- Failing artefact: `PROJECTS/WINTESTLAB/wintestlab_v7/artifacts/assertions_fail/log.txt`
- Test log: `PROJECTS/WINTESTLAB/wintestlab_v7/artifacts/assertion_tests.log`
- Payload examples in `wintestlab_helper/payloads/tech_tree/`.
