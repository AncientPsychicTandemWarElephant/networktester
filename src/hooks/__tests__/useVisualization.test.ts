import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { renderHook, act, waitFor } from '@testing-library/react';
import { useVisualization } from '../useVisualization';

// Mock D3.js
const mockD3 = {
  select: vi.fn(),
  selectAll: vi.fn(),
  scaleLinear: vi.fn(),
  scaleOrdinal: vi.fn(),
  scaleBand: vi.fn(),
  axisBottom: vi.fn(),
  axisLeft: vi.fn(),
  line: vi.fn(),
  area: vi.fn(),
  arc: vi.fn(),
  pie: vi.fn(),
  forceSimulation: vi.fn(),
  forceManyBody: vi.fn(),
  forceCenter: vi.fn(),
  forceLink: vi.fn(),
  zoom: vi.fn(),
  drag: vi.fn(),
  transition: vi.fn(),
  interpolate: vi.fn(),
  schemeCategory10: ['#1f77b4', '#ff7f0e', '#2ca02c'],
  extent: vi.fn(),
  max: vi.fn(),
  min: vi.fn(),
  range: vi.fn(),
  domain: vi.fn(),
};

// Mock D3 selection methods
const mockSelection = {
  append: vi.fn().mockReturnThis(),
  attr: vi.fn().mockReturnThis(),
  style: vi.fn().mockReturnThis(),
  text: vi.fn().mockReturnThis(),
  data: vi.fn().mockReturnThis(),
  enter: vi.fn().mockReturnThis(),
  exit: vi.fn().mockReturnThis(),
  remove: vi.fn().mockReturnThis(),
  merge: vi.fn().mockReturnThis(),
  transition: vi.fn().mockReturnThis(),
  duration: vi.fn().mockReturnThis(),
  ease: vi.fn().mockReturnThis(),
  on: vi.fn().mockReturnThis(),
  call: vi.fn().mockReturnThis(),
  selectAll: vi.fn().mockReturnThis(),
  select: vi.fn().mockReturnThis(),
  node: vi.fn(() => mockDOMElement),
  nodes: vi.fn(() => [mockDOMElement]),
  size: vi.fn(() => 1),
  empty: vi.fn(() => false),
};

const mockScale = {
  domain: vi.fn().mockReturnThis(),
  range: vi.fn().mockReturnThis(),
  bandwidth: vi.fn(() => 50),
  padding: vi.fn().mockReturnThis(),
  paddingInner: vi.fn().mockReturnThis(),
  paddingOuter: vi.fn().mockReturnThis(),
  copy: vi.fn().mockReturnThis(),
};

const mockAxis = {
  scale: vi.fn().mockReturnThis(),
  tickFormat: vi.fn().mockReturnThis(),
  tickSize: vi.fn().mockReturnThis(),
  ticks: vi.fn().mockReturnThis(),
};

const mockDOMElement = {
  getBoundingClientRect: vi.fn(() => ({ width: 800, height: 600, x: 0, y: 0 })),
  appendChild: vi.fn(),
  removeChild: vi.fn(),
  querySelector: vi.fn(),
  querySelectorAll: vi.fn(() => []),
  addEventListener: vi.fn(),
  removeEventListener: vi.fn(),
  setAttribute: vi.fn(),
  getAttribute: vi.fn(),
  style: {},
};

// Setup D3 mocks
mockD3.select.mockReturnValue(mockSelection);
mockD3.selectAll.mockReturnValue(mockSelection);
mockD3.scaleLinear.mockReturnValue(mockScale);
mockD3.scaleOrdinal.mockReturnValue(mockScale);
mockD3.scaleBand.mockReturnValue(mockScale);
mockD3.axisBottom.mockReturnValue(mockAxis);
mockD3.axisLeft.mockReturnValue(mockAxis);

// Mock Canvas API
const mockCanvas = {
  getContext: vi.fn(() => ({
    clearRect: vi.fn(),
    fillRect: vi.fn(),
    strokeRect: vi.fn(),
    beginPath: vi.fn(),
    moveTo: vi.fn(),
    lineTo: vi.fn(),
    arc: vi.fn(),
    fill: vi.fn(),
    stroke: vi.fn(),
    save: vi.fn(),
    restore: vi.fn(),
    translate: vi.fn(),
    scale: vi.fn(),
    rotate: vi.fn(),
    measureText: vi.fn(() => ({ width: 100 })),
    fillText: vi.fn(),
    strokeText: vi.fn(),
  })),
  width: 800,
  height: 600,
  toDataURL: vi.fn(() => 'data:image/png;base64,mock'),
  style: {},
};

