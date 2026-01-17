#!/bin/bash
# SOW-041: Run overnight stress tests for deferred video analysis
#
# Usage:
#   ./run_overnight.sh         # Full test (~4 hours)
#   ./run_overnight.sh --quick # Quick test (~30 min)

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Create results directory
RESULTS_DIR="$SCRIPT_DIR/stress_test_results"
mkdir -p "$RESULTS_DIR"

# Generate timestamped log name
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
LOG_FILE="$RESULTS_DIR/run_${TIMESTAMP}.log"

echo "=============================================="
echo "SOW-041 Deferred Video Analysis Stress Tests"
echo "=============================================="
echo ""
echo "Start time: $(date)"
echo "Log file:   $LOG_FILE"
echo "Results:    $RESULTS_DIR"
echo ""

# Check for FFmpeg
if ! command -v ffmpeg &> /dev/null; then
    echo "ERROR: ffmpeg not found in PATH"
    exit 1
fi

# Check available disk space
AVAILABLE_MB=$(df /tmp | awk 'NR==2 {print int($4/1024)}')
echo "Available disk space: ${AVAILABLE_MB} MB"

if [ "$AVAILABLE_MB" -lt 500 ]; then
    echo "WARNING: Less than 500MB available - some tests may fail"
fi

# Clean any leftover buffer files
rm -f /tmp/video_buffer/*.ts 2>/dev/null || true

# Determine test mode
MODE_FLAG=""
MODE_DESC="FULL (~4 hours)"
if [ "$1" == "--quick" ] || [ "$1" == "-q" ]; then
    MODE_FLAG="--quick"
    MODE_DESC="QUICK (~30 min)"
fi

echo "Test mode: $MODE_DESC"
echo ""
echo "Starting tests..."
echo "=============================================="
echo ""

# Run the tests
python3 deferred_video_stress_test.py $MODE_FLAG --output "$RESULTS_DIR" 2>&1 | tee "$LOG_FILE"

EXIT_CODE=${PIPESTATUS[0]}

echo ""
echo "=============================================="
echo "Tests completed at: $(date)"
echo "Exit code: $EXIT_CODE"
echo ""
echo "Results saved to: $RESULTS_DIR"
echo ""

# List result files
echo "Output files:"
ls -lh "$RESULTS_DIR"/*.{csv,json,txt} 2>/dev/null | tail -6 || true

exit $EXIT_CODE
