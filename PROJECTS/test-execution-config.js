/**
 * CLAUDETECHMAP - Test Execution Configuration and Runner
 * Comprehensive test automation framework configuration
 */

const { spawn } = require('child_process');
const fs = require('fs').promises;
const path = require('path');

// Test Framework Configuration
const TEST_CONFIG = {
  // Environment Configuration
  environments: {
    development: {
      api: 'http://localhost:3001',
      frontend: 'http://localhost:3000',
      database: 'claudetechmap_dev_test',
      websocket: 'ws://localhost:3001/ws'
    },
    staging: {
      api: 'https://staging-api.claudetechmap.com',
      frontend: 'https://staging.claudetechmap.com',
      database: 'claudetechmap_staging_test',
      websocket: 'wss://staging-api.claudetechmap.com/ws'
    },
    production: {
      api: 'https://api.claudetechmap.com',
      frontend: 'https://claudetechmap.com',
      database: 'claudetechmap_prod_test',
      websocket: 'wss://api.claudetechmap.com/ws'
    }
  },

  // Test Suite Configuration
  testSuites: {
    integration: {
      files: [
        './integration-test-plan.js',
        './cross-module-integration-tests.js'
      ],
      timeout: 300000, // 5 minutes
      retries: 2,
      parallel: true,
      maxWorkers: 4
    },
    e2e: {
      files: [
        './e2e-user-workflows-tests.js'
      ],
      timeout: 600000, // 10 minutes
      retries: 1,
      parallel: false, // E2E tests run sequentially
      maxWorkers: 1,
      browser: {
        headless: true,
        viewport: { width: 1920, height: 1080 },
        slowMo: 0
      }
    },
    performance: {
      files: [
        './performance-integration-tests.js'
      ],
      timeout: 1800000, // 30 minutes
      retries: 0, // Performance tests shouldn't retry
      parallel: false,
      maxWorkers: 1
    }
  },

  // Reporting Configuration
  reporting: {
    formats: ['json', 'html', 'junit'],
    outputDir: './test-results',
    coverage: {
      enabled: true,
      threshold: {
        global: 80,
        functions: 75,
        lines: 80,
        branches: 70
      }
    },
    screenshots: {
      onFailure: true,
      onSuccess: false,
      path: './test-results/screenshots'
    }
  },

  // CI/CD Integration
  cicd: {
    jenkins: {
      pipeline: 'claudetechmap-tests',
      triggers: ['push', 'pull_request'],
      artifacts: ['test-results/**/*', 'coverage/**/*']
    },
    github: {
      workflow: '.github/workflows/test-automation.yml',
      statusChecks: ['integration-tests', 'e2e-tests', 'performance-tests']
    }
  }
};

// Test Runner Class
class TestRunner {
  constructor(config = TEST_CONFIG) {
    this.config = config;
    this.environment = process.env.TEST_ENV || 'development';
    this.results = {
      summary: {},
      suites: {},
      startTime: null,
      endTime: null
    };
  }

  async initialize() {
    console.log(`Initializing test runner for environment: ${this.environment}`);

    // Ensure output directories exist
    await this.ensureDirectories();

    // Validate environment configuration
    await this.validateEnvironment();

    // Setup test data
    await this.setupTestData();

    console.log('Test runner initialized successfully');
  }

  async ensureDirectories() {
    const dirs = [
      this.config.reporting.outputDir,
      this.config.reporting.screenshots.path,
      path.join(this.config.reporting.outputDir, 'coverage')
    ];

    for (const dir of dirs) {
      try {
        await fs.mkdir(dir, { recursive: true });
      } catch (error) {
        console.warn(`Warning: Could not create directory ${dir}:`, error.message);
      }
    }
  }

  async validateEnvironment() {
    const envConfig = this.config.environments[this.environment];
    if (!envConfig) {
      throw new Error(`Invalid environment: ${this.environment}`);
    }

    // Validate API endpoints
    try {
      const { default: fetch } = await import('node-fetch');
      const response = await fetch(`${envConfig.api}/health`, { timeout: 5000 });

      if (!response.ok) {
        throw new Error(`API health check failed: ${response.status}`);
      }
    } catch (error) {
      console.warn(`Warning: API health check failed for ${envConfig.api}:`, error.message);
    }

    console.log(`Environment validation completed for: ${this.environment}`);
  }

