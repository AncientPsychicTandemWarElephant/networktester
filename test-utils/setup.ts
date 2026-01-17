import '@testing-library/jest-dom';
import { configure } from '@testing-library/react';
import { TextEncoder, TextDecoder } from 'util';

// Configure testing library
configure({
  testIdAttribute: 'data-testid',
  asyncUtilTimeout: 5000,
  computedStyleSupportsPseudoElements: false,
});

// Setup global polyfills
Object.assign(global, { TextDecoder, TextEncoder });

// Mock window.matchMedia for responsive testing
Object.defineProperty(window, 'matchMedia', {
  writable: true,
  value: jest.fn().mockImplementation(query => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: jest.fn(), // deprecated
    removeListener: jest.fn(), // deprecated
    addEventListener: jest.fn(),
    removeEventListener: jest.fn(),
    dispatchEvent: jest.fn(),
  })),
});

// Mock ResizeObserver for canvas and SVG testing
global.ResizeObserver = jest.fn().mockImplementation(() => ({
  observe: jest.fn(),
  unobserve: jest.fn(),
  disconnect: jest.fn(),
}));

// Mock IntersectionObserver for lazy loading tests
global.IntersectionObserver = jest.fn().mockImplementation(() => ({
  observe: jest.fn(),
  unobserve: jest.fn(),
  disconnect: jest.fn(),
}));

// Mock Canvas API for image export testing
HTMLCanvasElement.prototype.getContext = jest.fn().mockImplementation((contextType) => {
  if (contextType === '2d') {
    return {
      fillRect: jest.fn(),
      clearRect: jest.fn(),
      getImageData: jest.fn().mockReturnValue({ data: new Array(4) }),
      putImageData: jest.fn(),
      createImageData: jest.fn().mockReturnValue({ data: new Array(4) }),
      setTransform: jest.fn(),
      drawImage: jest.fn(),
      save: jest.fn(),
      fillText: jest.fn(),
      restore: jest.fn(),
      beginPath: jest.fn(),
      moveTo: jest.fn(),
      lineTo: jest.fn(),
      closePath: jest.fn(),
      stroke: jest.fn(),
      translate: jest.fn(),
      scale: jest.fn(),
      rotate: jest.fn(),
      arc: jest.fn(),
      fill: jest.fn(),
      measureText: jest.fn().mockReturnValue({ width: 10 }),
      transform: jest.fn(),
      rect: jest.fn(),
      clip: jest.fn(),
    };
  }
  return null;
});

HTMLCanvasElement.prototype.toDataURL = jest.fn().mockReturnValue('data:image/png;base64,');
HTMLCanvasElement.prototype.toBlob = jest.fn().mockImplementation((callback) => {
  callback(new Blob(['fake-canvas-data'], { type: 'image/png' }));
});

// Mock SVG elements for vector export testing
SVGElement.prototype.getBBox = jest.fn().mockReturnValue({
  x: 0,
  y: 0,
  width: 100,
  height: 100,
});

// Mock performance API for performance testing
const performanceMock = {
  now: jest.fn().mockReturnValue(Date.now()),
  mark: jest.fn(),
  measure: jest.fn(),
  getEntriesByName: jest.fn().mockReturnValue([]),
  getEntriesByType: jest.fn().mockReturnValue([]),
  clearMarks: jest.fn(),
  clearMeasures: jest.fn(),
};

Object.defineProperty(global, 'performance', {
  value: performanceMock,
  writable: true,
});

// Mock URL.createObjectURL for file export testing
global.URL.createObjectURL = jest.fn().mockReturnValue('mock-object-url');
global.URL.revokeObjectURL = jest.fn();

// Mock File API for file import/export testing
global.File = jest.fn().mockImplementation((data, filename, options) => ({
  name: filename,
  size: data.length,
  type: options?.type || 'text/plain',
  lastModified: Date.now(),
  data,
}));

global.FileReader = jest.fn().mockImplementation(() => ({
  addEventListener: jest.fn(),
  removeEventListener: jest.fn(),
  readAsText: jest.fn(),
  readAsDataURL: jest.fn(),
  result: null,
  error: null,
  onload: null,
  onerror: null,
}));

// Mock requestAnimationFrame for animation testing
global.requestAnimationFrame = jest.fn().mockImplementation((callback) => {
  return setTimeout(callback, 16);
});

global.cancelAnimationFrame = jest.fn().mockImplementation((id) => {
  clearTimeout(id);
});

// Mock requestIdleCallback for performance optimization testing
global.requestIdleCallback = jest.fn().mockImplementation((callback) => {
  return setTimeout(() => callback({ timeRemaining: () => 50 }), 1);
});

