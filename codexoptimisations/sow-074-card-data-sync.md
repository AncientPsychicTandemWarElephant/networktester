# SOW-074: Card Data Model Synchronisation

## Objective
Keep the canonical node arrays (`technologiesData`, `milestonesData`, `clientsData`) in lock-step with `window.allNodes` so every edit made in the card popup reaches the backend payload that `saveAllCardData()` sends to `/nodes/bulk`.

## Current Problem
- `saveCardData()` mutates only the object held in `window.allNodes` and the DOM. The type-specific arrays still contain the stale snapshot that was loaded from the backend.
- When `saveAllCardData()` builds `items[]` for `bulkUpdateNodes`, it looks up `nodeData` in those stale arrays, so the metadata we just edited never reaches the server. On reload, the UI falls back to the old values—even though camelCase↔snake_case transformers are now in place.

## Deliverables
1. **Source Array Synchronisation**
   - After `saveCardData()` writes the updated node into `window.allNodes`, update the matching entry inside `technologiesData`, `milestonesData`, or `clientsData` (based on `data.type`).
   - If the node isn’t found in any array, log a warning and add an integration test so we catch missing nodes.

2. **Metadata Preparation**
   - Ensure `prepareMetadataForSave()` receives the freshly updated node data. Either supply the updated object from `allNodes` or adjust `saveAllCardData()` to skip the stale array lookup entirely.
   - Confirm we still strip UI transient fields (`_spaceDrag`, `_manuallyPositioned`, etc.).

3. **Regression Protection**
   - Extend `TechTreeAutomation.editAndVerifyRoundTrip()` to reload the page after saving and confirm the new values survive.
   - Add a WinTestLab step that edits a representative tech/milestone/client card, forces a save, reloads, and validates the UI fields (include run ID in the completion notes).

4. **Telemetry & Logging**
   - Add targeted `devLog` output summarising the fields written to the source arrays so manual testers can see the sync happening in the console.

5. **Documentation Update**
   - Update the persistence section in `docs/tech-tree-interactions.md` (or the relevant doc) to describe the new “edit → sync arrays → save → reload” flow.

## Testing & Verification
- Manual: Edit title/summary/value on at least one tech, milestone, and client card; save, hard reload, verify the UI shows the edited data.
- Automated: Run the updated WinTestLab diagnostic that exercises `editAndVerifyRoundTrip`. Attach the run ID to this SOW’s completion entry.
- Backend: Inspect `/api/v1/tech-tree/workspaces/1/nodes` to ensure the metadata reflects the new values.

## Success Criteria
- Every card edit persists after reload—no more fallback to the previous values.
- `bulkUpdateNodes` receives the post-edit metadata for all card types.
- Automation helpers detect regressions immediately.
