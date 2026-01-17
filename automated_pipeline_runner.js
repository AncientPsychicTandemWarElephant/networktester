const http = require('http');
const { exec } = require('child_process');
const fs = require('fs');
const path = require('path');

// Configuration
const API_URL = 'http://localhost:8000/api/test-pipeline';
const TEST_DIR = '/home/nicktrevean/roadmap-app/planner-interface/tests';
const LOG_FILE = '/home/nicktrevean/automated_test_execution.log';
const EXECUTION_INTERVAL = 30000; // 30 seconds between checks
const TEST_TIMEOUT = 180000; // 3 minutes per test

// Test execution tracking
let executionHistory = new Set();
let currentTest = null;

// Logging function
function log(message) {
    const timestamp = new Date().toISOString();
    const logMessage = `[${timestamp}] ${message}\n`;
    console.log(logMessage.trim());
    fs.appendFileSync(LOG_FILE, logMessage);
}

// Get tests from pipeline
async function getTestsFromPipeline() {
    return new Promise((resolve, reject) => {
        http.get(API_URL, (res) => {
            let data = '';
            res.on('data', chunk => data += chunk);
            res.on('end', () => {
                try {
                    const tests = JSON.parse(data);
                    resolve(Array.isArray(tests) ? tests : tests.tests || []);
                } catch (e) {
                    log(`Error parsing pipeline data: ${e.message}`);
                    resolve([]);
                }
            });
        }).on('error', reject);
    });
}

// Find test file
function findTestFile(testName) {
    const possibleFiles = [
        testName.toLowerCase().replace(/[^a-z0-9]/g, '_') + '.js',
        testName.toLowerCase().replace(/\s+/g, '_') + '.js',
        testName.toLowerCase().replace(/\s+/g, '-') + '.js',
        'test_' + testName.match(/\d+/)?.[0] + '_*.js'
    ];
    
    for (const pattern of possibleFiles) {
        try {
            const files = fs.readdirSync(TEST_DIR);
            const match = files.find(f => 
                f.toLowerCase().includes(pattern.replace('*', '')) ||
                f.toLowerCase().includes(testName.toLowerCase().slice(0, 20).replace(/[^a-z0-9]/g, '_'))
            );
            if (match) return path.join(TEST_DIR, match);
        } catch (e) {}
    }
    return null;
}

// Execute a test
async function executeTest(test) {
    const testFile = findTestFile(test.test_name);
    if (!testFile) {
        log(`Test file not found for: ${test.test_name}`);
        return { success: false, error: 'File not found' };
    }
    
    log(`Executing test: ${test.test_name} (${testFile})`);
    
    return new Promise((resolve) => {
        const startTime = Date.now();
        const child = exec(`node "${testFile}"`, {
            timeout: TEST_TIMEOUT,
            cwd: TEST_DIR
        }, (error, stdout, stderr) => {
            const duration = Date.now() - startTime;
            
            if (error) {
                if (error.killed) {
                    log(`Test timed out after ${duration}ms: ${test.test_name}`);
                    resolve({ success: false, error: 'Timeout', duration });
                } else {
                    log(`Test failed with error: ${test.test_name} - ${error.message}`);
                    resolve({ success: false, error: error.message, duration });
                }
            } else {
                // Parse output for pass/fail
                const output = stdout + stderr;
                const passed = output.includes('PASS') || output.includes('✓') || output.includes('Success');
                const failed = output.includes('FAIL') || output.includes('✗') || output.includes('Failed');
                
                if (failed && !passed) {
                    log(`Test failed: ${test.test_name}`);
                    resolve({ success: false, output, duration });
                } else {
                    log(`Test completed: ${test.test_name}`);
                    resolve({ success: true, output, duration });
                }
            }
        });
        
        // Log output in real-time
        child.stdout?.on('data', data => process.stdout.write(data));
        child.stderr?.on('data', data => process.stderr.write(data));
    });
}

// Update test status
async function updateTestStatus(testId, status, result) {
    // Log status update (API endpoint may not exist)
    log(`Status update: ${testId} -> ${status}`);
    
    // Save result to file
    const resultsFile = '/home/nicktrevean/automated_test_results.json';
    let results = {};
    try {
        results = JSON.parse(fs.readFileSync(resultsFile, 'utf8'));
    } catch (e) {}
    
    results[testId] = {
        status,
        timestamp: new Date().toISOString(),
        ...result
    };
    
    fs.writeFileSync(resultsFile, JSON.stringify(results, null, 2));
}

// Main execution loop
async function runTestLoop() {
    log('Starting automated test runner...');
    
    while (true) {
        try {
            const tests = await getTestsFromPipeline();
            log(`Found ${tests.length} tests in pipeline`);
            
            // Find next test to execute
            const executableTest = tests.find(test => {
                const status = test.status?.toLowerCase();
                const testId = test.test_id || test.test_name;
                
                // Skip if already executed in this session
                if (executionHistory.has(testId)) return false;
                
                // Execute if pending, queued, or planned
                return ['pending', 'queued', 'planned', 'running'].includes(status);
            });
            
            if (executableTest) {
                currentTest = executableTest;
                const testId = executableTest.test_id || executableTest.test_name;
                executionHistory.add(testId);
                
                log(`\\n${'='.repeat(60)}`);
                log(`Executing: ${executableTest.test_name}`);
                log(`Status: ${executableTest.status}`);
                log(`${'='.repeat(60)}`);
                
                const result = await executeTest(executableTest);
                await updateTestStatus(testId, result.success ? 'completed' : 'failed', result);
                
                log(`Test ${result.success ? 'passed' : 'failed'} in ${result.duration}ms`);
                currentTest = null;
                
                // Short delay before next test
                await new Promise(resolve => setTimeout(resolve, 5000));
            } else {
                log('No executable tests found in pipeline. Waiting...');
                await new Promise(resolve => setTimeout(resolve, EXECUTION_INTERVAL));
            }
            
        } catch (error) {
            log(`Error in test loop: ${error.message}`);
            await new Promise(resolve => setTimeout(resolve, EXECUTION_INTERVAL));
        }
    }
}

// Status report generator
function generateStatusReport() {
    const resultsFile = '/home/nicktrevean/automated_test_results.json';
    let results = {};
    try {
        results = JSON.parse(fs.readFileSync(resultsFile, 'utf8'));
    } catch (e) {}
    
    const report = {
        timestamp: new Date().toISOString(),
        totalExecuted: Object.keys(results).length,
        passed: Object.values(results).filter(r => r.status === 'completed').length,
        failed: Object.values(results).filter(r => r.status === 'failed').length,
        executionHistory: Array.from(executionHistory),
        currentTest: currentTest?.test_name || 'None',
        results
    };
    
    fs.writeFileSync('/home/nicktrevean/automated_test_report.json', JSON.stringify(report, null, 2));
    return report;
}

// Graceful shutdown
process.on('SIGINT', () => {
    log('\\nShutting down automated test runner...');
    const report = generateStatusReport();
    log(`Final report: ${report.totalExecuted} tests executed (${report.passed} passed, ${report.failed} failed)`);
    process.exit(0);
});

// Start the automated runner
log('Automated Pipeline Test Runner v1.0');
log('Press Ctrl+C to stop');
log('Results saved to: /home/nicktrevean/automated_test_results.json');
log('');

// Generate status report every 5 minutes
setInterval(generateStatusReport, 300000);

// Start the test loop
runTestLoop().catch(error => {
    log(`Fatal error: ${error.message}`);
    process.exit(1);
});