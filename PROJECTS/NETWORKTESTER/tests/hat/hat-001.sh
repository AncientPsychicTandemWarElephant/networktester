#!/bin/bash
# HAT-001: Pi System Health Check
# Validates CPU temperature, memory, and storage before deployment
#
# Exit codes:
#   0 - All checks passed
#   1 - One or more checks failed

set -e

echo "=== HAT-001: Pi System Health ==="

# CPU Temperature
# Use vcgencmd on Raspberry Pi, fallback to thermal zone on other systems
if command -v vcgencmd &>/dev/null; then
    temp=$(vcgencmd measure_temp | grep -oP '\d+\.\d+')
else
    # Fallback for non-Pi systems or testing
    if [ -f /sys/class/thermal/thermal_zone0/temp ]; then
        temp_raw=$(cat /sys/class/thermal/thermal_zone0/temp)
        temp=$(echo "scale=1; $temp_raw / 1000" | bc)
    else
        echo "[SKIP] CPU Temperature: Cannot read temperature (not a Pi?)"
        temp="0"
    fi
fi

if [ "$temp" != "0" ]; then
    if (( $(echo "$temp < 80.0" | bc -l) )); then
        echo "[PASS] CPU Temperature: ${temp}°C"
    else
        echo "[FAIL] CPU Temperature: ${temp}°C (threshold: 80°C)"
        exit 1
    fi
fi

# Memory - check available memory (includes buffers/cache)
mem_free=$(free -m | awk '/^Mem:/{print $7}')
if [ "$mem_free" -gt 512 ]; then
    echo "[PASS] Available Memory: ${mem_free}MB"
else
    echo "[FAIL] Available Memory: ${mem_free}MB (threshold: 512MB)"
    exit 1
fi

# Storage - check root filesystem
disk_free=$(df -BG / | awk 'NR==2{print $4}' | tr -d 'G')
if [ "$disk_free" -gt 1 ]; then
    echo "[PASS] Available Storage: ${disk_free}GB"
else
    echo "[FAIL] Available Storage: ${disk_free}GB (threshold: 1GB)"
    exit 1
fi

echo "[PASS] HAT-001 Complete"
exit 0
