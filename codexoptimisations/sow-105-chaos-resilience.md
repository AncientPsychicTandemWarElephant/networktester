# SoW-105 – Chaos Engineering Resilience

## Summary
Validate that the Chaos Engineering suite (UI toggle, simulation chaos, API chaos) can be executed safely, surfaces diagnostics, and leaves the tech tree in a recoverable state.

## Deliverables
- Implemented payloads: `chaos_enable_disable.json`, `chaos_simulation_resilience.json`, `chaos_api_resilience.json`.
- Assertions confirming post-chaos simulation settle, autosave recovery, and absence of fatal console errors.
- Artefacts (video/screenshot + `assertions.json`) demonstrating the system before/after each chaos injection stored on the shared Samba path.
- README/workflow updates describing the activation sequence and recovery expectations.

## Definition of Done
- All chaos payloads execute without crashes and record investigation IDs logged in the matrix + dashboard.
- Chaos toggle leaves `ChaosEngineer` in the expected idle state after completion.
- Bug log contains no unresolved chaos-related entries, or open issues are linked to additional SoWs.
- Status updated in `codexoptimisations/plan.md` and `SOW_STATUS.md` once evidence reviewed.

## Evidence
- Investigation folders `inv_chaos_enable_disable_*`, `inv_chaos_simulation_resilience_*`, `inv_chaos_api_resilience_*` containing screenshots/video + assertions.
- Console excerpts proving error coordinator remains healthy post-chaos.

## Dependencies
- Developer mode must be enabled before invoking ChaosEngineer helpers.
- Backend logs should be monitored for API chaos validation (optional but recommended).

