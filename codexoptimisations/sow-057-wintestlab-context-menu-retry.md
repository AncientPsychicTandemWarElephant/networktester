# SOW-057: WinTestLab Context Menu Reliability

## Objective
Make the context-menu edit step in the WinTestLab diagnostic robust by waiting for the menu to render before clicking “Edit Node”.

## Current Issue
Latest run (`runtime-diagnostic-2025-10-04T01-43-51-765Z.json`) recorded `{"success":false,"error":"Context menu not visible"}`. The helper dispatches a contextmenu event and immediately looks for the menu; if rendering lags, the action fails.

## Implementation Plan
1. Update `TechTreeAutomation.openContextMenu()` / `openContextMenuAndEdit()` (in `frontend/public/tech-tree.html`) to poll for `.context-menu` (or `[role="menu"]`) up to a reasonable timeout (e.g., 500 ms) before returning success.
2. Optionally set up `requestAnimationFrame` or promise-based wait rather than hard-coded `setTimeout`.
3. Adjust `wintestlab-runtime-diagnostics.py`: the evaluate step already awaits `openContextMenuAndEdit`; confirm it handles asynchronous promises and logs the success.
4. Re-run the diagnostic to confirm the context menu step returns `success: true`, `modalOpen: true`.

## Acceptance Criteria
- No more “Context menu not visible” errors in the execution log.
- Diagnostic screenshot for step “06_context_menu_edit” shows the edit modal opened.
- Updated report archived and referenced in the completion note.