global.cancelIdleCallback = jest.fn().mockImplementation((id) => {
  clearTimeout(id);
});

// Enhanced console methods for parameter testing
const originalConsole = global.console;
global.console = {
  ...originalConsole,
  time: jest.fn(),
  timeEnd: jest.fn(),
  group: jest.fn(),
  groupEnd: jest.fn(),
  count: jest.fn(),
  countReset: jest.fn(),
};

// Mock crypto for random data generation in tests
Object.defineProperty(global, 'crypto', {
  value: {
    getRandomValues: (arr: any) => {
      for (let i = 0; i < arr.length; i++) {
        arr[i] = Math.floor(Math.random() * 256);
      }
      return arr;
    },
  },
});

// Mock localStorage for state persistence testing
const localStorageMock = {
  getItem: jest.fn(),
  setItem: jest.fn(),
  removeItem: jest.fn(),
  clear: jest.fn(),
  length: 0,
  key: jest.fn(),
};

Object.defineProperty(global, 'localStorage', {
  value: localStorageMock,
});

// Mock sessionStorage
Object.defineProperty(global, 'sessionStorage', {
  value: { ...localStorageMock },
});

// Mock fetch for API testing
global.fetch = jest.fn().mockResolvedValue({
  ok: true,
  status: 200,
  json: jest.fn().mockResolvedValue({}),
  text: jest.fn().mockResolvedValue(''),
  blob: jest.fn().mockResolvedValue(new Blob()),
  headers: new Headers(),
});

// Mock Worker for background processing tests
global.Worker = jest.fn().mockImplementation((stringUrl) => ({
  postMessage: jest.fn(),
  terminate: jest.fn(),
  onmessage: null,
  onerror: null,
  addEventListener: jest.fn(),
  removeEventListener: jest.fn(),
}));

// Mock DOMRect for element measurement
global.DOMRect = jest.fn().mockImplementation((x = 0, y = 0, width = 0, height = 0) => ({
  x,
  y,
  width,
  height,
  top: y,
  right: x + width,
  bottom: y + height,
  left: x,
}));

// Mock getComputedStyle for style testing
global.getComputedStyle = jest.fn().mockImplementation(() => ({
  getPropertyValue: jest.fn().mockReturnValue(''),
  display: 'block',
  visibility: 'visible',
  opacity: '1',
  transform: 'none',
  width: '100px',
  height: '100px',
}));

// Global error handler for unhandled promise rejections
process.on('unhandledRejection', (reason, promise) => {
  console.error('Unhandled Rejection at:', promise, 'reason:', reason);
});

// Increase default timeout for parameter validation tests
jest.setTimeout(30000);

// Memory monitoring for large parameter tests
const originalIt = global.it;
global.it = (name: string, test: any, timeout?: number) => {
  return originalIt(name, async () => {
    const memoryBefore = process.memoryUsage();

    try {
      if (typeof test === 'function') {
        await test();
      }
    } finally {
      const memoryAfter = process.memoryUsage();
      const memoryDiff = {
        rss: memoryAfter.rss - memoryBefore.rss,
        heapUsed: memoryAfter.heapUsed - memoryBefore.heapUsed,
        heapTotal: memoryAfter.heapTotal - memoryBefore.heapTotal,
      };

      // Log memory usage for tests that consume significant memory
      if (memoryDiff.heapUsed > 50 * 1024 * 1024) { // 50MB
        console.warn(`Test "${name}" used ${Math.round(memoryDiff.heapUsed / 1024 / 1024)}MB heap`);
      }
    }
  }, timeout);
};

// Clean up after each test to prevent memory leaks
afterEach(() => {
  // Clear all mocks
  jest.clearAllMocks();

  // Reset DOM
  document.body.innerHTML = '';

  // Clear timers
  jest.clearAllTimers();

  // Force garbage collection if available
  if (global.gc) {
    global.gc();
  }
});

// Export helper functions for tests
export const testUtils = {
  createMockElement: (tagName: string, attributes = {}) => {
    const element = document.createElement(tagName);
    Object.entries(attributes).forEach(([key, value]) => {
      element.setAttribute(key, String(value));
    });
    return element;
  },

  waitForNextTick: () => new Promise(resolve => setTimeout(resolve, 0)),

  simulateResize: (width: number, height: number) => {
    Object.defineProperty(window, 'innerWidth', { value: width, configurable: true });
    Object.defineProperty(window, 'innerHeight', { value: height, configurable: true });
    window.dispatchEvent(new Event('resize'));
  },

  mockPerformanceNow: (value: number) => {
    (performance.now as jest.Mock).mockReturnValue(value);
  },
};