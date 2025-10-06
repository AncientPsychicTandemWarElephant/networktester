# Codex Optimisation Task Plan

## Active Tasks
1. `sow-104-timeline-validation.md` – Build & run the timeline payload suite (zoom, drag, markers, keyboard, layout).
2. `sow-105-chaos-resilience.md` – Automate chaos toggles and injection resilience checks.
3. `sow-106-link-integrity.md` – Complete link lifecycle payloads (create/remove/path/collision/order) with assertions.
4. `sow-107-card-crud-validation.md` – Implement create/delete/duplicate payloads and verify persistence.
5. `sow-108-developer-diagnostics.md` – Exercise developer-mode diagnostics, anchor strict mode, and mutation telemetry.
6. `sow-109-system-recovery.md` – Validate error recovery utilities, notifications, storyboard ↔ timeline sync.
7. `sow-110-pin-behaviour.md` – Cover pin toggle, pinned drag repositioning, and unpin reset flows.

## Recently Completed (verify before closing out)
- `sow-097-network-buffer-integration.md`
- `sow-098-pytest-compatibility-hardening.md`
- `sow-092-keyboard-input-sequencer.md`
- `sow-093-advanced-pointer-gestures.md`
- `sow-094-zoom-and-viewport-control.md`
- `sow-095-assertion-and-evidence-bridge.md`
- `sow-096-session-and-network-instrumentation.md`

## Backlog
- `sow-083-client-anchor-source-audit.md`
- `sow-084-anchor-manager-refactor.md`
- `sow-086-node-rendering-pipeline-decomposition.md`
- `sow-087-link-creation-api-hardening.md`
- `sow-088-d3-update-cycle-simplification.md`
- `sow-089-client-anchor-regression-tests.md`
- `sow-090-node-type-consistency-audit.md`
- `sow-091-tech-tree-modularization-plan.md`
- `sow-097-legacy-artifact-retirement.md` *(revisit after automation gaps close.)*
- `sow-101-helper-cli-implementation.md`
- `sow-102-forensic-assertion-persistence.md`
- `sow-103-network-duration-safety.md`
- `sow-104-timeline-validation.md`
- `sow-105-chaos-resilience.md`
- `sow-106-link-integrity.md`
- `sow-107-card-crud-validation.md`
- `sow-108-developer-diagnostics.md`
- `sow-109-system-recovery.md`

## Notes
- Run headed payloads against WinTestLab ≥ V7.11.43 with Chromium installed (`playwright install chromium`).
- Store artefacts on `\\10.0.0.24\\SharedFolder\\WinTestLab\\Test Results` for cross-host analysis.
