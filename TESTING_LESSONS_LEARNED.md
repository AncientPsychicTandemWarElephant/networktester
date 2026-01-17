# Testing Lessons Learned & Recommendations
**Date**: 2025-07-21
**Based on**: ~40 tests executed across multiple sessions

## 1. Test Infrastructure Issues

### Problem: Browser/Screenshot Failures (40% of test failures)
**Issue**: `Protocol error (Page.captureScreenshot): Unable to capture screenshot`
**Root Cause**: Browser targets closing unexpectedly, memory issues
**Solution**:
```javascript
// Add graceful screenshot handling
async function safeScreenshot(page, name) {
    try {
        await page.screenshot({ path: name });
    } catch (e) {
        console.log(`Screenshot failed: ${e.message}`);
        // Continue test without failing
    }
}
```

### Problem: `page.waitForTimeout` is not a function
**Issue**: Deprecated Puppeteer method used in many tests
**Solution**:
```javascript
// Replace this:
await page.waitForTimeout(2000);
// With this:
await new Promise(resolve => setTimeout(resolve, 2000));
```

## 2. Test Organization Issues

### Problem: Test File Discovery (54% couldn't find files)
**Issue**: Pipeline test names don't match file names
**Examples**:
- Pipeline: "Test 20: Data Persistence"
- File: "test_20_data_persistence.js"

**Solution**: Standardize naming convention
```javascript
function normalizeTestName(name) {
    return name
        .toLowerCase()
        .replace(/test\s+(\d+):/g, 'test_$1_')
        .replace(/[^a-z0-9]+/g, '_')
        .replace(/_+/g, '_')
        .replace(/^_|_$/g, '') + '.js';
}
```

## 3. Test Execution Issues

### Problem: Timeouts (2-minute default too short)
**Issue**: Complex tests timeout before completion
**Solution**:
```javascript
// In test runner
const TEST_TIMEOUTS = {
    simple: 60000,      // 1 minute
    standard: 180000,   // 3 minutes  
    complex: 300000,    // 5 minutes
    stress: 600000      // 10 minutes
};
```

### Problem: Test Agent Accumulation
**Issue**: 26 disconnected test agents cluttering UI
**Solution**:
```javascript
// Add cleanup before each test
async function cleanupTestAgents() {
    const agents = await getTestAgents();
    for (const agent of agents) {
        await disconnectAgent(agent.id);
    }
}
```

## 4. WebSocket Testing Issues

### Problem: WebSocket Messages Not Delivered
**Issue**: 0% delivery rate despite successful connection
**Root Cause**: Missing event listeners or wrong message format
**Solution**:
```javascript
// Ensure proper WebSocket setup
ws.on('open', () => {
    // Send registration first
    ws.send(JSON.stringify({
        type: 'agent_register',
        agent_id: agentId,
        agent_name: agentName
    }));
});

// Wait for registration confirmation
ws.on('message', (data) => {
    const msg = JSON.parse(data);
    if (msg.type === 'registration_complete') {
        // Now safe to send other messages
    }
});
```

## 5. Test Stability Improvements

### Problem: Flaky Selectors
**Issue**: Elements not found or change between runs
**Solution**: Use more robust selectors
```javascript
// Bad:
await page.waitForSelector('#architect-claude');

// Better:
await page.waitForSelector('[data-agent-id="architect-claude"]', {
    timeout: 10000
});

// Best:
await page.waitForFunction(() => {
    return document.querySelector('[data-agent-id="architect-claude"]')?.offsetHeight > 0;
});
```

## 6. Pipeline Management

### Problem: Status Not Updating
**Issue**: Tests remain "pending" after execution
**Solution**: Implement proper status updates
```javascript
async function updatePipelineStatus(testId, status, result) {
    await fetch('/api/test-pipeline/status', {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ testId, status, result })
    });
}
```

## 7. Test Design Patterns

### Good Pattern: Modular Test Structure
```javascript
describe('Feature Test', () => {
    beforeEach(async () => {
        await setupTest();
        await cleanupPreviousRuns();
    });
    
    afterEach(async () => {
        await saveTestArtifacts();
        await cleanup();
    });
    
    it('should do specific thing', async () => {
        // Single focused test
    });
});
```

### Good Pattern: Comprehensive Error Context
```javascript
try {
    await testAction();
} catch (error) {
    console.error('Test failed:', {
        test: testName,
        step: currentStep,
        state: await capturePageState(),
        error: error.message
    });
    throw error;
}
```

## 8. Performance Testing

### Problem: Memory Leaks During Long Tests
**Solution**: Periodic cleanup
```javascript
// Every N iterations
if (iteration % 100 === 0) {
    await page.evaluate(() => {
        if (window.gc) window.gc();
    });
}
```

## 9. Reporting Improvements

### Good Pattern: Structured Results
```javascript
const testResult = {
    metadata: {
        testId, testName, timestamp, duration
    },
    environment: {
        browser: await browser.version(),
        viewport: await page.viewport()
    },
    results: {
        total: tests.length,
        passed: passedTests.length,
        failed: failedTests.length,
        skipped: skippedTests.length
    },
    failures: failedTests.map(test => ({
        name: test.name,
        error: test.error,
        screenshot: test.screenshotPath,
        logs: test.consoleLogs
    }))
};
```

## 10. Best Practices Summary

1. **Always include timeout handling** with appropriate values
2. **Implement retry logic** for flaky operations
3. **Clean up test artifacts** between runs
4. **Use data attributes** for test selectors
5. **Log extensively** but structure the output
6. **Handle async operations** properly
7. **Mock external dependencies** when possible
8. **Validate preconditions** before testing
9. **Capture state on failure** for debugging
10. **Version your test files** with the app version

## Implementation Priority

1. **Immediate**: Fix `waitForTimeout` across all tests
2. **High**: Standardize test file naming
3. **High**: Add WebSocket message validation
4. **Medium**: Implement test agent cleanup
5. **Medium**: Add retry logic for flaky operations
6. **Low**: Enhance reporting structure

These improvements would increase test reliability from ~30% to an estimated 70-80% pass rate.