import { JSDOM } from 'jsdom';
import * as d3 from 'd3';

/**
 * D3 Test Environment Setup
 * Provides utilities for setting up consistent testing environment for D3.js integration tests
 */

export interface TestEnvironmentConfig {
  width: number;
  height: number;
  enableCanvas: boolean;
  enableSVG: boolean;
  mockAnimationFrames: boolean;
  mockPerformanceAPI: boolean;
  enableMemoryProfiling: boolean;
}

export class D3TestEnvironment {
  private dom: JSDOM;
  private document: Document;
  private window: Window;
  private config: TestEnvironmentConfig;
  private memoryProfiler: MemoryProfiler;
  private performanceProfiler: PerformanceProfiler;

  constructor(config: Partial<TestEnvironmentConfig> = {}) {
    this.config = {
      width: 1200,
      height: 800,
      enableCanvas: true,
      enableSVG: true,
      mockAnimationFrames: true,
      mockPerformanceAPI: true,
      enableMemoryProfiling: true,
      ...config
    };

    this.setupEnvironment();
  }

  private setupEnvironment(): void {
    // Setup JSDOM with comprehensive feature support
    this.dom = new JSDOM(`
      <!DOCTYPE html>
      <html>
        <head>
          <title>D3 Test Environment</title>
          <style>
            body { margin: 0; padding: 0; font-family: Arial, sans-serif; }
            .test-container { width: ${this.config.width}px; height: ${this.config.height}px; }
          </style>
        </head>
        <body>
          <div id="test-root" class="test-container"></div>
        </body>
      </html>
    `, {
      pretendToBeVisual: true,
      resources: 'usable',
      runScripts: 'dangerously'
    });

    this.document = this.dom.window.document;
    this.window = this.dom.window as any;

    this.setupGlobals();
    this.setupCanvas();
    this.setupEventSupport();
    this.setupPerformanceAPI();
    this.setupMemoryProfiling();
  }

  private setupGlobals(): void {
    // Make DOM globals available
    global.document = this.document;
    global.window = this.window;
    global.navigator = this.window.navigator;
    global.HTMLElement = this.window.HTMLElement;
    global.Element = this.window.Element;
    global.Node = this.window.Node;

    // Setup event constructors
    global.MouseEvent = this.window.MouseEvent;
    global.KeyboardEvent = this.window.KeyboardEvent;
    global.WheelEvent = this.window.WheelEvent;
    global.TouchEvent = this.window.TouchEvent || this.window.MouseEvent;
    global.PointerEvent = this.window.PointerEvent || this.window.MouseEvent;
    global.CustomEvent = this.window.CustomEvent;
  }

  private setupCanvas(): void {
    if (!this.config.enableCanvas) return;

    // Enhanced Canvas API support
    global.HTMLCanvasElement = this.window.HTMLCanvasElement;
    global.CanvasRenderingContext2D = this.window.CanvasRenderingContext2D;
    global.ImageData = this.window.ImageData;
    global.CanvasGradient = this.window.CanvasGradient;
    global.CanvasPattern = this.window.CanvasPattern;

    // Mock advanced Canvas features if needed
    if (!this.window.HTMLCanvasElement.prototype.toBlob) {
      this.window.HTMLCanvasElement.prototype.toBlob = function(callback, type, quality) {
        setTimeout(() => callback(new Blob()), 0);
      };
    }
  }

  private setupEventSupport(): void {
    // Enhanced event support for D3 interactions
    const EventTarget = this.window.EventTarget;

    // Ensure event propagation works correctly
    if (!EventTarget.prototype.addEventListener) {
      EventTarget.prototype.addEventListener = function(type, listener, options) {
        this['on' + type] = listener;
      };
    }

    // Mock getBoundingClientRect for accurate positioning
    this.window.Element.prototype.getBoundingClientRect = function() {
      return {
        x: 0,
        y: 0,
        width: parseFloat(this.getAttribute('width') || '0'),
        height: parseFloat(this.getAttribute('height') || '0'),
        top: 0,
        right: parseFloat(this.getAttribute('width') || '0'),
        bottom: parseFloat(this.getAttribute('height') || '0'),
        left: 0
      };
    };
  }

  private setupPerformanceAPI(): void {
    if (!this.config.mockPerformanceAPI) return;

    let startTime = Date.now();

    global.performance = {
      now: () => Date.now() - startTime,
      mark: () => {},
      measure: () => {},
      getEntriesByName: () => [],
      getEntriesByType: () => [],
      clearMarks: () => {},
      clearMeasures: () => {}
    } as any;

    if (this.config.mockAnimationFrames) {
      let animationId = 0;
      global.requestAnimationFrame = jest.fn((callback: FrameRequestCallback) => {
        setTimeout(() => callback(performance.now()), 16.67); // 60fps
        return ++animationId;
      });

      global.cancelAnimationFrame = jest.fn((id: number) => {
        // Mock implementation
      });
    }

    this.performanceProfiler = new PerformanceProfiler();
  }

