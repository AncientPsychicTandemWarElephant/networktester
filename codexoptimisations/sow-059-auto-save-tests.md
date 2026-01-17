# SOW-059: Auto-Save Backend Tests

## Objective
Add automated tests to cover the backend-integrated auto-save hook (`useAutoSave`).

## Current Gap
SOW-053 introduced real API calls, but there are no tests ensuring success, failure, or retry logic behaves correctly. The hook interacts with `api.saveWorkspaceState` and `changeTracker`, and future refactors could break persistence unnoticed.

## Implementation Plan
1. Create `frontend/src/hooks/useAutoSave.test.ts` (Vitest) mocking `api.saveWorkspaceState`, `api.getBulkData`, and `changeTracker.markSaved`.
2. Cover scenarios:
   - Successful save sets `status: 'saved'` and calls `markSaved`.
   - Failed save sets `status: 'error'` and schedules the next retry.
   - `loadWorkspace` returns data when API responds and `null` on error.
   - Auto-save debounce triggers only after the configured delay.
3. Optional: simulate offline mode (mock `networkMonitor`) and ensure requests are queued.

## Acceptance Criteria
- Tests run via the standard command (e.g., `pnpm test` / `npm run test`) and pass.
- Coverage includes both success and error paths.
- The hook’s retry/backoff logic is verified.
