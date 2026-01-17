import * as d3 from 'd3';
import { JSDOM } from 'jsdom';

describe('D3 Animation Helpers Integration', () => {
  let dom: JSDOM;
  let document: Document;
  let container: HTMLElement;

  const TARGET_FPS = 60;
  const FRAME_TIME_THRESHOLD = 1000 / 55; // Allow 55fps minimum
  const MEMORY_LEAK_THRESHOLD = 20 * 1024 * 1024; // 20MB

  beforeAll(() => {
    // Setup JSDOM environment
    dom = new JSDOM('<!DOCTYPE html><html><body></body></html>');
    document = dom.window.document;

    // Mock performance.now for consistent testing
    global.performance = {
      now: jest.fn(() => Date.now()),
    } as any;

    // Mock requestAnimationFrame for controlled testing
    let animationId = 0;
    global.requestAnimationFrame = jest.fn((callback: FrameRequestCallback) => {
      setTimeout(() => callback(performance.now()), 16);
      return ++animationId;
    });

    global.cancelAnimationFrame = jest.fn((id: number) => {
      // Mock implementation
    });
  });

  beforeEach(() => {
    container = document.createElement('div');
    container.style.width = '800px';
    container.style.height = '600px';
    document.body.appendChild(container);

    jest.clearAllMocks();
  });

  afterEach(() => {
    if (container && container.parentNode) {
      container.parentNode.removeChild(container);
    }

    // Stop any running transitions
    d3.selectAll('*').interrupt();
  });

  afterAll(() => {
    dom.window.close();
  });

  describe('Basic Transitions', () => {
    it('should create smooth transitions between values', (done) => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      const circle = svg.append('circle')
        .attr('cx', 50)
        .attr('cy', 150)
        .attr('r', 20)
        .style('fill', 'blue');

      const startTime = performance.now();
      let frameCount = 0;

      circle.transition()
        .duration(1000)
        .attr('cx', 350)
        .on('start', () => {
          expect(circle.attr('cx')).toBe('50');
        })
        .on('end', () => {
          const endTime = performance.now();
          expect(circle.attr('cx')).toBe('350');
          expect(endTime - startTime).toBeGreaterThan(900);
          expect(frameCount).toBeGreaterThan(30); // Should have many intermediate frames
          done();
        })
        .tween('frameCounter', () => {
          return () => {
            frameCount++;
          };
        });
    });

    it('should support chained transitions', (done) => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      const rect = svg.append('rect')
        .attr('x', 10)
        .attr('y', 10)
        .attr('width', 50)
        .attr('height', 50)
        .style('fill', 'red');

      let transitionCount = 0;

      rect.transition()
        .duration(200)
        .attr('width', 100)
        .on('end', () => {
          transitionCount++;
          expect(rect.attr('width')).toBe('100');
        })
        .transition()
        .duration(200)
        .attr('height', 100)
        .on('end', () => {
          transitionCount++;
          expect(rect.attr('height')).toBe('100');
        })
        .transition()
        .duration(200)
        .style('fill', 'green')
        .on('end', () => {
          transitionCount++;
          expect(rect.style('fill')).toBe('green');
          expect(transitionCount).toBe(3);
          done();
        });
    });

    it('should handle transition interruption correctly', (done) => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      const circle = svg.append('circle')
        .attr('cx', 50)
        .attr('cy', 150)
        .attr('r', 20);

      let interruptCalled = false;

      const transition1 = circle.transition()
        .duration(1000)
        .attr('cx', 350)
        .on('interrupt', () => {
          interruptCalled = true;
        })
        .on('end', () => {
          // This should not be called
          expect(false).toBe(true);
        });

      setTimeout(() => {
        circle.interrupt();

        setTimeout(() => {
          expect(interruptCalled).toBe(true);
          expect(parseFloat(circle.attr('cx'))).toBeLessThan(350);
          expect(parseFloat(circle.attr('cx'))).toBeGreaterThan(50);
          done();
        }, 100);
      }, 200);
    });
  });

  describe('Easing Functions', () => {
    it('should apply different easing functions correctly', (done) => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      const elements = [
        { name: 'linear', ease: d3.easeLinear },
        { name: 'quad', ease: d3.easeQuad },
        { name: 'cubic', ease: d3.easeCubic },
        { name: 'bounce', ease: d3.easeBounce }
      ];

      let completedTransitions = 0;
      const positions: { [key: string]: number[] } = {};

      elements.forEach((elem, i) => {
        positions[elem.name] = [];

        const circle = svg.append('circle')
          .attr('cx', 50)
          .attr('cy', 50 + i * 60)
          .attr('r', 15)
          .style('fill', d3.schemeCategory10[i]);

        circle.transition()
          .duration(1000)
          .ease(elem.ease)
          .attr('cx', 350)
          .tween('position-tracker', () => {
            return (t: number) => {
              positions[elem.name].push(parseFloat(circle.attr('cx')));
            };
          })
          .on('end', () => {
            completedTransitions++;
            if (completedTransitions === elements.length) {
              // Verify different easing functions produce different paths
              const linearPositions = positions['linear'];
              const bouncePositions = positions['bounce'];

              expect(linearPositions.length).toBeGreaterThan(10);
              expect(bouncePositions.length).toBeGreaterThan(10);

              // Easing functions should produce different intermediate values
              let differenceFound = false;
              for (let i = 5; i < Math.min(linearPositions.length - 5, bouncePositions.length - 5); i++) {
                if (Math.abs(linearPositions[i] - bouncePositions[i]) > 5) {
                  differenceFound = true;
                  break;
                }
              }
              expect(differenceFound).toBe(true);

              done();
            }
          });
      });
    });

    it('should support custom easing functions', (done) => {
      const customEase = (t: number) => t * t * (3 - 2 * t); // Smoothstep function

      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      const circle = svg.append('circle')
        .attr('cx', 50)
        .attr('cy', 150)
        .attr('r', 20);

      let customValues: number[] = [];
      let linearValues: number[] = [];

      // Test custom easing
      circle.transition()
        .duration(500)
        .ease(customEase)
        .attr('cx', 250)
        .tween('custom-tracker', () => {
          return (t: number) => {
            customValues.push(customEase(t));
          };
        })
        .on('end', () => {
          // Reset for linear comparison
          circle.attr('cx', 50);

          circle.transition()
            .duration(500)
            .ease(d3.easeLinear)
            .attr('cx', 250)
            .tween('linear-tracker', () => {
              return (t: number) => {
                linearValues.push(t);
              };
            })
            .on('end', () => {
              expect(customValues.length).toBeGreaterThan(10);
              expect(linearValues.length).toBeGreaterThan(10);

              // Custom easing should produce different values than linear
              let different = false;
              for (let i = 1; i < Math.min(customValues.length - 1, linearValues.length - 1); i++) {
                if (Math.abs(customValues[i] - linearValues[i]) > 0.01) {
                  different = true;
                  break;
                }
              }
              expect(different).toBe(true);

              done();
            });
        });
    });
  });

  describe('Performance Under Load', () => {
    it('should maintain frame rate with multiple concurrent transitions', (done) => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 800)
        .attr('height', 600);

      const elementCount = 100;
      const frameTimeTracker = new FrameTimeTracker();
      let activeTransitions = elementCount;

      // Create many elements with concurrent transitions
      for (let i = 0; i < elementCount; i++) {
        const circle = svg.append('circle')
          .attr('cx', Math.random() * 200 + 50)
          .attr('cy', Math.random() * 200 + 50)
          .attr('r', 5 + Math.random() * 10)
          .style('fill', d3.schemeCategory10[i % 10]);

        circle.transition()
          .duration(2000 + Math.random() * 1000)
          .attr('cx', Math.random() * 400 + 350)
          .attr('cy', Math.random() * 400 + 150)
          .attr('r', 5 + Math.random() * 15)
          .tween('frame-tracker', () => {
            return () => {
              frameTimeTracker.recordFrame();
            };
          })
          .on('end', () => {
            activeTransitions--;
            if (activeTransitions === 0) {
              const avgFrameTime = frameTimeTracker.getAverageFrameTime();
              expect(avgFrameTime).toBeLessThan(FRAME_TIME_THRESHOLD);
              done();
            }
          });
      }
    });

    it('should handle rapid transition creation and cancellation', () => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      const circle = svg.append('circle')
        .attr('cx', 200)
        .attr('cy', 150)
        .attr('r', 20);

      const startTime = performance.now();

      // Rapidly create and interrupt transitions
      for (let i = 0; i < 100; i++) {
        circle.transition()
          .duration(100)
          .attr('r', 10 + i);

        if (i > 0 && i % 10 === 0) {
          circle.interrupt();
        }
      }

      const endTime = performance.now();
      expect(endTime - startTime).toBeLessThan(100); // Should be very fast

      // Final state should be stable
      expect(parseFloat(circle.attr('r'))).toBeGreaterThan(10);
    });

    it('should not leak memory during long-running animations', (done) => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      const initialMemory = getMemoryUsage();
      let cycleCount = 0;
      const maxCycles = 10;

      const runAnimationCycle = () => {
        const circles = svg.selectAll('.test-circle')
          .data(Array.from({ length: 50 }, (_, i) => i))
          .enter()
          .append('circle')
          .attr('class', 'test-circle')
          .attr('cx', (d) => d * 15 + 50)
          .attr('cy', 150)
          .attr('r', 0)
          .style('fill', 'steelblue');

        circles.transition()
          .duration(500)
          .attr('r', 10)
          .transition()
          .duration(500)
          .attr('r', 0)
          .on('end', function() {
            d3.select(this).remove();

            cycleCount++;
            if (cycleCount < maxCycles) {
              setTimeout(runAnimationCycle, 100);
            } else {
              // Check memory usage after cleanup
              if (global.gc) {
                global.gc();
              }

              setTimeout(() => {
                const finalMemory = getMemoryUsage();
                const memoryIncrease = finalMemory - initialMemory;
                expect(memoryIncrease).toBeLessThan(MEMORY_LEAK_THRESHOLD);
                done();
              }, 200);
            }
          });
      };

      runAnimationCycle();
    });
  });

  describe('Animation Timing and Delays', () => {
    it('should handle staggered animations correctly', (done) => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 600)
        .attr('height', 400);

      const data = Array.from({ length: 10 }, (_, i) => i);
      const startTimes: number[] = [];
      let completedAnimations = 0;

      const circles = svg.selectAll('.stagger-circle')
        .data(data)
        .enter()
        .append('circle')
        .attr('class', 'stagger-circle')
        .attr('cx', 50)
        .attr('cy', (d) => d * 35 + 50)
        .attr('r', 15)
        .style('fill', 'orange');

      circles.transition()
        .delay((d, i) => i * 100) // 100ms delay between each
        .duration(300)
        .attr('cx', 500)
        .on('start', function(d, i) {
          startTimes[i] = performance.now();
        })
        .on('end', function(d, i) {
          completedAnimations++;

          if (completedAnimations === data.length) {
            // Verify staggered timing
            for (let i = 1; i < startTimes.length; i++) {
              const timeDiff = startTimes[i] - startTimes[i - 1];
              expect(timeDiff).toBeGreaterThan(90); // Allow some variance
              expect(timeDiff).toBeLessThan(110);
            }
            done();
          }
        });
    });

    it('should support transition scheduling and queuing', (done) => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      const rect = svg.append('rect')
        .attr('x', 50)
        .attr('y', 50)
        .attr('width', 50)
        .attr('height', 50)
        .style('fill', 'red');

      const transitions = [
        { attr: 'width', value: 100, duration: 200 },
        { attr: 'height', value: 100, duration: 200 },
        { attr: 'x', value: 100, duration: 200 },
        { style: 'fill', value: 'blue', duration: 200 }
      ];

      let transitionIndex = 0;
      const transitionTimes: number[] = [];

      const runNextTransition = () => {
        if (transitionIndex >= transitions.length) {
          // Verify timing consistency
          for (let i = 1; i < transitionTimes.length; i++) {
            const timeDiff = transitionTimes[i] - transitionTimes[i - 1];
            expect(timeDiff).toBeGreaterThan(180);
            expect(timeDiff).toBeLessThan(220);
          }
          done();
          return;
        }

        const transition = transitions[transitionIndex];
        const startTime = performance.now();

        let t = rect.transition().duration(transition.duration);

        if (transition.attr) {
          t = t.attr(transition.attr, transition.value);
        } else if (transition.style) {
          t = t.style(transition.style, transition.value);
        }

        t.on('end', () => {
          transitionTimes.push(performance.now() - startTime);
          transitionIndex++;
          setTimeout(runNextTransition, 10);
        });
      };

      runNextTransition();
    });
  });

  describe('Advanced Animation Patterns', () => {
    it('should support complex path animations', (done) => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      const pathData = [
        [50, 150],
        [150, 50],
        [250, 150],
        [350, 50]
      ];

      const line = d3.line()
        .x(d => d[0])
        .y(d => d[1])
        .curve(d3.curveBasis);

      const path = svg.append('path')
        .datum(pathData)
        .attr('d', line)
        .style('fill', 'none')
        .style('stroke', 'steelblue')
        .style('stroke-width', 3);

      const totalLength = (path.node() as SVGPathElement).getTotalLength();

      path
        .attr('stroke-dasharray', `0,${totalLength}`)
        .transition()
        .duration(2000)
        .ease(d3.easeLinear)
        .attr('stroke-dasharray', `${totalLength},${totalLength}`)
        .on('end', () => {
          expect(path.attr('stroke-dasharray')).toBe(`${totalLength},${totalLength}`);
          done();
        });
    });

    it('should handle morphing transitions between shapes', (done) => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      const data1 = [10, 20, 30, 40, 30, 20];
      const data2 = [40, 30, 20, 10, 20, 30];

      const xScale = d3.scaleLinear()
        .domain([0, data1.length - 1])
        .range([50, 350]);

      const yScale = d3.scaleLinear()
        .domain([0, 50])
        .range([250, 50]);

      const line = d3.line<number>()
        .x((d, i) => xScale(i))
        .y(d => yScale(d))
        .curve(d3.curveCardinal);

      const path = svg.append('path')
        .datum(data1)
        .attr('d', line)
        .style('fill', 'none')
        .style('stroke', 'steelblue')
        .style('stroke-width', 2);

      path.transition()
        .duration(1000)
        .attrTween('d', function() {
          const interpolate = d3.interpolateArray(data1, data2);
          return (t: number) => {
            const interpolatedData = interpolate(t);
            return line(interpolatedData);
          };
        })
        .on('end', () => {
          expect(path.attr('d')).toBeTruthy();
          done();
        });
    });

    it('should support particle system animations', (done) => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 600)
        .attr('height', 400);

      const particleCount = 30;
      const particles = Array.from({ length: particleCount }, () => ({
        x: 300,
        y: 200,
        vx: (Math.random() - 0.5) * 10,
        vy: (Math.random() - 0.5) * 10,
        life: 1.0
      }));

      const circles = svg.selectAll('.particle')
        .data(particles)
        .enter()
        .append('circle')
        .attr('class', 'particle')
        .attr('cx', d => d.x)
        .attr('cy', d => d.y)
        .attr('r', 3)
        .style('fill', 'orange')
        .style('opacity', 1);

      const animateParticles = () => {
        circles
          .datum(function(d: any) {
            d.x += d.vx;
            d.y += d.vy;
            d.life *= 0.95;
            return d;
          })
          .transition()
          .duration(50)
          .attr('cx', d => d.x)
          .attr('cy', d => d.y)
          .style('opacity', d => d.life)
          .on('end', function(d) {
            if (d.life > 0.1) {
              requestAnimationFrame(animateParticles);
            } else {
              done();
            }
          });
      };

      animateParticles();
    });
  });

  describe('Animation Cancellation and Cleanup', () => {
    it('should properly cancel all transitions on interrupt', () => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      const elements = svg.selectAll('.animated-element')
        .data(Array.from({ length: 20 }, (_, i) => i))
        .enter()
        .append('circle')
        .attr('class', 'animated-element')
        .attr('cx', 50)
        .attr('cy', (d) => d * 15 + 50)
        .attr('r', 10)
        .style('fill', 'red');

      let interruptCount = 0;

      elements.transition()
        .duration(2000)
        .attr('cx', 350)
        .on('interrupt', () => {
          interruptCount++;
        });

      // Interrupt all transitions after 200ms
      setTimeout(() => {
        elements.interrupt();

        setTimeout(() => {
          expect(interruptCount).toBe(20);

          // Verify elements are in intermediate positions
          elements.each(function() {
            const cx = parseFloat(d3.select(this).attr('cx'));
            expect(cx).toBeGreaterThan(50);
            expect(cx).toBeLessThan(350);
          });
        }, 100);
      }, 200);
    });

    it('should handle cleanup of custom tweens and event listeners', (done) => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 400)
        .attr('height', 300);

      let customTweenCalls = 0;
      let eventListenerCalls = 0;

      const circle = svg.append('circle')
        .attr('cx', 50)
        .attr('cy', 150)
        .attr('r', 20)
        .style('fill', 'blue');

      const transition = circle.transition()
        .duration(1000)
        .attr('cx', 350)
        .tween('custom', () => {
          return (t: number) => {
            customTweenCalls++;
          };
        })
        .on('start', () => {
          eventListenerCalls++;
        })
        .on('end', () => {
          eventListenerCalls++;

          // This should not be called due to interrupt
          expect(false).toBe(true);
        });

      setTimeout(() => {
        circle.interrupt();

        setTimeout(() => {
          expect(customTweenCalls).toBeGreaterThan(0);
          expect(eventListenerCalls).toBe(1); // Only start event
          done();
        }, 200);
      }, 200);
    });
  });

  describe('Frame Rate Consistency', () => {
    it('should maintain consistent frame timing', (done) => {
      const frameTimeTracker = new DetailedFrameTimeTracker();
      let animationId: number;

      const testAnimation = () => {
        frameTimeTracker.recordFrame();

        if (frameTimeTracker.getFrameCount() < 180) { // Test for ~3 seconds at 60fps
          animationId = requestAnimationFrame(testAnimation);
        } else {
          const stats = frameTimeTracker.getStatistics();

          expect(stats.averageFrameTime).toBeLessThan(FRAME_TIME_THRESHOLD);
          expect(stats.frameTimeVariance).toBeLessThan(5); // Low variance indicates consistency
          expect(stats.droppedFrames).toBeLessThan(stats.totalFrames * 0.1); // Less than 10% dropped frames

          done();
        }
      };

      testAnimation();
    });

    it('should handle concurrent animations without frame drops', (done) => {
      const svg = d3.select(container)
        .append('svg')
        .attr('width', 800)
        .attr('height', 600);

      const frameTimeTracker = new DetailedFrameTimeTracker();
      const elementCount = 50;
      let completedAnimations = 0;

      // Create multiple concurrent animations
      for (let i = 0; i < elementCount; i++) {
        const element = svg.append('rect')
          .attr('x', i * 15)
          .attr('y', Math.random() * 400 + 100)
          .attr('width', 10)
          .attr('height', 50)
          .style('fill', d3.interpolateRainbow(i / elementCount));

        element.transition()
          .duration(3000)
          .attr('y', Math.random() * 400 + 100)
          .attr('height', 20 + Math.random() * 80)
          .tween('frame-monitor', () => {
            return () => {
              frameTimeTracker.recordFrame();
            };
          })
          .on('end', () => {
            completedAnimations++;
            if (completedAnimations === elementCount) {
              const stats = frameTimeTracker.getStatistics();

              expect(stats.averageFrameTime).toBeLessThan(FRAME_TIME_THRESHOLD * 1.2); // Allow 20% variance for multiple animations
              expect(stats.droppedFrames).toBeLessThan(stats.totalFrames * 0.15); // Allow up to 15% dropped frames

              done();
            }
          });
      }
    });
  });

  // Helper Classes
  class FrameTimeTracker {
    private frameTimes: number[] = [];
    private lastFrameTime = 0;

    recordFrame(): void {
      const now = performance.now();
      if (this.lastFrameTime > 0) {
        this.frameTimes.push(now - this.lastFrameTime);
      }
      this.lastFrameTime = now;
    }

    getAverageFrameTime(): number {
      if (this.frameTimes.length === 0) return 0;
      return this.frameTimes.reduce((a, b) => a + b) / this.frameTimes.length;
    }

    reset(): void {
      this.frameTimes = [];
      this.lastFrameTime = 0;
    }
  }

  class DetailedFrameTimeTracker extends FrameTimeTracker {
    private frameCount = 0;
    private droppedFrameCount = 0;

    recordFrame(): void {
      super.recordFrame();
      this.frameCount++;

      // Count dropped frames (frame time > 1.5 * target frame time)
      const frameTimes = this.getFrameTimes();
      if (frameTimes.length > 0) {
        const lastFrameTime = frameTimes[frameTimes.length - 1];
        if (lastFrameTime > FRAME_TIME_THRESHOLD * 1.5) {
          this.droppedFrameCount++;
        }
      }
    }

    getFrameCount(): number {
      return this.frameCount;
    }

    getFrameTimes(): number[] {
      return [...this.frameTimes];
    }

    getStatistics() {
      const frameTimes = this.getFrameTimes();
      const averageFrameTime = this.getAverageFrameTime();

      const variance = frameTimes.reduce((sum, time) => {
        return sum + Math.pow(time - averageFrameTime, 2);
      }, 0) / frameTimes.length;

      return {
        totalFrames: this.frameCount,
        averageFrameTime,
        frameTimeVariance: Math.sqrt(variance),
        droppedFrames: this.droppedFrameCount,
        minFrameTime: Math.min(...frameTimes),
        maxFrameTime: Math.max(...frameTimes)
      };
    }

    reset(): void {
      super.reset();
      this.frameCount = 0;
      this.droppedFrameCount = 0;
    }

    private frameTimes: number[] = [];
  }

  // Helper function for memory usage
  function getMemoryUsage(): number {
    if (typeof process !== 'undefined' && process.memoryUsage) {
      return process.memoryUsage().heapUsed;
    }
    return 0;
  }
});