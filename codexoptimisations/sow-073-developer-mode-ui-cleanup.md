# SOW-073: Developer Mode UI Consolidation

## Objective
Present a single, accessible control for developer mode by removing the floating cog button, wiring the existing toggle switch to all developer-panel behaviours, and ensuring automation helpers reflect the new contract.

## Current Issues
- The UI exposes both a switch (`.developer-mode-toggle-container` at tech-tree.html ≈327k) and a floating cog button (`#storyboardSettings` around the storyboard panel) that attempt to control developer mode. The cog is the only visible entry point right now because the switch is hidden off-screen in some layouts.
- Automation (`TechTreeAutomation.toggleDeveloperMode`) and WinTestLab diagnostics still click the cog (`data-testid="developer-mode-toggle"`) which conflicts with the plan to use the switch.
- `DeveloperModeManager` initialises from the switch (`dev-mode-checkbox`) but also tries to keep the storyboard button in sync, leading to brittle code paths.

## Deliverables
1. **UI Consolidation**
   - Remove the `storyboard-settings-container` / cog button markup and associated styles/scripts.
   - Ensure the toggle switch is visible, accessible (keyboard focusable, labelled), and positioned consistently in the main controls area.

2. **Manager Wiring**
   - Update `DeveloperModeManager.initializeUI()` and `setupEventListeners()` to rely solely on the switch and the `D` keyboard shortcut.
   - Replace any references to `storyboardSettings` with calls to the manager’s API (`toggle()`, `togglePanelSize()`, etc.) triggered by the switch.

3. **Automation Refresh**
   - Update `TechTreeAutomation` methods (and WinTestLab scripts) to drive developer mode via the checkbox/toggle.
   - Add a regression helper that asserts the panel opens when the switch is enabled and closes when disabled.

4. **Visual Polish**
   - Confirm the developer info banner (`#dev-mode-info`) and panel state reflect the switch immediately (e.g. aria-pressed, `body.developer-mode-active` classes).
   - Ensure there is a clear icon or textual indicator next to the switch so users discover it without extra Chrome.

5. **Documentation**
   - Update the developer tooling section in `docs/tech-tree-interactions.md` (or create `docs/developer-mode.md`) to describe the new control and shortcut.

## Testing & Verification
- Manual: toggle the switch, ensure the developer panel and overlays activate/deactivate, confirm the storyboard panel inherits developer mode styling without the cog button.
- Automated: run WinTestLab diagnostics to toggle developer mode via automation and verify panel visibility; attach run ID.

## Success Criteria
- Developer mode is controlled exclusively through the toggle switch (and the D shortcut).
- No references to the removed cog button remain in code or tests.
- Diagnostics fail if the switch stops opening the developer panel.
