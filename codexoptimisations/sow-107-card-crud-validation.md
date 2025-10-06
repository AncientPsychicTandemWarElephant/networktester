# SoW-107 – Card CRUD Validation

## Summary
Automate the create/delete/duplicate flows for tech and client cards to guarantee backend persistence, layout refresh, and autosave behaviour operate correctly.

## Deliverables
- Payloads implemented: `card_create.json`, `card_delete.json`, `card_duplicate.json`.
- Assertions verifying API responses, DOM mutations, autosave indicators, and absence of duplicate IDs.
- Artefacts (screenshots + assertions) saved per payload on the shared results share and linked from the matrix/dashboard.
- Documentation updates in `TECH_CARD_TEST_WORKFLOW.md` and payload README outlining CRUD steps.

## Definition of Done
- Each CRUD payload executes without errors on WinTestLab V7.11.x and records investigation IDs.
- Backend `/api/v1/workspaces/1/load` snapshots prove changes persisted (before/after comparison).
- Bug log entries resolved or documented with follow-up SoWs for any CRUD defects discovered.
- Planner update of plan/status tables reflecting completion.

## Evidence
- Investigation folders `inv_card_create_*`, `inv_card_delete_*`, `inv_card_duplicate_*`.
- Collected `assertions.json` entries confirming counts and autosave toasts.

## Dependencies
- Requires dataset seeding and autosave endpoints reachable.
- Recommend running after link/pin tests to ensure new cards integrate cleanly.

