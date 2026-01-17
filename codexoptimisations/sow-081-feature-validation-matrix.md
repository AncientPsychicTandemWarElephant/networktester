# SOW-081: Tech Tree Feature Validation Matrix (Detailed)

## Objective
Create a comprehensive feature-validation audit for the tech-tree UI to determine which behaviours are confirmed working, which are failing, and which have not yet been evaluated. The output must include automated evidence (WinTestLab run IDs, screenshots/logs) and manual notes where automation is not feasible.

## Scope of Features (minimum list)
- **Global interactions**: zoom/pan, timeline controls (zoom buttons, 2-year/5-year toggle, revert), auto-save indicator, force-save button, server status indicator, backend warning banner.
- **Technology cards**: edit popup (fields, icon gallery, teams checkboxes), pin/unpin (mouse + Space+drag), link creation (left/right anchors), tooltips/hover states, keyboard navigation.
- **Milestone cards**: edit popup (target date, narrative), pin/unpin, link behaviour, swimlane constraints.
- **Client cards**: edit popup (client fields), anchor behaviour (bottom-only), auto-pinning, client highlight/heat map interactions, storyboard entry point.
- **Storyboard**: open/close, step reordering (drag-drop), developer controls, connection mode, auto-save states.
- **Developer tooling**: header toggle, developer panel visibility, gear button behaviour (until removed by SOW-080), keyboard shortcut (D), grid/rulers/alignment toggles.
- **Automation hooks**: verify `TechTreeAutomation` helpers exist and behave as documented (openNodeEditor, pinNode, createClientLink, etc.).

## Deliverables
1. **Feature Validation Matrix Document**
   - File: `docs/TECH_TREE_FEATURE_VALIDATION_MATRIX.md`
   - Table must include columns: `Feature`, `Expected Behaviour`, `Automation Coverage`, `Latest Evidence (Run ID / Screenshot / Log)`, `Status (✅ Validated | ⚠️ Needs Fix | ❔ Untested)`, `Notes` (include SOW references for follow-up).
   - Populate every feature listed above; add extra rows for discovered features not on the list.

2. **Automation Enhancements**
   - Update `codexoptimisations/wintestlab-runtime-diagnostics.py` with optional steps for each feature that can be probed automatically. Steps should:
     * Navigate to UI elements, perform the interaction, and log success/failure.
     * Capture screenshots for visual confirmation where appropriate (`ScreenshotContextManager` or existing screenshot util).
     * Store results in the diagnostic report JSON/Markdown.
   - Extend `TechTreeAutomation` in `frontend/public/tech-tree.html` with helpers needed by the diagnostics (e.g., `toggleTimelineZoom(level)`, `verifyAutosaveIndicator()`, `createTechnologyLink(sourceId, targetId)`, etc.).
   - Provide sensible fallbacks when automation cannot drive a feature (log “manual verification required” in the report).

3. **Evidence Collection**
   - Run the enhanced WinTestLab diagnostics against the current build:
     * Command (document exact invocation).
     * Capture run ID(s), attach generated reports/screenshots.
   - For features left to manual testing, record the date/time/tester in the matrix and include notes on steps taken and observed behaviour.

4. **Follow-up Mapping**
   - For every feature marked `⚠️ Needs Fix` or `❔ Untested`, add a bullet in the Notes column linking to an existing SOW or recommending a new SOW title with a one-line summary.

5. **Documentation Updates**
   - Insert a summary section in `docs/tech-tree-interactions.md` (or cross-link) highlighting where the matrix lives and how to refresh it after future changes.

## Testing & Verification
- Matrix file committed with populated rows for all scoped features.
- `python3 wintestlab-runtime-diagnostics.py` executes without breaking existing coverage; new steps can be toggled via CLI options/env vars if the run becomes long.
- Manual verification notes exist for any features automation cannot cover.

## Acceptance Criteria
- Project maintainers can open the matrix and see evidentiary status (with run IDs/screenshot references) for every major UI feature.
- Gaps are clearly identified with pointers to follow-up work.
- Automation/diagnostic scripts generate traceable artefacts for validated features.

## Risks / Notes
- Keep the diagnostics modular so future SOWs can add/remove steps easily.
- If evidence is too large for the repo, document storage location (e.g., shared folder) in the matrix.
- Coordinate with other SOWs touching the same automation files to avoid merge churn.
