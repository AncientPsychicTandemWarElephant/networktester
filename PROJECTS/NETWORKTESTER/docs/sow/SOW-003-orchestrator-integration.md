# SOW-003: Orchestrator Integration for Mission Control UI

## Overview

Integrate the existing `TestOrchestrator` with `app_v3.py` to enable real network testing through the Mission Control GUI. Replace demo mode with actual iperf3 throughput tests, ping latency measurements, and ethtool link/error detection.

## Current State

- **app_v3.py**: Runs in demo mode with simulated data
- **orchestrator.py**: Fully functional test sequence (link → error baseline → latency → TX → RX → stress → error check)
- **Gap**: No integration between GUI and orchestrator

## Goals

1. Run real network tests from the GUI
2. Display live progress and metrics during tests
3. Handle errors gracefully with user feedback
4. Store results for report generation
5. Support test cancellation
6. Auto-configure agent connection

---

## 1. Configuration System

### 1.1 Settings File

Create `~/.networktester/config.json`:

```json
{
  "interface": "eth0",
  "agent_ip": "192.168.100.2",
  "agent_ssh_ip": "10.0.0.48",
  "agent_ssh_user": "ntrevean",
  "thresholds": {
    "throughput_pass": 90,
    "throughput_warn": 80,
    "latency_pass": 5,
    "latency_warn": 10,
    "jitter_pass": 2,
    "jitter_warn": 5
  },
  "test_durations": {
    "latency_count": 100,
    "throughput_seconds": 10,
    "stress_seconds": 15
  }
}
```

### 1.2 Config Loading

```python
def load_config() -> dict:
    """Load config from file or return defaults."""
    config_path = Path.home() / ".networktester" / "config.json"
    if config_path.exists():
        return json.loads(config_path.read_text())
    return DEFAULT_CONFIG
```

### 1.3 Runtime Override

- Serial input prefix can specify interface: `eth1:TEST-001`
- Environment variables: `NETWORKTESTER_INTERFACE`, `NETWORKTESTER_AGENT_IP`

---

## 2. Orchestrator Integration

### 2.1 Phase Mapping

| Orchestrator Phase | GUI Tab | Duration |
|-------------------|---------|----------|
| `LINK_CHECK` | `link` | ~1s |
| `ERROR_BASELINE` | `error` | ~1s |
| `LATENCY_TEST` | `latency` | ~6s (100 pings) |
| `THROUGHPUT_TX` | `tx` | ~12s (10s + overhead) |
| `THROUGHPUT_RX` | `rx` | ~12s (10s + overhead) |
| `STRESS_TEST` | `stress` | ~18s (15s + overhead) |
| `ERROR_CHECK` | `check` | ~1s |
| `COMPLETE` | `report` | N/A |

### 2.2 Progress Callback Integration

```python
def _on_orchestrator_progress(self, phase: TestPhase, progress: float, message: str):
    """Handle progress updates from orchestrator."""
    # Map phase to tab
    phase_to_tab = {
        TestPhase.LINK_CHECK: 'link',
        TestPhase.ERROR_BASELINE: 'error',
        TestPhase.LATENCY_TEST: 'latency',
        TestPhase.THROUGHPUT_TX: 'tx',
        TestPhase.THROUGHPUT_RX: 'rx',
        TestPhase.STRESS_TEST: 'stress',
        TestPhase.ERROR_CHECK: 'check',
        TestPhase.COMPLETE: 'report',
    }

    tab_id = phase_to_tab.get(phase)
    if tab_id:
        self.root.after(0, lambda: self._set_phase_running(tab_id))
```

### 2.3 Live Data Streaming

Extend `TestOrchestrator` with data callbacks:

```python
class TestOrchestrator:
    def set_data_callback(self, callback: Callable[[str, Any], None]):
        """Set callback for live data: (data_type, value)"""
        self.data_callback = callback

    def _emit_data(self, data_type: str, value: Any):
        if self.data_callback:
            self.data_callback(data_type, value)
```

Data types:
- `latency_sample`: Single ping RTT (ms)
- `throughput_tx`: Current TX rate (Mbps)
- `throughput_rx`: Current RX rate (Mbps)
- `stress_tx`: Stress test TX rate (Mbps)
- `stress_rx`: Stress test RX rate (Mbps)
- `link_info`: LinkInfo object
- `error_stats`: NICStats delta

### 2.4 Streaming iperf3

Replace batch iperf3 with streaming output:

```python
def _run_iperf_streaming(self, reverse: bool = False, duration: int = 10):
    """Run iperf3 with per-second callbacks."""
    cmd = ['iperf3', '-c', self.agent_ip, '-t', str(duration), '-J', '-i', '1']
    if reverse:
        cmd.append('-R')

    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    # Read output incrementally
    output = ""
    for line in process.stdout:
        output += line
        # Parse intermediate JSON for live updates
        # Emit throughput_tx or throughput_rx samples

    process.wait()
    return json.loads(output)
```

