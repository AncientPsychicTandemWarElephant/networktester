#!/bin/bash
# Test script to verify Samba setup for WinTestLab

SERVER_IP="10.0.0.24"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")

echo "=== WinTestLab Samba Setup Verification ==="
echo "Server IP: $SERVER_IP"
echo "Timestamp: $TIMESTAMP"
echo ""

# Test 1: Check directory structure
echo "1. Checking directory structure..."
if [ -d "/home/nicktrevean/shared/wintestlab_logs/installation" ] && \
   [ -d "/home/nicktrevean/shared/wintestlab_logs/runtime" ] && \
   [ -d "/home/nicktrevean/shared/wintestlab_logs/updates" ]; then
    echo "   ✅ Directory structure exists"
else
    echo "   ❌ Directory structure missing"
fi

# Test 2: Check permissions
echo ""
echo "2. Checking permissions..."
ls -la /home/nicktrevean/shared/wintestlab_logs/

# Test 3: Test local file creation
echo ""
echo "3. Testing local file creation..."
TEST_FILE="/home/nicktrevean/shared/wintestlab_logs/installation/test_${TIMESTAMP}.log"
echo "[${TIMESTAMP}] Test installation log entry" > "$TEST_FILE"
if [ -f "$TEST_FILE" ]; then
    echo "   ✅ Local file creation successful: $(basename $TEST_FILE)"
    echo "   Content: $(cat $TEST_FILE)"
else
    echo "   ❌ Local file creation failed"
fi

# Test 4: Check Samba services
echo ""
echo "4. Checking Samba services..."
if systemctl is-active smbd >/dev/null 2>&1; then
    echo "   ✅ SMBD service is running"
else
    echo "   ❌ SMBD service is not running"
fi

if systemctl is-active nmbd >/dev/null 2>&1; then
    echo "   ✅ NMBD service is running"
else
    echo "   ❌ NMBD service is not running"
fi

# Test 5: List Samba shares
echo ""
echo "5. Available Samba shares:"
smbclient -L localhost -N 2>/dev/null || echo "   ⚠️  Could not list shares (may need configuration update)"

# Test 6: Test share access (if possible)
echo ""
echo "6. Testing share access..."
if command -v smbclient >/dev/null 2>&1; then
    # Try to access the shared folder
    echo "   Testing access to //localhost/shared..."
    smbclient //localhost/shared -N -c "ls" 2>/dev/null && echo "   ✅ Share access successful" || echo "   ⚠️  Share access test failed (normal if shares not configured yet)"
else
    echo "   ⚠️  smbclient not available for testing"
fi

echo ""
echo "=== Network Access Information ==="
echo "From Windows, access the shares using:"
echo "   Main share: \\\\$SERVER_IP\\shared"
echo "   Logs share: \\\\$SERVER_IP\\wintestlab_logs"
echo ""
echo "Example Windows installer log path:"
echo "   \\\\$SERVER_IP\\shared\\wintestlab_logs\\installation\\install_YYYYMMDD_HHMMSS.log"
echo ""

# Clean up test file
if [ -f "$TEST_FILE" ]; then
    rm "$TEST_FILE"
    echo "Test file cleaned up."
fi

echo "=== Verification Complete ==="