/**
 * Global teardown for D3.js integration tests
 * Runs once after all test suites complete
 */

export default async function globalTeardown() {
  console.log('🧹 Cleaning up D3.js integration test environment...');

  // Generate performance report if baseline was measured
  const baseline = (global as any).__D3_TEST_BASELINE__;
  if (baseline) {
    await generatePerformanceReport(baseline);
  }

  // Memory cleanup
  if (typeof global.gc === 'function') {
    console.log('♻️  Running garbage collection...');
    global.gc();
  }

  // Clean up any global state
  delete (global as any).__D3_TEST_BASELINE__;

  // Clear environment variables
  delete process.env.JEST_ENVIRONMENT;

  console.log('✅ D3.js integration test cleanup complete');

  return Promise.resolve();
}

/**
 * Generate a performance report based on baseline measurements
 */
async function generatePerformanceReport(baseline: any) {
  const fs = require('fs').promises;
  const path = require('path');

  try {
    const reportDir = path.join(process.cwd(), 'test-reports', 'd3-integration');
    await fs.mkdir(reportDir, { recursive: true });

    const reportPath = path.join(reportDir, 'performance-baseline.json');

    const report = {
      timestamp: new Date().toISOString(),
      baseline: {
        renderTime: baseline.renderTime,
        elementCount: baseline.elementCount,
        elementsPerMs: baseline.elementCount / baseline.renderTime
      },
      system: {
        nodeVersion: process.version,
        platform: process.platform,
        architecture: process.arch,
        cpuCount: require('os').cpus().length,
        totalMemory: require('os').totalmem(),
        freeMemory: require('os').freemem()
      },
      testEnvironment: {
        nodeEnv: process.env.NODE_ENV,
        jestWorkers: process.env.JEST_WORKERS,
        maxOldSpaceSize: process.env.NODE_OPTIONS?.includes('--max-old-space-size')
          ? process.env.NODE_OPTIONS.match(/--max-old-space-size=(\d+)/)?.[1]
          : 'default'
      }
    };

    await fs.writeFile(reportPath, JSON.stringify(report, null, 2));
    console.log(`📈 Performance baseline report saved to: ${reportPath}`);

    // Log key metrics
    console.log(`   Baseline render performance: ${baseline.renderTime.toFixed(2)}ms for ${baseline.elementCount} elements`);
    console.log(`   Throughput: ${(baseline.elementCount / baseline.renderTime).toFixed(0)} elements/ms`);

  } catch (error) {
    console.warn('⚠️  Could not generate performance report:', error.message);
  }
}

/**
 * Clean up any persistent test files or temporary data
 */
async function cleanupTestArtifacts() {
  const fs = require('fs').promises;
  const path = require('path');

  const cleanupPaths = [
    path.join(process.cwd(), 'tmp', 'd3-test-*'),
    path.join(process.cwd(), '.test-cache')
  ];

  for (const cleanupPath of cleanupPaths) {
    try {
      const stat = await fs.stat(cleanupPath);
      if (stat.isDirectory()) {
        await fs.rmdir(cleanupPath, { recursive: true });
        console.log(`🗑️  Cleaned up directory: ${cleanupPath}`);
      } else {
        await fs.unlink(cleanupPath);
        console.log(`🗑️  Cleaned up file: ${cleanupPath}`);
      }
    } catch (error) {
      // Ignore errors for files that don't exist
    }
  }
}

/**
 * Log test execution summary
 */
function logTestSummary() {
  const testResults = (global as any).__JEST_TEST_RESULTS__;

  if (testResults) {
    console.log('📊 Test Execution Summary:');
    console.log(`   Total Tests: ${testResults.numTotalTests}`);
    console.log(`   Passed: ${testResults.numPassedTests}`);
    console.log(`   Failed: ${testResults.numFailedTests}`);
    console.log(`   Duration: ${testResults.testExecTime}ms`);

    if (testResults.memoryUsage) {
      console.log(`   Peak Memory: ${Math.round(testResults.memoryUsage.peak / 1024 / 1024)}MB`);
    }
  }
}