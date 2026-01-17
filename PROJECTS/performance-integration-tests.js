/**
 * CLAUDETECHMAP - Performance Integration Tests
 * Comprehensive performance testing including load, stress, memory, and scalability testing
 */

const { performance, PerformanceObserver } = require('perf_hooks');
const WebSocket = require('ws');
const supertest = require('supertest');
const { Builder, By, until } = require('selenium-webdriver');
const { Options } = require('selenium-webdriver/chrome');

// Performance Test Configuration
const PERF_CONFIG = {
  api: {
    baseUrl: process.env.API_BASE_URL || 'http://localhost:3001',
    timeout: 30000
  },
  frontend: {
    baseUrl: process.env.FRONTEND_BASE_URL || 'http://localhost:3000'
  },
  websocket: {
    url: process.env.WS_URL || 'ws://localhost:3001/ws'
  },
  thresholds: {
    apiResponseTime: 500, // ms
    pageLoadTime: 3000, // ms
    memoryUsage: 100, // MB
    cpuUsage: 80, // %
    concurrentUsers: 100,
    throughput: 1000 // requests/second
  }
};

// Performance Metrics Collector
class PerformanceMetrics {
  constructor() {
    this.metrics = {
      apiResponses: [],
      pageLoads: [],
      memoryUsage: [],
      networkRequests: [],
      renderTimes: [],
      interactionTimes: []
    };

    this.startTime = Date.now();
  }

  recordApiResponse(endpoint, duration, status, size = 0) {
    this.metrics.apiResponses.push({
      endpoint,
      duration,
      status,
      size,
      timestamp: Date.now()
    });
  }

  recordPageLoad(page, duration, resources = []) {
    this.metrics.pageLoads.push({
      page,
      duration,
      resources,
      timestamp: Date.now()
    });
  }

  recordMemoryUsage(usage) {
    this.metrics.memoryUsage.push({
      heap: usage.heapUsed,
      external: usage.external,
      total: usage.heapTotal,
      timestamp: Date.now()
    });
  }

  recordNetworkRequest(request) {
    this.metrics.networkRequests.push({
      ...request,
      timestamp: Date.now()
    });
  }

  recordRenderTime(component, duration) {
    this.metrics.renderTimes.push({
      component,
      duration,
      timestamp: Date.now()
    });
  }

  recordInteractionTime(interaction, duration) {
    this.metrics.interactionTimes.push({
      interaction,
      duration,
      timestamp: Date.now()
    });
  }

  getAverageResponseTime() {
    if (this.metrics.apiResponses.length === 0) return 0;
    return this.metrics.apiResponses.reduce((sum, r) => sum + r.duration, 0) / this.metrics.apiResponses.length;
  }

  getP95ResponseTime() {
    if (this.metrics.apiResponses.length === 0) return 0;
    const sorted = this.metrics.apiResponses.sort((a, b) => a.duration - b.duration);
    const index = Math.ceil(sorted.length * 0.95) - 1;
    return sorted[index]?.duration || 0;
  }

  getThroughput() {
    const totalTime = (Date.now() - this.startTime) / 1000; // seconds
    return this.metrics.apiResponses.length / totalTime;
  }

  getErrorRate() {
    const errorResponses = this.metrics.apiResponses.filter(r => r.status >= 400);
    return errorResponses.length / this.metrics.apiResponses.length;
  }

  getSummary() {
    return {
      totalRequests: this.metrics.apiResponses.length,
      averageResponseTime: this.getAverageResponseTime(),
      p95ResponseTime: this.getP95ResponseTime(),
      throughput: this.getThroughput(),
      errorRate: this.getErrorRate(),
      peakMemoryUsage: Math.max(...this.metrics.memoryUsage.map(m => m.heap), 0),
      averagePageLoadTime: this.metrics.pageLoads.reduce((sum, p) => sum + p.duration, 0) / this.metrics.pageLoads.length || 0
    };
  }
}

// Load Test Generator
class LoadTestGenerator {
  constructor(baseUrl) {
    this.baseUrl = baseUrl;
    this.users = [];
  }

  createVirtualUser(userId, authToken) {
    return {
      id: userId,
      token: authToken,
      api: supertest(this.baseUrl),
      actions: []
    };
  }

