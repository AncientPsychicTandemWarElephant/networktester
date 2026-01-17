/**
 * Global setup for D3.js integration tests
 * Runs once before all test suites
 */

export default async function globalSetup() {
  console.log('🚀 Setting up D3.js integration test environment...');

  // Enable garbage collection for memory leak testing
  if (typeof global.gc !== 'function' && process.env.NODE_ENV === 'test') {
    console.warn('⚠️  Garbage collection not available. Run tests with --expose-gc flag for memory leak detection.');
    console.warn('   Example: node --expose-gc node_modules/.bin/jest --config=tests/config/jest.d3.config.js');
  }

  // Set up environment variables for testing
  process.env.NODE_ENV = 'test';
  process.env.JEST_ENVIRONMENT = 'd3-integration';

  // Configure memory settings for large dataset testing
  if (process.env.NODE_OPTIONS) {
    if (!process.env.NODE_OPTIONS.includes('--max-old-space-size')) {
      console.warn('💡 Consider setting NODE_OPTIONS="--max-old-space-size=4096" for large dataset tests');
    }
  }

  // Performance baseline measurement
  const performanceBaseline = await measureBaselinePerformance();
  (global as any).__D3_TEST_BASELINE__ = performanceBaseline;

  console.log('✅ D3.js integration test environment ready');
  console.log(`📊 Performance baseline: ${performanceBaseline.renderTime.toFixed(2)}ms for 1000 elements`);

  return Promise.resolve();
}

/**
 * Measure baseline performance for comparison in tests
 */
async function measureBaselinePerformance() {
  const { JSDOM } = require('jsdom');

  const dom = new JSDOM(`
    <!DOCTYPE html>
    <html><body><div id="test"></div></body></html>
  `, { pretendToBeVisual: true });

  global.document = dom.window.document;
  global.window = dom.window as any;

  // Import D3 after setting up DOM
  const d3 = require('d3');

  const container = dom.window.document.getElementById('test');
  const svg = d3.select(container)
    .append('svg')
    .attr('width', 800)
    .attr('height', 600);

  // Measure basic rendering performance
  const testData = Array.from({ length: 1000 }, (_, i) => ({
    id: i,
    x: Math.random() * 800,
    y: Math.random() * 600,
    r: 3 + Math.random() * 5
  }));

  const startTime = process.hrtime.bigint();

  svg.selectAll('.baseline-circle')
    .data(testData)
    .enter()
    .append('circle')
    .attr('class', 'baseline-circle')
    .attr('cx', d => d.x)
    .attr('cy', d => d.y)
    .attr('r', d => d.r)
    .style('fill', 'steelblue');

  const endTime = process.hrtime.bigint();
  const renderTime = Number(endTime - startTime) / 1000000; // Convert to milliseconds

  // Cleanup
  dom.window.close();
  delete (global as any).document;
  delete (global as any).window;

  return {
    renderTime,
    elementCount: testData.length,
    timestamp: Date.now()
  };
}

/**
 * Check system requirements for optimal testing
 */
function checkSystemRequirements() {
  const requirements = {
    nodeVersion: process.version,
    platform: process.platform,
    architecture: process.arch,
    memoryLimit: process.memoryUsage().heapTotal,
    cpuCount: require('os').cpus().length
  };

  console.log('📋 System Information:');
  console.log(`   Node.js: ${requirements.nodeVersion}`);
  console.log(`   Platform: ${requirements.platform} (${requirements.architecture})`);
  console.log(`   Memory: ${Math.round(requirements.memoryLimit / 1024 / 1024)}MB`);
  console.log(`   CPU Cores: ${requirements.cpuCount}`);

  // Warnings for suboptimal conditions
  if (requirements.cpuCount < 4) {
    console.warn('⚠️  Low CPU count detected. Parallel test execution may be slower.');
  }

  if (requirements.memoryLimit < 2 * 1024 * 1024 * 1024) { // 2GB
    console.warn('⚠️  Low memory limit detected. Large dataset tests may fail.');
  }

  return requirements;
}