  private setupMemoryProfiling(): void {
    if (!this.config.enableMemoryProfiling) return;
    this.memoryProfiler = new MemoryProfiler();
  }

  public createTestContainer(): HTMLElement {
    const container = this.document.createElement('div');
    container.style.width = `${this.config.width}px`;
    container.style.height = `${this.config.height}px`;
    container.style.position = 'relative';

    const root = this.document.getElementById('test-root');
    if (root) {
      root.appendChild(container);
    }

    return container;
  }

  public createSVG(width = this.config.width, height = this.config.height) {
    const container = this.createTestContainer();
    return d3.select(container)
      .append('svg')
      .attr('width', width)
      .attr('height', height);
  }

  public createCanvas(width = this.config.width, height = this.config.height) {
    const container = this.createTestContainer();
    return d3.select(container)
      .append('canvas')
      .attr('width', width)
      .attr('height', height);
  }

  public simulateMouseEvent(element: Element, eventType: string, options: MouseEventInit = {}) {
    const event = new this.window.MouseEvent(eventType, {
      bubbles: true,
      cancelable: true,
      ...options
    });
    element.dispatchEvent(event);
    return event;
  }

  public simulateKeyboardEvent(element: Element, eventType: string, options: KeyboardEventInit = {}) {
    const event = new this.window.KeyboardEvent(eventType, {
      bubbles: true,
      cancelable: true,
      ...options
    });
    element.dispatchEvent(event);
    return event;
  }

  public simulateWheelEvent(element: Element, options: WheelEventInit = {}) {
    const event = new this.window.WheelEvent('wheel', {
      bubbles: true,
      cancelable: true,
      deltaY: -100,
      ...options
    });
    element.dispatchEvent(event);
    return event;
  }

  public generateTestData(count: number, type: 'scatter' | 'network' | 'hierarchy' | 'timeseries' = 'scatter') {
    switch (type) {
      case 'scatter':
        return this.generateScatterData(count);
      case 'network':
        return this.generateNetworkData(count);
      case 'hierarchy':
        return this.generateHierarchyData(count);
      case 'timeseries':
        return this.generateTimeSeriesData(count);
      default:
        return this.generateScatterData(count);
    }
  }

  private generateScatterData(count: number) {
    return Array.from({ length: count }, (_, i) => ({
      id: i,
      x: Math.random() * this.config.width * 0.8 + this.config.width * 0.1,
      y: Math.random() * this.config.height * 0.8 + this.config.height * 0.1,
      value: Math.random() * 100,
      category: Math.floor(Math.random() * 5),
      radius: 3 + Math.random() * 8,
      color: d3.interpolateSpectral(Math.random())
    }));
  }

  private generateNetworkData(nodeCount: number) {
    const nodes = Array.from({ length: nodeCount }, (_, i) => ({
      id: `node-${i}`,
      group: Math.floor(i / (nodeCount / 5)),
      value: Math.random() * 100,
      x: Math.random() * this.config.width,
      y: Math.random() * this.config.height
    }));

    const linkCount = Math.min(nodeCount * 2, nodeCount * (nodeCount - 1) / 2);
    const links = Array.from({ length: linkCount }, (_, i) => {
      const source = Math.floor(Math.random() * nodeCount);
      let target = Math.floor(Math.random() * nodeCount);
      while (target === source) {
        target = Math.floor(Math.random() * nodeCount);
      }
      return {
        source: `node-${source}`,
        target: `node-${target}`,
        value: Math.random()
      };
    });

    return { nodes, links };
  }

  private generateHierarchyData(nodeCount: number) {
    const root = {
      id: 'root',
      name: 'Root',
      value: 100,
      children: []
    };

    let currentId = 1;
    const queue = [{ node: root, remainingNodes: nodeCount - 1, depth: 0 }];

    while (queue.length > 0 && currentId < nodeCount) {
      const { node, remainingNodes, depth } = queue.shift()!;

      if (remainingNodes <= 0 || depth >= 4) continue;

      const childCount = Math.min(
        remainingNodes,
        Math.floor(Math.random() * 5) + 2
      );

      for (let i = 0; i < childCount && currentId < nodeCount; i++) {
        const child = {
          id: `node-${currentId++}`,
          name: `Node ${currentId}`,
          value: Math.random() * 50,
          children: []
        };

        node.children.push(child);
        queue.push({
          node: child,
          remainingNodes: remainingNodes - childCount,
          depth: depth + 1
        });
      }
    }

    return root;
  }