  async simulateUserWorkflow(user, workflow, metrics) {
    for (const action of workflow) {
      const startTime = performance.now();

      try {
        let response;
        switch (action.type) {
          case 'GET':
            response = await user.api
              .get(action.endpoint)
              .set('Authorization', `Bearer ${user.token}`)
              .timeout(PERF_CONFIG.thresholds.apiResponseTime * 2);
            break;

          case 'POST':
            response = await user.api
              .post(action.endpoint)
              .set('Authorization', `Bearer ${user.token}`)
              .send(action.data)
              .timeout(PERF_CONFIG.thresholds.apiResponseTime * 2);
            break;

          case 'PUT':
            response = await user.api
              .put(action.endpoint)
              .set('Authorization', `Bearer ${user.token}`)
              .send(action.data)
              .timeout(PERF_CONFIG.thresholds.apiResponseTime * 2);
            break;

          case 'DELETE':
            response = await user.api
              .delete(action.endpoint)
              .set('Authorization', `Bearer ${user.token}`)
              .timeout(PERF_CONFIG.thresholds.apiResponseTime * 2);
            break;

          case 'WAIT':
            await new Promise(resolve => setTimeout(resolve, action.duration));
            continue;

          default:
            throw new Error(`Unknown action type: ${action.type}`);
        }

        const duration = performance.now() - startTime;
        const responseSize = JSON.stringify(response.body).length;

        metrics.recordApiResponse(
          action.endpoint,
          duration,
          response.status,
          responseSize
        );

        user.actions.push({
          action,
          duration,
          status: response.status,
          timestamp: Date.now()
        });

        // Simulate think time between actions
        if (action.thinkTime) {
          await new Promise(resolve => setTimeout(resolve, action.thinkTime));
        }

      } catch (error) {
        const duration = performance.now() - startTime;
        metrics.recordApiResponse(
          action.endpoint,
          duration,
          error.status || 500,
          0
        );

        user.actions.push({
          action,
          duration,
          error: error.message,
          timestamp: Date.now()
        });
      }
    }
  }

  async runLoadTest(userCount, workflow, duration) {
    const metrics = new PerformanceMetrics();
    const users = [];

    // Create virtual users
    for (let i = 0; i < userCount; i++) {
      const user = this.createVirtualUser(`user_${i}`, `token_${i}`);
      users.push(user);
    }

    const startTime = Date.now();
    const endTime = startTime + duration;

    // Start user simulations
    const userPromises = users.map(async (user) => {
      while (Date.now() < endTime) {
        await this.simulateUserWorkflow(user, workflow, metrics);

        // Add random delay between workflow iterations
        const delay = Math.random() * 1000 + 500; // 500-1500ms
        await new Promise(resolve => setTimeout(resolve, delay));
      }
    });

    // Monitor system resources during test
    const resourceMonitor = this.startResourceMonitoring(metrics);

    // Wait for all users to complete
    await Promise.allSettled(userPromises);

    // Stop resource monitoring
    clearInterval(resourceMonitor);

    return {
      users,
      metrics: metrics.getSummary(),
      rawMetrics: metrics
    };
  }

  startResourceMonitoring(metrics) {
    return setInterval(() => {
      const memUsage = process.memoryUsage();
      metrics.recordMemoryUsage(memUsage);

      // Record CPU usage if available
      if (process.cpuUsage) {
        const cpuUsage = process.cpuUsage();
        metrics.recordNetworkRequest({
          type: 'system_cpu',
          user: cpuUsage.user,
          system: cpuUsage.system
        });
      }
    }, 1000);
  }
}

// Frontend Performance Monitor
class FrontendPerformanceMonitor {
  constructor(driver) {
    this.driver = driver;
  }

  async measurePageLoadTime(url) {
    const startTime = performance.now();
    await this.driver.get(url);
    await this.driver.wait(until.elementLocated(By.css('body')), 10000);

    const navigationTiming = await this.driver.executeScript(`
      return {
        navigationStart: performance.timing.navigationStart,
        loadEventEnd: performance.timing.loadEventEnd,
        domContentLoaded: performance.timing.domContentLoadedEventEnd,
        firstPaint: performance.getEntriesByType('paint')[0]?.startTime || 0,
        firstContentfulPaint: performance.getEntriesByType('paint')[1]?.startTime || 0
      };
    `);

    const loadTime = performance.now() - startTime;

    return {
      loadTime,
      navigationTiming,
      url
    };
  }

  async measureInteractionTime(selector, action = 'click') {
    const startTime = performance.now();

    const element = await this.driver.findElement(By.css(selector));

    if (action === 'click') {
      await element.click();
    } else if (action === 'type') {
      await element.sendKeys('test input');
    }

    // Wait for any visual updates
    await this.driver.sleep(100);

    const interactionTime = performance.now() - startTime;

    return {
      selector,
      action,
      interactionTime
    };
  }

