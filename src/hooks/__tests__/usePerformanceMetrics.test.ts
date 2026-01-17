import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { renderHook, act, waitFor } from '@testing-library/react';
import { usePerformanceMetrics } from '../usePerformanceMetrics';

// Mock Performance API
const mockPerformanceObserver = vi.fn();
const mockPerformanceEntry = {
  name: 'test-metric',
  duration: 100,
  startTime: 1000,
  entryType: 'measure',
};

const mockPerformance = {
  now: vi.fn(() => Date.now()),
  mark: vi.fn(),
  measure: vi.fn(),
  clearMarks: vi.fn(),
  clearMeasures: vi.fn(),
  getEntriesByType: vi.fn(() => [mockPerformanceEntry]),
  getEntriesByName: vi.fn(() => [mockPerformanceEntry]),
  memory: {
    usedJSHeapSize: 50000000,
    totalJSHeapSize: 100000000,
    jsHeapSizeLimit: 2000000000,
  },
};

Object.defineProperty(global, 'performance', {
  value: mockPerformance,
  configurable: true,
});

Object.defineProperty(global, 'PerformanceObserver', {
  value: mockPerformanceObserver,
  configurable: true,
});

// Mock RequestIdleCallback
const mockRequestIdleCallback = vi.fn((callback) => {
  setTimeout(() => callback({ timeRemaining: () => 50 }), 0);
});

Object.defineProperty(global, 'requestIdleCallback', {
  value: mockRequestIdleCallback,
  configurable: true,
});

