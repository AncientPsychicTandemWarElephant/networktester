# SOW 037 – Resolve Playwright Runtime Regressions

## Background
The Playwright diagnostic run (`codexoptimisations/PLAYWRIGHT_DIAGNOSTIC_REPORT_FOR_PLANNING_AGENT.md`, 2025‑10‑03) surfaced regressions that do not appear in the WinTestLab automation flow. These issues block automated browser testing and signal real UX breakage:

1. `window.refreshD3DataBinding` is invoked early in `continueInitialization()` but the function is defined much later (~line 29230). In the Playwright flow the call executes before the assignment, causing `TypeError: window.refreshD3DataBinding is not a function` (4 occurrences).
2. Icon assets load as `http://…/$%7BiconPath%7D` because the template literal `${iconPath}` is written as a string literal before evaluation (fall back data path). Icons fail with 404.
3. The edit popup `<dialog id="editPopup">` retains the `open` attribute on load, intercepting pointer events. Playwright cannot click nodes (timeout after 30s).
4. Legacy renderer path still throws `Cannot read properties of undefined (reading 'products')` around line 23800 when building tech cards with missing products metadata.
5. After Alt+click in headless mode the storyboard panel toggles active class but remains invisible (likely inline styles or timing issue). Playwright reports the panel not visible.

## Goal
Eliminate the Playwright regressions so the tech tree boots without runtime errors in both automation and manual flows, allowing the diagnostic suite to complete successfully.

## Scope
- `frontend/public/tech-tree.html`
- Any helper modules referenced by the playbook (icon rendering, edit popup logic)
- Optional: CSS adjustments required to unblock user interaction

## Deliverables
1. **Boot Guard Fix:** Ensure `window.refreshD3DataBinding` is available before first use. Options:
   - Move the function definition above `continueInitialization()`, or
   - Define a small stub at the top that delegates once the real function is assigned.
2. **Icon Path Resolution:** Audit the icon rendering block (tech card builder + edit popup). Replace literal `${iconPath}` strings with evaluated template literals or use string concatenation. Confirm both fallback data and backend data produce URLs like `product-icons/argus.png`.
3. **Edit Popup Default State:** Guarantee the dialog is closed on initial load.
   - Remove stray `open=""` in markup.
   - Add an explicit `popup.close()` / `popup.removeAttribute('open')` during bootstrap if needed.
   - Ensure overlay (`#editOverlay`) and dialog toggles manage `pointer-events` correctly.
4. **Legacy Renderer Null Guards:** Add defensive checks around uses of `node.products` / `d.productsPrimary` (line ~23800) so missing metadata does not crash initialization. Provide sensible fallbacks (e.g., `'general'` product slug).
5. **Storyboard Visibility (Alt+click):** Reproduce in headless mode and ensure the panel becomes visible:
   - Verify Alt+click handler calls `toggleStoryboard()` after the automation fixes.
   - Remove stale inline styles that may hide the panel.
   - Confirm `document.body.classList` and overlay styles are applied in Playwright.
   - Add logging under `__DEV_LOGS__` if the panel fails to open.

## Testing & Verification
- **Playwright:** Run `node codexoptimisations/runtime-diagnostic-test.cjs` (or the supplied script) and confirm zero runtime errors, icons loading, and that the storyboard reorder block passes.
- **WinTestLab:** Re-run `python3 scripts/run_wintestlab_tech_tree_test.py` to ensure automation helpers still succeed.
- **Manual smoke:** Load the page in a browser, click a tech node to open/close the edit popup, confirm icons display, and Alt+click opens the storyboard panel within the viewport.

## Guardrails
- Do not remove existing automation helpers or timeline fixes introduced in SOW‑031 – SOW‑036.
- Keep icon paths relative to `frontend/public` (`product-icons/...`); do not hardcode absolute URLs.
- Avoid changing the visual design; only restore intended functionality (popup hidden by default, panel visible when active).
- Leave the new async storyboard helper intact; only adjust the underlying UI code so the helper observes the correct state.

## Reporting
Provide a completion summary covering:
- How `refreshD3DataBinding` is safeguarded during bootstrap.
- Proof that icon URLs resolve (e.g., sample request from network log).
- Confirmation that the edit popup no longer blocks pointer events.
- Before/after Playwright diagnostic excerpts showing error elimination.
- Updated WinTestLab run ID as regression proof.