Object.defineProperty(document, 'createElement', {
  value: vi.fn((tagName) => {
    if (tagName === 'canvas') return mockCanvas;
    return mockDOMElement;
  }),
});

// Mock requestAnimationFrame
Object.defineProperty(window, 'requestAnimationFrame', {
  value: vi.fn((callback) => setTimeout(callback, 16)),
});

// Mock ResizeObserver
const mockResizeObserver = vi.fn(() => ({
  observe: vi.fn(),
  unobserve: vi.fn(),
  disconnect: vi.fn(),
}));
Object.defineProperty(global, 'ResizeObserver', { value: mockResizeObserver });

vi.mock('d3', () => mockD3);

describe('useVisualization', () => {
  let containerRef: { current: HTMLElement };

  beforeEach(() => {
    vi.clearAllMocks();
    containerRef = { current: mockDOMElement as any };
  });

  afterEach(() => {
    vi.resetAllMocks();
  });

  describe('Initialization', () => {
    it('should initialize with default configuration', () => {
      const { result } = renderHook(() => useVisualization(containerRef));

      expect(result.current.config).toEqual(
        expect.objectContaining({
          width: 800,
          height: 600,
          margin: { top: 20, right: 20, bottom: 30, left: 40 },
          responsive: true,
          animation: true,
        })
      );
    });

    it('should apply custom configuration', () => {
      const customConfig = {
        width: 1000,
        height: 800,
        margin: { top: 50, right: 50, bottom: 50, left: 50 },
        theme: 'dark',
      };

      const { result } = renderHook(() =>
        useVisualization(containerRef, customConfig)
      );

      expect(result.current.config).toEqual(
        expect.objectContaining(customConfig)
      );
    });

    it('should setup SVG container', () => {
      renderHook(() => useVisualization(containerRef));

      expect(mockD3.select).toHaveBeenCalledWith(containerRef.current);
      expect(mockSelection.append).toHaveBeenCalledWith('svg');
    });

    it('should setup ResizeObserver for responsive design', () => {
      renderHook(() => useVisualization(containerRef, { responsive: true }));

      expect(mockResizeObserver).toHaveBeenCalled();
    });
  });

  describe('Chart Creation', () => {
    const sampleData = [
      { name: 'A', value: 10 },
      { name: 'B', value: 20 },
      { name: 'C', value: 30 },
    ];

    it('should create a bar chart', () => {
      const { result } = renderHook(() => useVisualization(containerRef));

      act(() => {
        result.current.createBarChart(sampleData, {
          xKey: 'name',
          yKey: 'value',
        });
      });

      expect(mockD3.scaleBand).toHaveBeenCalled();
      expect(mockD3.scaleLinear).toHaveBeenCalled();
      expect(mockSelection.selectAll).toHaveBeenCalledWith('.bar');
    });

    it('should create a line chart', () => {
      const timeSeriesData = [
        { date: new Date('2023-01-01'), value: 100 },
        { date: new Date('2023-01-02'), value: 120 },
        { date: new Date('2023-01-03'), value: 110 },
      ];

      const { result } = renderHook(() => useVisualization(containerRef));

      act(() => {
        result.current.createLineChart(timeSeriesData, {
          xKey: 'date',
          yKey: 'value',
        });
      });

      expect(mockD3.line).toHaveBeenCalled();
      expect(mockD3.scaleLinear).toHaveBeenCalled();
    });

    it('should create a pie chart', () => {
      const { result } = renderHook(() => useVisualization(containerRef));

      act(() => {
        result.current.createPieChart(sampleData, {
          valueKey: 'value',
          labelKey: 'name',
        });
      });

      expect(mockD3.pie).toHaveBeenCalled();
      expect(mockD3.arc).toHaveBeenCalled();
    });

    it('should create a scatter plot', () => {
      const scatterData = [
        { x: 10, y: 20 },
        { x: 30, y: 40 },
        { x: 50, y: 60 },
      ];

      const { result } = renderHook(() => useVisualization(containerRef));

      act(() => {
        result.current.createScatterPlot(scatterData, {
          xKey: 'x',
          yKey: 'y',
        });
      });

      expect(mockD3.scaleLinear).toHaveBeenCalledTimes(2); // For both x and y scales
      expect(mockSelection.selectAll).toHaveBeenCalledWith('.dot');
    });

    it('should create a force-directed graph', () => {
      const graphData = {
        nodes: [
          { id: 'A', group: 1 },
          { id: 'B', group: 2 },
        ],
        links: [
          { source: 'A', target: 'B', value: 1 },
        ],
      };

      const { result } = renderHook(() => useVisualization(containerRef));

      act(() => {
        result.current.createForceGraph(graphData);
      });

      expect(mockD3.forceSimulation).toHaveBeenCalled();
      expect(mockD3.forceManyBody).toHaveBeenCalled();
      expect(mockD3.forceCenter).toHaveBeenCalled();
      expect(mockD3.forceLink).toHaveBeenCalled();
    });
  });

  describe('D3.js Integration', () => {
    it('should handle D3 selections properly', () => {
      const { result } = renderHook(() => useVisualization(containerRef));

      act(() => {
        const selection = result.current.select('.test-element');
        expect(selection).toBe(mockSelection);
      });
    });

    it('should create and configure scales', () => {
      const { result } = renderHook(() => useVisualization(containerRef));

      act(() => {
        const scale = result.current.createScale('linear', [0, 100], [0, 800]);
        expect(mockD3.scaleLinear).toHaveBeenCalled();
        expect(scale).toBe(mockScale);
      });
    });

    it('should create axes', () => {
      const { result } = renderHook(() => useVisualization(containerRef));

      act(() => {
        const axis = result.current.createAxis('bottom', mockScale);
        expect(mockD3.axisBottom).toHaveBeenCalledWith(mockScale);
      });
    });

    it('should handle data binding', () => {
      const data = [1, 2, 3, 4, 5];
      const { result } = renderHook(() => useVisualization(containerRef));

      act(() => {
        result.current.bindData('.circle', data);
      });

      expect(mockSelection.data).toHaveBeenCalledWith(data);
      expect(mockSelection.enter).toHaveBeenCalled();
      expect(mockSelection.exit).toHaveBeenCalled();
    });

    it('should handle transitions', () => {
      const { result } = renderHook(() => useVisualization(containerRef));

      act(() => {
        result.current.animateTransition(mockSelection, { duration: 1000 });
      });

      expect(mockSelection.transition).toHaveBeenCalled();
      expect(mockSelection.duration).toHaveBeenCalledWith(1000);
    });
  });

  describe('Responsive Design', () => {
    it('should update dimensions on resize', async () => {
      const mockObserverCallback = vi.fn();
      mockResizeObserver.mockImplementation((callback) => {
        mockObserverCallback.mockImplementation(callback);
        return {
          observe: vi.fn(),
          unobserve: vi.fn(),
          disconnect: vi.fn(),
        };
      });

      const { result } = renderHook(() =>
        useVisualization(containerRef, { responsive: true })
      );

      // Simulate resize
      const resizeEntries = [{
        target: containerRef.current,
        contentRect: { width: 1200, height: 800 },
      }];

      await act(async () => {
        mockObserverCallback(resizeEntries);
      });

      await waitFor(() => {
        expect(result.current.dimensions.width).toBe(1200);
        expect(result.current.dimensions.height).toBe(800);
      });
    });

    it('should maintain aspect ratio', () => {
      const { result } = renderHook(() =>
        useVisualization(containerRef, {
          responsive: true,
          aspectRatio: 16/9
        })
      );

      act(() => {
        result.current.updateDimensions(1600, 800);
      });

      expect(result.current.dimensions.width).toBe(1600);
      expect(result.current.dimensions.height).toBe(900); // Adjusted for aspect ratio
    });

    it('should handle mobile breakpoints', () => {
      const { result } = renderHook(() =>
        useVisualization(containerRef, { responsive: true })
      );

      act(() => {
        result.current.updateDimensions(320, 568); // Mobile dimensions
      });

      expect(result.current.isMobile).toBe(true);
      expect(result.current.config.margin).toEqual({ top: 10, right: 10, bottom: 20, left: 30 });
    });

    it('should adapt font sizes for different screen sizes', () => {
      const { result } = renderHook(() =>
        useVisualization(containerRef, { responsive: true })
      );

      act(() => {
        result.current.updateDimensions(1920, 1080); // Large screen
      });

      expect(result.current.getFontSize('title')).toBe('18px');

      act(() => {
        result.current.updateDimensions(320, 568); // Mobile
      });

      expect(result.current.getFontSize('title')).toBe('14px');
    });
  });

  describe('Animation and Transitions', () => {
    it('should create smooth transitions', () => {
      const { result } = renderHook(() => useVisualization(containerRef));

      act(() => {
        result.current.animateElements('.bar', {
          duration: 500,
          delay: (d: any, i: number) => i * 50,
          ease: 'ease-in-out',
        });
      });

      expect(mockSelection.transition).toHaveBeenCalled();
      expect(mockSelection.duration).toHaveBeenCalledWith(500);
    });

    it('should handle enter/exit animations', () => {
      const data = [1, 2, 3];
      const { result } = renderHook(() => useVisualization(containerRef));

      act(() => {
        result.current.animateDataUpdate('.circle', data, {
          enterDuration: 300,
          exitDuration: 200,
        });
      });

      expect(mockSelection.enter).toHaveBeenCalled();
      expect(mockSelection.exit).toHaveBeenCalled();
    });

    it('should support custom easing functions', () => {
      const { result } = renderHook(() => useVisualization(containerRef));

      act(() => {
        result.current.animateTransition(mockSelection, {
          duration: 1000,
          ease: 'bounce',
        });
      });

      expect(mockSelection.ease).toHaveBeenCalled();
    });

    it('should handle animation chaining', async () => {
      const { result } = renderHook(() => useVisualization(containerRef));

      const promise = act(async () => {
        await result.current.chainAnimations([
          () => result.current.animateTransition(mockSelection, { duration: 300 }),
          () => result.current.animateTransition(mockSelection, { duration: 200 }),
        ]);
      });

      await expect(promise).resolves.toBeUndefined();
    });

    it('should respect reduced motion preferences', () => {
      // Mock reduced motion preference
      Object.defineProperty(window, 'matchMedia', {
        value: vi.fn(() => ({
          matches: true, // prefers-reduced-motion
          addEventListener: vi.fn(),
          removeEventListener: vi.fn(),
        })),
      });

      const { result } = renderHook(() => useVisualization(containerRef));

      act(() => {
        result.current.animateTransition(mockSelection, { duration: 1000 });
      });

      // Should use minimal or no animation
      expect(mockSelection.duration).toHaveBeenCalledWith(0);
    });
  });

  describe('Interactivity', () => {
    it('should handle mouse events', () => {
      const onMouseOver = vi.fn();
      const onMouseOut = vi.fn();
      const onClick = vi.fn();

      const { result } = renderHook(() => useVisualization(containerRef));

      act(() => {
        result.current.addInteractivity('.bar', {
          mouseover: onMouseOver,
          mouseout: onMouseOut,
          click: onClick,
        });
      });

      expect(mockSelection.on).toHaveBeenCalledWith('mouseover', onMouseOver);
      expect(mockSelection.on).toHaveBeenCalledWith('mouseout', onMouseOut);
      expect(mockSelection.on).toHaveBeenCalledWith('click', onClick);
    });

    it('should implement tooltip functionality', () => {
      const { result } = renderHook(() => useVisualization(containerRef));

      act(() => {
        result.current.showTooltip('Test content', { x: 100, y: 200 });
      });

      expect(result.current.tooltip.visible).toBe(true);
      expect(result.current.tooltip.content).toBe('Test content');
      expect(result.current.tooltip.position).toEqual({ x: 100, y: 200 });
    });

    it('should handle zoom and pan', () => {
      const { result } = renderHook(() => useVisualization(containerRef));

      act(() => {
        result.current.enableZoom({
          scaleExtent: [0.5, 5],
          translateExtent: [[0, 0], [800, 600]],
        });
      });

      expect(mockD3.zoom).toHaveBeenCalled();
      expect(mockSelection.call).toHaveBeenCalled();
    });

    it('should implement drag functionality', () => {
      const onDragStart = vi.fn();
      const onDrag = vi.fn();
      const onDragEnd = vi.fn();

      const { result } = renderHook(() => useVisualization(containerRef));

      act(() => {
        result.current.enableDrag('.node', {
          start: onDragStart,
          drag: onDrag,
          end: onDragEnd,
        });
      });

      expect(mockD3.drag).toHaveBeenCalled();
    });

    it('should handle brush selection', () => {
      const onBrushStart = vi.fn();
      const onBrush = vi.fn();
      const onBrushEnd = vi.fn();

      const { result } = renderHook(() => useVisualization(containerRef));

      act(() => {
        result.current.enableBrush({
          start: onBrushStart,
          brush: onBrush,
          end: onBrushEnd,
        });
      });

      expect(mockSelection.call).toHaveBeenCalled();
    });
  });

  describe('Performance Optimization', () => {
    it('should handle large datasets efficiently', () => {
      const largeDataset = Array.from({ length: 10000 }, (_, i) => ({
        id: i,
        value: Math.random() * 100,
      }));

      const { result } = renderHook(() => useVisualization(containerRef));

      const startTime = performance.now();

      act(() => {
        result.current.renderLargeDataset(largeDataset, {
          virtualization: true,
          batchSize: 1000,
        });
      });

      const endTime = performance.now();
      const renderTime = endTime - startTime;

      expect(renderTime).toBeLessThan(1000); // Should render within 1 second
      expect(result.current.isVirtualized).toBe(true);
    });

    it('should implement canvas fallback for performance', () => {
      const { result } = renderHook(() =>
        useVisualization(containerRef, { useCanvas: true })
      );

      expect(result.current.renderer).toBe('canvas');
      expect(document.createElement).toHaveBeenCalledWith('canvas');
    });

    it('should debounce resize events', async () => {
      vi.useFakeTimers();
      const { result } = renderHook(() =>
        useVisualization(containerRef, { responsive: true })
      );

      const resizeHandler = vi.fn();
      result.current.onResize = resizeHandler;

      // Trigger multiple resize events
      act(() => {
        for (let i = 0; i < 5; i++) {
          result.current.handleResize();
        }
      });

      act(() => {
        vi.advanceTimersByTime(300); // Debounce delay
      });

      expect(resizeHandler).toHaveBeenCalledTimes(1);
      vi.useRealTimers();
    });

    it('should implement data sampling for performance', () => {
      const largeDataset = Array.from({ length: 50000 }, (_, i) => ({ x: i, y: Math.random() }));
      const { result } = renderHook(() => useVisualization(containerRef));

      act(() => {
        const sampledData = result.current.sampleData(largeDataset, 1000);
        expect(sampledData.length).toBe(1000);
      });
    });

    it('should use requestAnimationFrame for smooth animations', () => {
      const { result } = renderHook(() => useVisualization(containerRef));

      act(() => {
        result.current.startAnimation(() => {
          // Animation callback
        });
      });

      expect(window.requestAnimationFrame).toHaveBeenCalled();
    });
  });

  describe('Accessibility', () => {
    it('should add ARIA labels', () => {
      const { result } = renderHook(() => useVisualization(containerRef));

      act(() => {
        result.current.makeAccessible({
          title: 'Sales Chart',
          description: 'Monthly sales data for 2023',
        });
      });

      expect(mockSelection.attr).toHaveBeenCalledWith('aria-label', 'Sales Chart');
      expect(mockSelection.attr).toHaveBeenCalledWith('role', 'img');
    });

    it('should provide keyboard navigation', () => {
      const { result } = renderHook(() => useVisualization(containerRef));

      act(() => {
        result.current.enableKeyboardNavigation();
      });

      expect(mockSelection.attr).toHaveBeenCalledWith('tabindex', '0');
      expect(mockSelection.on).toHaveBeenCalledWith('keydown', expect.any(Function));
    });

    it('should generate text descriptions for screen readers', () => {
      const data = [
        { name: 'A', value: 10 },
        { name: 'B', value: 20 },
        { name: 'C', value: 30 },
      ];

      const { result } = renderHook(() => useVisualization(containerRef));

      act(() => {
        const description = result.current.generateTextDescription(data, 'bar');
        expect(description).toContain('Bar chart with 3 data points');
        expect(description).toContain('highest value is 30');
        expect(description).toContain('lowest value is 10');
      });
    });

    it('should support high contrast mode', () => {
      const { result } = renderHook(() =>
        useVisualization(containerRef, { highContrast: true })
      );

      expect(result.current.colorScheme).toEqual([
        '#000000', '#FFFFFF', '#FF0000', '#00FF00', '#0000FF'
      ]);
    });
  });

  describe('Error Handling', () => {
    it('should handle invalid data gracefully', () => {
      const invalidData = null;
      const { result } = renderHook(() => useVisualization(containerRef));

      act(() => {
        expect(() => result.current.createBarChart(invalidData as any)).not.toThrow();
      });

      expect(result.current.error).toBe('Invalid data provided');
    });

    it('should handle missing container', () => {
      const { result } = renderHook(() => useVisualization({ current: null }));

      expect(result.current.error).toBe('Container element not found');
    });

    it('should handle D3 selection errors', () => {
      mockD3.select.mockImplementation(() => {
        throw new Error('Selection failed');
      });

      const { result } = renderHook(() => useVisualization(containerRef));

      expect(result.current.error).toBe('Selection failed');
    });

    it('should provide error recovery mechanisms', () => {
      const { result } = renderHook(() => useVisualization(containerRef));

      act(() => {
        result.current.setError('Test error');
      });

      expect(result.current.error).toBe('Test error');

      act(() => {
        result.current.clearError();
      });

      expect(result.current.error).toBeNull();
    });
  });

  describe('Cleanup and Memory Management', () => {
    it('should cleanup event listeners on unmount', () => {
      const { unmount } = renderHook(() => useVisualization(containerRef));

      unmount();

      expect(mockDOMElement.removeEventListener).toHaveBeenCalled();
    });

    it('should disconnect ResizeObserver on unmount', () => {
      const mockObserver = {
        observe: vi.fn(),
        unobserve: vi.fn(),
        disconnect: vi.fn(),
      };
      mockResizeObserver.mockReturnValue(mockObserver);

      const { unmount } = renderHook(() =>
        useVisualization(containerRef, { responsive: true })
      );

      unmount();

      expect(mockObserver.disconnect).toHaveBeenCalled();
    });

    it('should cancel pending animations on unmount', () => {
      const cancelAnimationFrameSpy = vi.fn();
      Object.defineProperty(window, 'cancelAnimationFrame', {
        value: cancelAnimationFrameSpy,
      });

      const { result, unmount } = renderHook(() => useVisualization(containerRef));

      act(() => {
        result.current.startAnimation(() => {});
      });

      unmount();

      expect(cancelAnimationFrameSpy).toHaveBeenCalled();
    });

    it('should cleanup D3 force simulations', () => {
      const mockSimulation = {
        stop: vi.fn(),
        nodes: vi.fn().mockReturnThis(),
        force: vi.fn().mockReturnThis(),
      };
      mockD3.forceSimulation.mockReturnValue(mockSimulation);

      const { result, unmount } = renderHook(() => useVisualization(containerRef));

      act(() => {
        result.current.createForceGraph({ nodes: [], links: [] });
      });

      unmount();

      expect(mockSimulation.stop).toHaveBeenCalled();
    });
  });

  describe('Theme and Styling', () => {
    it('should apply theme colors', () => {
      const darkTheme = {
        background: '#1a1a1a',
        text: '#ffffff',
        primary: '#3b82f6',
        secondary: '#10b981',
      };

      const { result } = renderHook(() =>
        useVisualization(containerRef, { theme: darkTheme })
      );

      expect(result.current.theme).toEqual(darkTheme);
    });

    it('should generate color palettes', () => {
      const { result } = renderHook(() => useVisualization(containerRef));

      act(() => {
        const colors = result.current.generateColorPalette(5, 'categorical');
        expect(colors).toHaveLength(5);
        expect(colors[0]).toMatch(/^#[0-9a-fA-F]{6}$/);
      });
    });

    it('should handle custom CSS classes', () => {
      const { result } = renderHook(() =>
        useVisualization(containerRef, { cssClass: 'custom-chart' })
      );

      expect(mockSelection.attr).toHaveBeenCalledWith('class', 'custom-chart');
    });
  });
});