describe('usePerformanceMetrics', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockPerformance.now.mockReturnValue(1000);
  });

  afterEach(() => {
    vi.resetAllMocks();
  });

  describe('Initialization', () => {
    it('should initialize with default metrics', () => {
      const { result } = renderHook(() => usePerformanceMetrics());

      expect(result.current.metrics).toBeDefined();
      expect(result.current.metrics.renderTime).toBe(0);
      expect(result.current.metrics.memoryUsage).toBe(0);
      expect(result.current.isMonitoring).toBe(false);
    });

    it('should start monitoring automatically when enabled', () => {
      const { result } = renderHook(() =>
        usePerformanceMetrics({ autoStart: true })
      );

      expect(result.current.isMonitoring).toBe(true);
      expect(mockPerformanceObserver).toHaveBeenCalled();
    });

    it('should apply custom configuration', () => {
      const config = {
        sampleInterval: 500,
        memoryThreshold: 80,
        renderTimeThreshold: 16,
      };

      const { result } = renderHook(() => usePerformanceMetrics(config));

      expect(result.current.config).toEqual(expect.objectContaining(config));
    });
  });

  describe('Metrics Collection', () => {
    it('should collect render time metrics', async () => {
      const { result } = renderHook(() => usePerformanceMetrics());

      act(() => {
        result.current.startMeasurement('render');
      });

      // Simulate time passing
      mockPerformance.now.mockReturnValue(1050);

      act(() => {
        result.current.endMeasurement('render');
      });

      expect(mockPerformance.mark).toHaveBeenCalledWith('render-start');
      expect(mockPerformance.mark).toHaveBeenCalledWith('render-end');
      expect(mockPerformance.measure).toHaveBeenCalledWith(
        'render',
        'render-start',
        'render-end'
      );
    });

    it('should collect memory usage metrics', async () => {
      const { result } = renderHook(() => usePerformanceMetrics({ autoStart: true }));

      await waitFor(() => {
        expect(result.current.metrics.memoryUsage).toBeGreaterThan(0);
      });

      expect(result.current.metrics.memoryUsage).toBe(50); // 50MB from mock
    });

    it('should collect FPS metrics', async () => {
      let frameCallback: FrameRequestCallback;
      const mockRequestAnimationFrame = vi.fn((callback: FrameRequestCallback) => {
        frameCallback = callback;
        return 1;
      });

      Object.defineProperty(global, 'requestAnimationFrame', {
        value: mockRequestAnimationFrame,
        configurable: true,
      });

      const { result } = renderHook(() => usePerformanceMetrics({ trackFPS: true }));

      act(() => {
        result.current.startMonitoring();
      });

      // Simulate frame callback
      act(() => {
        frameCallback!(1000);
        frameCallback!(1016.67); // 60 FPS
      });

      await waitFor(() => {
        expect(result.current.metrics.fps).toBeCloseTo(60, 0);
      });
    });

    it('should track custom metrics', () => {
      const { result } = renderHook(() => usePerformanceMetrics());

      act(() => {
        result.current.recordCustomMetric('api-call', 150);
      });

      expect(result.current.metrics.customMetrics['api-call']).toBe(150);
    });

    it('should aggregate metrics over time', async () => {
      const { result } = renderHook(() => usePerformanceMetrics());

      // Record multiple measurements
      act(() => {
        result.current.recordCustomMetric('api-call', 100);
        result.current.recordCustomMetric('api-call', 200);
        result.current.recordCustomMetric('api-call', 150);
      });

      expect(result.current.getAggregatedMetrics('api-call')).toEqual({
        average: 150,
        min: 100,
        max: 200,
        count: 3,
        total: 450,
      });
    });
  });

  describe('Performance Thresholds and Alerts', () => {
    it('should trigger alerts when memory threshold is exceeded', async () => {
      const onAlert = vi.fn();
      mockPerformance.memory.usedJSHeapSize = 90000000; // 90MB

      const { result } = renderHook(() =>
        usePerformanceMetrics({
          memoryThreshold: 80, // 80MB threshold
          onAlert,
          autoStart: true,
        })
      );

      await waitFor(() => {
        expect(onAlert).toHaveBeenCalledWith({
          type: 'memory',
          value: 90,
          threshold: 80,
          message: 'Memory usage exceeded threshold',
        });
      });
    });

    it('should trigger alerts when render time threshold is exceeded', () => {
      const onAlert = vi.fn();
      const { result } = renderHook(() =>
        usePerformanceMetrics({
          renderTimeThreshold: 16,
          onAlert,
        })
      );

      act(() => {
        result.current.startMeasurement('render');
      });

      mockPerformance.now.mockReturnValue(1020); // 20ms render time

      act(() => {
        result.current.endMeasurement('render');
      });

      mockPerformance.getEntriesByName.mockReturnValue([
        { ...mockPerformanceEntry, duration: 20 }
      ]);

      expect(onAlert).toHaveBeenCalledWith({
        type: 'render',
        value: 20,
        threshold: 16,
        message: 'Render time exceeded threshold',
      });
    });

    it('should trigger alerts when FPS drops below threshold', async () => {
      const onAlert = vi.fn();
      let frameCallback: FrameRequestCallback;

      const mockRequestAnimationFrame = vi.fn((callback: FrameRequestCallback) => {
        frameCallback = callback;
        return 1;
      });

      Object.defineProperty(global, 'requestAnimationFrame', {
        value: mockRequestAnimationFrame,
        configurable: true,
      });

      const { result } = renderHook(() =>
        usePerformanceMetrics({
          fpsThreshold: 30,
          onAlert,
          trackFPS: true,
        })
      );

      act(() => {
        result.current.startMonitoring();
      });

      // Simulate low FPS (20 FPS)
      act(() => {
        frameCallback!(1000);
        frameCallback!(1050); // 20 FPS
      });

      await waitFor(() => {
        expect(onAlert).toHaveBeenCalledWith({
          type: 'fps',
          value: 20,
          threshold: 30,
          message: 'FPS dropped below threshold',
        });
      });
    });

    it('should provide performance suggestions', () => {
      const { result } = renderHook(() => usePerformanceMetrics());

      // Simulate high memory usage
      mockPerformance.memory.usedJSHeapSize = 150000000; // 150MB

      act(() => {
        result.current.updateMetrics();
      });

      const suggestions = result.current.getPerformanceSuggestions();

      expect(suggestions).toContain('Consider reducing memory usage');
      expect(suggestions.length).toBeGreaterThan(0);
    });
  });

  describe('Real-time Updates', () => {
    it('should update metrics at specified intervals', async () => {
      vi.useFakeTimers();
      const { result } = renderHook(() =>
        usePerformanceMetrics({
          sampleInterval: 1000,
          autoStart: true,
        })
      );

      const initialMemory = result.current.metrics.memoryUsage;

      // Change memory usage
      mockPerformance.memory.usedJSHeapSize = 60000000;

      act(() => {
        vi.advanceTimersByTime(1000);
      });

      await waitFor(() => {
        expect(result.current.metrics.memoryUsage).not.toBe(initialMemory);
      });

      vi.useRealTimers();
    });

    it('should batch metric updates for performance', async () => {
      const { result } = renderHook(() =>
        usePerformanceMetrics({ batchUpdates: true })
      );

      // Record multiple metrics rapidly
      act(() => {
        for (let i = 0; i < 10; i++) {
          result.current.recordCustomMetric(`metric-${i}`, i * 10);
        }
      });

      // Should batch updates and not cause excessive re-renders
      expect(Object.keys(result.current.metrics.customMetrics)).toHaveLength(10);
    });

    it('should handle performance observer entries', () => {
      const mockObserverCallback = vi.fn();
      const mockObserver = {
        observe: vi.fn(),
        disconnect: vi.fn(),
      };

      mockPerformanceObserver.mockImplementation((callback) => {
        mockObserverCallback.mockImplementation(callback);
        return mockObserver;
      });

      const { result } = renderHook(() => usePerformanceMetrics({ autoStart: true }));

      // Simulate performance observer callback
      const mockEntryList = {
        getEntries: () => [
          { name: 'paint', startTime: 100, duration: 10 },
          { name: 'layout', startTime: 110, duration: 5 },
        ],
      };

      act(() => {
        mockObserverCallback(mockEntryList, mockObserver);
      });

      expect(result.current.metrics.painTime).toBeDefined();
      expect(result.current.metrics.layoutTime).toBeDefined();
    });
  });

  describe('Memory Usage Tracking', () => {
    it('should track heap size changes', async () => {
      const { result } = renderHook(() =>
        usePerformanceMetrics({ trackMemoryLeaks: true })
      );

      // Initial measurement
      act(() => {
        result.current.startMemoryTracking();
      });

      // Simulate memory increase
      mockPerformance.memory.usedJSHeapSize = 70000000;

      act(() => {
        result.current.updateMetrics();
      });

      expect(result.current.metrics.memoryDelta).toBeGreaterThan(0);
    });

    it('should detect potential memory leaks', async () => {
      const onMemoryLeak = vi.fn();
      const { result } = renderHook(() =>
        usePerformanceMetrics({
          trackMemoryLeaks: true,
          onMemoryLeak,
          memoryLeakThreshold: 10, // 10MB increase
        })
      );

      // Simulate gradual memory increase
      mockPerformance.memory.usedJSHeapSize = 50000000;
      act(() => result.current.updateMetrics());

      mockPerformance.memory.usedJSHeapSize = 65000000; // 15MB increase
      act(() => result.current.updateMetrics());

      expect(onMemoryLeak).toHaveBeenCalledWith({
        previousUsage: 50,
        currentUsage: 65,
        delta: 15,
        threshold: 10,
      });
    });

    it('should track garbage collection events', () => {
      const { result } = renderHook(() =>
        usePerformanceMetrics({ trackGC: true })
      );

      // Mock GC performance entry
      const gcEntry = {
        name: 'gc',
        startTime: 1000,
        duration: 5,
        entryType: 'measure',
      };

      mockPerformance.getEntriesByType.mockReturnValue([gcEntry]);

      act(() => {
        result.current.updateMetrics();
      });

      expect(result.current.metrics.gcTime).toBe(5);
      expect(result.current.metrics.gcCount).toBe(1);
    });
  });

  describe('Cleanup and Memory Management', () => {
    it('should cleanup intervals on unmount', () => {
      vi.useFakeTimers();
      const clearIntervalSpy = vi.spyOn(global, 'clearInterval');

      const { unmount } = renderHook(() =>
        usePerformanceMetrics({ sampleInterval: 1000, autoStart: true })
      );

      unmount();

      expect(clearIntervalSpy).toHaveBeenCalled();
      vi.useRealTimers();
    });

    it('should disconnect performance observer on unmount', () => {
      const mockObserver = {
        observe: vi.fn(),
        disconnect: vi.fn(),
      };

      mockPerformanceObserver.mockReturnValue(mockObserver);

      const { unmount } = renderHook(() =>
        usePerformanceMetrics({ autoStart: true })
      );

      unmount();

      expect(mockObserver.disconnect).toHaveBeenCalled();
    });

    it('should clear performance marks and measures on cleanup', () => {
      const { result, unmount } = renderHook(() => usePerformanceMetrics());

      act(() => {
        result.current.startMeasurement('test');
        result.current.endMeasurement('test');
      });

      unmount();

      expect(mockPerformance.clearMarks).toHaveBeenCalled();
      expect(mockPerformance.clearMeasures).toHaveBeenCalled();
    });

    it('should cancel animation frame requests on unmount', () => {
      const cancelAnimationFrameSpy = vi.fn();
      Object.defineProperty(global, 'cancelAnimationFrame', {
        value: cancelAnimationFrameSpy,
        configurable: true,
      });

      const { unmount } = renderHook(() =>
        usePerformanceMetrics({ trackFPS: true, autoStart: true })
      );

      unmount();

      expect(cancelAnimationFrameSpy).toHaveBeenCalled();
    });
  });

  describe('Performance Optimization', () => {
    it('should debounce rapid metric updates', async () => {
      vi.useFakeTimers();
      const { result } = renderHook(() =>
        usePerformanceMetrics({ debounceInterval: 100 })
      );

      // Rapid updates
      act(() => {
        for (let i = 0; i < 5; i++) {
          result.current.recordCustomMetric('rapid-metric', i);
        }
      });

      // Should debounce updates
      act(() => {
        vi.advanceTimersByTime(50);
      });

      expect(result.current.metrics.customMetrics['rapid-metric']).toBe(0);

      act(() => {
        vi.advanceTimersByTime(100);
      });

      expect(result.current.metrics.customMetrics['rapid-metric']).toBe(4);
      vi.useRealTimers();
    });

    it('should use web workers for heavy computations', async () => {
      const mockWorker = {
        postMessage: vi.fn(),
        onmessage: null,
        terminate: vi.fn(),
      };

      Object.defineProperty(global, 'Worker', {
        value: vi.fn(() => mockWorker),
        configurable: true,
      });

      const { result } = renderHook(() =>
        usePerformanceMetrics({ useWebWorkers: true })
      );

      const heavyData = new Array(1000).fill(0).map((_, i) => ({ id: i, value: Math.random() }));

      act(() => {
        result.current.processDataAsync(heavyData);
      });

      expect(mockWorker.postMessage).toHaveBeenCalledWith(heavyData);
    });

    it('should sample metrics instead of collecting all data points', () => {
      const { result } = renderHook(() =>
        usePerformanceMetrics({ samplingRate: 0.1 }) // 10% sampling
      );

      // Record 100 metrics, should only keep ~10
      act(() => {
        for (let i = 0; i < 100; i++) {
          result.current.recordCustomMetric(`metric-${i}`, i);
        }
      });

      const recordedCount = Object.keys(result.current.metrics.customMetrics).length;
      expect(recordedCount).toBeLessThan(100);
      expect(recordedCount).toBeGreaterThan(0);
    });
  });

  describe('Error Handling', () => {
    it('should handle performance API unavailability gracefully', () => {
      // Mock missing performance API
      Object.defineProperty(global, 'performance', {
        value: undefined,
        configurable: true,
      });

      const { result } = renderHook(() => usePerformanceMetrics());

      expect(result.current.isSupported).toBe(false);
      expect(() => result.current.startMeasurement('test')).not.toThrow();
    });

    it('should handle observer creation failures', () => {
      mockPerformanceObserver.mockImplementation(() => {
        throw new Error('Observer not supported');
      });

      const { result } = renderHook(() =>
        usePerformanceMetrics({ autoStart: true })
      );

      expect(result.current.isMonitoring).toBe(false);
      expect(result.current.error).toBe('Observer not supported');
    });

    it('should handle memory API unavailability', () => {
      const performanceWithoutMemory = { ...mockPerformance };
      delete performanceWithoutMemory.memory;

      Object.defineProperty(global, 'performance', {
        value: performanceWithoutMemory,
        configurable: true,
      });

      const { result } = renderHook(() => usePerformanceMetrics());

      act(() => {
        result.current.updateMetrics();
      });

      expect(result.current.metrics.memoryUsage).toBe(0);
    });
  });

  describe('Integration and Compatibility', () => {
    it('should work with React Concurrent Mode', async () => {
      const { result, rerender } = renderHook(() =>
        usePerformanceMetrics({ autoStart: true })
      );

      // Simulate concurrent updates
      act(() => {
        result.current.recordCustomMetric('concurrent-1', 100);
      });

      rerender();

      act(() => {
        result.current.recordCustomMetric('concurrent-2', 200);
      });

      expect(result.current.metrics.customMetrics['concurrent-1']).toBe(100);
      expect(result.current.metrics.customMetrics['concurrent-2']).toBe(200);
    });

    it('should provide TypeScript-safe metric types', () => {
      const { result } = renderHook(() => usePerformanceMetrics());

      // TypeScript should enforce correct metric types
      expect(typeof result.current.metrics.renderTime).toBe('number');
      expect(typeof result.current.metrics.memoryUsage).toBe('number');
      expect(typeof result.current.metrics.fps).toBe('number');
      expect(typeof result.current.isMonitoring).toBe('boolean');
    });
  });
});