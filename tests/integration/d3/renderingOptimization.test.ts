import * as d3 from 'd3';
import { JSDOM } from 'jsdom';

describe('D3 Rendering Optimization Integration', () => {
  let dom: JSDOM;
  let document: Document;
  let window: Window;
  let container: HTMLElement;

  const PERFORMANCE_THRESHOLD = {
    RENDER_TIME: 100, // 100ms for initial render
    UPDATE_TIME: 50,  // 50ms for updates
    MEMORY_LEAK: 20 * 1024 * 1024, // 20MB
    FRAME_TIME: 16.67, // Target 60fps
    LARGE_DATASET_SIZE: 10000
  };

  beforeAll(() => {
    // Setup JSDOM with Canvas support
    dom = new JSDOM('<!DOCTYPE html><html><body></body></html>', {
      pretendToBeVisual: true,
      resources: 'usable'
    });

    document = dom.window.document;
    window = dom.window as any;

    // Mock Canvas API for testing
    global.HTMLCanvasElement = window.HTMLCanvasElement;
    global.CanvasRenderingContext2D = window.CanvasRenderingContext2D;

    // Mock requestAnimationFrame for consistent testing
    let animationId = 0;
    global.requestAnimationFrame = jest.fn((callback: FrameRequestCallback) => {
      setTimeout(() => callback(performance.now()), 16);
      return ++animationId;
    });

    global.cancelAnimationFrame = jest.fn();
  });

  beforeEach(() => {
    container = document.createElement('div');
    container.style.width = '1200px';
    container.style.height = '800px';
    document.body.appendChild(container);

    jest.clearAllMocks();
  });

  afterEach(() => {
    if (container && container.parentNode) {
      container.parentNode.removeChild(container);
    }

    // Clean up any D3 selections and timers
    d3.selectAll('*').interrupt();
    d3.selectAll('*').remove();
  });

  afterAll(() => {
    dom.window.close();
  });

  describe('SVG Rendering Performance', () => {
    it('should render large datasets efficiently with SVG', () => {
      const startTime = performance.now();
      const dataSize = 5000;

      const svg = d3.select(container)
        .append('svg')
        .attr('width', 1200)
        .attr('height', 800);

      const data = generateLargeDataset(dataSize);

      // Test batch rendering
      const circles = svg.selectAll('.data-point')
        .data(data)
        .enter()
        .append('circle')
        .attr('class', 'data-point')
        .attr('cx', d => d.x)
        .attr('cy', d => d.y)
        .attr('r', d => d.radius)
        .style('fill', d => d.color)
        .style('opacity', 0.7);

      const renderTime = performance.now() - startTime;

      expect(circles.size()).toBe(dataSize);
      expect(renderTime).toBeLessThan(PERFORMANCE_THRESHOLD.RENDER_TIME * 2); // Allow extra time for large dataset

      // Test update performance
      const updateStartTime = performance.now();

      circles
        .transition()
        .duration(0) // Immediate update for testing
        .attr('r', d => d.radius * 1.5)
        .style('fill', d => d3.interpolateWarm(Math.random()));

      const updateTime = performance.now() - updateStartTime;
      expect(updateTime).toBeLessThan(PERFORMANCE_THRESHOLD.UPDATE_TIME);
    });

    it('should optimize SVG rendering with viewport clipping', () => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 800)
        .attr('height', 600);

      // Create large dataset that extends beyond viewport
      const allData = Array.from({ length: 10000 }, (_, i) => ({
        id: i,
        x: Math.random() * 2000 - 500, // Can be outside viewport
        y: Math.random() * 1500 - 300,
        radius: 2 + Math.random() * 5,
        color: d3.interpolateSpectral(Math.random())
      }));

      // Define viewport bounds
      const viewportBounds = { minX: 0, maxX: 800, minY: 0, maxY: 600 };

      // Filter data to only render visible elements
      const visibleData = allData.filter(d =>
        d.x >= viewportBounds.minX - d.radius &&
        d.x <= viewportBounds.maxX + d.radius &&
        d.y >= viewportBounds.minY - d.radius &&
        d.y <= viewportBounds.maxY + d.radius
      );

      const startTime = performance.now();

      const circles = svg.selectAll('.visible-point')
        .data(visibleData)
        .enter()
        .append('circle')
        .attr('class', 'visible-point')
        .attr('cx', d => d.x)
        .attr('cy', d => d.y)
        .attr('r', d => d.radius)
        .style('fill', d => d.color);

      const renderTime = performance.now() - startTime;

      expect(visibleData.length).toBeLessThan(allData.length);
      expect(circles.size()).toBe(visibleData.length);
      expect(renderTime).toBeLessThan(PERFORMANCE_THRESHOLD.RENDER_TIME);
    });

    it('should handle efficient path rendering for complex shapes', () => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 800)
        .attr('height', 600);

      const pathData = generateComplexPathData(1000); // 1000 points per path
      const pathCount = 50;

      const line = d3.line<{x: number, y: number}>()
        .x(d => d.x)
        .y(d => d.y)
        .curve(d3.curveCardinal);

      const startTime = performance.now();

      const paths = svg.selectAll('.complex-path')
        .data(Array.from({ length: pathCount }, (_, i) => ({
          id: i,
          data: pathData.map(p => ({
            x: p.x + (i % 5) * 150,
            y: p.y + Math.floor(i / 5) * 100
          }))
        })))
        .enter()
        .append('path')
        .attr('class', 'complex-path')
        .datum(d => d.data)
        .attr('d', line)
        .style('fill', 'none')
        .style('stroke', (d, i) => d3.schemeCategory10[i % 10])
        .style('stroke-width', 1);

      const renderTime = performance.now() - startTime;

      expect(paths.size()).toBe(pathCount);
      expect(renderTime).toBeLessThan(PERFORMANCE_THRESHOLD.RENDER_TIME * 3); // Complex paths take longer
    });

    it('should optimize text rendering for labels', () => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 1000)
        .attr('height', 700);

      const labelData = Array.from({ length: 500 }, (_, i) => ({
        id: i,
        x: (i % 25) * 40,
        y: Math.floor(i / 25) * 35,
        text: `Label ${i}`,
        fontSize: 8 + Math.random() * 6
      }));

      const startTime = performance.now();

      // Use text-rendering optimization
      const labels = svg.selectAll('.optimized-label')
        .data(labelData)
        .enter()
        .append('text')
        .attr('class', 'optimized-label')
        .attr('x', d => d.x)
        .attr('y', d => d.y)
        .style('font-size', d => `${d.fontSize}px`)
        .style('font-family', 'Arial, sans-serif')
        .style('text-rendering', 'optimizeSpeed') // Optimize for speed over quality
        .text(d => d.text);

      const renderTime = performance.now() - startTime;

      expect(labels.size()).toBe(labelData.length);
      expect(renderTime).toBeLessThan(PERFORMANCE_THRESHOLD.RENDER_TIME);

      // Test text update performance
      const updateStartTime = performance.now();

      labels.text(d => `Updated ${d.id}`);

      const updateTime = performance.now() - updateStartTime;
      expect(updateTime).toBeLessThan(PERFORMANCE_THRESHOLD.UPDATE_TIME);
    });
  });

  describe('Canvas Rendering Performance', () => {
    it('should efficiently render large datasets on Canvas', () => {
      const canvas = d3.select(container)
        .append('canvas')
        .attr('width', 1200)
        .attr('height', 800);

      const context = canvas.node().getContext('2d');
      const data = generateLargeDataset(PERFORMANCE_THRESHOLD.LARGE_DATASET_SIZE);

      const startTime = performance.now();

      // Batch canvas operations
      context.save();

      data.forEach(d => {
        context.beginPath();
        context.arc(d.x, d.y, d.radius, 0, 2 * Math.PI);
        context.fillStyle = d.color;
        context.globalAlpha = 0.7;
        context.fill();
      });

      context.restore();

      const renderTime = performance.now() - startTime;

      expect(renderTime).toBeLessThan(PERFORMANCE_THRESHOLD.RENDER_TIME * 5); // Canvas can handle larger datasets
      expect(data.length).toBe(PERFORMANCE_THRESHOLD.LARGE_DATASET_SIZE);
    });

    it('should implement efficient canvas update strategies', () => {
      const canvasWidth = 800;
      const canvasHeight = 600;

      const canvas = d3.select(container)
        .append('canvas')
        .attr('width', canvasWidth)
        .attr('height', canvasHeight);

      const context = canvas.node().getContext('2d');
      const data = generateLargeDataset(5000);

      // Test dirty region updates
      const updateRegions = [
        { x: 0, y: 0, width: 200, height: 200 },
        { x: 300, y: 200, width: 150, height: 150 },
        { x: 500, y: 400, width: 180, height: 120 }
      ];

      const startTime = performance.now();

      updateRegions.forEach(region => {
        // Clear only the dirty region
        context.clearRect(region.x, region.y, region.width, region.height);

        // Re-render only points in the dirty region
        const regionData = data.filter(d =>
          d.x >= region.x && d.x <= region.x + region.width &&
          d.y >= region.y && d.y <= region.y + region.height
        );

        regionData.forEach(d => {
          context.beginPath();
          context.arc(d.x, d.y, d.radius, 0, 2 * Math.PI);
          context.fillStyle = d.color;
          context.fill();
        });
      });

      const updateTime = performance.now() - startTime;

      expect(updateTime).toBeLessThan(PERFORMANCE_THRESHOLD.UPDATE_TIME);
    });

    it('should handle canvas animation optimization', (done) => {
      const canvas = d3.select(container)
        .append('canvas')
        .attr('width', 600)
        .attr('height', 400);

      const context = canvas.node().getContext('2d');
      const particles = Array.from({ length: 200 }, () => ({
        x: Math.random() * 600,
        y: Math.random() * 400,
        vx: (Math.random() - 0.5) * 4,
        vy: (Math.random() - 0.5) * 4,
        radius: 2 + Math.random() * 4,
        color: d3.interpolateRainbow(Math.random())
      }));

      let frameCount = 0;
      const maxFrames = 60; // Test for 1 second at 60fps
      const frameTimes: number[] = [];

      const animate = (timestamp: number) => {
        const frameStart = performance.now();

        // Clear canvas efficiently
        context.clearRect(0, 0, 600, 400);

        // Update and render particles
        context.save();
        particles.forEach(particle => {
          // Update position
          particle.x += particle.vx;
          particle.y += particle.vy;

          // Bounce off edges
          if (particle.x <= 0 || particle.x >= 600) particle.vx *= -1;
          if (particle.y <= 0 || particle.y >= 400) particle.vy *= -1;

          // Render particle
          context.beginPath();
          context.arc(particle.x, particle.y, particle.radius, 0, 2 * Math.PI);
          context.fillStyle = particle.color;
          context.fill();
        });
        context.restore();

        const frameTime = performance.now() - frameStart;
        frameTimes.push(frameTime);
        frameCount++;

        if (frameCount < maxFrames) {
          requestAnimationFrame(animate);
        } else {
          const avgFrameTime = frameTimes.reduce((a, b) => a + b) / frameTimes.length;
          expect(avgFrameTime).toBeLessThan(PERFORMANCE_THRESHOLD.FRAME_TIME);

          // Check frame time consistency
          const frameTimeVariance = frameTimes.reduce((sum, time) => {
            return sum + Math.pow(time - avgFrameTime, 2);
          }, 0) / frameTimes.length;

          expect(Math.sqrt(frameTimeVariance)).toBeLessThan(5); // Low variance indicates smooth animation

          done();
        }
      };

      requestAnimationFrame(animate);
    });

    it('should optimize canvas drawing operations', () => {
      const canvas = d3.select(container)
        .append('canvas')
        .attr('width', 800)
        .attr('height', 600);

      const context = canvas.node().getContext('2d');
      const data = generateLargeDataset(3000);

      // Test different optimization strategies
      const strategies = [
        {
          name: 'batch-operations',
          render: (data: any[]) => {
            context.save();

            // Group by color for batch rendering
            const colorGroups = d3.group(data, d => d.color);

            colorGroups.forEach((points, color) => {
              context.fillStyle = color;
              context.beginPath();

              points.forEach(point => {
                context.moveTo(point.x + point.radius, point.y);
                context.arc(point.x, point.y, point.radius, 0, 2 * Math.PI);
              });

              context.fill();
            });

            context.restore();
          }
        },
        {
          name: 'individual-operations',
          render: (data: any[]) => {
            data.forEach(d => {
              context.beginPath();
              context.arc(d.x, d.y, d.radius, 0, 2 * Math.PI);
              context.fillStyle = d.color;
              context.fill();
            });
          }
        }
      ];

      const results: { [key: string]: number } = {};

      strategies.forEach(strategy => {
        context.clearRect(0, 0, 800, 600);
        const startTime = performance.now();

        strategy.render(data);

        results[strategy.name] = performance.now() - startTime;
      });

      // Batch operations should be faster
      expect(results['batch-operations']).toBeLessThan(results['individual-operations']);
      expect(results['batch-operations']).toBeLessThan(PERFORMANCE_THRESHOLD.RENDER_TIME);
    });
  });

  describe('Memory Management and Optimization', () => {
    it('should prevent memory leaks in long-running visualizations', async () => {
      const initialMemory = getMemoryUsage();
      const iterations = 10;

      for (let i = 0; i < iterations; i++) {
        const svg = d3.select(container)
          .append('svg')
          .attr('width', 600)
          .attr('height', 400);

        const data = generateLargeDataset(2000);

        const circles = svg.selectAll('.temp-circle')
          .data(data)
          .enter()
          .append('circle')
          .attr('class', 'temp-circle')
          .attr('cx', d => d.x)
          .attr('cy', d => d.y)
          .attr('r', d => d.radius)
          .style('fill', d => d.color);

        // Animate and then remove
        circles.transition()
          .duration(100)
          .attr('r', d => d.radius * 2)
          .on('end', function() {
            d3.select(this).remove();
          });

        // Wait for animations to complete
        await new Promise(resolve => setTimeout(resolve, 150));

        // Remove SVG
        svg.remove();

        // Clear data references
        data.length = 0;
      }

      // Force garbage collection if available
      if (global.gc) {
        global.gc();
        await new Promise(resolve => setTimeout(resolve, 100));
      }

      const finalMemory = getMemoryUsage();
      const memoryIncrease = finalMemory - initialMemory;

      expect(memoryIncrease).toBeLessThan(PERFORMANCE_THRESHOLD.MEMORY_LEAK);
    });

    it('should efficiently manage DOM elements in large hierarchies', () => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 1000)
        .attr('height', 800);

      const hierarchyData = generateHierarchyData(5, 10); // 5 levels, 10 children each
      const startTime = performance.now();

      const renderHierarchy = (data: any, parent: any, level: number) => {
        const group = parent.append('g')
          .attr('class', `level-${level}`)
          .attr('transform', `translate(${data.x}, ${data.y})`);

        group.append('circle')
          .attr('r', Math.max(2, 8 - level))
          .style('fill', d3.interpolateSpectral(level / 5))
          .style('opacity', 0.8);

        if (data.children && level < 4) { // Limit depth for performance
          data.children.forEach((child: any) => {
            renderHierarchy(child, group, level + 1);
          });
        }
      };

      renderHierarchy(hierarchyData, svg, 0);

      const renderTime = performance.now() - startTime;
      expect(renderTime).toBeLessThan(PERFORMANCE_THRESHOLD.RENDER_TIME * 2);

      // Count total elements created
      const totalElements = svg.selectAll('*').size();
      expect(totalElements).toBeGreaterThan(100);
    });

    it('should optimize data binding and updates', () => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 800)
        .attr('height', 600);

      let currentData = generateLargeDataset(1000);

      const startTime = performance.now();

      // Initial render
      let circles = svg.selectAll('.data-circle')
        .data(currentData, d => d.id)
        .enter()
        .append('circle')
        .attr('class', 'data-circle')
        .attr('cx', d => d.x)
        .attr('cy', d => d.y)
        .attr('r', d => d.radius)
        .style('fill', d => d.color);

      const initialRenderTime = performance.now() - startTime;

      // Test efficient updates
      const updateStartTime = performance.now();

      // Modify some data
      currentData = currentData.map((d, i) => {
        if (i % 3 === 0) {
          return { ...d, x: d.x + 50, color: d3.interpolateWarm(Math.random()) };
        }
        return d;
      });

      // Add new data
      const newData = generateLargeDataset(200).map(d => ({ ...d, id: d.id + 1000 }));
      currentData = [...currentData, ...newData];

      // Remove some data
      currentData = currentData.filter((d, i) => i % 7 !== 0);

      // Efficient update using data join
      circles = svg.selectAll('.data-circle')
        .data(currentData, d => d.id);

      // Handle enter, update, exit
      circles.enter()
        .append('circle')
        .attr('class', 'data-circle')
        .attr('cx', d => d.x)
        .attr('cy', d => d.y)
        .attr('r', 0)
        .style('fill', d => d.color)
        .transition()
        .duration(0)
        .attr('r', d => d.radius);

      circles
        .transition()
        .duration(0)
        .attr('cx', d => d.x)
        .attr('cy', d => d.y)
        .style('fill', d => d.color);

      circles.exit().remove();

      const updateTime = performance.now() - updateStartTime;

      expect(initialRenderTime).toBeLessThan(PERFORMANCE_THRESHOLD.RENDER_TIME);
      expect(updateTime).toBeLessThan(PERFORMANCE_THRESHOLD.UPDATE_TIME);
    });
  });

  describe('Viewport and Scaling Optimization', () => {
    it('should implement efficient level-of-detail rendering', () => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 800)
        .attr('height', 600);

      const allData = generateLargeDataset(10000);
      const zoomLevels = [0.5, 1, 2, 4, 8];

      zoomLevels.forEach(zoomLevel => {
        svg.selectAll('*').remove();

        const startTime = performance.now();

        // Adjust detail level based on zoom
        let dataToRender;
        let elementSize;

        if (zoomLevel < 1) {
          // Low zoom: render fewer elements, larger size
          dataToRender = allData.filter((d, i) => i % 4 === 0);
          elementSize = d => Math.max(3, d.radius * 2);
        } else if (zoomLevel < 2) {
          // Medium zoom: render more elements, normal size
          dataToRender = allData.filter((d, i) => i % 2 === 0);
          elementSize = d => d.radius;
        } else {
          // High zoom: render all elements, detailed
          dataToRender = allData;
          elementSize = d => Math.max(1, d.radius * 0.8);
        }

        const circles = svg.selectAll('.lod-circle')
          .data(dataToRender)
          .enter()
          .append('circle')
          .attr('class', 'lod-circle')
          .attr('cx', d => d.x * zoomLevel)
          .attr('cy', d => d.y * zoomLevel)
          .attr('r', elementSize)
          .style('fill', d => d.color)
          .style('opacity', zoomLevel > 2 ? 0.8 : 0.6);

        const renderTime = performance.now() - startTime;

        expect(renderTime).toBeLessThan(PERFORMANCE_THRESHOLD.RENDER_TIME);
        expect(circles.size()).toBe(dataToRender.length);
      });
    });

    it('should handle responsive scaling efficiently', () => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 800)
        .attr('height', 600)
        .attr('viewBox', '0 0 800 600');

      const data = generateLargeDataset(2000);

      // Create scales
      const xScale = d3.scaleLinear()
        .domain(d3.extent(data, d => d.x))
        .range([50, 750]);

      const yScale = d3.scaleLinear()
        .domain(d3.extent(data, d => d.y))
        .range([50, 550]);

      const radiusScale = d3.scaleLinear()
        .domain(d3.extent(data, d => d.radius))
        .range([2, 10]);

      const startTime = performance.now();

      const circles = svg.selectAll('.scaled-circle')
        .data(data)
        .enter()
        .append('circle')
        .attr('class', 'scaled-circle')
        .attr('cx', d => xScale(d.x))
        .attr('cy', d => yScale(d.y))
        .attr('r', d => radiusScale(d.radius))
        .style('fill', d => d.color);

      const renderTime = performance.now() - startTime;

      expect(renderTime).toBeLessThan(PERFORMANCE_THRESHOLD.RENDER_TIME);

      // Test scale updates
      const updateStartTime = performance.now();

      xScale.range([100, 700]);
      yScale.range([100, 500]);

      circles
        .transition()
        .duration(0)
        .attr('cx', d => xScale(d.x))
        .attr('cy', d => yScale(d.y));

      const updateTime = performance.now() - updateStartTime;
      expect(updateTime).toBeLessThan(PERFORMANCE_THRESHOLD.UPDATE_TIME);
    });

    it('should optimize clipping and culling for large viewports', () => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 800)
        .attr('height', 600);

      // Create data that spans a much larger area than the viewport
      const worldBounds = { width: 5000, height: 4000 };
      const allData = Array.from({ length: 20000 }, (_, i) => ({
        id: i,
        x: Math.random() * worldBounds.width,
        y: Math.random() * worldBounds.height,
        radius: 2 + Math.random() * 5,
        color: d3.interpolateSpectral(Math.random())
      }));

      // Define current viewport
      const viewport = { x: 1000, y: 800, width: 800, height: 600 };

      const startTime = performance.now();

      // Cull data outside viewport (with margin for partially visible elements)
      const margin = 50;
      const visibleData = allData.filter(d =>
        d.x >= viewport.x - margin &&
        d.x <= viewport.x + viewport.width + margin &&
        d.y >= viewport.y - margin &&
        d.y <= viewport.y + viewport.height + margin
      );

      const circles = svg.selectAll('.culled-circle')
        .data(visibleData)
        .enter()
        .append('circle')
        .attr('class', 'culled-circle')
        .attr('cx', d => d.x - viewport.x)
        .attr('cy', d => d.y - viewport.y)
        .attr('r', d => d.radius)
        .style('fill', d => d.color);

      const renderTime = performance.now() - startTime;

      expect(visibleData.length).toBeLessThan(allData.length * 0.2); // Should cull most data
      expect(circles.size()).toBe(visibleData.length);
      expect(renderTime).toBeLessThan(PERFORMANCE_THRESHOLD.RENDER_TIME);
    });
  });

  describe('Performance Monitoring and Profiling', () => {
    it('should provide performance metrics during rendering', () => {
      const performanceMonitor = new RenderingPerformanceMonitor();

      const svg = d3.select(container)
        .append('svg')
        .attr('width', 1000)
        .attr('height', 700);

      const data = generateLargeDataset(5000);

      performanceMonitor.startProfiling('initial-render');

      const circles = svg.selectAll('.monitored-circle')
        .data(data)
        .enter()
        .append('circle')
        .attr('class', 'monitored-circle')
        .attr('cx', d => d.x)
        .attr('cy', d => d.y)
        .attr('r', d => d.radius)
        .style('fill', d => d.color);

      const renderMetrics = performanceMonitor.endProfiling('initial-render');

      expect(renderMetrics.duration).toBeLessThan(PERFORMANCE_THRESHOLD.RENDER_TIME * 2);
      expect(renderMetrics.elementsRendered).toBe(data.length);

      // Test update monitoring
      performanceMonitor.startProfiling('update-render');

      circles
        .transition()
        .duration(0)
        .attr('r', d => d.radius * 1.5)
        .style('fill', d => d3.interpolateRainbow(Math.random()));

      const updateMetrics = performanceMonitor.endProfiling('update-render');

      expect(updateMetrics.duration).toBeLessThan(PERFORMANCE_THRESHOLD.UPDATE_TIME);
    });

    it('should detect and report rendering bottlenecks', () => {
      const bottleneckDetector = new BottleneckDetector();

      const svg = d3.select(container)
        .append('svg')
        .attr('width', 800)
        .attr('height', 600);

      // Simulate different rendering scenarios
      const scenarios = [
        {
          name: 'simple-circles',
          render: () => {
            const data = generateLargeDataset(1000);
            return svg.selectAll('.simple')
              .data(data)
              .enter()
              .append('circle')
              .attr('cx', d => d.x)
              .attr('cy', d => d.y)
              .attr('r', d => d.radius);
          }
        },
        {
          name: 'complex-paths',
          render: () => {
            const pathData = Array.from({ length: 100 }, () =>
              generateComplexPathData(50)
            );
            const line = d3.line().x(d => d.x).y(d => d.y);
            return svg.selectAll('.complex')
              .data(pathData)
              .enter()
              .append('path')
              .attr('d', line);
          }
        }
      ];

      const results = scenarios.map(scenario => {
        svg.selectAll('*').remove();
        const startTime = performance.now();

        const elements = scenario.render();

        const duration = performance.now() - startTime;

        return {
          name: scenario.name,
          duration,
          elementCount: elements.size(),
          performance: duration / elements.size()
        };
      });

      // Simple circles should be faster per element
      const simpleResult = results.find(r => r.name === 'simple-circles');
      const complexResult = results.find(r => r.name === 'complex-paths');

      expect(simpleResult.performance).toBeLessThan(complexResult.performance);
      expect(bottleneckDetector.analyzeResults(results)).toBeTruthy();
    });
  });

  // Helper Functions
  function generateLargeDataset(size: number) {
    return Array.from({ length: size }, (_, i) => ({
      id: i,
      x: Math.random() * 800,
      y: Math.random() * 600,
      radius: 1 + Math.random() * 8,
      color: d3.interpolateSpectral(Math.random()),
      value: Math.random() * 100
    }));
  }

  function generateComplexPathData(pointCount: number) {
    return Array.from({ length: pointCount }, (_, i) => ({
      x: (i / pointCount) * 400 + Math.random() * 20,
      y: 200 + Math.sin(i * 0.1) * 100 + Math.random() * 40
    }));
  }

  function generateHierarchyData(levels: number, childrenPerNode: number): any {
    const createNode = (level: number, parentX = 400, parentY = 300): any => {
      const node = {
        id: Math.random().toString(36).substr(2, 9),
        x: parentX + (Math.random() - 0.5) * (200 / (level + 1)),
        y: parentY + (Math.random() - 0.5) * (200 / (level + 1)),
        level,
        children: []
      };

      if (level < levels) {
        for (let i = 0; i < childrenPerNode; i++) {
          node.children.push(createNode(level + 1, node.x, node.y));
        }
      }

      return node;
    };

    return createNode(0);
  }

  function getMemoryUsage(): number {
    if (typeof process !== 'undefined' && process.memoryUsage) {
      return process.memoryUsage().heapUsed;
    }
    return 0;
  }

  // Helper Classes
  class RenderingPerformanceMonitor {
    private profiles: { [key: string]: { startTime: number; startMemory: number } } = {};

    startProfiling(profileName: string) {
      this.profiles[profileName] = {
        startTime: performance.now(),
        startMemory: getMemoryUsage()
      };
    }

    endProfiling(profileName: string) {
      const profile = this.profiles[profileName];
      if (!profile) {
        throw new Error(`Profile ${profileName} not found`);
      }

      const endTime = performance.now();
      const endMemory = getMemoryUsage();

      delete this.profiles[profileName];

      return {
        duration: endTime - profile.startTime,
        memoryDelta: endMemory - profile.startMemory,
        elementsRendered: document.querySelectorAll('svg *').length
      };
    }
  }

  class BottleneckDetector {
    analyzeResults(results: Array<{ name: string; duration: number; elementCount: number; performance: number }>) {
      const avgPerformance = results.reduce((sum, r) => sum + r.performance, 0) / results.length;

      return results.map(result => ({
        ...result,
        isBottleneck: result.performance > avgPerformance * 2,
        optimizationRecommendation: this.getOptimizationRecommendation(result)
      }));
    }

    private getOptimizationRecommendation(result: { name: string; performance: number }) {
      if (result.performance > 0.1) {
        return 'Consider using Canvas for better performance';
      } else if (result.performance > 0.05) {
        return 'Implement viewport culling';
      } else {
        return 'Performance is acceptable';
      }
    }
  }
});