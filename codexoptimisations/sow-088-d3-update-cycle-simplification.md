# SOW-088: D3 Update Cycle Simplification & Scheduling
**Status:** 📝 Active  
**Priority:** Medium  
**Estimated Effort:** 2 - 3 days

## Problem Statement
Multiple layers manage D3 updates: `window.updateAllNodes`, simulation restarts, drag reapplication, and setTimeout-driven retries. This loose coordination causes redundant DOM rebuilds and creates opportunities for legacy code to sneak in. Streamlining the update cycle will reduce side-effects and improve performance.

## Objectives
- Establish a single scheduler that batches node/link updates and coordinates with the simulation.
- Remove redundant setTimeout loops; rely on requestAnimationFrame or explicit promises.
- Ensure anchors/drag handlers run exactly once per render cycle.

## Scope & Deliverables
1. **Scheduler Design**
   - Introduce `UpdateScheduler` (plain object) responsible for queuing `renderNodes`, `renderLinks`, `applyAnchors`, `attachDrag`.
   - Expose `scheduleRender(reason)` and `flush()` APIs.
2. **Implementation Cleanup**
   - Replace scattered `setTimeout(() => reapplyDragBehavior(), 500)` and similar constructs with scheduler tasks.
   - Guarantee the order: data prep → nodes render → anchors apply → drag attach → simulation restart.
3. **Simulation Integration**
   - Ensure scheduler coordinates with D3 simulation by setting alpha and restart only once per flush.
   - Provide `UpdateScheduler.onAfterRender(callback)` for instrumentation.
4. **Regression Monitoring**
   - Log scheduler diagnostics (counts/timing) under `window.__DEV_LOGS__`.
   - Build WinTestLab step verifying that repeated `scheduleRender` calls during rapid actions do not duplicate anchors or DOM nodes.

## Acceptance Criteria
- No setTimeout-based reapply logic remains for anchor/drag setup; scheduler handles sequencing.
- DOM inspection after rapid actions (pin/unpin, link creation) shows no duplicate nodes/anchors.
- Performance metrics (FPS) improve or remain stable (log before/after).

## Testing & Validation
- Manual stress test: rapid pin/unpin, create/delete nodes, confirm scheduler logs and DOM stability.
- Automated harness invoking `scheduleRender` burst and verifying DOM counts.

## Out of Scope
- Major simulation physics tuning (covered elsewhere).
