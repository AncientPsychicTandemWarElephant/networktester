# SoW-018 – Browser Pool Health Monitoring

**Status:** In Progress

## Goal
Deliver production-grade monitoring for the browser pool so long-running suites expose resource usage, health, and cleanup behaviour.

## Required Deliverables
1. **Prometheus Export:**
   - Extend `wintestlab_v7/core/pool_metrics.py` so a callable (e.g., `export_prometheus()` or similar) returns metrics covering: initialised flag, GPU enabled flag, fallback flag, available/in-use counts, total created/recycled, orphan cleanup count, memory usage MB, CPU percent, last health summary counts.
   - Expose an executable script (`wintestlab_v7/tools/dump_pool_metrics.py`) that prints Prometheus-formatted metrics to stdout.
2. **Endurance Validation:**
   - Create `scripts/run_browser_pool_endurance.py` that runs the pool with mocks for 24 simulated hours (can accelerate time) and records memory/CPU trend data in `reports/browser_pool_endurance.json`.
   - Provide assertions in a new test (`tests/test_browser_pool_endurance.py`) that parse the JSON and ensure memory growth < 5% and orphan count <= threshold.
3. **Documentation:**
   - Update `codexoptimisation/DEPLOYMENT_RUNBOOK.md` with a “Health Monitoring” section including scrape config, CLI command (`python wintestlab_v7/tools/dump_pool_metrics.py`), and alert thresholds.
   - Add a troubleshooting entry describing remediation when `wintestlab_pool_unhealthy_contexts > 0`.

## Definition of Done
- Running `python wintestlab_v7/tools/dump_pool_metrics.py` after a test run outputs Prometheus metrics matching the spec above.
- `pytest wintestlab_v7/tests/test_browser_pool_metrics.py::test_prometheus_export_valid` passes.
- `python scripts/run_browser_pool_endurance.py --hours 24 --output reports/browser_pool_endurance.json` generates the JSON and `pytest wintestlab_v7/tests/test_browser_pool_endurance.py` verifies the thresholds.
- `DEPLOYMENT_RUNBOOK.md` contains explicit monitoring instructions linked to the new tools/metrics, and passes manual review.

## References
- `wintestlab_v7/core/browser_pool.py`
- `wintestlab_v7/core/pool_metrics.py`
- `wintestlab_v7/core/browser_pool_health.py`
- `codexoptimisation/DEPLOYMENT_RUNBOOK.md`
