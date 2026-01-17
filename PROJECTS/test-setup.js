/**
 * CLAUDETECHMAP - Test Setup Configuration
 * Global test setup and utilities for all test suites
 */

const { performance } = require('perf_hooks');

// Global test configuration
global.TEST_CONFIG = {
  TIMEOUT: {
    SHORT: 5000,
    MEDIUM: 15000,
    LONG: 30000,
    EXTRA_LONG: 60000
  },
  RETRY_ATTEMPTS: 3,
  RETRY_DELAY: 1000,
  API_BASE_URL: process.env.API_BASE_URL || 'http://localhost:3001',
  FRONTEND_BASE_URL: process.env.FRONTEND_BASE_URL || 'http://localhost:3000',
  WS_URL: process.env.WS_URL || 'ws://localhost:3001/ws',
  TEST_ENV: process.env.TEST_ENV || 'development'
};

// Global test utilities
global.TestUtils = {
  // Wait utility with timeout
  wait: (ms) => new Promise(resolve => setTimeout(resolve, ms)),

  // Retry utility
  retry: async (fn, attempts = 3, delay = 1000) => {
    let lastError;

    for (let i = 0; i < attempts; i++) {
      try {
        return await fn();
      } catch (error) {
        lastError = error;
        if (i < attempts - 1) {
          await global.TestUtils.wait(delay);
          delay *= 1.5; // Exponential backoff
        }
      }
    }

    throw lastError;
  },

  // Performance measurement
  measurePerformance: async (fn, name = 'operation') => {
    const start = performance.now();
    const result = await fn();
    const end = performance.now();

    console.log(`Performance: ${name} took ${(end - start).toFixed(2)}ms`);

    return {
      result,
      duration: end - start
    };
  },

  // Random data generators
  generateRandomString: (length = 10) => {
    const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789';
    let result = '';
    for (let i = 0; i < length; i++) {
      result += chars.charAt(Math.floor(Math.random() * chars.length));
    }
    return result;
  },

  generateRandomEmail: () => {
    const username = global.TestUtils.generateRandomString(8).toLowerCase();
    const domains = ['test.com', 'example.org', 'sample.net'];
    const domain = domains[Math.floor(Math.random() * domains.length)];
    return `${username}@${domain}`;
  },

  generateTestUser: () => ({
    id: `user_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
    email: global.TestUtils.generateRandomEmail(),
    firstName: `Test${global.TestUtils.generateRandomString(5)}`,
    lastName: `User${global.TestUtils.generateRandomString(5)}`,
    password: 'TestPassword123!',
    profile: {
      bio: 'Generated test user',
      preferences: {
        theme: Math.random() > 0.5 ? 'dark' : 'light',
        notifications: true
      }
    }
  }),

  // Database utilities
  cleanupTestData: async () => {
    // Implementation would clean up test data from database
    console.log('Cleaning up test data...');
  },

  // WebSocket utilities
  createWebSocketConnection: (url, options = {}) => {
    const WebSocket = require('ws');
    return new Promise((resolve, reject) => {
      const ws = new WebSocket(url, options);

      ws.on('open', () => resolve(ws));
      ws.on('error', reject);

      setTimeout(() => reject(new Error('WebSocket connection timeout')), 10000);
    });
  },

  // HTTP utilities
  createApiRequest: (baseUrl = global.TEST_CONFIG.API_BASE_URL) => {
    const supertest = require('supertest');
    return supertest(baseUrl);
  },

  // Browser utilities
  createBrowser: async (options = {}) => {
    const { Builder, Capabilities } = require('selenium-webdriver');
    const chrome = require('selenium-webdriver/chrome');

    const chromeOptions = new chrome.Options();
    chromeOptions.addArguments('--headless');
    chromeOptions.addArguments('--no-sandbox');
    chromeOptions.addArguments('--disable-dev-shm-usage');
    chromeOptions.addArguments('--window-size=1920,1080');

    if (options.headless === false) {
      chromeOptions.excludeSwitches(['--headless']);
    }

    const capabilities = Capabilities.chrome();
    capabilities.set('chromeOptions', chromeOptions);

    return await new Builder()
      .forBrowser('chrome')
      .withCapabilities(capabilities)
      .build();
  },

  // Test data validation
  validateTestData: (data, schema) => {
    // Simple validation utility - in real implementation would use Joi or similar
    const errors = [];

    Object.keys(schema).forEach(key => {
      const rule = schema[key];
      const value = data[key];

      if (rule.required && (value === undefined || value === null)) {
        errors.push(`${key} is required`);
      }

      if (value !== undefined && rule.type && typeof value !== rule.type) {
        errors.push(`${key} must be of type ${rule.type}`);
      }

      if (rule.minLength && value && value.length < rule.minLength) {
        errors.push(`${key} must be at least ${rule.minLength} characters long`);
      }

      if (rule.pattern && value && !rule.pattern.test(value)) {
        errors.push(`${key} does not match required pattern`);
      }
    });

    return {
      isValid: errors.length === 0,
      errors
    };
  },

  // Screenshot utility
  takeScreenshot: async (driver, name) => {
    const fs = require('fs').promises;
    const path = require('path');

    try {
      const screenshot = await driver.takeScreenshot();
      const screenshotPath = path.join('./test-results/screenshots', `${name}-${Date.now()}.png`);

      await fs.writeFile(screenshotPath, screenshot, 'base64');
      console.log(`Screenshot saved: ${screenshotPath}`);

      return screenshotPath;
    } catch (error) {
      console.error('Failed to take screenshot:', error);
      return null;
    }
  },

  // Network simulation
  simulateNetworkConditions: async (driver, condition = 'slow') => {
    const conditions = {
      slow: { downloadThroughput: 50000, uploadThroughput: 20000, latency: 2000 },
      fast: { downloadThroughput: 100000000, uploadThroughput: 100000000, latency: 5 },
      offline: { offline: true }
    };

    const networkCondition = conditions[condition] || conditions.slow;

    try {
      await driver.setNetworkConditions(networkCondition);
    } catch (error) {
      console.warn('Network condition simulation not supported:', error.message);
    }
  },

  // Memory monitoring
  monitorMemoryUsage: () => {
    const memUsage = process.memoryUsage();
    return {
      heapUsed: Math.round(memUsage.heapUsed / 1024 / 1024),
      heapTotal: Math.round(memUsage.heapTotal / 1024 / 1024),
      external: Math.round(memUsage.external / 1024 / 1024),
      rss: Math.round(memUsage.rss / 1024 / 1024)
    };
  }
};

// Global test data factories
global.TestDataFactory = {
  createUser: (overrides = {}) => ({
    ...global.TestUtils.generateTestUser(),
    ...overrides
  }),

  createProject: (ownerId, overrides = {}) => ({
    id: `project_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
    name: `Test Project ${Date.now()}`,
    description: 'Auto-generated test project',
    ownerId,
    collaborators: [],
    technologies: ['React', 'Node.js', 'PostgreSQL'],
    status: 'active',
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString(),
    ...overrides
  }),

  createTask: (projectId, overrides = {}) => ({
    id: `task_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
    projectId,
    title: `Test Task ${Date.now()}`,
    description: 'Auto-generated test task',
    status: 'todo',
    priority: 'medium',
    assignee: null,
    dueDate: new Date(Date.now() + 7 * 24 * 60 * 60 * 1000).toISOString(),
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString(),
    ...overrides
  }),

  createNotification: (userId, overrides = {}) => ({
    id: `notification_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
    userId,
    type: 'info',
    title: 'Test Notification',
    message: 'This is a test notification',
    read: false,
    createdAt: new Date().toISOString(),
    ...overrides
  })
};