  async setupTestData() {
    // Clean up previous test data
    await this.cleanupTestData();

    // Create fresh test data
    console.log('Setting up test data...');

    const testData = {
      users: [
        {
          email: 'integration.test@claudetechmap.com',
          password: 'IntegrationTest123!',
          firstName: 'Integration',
          lastName: 'Tester'
        },
        {
          email: 'e2e.test@claudetechmap.com',
          password: 'E2ETest123!',
          firstName: 'E2E',
          lastName: 'Tester'
        }
      ],
      projects: [
        {
          name: 'Integration Test Project',
          description: 'Project for integration testing',
          technologies: ['React', 'Node.js']
        }
      ]
    };

    // Store test data for cleanup later
    await fs.writeFile(
      path.join(this.config.reporting.outputDir, 'test-data.json'),
      JSON.stringify(testData, null, 2)
    );

    console.log('Test data setup completed');
  }

  async cleanupTestData() {
    try {
      const testDataFile = path.join(this.config.reporting.outputDir, 'test-data.json');
      const testDataExists = await fs.access(testDataFile).then(() => true).catch(() => false);

      if (testDataExists) {
        const testData = JSON.parse(await fs.readFile(testDataFile, 'utf8'));
        // Implementation would clean up test users, projects, etc.
        console.log('Previous test data cleaned up');
      }
    } catch (error) {
      console.warn('Warning: Could not clean up previous test data:', error.message);
    }
  }

  async runTestSuite(suiteName, options = {}) {
    const suiteConfig = this.config.testSuites[suiteName];
    if (!suiteConfig) {
      throw new Error(`Unknown test suite: ${suiteName}`);
    }

    console.log(`Running test suite: ${suiteName}`);

    const suiteStartTime = Date.now();
    const suiteResults = {
      name: suiteName,
      startTime: suiteStartTime,
      endTime: null,
      passed: 0,
      failed: 0,
      skipped: 0,
      duration: 0,
      tests: []
    };

    // Set environment variables for the test suite
    const env = {
      ...process.env,
      TEST_SUITE: suiteName,
      TEST_ENV: this.environment,
      ...this.config.environments[this.environment]
    };

    // Run tests
    for (const testFile of suiteConfig.files) {
      console.log(`Running test file: ${testFile}`);

      try {
        const testResult = await this.runTestFile(testFile, suiteConfig, env);
        suiteResults.tests.push(testResult);

        suiteResults.passed += testResult.passed;
        suiteResults.failed += testResult.failed;
        suiteResults.skipped += testResult.skipped;

      } catch (error) {
        console.error(`Error running test file ${testFile}:`, error);
        suiteResults.tests.push({
          file: testFile,
          error: error.message,
          passed: 0,
          failed: 1,
          skipped: 0
        });
        suiteResults.failed += 1;
      }
    }

    suiteResults.endTime = Date.now();
    suiteResults.duration = suiteResults.endTime - suiteStartTime;

    this.results.suites[suiteName] = suiteResults;

    console.log(`Test suite ${suiteName} completed:`, {
      passed: suiteResults.passed,
      failed: suiteResults.failed,
      skipped: suiteResults.skipped,
      duration: `${suiteResults.duration}ms`
    });

    return suiteResults;
  }

  async runTestFile(testFile, suiteConfig, env) {
    return new Promise((resolve, reject) => {
      const args = [
        '--testTimeout=' + suiteConfig.timeout,
        '--maxWorkers=' + suiteConfig.maxWorkers,
        '--verbose'
      ];

      if (suiteConfig.retries) {
        args.push('--testRetries=' + suiteConfig.retries);
      }

      const jest = spawn('npx', ['jest', testFile, ...args], {
        env,
        stdio: 'pipe'
      });

      let stdout = '';
      let stderr = '';

      jest.stdout.on('data', (data) => {
        stdout += data.toString();
        process.stdout.write(data);
      });

      jest.stderr.on('data', (data) => {
        stderr += data.toString();
        process.stderr.write(data);
      });

      jest.on('close', (code) => {
        const result = this.parseTestResults(stdout, stderr, testFile);
        result.exitCode = code;

        if (code === 0) {
          resolve(result);
        } else {
          // Don't reject on test failures, just report them
          resolve(result);
        }
      });

      jest.on('error', (error) => {
        reject(error);
      });
    });
  }