---

## 3. GUI Updates

### 3.1 Real Test Execution

Replace `_run_demo_test()` with `_run_real_test()`:

```python
def _run_real_test(self):
    """Execute real test sequence via orchestrator."""
    try:
        # Start iperf server on agent
        if not start_iperf_server_on_agent(self.agent_ssh_ip, self.agent_ssh_user):
            self.root.after(0, lambda: self._show_error("Cannot start iperf server on agent"))
            return

        # Create orchestrator
        self.orchestrator = TestOrchestrator(
            interface=self.interface,
            agent_ip=self.agent_ip
        )
        self.orchestrator.set_progress_callback(self._on_progress)
        self.orchestrator.set_data_callback(self._on_data)

        # Run test
        serial = self.serial_var.get().strip()
        report = self.orchestrator.run_test(serial)

        # Store results
        self.test_results = self._convert_report(report)

        # Show report
        self.root.after(0, lambda: self.select_tab('report'))

    except Exception as e:
        self.root.after(0, lambda: self._show_error(str(e)))
    finally:
        self.root.after(0, self._test_complete)
```

### 3.2 Live Plot Updates

```python
def _on_data(self, data_type: str, value: Any):
    """Handle live data from orchestrator."""
    if data_type == 'latency_sample':
        self.root.after(0, lambda: self._update_latency(value))
    elif data_type == 'throughput_tx':
        self.root.after(0, lambda: self._update_tx(value))
    elif data_type == 'throughput_rx':
        self.root.after(0, lambda: self._update_rx(value))
    elif data_type in ('stress_tx', 'stress_rx'):
        self.root.after(0, lambda: self._update_stress(data_type, value))

def _update_latency(self, value_ms: float):
    """Update latency plot and metrics."""
    self.plots['latency'].add_point(value_ms)
    self.metrics_bar.set_latency(value_ms)
    self.stats_box.set_value(1, f"{value_ms:.2f} ms")
```

### 3.3 Test Result Conversion

```python
def _sum_errors(stats: NICStats) -> int:
    """Sum all error counters from NIC stats."""
    return (stats.rx_errors + stats.tx_errors + stats.rx_crc_errors +
            stats.rx_frame_errors + stats.rx_fifo_errors + stats.collisions)

def _convert_report(self, report: TetherTestReport) -> dict:
    """Convert orchestrator report to GUI format."""
    return {
        'serial': report.serial_number,
        'start_time': datetime.fromisoformat(report.timestamp),
        'duration': int(report.duration_seconds),
        'overall': 'PASS' if report.overall_status == TestStatus.PASS else 'FAIL',
        'link_speed': f"{report.link_info.speed}M" if report.link_info else '--',
        'link_duplex': report.link_info.duplex.title() if report.link_info else '',
        'latency': {
            'min': report.latency_avg_ms - report.jitter_ms,  # Approximate
            'avg': report.latency_avg_ms,
            'max': report.latency_max_ms,
            'jitter': report.jitter_ms,
            'data': list(self.plots['latency'].data),
        },
        'tx': {
            'avg': report.throughput_tx_mbps,
            'peak': max(self.plots['tx'].data) if self.plots['tx'].data else 0,
            'data': list(self.plots['tx'].data),
        },
        'rx': {
            'avg': report.throughput_rx_mbps,
            'peak': max(self.plots['rx'].data) if self.plots['rx'].data else 0,
            'data': list(self.plots['rx'].data),
        },
        'stress': {
            'tx_avg': 0,  # Extract from stress test details
            'rx_avg': 0,
            'stable': True,
        },
        'errors': {
            'before': _sum_errors(report.stats_before) if report.stats_before else 0,
            'after': _sum_errors(report.stats_after) if report.stats_after else 0,
            'delta': report.error_count,
        },
        'packet_loss': report.packet_loss_pct,
    }
```

---

## 4. Error Handling

### 4.1 Error Types

| Error | User Message | Recovery |
|-------|--------------|----------|
| No link detected | "No network link - check cable" | Show on LINK tab, stop test |
| Agent unreachable | "Cannot reach agent at X.X.X.X" | Toast, allow retry |
| iperf server failed | "Cannot start iperf server on agent" | Toast, allow retry |
| iperf test timeout | "Throughput test timed out" | Mark phase FAIL, continue |
| SSH failure | "Cannot connect to agent via SSH" | Toast with SSH details |
| Interface not found | "Interface eth0 not found" | Show config dialog |

### 4.2 Toast Notifications

```python
def _show_toast(self, message: str, level: str = 'error', duration_ms: int = 5000):
    """Show temporary notification."""
    colors = {
        'error': COLORS['status_fail'],
        'warning': COLORS['status_warn'],
        'success': COLORS['status_pass'],
        'info': COLORS['accent'],
    }

    toast = ctk.CTkFrame(self.root, fg_color=colors.get(level, COLORS['bg_panel']))
    # Position at bottom center, auto-dismiss after duration
```

