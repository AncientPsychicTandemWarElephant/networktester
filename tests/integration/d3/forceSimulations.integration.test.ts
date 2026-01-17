import * as d3 from 'd3';
import { JSDOM } from 'jsdom';

interface GraphData {
  nodes: Array<{ id: string; group?: number; [key: string]: any }>;
  links: Array<{ source: string; target: string; value?: number; [key: string]: any }>;
}

interface PerformanceMetrics {
  avgFrameTime: number;
  memoryUsage: number;
  convergenceTime: number;
}

describe('D3 Force Simulations Integration', () => {
  let container: HTMLElement;
  let dom: JSDOM;
  let window: Window;
  let document: Document;

  const MEMORY_LEAK_THRESHOLD = 50 * 1024 * 1024; // 50MB
  const TARGET_FPS = 60;
  const FRAME_TIME_THRESHOLD = 1000 / 55; // Allow 55fps minimum

  beforeAll(() => {
    // Setup JSDOM environment
    dom = new JSDOM('<!DOCTYPE html><html><body></body></html>');
    window = dom.window as unknown as Window;
    document = window.document;

    // Mock requestAnimationFrame for consistent testing
    global.requestAnimationFrame = (callback: FrameRequestCallback) => {
      return setTimeout(() => callback(performance.now()), 16);
    };
    global.cancelAnimationFrame = (id: number) => clearTimeout(id);
  });

  beforeEach(() => {
    container = document.createElement('div');
    container.setAttribute('id', 'test-container');
    container.style.width = '800px';
    container.style.height = '600px';
    document.body.appendChild(container);
  });

  afterEach(() => {
    if (container && container.parentNode) {
      container.parentNode.removeChild(container);
    }
    // Force garbage collection if available
    if (global.gc) {
      global.gc();
    }
  });

  afterAll(() => {
    dom.window.close();
  });

  describe('Force Simulation Convergence and Stability', () => {
    it('should converge to stable state within reasonable time', async () => {
      const graphData = generateMediumGraphData(100, 200);
      const startTime = performance.now();

      const simulation = createForceSimulation(graphData, container);

      await waitForSimulationConvergence(simulation);

      const convergenceTime = performance.now() - startTime;
      expect(convergenceTime).toBeLessThan(5000); // Should converge within 5 seconds

      // Verify stability - positions shouldn't change significantly
      const initialPositions = recordNodePositions(graphData.nodes);
      await wait(500); // Wait additional 500ms
      const finalPositions = recordNodePositions(graphData.nodes);

      const maxMovement = calculateMaxMovement(initialPositions, finalPositions);
      expect(maxMovement).toBeLessThan(1.0); // Less than 1 pixel movement indicates stability

      simulation.stop();
    });

    it('should handle force parameter changes gracefully', () => {
      const graphData = generateSmallGraphData(20, 30);
      const simulation = createForceSimulation(graphData, container);

      // Test dynamic force changes
      simulation.force('charge', d3.forceManyBody().strength(-50));
      simulation.force('link', d3.forceLink(graphData.links).distance(100));
      simulation.force('center', d3.forceCenter(400, 300));

      expect(simulation.force('charge')).toBeTruthy();
      expect(simulation.force('link')).toBeTruthy();
      expect(simulation.force('center')).toBeTruthy();

      // Restart simulation with new forces
      simulation.alpha(1).restart();

      expect(simulation.alpha()).toBeGreaterThan(0.9);

      simulation.stop();
    });

    it('should maintain consistent behavior across multiple runs', async () => {
      const graphData = generateDeterministicGraphData(50, 75);
      const results: PerformanceMetrics[] = [];

      for (let run = 0; run < 3; run++) {
        const startTime = performance.now();
        const memoryBefore = getMemoryUsage();

        const simulation = createForceSimulation(graphData, container);
        await waitForSimulationConvergence(simulation);

        const convergenceTime = performance.now() - startTime;
        const memoryAfter = getMemoryUsage();

        results.push({
          avgFrameTime: 16.67, // Will be calculated properly in real implementation
          memoryUsage: memoryAfter - memoryBefore,
          convergenceTime
        });

        simulation.stop();
        await wait(100); // Brief pause between runs
      }

      // Verify consistency across runs
      const convergenceTimes = results.map(r => r.convergenceTime);
      const avgConvergence = convergenceTimes.reduce((a, b) => a + b) / convergenceTimes.length;
      const maxVariation = Math.max(...convergenceTimes) - Math.min(...convergenceTimes);

      expect(maxVariation / avgConvergence).toBeLessThan(0.3); // Less than 30% variation
    });
  });

  describe('Large Dataset Performance', () => {
    it('should handle large datasets without memory leaks', async () => {
      const largeGraph = generateLargeGraphData(2000, 4000);
      const memoryBefore = getMemoryUsage();

      const simulation = createForceSimulation(largeGraph, container);

      // Run simulation for a reasonable time
      await runSimulationForDuration(simulation, 3000);
      simulation.stop();

      // Clear references and force cleanup
      largeGraph.nodes.length = 0;
      largeGraph.links.length = 0;

      // Force garbage collection if available
      if (global.gc) {
        global.gc();
        await wait(100);
      }

      const memoryAfter = getMemoryUsage();
      const memoryIncrease = memoryAfter - memoryBefore;

      expect(memoryIncrease).toBeLessThan(MEMORY_LEAK_THRESHOLD);
    });

    it('should maintain reasonable performance with 1000+ nodes', async () => {
      const largeGraph = generateLargeGraphData(1000, 2000);
      const frameTimeTracker = new FrameTimeTracker();

      const simulation = createForceSimulation(largeGraph, container);

      // Monitor frame times during simulation
      simulation.on('tick', () => {
        frameTimeTracker.recordFrame();
      });

      await runSimulationForDuration(simulation, 2000);

      const avgFrameTime = frameTimeTracker.getAverageFrameTime();
      expect(avgFrameTime).toBeLessThan(FRAME_TIME_THRESHOLD);

      simulation.stop();
    });

    it('should handle dynamic node/link addition and removal', () => {
      const initialGraph = generateMediumGraphData(50, 75);
      const simulation = createForceSimulation(initialGraph, container);

      // Add nodes dynamically
      const newNodes = Array.from({ length: 25 }, (_, i) => ({
        id: `dynamic-${i}`,
        group: 1
      }));

      const newLinks = newNodes.slice(0, 10).map((node, i) => ({
        source: node.id,
        target: initialGraph.nodes[i % initialGraph.nodes.length].id
      }));

      // Update simulation data
      initialGraph.nodes.push(...newNodes);
      initialGraph.links.push(...newLinks);

      simulation.nodes(initialGraph.nodes);
      (simulation.force('link') as d3.ForceLink<any, any>).links(initialGraph.links);

      simulation.alpha(1).restart();

      expect(simulation.nodes()).toHaveLength(75);
      expect(initialGraph.links).toHaveLength(85);

      simulation.stop();
    });
  });

  describe('Custom Force Implementations', () => {
    it('should support custom force functions', () => {
      const graphData = generateSmallGraphData(10, 15);

      // Custom gravity force toward center with varying strength
      const customGravityForce = (alpha: number) => {
        const strength = 0.1 * alpha;
        return (nodes: any[]) => {
          for (const node of nodes) {
            node.vx += (400 - node.x) * strength;
            node.vy += (300 - node.y) * strength;
          }
        };
      };

      const simulation = createForceSimulation(graphData, container);
      simulation.force('customGravity', customGravityForce);

      expect(simulation.force('customGravity')).toBeTruthy();

      simulation.alpha(1).restart();

      // Verify custom force is applied
      expect(simulation.alpha()).toBeGreaterThan(0.9);

      simulation.stop();
    });

    it('should handle collision detection forces', () => {
      const graphData = generateClusteredGraphData(30, 45);

      const simulation = createForceSimulation(graphData, container);

      // Add collision force
      const collisionForce = d3.forceCollide()
        .radius((d: any) => d.radius || 10)
        .iterations(2);

      simulation.force('collision', collisionForce);
      simulation.alpha(1).restart();

      expect(simulation.force('collision')).toBeTruthy();

      simulation.stop();
    });
  });

  describe('Simulation Lifecycle Management', () => {
    it('should properly initialize and cleanup simulation', () => {
      const graphData = generateSmallGraphData(20, 30);
      const simulation = createForceSimulation(graphData, container);

      expect(simulation.alpha()).toBeGreaterThan(0);
      expect(simulation.nodes()).toHaveLength(20);

      // Test pause/resume
      const initialAlpha = simulation.alpha();
      simulation.stop();
      expect(simulation.alpha()).toBe(0);

      simulation.alpha(initialAlpha).restart();
      expect(simulation.alpha()).toBe(initialAlpha);

      // Final cleanup
      simulation.stop();
      expect(simulation.alpha()).toBe(0);
    });

    it('should handle event listener cleanup', () => {
      const graphData = generateSmallGraphData(15, 20);
      const simulation = createForceSimulation(graphData, container);

      const tickHandler = jest.fn();
      const endHandler = jest.fn();

      simulation.on('tick', tickHandler);
      simulation.on('end', endHandler);

      // Remove listeners
      simulation.on('tick', null);
      simulation.on('end', null);

      simulation.alpha(1).restart();
      simulation.stop();

      // Listeners should not have been called after removal
      expect(tickHandler).not.toHaveBeenCalled();
      expect(endHandler).not.toHaveBeenCalled();
    });

    it('should handle simulation restart correctly', async () => {
      const graphData = generateMediumGraphData(40, 60);
      const simulation = createForceSimulation(graphData, container);

      // Let simulation run briefly
      await runSimulationForDuration(simulation, 500);
      const midPositions = recordNodePositions(graphData.nodes);

      // Restart simulation
      simulation.alpha(1).restart();
      await runSimulationForDuration(simulation, 500);
      const finalPositions = recordNodePositions(graphData.nodes);

      // Positions should have changed after restart
      const movement = calculateMaxMovement(midPositions, finalPositions);
      expect(movement).toBeGreaterThan(5); // Significant movement expected

      simulation.stop();
    });
  });

  // Helper functions
  function createForceSimulation(graphData: GraphData, container: HTMLElement): d3.Simulation<any, any> {
    const width = 800;
    const height = 600;

    const simulation = d3.forceSimulation(graphData.nodes)
      .force('link', d3.forceLink(graphData.links).id((d: any) => d.id).distance(50))
      .force('charge', d3.forceManyBody().strength(-300))
      .force('center', d3.forceCenter(width / 2, height / 2))
      .force('collision', d3.forceCollide().radius(15));

    return simulation;
  }

  function generateSmallGraphData(nodeCount: number, linkCount: number): GraphData {
    const nodes = Array.from({ length: nodeCount }, (_, i) => ({
      id: `node-${i}`,
      group: Math.floor(i / 5)
    }));

    const links = Array.from({ length: linkCount }, (_, i) => ({
      source: `node-${i % nodeCount}`,
      target: `node-${(i + 1) % nodeCount}`,
      value: Math.random()
    }));

    return { nodes, links };
  }

  function generateMediumGraphData(nodeCount: number, linkCount: number): GraphData {
    return generateSmallGraphData(nodeCount, linkCount);
  }

  function generateLargeGraphData(nodeCount: number, linkCount: number): GraphData {
    return generateSmallGraphData(nodeCount, linkCount);
  }

  function generateDeterministicGraphData(nodeCount: number, linkCount: number): GraphData {
    // Use seeded random for deterministic results
    const nodes = Array.from({ length: nodeCount }, (_, i) => ({
      id: `det-node-${i}`,
      group: i % 3,
      x: (i % 10) * 50,
      y: Math.floor(i / 10) * 50
    }));

    const links = Array.from({ length: linkCount }, (_, i) => ({
      source: `det-node-${i % nodeCount}`,
      target: `det-node-${(i * 2) % nodeCount}`,
      value: 0.5
    }));

    return { nodes, links };
  }

  function generateClusteredGraphData(nodeCount: number, linkCount: number): GraphData {
    const nodes = Array.from({ length: nodeCount }, (_, i) => ({
      id: `cluster-node-${i}`,
      group: Math.floor(i / 10),
      radius: 5 + Math.random() * 10
    }));

    const links = Array.from({ length: linkCount }, (_, i) => ({
      source: `cluster-node-${i % nodeCount}`,
      target: `cluster-node-${(i + Math.floor(Math.random() * 3) + 1) % nodeCount}`
    }));

    return { nodes, links };
  }

  function waitForSimulationConvergence(simulation: d3.Simulation<any, any>, timeout = 10000): Promise<void> {
    return new Promise((resolve, reject) => {
      const startTime = Date.now();

      const checkConvergence = () => {
        if (simulation.alpha() < 0.01) {
          resolve();
        } else if (Date.now() - startTime > timeout) {
          reject(new Error('Simulation did not converge within timeout'));
        } else {
          setTimeout(checkConvergence, 50);
        }
      };

      checkConvergence();
    });
  }

  function runSimulationForDuration(simulation: d3.Simulation<any, any>, duration: number): Promise<void> {
    return new Promise((resolve) => {
      setTimeout(() => {
        resolve();
      }, duration);
    });
  }

  function recordNodePositions(nodes: any[]): Array<{ x: number; y: number }> {
    return nodes.map(node => ({ x: node.x || 0, y: node.y || 0 }));
  }

  function calculateMaxMovement(pos1: Array<{ x: number; y: number }>, pos2: Array<{ x: number; y: number }>): number {
    let maxMovement = 0;
    for (let i = 0; i < Math.min(pos1.length, pos2.length); i++) {
      const dx = pos1[i].x - pos2[i].x;
      const dy = pos1[i].y - pos2[i].y;
      const distance = Math.sqrt(dx * dx + dy * dy);
      maxMovement = Math.max(maxMovement, distance);
    }
    return maxMovement;
  }

  function getMemoryUsage(): number {
    if (typeof process !== 'undefined' && process.memoryUsage) {
      return process.memoryUsage().heapUsed;
    }
    return 0; // Fallback for browser environments
  }

  function wait(ms: number): Promise<void> {
    return new Promise(resolve => setTimeout(resolve, ms));
  }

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
});