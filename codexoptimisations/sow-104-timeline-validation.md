# SoW-104 – Timeline Interaction Validation

## Summary
Ensure the tech-tree timeline (zoom, drag, marker selection, keyboard navigation, layout) behaves deterministically under automation and produces diagnostic artefacts for regression monitoring.

## Deliverables
- WinTestLab payloads implemented: `timeline_zoom_buttons.json`, `timeline_drag_navigation.json`, `timeline_marker_selection.json`, `timeline_keyboard_navigation.json`, `timeline_layout_integrity.json`.
- Automated assertions covering zoom scale, pan boundaries, marker highlighting, keyboard focus order, and layout overlap detection.
- Evidence artefacts (screenshots + `assertions.json`) for each payload stored under `\\10.0.0.24\SharedFolder\WinTestLab\Test Results` with investigation IDs recorded in `TECH_TREE_E2E_MATRIX.md` and the QA dashboard.
- Updated documentation: `tests/wintestlab/payloads/README.md` and `SYSTEM_BEHAVIOUR_TEST_WORKFLOW.md` describing execution steps and expected outcomes.

## Definition of Done
- All five timeline payloads execute successfully (no console errors) against WinTestLab V7.11.x and record new investigation IDs.
- QA dashboard shows `FT-TIMELINE-*` rows as `Confirmed Functional` with timestamps ≤ 7 days old.
- No outstanding timeline-related issues in the bug log, or open items linked to follow-up SoWs.
- Planner verifies artefacts and updates `codexoptimisations/plan.md` + `SOW_STATUS.md` to reflect completion.

## Evidence
- Investigation folders for each payload (e.g., `inv_timeline_zoom_buttons_*`).
- Screenshot set demonstrating zoom/drag outcomes.
- `assertions.json` entries proving marker selection and keyboard navigation assertions.

## Dependencies
- Requires seeded dataset (`populate_techmap_db.py`).
- Developer mode not required for timeline checks.

