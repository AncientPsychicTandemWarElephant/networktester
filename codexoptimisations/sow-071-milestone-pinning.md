# SOW-071: Milestone Pinning & Persistence

## Objective
Bring milestone cards to feature parity with technologies/clients for pin/unpin operations, including Space+drag repositioning, visual indicators, and backend persistence.

## Observed Gaps
- Milestones currently inherit the drag logic from `dragstarted/dragged/dragended`, but there is no explicit UX affordance (no pin menu item or indicator positioning tuned for their tall form factor). Users report they “don’t appear to be pinnable” even though the low-level code tries to support it.
- The pin indicator created in `window.updatePinIndicator()` assumes a technology-card aspect ratio when positioning (`x = d.width/2 - 15`, `y = -d.height/2 + 20`). For milestone dimensions (default 100×200) the icon can render off-card.
- Auto-pin helper utilities (`window.unpinAllNodes`, `forceReloadData`, etc.) treat milestones inconsistently—some flows reset `fx/fy` for milestones even if `pinnedDate` exists.
- There is no regression test covering milestone pin persistence, so the recent persistence improvements (SOW-067) were not verified for milestone cards.

## Deliverables
1. **UX & Indicator Fixes**
   - Update `updatePinIndicator()` to position the 📌 icon sensibly for milestone dimensions and ensure click targets remain accessible.
   - Surface the pin action in whichever UI entry point exists for tech/client cards (context menu, automation helper) so milestones have the same discoverability.

2. **Drag Lifecycle Review**
   - Audit `dragstarted/dragged/dragended` for milestone branches; ensure Space+drag sets `pinnedDate/pinnedX/pinnedY` and leaves the card pinned at the new coordinates.
   - Verify `window.safeForEachPositionUpdate` and other pin-maintaining helpers don’t clear `fx/fy` for milestone types.

3. **Persistence Wiring**
   - Confirm `saveAllCardData()` pushes milestone pin metadata into the API payload (`positions`, `items[].data.metadata`).
   - Ensure `fetchBackendData()` restores milestone `pinnedDate`/`fx/fy` when a saved position comes back with `fixed: true`.

4. **Automation Coverage**
   - Add `TechTreeAutomation.pinMilestone(nodeId)` helper to pin, move, and verify a milestone.
   - Extend WinTestLab diagnostics to pin a milestone, reload, and assert it remains pinned at the same `fx/fy`.

5. **Documentation**
   - Update the pinning section in `docs/tech-tree-interactions.md` (or create a dedicated note) describing the milestone flow and Space+drag shortcut.

## Testing & Verification
- Manual: select a milestone, pin it, adjust via Space+drag, and reload to confirm it stays pinned. Unpin via the indicator and confirm the node re-enters the layout simulation.
- Automated: run the new WinTestLab milestone pin test; attach the run ID in the SoW completion report.
- Backend: inspect `/workspaces/:id/positions` to verify the milestone entry sets `fixed: true` and persists across saves.

## Success Criteria
- Milestones expose the same pin/unpin workflow as other nodes, with visible feedback.
- Pinned milestone coordinates survive reloads and bulk operations.
- Automated checks fail if milestone pin persistence regresses.
