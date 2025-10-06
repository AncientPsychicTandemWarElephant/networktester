# SoW-108 – Developer Diagnostics Hardening

## Summary
Verify the developer-mode tooling (anchor strict mode, mutation telemetry, diagnostics panels, link/save helpers) remains reliable and provides actionable output for debugging without destabilising the app.

## Deliverables
- Payloads completed: `devmode_anchor_strict.json`, `devmode_mutation_telemetry.json`, `devmode_diagnostics.json`, `devmode_link_tools.json`, `devmode_save_tools.json`.
- Assertions capturing console output, error counts, and UI responses for each toggle/tool.
- Artefacts stored on the shared results share showing before/after states and any surfaced warnings.
- Documentation updates (`TECH_CARD_TEST_WORKFLOW.md`, payload README) describing execution prerequisites and expected outputs.

## Definition of Done
- All developer-mode payloads run successfully with investigation IDs logged in matrix/dashboard.
- Mutation telemetry and anchor strict mode produce human-readable logs without crashing; diagnostics panels close cleanly.
- Any violations discovered are logged in `TECH_CARD_BUGLOG.md` with follow-up tasks assigned.
- Planner marks SoW as complete once artefacts reviewed and plan/status updated.

## Evidence
- Investigation folders `inv_devmode_anchor_strict_*`, etc., including console transcripts.
- `assertions.json` verifying toggle states and absence of critical errors.

## Dependencies
- Developer mode must be enabled at test start (`TechTreeAutomation.ensureDeveloperMode`).
- Some tools may require existing links/cards; run after dataset seeding.

