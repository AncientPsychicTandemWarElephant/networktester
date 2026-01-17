# SOW-072: Client Link Anchor Normalisation

## Objective
Ensure client cards only expose a single attachment point centred under the card for all link types (custom links, dependency links, storyboard connections), eliminating lateral anchor points that currently show up in the UI.

## Current Situation
- `updateLinkSides()` (tech-tree.html ≈1,111,040) attempts to force `link.sourceDot = 'bottom'`/`link.targetDot = 'bottom'` when a client node is involved, but subsequent logic (auto-swapping based on horizontal distance, link migrations, legacy renderers) can override those assignments.
- The DOM still renders left/right hotzones for client cards because `getDotPosition()` and the SVG templates don’t special-case client nodes when generating the anchor rectangles/circles.
- Archived link data in `customLinks` may retain legacy `sourceDot`/`targetDot` values (`left`, `right`) for clients, so even after normalising the new logic the persisted payload reintroduces side anchors after reload.

## Deliverables
1. **Anchor Rendering Pass**
   - Update the node rendering code that creates link hotzones/dots so client cards only append a bottom anchor and remove the left/right elements entirely.
   - Adjust hover styles (`.link-hotzone`, `.client-link`) to match the new geometry.

2. **Link Direction Logic**
   - Harden `updateLinkSides()` and related helpers to bail out early once a client is detected, preventing later calculations from swapping the dot.
   - Migrate existing `customLinks` entries: normalise `sourceDot/targetDot` to `bottom` for any link whose source or target is a client before saving.

3. **SVG Path Generation**
   - Review `getDotPosition()` and `createSmartPath()` to make sure the calculated path originates from the new bottom anchor (adjust control points if necessary so the link exits beneath the card without a kink).

4. **Automation & Regression**
   - Extend `TechTreeAutomation.verifyClientAnchors(clientId)` to assert that rendered hotzones/dots for the specified client only exist on the bottom edge.
   - Add a WinTestLab check that iterates through client nodes, reading DOM positions for `.link-hotzone` elements to confirm exclusive bottom placement.

5. **Cleanup & Docs**
   - Document the anchor behaviour in the link system notes (`docs/link-system.md` or similar), stating that client cards are sink-only anchors located beneath the card.

## Testing & Verification
- Manual: hover over a client card and confirm only the bottom hotspot appears; create new links and observe the path originates below the card.
- Automated: run the updated WinTestLab diagnostic and attach the run ID; inspect persisted `customLinks` JSON to ensure no client entries reference `left/right` anchors.

## Success Criteria
- UI shows a single bottom anchor for every client card across all link types.
- Link persistence no longer reintroduces side anchors after reload.
- Diagnostics fail fast if a client card ever exposes non-bottom anchors again.
