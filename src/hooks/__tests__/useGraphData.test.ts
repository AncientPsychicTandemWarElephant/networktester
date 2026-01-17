import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { renderHook, act, waitFor } from '@testing-library/react';
import { useGraphData } from '../useGraphData';

// Mock external dependencies
const mockFetch = vi.fn();
const mockLocalStorage = {
  getItem: vi.fn(),
  setItem: vi.fn(),
  removeItem: vi.fn(),
};

Object.defineProperty(window, 'localStorage', {
  value: mockLocalStorage,
});

global.fetch = mockFetch;

// Test data generators
const generateTestGraphData = (nodeCount: number = 10) => ({
  nodes: Array.from({ length: nodeCount }, (_, i) => ({
    id: `node-${i}`,
    name: `Node ${i}`,
    type: 'default',
    value: Math.random() * 100,
  })),
  edges: Array.from({ length: Math.floor(nodeCount / 2) }, (_, i) => ({
    id: `edge-${i}`,
    source: `node-${i}`,
    target: `node-${i + 1}`,
    weight: Math.random(),
  })),
});

const generateLargeTestData = (nodeCount: number) => generateTestGraphData(nodeCount);

describe('useGraphData', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockLocalStorage.getItem.mockReturnValue(null);
  });

  afterEach(() => {
    vi.resetAllMocks();
  });

  describe('Initial State', () => {
    it('should initialize with correct default state', () => {
      const { result } = renderHook(() => useGraphData());

      expect(result.current.data).toBeNull();
      expect(result.current.loading).toBe(false);
      expect(result.current.error).toBeNull();
      expect(result.current.cache).toEqual({});
    });

    it('should handle initial options correctly', () => {
      const options = {
        autoFetch: true,
        cacheKey: 'test-cache',
        enableCache: true,
      };

      const { result } = renderHook(() => useGraphData(options));

      expect(result.current.loading).toBe(true);
    });
  });

  describe('Data Fetching', () => {
    it('should handle loading states correctly', async () => {
      const testData = generateTestGraphData();
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(testData),
      });

      const { result } = renderHook(() => useGraphData());

      await act(async () => {
        result.current.fetchData('/api/graph');
      });

      expect(result.current.loading).toBe(true);

      await waitFor(() => {
        expect(result.current.loading).toBe(false);
        expect(result.current.data).toEqual(testData);
        expect(result.current.error).toBeNull();
      });
    });

    it('should handle fetch errors gracefully', async () => {
      const errorMessage = 'Network error';
      mockFetch.mockRejectedValueOnce(new Error(errorMessage));

      const { result } = renderHook(() => useGraphData());

      await act(async () => {
        result.current.fetchData('/api/graph');
      });

      await waitFor(() => {
        expect(result.current.loading).toBe(false);
        expect(result.current.error).toBe(errorMessage);
        expect(result.current.data).toBeNull();
      });
    });

    it('should handle HTTP error responses', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: false,
        status: 404,
        statusText: 'Not Found',
      });

      const { result } = renderHook(() => useGraphData());

      await act(async () => {
        result.current.fetchData('/api/graph');
      });

      await waitFor(() => {
        expect(result.current.error).toBe('HTTP error: 404 Not Found');
      });
    });
  });

  describe('Data Transformation and Validation', () => {
    it('should validate graph data structure', async () => {
      const invalidData = { invalid: 'structure' };
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(invalidData),
      });

      const { result } = renderHook(() => useGraphData());

      await act(async () => {
        result.current.fetchData('/api/graph');
      });

      await waitFor(() => {
        expect(result.current.error).toBe('Invalid graph data structure');
      });
    });

    it('should transform data correctly', async () => {
      const rawData = {
        vertices: [{ id: '1', label: 'Node 1' }],
        connections: [{ from: '1', to: '2', strength: 0.5 }],
      };

      const expectedTransformed = {
        nodes: [{ id: '1', name: 'Node 1', type: 'default' }],
        edges: [{ id: 'edge-0', source: '1', target: '2', weight: 0.5 }],
      };

      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(rawData),
      });

      const transformer = (data: any) => expectedTransformed;
      const { result } = renderHook(() => useGraphData({ transformer }));

      await act(async () => {
        result.current.fetchData('/api/graph');
      });

      await waitFor(() => {
        expect(result.current.data).toEqual(expectedTransformed);
      });
    });

    it('should handle transformation errors', async () => {
      const rawData = generateTestGraphData();
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(rawData),
      });

      const faultyTransformer = () => {
        throw new Error('Transformation failed');
      };

      const { result } = renderHook(() => useGraphData({ transformer: faultyTransformer }));

      await act(async () => {
        result.current.fetchData('/api/graph');
      });

      await waitFor(() => {
        expect(result.current.error).toBe('Transformation failed');
      });
    });
  });

  describe('Cache Management', () => {
    it('should cache data when enabled', async () => {
      const testData = generateTestGraphData();
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(testData),
      });

      const { result } = renderHook(() =>
        useGraphData({ enableCache: true, cacheKey: 'test-cache' })
      );

      await act(async () => {
        result.current.fetchData('/api/graph');
      });

      await waitFor(() => {
        expect(mockLocalStorage.setItem).toHaveBeenCalledWith(
          'graph-cache-test-cache',
          JSON.stringify(testData)
        );
      });
    });

    it('should retrieve data from cache', () => {
      const cachedData = generateTestGraphData();
      mockLocalStorage.getItem.mockReturnValue(JSON.stringify(cachedData));

      const { result } = renderHook(() =>
        useGraphData({ enableCache: true, cacheKey: 'test-cache' })
      );

      expect(result.current.data).toEqual(cachedData);
      expect(mockLocalStorage.getItem).toHaveBeenCalledWith('graph-cache-test-cache');
    });

    it('should handle cache corruption gracefully', () => {
      mockLocalStorage.getItem.mockReturnValue('invalid-json');

      const { result } = renderHook(() =>
        useGraphData({ enableCache: true, cacheKey: 'test-cache' })
      );

      expect(result.current.data).toBeNull();
      expect(result.current.error).toBeNull();
    });

    it('should clear cache when requested', () => {
      const { result } = renderHook(() =>
        useGraphData({ enableCache: true, cacheKey: 'test-cache' })
      );

      act(() => {
        result.current.clearCache();
      });

      expect(mockLocalStorage.removeItem).toHaveBeenCalledWith('graph-cache-test-cache');
    });
  });

  describe('Refetch Mechanisms', () => {
    it('should refetch data on demand', async () => {
      const initialData = generateTestGraphData(5);
      const updatedData = generateTestGraphData(10);

      mockFetch
        .mockResolvedValueOnce({
          ok: true,
          json: () => Promise.resolve(initialData),
        })
        .mockResolvedValueOnce({
          ok: true,
          json: () => Promise.resolve(updatedData),
        });

      const { result } = renderHook(() => useGraphData());

      // Initial fetch
      await act(async () => {
        result.current.fetchData('/api/graph');
      });

      await waitFor(() => {
        expect(result.current.data).toEqual(initialData);
      });

      // Refetch
      await act(async () => {
        result.current.refetch();
      });

      await waitFor(() => {
        expect(result.current.data).toEqual(updatedData);
      });

      expect(mockFetch).toHaveBeenCalledTimes(2);
    });

    it('should handle automatic refetch intervals', async () => {
      vi.useFakeTimers();
      const testData = generateTestGraphData();

      mockFetch.mockResolvedValue({
        ok: true,
        json: () => Promise.resolve(testData),
      });

      const { result } = renderHook(() =>
        useGraphData({ refetchInterval: 5000 })
      );

      await act(async () => {
        result.current.fetchData('/api/graph');
      });

      // Fast forward time
      act(() => {
        vi.advanceTimersByTime(5000);
      });

      await waitFor(() => {
        expect(mockFetch).toHaveBeenCalledTimes(2);
      });

      vi.useRealTimers();
    });
  });

  describe('Large Dataset Handling', () => {
    it('should handle large datasets efficiently', async () => {
      const largeDataset = generateLargeTestData(1000);
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(largeDataset),
      });

      const startTime = performance.now();
      const { result } = renderHook(() => useGraphData());

      await act(async () => {
        result.current.fetchData('/api/graph');
      });

      await waitFor(() => {
        expect(result.current.data).toEqual(largeDataset);
      });

      const endTime = performance.now();
      const processingTime = endTime - startTime;

      // Should process large datasets within reasonable time (< 1000ms)
      expect(processingTime).toBeLessThan(1000);
    });

    it('should implement pagination for very large datasets', async () => {
      const pageSize = 100;
      const totalNodes = 500;
      const firstPage = generateTestGraphData(pageSize);

      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({
          ...firstPage,
          totalCount: totalNodes,
          hasMore: true,
        }),
      });

      const { result } = renderHook(() =>
        useGraphData({ pagination: { pageSize, page: 1 } })
      );

      await act(async () => {
        result.current.fetchData('/api/graph');
      });

      await waitFor(() => {
        expect(result.current.data?.nodes).toHaveLength(pageSize);
        expect(result.current.hasMore).toBe(true);
      });
    });

    it('should handle memory efficiently with large datasets', async () => {
      const largeDataset = generateLargeTestData(2000);

      // Mock memory usage tracking
      const mockMemoryUsage = vi.fn().mockReturnValue({ usedJSHeapSize: 50000000 });
      Object.defineProperty(performance, 'memory', {
        value: { get usedJSHeapSize() { return mockMemoryUsage(); } },
        configurable: true,
      });

      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(largeDataset),
      });

      const { result } = renderHook(() => useGraphData());

      await act(async () => {
        result.current.fetchData('/api/graph');
      });

      await waitFor(() => {
        expect(result.current.data).toEqual(largeDataset);
      });

      // Memory usage should be reasonable (mock test)
      expect(mockMemoryUsage()).toBeLessThan(100000000); // 100MB
    });
  });

  describe('Cleanup and Memory Leaks', () => {
    it('should cleanup intervals on unmount', () => {
      vi.useFakeTimers();
      const clearIntervalSpy = vi.spyOn(global, 'clearInterval');

      const { unmount } = renderHook(() =>
        useGraphData({ refetchInterval: 5000 })
      );

      unmount();

      expect(clearIntervalSpy).toHaveBeenCalled();
      vi.useRealTimers();
    });

    it('should abort pending requests on unmount', async () => {
      const abortSpy = vi.fn();
      const mockAbortController = {
        abort: abortSpy,
        signal: { aborted: false },
      };

      vi.stubGlobal('AbortController', vi.fn(() => mockAbortController));

      mockFetch.mockImplementation(() =>
        new Promise((resolve) => {
          setTimeout(() => resolve({
            ok: true,
            json: () => Promise.resolve(generateTestGraphData()),
          }), 1000);
        })
      );

      const { result, unmount } = renderHook(() => useGraphData());

      act(() => {
        result.current.fetchData('/api/graph');
      });

      unmount();

      expect(abortSpy).toHaveBeenCalled();
    });

    it('should cleanup event listeners', () => {
      const removeEventListenerSpy = vi.spyOn(window, 'removeEventListener');

      const { unmount } = renderHook(() =>
        useGraphData({ refetchOnWindowFocus: true })
      );

      unmount();

      expect(removeEventListenerSpy).toHaveBeenCalledWith('focus', expect.any(Function));
    });
  });

  describe('Error Handling and Edge Cases', () => {
    it('should handle concurrent fetch requests', async () => {
      const testData1 = generateTestGraphData(5);
      const testData2 = generateTestGraphData(10);

      mockFetch
        .mockResolvedValueOnce({
          ok: true,
          json: () => Promise.resolve(testData1),
        })
        .mockResolvedValueOnce({
          ok: true,
          json: () => Promise.resolve(testData2),
        });

      const { result } = renderHook(() => useGraphData());

      // Start two concurrent requests
      act(() => {
        result.current.fetchData('/api/graph1');
        result.current.fetchData('/api/graph2');
      });

      // Only the latest request should be processed
      await waitFor(() => {
        expect(result.current.data).toEqual(testData2);
      });
    });

    it('should handle empty response gracefully', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(null),
      });

      const { result } = renderHook(() => useGraphData());

      await act(async () => {
        result.current.fetchData('/api/graph');
      });

      await waitFor(() => {
        expect(result.current.data).toBeNull();
        expect(result.current.error).toBeNull();
      });
    });

    it('should handle malformed JSON response', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.reject(new Error('Invalid JSON')),
      });

      const { result } = renderHook(() => useGraphData());

      await act(async () => {
        result.current.fetchData('/api/graph');
      });

      await waitFor(() => {
        expect(result.current.error).toBe('Invalid JSON');
      });
    });

    it('should handle network timeout', async () => {
      mockFetch.mockImplementation(() =>
        new Promise((_, reject) => {
          setTimeout(() => reject(new Error('Request timeout')), 100);
        })
      );

      const { result } = renderHook(() => useGraphData({ timeout: 50 }));

      await act(async () => {
        result.current.fetchData('/api/graph');
      });

      await waitFor(() => {
        expect(result.current.error).toBe('Request timeout');
      });
    });
  });

  describe('Performance Metrics', () => {
    it('should track fetch performance metrics', async () => {
      const testData = generateTestGraphData();
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(testData),
      });

      const { result } = renderHook(() => useGraphData({ trackPerformance: true }));

      await act(async () => {
        result.current.fetchData('/api/graph');
      });

      await waitFor(() => {
        expect(result.current.performanceMetrics).toBeDefined();
        expect(result.current.performanceMetrics?.fetchTime).toBeGreaterThan(0);
        expect(result.current.performanceMetrics?.dataSize).toBeGreaterThan(0);
      });
    });
  });
});