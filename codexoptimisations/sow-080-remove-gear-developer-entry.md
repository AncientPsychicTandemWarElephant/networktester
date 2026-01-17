# SOW-080: Remove Gear Developer Entry

## Background
A gear button (`#storyboardSettings`) in the storyboard panel toggles a separate developer mode via localStorage. With the header switch designated as the single control, the gear is redundant and confusing.

## Scope
- Storyboard markup (`storyboard-settings-container`).
- Storyboard initialisation (`initializeStoryboard`), localStorage usage.
- DeveloperModeManager integration.
- Automation/diagnostics.

## Deliverables
1. Remove `storyboard-settings-container` markup and associated CSS.
2. Eliminate the localStorage flag (`storyboardDeveloperMode`) and related event handlers.
3. Update the storyboard to listen for the global `developerModeChanged` event (the manager already dispatches it) and add/remove its developer classes accordingly.
4. Update automation to confirm the gear is gone and that storyboard developer behaviour follows the global switch (`TechTreeAutomation.verifyNoStoryboardGear()`).
5. Document the change in `codexoptimisations/codex.md` and the SOW completion note.

## Testing & Verification
- Manual: header toggle turns storyboard developer features on/off; gear button absent.
- Automation/WinTestLab: new check passes and would fail if the gear reappears or the storyboard ignores the global toggle.

## Acceptance Criteria
- UI has one developer entry point (header switch + D shortcut).
- Storyboard developer controls mirror the global state.
- No stray localStorage keys or scripts reference the old gear.
