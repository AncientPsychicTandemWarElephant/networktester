# SOW-082: Prevent UI Reload on Card Save

## Background
Saving a card (editing or creating) currently triggers the entire tech tree to reinitialise—displaying the white loading overlay, re-running the bootstrap pipeline, and refetching data. This disrupts user flow, produces flicker, and restarts force simulations. Investigation indicates that `saveCardData()` leads to calls that rebuild `window.allNodes` and/or re-run `initializeTechTreeEnhanced()`.

## Scope
- `frontend/public/tech-tree.html` `saveCardData()` implementation.
- Save hooks (`saveAllCardData`, `forceReloadData`, `initializeTechTreeEnhanced` invocations).
- Autosave / backend persistence logic.

## Deliverables
1. **Identify Reload Trigger**
   - Trace the chain from `saveCardData()` to the behaviour that clears/rebuilds the DOM. Verify when `initializeTechTreeEnhanced()` or other reinitialisation functions are called. Document findings in the SOW completion note.

2. **Suppress Full Rebuild**
   - Adjust save logic so that updating a card (or adding a card) patches the existing node structures and DOM in place without calling the full initialisation.
   - If `forceReloadData()` or similar functions are triggered automatically, guard them behind an explicit “force refresh” control only.

3. **Consistency Checks**
   - Ensure the simulation, link registry, and caches remain in sync after the save (without needing a full reload).
   - Update relevant SOW documentation if additional helper methods are used (`updateNode`, etc.).

4. **Automation & Diagnostics**
   - Extend `TechTreeAutomation` and WinTestLab diagnostics to detect unexpected reloads during card save. For example, record the DOM before/after saving and ensure the white overlay does not appear.

5. **Documentation**
   - Document the no-reload save flow in `docs/tech-tree-interactions.md` (or relevant doc) so developers know the expected behaviour.

## Testing & Verification
- Manual: save changes to a tech/milestone/client card; the UI should update instantaneously without flashing the loading overlay or re-running the entire bootstrap.
- Automation: updated WinTestLab diagnostic confirms no overlay appears, and the DOM still reflects the changes.

## Acceptance Criteria
- Card save operations update the UI in place without causing a full reload.
- No regressions in autosave or backend persistence.
- Diagnostics would fail if a full reload is triggered by saving.