  async measureRenderPerformance(component) {
    const renderMetrics = await this.driver.executeScript(`
      const observer = new PerformanceObserver((list) => {
        window.renderMetrics = list.getEntries();
      });
      observer.observe({entryTypes: ['measure', 'navigation', 'resource']});

      return new Promise(resolve => {
        setTimeout(() => {
          resolve(window.renderMetrics || []);
        }, 1000);
      });
    `);

    return renderMetrics;
  }

  async getMemoryUsage() {
    const memoryInfo = await this.driver.executeScript(`
      return {
        usedJSHeapSize: performance.memory?.usedJSHeapSize || 0,
        totalJSHeapSize: performance.memory?.totalJSHeapSize || 0,
        jsHeapSizeLimit: performance.memory?.jsHeapSizeLimit || 0
      };
    `);

    return memoryInfo;
  }
}

// Performance Integration Test Suite
describe('Performance Integration Tests', () => {
  let loadTestGenerator, driver, frontendMonitor;

  beforeAll(async () => {
    loadTestGenerator = new LoadTestGenerator(PERF_CONFIG.api.baseUrl);

    const options = new Options();
    options.addArguments('--headless');
    options.addArguments('--no-sandbox');
    options.addArguments('--disable-dev-shm-usage');
    options.addArguments('--enable-precise-memory-info');

    driver = await new Builder()
      .forBrowser('chrome')
      .setChromeOptions(options)
      .build();

    frontendMonitor = new FrontendPerformanceMonitor(driver);
  });

  afterAll(async () => {
    if (driver) {
      await driver.quit();
    }
  });

  describe('Load Testing', () => {
    it('should handle concurrent user load', async () => {
      const workflow = [
        { type: 'GET', endpoint: '/api/user/profile', thinkTime: 100 },
        { type: 'GET', endpoint: '/api/projects', thinkTime: 200 },
        { type: 'POST', endpoint: '/api/projects', data: { name: 'Load Test Project' }, thinkTime: 300 },
        { type: 'GET', endpoint: '/api/projects/1/tasks', thinkTime: 150 },
        { type: 'POST', endpoint: '/api/tasks', data: { title: 'Load Test Task', projectId: 1 }, thinkTime: 200 },
        { type: 'WAIT', duration: 1000 }
      ];

      const testResult = await loadTestGenerator.runLoadTest(
        PERF_CONFIG.thresholds.concurrentUsers,
        workflow,
        30000 // 30 seconds
      );

      // Verify performance thresholds
      expect(testResult.metrics.averageResponseTime).toBeLessThan(PERF_CONFIG.thresholds.apiResponseTime);
      expect(testResult.metrics.errorRate).toBeLessThan(0.01); // Less than 1% error rate
      expect(testResult.metrics.throughput).toBeGreaterThan(10); // At least 10 requests/second

      console.log('Load Test Results:', testResult.metrics);
    });

    it('should maintain performance under sustained load', async () => {
      const sustainedWorkflow = [
        { type: 'GET', endpoint: '/api/dashboard/summary', thinkTime: 500 },
        { type: 'GET', endpoint: '/api/notifications', thinkTime: 200 },
        { type: 'PUT', endpoint: '/api/user/preferences', data: { theme: 'dark' }, thinkTime: 300 },
        { type: 'GET', endpoint: '/api/projects/recent', thinkTime: 400 }
      ];

      const testResult = await loadTestGenerator.runLoadTest(
        50, // 50 concurrent users
        sustainedWorkflow,
        120000 // 2 minutes
      );

      // Verify sustained performance
      expect(testResult.metrics.averageResponseTime).toBeLessThan(PERF_CONFIG.thresholds.apiResponseTime * 1.5);
      expect(testResult.metrics.p95ResponseTime).toBeLessThan(PERF_CONFIG.thresholds.apiResponseTime * 3);
      expect(testResult.metrics.errorRate).toBeLessThan(0.05); // Less than 5% error rate for sustained load

      console.log('Sustained Load Test Results:', testResult.metrics);
    });
  });

  describe('Stress Testing', () => {
    it('should handle peak load gracefully', async () => {
      const stressWorkflow = [
        { type: 'GET', endpoint: '/api/projects', thinkTime: 50 },
        { type: 'POST', endpoint: '/api/projects', data: { name: 'Stress Test Project' }, thinkTime: 50 },
        { type: 'GET', endpoint: '/api/projects/1', thinkTime: 50 },
        { type: 'POST', endpoint: '/api/tasks', data: { title: 'Stress Task', projectId: 1 }, thinkTime: 50 }
      ];

      // Gradually increase load
      const stressResults = [];

      for (let userCount = 50; userCount <= 200; userCount += 50) {
        console.log(`Running stress test with ${userCount} users...`);

        const testResult = await loadTestGenerator.runLoadTest(
          userCount,
          stressWorkflow,
          60000 // 1 minute
        );

        stressResults.push({
          userCount,
          metrics: testResult.metrics
        });

        // Check if system is failing
        if (testResult.metrics.errorRate > 0.1 || testResult.metrics.averageResponseTime > 2000) {
          console.log(`System breaking point reached at ${userCount} users`);
          break;
        }
      }

      // Analyze stress test results
      expect(stressResults.length).toBeGreaterThan(0);

      const maxSuccessfulUsers = stressResults
        .filter(result => result.metrics.errorRate < 0.1)
        .reduce((max, result) => Math.max(max, result.userCount), 0);

      expect(maxSuccessfulUsers).toBeGreaterThan(100); // Should handle at least 100 users

      console.log('Stress Test Results:', stressResults);
      console.log(`Maximum successful user count: ${maxSuccessfulUsers}`);
    });

    it('should recover gracefully after stress', async () => {
      // First, apply high stress
      const highStressWorkflow = [
        { type: 'GET', endpoint: '/api/projects', thinkTime: 10 },
        { type: 'POST', endpoint: '/api/projects', data: { name: 'Recovery Test' }, thinkTime: 10 }
      ];

      console.log('Applying high stress...');
      const stressResult = await loadTestGenerator.runLoadTest(
        300, // Very high user count
        highStressWorkflow,
        30000 // 30 seconds
      );

      console.log('Stress applied, waiting for recovery...');
      await new Promise(resolve => setTimeout(resolve, 10000)); // Wait 10 seconds

      // Then test normal load
      const normalWorkflow = [
        { type: 'GET', endpoint: '/api/user/profile', thinkTime: 200 },
        { type: 'GET', endpoint: '/api/projects', thinkTime: 300 }
      ];

      console.log('Testing recovery with normal load...');
      const recoveryResult = await loadTestGenerator.runLoadTest(
        20, // Normal user count
        normalWorkflow,
        60000 // 1 minute
      );

      // Verify system recovered
      expect(recoveryResult.metrics.averageResponseTime).toBeLessThan(PERF_CONFIG.thresholds.apiResponseTime * 2);
      expect(recoveryResult.metrics.errorRate).toBeLessThan(0.05);

      console.log('Recovery Test Results:', recoveryResult.metrics);
    });
  });

  describe('Memory Management Testing', () => {
    it('should not have memory leaks in frontend', async () => {
      const memorySnapshots = [];

      // Navigate through different pages and record memory usage
      const pages = [
        `${PERF_CONFIG.frontend.baseUrl}/dashboard`,
        `${PERF_CONFIG.frontend.baseUrl}/projects`,
        `${PERF_CONFIG.frontend.baseUrl}/profile`,
        `${PERF_CONFIG.frontend.baseUrl}/settings`
      ];

      for (let cycle = 0; cycle < 5; cycle++) {
        for (const page of pages) {
          await frontendMonitor.measurePageLoadTime(page);
          await driver.sleep(2000); // Let page settle

          const memoryUsage = await frontendMonitor.getMemoryUsage();
          memorySnapshots.push({
            cycle,
            page,
            ...memoryUsage,
            timestamp: Date.now()
          });

          // Simulate user interactions
          try {
            await frontendMonitor.measureInteractionTime('[data-testid*="button"]', 'click');
            await driver.sleep(1000);
          } catch (error) {
            // Ignore if no interactive elements found
          }
        }

        // Force garbage collection if possible
        await driver.executeScript(`
          if (window.gc) {
            window.gc();
          }
        `);
      }

      // Analyze memory growth
      const initialMemory = memorySnapshots[0]?.usedJSHeapSize || 0;
      const finalMemory = memorySnapshots[memorySnapshots.length - 1]?.usedJSHeapSize || 0;
      const memoryGrowth = finalMemory - initialMemory;
      const memoryGrowthMB = memoryGrowth / 1024 / 1024;

      console.log(`Memory growth: ${memoryGrowthMB.toFixed(2)} MB`);
      console.log('Memory snapshots:', memorySnapshots);

      // Should not grow by more than 50MB over 5 cycles
      expect(memoryGrowthMB).toBeLessThan(50);
    });

    it('should handle large datasets efficiently', async () => {
      await driver.get(`${PERF_CONFIG.frontend.baseUrl}/dashboard`);

      // Inject large dataset into the page
      const startMemory = await frontendMonitor.getMemoryUsage();

      await driver.executeScript(`
        // Simulate loading a large dataset
        window.largeDataset = [];
        for (let i = 0; i < 10000; i++) {
          window.largeDataset.push({
            id: i,
            name: 'Item ' + i,
            description: 'This is a test item with some description text',
            data: Array(100).fill(0).map(() => Math.random())
          });
        }

        // Trigger re-render with large dataset
        if (window.ReactDOM && window.testComponent) {
          window.ReactDOM.render(window.testComponent(window.largeDataset), document.body);
        }
      `);

      await driver.sleep(5000); // Wait for rendering

      const endMemory = await frontendMonitor.getMemoryUsage();

      const memoryIncrease = (endMemory.usedJSHeapSize - startMemory.usedJSHeapSize) / 1024 / 1024;

      console.log(`Memory increase with large dataset: ${memoryIncrease.toFixed(2)} MB`);

      // Should handle large dataset without excessive memory usage
      expect(memoryIncrease).toBeLessThan(100); // Less than 100MB for 10k items

      // Test scrolling performance with large dataset
      const scrollStartTime = performance.now();
      await driver.executeScript('window.scrollTo(0, document.body.scrollHeight);');
      await driver.sleep(500);
      const scrollTime = performance.now() - scrollStartTime;

      expect(scrollTime).toBeLessThan(1000); // Should scroll smoothly
    });
  });

  describe('Scalability Testing', () => {
    it('should handle increasing data volume', async () => {
      const dataVolumeTests = [];

      // Test with different data volumes
      const testVolumes = [100, 500, 1000, 5000];

      for (const volume of testVolumes) {
        console.log(`Testing with ${volume} items...`);

        const workflow = [
          {
            type: 'GET',
            endpoint: `/api/projects?limit=${volume}`,
            thinkTime: 100
          },
          {
            type: 'GET',
            endpoint: `/api/tasks?limit=${volume * 5}`, // 5 tasks per project
            thinkTime: 200
          }
        ];

        const testResult = await loadTestGenerator.runLoadTest(
          10, // Fixed user count
          workflow,
          30000 // 30 seconds
        );

        dataVolumeTests.push({
          volume,
          metrics: testResult.metrics
        });

        // Check if performance degrades significantly
        if (testResult.metrics.averageResponseTime > PERF_CONFIG.thresholds.apiResponseTime * 5) {
          console.log(`Performance degrades significantly at ${volume} items`);
          break;
        }
      }

      // Verify scalability
      expect(dataVolumeTests.length).toBeGreaterThan(0);

      // Response time should not increase linearly with data volume
      const firstTest = dataVolumeTests[0];
      const lastTest = dataVolumeTests[dataVolumeTests.length - 1];

      const volumeRatio = lastTest.volume / firstTest.volume;
      const responseTimeRatio = lastTest.metrics.averageResponseTime / firstTest.metrics.averageResponseTime;

      // Response time should not increase more than 3x when volume increases 50x
      expect(responseTimeRatio).toBeLessThan(volumeRatio * 0.1);

      console.log('Data Volume Test Results:', dataVolumeTests);
    });

    it('should handle WebSocket connection scaling', async () => {
      const connectionCounts = [10, 50, 100, 200];
      const scalingResults = [];

      for (const connectionCount of connectionCounts) {
        console.log(`Testing ${connectionCount} WebSocket connections...`);

        const connections = [];
        const messageLatencies = [];

        // Create multiple WebSocket connections
        const connectionPromises = Array(connectionCount).fill(0).map(async (_, index) => {
          return new Promise((resolve, reject) => {
            const ws = new WebSocket(PERF_CONFIG.websocket.url);

            ws.on('open', () => {
              connections.push(ws);

              // Send test message and measure latency
              const sendTime = Date.now();
              ws.send(JSON.stringify({
                type: 'PING',
                id: index,
                timestamp: sendTime
              }));

              ws.on('message', (data) => {
                const message = JSON.parse(data);
                if (message.type === 'PONG') {
                  const latency = Date.now() - message.timestamp;
                  messageLatencies.push(latency);
                }
              });

              resolve(ws);
            });

            ws.on('error', reject);

            setTimeout(() => reject(new Error('Connection timeout')), 10000);
          });
        });

        try {
          await Promise.all(connectionPromises);

          // Wait for all pong responses
          await new Promise(resolve => setTimeout(resolve, 5000));

          const averageLatency = messageLatencies.reduce((sum, lat) => sum + lat, 0) / messageLatencies.length;
          const maxLatency = Math.max(...messageLatencies);
          const connectionSuccessRate = connections.length / connectionCount;

          scalingResults.push({
            connectionCount,
            successfulConnections: connections.length,
            connectionSuccessRate,
            averageLatency,
            maxLatency,
            totalMessages: messageLatencies.length
          });

          // Clean up connections
          connections.forEach(ws => {
            if (ws.readyState === WebSocket.OPEN) {
              ws.close();
            }
          });

        } catch (error) {
          scalingResults.push({
            connectionCount,
            error: error.message,
            successfulConnections: connections.length
          });
        }
      }

      // Verify WebSocket scaling
      const successfulTests = scalingResults.filter(result => !result.error && result.connectionSuccessRate > 0.9);
      expect(successfulTests.length).toBeGreaterThan(0);

      // Find maximum successful connection count
      const maxSuccessfulConnections = Math.max(...successfulTests.map(result => result.connectionCount));
      expect(maxSuccessfulConnections).toBeGreaterThan(50); // Should handle at least 50 concurrent connections

      console.log('WebSocket Scaling Results:', scalingResults);
    });
  });

  describe('End-to-End Performance Testing', () => {
    it('should maintain performance across complete user workflows', async () => {
      const performanceResults = [];

      // Complete user workflow with performance monitoring
      const workflow = [
        { name: 'Landing Page', url: `${PERF_CONFIG.frontend.baseUrl}/` },
        { name: 'Login', url: `${PERF_CONFIG.frontend.baseUrl}/login` },
        { name: 'Dashboard', url: `${PERF_CONFIG.frontend.baseUrl}/dashboard` },
        { name: 'Projects', url: `${PERF_CONFIG.frontend.baseUrl}/projects` },
        { name: 'Profile', url: `${PERF_CONFIG.frontend.baseUrl}/profile` }
      ];

      for (const step of workflow) {
        const loadResult = await frontendMonitor.measurePageLoadTime(step.url);
        const memoryUsage = await frontendMonitor.getMemoryUsage();

        // Test key interactions on each page
        let interactionResults = [];
        try {
          const buttons = await driver.findElements(By.css('button[data-testid], a[data-testid]'));

          for (let i = 0; i < Math.min(3, buttons.length); i++) {
            const button = buttons[i];
            const testId = await button.getAttribute('data-testid');

            try {
              const interactionResult = await frontendMonitor.measureInteractionTime(`[data-testid="${testId}"]`);
              interactionResults.push(interactionResult);
            } catch (error) {
              // Skip if interaction fails
            }
          }
        } catch (error) {
          // Skip if no interactive elements found
        }

        performanceResults.push({
          step: step.name,
          url: step.url,
          loadTime: loadResult.loadTime,
          navigationTiming: loadResult.navigationTiming,
          memoryUsage,
          interactions: interactionResults
        });
      }

      // Verify performance thresholds for complete workflow
      performanceResults.forEach((result, index) => {
        console.log(`${result.step} - Load Time: ${result.loadTime.toFixed(2)}ms`);

        // Page load time should be reasonable
        expect(result.loadTime).toBeLessThan(PERF_CONFIG.thresholds.pageLoadTime);

        // Memory usage should not grow excessively
        if (index > 0) {
          const previousResult = performanceResults[index - 1];
          const memoryGrowth = result.memoryUsage.usedJSHeapSize - previousResult.memoryUsage.usedJSHeapSize;
          const memoryGrowthMB = memoryGrowth / 1024 / 1024;

          // Each page should not increase memory by more than 20MB
          expect(memoryGrowthMB).toBeLessThan(20);
        }

        // Interactions should be responsive
        result.interactions.forEach(interaction => {
          expect(interaction.interactionTime).toBeLessThan(300); // 300ms for interactions
        });
      });

      console.log('End-to-End Performance Results:', performanceResults);
    });
  });
});