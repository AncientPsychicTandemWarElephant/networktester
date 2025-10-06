# SoW-110 – Pinning Behaviour Validation

## Summary
Automate validation of card pin toggling, pinned drag repositioning, and unpin reset flows to guarantee nodes retain correct constraints and persistence.

## Deliverables
- Payloads implemented: `card_pin_toggle.json`, `card_pin_drag.json`, `card_unpin_reset.json`.
- Assertions confirming pin state metadata, position updates, autosave responses, and reversion to simulation control after unpinning.
- Artefact packages (screenshots, `assertions.json`) stored on the shared results share with investigation IDs captured in `TECH_TREE_E2E_MATRIX.md` and the QA dashboard.
- Documentation updates describing pin validation in `TECH_CARD_TEST_WORKFLOW.md` and the payload README.

## Definition of Done
- Each pin payload executes successfully against WinTestLab V7.11.x without site errors.
- Investigation IDs logged in the matrix/dashboard show recent runs (≤7 days).
- Bug log entries for pinning are resolved or linked to follow-up SoWs.
- Planner reviews evidence and marks the SoW complete in plan/status docs.

## Evidence
- Investigation folders `inv_card_pin_toggle_*`, `inv_card_pin_drag_*`, `inv_card_unpin_reset_*`.
- `assertions.json` entries demonstrating state transitions (pinned, dragged, unpinned).

## Dependencies
- Dataset seeded; nodes must have stable IDs for pin verification.
- Recommend running link integrity SoW before/after if pinning interacts with link layout.

