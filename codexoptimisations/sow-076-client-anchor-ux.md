# SOW-076: Client Anchor Visibility & Interaction

## Objective
Make the client card’s bottom link anchor clearly discoverable and easy to use so users can create client links without hunting for invisible hit zones.

## Current Issues
- The bottom anchor dot is initially drawn with `opacity: 0.3`, but the hover handler immediately hides it (`opacity: 0`) whenever the cursor leaves the hover radius.
- Pointer events on the dot are disabled except during hover/linking, forcing users to find an invisible click target.
- As a result, users still perceive that client cards have no attachment point.

## Deliverables
1. **Persistently Visible Anchor**
   - Remove the hover logic that drives the dot to `opacity: 0` and disables pointer events when not near the cursor.
   - Keep a subtle idle state (e.g., `opacity: 0.3`) so the anchor is always visible.
   - Use CSS classes for idle/hover/active states (e.g., `.client-anchor-idle`, `.client-anchor-hover`, `.client-anchor-target`) to control visuals.

2. **Pointer-Event Improvements**
   - Leave pointer events enabled on the dot so the user can click directly on it even when not in `linking` mode.
   - Ensure the enlarged click target remains aligned and active so users have multiple touch points.

3. **Hover & Linking Experience**
   - Keep the zoom-aware hover states, but update them to toggle CSS classes instead of inlining opacity changes.
   - When `linkCreationInProgress` is `true`, show a clear pulse effect and keep the anchor clickable.

4. **Automation & Testing**
   - Update `TechTreeAutomation.createClientLink(...)` to click the dot and assert a link renders.
   - Add a WinTestLab diagnostic step that creates a client → tech link via the anchor; capture the run ID in the completion report.

5. **Documentation**
   - Update the link workflow section in `docs/link-system.md` (or equivalent) to describe the always-visible client anchor and the new hover/pulse behaviour.

## Acceptance Criteria
- Manual testing: hovering and clicking the client dot should feel natural; the anchor is visible even when idle.
- Automated/WinTestLab diagnostics pass and would fail if the dot becomes hidden again.
- No regressions to left/right anchor behaviour on technology/milestone nodes.
