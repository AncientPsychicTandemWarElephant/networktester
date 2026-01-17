# SoW-100 – Persist Assertion & Evaluate Data Into Forensic Artefacts

## Objective
Guarantee that assertion outcomes and evaluate returns are persisted in the forensic bundles (e.g., `assertions.json`) so investigations capture verification evidence as promised in SoW-095.

## Current Findings
- `ActionOrchestrator` now returns `ActionResult.data`, but `EnhancedTestExecutorV7` simply discards it after `result.to_dict()`.
- `ForensicDataCollector.capture_state` receives no structured assertion payload; there is no `assertions.json` in investigation folders.
- Definitions of done in SoW-095 (assertions artefact) are not met.

## Deliverables
1. **Executor Plumbing**
   - Update `EnhancedTestExecutorV7._execute_deep_actions` to accumulate action result data (evaluate results, assertion summaries) and pass them to an artefact saver after execution.
2. **Forensic Storage**
   - Extend `ForensicDataCollector` (or a helper) to write `assertions.json` (and optionally `evaluate_results.json`) under each investigation, capturing timestamp, action index, predicate, and outcome.
   - Ensure data is fed through the existing sanitisation path (no Playwright objects).
3. **Final-State Integration**
   - Include assertion summaries in the final-state capture or manifest for quick review.
4. **Tests**
   - Add unit tests verifying that `capture_state` stores the new artefacts and that failed assertions are recorded with `passed: false`.
   - Integration smoke: run a payload with at least one passing assertion and confirm `assertions.json` exists with expected content.
5. **Documentation**
   - Update helper README and any operator guides to mention where assertion artefacts live and how to interpret them.

## Definition of Done
- Running `assert_node_counts.json` produces an investigation folder containing `assertions.json` with the recorded checks.
- Tests covering artefact creation pass; failure cases produce clear entries.
- Documentation points agents to the artefact location and format.

## Evidence to Supply
- `wintestlab_v7/artifacts/assertions_pass/investigation/assertions.json`
- Test log demonstrating artefact creation.
- Documentation diff referencing the new forensic outputs.