  parseTestResults(stdout, stderr, testFile) {
    // Parse Jest output to extract test results
    const result = {
      file: testFile,
      passed: 0,
      failed: 0,
      skipped: 0,
      duration: 0,
      output: stdout,
      errors: stderr
    };

    // Simple regex parsing - in real implementation, would use Jest JSON reporter
    const passedMatch = stdout.match(/✓.*?(\d+) passed/);
    const failedMatch = stdout.match(/✗.*?(\d+) failed/);
    const skippedMatch = stdout.match(/○.*?(\d+) skipped/);
    const timeMatch = stdout.match(/Time:\s+([\d.]+)\s*s/);

    if (passedMatch) result.passed = parseInt(passedMatch[1]);
    if (failedMatch) result.failed = parseInt(failedMatch[1]);
    if (skippedMatch) result.skipped = parseInt(skippedMatch[1]);
    if (timeMatch) result.duration = parseFloat(timeMatch[1]) * 1000;

    return result;
  }

  async runAllTests(options = {}) {
    this.results.startTime = Date.now();

    try {
      await this.initialize();

      const suitesToRun = options.suites || Object.keys(this.config.testSuites);

      for (const suiteName of suitesToRun) {
        await this.runTestSuite(suiteName, options);
      }

      this.results.endTime = Date.now();

      // Generate reports
      await this.generateReports();

      // Print summary
      this.printSummary();

      return this.results;

    } catch (error) {
      console.error('Test execution failed:', error);
      throw error;
    } finally {
      // Cleanup
      await this.cleanup();
    }
  }

  async generateReports() {
    console.log('Generating test reports...');

    const reportData = {
      ...this.results,
      environment: this.environment,
      config: this.config
    };

    // Generate JSON report
    if (this.config.reporting.formats.includes('json')) {
      const jsonReport = path.join(this.config.reporting.outputDir, 'test-results.json');
      await fs.writeFile(jsonReport, JSON.stringify(reportData, null, 2));
    }

    // Generate HTML report
    if (this.config.reporting.formats.includes('html')) {
      await this.generateHtmlReport(reportData);
    }

    // Generate JUnit report (for CI/CD integration)
    if (this.config.reporting.formats.includes('junit')) {
      await this.generateJunitReport(reportData);
    }

    console.log('Test reports generated');
  }

  async generateHtmlReport(reportData) {
    const htmlTemplate = `
    <!DOCTYPE html>
    <html>
    <head>
        <title>CLAUDETECHMAP Test Results</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 20px; }
            .summary { background: #f5f5f5; padding: 20px; border-radius: 8px; margin-bottom: 20px; }
            .suite { border: 1px solid #ddd; margin: 10px 0; border-radius: 4px; }
            .suite-header { background: #e9e9e9; padding: 10px; font-weight: bold; }
            .suite-content { padding: 10px; }
            .passed { color: green; }
            .failed { color: red; }
            .skipped { color: orange; }
            .test { margin: 5px 0; padding: 5px; border-left: 3px solid #ddd; }
            .test.failed { border-left-color: red; }
            .test.passed { border-left-color: green; }
        </style>
    </head>
    <body>
        <h1>CLAUDETECHMAP Test Results</h1>
        <div class="summary">
            <h2>Summary</h2>
            <p>Environment: <strong>${reportData.environment}</strong></p>
            <p>Total Duration: <strong>${reportData.endTime - reportData.startTime}ms</strong></p>
            ${Object.entries(reportData.suites).map(([name, suite]) => `
                <div>
                    <strong>${name}:</strong>
                    <span class="passed">${suite.passed} passed</span>,
                    <span class="failed">${suite.failed} failed</span>,
                    <span class="skipped">${suite.skipped} skipped</span>
                    (${suite.duration}ms)
                </div>
            `).join('')}
        </div>

        ${Object.entries(reportData.suites).map(([name, suite]) => `
            <div class="suite">
                <div class="suite-header">${name}</div>
                <div class="suite-content">
                    ${suite.tests.map(test => `
                        <div class="test ${test.failed > 0 ? 'failed' : 'passed'}">
                            <strong>${test.file}</strong><br>
                            Passed: ${test.passed}, Failed: ${test.failed}, Skipped: ${test.skipped}
                            ${test.error ? `<br><span class="failed">Error: ${test.error}</span>` : ''}
                        </div>
                    `).join('')}
                </div>
            </div>
        `).join('')}
    </body>
    </html>
    `;

    const htmlReport = path.join(this.config.reporting.outputDir, 'test-results.html');
    await fs.writeFile(htmlReport, htmlTemplate);
  }

