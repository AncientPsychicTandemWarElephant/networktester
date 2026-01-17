# SoW-019 – GPU Detection & Adaptive Performance

**Status:** In Progress

## Goal
Detect GPU capabilities on supported platforms and adjust browser pool performance settings automatically.

## Required Deliverables
1. **Hardware Probing:**
   - Implement platform-specific probes in `wintestlab_v7/core/gpu_detector.py` using:
     - Windows: `wmic path win32_VideoController get Name,DriverVersion`
     - Linux: `lspci -nnk`, `nvidia-smi --query-gpu=name,driver_version --format=csv,noheader`, fallback to `/sys/class/drm`.
     - macOS: `system_profiler SPDisplaysDataType`.
   - Parse results into `GPUInfo` (vendor, driver version, VRAM MB, acceleration flags). Handle missing tools gracefully and log warnings.
2. **Adaptive Profiles:**
   - Update `AdaptivePerformanceManager` to consume the new `GPUInfo` and set `PerformanceConfig` (GPU on/off, pool size, video recording) accordingly.
   - Add configuration overrides via helper CLI (`./wintestlab-helper --show-gpu`) that prints detected info and applied profile.
3. **Testing:**
   - Create unit tests in `tests/test_gpu_detector.py` mocking subprocess outputs for each platform, asserting vendor/driver/VRAM parsing.
   - Add integration tests that simulate hardware absence and ensure fallback to software profile.
4. **Documentation:**
   - Update `codexoptimisation/DEPLOYMENT_RUNBOOK.md` and `OPERATOR_GUIDE.md` with a “Verify GPU Detection” checklist including sample commands and remediation when detection fails.

## Definition of Done
- `pytest wintestlab_v7/tests/test_gpu_detector.py -q` passes with coverage for Windows/Linux/macOS branches.
- Running `./wintestlab-helper --show-gpu` prints detected vendor/profile on a test machine (or using mocked outputs via CLI flag `--simulate`).
- Documentation contains clear verification steps for operators.

## References
- `wintestlab_v7/core/gpu_detector.py`
- `wintestlab_v7/core/adaptive_performance.py`
- `wintestlab_v7/tests/test_gpu_detector.py` (to be created)
- `wintestlab_v7/SOW_ISSUES_IDENTIFIED.md`