  private generateTimeSeriesData(count: number) {
    const startDate = new Date('2020-01-01');
    const endDate = new Date('2023-12-31');
    const timeRange = endDate.getTime() - startDate.getTime();

    return Array.from({ length: count }, (_, i) => {
      const date = new Date(startDate.getTime() + (i / count) * timeRange);
      return {
        id: i,
        date,
        value: 50 + Math.sin(i * 0.1) * 20 + (Math.random() - 0.5) * 10,
        category: Math.floor(i / (count / 3))
      };
    });
  }

  public getPerformanceProfiler(): PerformanceProfiler {
    return this.performanceProfiler;
  }

  public getMemoryProfiler(): MemoryProfiler {
    return this.memoryProfiler;
  }

  public cleanup(): void {
    // Clean up all selections and timers
    d3.selectAll('*').interrupt();
    d3.selectAll('*').remove();

    // Clear global references
    if (this.dom) {
      this.dom.window.close();
    }

    // Reset mocked globals
    delete (global as any).document;
    delete (global as any).window;
    delete (global as any).navigator;
  }
}

export class PerformanceProfiler {
  private profiles: Map<string, { startTime: number; startMemory: number }> = new Map();
  private measurements: Map<string, Array<{ duration: number; memory: number }>> = new Map();

  startProfile(name: string): void {
    this.profiles.set(name, {
      startTime: performance.now(),
      startMemory: this.getMemoryUsage()
    });
  }

  endProfile(name: string): { duration: number; memoryDelta: number } {
    const profile = this.profiles.get(name);
    if (!profile) {
      throw new Error(`Profile '${name}' not found`);
    }

    const endTime = performance.now();
    const endMemory = this.getMemoryUsage();

    const result = {
      duration: endTime - profile.startTime,
      memoryDelta: endMemory - profile.startMemory
    };

    // Store measurement
    if (!this.measurements.has(name)) {
      this.measurements.set(name, []);
    }
    this.measurements.get(name)!.push({
      duration: result.duration,
      memory: result.memoryDelta
    });

    this.profiles.delete(name);
    return result;
  }

  getStats(name: string): {
    count: number;
    avgDuration: number;
    maxDuration: number;
    minDuration: number;
    avgMemory: number;
  } | null {
    const measurements = this.measurements.get(name);
    if (!measurements || measurements.length === 0) {
      return null;
    }

    const durations = measurements.map(m => m.duration);
    const memories = measurements.map(m => m.memory);

    return {
      count: measurements.length,
      avgDuration: durations.reduce((a, b) => a + b) / durations.length,
      maxDuration: Math.max(...durations),
      minDuration: Math.min(...durations),
      avgMemory: memories.reduce((a, b) => a + b) / memories.length
    };
  }

  private getMemoryUsage(): number {
    if (typeof process !== 'undefined' && process.memoryUsage) {
      return process.memoryUsage().heapUsed;
    }
    return 0;
  }

  reset(): void {
    this.profiles.clear();
    this.measurements.clear();
  }
}

export class MemoryProfiler {
  private snapshots: Array<{ name: string; usage: number; timestamp: number }> = [];

  takeSnapshot(name: string): void {
    this.snapshots.push({
      name,
      usage: this.getMemoryUsage(),
      timestamp: Date.now()
    });
  }

  compareSnapshots(baseline: string, comparison: string): number {
    const baselineSnapshot = this.snapshots.find(s => s.name === baseline);
    const comparisonSnapshot = this.snapshots.find(s => s.name === comparison);

    if (!baselineSnapshot || !comparisonSnapshot) {
      throw new Error('Snapshots not found');
    }

    return comparisonSnapshot.usage - baselineSnapshot.usage;
  }

  getMemoryTrend(): Array<{ name: string; usage: number; delta: number }> {
    return this.snapshots.map((snapshot, index) => ({
      name: snapshot.name,
      usage: snapshot.usage,
      delta: index > 0 ? snapshot.usage - this.snapshots[index - 1].usage : 0
    }));
  }

  detectLeaks(threshold: number = 10 * 1024 * 1024): Array<{ between: string; leak: number }> {
    const leaks = [];

    for (let i = 1; i < this.snapshots.length; i++) {
      const leak = this.snapshots[i].usage - this.snapshots[i - 1].usage;
      if (leak > threshold) {
        leaks.push({
          between: `${this.snapshots[i - 1].name} -> ${this.snapshots[i].name}`,
          leak
        });
      }
    }

    return leaks;
  }

  private getMemoryUsage(): number {
    if (typeof process !== 'undefined' && process.memoryUsage) {
      return process.memoryUsage().heapUsed;
    }
    return 0;
  }

  reset(): void {
    this.snapshots = [];
  }
}

// Export singleton instance for easy testing
export const d3TestEnv = new D3TestEnvironment();