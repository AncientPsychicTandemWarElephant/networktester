# SoW-094 – Zoom Gestures & Viewport Control Toolkit

## Objective
Add first-class support for zooming, scrolling, and viewport/device configuration so WinTestLab can stress responsive layouts, tech-tree scale changes, and GPU rendering behaviours.

## Current Gaps
- Only basic `SCROLL` and `WHEEL` actions exist; no canned pinch gestures, zoom-centric wheel bursts, or keyboard zoom shortcuts.
- Tests cannot set viewport size/device pixel ratio mid-run; must rely on context defaults set before `new_page()`.
- Payload authors lack helper recipes or schema fields for repeated wheel pulses around a focal point.

## Deliverables
1. **New Action Types**: Introduce `SET_VIEWPORT`, `PINCH_GESTURE`, and `ZOOM_WHEEL_SEQUENCE` actions in the orchestrator.
2. **Context Utilities**: Allow `EnhancedTestExecutorV7` to update viewport/DPR on the fly (leveraging `page.set_viewport_size`, `page.evaluate` for DPR) and optionally emulate devices (UA/viewport combos) per action.
3. **Zoom Recipes**: Provide helper payloads such as `zoom_in_out.json` (wheel pulses), `pinch_zoom.json`, `responsive_viewport.json` with documented expectations.
4. **Helper CLI Enhancements**: Add convenience flags (`--viewport 1440x900`, `--device mobile`) that patch the payload prior to dispatch.
5. **Tests**: Unit tests verifying the orchestrator translates the new actions into Playwright calls, plus integration smoke that asserts viewport changes via `page.evaluate('window.innerWidth')`.
6. **Docs**: README/usage-guide updates covering zoom action semantics, pinch limitations (Chromium-only), and troubleshooting for GPU-dependent zoom.

## Implementation Checklist
- [ ] Extend `PROJECTS/WINTESTLAB/wintestlab_v7/actions/__init__.py` with new action enums + handlers (`_set_viewport`, `_pinch`, `_zoom_wheel_sequence`).
- [ ] Update `EnhancedTestExecutorV7` to keep references to the active `page` and expose helpers for viewport/DPR updates.
- [ ] Modify helper scripts/templates to parse CLI overrides and inject new actions.
- [ ] Add asynchronous tests in `PROJECTS/WINTESTLAB/wintestlab_v7/tests/test_actions_zoom.py` mocking `page.set_viewport_size`, `page.mouse.wheel`, and CDP pinch (via `page.context.new_cdp_session`).
- [ ] Validate behaviours on Windows; capture at least one headed session showing zoom-in/out on tech-tree.
- [ ] Refresh documentation and changelog.

## Definition of Done
- Running `zoom_in_out.json` on the Windows host visibly zooms the tech-tree canvas, with artefacts stored to the shared folder.
- Unit tests and helper CLI checks pass (`python wintestlab_helper/run_headed_smoke.py --run tech-tree --scenario zoom-in-out`).
- Documentation clearly explains when to use each action, required browser support, and example payload snippets.
- No regression to legacy scroll behaviour; existing payloads remain valid.

## Evidence to Supply
- Test log: `PROJECTS/WINTESTLAB/wintestlab_v7/artifacts/zoom_actions_tests.log`
- Headed run capture: `PROJECTS/WINTESTLAB/wintestlab_v7/artifacts/tech_tree_zoom_demo.mp4`
- Payload files: `wintestlab_helper/payloads/tech_tree/zoom_in_out.json`, `.../responsive_viewport.json`, `.../pinch_zoom.json`
- CLI help diff demonstrating new flags.
