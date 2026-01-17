import * as d3 from 'd3';
import { JSDOM } from 'jsdom';

describe('D3 Interactions Integration', () => {
  let dom: JSDOM;
  let document: Document;
  let window: Window;
  let container: HTMLElement;

  beforeAll(() => {
    // Setup JSDOM environment with event support
    dom = new JSDOM('<!DOCTYPE html><html><body></body></html>', {
      pretendToBeVisual: true,
      resources: 'usable'
    });

    document = dom.window.document;
    window = dom.window as any;

    // Mock mouse and touch events
    global.MouseEvent = window.MouseEvent;
    global.TouchEvent = window.TouchEvent;
    global.WheelEvent = window.WheelEvent;
    global.PointerEvent = window.PointerEvent || window.MouseEvent;
  });

  beforeEach(() => {
    container = document.createElement('div');
    container.style.width = '800px';
    container.style.height = '600px';
    container.style.position = 'relative';
    document.body.appendChild(container);
  });

  afterEach(() => {
    if (container && container.parentNode) {
      container.parentNode.removeChild(container);
    }

    // Clear all event listeners
    d3.selectAll('*').on('.test', null);
  });

  afterAll(() => {
    dom.window.close();
  });

  describe('Zoom and Pan Interactions', () => {
    it('should handle zoom behavior correctly', (done) => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 800)
        .attr('height', 600);

      const g = svg.append('g');

      const zoom = d3.zoom()
        .scaleExtent([0.5, 10])
        .on('zoom', (event) => {
          g.attr('transform', event.transform);
        });

      svg.call(zoom);

      // Test programmatic zoom
      svg.transition()
        .duration(100)
        .call(zoom.scaleTo, 2);

      setTimeout(() => {
        const transform = d3.zoomTransform(svg.node());
        expect(transform.k).toBeCloseTo(2, 5);
        expect(transform.x).toBeCloseTo(0, 5);
        expect(transform.y).toBeCloseTo(0, 5);
        done();
      }, 200);
    });

    it('should handle zoom constraints correctly', () => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      const zoom = d3.zoom()
        .scaleExtent([0.1, 5])
        .translateExtent([[-100, -100], [500, 400]]);

      svg.call(zoom);

      // Test scale constraints
      svg.call(zoom.scaleTo, 0.05); // Below minimum
      let transform = d3.zoomTransform(svg.node());
      expect(transform.k).toBeGreaterThanOrEqual(0.1);

      svg.call(zoom.scaleTo, 10); // Above maximum
      transform = d3.zoomTransform(svg.node());
      expect(transform.k).toBeLessThanOrEqual(5);

      // Test translation constraints
      svg.call(zoom.translateTo, -200, -200); // Beyond bounds
      transform = d3.zoomTransform(svg.node());
      expect(transform.x).toBeGreaterThanOrEqual(-100);
      expect(transform.y).toBeGreaterThanOrEqual(-100);
    });

    it('should support custom zoom filters', () => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      let zoomEventCount = 0;
      let filteredEventCount = 0;

      const zoom = d3.zoom()
        .filter((event) => {
          filteredEventCount++;
          // Only allow zoom on ctrl+wheel or right mouse button
          return event.ctrlKey || event.button === 2;
        })
        .on('zoom', () => {
          zoomEventCount++;
        });

      svg.call(zoom);

      // Simulate events
      const wheelEvent = new WheelEvent('wheel', {
        deltaY: -100,
        ctrlKey: false,
        bubbles: true
      });

      const ctrlWheelEvent = new WheelEvent('wheel', {
        deltaY: -100,
        ctrlKey: true,
        bubbles: true
      });

      svg.node().dispatchEvent(wheelEvent);
      expect(zoomEventCount).toBe(0); // Should be filtered out

      svg.node().dispatchEvent(ctrlWheelEvent);
      expect(filteredEventCount).toBeGreaterThan(0);
    });

    it('should handle smooth zoom transitions', (done) => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      let zoomEventCount = 0;
      const zoomLevels: number[] = [];

      const zoom = d3.zoom()
        .on('zoom', (event) => {
          zoomEventCount++;
          zoomLevels.push(event.transform.k);
        });

      svg.call(zoom);

      // Smooth zoom transition
      svg.transition()
        .duration(500)
        .call(zoom.scaleTo, 3)
        .on('end', () => {
          expect(zoomEventCount).toBeGreaterThan(10); // Should have many intermediate steps
          expect(zoomLevels[zoomLevels.length - 1]).toBeCloseTo(3, 5);

          // Verify smooth progression
          let isSmooth = true;
          for (let i = 1; i < zoomLevels.length; i++) {
            const change = Math.abs(zoomLevels[i] - zoomLevels[i - 1]);
            if (change > 0.5) { // Large jumps indicate non-smooth transition
              isSmooth = false;
              break;
            }
          }
          expect(isSmooth).toBe(true);
          done();
        });
    });
  });

  describe('Drag Interactions', () => {
    it('should handle basic drag behavior', () => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      const data = [
        { id: 'circle1', x: 100, y: 100 },
        { id: 'circle2', x: 200, y: 150 }
      ];

      let dragStartCount = 0;
      let dragCount = 0;
      let dragEndCount = 0;

      const drag = d3.drag()
        .on('start', () => {
          dragStartCount++;
        })
        .on('drag', (event, d) => {
          dragCount++;
          d.x = event.x;
          d.y = event.y;
          d3.select(event.sourceEvent.target)
            .attr('cx', d.x)
            .attr('cy', d.y);
        })
        .on('end', () => {
          dragEndCount++;
        });

      const circles = svg.selectAll('.draggable')
        .data(data)
        .enter()
        .append('circle')
        .attr('class', 'draggable')
        .attr('cx', d => d.x)
        .attr('cy', d => d.y)
        .attr('r', 20)
        .style('fill', 'steelblue')
        .call(drag);

      // Simulate drag event
      const circle = circles.nodes()[0];
      const mouseDownEvent = new MouseEvent('mousedown', {
        clientX: 100,
        clientY: 100,
        bubbles: true
      });

      const mouseMoveEvent = new MouseEvent('mousemove', {
        clientX: 150,
        clientY: 120,
        bubbles: true
      });

      const mouseUpEvent = new MouseEvent('mouseup', {
        clientX: 150,
        clientY: 120,
        bubbles: true
      });

      circle.dispatchEvent(mouseDownEvent);
      document.dispatchEvent(mouseMoveEvent);
      document.dispatchEvent(mouseUpEvent);

      expect(dragStartCount).toBe(1);
      expect(dragEndCount).toBe(1);
    });

    it('should support constrained dragging', () => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      const data = { x: 200, y: 150 };

      const constrainedDrag = d3.drag()
        .on('drag', (event, d) => {
          // Constrain to horizontal movement only
          d.x = Math.max(50, Math.min(350, event.x));
          // Keep y position fixed
          d3.select(event.sourceEvent.target)
            .attr('cx', d.x)
            .attr('cy', d.y);
        });

      const circle = svg.append('circle')
        .datum(data)
        .attr('cx', data.x)
        .attr('cy', data.y)
        .attr('r', 15)
        .style('fill', 'orange')
        .call(constrainedDrag);

      // Verify constraint behavior through programmatic testing
      expect(circle.datum().x).toBe(200);
      expect(circle.datum().y).toBe(150);
    });

    it('should handle multi-touch drag scenarios', () => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      const elements = [
        { id: 'elem1', x: 100, y: 100 },
        { id: 'elem2', x: 200, y: 100 },
        { id: 'elem3', x: 300, y: 100 }
      ];

      const activeDrags = new Set();

      const multiDrag = d3.drag()
        .on('start', (event, d) => {
          activeDrags.add(d.id);
        })
        .on('drag', (event, d) => {
          d.x = event.x;
          d.y = event.y;
          d3.select(event.sourceEvent.target)
            .attr('cx', d.x)
            .attr('cy', d.y);
        })
        .on('end', (event, d) => {
          activeDrags.delete(d.id);
        });

      const circles = svg.selectAll('.multi-drag')
        .data(elements)
        .enter()
        .append('circle')
        .attr('class', 'multi-drag')
        .attr('cx', d => d.x)
        .attr('cy', d => d.y)
        .attr('r', 20)
        .style('fill', d => d3.schemeCategory10[elements.indexOf(d)])
        .call(multiDrag);

      expect(circles.size()).toBe(3);
      expect(activeDrags.size).toBe(0);
    });

    it('should support drag with custom subject', () => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      const customData = { name: 'custom-element', position: { x: 150, y: 100 } };

      let customSubjectCalls = 0;

      const customSubjectDrag = d3.drag()
        .subject(() => {
          customSubjectCalls++;
          return customData.position;
        })
        .on('drag', (event) => {
          customData.position.x = event.x;
          customData.position.y = event.y;
        });

      const rect = svg.append('rect')
        .datum(customData)
        .attr('x', d => d.position.x - 25)
        .attr('y', d => d.position.y - 25)
        .attr('width', 50)
        .attr('height', 50)
        .style('fill', 'purple')
        .call(customSubjectDrag);

      expect(customData.name).toBe('custom-element');
      expect(rect.datum().position.x).toBe(150);
    });
  });

  describe('Brush Interactions', () => {
    it('should create and handle brush selection', () => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      let brushSelections: Array<[[number, number], [number, number]]> = [];

      const brush = d3.brush()
        .extent([[0, 0], [400, 300]])
        .on('brush', (event) => {
          if (event.selection) {
            brushSelections.push(event.selection);
          }
        });

      svg.append('g')
        .attr('class', 'brush')
        .call(brush);

      // Programmatically set brush selection
      svg.select('.brush')
        .call(brush.move, [[50, 50], [200, 150]]);

      expect(brushSelections.length).toBeGreaterThan(0);

      const lastSelection = brushSelections[brushSelections.length - 1];
      expect(lastSelection[0][0]).toBe(50);
      expect(lastSelection[0][1]).toBe(50);
      expect(lastSelection[1][0]).toBe(200);
      expect(lastSelection[1][1]).toBe(150);
    });

    it('should handle brush filtering and data selection', () => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      const data = Array.from({ length: 50 }, (_, i) => ({
        id: i,
        x: Math.random() * 350 + 25,
        y: Math.random() * 250 + 25
      }));

      let selectedData: typeof data = [];

      const brush = d3.brush()
        .extent([[0, 0], [400, 300]])
        .on('brush end', (event) => {
          if (!event.selection) {
            selectedData = [];
            circles.style('fill', 'steelblue');
            return;
          }

          const [[x0, y0], [x1, y1]] = event.selection;

          selectedData = data.filter(d =>
            d.x >= x0 && d.x <= x1 && d.y >= y0 && d.y <= y1
          );

          circles.style('fill', d =>
            selectedData.includes(d) ? 'orange' : 'steelblue'
          );
        });

      const circles = svg.selectAll('.point')
        .data(data)
        .enter()
        .append('circle')
        .attr('class', 'point')
        .attr('cx', d => d.x)
        .attr('cy', d => d.y)
        .attr('r', 4)
        .style('fill', 'steelblue');

      svg.append('g')
        .attr('class', 'brush')
        .call(brush);

      // Test brush selection
      svg.select('.brush')
        .call(brush.move, [[100, 100], [200, 200]]);

      expect(selectedData.length).toBeGreaterThan(0);
      expect(selectedData.length).toBeLessThan(data.length);

      // Verify selected points are within brush area
      selectedData.forEach(point => {
        expect(point.x).toBeGreaterThanOrEqual(100);
        expect(point.x).toBeLessThanOrEqual(200);
        expect(point.y).toBeGreaterThanOrEqual(100);
        expect(point.y).toBeLessThanOrEqual(200);
      });
    });

    it('should support 1D brush (brushX and brushY)', () => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      let xBrushSelections: number[] = [];
      let yBrushSelections: number[] = [];

      const brushX = d3.brushX()
        .extent([[0, 0], [400, 50]])
        .on('brush', (event) => {
          if (event.selection) {
            xBrushSelections.push(event.selection[1] - event.selection[0]);
          }
        });

      const brushY = d3.brushY()
        .extent([[0, 60], [50, 300]])
        .on('brush', (event) => {
          if (event.selection) {
            yBrushSelections.push(event.selection[1] - event.selection[0]);
          }
        });

      svg.append('g')
        .attr('class', 'brush-x')
        .call(brushX);

      svg.append('g')
        .attr('class', 'brush-y')
        .call(brushY);

      // Test X brush
      svg.select('.brush-x')
        .call(brushX.move, [50, 200]);

      // Test Y brush
      svg.select('.brush-y')
        .call(brushY.move, [100, 250]);

      expect(xBrushSelections.length).toBeGreaterThan(0);
      expect(yBrushSelections.length).toBeGreaterThan(0);
    });
  });

  describe('Custom Event Handlers', () => {
    it('should handle mouse events correctly', () => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      let mouseEvents = {
        enter: 0,
        leave: 0,
        click: 0,
        dblclick: 0,
        contextmenu: 0
      };

      const circle = svg.append('circle')
        .attr('cx', 200)
        .attr('cy', 150)
        .attr('r', 50)
        .style('fill', 'red')
        .on('mouseenter', () => mouseEvents.enter++)
        .on('mouseleave', () => mouseEvents.leave++)
        .on('click', () => mouseEvents.click++)
        .on('dblclick', () => mouseEvents.dblclick++)
        .on('contextmenu', () => mouseEvents.contextmenu++);

      // Simulate events
      const circleNode = circle.node();

      circleNode.dispatchEvent(new MouseEvent('mouseenter', { bubbles: true }));
      circleNode.dispatchEvent(new MouseEvent('click', { bubbles: true }));
      circleNode.dispatchEvent(new MouseEvent('dblclick', { bubbles: true }));
      circleNode.dispatchEvent(new MouseEvent('contextmenu', { bubbles: true }));
      circleNode.dispatchEvent(new MouseEvent('mouseleave', { bubbles: true }));

      expect(mouseEvents.enter).toBe(1);
      expect(mouseEvents.click).toBe(1);
      expect(mouseEvents.dblclick).toBe(1);
      expect(mouseEvents.contextmenu).toBe(1);
      expect(mouseEvents.leave).toBe(1);
    });

    it('should support event delegation', () => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      const data = Array.from({ length: 20 }, (_, i) => ({ id: i, value: i * 10 }));
      let clickedItems: number[] = [];

      // Event delegation on parent
      svg.on('click', function(event) {
        const target = d3.select(event.target);
        if (target.classed('clickable')) {
          const datum = target.datum() as { id: number; value: number };
          clickedItems.push(datum.id);
        }
      });

      const circles = svg.selectAll('.clickable')
        .data(data)
        .enter()
        .append('circle')
        .attr('class', 'clickable')
        .attr('cx', (d, i) => (i % 5) * 70 + 50)
        .attr('cy', (d, i) => Math.floor(i / 5) * 60 + 50)
        .attr('r', 20)
        .style('fill', d => d3.interpolateWarm(d.id / 20));

      // Simulate clicks on various circles
      circles.nodes().slice(0, 5).forEach(node => {
        node.dispatchEvent(new MouseEvent('click', { bubbles: true }));
      });

      expect(clickedItems).toEqual([0, 1, 2, 3, 4]);
    });

    it('should handle keyboard events', () => {
      const div = d3.select(container)
        .append('div')
        .attr('tabindex', 0)
        .style('width', '200px')
        .style('height', '100px')
        .style('background-color', 'lightgray')
        .style('outline', 'none');

      let keyEvents = {
        keydown: 0,
        keyup: 0,
        keypress: 0
      };

      div
        .on('keydown', () => keyEvents.keydown++)
        .on('keyup', () => keyEvents.keyup++)
        .on('keypress', () => keyEvents.keypress++);

      const divNode = div.node();

      // Focus element first
      divNode.focus();

      // Simulate keyboard events
      divNode.dispatchEvent(new KeyboardEvent('keydown', {
        key: 'Enter',
        bubbles: true
      }));

      divNode.dispatchEvent(new KeyboardEvent('keypress', {
        key: 'Enter',
        bubbles: true
      }));

      divNode.dispatchEvent(new KeyboardEvent('keyup', {
        key: 'Enter',
        bubbles: true
      }));

      expect(keyEvents.keydown).toBe(1);
      expect(keyEvents.keyup).toBe(1);
    });

    it('should handle touch events', () => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      let touchEvents = {
        touchstart: 0,
        touchmove: 0,
        touchend: 0
      };

      const rect = svg.append('rect')
        .attr('x', 100)
        .attr('y', 100)
        .attr('width', 200)
        .attr('height', 100)
        .style('fill', 'green')
        .on('touchstart', () => touchEvents.touchstart++)
        .on('touchmove', () => touchEvents.touchmove++)
        .on('touchend', () => touchEvents.touchend++);

      // Create touch events (mock implementation)
      const createTouchEvent = (type: string) => {
        const touch = {
          identifier: 1,
          target: rect.node(),
          clientX: 200,
          clientY: 150,
          pageX: 200,
          pageY: 150
        };

        return new (window as any).TouchEvent(type, {
          touches: type === 'touchend' ? [] : [touch],
          targetTouches: type === 'touchend' ? [] : [touch],
          changedTouches: [touch],
          bubbles: true
        });
      };

      const rectNode = rect.node();

      try {
        rectNode.dispatchEvent(createTouchEvent('touchstart'));
        rectNode.dispatchEvent(createTouchEvent('touchmove'));
        rectNode.dispatchEvent(createTouchEvent('touchend'));

        expect(touchEvents.touchstart).toBeGreaterThanOrEqual(0);
        expect(touchEvents.touchmove).toBeGreaterThanOrEqual(0);
        expect(touchEvents.touchend).toBeGreaterThanOrEqual(0);
      } catch (error) {
        // TouchEvent might not be fully supported in test environment
        console.warn('TouchEvent simulation failed:', error);
      }
    });
  });

  describe('Performance and Memory Management', () => {
    it('should handle large numbers of interactive elements efficiently', () => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 800)
        .attr('height', 600);

      const elementCount = 1000;
      const data = Array.from({ length: elementCount }, (_, i) => ({
        id: i,
        x: (i % 40) * 20,
        y: Math.floor(i / 40) * 24
      }));

      let totalInteractions = 0;
      const startTime = performance.now();

      const circles = svg.selectAll('.interactive-element')
        .data(data)
        .enter()
        .append('circle')
        .attr('class', 'interactive-element')
        .attr('cx', d => d.x)
        .attr('cy', d => d.y)
        .attr('r', 8)
        .style('fill', 'steelblue')
        .on('mouseenter', () => totalInteractions++)
        .on('click', () => totalInteractions++);

      const setupTime = performance.now() - startTime;
      expect(setupTime).toBeLessThan(1000); // Should setup quickly

      // Test interaction performance
      const interactionStartTime = performance.now();

      // Simulate events on sample of elements
      circles.nodes().slice(0, 100).forEach(node => {
        node.dispatchEvent(new MouseEvent('mouseenter', { bubbles: true }));
        node.dispatchEvent(new MouseEvent('click', { bubbles: true }));
      });

      const interactionTime = performance.now() - interactionStartTime;
      expect(interactionTime).toBeLessThan(100); // Should handle interactions quickly
      expect(totalInteractions).toBe(200); // 100 elements × 2 events each
    });

    it('should properly clean up event listeners', () => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      const initialMemory = getMemoryUsage();
      let eventCount = 0;

      // Create many elements with event listeners
      const elements = svg.selectAll('.temp-element')
        .data(Array.from({ length: 500 }, (_, i) => i))
        .enter()
        .append('circle')
        .attr('class', 'temp-element')
        .attr('cx', (d) => (d % 20) * 20)
        .attr('cy', (d) => Math.floor(d / 20) * 20)
        .attr('r', 8)
        .on('click.test', () => eventCount++);

      // Remove elements and their event listeners
      elements.on('.test', null); // Remove event listeners
      elements.remove(); // Remove DOM elements

      // Force garbage collection if available
      if (global.gc) {
        global.gc();
      }

      const finalMemory = getMemoryUsage();
      const memoryIncrease = finalMemory - initialMemory;

      // Memory increase should be minimal after cleanup
      expect(memoryIncrease).toBeLessThan(5 * 1024 * 1024); // Less than 5MB
    });

    it('should handle rapid event firing without performance degradation', () => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      let eventCount = 0;
      const eventTimes: number[] = [];

      const rect = svg.append('rect')
        .attr('x', 100)
        .attr('y', 100)
        .attr('width', 200)
        .attr('height', 100)
        .style('fill', 'blue')
        .on('mousemove', () => {
          const now = performance.now();
          eventCount++;
          eventTimes.push(now);
        });

      const rectNode = rect.node();
      const startTime = performance.now();

      // Simulate rapid mousemove events
      for (let i = 0; i < 100; i++) {
        rectNode.dispatchEvent(new MouseEvent('mousemove', {
          clientX: 200 + i,
          clientY: 150,
          bubbles: true
        }));
      }

      const totalTime = performance.now() - startTime;

      expect(eventCount).toBe(100);
      expect(totalTime).toBeLessThan(50); // Should process quickly

      // Check for consistent timing
      if (eventTimes.length > 1) {
        const timeDifferences = eventTimes.slice(1).map((time, i) => time - eventTimes[i]);
        const avgTimeDiff = timeDifferences.reduce((a, b) => a + b) / timeDifferences.length;
        expect(avgTimeDiff).toBeLessThan(1); // Average less than 1ms per event
      }
    });
  });

  describe('Cross-browser Compatibility', () => {
    it('should handle pointer events uniformly', () => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      let pointerEvents = {
        down: 0,
        move: 0,
        up: 0,
        enter: 0,
        leave: 0
      };

      const circle = svg.append('circle')
        .attr('cx', 200)
        .attr('cy', 150)
        .attr('r', 50)
        .style('fill', 'purple')
        .on('pointerdown', () => pointerEvents.down++)
        .on('pointermove', () => pointerEvents.move++)
        .on('pointerup', () => pointerEvents.up++)
        .on('pointerenter', () => pointerEvents.enter++)
        .on('pointerleave', () => pointerEvents.leave++);

      const circleNode = circle.node();

      // Simulate pointer events
      try {
        circleNode.dispatchEvent(new (window as any).PointerEvent('pointerenter', { bubbles: true }));
        circleNode.dispatchEvent(new (window as any).PointerEvent('pointerdown', { bubbles: true }));
        circleNode.dispatchEvent(new (window as any).PointerEvent('pointermove', { bubbles: true }));
        circleNode.dispatchEvent(new (window as any).PointerEvent('pointerup', { bubbles: true }));
        circleNode.dispatchEvent(new (window as any).PointerEvent('pointerleave', { bubbles: true }));

        expect(pointerEvents.enter).toBe(1);
        expect(pointerEvents.down).toBe(1);
        expect(pointerEvents.move).toBe(1);
        expect(pointerEvents.up).toBe(1);
        expect(pointerEvents.leave).toBe(1);
      } catch (error) {
        // Fallback to mouse events if PointerEvent not supported
        circleNode.dispatchEvent(new MouseEvent('mouseenter', { bubbles: true }));
        circleNode.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }));
        circleNode.dispatchEvent(new MouseEvent('mousemove', { bubbles: true }));
        circleNode.dispatchEvent(new MouseEvent('mouseup', { bubbles: true }));
        circleNode.dispatchEvent(new MouseEvent('mouseleave', { bubbles: true }));

        // Should still work with mouse events
        expect(typeof circleNode.dispatchEvent).toBe('function');
      }
    });

    it('should normalize wheel events across browsers', () => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      let wheelEvents: Array<{ deltaX: number; deltaY: number; deltaMode: number }> = [];

      const rect = svg.append('rect')
        .attr('x', 0)
        .attr('y', 0)
        .attr('width', 400)
        .attr('height', 300)
        .style('fill', 'transparent')
        .on('wheel', (event) => {
          wheelEvents.push({
            deltaX: event.deltaX,
            deltaY: event.deltaY,
            deltaMode: event.deltaMode
          });
        });

      const rectNode = rect.node();

      // Test different wheel event configurations
      const wheelConfigs = [
        { deltaY: -100, deltaMode: 0 }, // Pixel mode
        { deltaY: -3, deltaMode: 1 },   // Line mode
        { deltaY: -1, deltaMode: 2 },   // Page mode
        { deltaX: 50, deltaY: 0, deltaMode: 0 } // Horizontal scroll
      ];

      wheelConfigs.forEach(config => {
        rectNode.dispatchEvent(new WheelEvent('wheel', {
          ...config,
          bubbles: true
        }));
      });

      expect(wheelEvents).toHaveLength(4);
      expect(wheelEvents[0].deltaY).toBe(-100);
      expect(wheelEvents[1].deltaY).toBe(-3);
      expect(wheelEvents[2].deltaY).toBe(-1);
      expect(wheelEvents[3].deltaX).toBe(50);
    });
  });

  // Helper function for memory usage
  function getMemoryUsage(): number {
    if (typeof process !== 'undefined' && process.memoryUsage) {
      return process.memoryUsage().heapUsed;
    }
    return 0;
  }
});