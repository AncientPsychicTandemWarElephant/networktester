# SOW-077: Client Anchor Idle State Fix

## Background
SOW-076 attempted to make the client card’s bottom anchor permanently visible, but the hover logic still drives the dot to `opacity: 0` and disables pointer events whenever the cursor leaves the hover radius. Users continue to see no attachment point, and the anchor is unclickable outside the invisible hot zone.

## Scope
- `frontend/public/tech-tree.html` hover handlers inside `addClientConnectionDot`
- CSS for `.client-anchor-always-visible`
- Automation helper `TechTreeAutomation.createClientLink`

## Deliverables
1. **Remove Hide/Disable Logic**
   - Eliminate the branch in the mousemove handler that sets `opacity: 0` and `.style('pointer-events','none')` for the client anchor.
   - Ensure the `mouseleave` handler restores the idle state (`opacity: 0.3`, pointer events on) rather than hiding the dot.

2. **Class-Based Styling**
   - Replace inline opacity toggles with CSS classes (`client-anchor-idle`, `client-anchor-hover`, `client-anchor-target`) so the idle state remains intact.
   - Update the CSS block for `.client-anchor-always-visible` to define idle/hover/target transitions.

3. **Automation Update**
   - Adjust `TechTreeAutomation.createClientLink()` to expect the dot to be present and clickable in the idle state (no need to hover first).
   - Add a failure message that clearly indicates the dot is hidden or non-interactive.

4. **Diagnostics**
   - Extend the WinTestLab diagnostic to assert `window.getComputedStyle` on the dot shows `opacity > 0` before and after hover.

5. **Documentation**
   - Amend the link workflow docs to note that the client anchor is always visible and clickable.

## Acceptance Criteria
- Manual testing: the dot remains visible and clickable even when the cursor is nowhere near the bottom of the card; hover merely brightens it.
- Automation/WinTestLab: the updated diagnostic passes and would fail if the dot disappears or loses pointer events in idle state.
- No regressions to the link creation flow or existing hover animations.
