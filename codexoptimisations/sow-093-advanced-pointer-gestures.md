# SoW-093 – Advanced Pointer Gestures & Modifier-Assisted Drags

## Objective
Enable WinTestLab to reproduce complex D3 canvas gestures (space-drag panning, marquee selection, link handle drags) by enriching drag actions with path waypoints, press durations, and modifier-aware behaviour.

## Current Gaps
- `DRAG_AND_DROP` only supports a single straight offset or Playwright’s default drag-and-drop; no configurable paths or easing.
- Modifier-assisted drags (e.g., hold `Alt` to duplicate, `Shift` to constrain axis) are unsupported because drag actions ignore modifier metadata.
- There is no way to simulate press/hold timings, start delays, or multi-phase drags (press → pause → move → pause → release).
- Helper payloads lack reusable recipes for marquee selections or link handle drags.

## Deliverables
1. **Waypoints API**: Extend drag action schema with `path` (array of relative/absolute waypoints) and optional `duration_ms`, `start_delay_ms`, `hold_after_ms` fields.
2. **Modifier Integration**: Allow drag actions to reuse modifiers captured by SoW-092 (or inline `options.modifiers`), ensuring keys remain depressed for the duration of the drag.
3. **Axis Constraints**: Provide convenience toggles like `options.axis: "x" | "y"` to zero-out movement on the other axis where appropriate.
4. **Helper Payloads**: Add tech-tree examples for marquee selection (`marquee_select.json`) and link-handle drag (`link_handle_drag.json`).
5. **Runtime Implementation**: Update `ActionOrchestrator._drag_and_drop` to interpret new schema, including path interpolation and optional easing functions.
6. **Documentation**: Extend helper README with diagrams and instructions for crafting complex drags, referencing D3 node workflows.

## Implementation Checklist
- [ ] Modify `PROJECTS/WINTESTLAB/wintestlab_v7/actions/__init__.py` to parse `options.path`, `axis`, timing fields, and apply them when driving `page.mouse`.
- [ ] Reuse modifier state from SoW-092 or accept inline `options.modifiers` to call `keyboard.down`/`up` automatically around the drag.
- [ ] Support both relative (`rel`: {dx, dy}) and absolute (`abs`: {x, y}) waypoints; default to relative to maintain backwards compatibility.
- [ ] Incorporate easing via simple cubic interpolation or step-based transitions (`options.steps` override).
- [ ] Add regression tests in `PROJECTS/WINTESTLAB/wintestlab_v7/tests/test_actions_drag.py` that verify waypoint traversal and axis constraints using mocked `page.mouse`.
- [ ] Create helper payloads + update README with usage guidance and screenshots of marquee/link operations.

## Definition of Done
- Headed run on Windows successfully performs a marquee selection (dragging a rectangular region) and a link-handle drag with visible modifier effect (e.g., Alt duplication tooltip).
- Unit tests for drag orchestration pass; path traversal validated with at least two waypoint shapes (L-shape, curved approximation).
- Tech-tree payloads stored and referenced in documentation; helper CLI can send them without schema errors.
- No regressions to existing straight-offset drags (backwards compatibility confirmed via existing drag payload replay).

## Evidence to Supply
- Test artifact: `PROJECTS/WINTESTLAB/wintestlab_v7/artifacts/drag_waypoint_tests.log`
- Screen recording or animated GIF (marquee): `PROJECTS/WINTESTLAB/wintestlab_v7/artifacts/tech_tree_marquee_demo.mp4`
- Payload files: `PROJECTS/WINTESTLAB/wintestlab_helper/payloads/tech_tree/marquee_select.json`, `.../link_handle_drag.json`
- README diff demonstrating new schema fields and examples.