// Global assertions
global.CustomMatchers = {
  toBeWithinTimeRange: (received, expected, tolerance = 1000) => {
    const pass = Math.abs(received - expected) <= tolerance;
    return {
      pass,
      message: () => `Expected ${received} to be within ${tolerance}ms of ${expected}`
    };
  },

  toHaveValidStructure: (received, expectedKeys) => {
    const receivedKeys = Object.keys(received);
    const missingKeys = expectedKeys.filter(key => !receivedKeys.includes(key));
    const pass = missingKeys.length === 0;

    return {
      pass,
      message: () => `Expected object to have keys: ${expectedKeys.join(', ')}. Missing: ${missingKeys.join(', ')}`
    };
  },

  toBeValidEmail: (received) => {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    const pass = emailRegex.test(received);

    return {
      pass,
      message: () => `Expected ${received} to be a valid email address`
    };
  },

  toBeValidUrl: (received) => {
    try {
      new URL(received);
      return { pass: true, message: () => '' };
    } catch {
      return {
        pass: false,
        message: () => `Expected ${received} to be a valid URL`
      };
    }
  }
};

// Setup custom matchers
if (global.expect && global.expect.extend) {
  global.expect.extend(global.CustomMatchers);
}

// Global setup hooks
beforeAll(async () => {
  console.log(`Setting up test environment: ${global.TEST_CONFIG.TEST_ENV}`);

  // Record start time
  global.TEST_START_TIME = Date.now();

  // Setup test database if needed
  if (process.env.SETUP_TEST_DB === 'true') {
    console.log('Setting up test database...');
    // Implementation would setup test database
  }

  // Verify service availability
  try {
    const response = await fetch(`${global.TEST_CONFIG.API_BASE_URL}/health`);
    if (!response.ok) {
      console.warn('API health check failed, but continuing with tests');
    }
  } catch (error) {
    console.warn('Could not reach API, tests may fail:', error.message);
  }
});

afterAll(async () => {
  const duration = Date.now() - global.TEST_START_TIME;
  console.log(`Test suite completed in ${duration}ms`);

  // Cleanup test data
  await global.TestUtils.cleanupTestData();

  // Print memory usage summary
  const memoryUsage = global.TestUtils.monitorMemoryUsage();
  console.log('Final memory usage:', memoryUsage);
});

// Error handling
process.on('unhandledRejection', (reason, promise) => {
  console.error('Unhandled Rejection at:', promise, 'reason:', reason);
});

process.on('uncaughtException', (error) => {
  console.error('Uncaught Exception:', error);
  process.exit(1);
});

// Console formatting for better test output
const originalConsoleLog = console.log;
console.log = (...args) => {
  const timestamp = new Date().toISOString();
  originalConsoleLog(`[${timestamp}]`, ...args);
};

console.log('Test setup completed successfully');