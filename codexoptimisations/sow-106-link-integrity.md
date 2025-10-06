# SoW-106 – Link Integrity & Geometry Validation

## Summary
Cover the full lifecycle of tech-card dependency links (create, remove, path quality, collision detection, ordering) via automated WinTestLab payloads to prevent layout regressions and sequence violations.

## Deliverables
- Payloads completed: `card_link_sequence.json`, `card_link_create.json`, `card_link_remove.json`, `card_link_path_quality.json`, `card_link_layout_collision.json`, `card_link_order_enforcement.json`.
- Automated checks for link registry updates, backend persistence, bezier path smoothness, collision avoidance, and ordering constraints.
- Artefact packages per payload with before/after screenshots and assertion summaries stored on the shared results share.
- README/workflow additions explaining link validation strategy.

## Definition of Done
- All link payloads run successfully with investigation IDs recorded in the matrix and dashboard.
- Automated assertions detect and fail on collisions/kinks/ordering issues.
- Any discovered link issues logged in `TECH_CARD_BUGLOG.md` and tied to remediation actions.
- Planner reviews artefacts and marks the SoW complete in plan/status docs.

## Evidence
- Investigation folders (`inv_card_link_create_*`, etc.) containing screenshots illustrating link geometry.
- `assertions.json` entries verifying DOM + backend link counts.
- Optional: JSON diff of `/api/v1/workspaces/1/load` before/after link modifications.

## Dependencies
- Requires seeded dataset with stable node IDs.
- `TechTreeAutomation` helpers for creating/removing links should be reused; extend if necessary.

