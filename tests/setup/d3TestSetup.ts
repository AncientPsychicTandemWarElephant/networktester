import { D3TestEnvironment } from './d3TestEnvironment';

/**
 * Global setup for D3.js integration tests
 * This file runs before each test file and sets up the testing environment
 */

// Extend Jest with custom matchers for D3 testing
expect.extend({
  // Custom matcher for checking D3 selection sizes
  toHaveSelectionSize(received: any, expected: number) {
    const actualSize = received.size ? received.size() : 0;
    const pass = actualSize === expected;

    if (pass) {
      return {
        message: () => `Expected D3 selection not to have size ${expected}, but it did`,
        pass: true,
      };
    } else {
      return {
        message: () => `Expected D3 selection to have size ${expected}, but received ${actualSize}`,
        pass: false,
      };
    }
  },

  // Custom matcher for checking performance thresholds
  toPerformWithin(received: number, threshold: number, unit: 'ms' | 'ops' = 'ms') {
    const pass = unit === 'ms' ? received <= threshold : received >= threshold;
    const comparison = unit === 'ms' ? 'less than or equal to' : 'greater than or equal to';

    if (pass) {
      return {
        message: () => `Expected performance not to be ${comparison} ${threshold}${unit}, but was ${received}${unit}`,
        pass: true,
      };
    } else {
      return {
        message: () => `Expected performance to be ${comparison} ${threshold}${unit}, but was ${received}${unit}`,
        pass: false,
      };
    }
  },

  // Custom matcher for checking memory usage
  toNotLeakMemory(received: number, threshold: number) {
    const pass = received <= threshold;

    if (pass) {
      return {
        message: () => `Expected memory usage to exceed ${threshold} bytes, but it was ${received} bytes`,
        pass: true,
      };
    } else {
      return {
        message: () => `Expected memory usage to not exceed ${threshold} bytes, but it was ${received} bytes (${Math.round(received / 1024 / 1024)}MB)`,
        pass: false,
      };
    }
  },

  // Custom matcher for checking animation frame rates
  toMaintainFrameRate(received: number[], targetFps: number) {
    if (received.length === 0) {
      return {
        message: () => 'Expected frame times array to not be empty',
        pass: false,
      };
    }

    const avgFrameTime = received.reduce((a, b) => a + b) / received.length;
    const avgFps = 1000 / avgFrameTime;
    const pass = avgFps >= targetFps * 0.9; // Allow 10% tolerance

    if (pass) {
      return {
        message: () => `Expected frame rate not to maintain ${targetFps}fps, but averaged ${avgFps.toFixed(2)}fps`,
        pass: true,
      };
    } else {
      return {
        message: () => `Expected frame rate to maintain ${targetFps}fps, but averaged ${avgFps.toFixed(2)}fps`,
        pass: false,
      };
    }
  },

  // Custom matcher for checking D3 scale domains and ranges
  toHaveScaleDomain(received: any, expected: [number, number] | [Date, Date] | string[]) {
    if (!received.domain) {
      return {
        message: () => 'Expected object to be a D3 scale with domain method',
        pass: false,
      };
    }

    const actualDomain = received.domain();
    const pass = JSON.stringify(actualDomain) === JSON.stringify(expected);

    if (pass) {
      return {
        message: () => `Expected scale domain not to be ${JSON.stringify(expected)}, but it was`,
        pass: true,
      };
    } else {
      return {
        message: () => `Expected scale domain to be ${JSON.stringify(expected)}, but received ${JSON.stringify(actualDomain)}`,
        pass: false,
      };
    }
  },

  // Custom matcher for checking simulation convergence
  toConvergeWithin(received: any, timeThreshold: number) {
    return new Promise((resolve) => {
      const startTime = Date.now();

      const checkConvergence = () => {
        const elapsed = Date.now() - startTime;

        if (received.alpha() < 0.01) {
          resolve({
            message: () => `Expected simulation not to converge within ${timeThreshold}ms, but it converged in ${elapsed}ms`,
            pass: true,
          });
        } else if (elapsed > timeThreshold) {
          resolve({
            message: () => `Expected simulation to converge within ${timeThreshold}ms, but it took longer than ${elapsed}ms`,
            pass: false,
          });
        } else {
          setTimeout(checkConvergence, 10);
        }
      };

      checkConvergence();
    });
  }
});

// Global test environment instance
let globalTestEnv: D3TestEnvironment;

