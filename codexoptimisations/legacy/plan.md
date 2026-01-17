# Codex Optimisation Plan (Updated 2025-10-04)

## Snapshot
- **Build under review:** WinTestLab V7.11.0 pre-release (10.0.0.21 service, results share `\\10.0.0.24\SharedFolder\WinTestLab\Test Results`).
- **Ground truth:** Follow-up auditing exposed failures in the previous verification and isolation work. SoW-033 through SoW-036 have been added to close the gaps.
- **Primary blockers:**
  1. `scripts/verify_pytest_commands.py` fails (coverage/mock plugins missing) and the smoke artefact shows red runs.
  2. Isolation guard references non-existent modules and no `integration_suite_isolated.log` evidence exists.
  3. Deployment runbook still instructs `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`.
  4. GPU fallback artefacts generated in SoW-032 are not linked in operator docs.

## Remediation SoWs (Expanded)
| SoW | Status | Focus Areas | Evidence Required |
|-----|--------|-------------|-------------------|
| [029](SoW-029_browser_pool_telemetry_delivery.md) | Planned (0%) | Prometheus CLI, endurance harness, telemetry docs | `dump_pool_metrics.py`, `run_browser_pool_endurance.py`, report artefacts |
| [030](SoW-030_pytest_command_alignment.md) | Planned (0%) | Canonical pytest command & doc cleanup | superseded by SoW-033/035 outputs |
| [031](SoW-031_playwright_isolation_enforcement.md) | Planned (0%) | Playwright-free integration execution | superseded by SoW-034 outputs |
| [032](SoW-032_gpu_fallback_observability.md) | Planned (0%) | GPU fallback tests, metrics, operator runbooks | superseded by SoW-036 outputs |
| [033](SoW-033_pytest_verification_fix.md) | Planned (0%) | Fix verification harness & regenerate evidence | Passing `verify_pytest_commands.py`, clean `pytest_asyncio_smoke.txt` |
| [034](SoW-034_integration_module_alignment.md) | Planned (0%) | Real integration module + isolation log | Valid module refs + `artifacts/integration_suite_isolated.log` |
| [035](SoW-035_doc_alignment_cleanup.md) | Planned (0%) | Documentation purge of `PYTEST_DISABLE_PLUGIN_AUTOLOAD` | Runbook/operator/testing docs updated |
| [036](SoW-036_fallback_doc_alignment.md) | Planned (0%) | GPU fallback artefacts documented | Runbook/operator/testing docs link artefacts |

## Legacy Workstreams (Dependent on Remediation)
| SoW | Status | Notes |
|-----|--------|-------|
| 018 | In Progress (~35%) | Await SoW-029 outputs |
| 019 | In Progress (~45%) | Requires SoW-036 documentation + fallback validation |
| 020 | Needs Work (~15%) | Blocked until SoW-034 isolation run succeeds |
| 021 | In Progress (~30%) | Needs SoW-029/035/036 doc updates |
| 022 | Active (~20%) | Re-run after SoW-034 |
| 023 | Planned (0%) | Depends on SoW-036 |
| 024 | Planned (~10%) | Depends on SoW-029/036 |
| 025 | In Progress (~10%) | Promote only after SoW-033/035 completed |
| 026 | In Progress (~20%) | Superseded by SoW-034 |
| 027 | In Progress (~10%) | Superseded by SoW-036 |
| 028 | Planned (0%) | Re-run status check after remediation |

## Execution Order
1. Deliver telemetry tooling (SoW-029).
2. Fix pytest verification harness (SoW-033) then clean up docs (SoW-035).
3. Repair integration modules and capture isolation evidence (SoW-034).
4. Document GPU fallback artefacts (SoW-036) and update legacy SoW-027/019/023 entries.
5. Re-run status tooling and close remaining legacy SoWs once evidence is in place.

## Reporting Requirements
- After each remediation SoW, update `SOW_STATUS.md` and link to the fresh artefacts.
- Store artefacts under `wintestlab_v7/artifacts/` or `wintestlab_v7/reports/` as specified and cite them in documentation.
- Run `python wintestlab_v7/scripts/check_sow_status.py --strict` after completing SoW-033/034/035/036 to confirm there are no regressions.

## References
- `wintestlab_v7/SOW_ISSUES_IDENTIFIED.md`
- `wintestlab_v7/SOW_REALISTIC_STATUS.md`
- `codexoptimisation/SOW_STATUS.md`
- Individual SoW markdown files (`SoW-018`…`SoW-036`)
