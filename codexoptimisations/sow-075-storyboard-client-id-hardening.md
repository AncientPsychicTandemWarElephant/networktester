# SOW-075: Storyboard Client ID Hardening

## Objective
Bind storyboard journeys strictly to the canonical client IDs returned by the backend so journeys persist reliably across reloads, renames, and migrations.

## Current Problem
- `openClientStoryboard()` derives an ID by falling back to `clientId`, `uuid`, slugified `clientName`, etc., and stores that on the panel. If the canonical ID changes (rename, migration) we end up saving the journey under the fallback key, creating duplicate or orphaned data.
- Auto-save uses this derived ID when calling `techTreeApiClient.saveStoryboard()`, so the backend writes to one key while reloads may request another.
- LocalStorage still keys off the derived ID, so even if the backend is correct we can reopen the panel and see an empty journey until we edit again.

## Deliverables
1. **Canonical ID Flow**
   - Require `clientNode.id` to be present when opening the storyboard. If it’s missing, surface an error (or run a migration to assign IDs before opening the panel).
   - Remove the slug/UUID fallback in `openClientStoryboard()` and store the canonical ID on the panel (`data-client-id`), auto-save timer, and local cache.

2. **Migration & Cleanup**
   - When `storyboardStepsData` or localStorage contains legacy keys (derived slug), migrate them to the canonical ID the first time the client is loaded.
   - If two keys map to the same client, merge the steps (avoid data loss) and delete the legacy entries.

3. **Backend Alignment**
   - Confirm `techTreeApiClient.saveStoryboard(clientId, steps)` and `.getStoryboard(clientId)` use the canonical ID. Add logging when a 404 is returned so testers know the backend has no data for that client.
   - If the backend returns a journey but localStorage still has a legacy entry, prefer the backend and delete the stale key.

4. **Automation & Diagnostics**
   - Extend `TechTreeAutomation.setClientJourney()` / `verifyJourneyPersistence()` to assert the canonical ID was used (include it in the return payload).
   - Add a WinTestLab diagnostic step that edits a client journey, reloads, and verifies the same steps appear—failing if the data ends up under a different key.

5. **Documentation**
   - Update `docs/storyboard.md` (create if missing) or the existing storyboard section to document the ID contract and the migration behaviour.

## Testing & Verification
- Manual: For a known client ID, add steps, save, reload, confirm the storyboard reopens with the same steps and that localStorage only contains the canonical key.
- Automated: Run the updated WinTestLab test and record the run ID in this SOW when complete.
- Backend: Inspect `/storyboards/workspaces/:id/clients/:clientId` to confirm only canonical IDs exist after migration.

## Success Criteria
- No fallback IDs remain in memory or localStorage after migration.
- Saving/reloading storyboard journeys always works for clients—even after renaming or migrating IDs.
- Automation fails if a journey gets saved under a non-canonical key.
