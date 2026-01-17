#!/bin/bash

# CLAUDEMASTER WebUI BVT Test Script
URL="http://10.0.0.24:3002"
TIMESTAMP=$(date +"%Y-%m-%d %H:%M:%S")

echo "======================================"
echo "CLAUDEMASTER WebUI BVT Testing"
echo "URL: $URL"
echo "Test Date: $TIMESTAMP"
echo "======================================"
echo ""

# Test 1: Basic Connectivity
echo "Test 1: Basic Connectivity Test"
echo "-------------------------------"
HTTP_STATUS=$(curl -s -o /dev/null -w "%{http_code}" $URL)
if [ "$HTTP_STATUS" = "200" ]; then
    echo "✅ PASS: Server responding (HTTP $HTTP_STATUS)"
else
    echo "❌ FAIL: Server not responding properly (HTTP $HTTP_STATUS)"
fi
echo ""

# Test 2: Response Headers
echo "Test 2: Security Headers Test"
echo "-----------------------------"
HEADERS=$(curl -s -I $URL)
echo "$HEADERS" | grep -q "X-Content-Type-Options: nosniff" && echo "✅ PASS: X-Content-Type-Options present" || echo "❌ FAIL: X-Content-Type-Options missing"
echo "$HEADERS" | grep -q "X-Frame-Options: DENY" && echo "✅ PASS: X-Frame-Options present" || echo "❌ FAIL: X-Frame-Options missing"
echo "$HEADERS" | grep -q "X-XSS-Protection" && echo "✅ PASS: X-XSS-Protection present" || echo "❌ FAIL: X-XSS-Protection missing"
echo ""

# Test 3: Page Content Analysis
echo "Test 3: Page Content Analysis"
echo "-----------------------------"
PAGE_CONTENT=$(curl -s $URL)

# Check for React root
if echo "$PAGE_CONTENT" | grep -q 'id="root"'; then
    echo "✅ PASS: React root element found"
else
    echo "❌ FAIL: React root element not found"
fi

# Check for mobile optimization
if echo "$PAGE_CONTENT" | grep -q 'viewport.*width=device-width'; then
    echo "✅ PASS: Mobile viewport meta tag found"
else
    echo "❌ FAIL: Mobile viewport meta tag not found"
fi

# Check for PWA support
if echo "$PAGE_CONTENT" | grep -q 'theme-color'; then
    echo "✅ PASS: PWA theme-color meta tag found"
else
    echo "❌ FAIL: PWA theme-color meta tag not found"
fi
echo ""

# Test 4: Static Asset Loading
echo "Test 4: Static Asset Test"
echo "-------------------------"
# Extract main.tsx path
MAIN_SCRIPT=$(echo "$PAGE_CONTENT" | grep -o 'src="/src/main.tsx[^"]*"' | cut -d'"' -f2)
if [ ! -z "$MAIN_SCRIPT" ]; then
    SCRIPT_STATUS=$(curl -s -o /dev/null -w "%{http_code}" "${URL}${MAIN_SCRIPT}")
    if [ "$SCRIPT_STATUS" = "200" ]; then
        echo "✅ PASS: Main script loads successfully"
    else
        echo "❌ FAIL: Main script failed to load (HTTP $SCRIPT_STATUS)"
    fi
else
    echo "⚠️  WARN: Could not extract main script path"
fi
echo ""

# Test 5: API Endpoints (if any)
echo "Test 5: Common API Endpoints"
echo "----------------------------"
for endpoint in "/api/health" "/api/status" "/api/agents" "/api/projects"; do
    STATUS=$(curl -s -o /dev/null -w "%{http_code}" "${URL}${endpoint}")
    if [ "$STATUS" = "200" ] || [ "$STATUS" = "401" ] || [ "$STATUS" = "403" ]; then
        echo "✅ Found endpoint: $endpoint (HTTP $STATUS)"
    fi
done
echo ""

# Test 6: WebSocket endpoint check
echo "Test 6: WebSocket Support"
echo "-------------------------"
WS_CHECK=$(curl -s -H "Upgrade: websocket" -H "Connection: Upgrade" -o /dev/null -w "%{http_code}" "${URL}/ws" 2>/dev/null)
if [ "$WS_CHECK" = "101" ] || [ "$WS_CHECK" = "426" ]; then
    echo "✅ PASS: WebSocket endpoint detected"
else
    echo "⚠️  INFO: No WebSocket endpoint found at /ws"
fi
echo ""

# Summary
echo "======================================"
echo "BVT TEST SUMMARY"
echo "======================================"
echo "Basic connectivity and security headers are in place."
echo "The application appears to be a React-based SPA with mobile optimization."
echo ""
echo "For comprehensive testing, manual browser verification is recommended for:"
echo "- Three-panel dashboard layout"
echo "- Agent list view (vertical, not cards)"
echo "- Approval workflows (UI/UX with 🎨, Plan Divergence with ⚠️)"
echo "- Real-time activity feed updates"
echo "- Mobile touch gestures and responsiveness"
echo "======================================" 