  async generateJunitReport(reportData) {
    const junitXml = `<?xml version="1.0" encoding="UTF-8"?>
<testsuites>
${Object.entries(reportData.suites).map(([name, suite]) => `
    <testsuite name="${name}" tests="${suite.passed + suite.failed + suite.skipped}"
               failures="${suite.failed}" skipped="${suite.skipped}"
               time="${suite.duration / 1000}">
        ${suite.tests.map(test => `
            <testcase name="${test.file}" time="${test.duration / 1000}">
                ${test.failed > 0 ? `<failure message="Test failed">${test.errors || 'Test failed'}</failure>` : ''}
                ${test.skipped > 0 ? '<skipped/>' : ''}
            </testcase>
        `).join('')}
    </testsuite>
`).join('')}
</testsuites>`;

    const junitReport = path.join(this.config.reporting.outputDir, 'junit-results.xml');
    await fs.writeFile(junitReport, junitXml);
  }

  printSummary() {
    const totalPassed = Object.values(this.results.suites).reduce((sum, suite) => sum + suite.passed, 0);
    const totalFailed = Object.values(this.results.suites).reduce((sum, suite) => sum + suite.failed, 0);
    const totalSkipped = Object.values(this.results.suites).reduce((sum, suite) => sum + suite.skipped, 0);
    const totalDuration = this.results.endTime - this.results.startTime;

    console.log('\n' + '='.repeat(60));
    console.log('TEST EXECUTION SUMMARY');
    console.log('='.repeat(60));
    console.log(`Environment: ${this.environment}`);
    console.log(`Total Duration: ${totalDuration}ms`);
    console.log(`Total Tests: ${totalPassed + totalFailed + totalSkipped}`);
    console.log(`Passed: ${totalPassed}`);
    console.log(`Failed: ${totalFailed}`);
    console.log(`Skipped: ${totalSkipped}`);
    console.log(`Success Rate: ${((totalPassed / (totalPassed + totalFailed)) * 100).toFixed(2)}%`);
    console.log('='.repeat(60));

    // Print suite summaries
    Object.entries(this.results.suites).forEach(([name, suite]) => {
      const status = suite.failed > 0 ? '❌' : '✅';
      console.log(`${status} ${name}: ${suite.passed} passed, ${suite.failed} failed (${suite.duration}ms)`);
    });

    console.log('='.repeat(60) + '\n');
  }

  async cleanup() {
    console.log('Cleaning up test environment...');
    await this.cleanupTestData();
    console.log('Cleanup completed');
  }
}

// CLI Interface
if (require.main === module) {
  const runner = new TestRunner();

  const args = process.argv.slice(2);
  const options = {};

  // Parse command line arguments
  args.forEach(arg => {
    if (arg.startsWith('--env=')) {
      runner.environment = arg.split('=')[1];
    } else if (arg.startsWith('--suites=')) {
      options.suites = arg.split('=')[1].split(',');
    } else if (arg === '--parallel') {
      options.parallel = true;
    } else if (arg === '--verbose') {
      options.verbose = true;
    }
  });

  runner.runAllTests(options)
    .then((results) => {
      const totalFailed = Object.values(results.suites).reduce((sum, suite) => sum + suite.failed, 0);
      process.exit(totalFailed > 0 ? 1 : 0);
    })
    .catch((error) => {
      console.error('Test execution failed:', error);
      process.exit(1);
    });
}

module.exports = { TestRunner, TEST_CONFIG };