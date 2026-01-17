# SOW-078: Client Title Synchronisation

## Background
Client cards render their label using the `.client-title` element. `saveCardData()` updates `data.clientName`, but does not keep `data.title` in sync and attempts to refresh the DOM using `.client-name`, which doesn’t exist. As a result, editing a client’s name leaves the card header showing the old value until the page reloads.

## Scope
- `saveCardData()` in `frontend/public/tech-tree.html`
- Client card renderer (`buildClientCard`)
- Automation coverage for client rename flows

## Deliverables
1. **Data Model Fix**
   - When saving a client, update both `data.clientName` and `data.title` to the new value so downstream consumers (renderers, metadata) stay aligned.

2. **DOM Refresh**
   - Update the label-refresh logic in `saveCardData()` to target `.client-title` along with the existing selectors.

3. **Renderer Cleanup**
   - Ensure `buildClientCard` consistently uses `clientName`/`title` and doesn’t rely on stale metadata.

4. **Automation**
   - Add a helper/test in `TechTreeAutomation` (and WinTestLab diagnostics) that renames a client, saves, and asserts the visible label updates immediately without reload.

5. **Documentation**
   - Update the edit popup documentation to note that client name changes now update the card header instantly.

## Acceptance Criteria
- Manual: rename a client in the popup; the card header updates as soon as the save completes.
- Automated/WinTestLab coverage passes and would fail if the DOM label remains stale.
- Backend metadata after saving contains the new `clientName`/`title` values.
