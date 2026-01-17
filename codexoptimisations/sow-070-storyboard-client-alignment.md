# SOW-070: Storyboard ↔ Client Data Alignment

## Objective
Guarantee that storyboard journeys are keyed to the exact client card they belong to, persist through the backend API, and hydrate back into the UI without relying on derived or fallback identifiers.

## Current Issues
- `openClientStoryboard(clientNode)` (tech-tree.html ≈190300) derives an ID (`panel.setAttribute('data-client-id', derivedId)`) using several heuristics (`clientNode.id || clientNode.clientId || uuid || slug`). This may diverge from the canonical `client.id` stored in SQLite, creating duplicate storyboard buckets per client.
- `storyboardStepsData` and automation helpers continue to read/write entries keyed by the derived ID, while `TechTreeApiClient.saveStoryboard(clientId, steps)` expects the real backend ID. If the derived ID differs, the backend never receives updates and reloads fall back to in-memory data.
- There is no contract enforcing that a storyboard’s metadata (steps, attachments, connection mode) references an actual client record; the panel can stay open even if the underlying client is deleted or renamed.
- WinTestLab currently validates storyboard UI interactions but does not assert that steps survive a reload tied to the client.

## Deliverables
1. **Identifier Audit**
   - Trace how client IDs flow from `fetchBackendData()` through `clientsData`, D3 bindings, `openClientStoryboard`, `startAutoSave`, and WinTestLab helpers.
   - Document mismatches between `client.id`, `client.clientName`, and any slug/UUID used during derived ID generation.

2. **Canonical ID Binding**
   - Remove the multi-strategy `derivedId` logic; ensure the storyboard panel always uses `clientNode.id` (fall back only if the backend truly lacks an ID, e.g. for unsaved mock cards).
   - Update `storyboardStepsData` to use the canonical ID as its key and migrate any existing entries in memory/localStorage from legacy slugs.
   - Validate that the auto-save timer and `TechTreeApiClient.saveStoryboard` both talk to the same ID.

3. **Persistence Layer Hardening**
   - Ensure `TechTreeApiClient.getStoryboard/saveStoryboard` gracefully handle missing clients (404) and surface errors in the UI when saves fail.
   - When a client card is deleted or its ID changes (e.g., migration helpers), clean up or re-key storyboard data to prevent orphaned journeys.

4. **Automation & Diagnostics**
   - Extend `TechTreeAutomation` with `assertStoryboardPersistence(clientId)` that:
     1. Opens the storyboard, adds a unique step, triggers a save.
     2. Reloads the app, reopens the same client storyboard, and confirms the step exists.
   - Update WinTestLab diagnostics to call the helper for one client card.

5. **Documentation**
   - Add a section to `docs/storyboard.md` (create if missing) explaining the ID contract, auto-save behaviour, and backend endpoints.

## Testing & Verification
- Manual: create/edit steps for a real client, refresh the page, and verify the steps and connection mode state persist. Rename the client and confirm the storyboard follows the new label but retains the same saved content.
- Automated: run the updated WinTestLab diagnostic and attach the run ID; inspect `/storyboards/workspaces/:id/clients/:clientId` on the backend to confirm the payload matches the UI.

## Success Criteria
- Storyboard journeys always bind to `client.id`; no duplicate or orphaned entries remain after reload.
- Backend and frontend stay in sync for storyboard steps across sessions.
- Diagnostics catch regressions immediately if a storyboard fails to persist.
