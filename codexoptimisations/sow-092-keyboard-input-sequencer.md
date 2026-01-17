# SoW-092 – Keyboard Input Sequencer & Modifier Chords

## Objective
Give WinTestLab’s deep-action runtime full support for complex keyboard interactions (press-and-hold modifiers, multi-key chords, explicit key up/down events) so space+drag, Alt-click context triggers, and undo/redo sequences can be expressed reliably in payloads and helper scripts.

## Current Gaps
- `ActionType` only exposes `PRESS`, which immediately sends `page.press()` and cannot sustain modifiers across actions.
- Drag workflows that rely on held keys (e.g., `Space` + drag to pan) are impossible; `page.keyboard.down()`/`up()` are never called.
- Helper payloads lack syntax for declaring sustained chords or staged key sequences; documentation doesn’t teach agents how to express them.
- No automated coverage proves that modifiers remain latched during chained actions.

## Deliverables
1. **Runtime API**: Extend `ActionType`/`ActionOrchestrator` with `KEY_DOWN`, `KEY_UP`, and `KEY_SEQUENCE` (batched chords) handling, including internal state tracking of depressed keys and defensive release on teardown.
2. **Payload Syntax**: Update payload schema (`wintestlab_helper/templates.py`, tech-tree JSON samples) to allow declarative chord definitions, e.g.:
   ```json
   {"type": "key_down", "value": "Alt"}
   {"type": "drag_and_drop", "options": {"to_offset": {"x": 120, "y": 40}, "modifiers": ["Alt"]}}
   {"type": "key_up", "value": "Alt"}
   ```
3. **Helper CLI**: Enhance `wintestlab_helper.send_payload` and `run_headed_smoke.py` to validate/surface keyboard metadata, plus add a quick demo scenario (`tech_tree/modifier_drag.json`).
4. **Safety Net**: Ensure executor forcibly releases any latched keys when an investigation completes or errors.
5. **Tests**: New async unit tests under `PROJECTS/WINTESTLAB/wintestlab_v7/tests` that mock `page.keyboard` and assert call order/state (down → drag → up). Include regression coverage for repeated chords and unexpected duplication.
6. **Docs**: Update `wintestlab_helper/payloads/tech_tree/README.md` and WinTestLab usage guide with examples for sustained modifiers and combos (Alt+H, Shift+C, Ctrl+Z, etc.).

## Implementation Checklist
- [ ] Introduce new action types and orchestration branches in `PROJECTS/WINTESTLAB/wintestlab_v7/actions/__init__.py` (plus export).
- [ ] Add modifier-state bookkeeping to `ActionOrchestrator` and expose for use by drag actions when `options.modifiers` is provided.
- [ ] Update `EnhancedTestExecutorV7._execute_deep_actions` to normalise legacy payload keys (e.g., `keys: ["Alt", "Shift"]`).
- [ ] Extend helper tooling (`PROJECTS/WINTESTLAB/wintestlab_helper/*.py`) with schema validation and new canned payload(s).
- [ ] Create tests in `PROJECTS/WINTESTLAB/wintestlab_v7/tests/test_actions_keyboard.py` covering down/up, nested sequences, and cleanup on error.
- [ ] Add agent-facing docs & changelog entries noting the new action repertoire.

## Definition of Done
- Headed smoke run on Windows shows a payload that holds `Space` while dragging to pan; Chromium visibly pans and no stuck keys remain afterwards.
- Test suite (`pytest`) passes locally with keyboard tests exercised; Playwright-free isolates still green.
- Helper README demonstrates at least one chord-enabled scenario for tech-tree automation.
- New payloads stored under `wintestlab_helper/payloads/tech_tree/` validated via `wintestlab_helper.send_payload` against the forensic server.

## Evidence to Supply
- Test log: `PROJECTS/WINTESTLAB/wintestlab_v7/artifacts/keyboard_chord_tests.log`
- Headed demo recording/screenshot: `PROJECTS/WINTESTLAB/wintestlab_v7/artifacts/tech_tree_space_pan.mp4`
- Payload example committed: `PROJECTS/WINTESTLAB/wintestlab_helper/payloads/tech_tree/modifier_drag.json`
- Documentation diff referencing the new action types.
