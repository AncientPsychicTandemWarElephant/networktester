# SoW-109 – System Recovery & Notification Validation

## Summary
Test the ancillary system behaviours that keep the tech tree operable during edge cases: error recovery controls, notification toasts/banners, and storyboard ↔ timeline synchronisation.

## Deliverables
- Payloads implemented: `error_recovery_controls.json`, `notification_system.json`, `storyboard_timeline_sync.json`, plus the specialised highlight payloads (`client_highlight_single.json`, `client_highlight_multi.json`, `client_highlight_clear.json`).
- Assertions ensuring recovery utilities execute without locking the UI, notifications appear/dismiss cleanly, and storyboard selections update timeline highlights.
- Artefacts stored on the shared results share, linked via the matrix/dashboard with investigation IDs.
- README/workflow documentation describing recovery + notification test steps and success criteria.

## Definition of Done
- All payloads execute successfully with new investigation IDs recorded in the matrix and dashboard.
- Error recovery commands return expected status objects in the console, and notification toasts clear after dismissal.
- Highlight payloads demonstrate clean selection/reset behaviour; any anomalies logged in `TECH_CARD_BUGLOG.md` or `CLIENT_CARD_BUGLOG.md`.
- Planner updates plan/status once artefacts reviewed.

## Evidence
- Investigation folders `inv_error_recovery_controls_*`, `inv_notification_system_*`, `inv_storyboard_timeline_sync_*`, and highlight runs.
- `assertions.json` entries verifying UI states post-action (e.g., highlight counts).

## Dependencies
- Developer mode recommended for recovery utilities.
- Run after seed to ensure storyboard data present.

