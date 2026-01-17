# SOW-079: Developer Toggle Fix

## Background
The developer-mode checkbox has both an inline `onchange="toggleDeveloperMode()"` handler and the `DeveloperModeManager`’s own `change` listener. Clicking the switch runs both: first the manager sets `isEnabled`, then the inline handler calls `toggleDeveloperMode()` again, flipping it back. Result: no visible effect.

## Scope
- `frontend/public/tech-tree.html` toggle markup.
- `DeveloperModeManager.setupEventListeners()` and `toggleDeveloperMode()` logic.
- Automation/diagnostics that rely on the switch.

## Deliverables
1. Remove the inline `onchange` attribute so only `DeveloperModeManager` handles the change event.
2. Ensure the checkbox/state reflects persisted settings on load (update `loadPersistedState`).
3. Verify the indicator text (`ON/OFF`), body class, developer panel, and storyboard panel stay in sync with the manager state.
4. Update automation: add a helper (`TechTreeAutomation.toggleDeveloperMode(true|false)`) and a WinTestLab diagnostic step to exercise the toggle, capturing a run ID.
5. Document the behaviour in `codexoptimisations/codex.md` and the relevant SOW completion note.

## Testing & Verification
- Manual: toggle the switch; developer mode should enable/disable once per click, persist through reload, and log a single “Developer Mode: ENABLED/DISABLED”.
- Automation/WinTestLab: the new test should pass and fail if the mode doesn’t change.

## Acceptance Criteria
- Checkbox interacts once per click, body class toggles accordingly.
- Developer panel visibility matches the mode.
- Storyboard developer mode obeys the global switch.
