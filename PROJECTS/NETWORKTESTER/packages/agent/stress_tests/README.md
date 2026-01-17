# SOW-041 Deferred Video Analysis Stress Tests

Comprehensive stress test suite to determine practical limits of the deferred video analysis system on Raspberry Pi 4.

## Test Suites

| Suite | Description | Duration (Full) |
|-------|-------------|-----------------|
| 1. Duration Scaling | Single 4K30 stream at 10s, 30s, 60s, 120s, 180s, 300s | ~45 min |
| 2. Concurrent Streams | 1-4 simultaneous 4K30 streams | ~30 min |
| 3. Profile Comparison | video-hd, video-4k30, video-4k60 | ~15 min |
| 4. Storage Boundaries | 25%, 50%, 75% storage fill | ~30 min |
| 5. Write Speed | 25Mbps, 50Mbps, 100Mbps throughput | ~20 min |
| 6. Endurance | 5-minute continuous 4K30 stream | ~30 min |

**Total Full Run: ~3-4 hours**

## Usage

### Quick Validation (~30 min)
```bash
cd /home/pi/networktester/packages/agent/stress_tests
python3 deferred_video_stress_test.py --quick
```

### Full Overnight Run (~4 hours)
```bash
cd /home/pi/networktester/packages/agent/stress_tests
nohup python3 deferred_video_stress_test.py > stress_test_stdout.log 2>&1 &
```

### Custom Output Directory
```bash
python3 deferred_video_stress_test.py --output /path/to/results
```

## Output Files

Results are saved to `stress_test_results/` (or custom directory):

- `stress_test_results_YYYYMMDD_HHMMSS.csv` - Raw data for analysis
- `stress_test_results_YYYYMMDD_HHMMSS.json` - Full results with system info
- `stress_test_report_YYYYMMDD_HHMMSS.txt` - Human-readable summary
- `stress_test.log` - Execution log

## Key Metrics Collected

| Metric | Description |
|--------|-------------|
| `buffer_time_seconds` | Time to write video to disk |
| `buffer_write_speed_mbps` | Disk write throughput |
| `analysis_time_seconds` | Time to decode/analyze video |
| `analysis_decode_speed` | Decode speed (x realtime) |
| `frame_loss_percent` | Percentage of frames lost |
| `decode_errors` | Number of decode errors |
| `cpu_peak_percent` | Peak CPU usage |
| `memory_peak_mb` | Peak memory usage |

## Pass Criteria

A test passes if:
- Frame loss < 5%
- No decode errors
- Analysis time < 150% of expected

## Requirements

- Python 3.8+
- FFmpeg with h264_v4l2m2m support (for Pi 4 hardware decode)
- ~500MB free disk space for buffer files
- Tests generate temporary files in `/tmp/video_buffer/`

## Monitoring Progress

Watch the log in real-time:
```bash
tail -f stress_test.log
```

Check test progress:
```bash
grep "Starting test:" stress_test.log | wc -l
```

## After Test Completion

1. Review the report file for summary and recommendations
2. Check CSV for detailed metrics per test
3. Look for patterns in failures to identify limits
4. Update SOW-041 with discovered limits

## Troubleshooting

**"Permission denied"**: Ensure script is executable
```bash
chmod +x deferred_video_stress_test.py
```

**"No space left on device"**: Tests may fill storage
```bash
rm -rf /tmp/video_buffer/*.ts
```

**FFmpeg errors**: Ensure FFmpeg is installed with hardware acceleration
```bash
ffmpeg -decoders | grep v4l2
```
