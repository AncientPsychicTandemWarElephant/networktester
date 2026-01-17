# SOW-056: History Hook Integration

## Objective
Mount the `useHistoryIntegration` hook in the React tech-tree so undo/redo history gets recorded for real (keyboard shortcuts stop returning "No more undo history").

## Current State
- `frontend/src/hooks/useHistoryIntegration.ts` exists (SOW‑054) but is never invoked.
- `historyManager.record()` is not called, so `historyManager.undo()` finds an empty stack.
- `App.tsx` still relies on mocked nodes or API data but doesn’t record snapshots.

## Deliverables
1. Import and call `useHistoryIntegration` inside the React entry point (`frontend/src/App.tsx` or whichever component owns the canonical node/edge state). Pass the actual nodes, edges, and current selection.
2. Ensure history resets when switching datasets (e.g., loading from API vs mock).
3. Verify undo/redo works manually (`Ctrl+Z`, `Ctrl+Shift+Z`).
4. Update documentation (e.g., `docs/tech-tree-interactions.md`, history/keyboard sections) to mark the feature working.

## Acceptance Criteria
- `historyManager.record` is invoked upon state changes (confirmed via logs or temporary instrumentation).
- Undo/redo keyboard shortcuts visibly move nodes back/forward in the UI.
- Documentation references undo/redo as supported.
