/**
 * Custom Jest matchers for D3.js integration testing
 * Provides specialized assertions for D3 visualizations, performance, and data handling
 */

import * as d3 from 'd3';

export const d3CustomMatchers = {
  /**
   * Matcher for D3 selection operations
   */
  toHaveD3Selection(received: any, expected: number | string) {
    const isSelection = received && typeof received.size === 'function';

    if (!isSelection) {
      return {
        message: () => 'Expected value to be a D3 selection',
        pass: false
      };
    }

    if (typeof expected === 'number') {
      const actualSize = received.size();
      const pass = actualSize === expected;

      return {
        message: () => pass
          ? `Expected selection not to have ${expected} elements, but it did`
          : `Expected selection to have ${expected} elements, but found ${actualSize}`,
        pass
      };
    }

    if (typeof expected === 'string') {
      const hasClass = received.classed(expected);
      return {
        message: () => hasClass
          ? `Expected selection not to have class "${expected}", but it did`
          : `Expected selection to have class "${expected}", but it didn't`,
        pass: hasClass
      };
    }

    return {
      message: () => 'Expected number or string for selection matcher',
      pass: false
    };
  },

  /**
   * Matcher for D3 scale properties
   */
  toHaveD3Scale(received: any, scaleType: string, domain?: any[], range?: any[]) {
    const isScale = received && typeof received.domain === 'function' && typeof received.range === 'function';

    if (!isScale) {
      return {
        message: () => 'Expected value to be a D3 scale',
        pass: false
      };
    }

    // Check scale type
    const scaleTypeMatches = {
      'linear': received.interpolate !== undefined && received.clamp !== undefined,
      'ordinal': received.unknown !== undefined,
      'band': received.bandwidth !== undefined,
      'point': received.step !== undefined,
      'time': received.ticks !== undefined && received.tickFormat !== undefined,
      'log': received.base !== undefined,
      'pow': received.exponent !== undefined,
      'sqrt': received.exponent !== undefined,
      'quantile': received.quantiles !== undefined,
      'quantize': received.thresholds !== undefined,
      'threshold': received.invertExtent !== undefined
    };

    const typeMatch = scaleTypeMatches[scaleType as keyof typeof scaleTypeMatches];
    if (!typeMatch) {
      return {
        message: () => `Expected scale to be of type "${scaleType}", but it wasn't`,
        pass: false
      };
    }

    // Check domain if provided
    if (domain) {
      const actualDomain = received.domain();
      const domainMatch = JSON.stringify(actualDomain) === JSON.stringify(domain);
      if (!domainMatch) {
        return {
          message: () => `Expected scale domain to be ${JSON.stringify(domain)}, but got ${JSON.stringify(actualDomain)}`,
          pass: false
        };
      }
    }

    // Check range if provided
    if (range) {
      const actualRange = received.range();
      const rangeMatch = JSON.stringify(actualRange) === JSON.stringify(range);
      if (!rangeMatch) {
        return {
          message: () => `Expected scale range to be ${JSON.stringify(range)}, but got ${JSON.stringify(actualRange)}`,
          pass: false
        };
      }
    }

    return {
      message: () => `Expected scale not to match specifications`,
      pass: true
    };
  },

  /**
   * Matcher for D3 force simulation properties
   */
  toHaveSimulationState(received: any, expectedState: 'running' | 'stopped' | 'converged') {
    const isSimulation = received && typeof received.alpha === 'function' && typeof received.stop === 'function';

    if (!isSimulation) {
      return {
        message: () => 'Expected value to be a D3 force simulation',
        pass: false
      };
    }

    const alpha = received.alpha();
    let actualState: string;

    if (alpha === 0) {
      actualState = 'stopped';
    } else if (alpha < 0.01) {
      actualState = 'converged';
    } else {
      actualState = 'running';
    }

    const pass = actualState === expectedState;

    return {
      message: () => pass
        ? `Expected simulation not to be "${expectedState}", but it was`
        : `Expected simulation to be "${expectedState}", but it was "${actualState}" (alpha: ${alpha})`,
      pass
    };
  },

  /**
   * Matcher for performance thresholds
   */
  toMeetPerformanceThreshold(received: number, threshold: number, metric: 'duration' | 'fps' | 'memory' = 'duration') {
    let pass: boolean;
    let comparison: string;
    let unit: string;

    switch (metric) {
      case 'duration':
        pass = received <= threshold;
        comparison = 'less than or equal to';
        unit = 'ms';
        break;
      case 'fps':
        pass = received >= threshold;
        comparison = 'greater than or equal to';
        unit = 'fps';
        break;
      case 'memory':
        pass = received <= threshold;
        comparison = 'less than or equal to';
        unit = 'bytes';
        break;
      default:
        throw new Error(`Unknown performance metric: ${metric}`);
    }

    const formattedReceived = metric === 'memory'
      ? `${Math.round(received / 1024 / 1024 * 100) / 100}MB`
      : `${received}${unit}`;

    const formattedThreshold = metric === 'memory'
      ? `${Math.round(threshold / 1024 / 1024 * 100) / 100}MB`
      : `${threshold}${unit}`;

    return {
      message: () => pass
        ? `Expected ${metric} not to be ${comparison} ${formattedThreshold}, but was ${formattedReceived}`
        : `Expected ${metric} to be ${comparison} ${formattedThreshold}, but was ${formattedReceived}`,
      pass
    };
  },

  /**
   * Matcher for animation smoothness
   */
  toHaveSmoothAnimation(received: number[], targetFps: number = 60, tolerance: number = 0.1) {
    if (!Array.isArray(received) || received.length === 0) {
      return {
        message: () => 'Expected array of frame times',
        pass: false
      };
    }

    const targetFrameTime = 1000 / targetFps;
    const avgFrameTime = received.reduce((a, b) => a + b) / received.length;
    const actualFps = 1000 / avgFrameTime;

    // Check average FPS
    const fpsPass = actualFps >= targetFps * (1 - tolerance);

    // Check frame time consistency (low variance indicates smoothness)
    const variance = received.reduce((sum, time) => {
      return sum + Math.pow(time - avgFrameTime, 2);
    }, 0) / received.length;

    const standardDeviation = Math.sqrt(variance);
    const coefficientOfVariation = standardDeviation / avgFrameTime;

    // Animation is considered smooth if coefficient of variation is low
    const smoothnessPass = coefficientOfVariation < 0.3; // 30% variation tolerance

    const pass = fpsPass && smoothnessPass;

    if (pass) {
      return {
        message: () => `Expected animation not to be smooth at ${targetFps}fps, but it was (${actualFps.toFixed(1)}fps, CV: ${(coefficientOfVariation * 100).toFixed(1)}%)`,
        pass: true
      };
    } else {
      const issues = [];
      if (!fpsPass) issues.push(`low FPS: ${actualFps.toFixed(1)}fps`);
      if (!smoothnessPass) issues.push(`high variation: ${(coefficientOfVariation * 100).toFixed(1)}%`);

      return {
        message: () => `Expected smooth animation at ${targetFps}fps, but found ${issues.join(', ')}`,
        pass: false
      };
    }
  },

  /**
   * Matcher for data binding correctness
   */
  toHaveCorrectDataBinding(received: any, expectedData: any[]) {
    const isSelection = received && typeof received.data === 'function';

    if (!isSelection) {
      return {
        message: () => 'Expected value to be a D3 selection',
        pass: false
      };
    }

    const boundData = received.data();
    const pass = JSON.stringify(boundData) === JSON.stringify(expectedData);

    return {
      message: () => pass
        ? `Expected selection not to have bound data matching expected data`
        : `Expected selection to have bound data matching expected data. Got: ${JSON.stringify(boundData)}, Expected: ${JSON.stringify(expectedData)}`,
      pass
    };
  },

  /**
   * Matcher for canvas rendering verification
   */
  toHaveCanvasContent(received: HTMLCanvasElement) {
    if (!(received instanceof HTMLCanvasElement)) {
      return {
        message: () => 'Expected value to be a Canvas element',
        pass: false
      };
    }

    const context = received.getContext('2d');
    if (!context) {
      return {
        message: () => 'Could not get 2D context from canvas',
        pass: false
      };
    }

    // Check if canvas has any content by sampling pixel data
    const imageData = context.getImageData(0, 0, received.width, received.height);
    const data = imageData.data;

    // Check if any pixels are non-transparent
    let hasContent = false;
    for (let i = 3; i < data.length; i += 4) { // Check alpha channel every 4th value
      if (data[i] > 0) {
        hasContent = true;
        break;
      }
    }

    return {
      message: () => hasContent
        ? 'Expected canvas not to have content, but it did'
        : 'Expected canvas to have content, but it was empty',
      pass: hasContent
    };
  },

  /**
   * Matcher for SVG structure validation
   */
  toHaveSVGStructure(received: any, expectedStructure: { [tag: string]: number }) {
    const isSVGSelection = received && typeof received.select === 'function';

    if (!isSVGSelection) {
      return {
        message: () => 'Expected value to be a D3 selection of SVG element',
        pass: false
      };
    }

    const mismatches: string[] = [];

    for (const [tag, expectedCount] of Object.entries(expectedStructure)) {
      const actualCount = received.selectAll(tag).size();
      if (actualCount !== expectedCount) {
        mismatches.push(`${tag}: expected ${expectedCount}, got ${actualCount}`);
      }
    }

    const pass = mismatches.length === 0;

    return {
      message: () => pass
        ? 'Expected SVG structure not to match, but it did'
        : `Expected SVG structure to match, but found mismatches: ${mismatches.join(', ')}`,
      pass
    };
  },

  /**
   * Matcher for memory leak detection
   */
  toNotLeakMemoryAfter(received: () => void, threshold: number = 10 * 1024 * 1024) {
    const getMemoryUsage = () => {
      if (typeof process !== 'undefined' && process.memoryUsage) {
        return process.memoryUsage().heapUsed;
      }
      return 0;
    };

    const initialMemory = getMemoryUsage();

    // Run the function multiple times to amplify potential leaks
    for (let i = 0; i < 10; i++) {
      received();
    }

    // Force garbage collection if available
    if (typeof global.gc === 'function') {
      global.gc();
    }

    // Wait a bit for cleanup
    return new Promise((resolve) => {
      setTimeout(() => {
        const finalMemory = getMemoryUsage();
        const memoryIncrease = finalMemory - initialMemory;
        const pass = memoryIncrease <= threshold;

        resolve({
          message: () => pass
            ? `Expected memory leak above ${Math.round(threshold / 1024 / 1024)}MB, but memory increase was only ${Math.round(memoryIncrease / 1024 / 1024)}MB`
            : `Expected no significant memory leak, but memory increased by ${Math.round(memoryIncrease / 1024 / 1024)}MB (threshold: ${Math.round(threshold / 1024 / 1024)}MB)`,
          pass
        });
      }, 100);
    });
  },

  /**
   * Matcher for transition completion
   */
  toCompleteTransition(received: any, timeout: number = 5000) {
    const isTransition = received && typeof received.on === 'function' && typeof received.duration === 'function';

    if (!isTransition) {
      return Promise.resolve({
        message: () => 'Expected value to be a D3 transition',
        pass: false
      });
    }

    return new Promise((resolve) => {
      let completed = false;
      let timedOut = false;

      const timeoutId = setTimeout(() => {
        timedOut = true;
        resolve({
          message: () => `Expected transition to complete within ${timeout}ms, but it timed out`,
          pass: false
        });
      }, timeout);

      received.on('end', () => {
        if (!timedOut) {
          completed = true;
          clearTimeout(timeoutId);
          resolve({
            message: () => 'Expected transition not to complete, but it did',
            pass: true
          });
        }
      });

      received.on('interrupt', () => {
        if (!timedOut && !completed) {
          clearTimeout(timeoutId);
          resolve({
            message: () => 'Expected transition to complete, but it was interrupted',
            pass: false
          });
        }
      });
    });
  }
};

// Extend Jest with our custom matchers
expect.extend(d3CustomMatchers);

// TypeScript declarations for custom matchers
declare global {
  namespace jest {
    interface Matchers<R> {
      toHaveD3Selection(expected: number | string): R;
      toHaveD3Scale(scaleType: string, domain?: any[], range?: any[]): R;
      toHaveSimulationState(expectedState: 'running' | 'stopped' | 'converged'): R;
      toMeetPerformanceThreshold(threshold: number, metric?: 'duration' | 'fps' | 'memory'): R;
      toHaveSmoothAnimation(targetFps?: number, tolerance?: number): R;
      toHaveCorrectDataBinding(expectedData: any[]): R;
      toHaveCanvasContent(): R;
      toHaveSVGStructure(expectedStructure: { [tag: string]: number }): R;
      toNotLeakMemoryAfter(threshold?: number): Promise<R>;
      toCompleteTransition(timeout?: number): Promise<R>;
    }
  }
}