### 4.3 Connection Status Indicator

Update header link status dynamically:

```python
def _update_link_status(self, speed: int, connected: bool):
    """Update link indicator in header."""
    if connected and speed >= 1000:
        self.link_label.configure(text=f"1000M", text_color=COLORS['status_pass'])
    elif connected:
        self.link_label.configure(text=f"{speed}M", text_color=COLORS['status_warn'])
    else:
        self.link_label.configure(text="NO LINK", text_color=COLORS['status_fail'])
```

---

## 5. Test Cancellation

### 5.1 Stop Button Behavior

When STOP pressed during test:

1. Set `orchestrator.cancel()`
2. Wait for current phase to complete (max 5s)
3. Mark remaining phases as SKIPPED
4. Show partial report with completed results
5. Reset button to "NEW TEST"

### 5.2 Graceful Shutdown

```python
def stop_test(self):
    """Stop the current test."""
    if self.orchestrator:
        self.orchestrator.cancel()

    # Update UI
    self.action_btn.configure(text="STOPPING...", state='disabled')

    # Don't reset immediately - wait for thread to finish
```

---

## 6. Agent Auto-Setup

### 6.1 Pre-Test Checks

Before running test:

```python
def _preflight_checks(self) -> bool:
    """Run pre-test validation."""
    checks = [
        ('Link detection', self._check_link),
        ('Agent ping', self._check_agent_ping),
        ('SSH connection', self._check_ssh),
        ('iperf server', self._start_iperf_server),
    ]

    for name, check_func in checks:
        self._show_status(f"Checking {name}...")
        if not check_func():
            self._show_error(f"{name} failed")
            return False

    return True
```

### 6.2 SSH Key Setup

If SSH fails, show setup instructions:

```
SSH connection failed. Run on controller:
  ssh-keygen -t ed25519
  ssh-copy-id ntrevean@10.0.0.48
```

---

## 7. Results Persistence

### 7.1 Auto-Save Results

After each test:

```python
def _save_result(self, report: TetherTestReport):
    """Save test result to disk."""
    results_dir = Path.home() / ".networktester" / "results"
    results_dir.mkdir(parents=True, exist_ok=True)

    filename = f"{report.serial_number}_{report.timestamp.replace(':', '-')}.json"
    filepath = results_dir / filename

    filepath.write_text(json.dumps(report.to_dict(), indent=2))
```

### 7.2 Result History

Future: Add history tab showing past results for same serial number.

---

## 8. Implementation Phases

### Phase 1: Basic Integration (Priority)
- [ ] Connect orchestrator to GUI
- [ ] Map phases to tabs
- [ ] Update plots with real data
- [ ] Show pass/fail results

### Phase 2: Live Streaming
- [ ] Streaming iperf3 output
- [ ] Per-second plot updates
- [ ] Real-time metrics bar

### Phase 3: Error Handling
- [ ] Toast notifications
- [ ] Graceful failure handling
- [ ] Connection diagnostics

### Phase 4: Polish
- [ ] Config file support
- [ ] Result auto-save
- [ ] Test history
- [ ] PDF export

---

## 9. Testing Checklist

### 9.1 Unit Tests
- [ ] Config loading with missing file
- [ ] Phase mapping completeness
- [ ] Report conversion accuracy

### 9.2 Integration Tests
- [ ] Full test sequence on real hardware
- [ ] Cancellation mid-test
- [ ] Agent disconnect during test
- [ ] Link failure during test

### 9.3 UI Tests
- [ ] All tabs update during test
- [ ] Report shows correct data
- [ ] Error toasts appear and dismiss
- [ ] Button states correct throughout

---

## 10. Acceptance Criteria

1. **Functional**: User can run a complete network test from GUI and see results
2. **Live Updates**: Plots update in real-time during throughput tests
3. **Error Handling**: Failures are clearly communicated with actionable messages
4. **Reliability**: Test can be cancelled without hanging
5. **Persistence**: Results are saved for later review
6. **Performance**: UI remains responsive during tests (no freezing)

---

## Files to Modify

| File | Changes |
|------|---------|
| `app_v3.py` | Add real test execution, data callbacks, error handling |
| `orchestrator.py` | Add data_callback, streaming iperf3 |
| `themes/mission_control.py` | Add toast colors |
| `components/toast.py` | New file for toast notifications |
| `utils/config.py` | New file for config management |

## Dependencies

- Existing: `iperf3`, `ethtool`, `ping`
- New: None

## Estimated Effort

- Phase 1: 2-3 hours
- Phase 2: 2-3 hours
- Phase 3: 1-2 hours
- Phase 4: 2-3 hours
- **Total**: ~10 hours