// Setup before each test file
beforeAll(() => {
  globalTestEnv = new D3TestEnvironment({
    width: 1200,
    height: 800,
    enableCanvas: true,
    enableSVG: true,
    mockAnimationFrames: true,
    mockPerformanceAPI: true,
    enableMemoryProfiling: true
  });
});

// Cleanup after each test file
afterAll(() => {
  if (globalTestEnv) {
    globalTestEnv.cleanup();
  }
});

// Setup before each test
beforeEach(() => {
  // Clear any existing DOM modifications
  if (globalTestEnv) {
    const root = document.getElementById('test-root');
    if (root) {
      root.innerHTML = '';
    }
  }

  // Reset performance monitoring
  if (globalTestEnv && globalTestEnv.getPerformanceProfiler) {
    globalTestEnv.getPerformanceProfiler().reset();
  }

  if (globalTestEnv && globalTestEnv.getMemoryProfiler) {
    globalTestEnv.getMemoryProfiler().reset();
  }

  // Clear all timers and animations
  jest.clearAllTimers();
  jest.clearAllMocks();
});

// Cleanup after each test
afterEach(() => {
  // Stop all D3 transitions and timers
  if (typeof d3 !== 'undefined') {
    d3.selectAll('*').interrupt();
    d3.selectAll('*').remove();
  }

  // Force garbage collection if available (Node.js with --expose-gc flag)
  if (typeof global.gc === 'function') {
    global.gc();
  }
});

// Error handling for unhandled promise rejections
process.on('unhandledRejection', (reason, promise) => {
  console.error('Unhandled Rejection at:', promise, 'reason:', reason);
  // Don't exit the test process, just log the error
});

// Make test environment available globally
(global as any).d3TestEnv = globalTestEnv;

// Performance monitoring utilities
(global as any).measurePerformance = (fn: Function, name?: string): number => {
  const start = performance.now();
  fn();
  const end = performance.now();
  const duration = end - start;

  if (name && globalTestEnv && globalTestEnv.getPerformanceProfiler) {
    console.log(`Performance measurement '${name}': ${duration.toFixed(2)}ms`);
  }

  return duration;
};

// Memory monitoring utilities
(global as any).measureMemory = (fn: Function, name?: string): number => {
  const getMemory = () => {
    if (typeof process !== 'undefined' && process.memoryUsage) {
      return process.memoryUsage().heapUsed;
    }
    return 0;
  };

  const before = getMemory();
  fn();
  const after = getMemory();
  const delta = after - before;

  if (name && delta > 0) {
    console.log(`Memory usage '${name}': +${(delta / 1024 / 1024).toFixed(2)}MB`);
  }

  return delta;
};

// Utility function for waiting in tests
(global as any).waitFor = (ms: number): Promise<void> => {
  return new Promise(resolve => setTimeout(resolve, ms));
};

// Utility function for waiting for animation frames
(global as any).waitForAnimationFrame = (): Promise<number> => {
  return new Promise(resolve => {
    requestAnimationFrame(resolve);
  });
};

// Utility for creating test data
(global as any).createTestData = (count: number, type: string = 'scatter') => {
  if (globalTestEnv) {
    return globalTestEnv.generateTestData(count, type as any);
  }
  return [];
};

// Console output filtering for cleaner test reports
const originalConsoleWarn = console.warn;
console.warn = (...args: any[]) => {
  // Filter out common D3 warnings that don't affect test validity
  const message = args.join(' ');
  if (
    message.includes('d3.schemeCategory20') ||
    message.includes('deprecated') ||
    message.includes('JSDOM')
  ) {
    return;
  }
  originalConsoleWarn.apply(console, args);
};

// Add TypeScript support for custom matchers
declare global {
  namespace jest {
    interface Matchers<R> {
      toHaveSelectionSize(expected: number): R;
      toPerformWithin(threshold: number, unit?: 'ms' | 'ops'): R;
      toNotLeakMemory(threshold: number): R;
      toMaintainFrameRate(targetFps: number): R;
      toHaveScaleDomain(expected: [number, number] | [Date, Date] | string[]): R;
      toConvergeWithin(timeThreshold: number): Promise<R>;
    }
  }

  var d3TestEnv: D3TestEnvironment;
  var measurePerformance: (fn: Function, name?: string) => number;
  var measureMemory: (fn: Function, name?: string) => number;
  var waitFor: (ms: number) => Promise<void>;
  var waitForAnimationFrame: () => Promise<number>;
  var createTestData: (count: number, type?: string) => any;
}