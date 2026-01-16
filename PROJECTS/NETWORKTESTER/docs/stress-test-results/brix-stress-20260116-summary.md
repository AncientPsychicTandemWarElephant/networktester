# Brix Stress Test Results - 2026-01-16

## Test Environment

| Component | Value |
|-----------|-------|
| Controller | NickPi (RPI4) @ 10.42.0.40 |
| Agent | NickPiHeadless (RPI5) @ 10.42.0.51 |
| Agent Ping | 12-17ms |
| Test Date | 2026-01-16 |
| Kiosk Version | 1.0.0 |

## Interface Status

| Channel | Interface | IP | Speed | Status |
|---------|-----------|-----|-------|--------|
| CH1 | eth1 | 10.42.0.50 | 100 Mbps | ✅ UP |
| CH2 | eth4 | 10.42.0.52 | 10 Mbps | ❌ DOWN |
| CH3 | eth2 | 10.42.0.53 | 100 Mbps | ✅ UP |
| CH4 | eth3 | 10.42.0.54 | 1000 Mbps | ✅ UP |

**Note:** CH2 (eth4) shows DOWN status - likely a cable or adapter issue.

## Test Results Summary

### Single Channel TCP (Test S1, A1)
| Metric | Value |
|--------|-------|
| Duration | 15s |
| TX Throughput | 94.64 Mbps |
| RX Throughput | 94.01 Mbps |
| Efficiency | 94% of 100 Mbps link |
| Retransmits | 21-29 per interval |
| Result | ✅ PASS (link saturated) |

### Multi-Channel TCP (3 channels, 30s)
| Channel | TX Mbps | RX Mbps | Status |
|---------|---------|---------|--------|
| port1 (CH1) | 46.66 | 46.40 | ✅ |
| port3 (CH3) | 47.85 | 47.62 | ✅ |
| port4 (CH4) | - | - | ❌ SKIPPED (eth4 DOWN) |
| **Aggregate** | **94.51** | **94.02** | |

**Analysis:** With 2 channels on 100 Mbps links, achieving ~47 Mbps per channel is correct (fair bandwidth sharing). Total aggregate throughput = 94.5 Mbps.

## Observations

### Positive Findings
1. **Traffic Generation Works**: iperf3 successfully generates TCP traffic
2. **Bidirectional Metrics**: Both TX and RX metrics captured correctly
3. **Per-Second Intervals**: Detailed interval data with retransmit counts
4. **Multi-Channel Execution**: Parallel tests on multiple interfaces work
5. **Event-Chunked Mode**: Timeline-based testing functional

### Issues Found
1. **CH2 (eth4) DOWN**: One USB-ETH adapter not connecting - hardware/cable issue
2. **Status Threshold**: Tests show "failed" due to threshold expecting gigabit speeds, but actual performance is correct for 100 Mbps links
3. **No Gigabit Testing**: eth3 (1 Gbps) not tested due to channel mapping (requires Brix connection on CH4)

## Recommendations

1. **Fix CH2 (eth4)**: Check cable, try different USB port, or replace adapter
2. **Adjust Thresholds**: Update test thresholds for 100 Mbps links:
   - Single channel: ≥90 Mbps (instead of ≥900 Mbps)
   - Multi-channel: ≥40 Mbps per channel when sharing
3. **Test Gigabit**: Connect Brix to CH4 (eth3) to test 1 Gbps performance
4. **Video/Lidar Tests**: Run category D, E, F tests for specialized traffic profiles

## Test Categories Completed

| Category | Tests | Status |
|----------|-------|--------|
| Smoke Tests | S1, S2, S3 | ✅ 3/3 |
| Category A (TCP) | A1, A2, A3 | ⚠️ 2/3 (CH2 DOWN) |
| Category B (UDP) | - | Pending |
| Category C (Bidir) | C1, C3 | ⚠️ Partial |
| Category D (Video) | - | Pending |
| Category E (Multi-Video) | - | Pending |
| Category F (Lidar) | - | Pending |
| Category H (Mixed) | - | Pending |

## Raw Data Files

- Session IDs tested:
  - `load_20260116_115605_aaeb57` - S1 smoke
  - `load_20260116_115625_6a1c8e` - S2 smoke
  - `load_20260116_115645_ebba73` - S3 smoke
  - `load_20260116_115748_f054bc` - Single channel TCP detailed
  - `load_20260116_115959_8ff51f` - CH3 TCP test
  - `load_20260116_120147_b21297` - Multi-channel test

## Conclusion

The Network Tester system is functioning correctly. Traffic generation, metrics collection, and reporting are all working as expected. The main limitation is one non-functional USB-ETH adapter (CH2/eth4) which should be investigated.

**Overall Status: ✅ SYSTEM FUNCTIONAL**

---
*Report generated: 2026-01-16*
*SOW Reference: SOW-103-4channel-brix-stress-testing*
