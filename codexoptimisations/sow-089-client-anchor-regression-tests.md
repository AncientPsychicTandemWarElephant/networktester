# SOW-089: Client Anchor Regression Tests & DOM Diffing
**Status:** 📝 Active  
**Priority:** Medium  
**Estimated Effort:** 1.5 days

## Problem Statement
Lack of automated regression tests allows ghost anchors to slip back in after manual fixes. We need codified DOM diff tests to ensure client cards remain anchor-clean after every render/update path.

## Objectives
- Build automated DOM diff harness capturing anchor states before/after render cycles.
- Integrate with WinTestLab and local npm scripts.
- Fail fast in CI when any client card contains a non-bottom anchor.

## Scope & Deliverables
1. **Test Harness**
   - Create `frontend/src/test/dom/anchorRegression.test.ts` (or similar) leveraging jsdom + bundled `tech-tree.html` modules.
   - Simulate data load, render, and hover interactions.
   - Assert that query `.node-group[data-type="client"] .link-dot:not(.link-dot-bottom)` returns zero elements.
2. **Browser Verification**
   - Add WinTestLab action: load tech tree, programmatically hover over bottom anchor, collect DOM snapshot, assert only bottom anchor visible.
   - Store output under `codexoptimisations/diagnostic-reports/` for reference.
3. **CI Integration**
   - Add npm script (e.g., `npm run test:anchors`) executed in CI pipeline.
   - Document in `docs/testing-matrix.md`.
4. **Developer Tooling**
   - Provide helper `window.assertClientAnchors()` that throws if any extra anchors exist; test harness uses it.

## Acceptance Criteria
- Running the new DOM tests locally/CI produces pass/fail output referencing offending node IDs.
- WinTestLab report includes explicit section “Client Anchor Audit: PASS/FAIL”.
- Manual reproduction indicates tests catch previously observed bug (simulate reintroducing left anchor and observe failure).

## Testing & Validation
- Intentionally modify code to append a left anchor for a client; verify tests fail as expected.
- After fix, ensure tests pass on both jsdom and WinTestLab flows.

## Out of Scope
- Broader visual regression screenshot testing (future enhancement).
