# SoW-028 – Status & Documentation Alignment

**Status:** Planned

## Goal
Ensure status artefacts (`plan.md`, `SOW_STATUS.md`, SoW markdowns) accurately describe remaining work so reviewers can confirm completion without code inspection.

## Required Deliverables
1. **Status Sync Script:**
   - Add `scripts/check_sow_status.py` that parses active SoW markdown files and verifies `plan.md`/`SOW_STATUS.md` contain matching status keywords.
   - Fail CI if discrepancies are found.
2. **Documentation Updates:**
   - Create a references section in each active SoW linking to code/tests/docs deliverables.
   - Update `plan.md` to include completion criteria per SoW and link to the script above.
3. **Process Note:**
   - Document in `OPERATOR_GUIDE.md` how to run the status check prior to sign-off.

## Definition of Done
- Running `python scripts/check_sow_status.py` exits 0 when plan/status/SoW files agree and exits 1 when they diverge.
- `plan.md` references the script and contains correct status entries for all active SoWs.
- `OPERATOR_GUIDE.md` describes the status-check procedure.

## References
- `codexoptimisation/plan.md`
- `codexoptimisation/SOW_STATUS.md`
- `scripts/check_sow_status.py` (to be implemented)
