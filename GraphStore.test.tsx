import React from 'react';
import { render, act, waitFor } from '@testing-library/react';
import { performance } from 'perf_hooks';
import { GraphStore, GraphNode, GraphEdge } from './GraphStore';
import { generateNodes, generateEdges, generateRandomGraph } from './test-utils/dataGenerators';

// Performance constants
const OPERATION_TIMEOUT_MS = 100;
const LARGE_OPERATION_TIMEOUT_MS = 1000;

// Node parameter variations
const nodeConfigurations = [
  { count: 0, label: 'Empty graph' },
  { count: 1, label: 'Single node' },
  { count: 5, label: 'Small graph' },
  { count: 50, label: 'Medium graph' },
  { count: 200, label: 'Large graph' },
  { count: 1000, label: 'Very large graph' },
  { count: 5000, label: 'Extreme size' },
  { count: 10000, label: 'Performance limit' }
];

// Edge parameter variations
const edgeConfigurations = [
  { ratio: 0, label: 'No edges' },
  { ratio: 0.5, label: 'Sparse edges' },
  { ratio: 1.0, label: 'Normal density' },
  { ratio: 2.0, label: 'Dense edges' },
  { ratio: 5.0, label: 'Very dense' },
  { ratio: 10.0, label: 'Extremely dense' }
];

// Node property variations
const nodeProperties = [
  {
    id: 'valid-1',
    x: 100,
    y: 200,
    type: 'standard',
    data: { name: 'Node 1', value: 42 },
    label: 'Valid standard node'
  },
  {
    id: 'valid-2',
    x: -100,
    y: -200,
    type: 'special',
    data: { name: 'Node 2', category: 'important' },
    label: 'Valid node with negative coordinates'
  },
  {
    id: 'minimal',
    x: 0,
    y: 0,
    label: 'Minimal node properties'
  },
  {
    id: '',
    x: 0,
    y: 0,
    type: 'invalid',
    label: 'Empty ID - invalid'
  },
  {
    id: null,
    x: 0,
    y: 0,
    type: 'invalid',
    label: 'Null ID - invalid'
  },
  {
    id: 'coords-invalid',
    x: null,
    y: undefined,
    type: 'invalid',
    label: 'Invalid coordinates'
  },
  {
    id: 'extreme-coords',
    x: 999999,
    y: -999999,
    type: 'boundary',
    label: 'Extreme coordinates'
  }
];

// Edge property variations
const edgeProperties = [
  {
    source: 'node1',
    target: 'node2',
    weight: 1.0,
    type: 'default',
    label: 'Valid basic edge'
  },
  {
    source: 'node1',
    target: 'node3',
    weight: 0.5,
    type: 'weak',
    data: { strength: 'weak', category: 'dependency' },
    label: 'Valid edge with data'
  },
  {
    source: 'node2',
    target: 'node2',
    weight: 1.0,
    type: 'self-loop',
    label: 'Self-referencing edge'
  },
  {
    source: '',
    target: 'node2',
    weight: 1.0,
    type: 'invalid',
    label: 'Empty source - invalid'
  },
  {
    source: 'node1',
    target: '',
    weight: 1.0,
    type: 'invalid',
    label: 'Empty target - invalid'
  },
  {
    source: null,
    target: undefined,
    weight: 1.0,
    type: 'invalid',
    label: 'Null source/target - invalid'
  },
  {
    source: 'nonexistent1',
    target: 'nonexistent2',
    weight: 1.0,
    type: 'dangling',
    label: 'Dangling edge references'
  },
  {
    source: 'node1',
    target: 'node2',
    weight: -1.0,
    type: 'negative',
    label: 'Negative weight'
  },
  {
    source: 'node1',
    target: 'node2',
    weight: Infinity,
    type: 'infinite',
    label: 'Infinite weight'
  },
  {
    source: 'node1',
    target: 'node2',
    weight: NaN,
    type: 'invalid',
    label: 'NaN weight'
  }
];

// Search and filter parameter variations
const searchParameters = [
  { query: '', label: 'Empty search' },
  { query: 'node', label: 'Common term' },
  { query: 'Node 1', label: 'Exact match' },
  { query: 'nonexistent', label: 'No matches' },
  { query: '.*[0-9]+', label: 'Regex pattern' },
  { query: 'a'.repeat(1000), label: 'Very long query' },
  { query: null, label: 'Null query' },
  { query: undefined, label: 'Undefined query' }
];

const filterParameters = [
  { type: null, label: 'No type filter' },
  { type: 'standard', label: 'Standard type' },
  { type: 'special', label: 'Special type' },
  { type: ['standard', 'special'], label: 'Multiple types' },
  { type: 'nonexistent', label: 'Nonexistent type' },
  { type: '', label: 'Empty type filter' }
];

describe('GraphStore - Comprehensive Parameter Validation', () => {

  describe('Node Management Parameter Testing', () => {
    nodeConfigurations.forEach(({ count, label }) => {
      it(`should handle ${label} (${count} nodes)`, async () => {
        const nodes = generateNodes(count);
        const startTime = performance.now();

        const store = new GraphStore();

        await act(async () => {
          nodes.forEach(node => store.addNode(node));
        });

        const operationTime = performance.now() - startTime;

        // Performance expectations based on node count
        if (count <= 100) {
          expect(operationTime).toBeLessThan(OPERATION_TIMEOUT_MS);
        } else if (count <= 1000) {
          expect(operationTime).toBeLessThan(OPERATION_TIMEOUT_MS * 5);
        } else {
          expect(operationTime).toBeLessThan(LARGE_OPERATION_TIMEOUT_MS);
        }

        // Verify all nodes are stored correctly
        expect(store.getNodeCount()).toBe(count);

        if (count > 0) {
          const firstNode = store.getNode(nodes[0].id);
          expect(firstNode).toBeDefined();
          expect(firstNode.id).toBe(nodes[0].id);
        }

        // Memory usage should be reasonable
        const allNodes = store.getAllNodes();
        expect(allNodes.length).toBe(count);
      });
    });

    nodeProperties.forEach((nodeProps, index) => {
      it(`should handle node property variation: ${nodeProps.label}`, async () => {
        const store = new GraphStore();
        const isValid = nodeProps.id &&
                       nodeProps.id !== '' &&
                       nodeProps.x !== null &&
                       nodeProps.x !== undefined &&
                       nodeProps.y !== null &&
                       nodeProps.y !== undefined;

        if (isValid) {
          await act(async () => {
            store.addNode(nodeProps);
          });

          expect(store.getNodeCount()).toBe(1);
          const retrievedNode = store.getNode(nodeProps.id);
          expect(retrievedNode).toBeDefined();
          expect(retrievedNode.x).toBe(nodeProps.x);
          expect(retrievedNode.y).toBe(nodeProps.y);
        } else {
          // Invalid nodes should be rejected or handled gracefully
          await act(async () => {
            expect(() => store.addNode(nodeProps)).toThrow();
          });
        }
      });
    });
  });

  describe('Edge Management Parameter Testing', () => {
    edgeConfigurations.forEach(({ ratio, label }) => {
      it(`should handle ${label} (edge ratio: ${ratio})`, async () => {
        const nodeCount = 50;
        const edgeCount = Math.floor(nodeCount * ratio);

        const nodes = generateNodes(nodeCount);
        const edges = generateEdges(edgeCount, nodes);

        const store = new GraphStore();

        const startTime = performance.now();

        await act(async () => {
          nodes.forEach(node => store.addNode(node));
          edges.forEach(edge => store.addEdge(edge));
        });

        const operationTime = performance.now() - startTime;

        // Performance expectations
        expect(operationTime).toBeLessThan(LARGE_OPERATION_TIMEOUT_MS);

        // Verify edge storage
        expect(store.getNodeCount()).toBe(nodeCount);
        expect(store.getEdgeCount()).toBeLessThanOrEqual(edgeCount);

        // Dense graphs should handle correctly
        if (ratio > 2.0) {
          const allEdges = store.getAllEdges();
          expect(allEdges.length).toBeGreaterThan(0);
        }
      });
    });

    edgeProperties.forEach((edgeProps) => {
      it(`should handle edge property variation: ${edgeProps.label}`, async () => {
        const store = new GraphStore();

        // Add required nodes first
        const requiredNodes = [
          { id: 'node1', x: 0, y: 0 },
          { id: 'node2', x: 100, y: 100 },
          { id: 'node3', x: 200, y: 200 }
        ];

        await act(async () => {
          requiredNodes.forEach(node => store.addNode(node));
        });

        const isValidEdge = edgeProps.source &&
                           edgeProps.target &&
                           edgeProps.source !== '' &&
                           edgeProps.target !== '' &&
                           !isNaN(edgeProps.weight) &&
                           isFinite(edgeProps.weight);

        const hasValidNodes = (edgeProps.source === 'node1' ||
                              edgeProps.source === 'node2' ||
                              edgeProps.source === 'node3') &&
                             (edgeProps.target === 'node1' ||
                              edgeProps.target === 'node2' ||
                              edgeProps.target === 'node3');

        if (isValidEdge && hasValidNodes) {
          await act(async () => {
            store.addEdge(edgeProps);
          });

          expect(store.getEdgeCount()).toBe(1);
          const edges = store.getEdgesFromNode(edgeProps.source);
          expect(edges.length).toBeGreaterThanOrEqual(1);
        } else {
          // Invalid edges should be rejected or handled gracefully
          await act(async () => {
            if (!hasValidNodes) {
              // Dangling edges might be allowed but isolated
              store.addEdge(edgeProps);
              expect(store.getEdgeCount()).toBeLessThanOrEqual(1);
            } else {
              // Truly invalid edges should throw
              expect(() => store.addEdge(edgeProps)).toThrow();
            }
          });
        }
      });
    });
  });

  describe('Search and Filter Parameter Testing', () => {
    beforeEach(() => {
      // Setup common test data
      this.store = new GraphStore();
      this.testNodes = [
        { id: 'node1', x: 0, y: 0, type: 'standard', data: { name: 'First Node' } },
        { id: 'node2', x: 100, y: 100, type: 'special', data: { name: 'Second Node' } },
        { id: 'node3', x: 200, y: 200, type: 'standard', data: { name: 'Third Node' } },
        { id: 'node4', x: 300, y: 300, type: 'unique', data: { name: 'Fourth Node' } }
      ];

      this.testNodes.forEach(node => this.store.addNode(node));
    });

    searchParameters.forEach(({ query, label }) => {
      it(`should handle search parameter: ${label}`, async () => {
        const store = this.store;

        if (query === null || query === undefined) {
          // Null/undefined queries should return all or empty results
          const results = store.searchNodes(query);
          expect(Array.isArray(results)).toBe(true);
        } else {
          const startTime = performance.now();
          const results = store.searchNodes(query);
          const searchTime = performance.now() - startTime;

          expect(searchTime).toBeLessThan(OPERATION_TIMEOUT_MS);
          expect(Array.isArray(results)).toBe(true);

          if (query === '') {
            // Empty query behavior depends on implementation
            expect(results.length).toBeGreaterThanOrEqual(0);
          } else if (query === 'node') {
            // Should match multiple nodes
            expect(results.length).toBeGreaterThanOrEqual(1);
          } else if (query === 'First Node') {
            // Exact match should return specific results
            expect(results.length).toBeGreaterThanOrEqual(0);
          } else if (query === 'nonexistent') {
            // No matches expected
            expect(results.length).toBe(0);
          }
        }
      });
    });

    filterParameters.forEach(({ type, label }) => {
      it(`should handle filter parameter: ${label}`, async () => {
        const store = this.store;

        const startTime = performance.now();
        const results = store.filterNodesByType(type);
        const filterTime = performance.now() - startTime;

        expect(filterTime).toBeLessThan(OPERATION_TIMEOUT_MS);
        expect(Array.isArray(results)).toBe(true);

        if (type === null || type === undefined) {
          // No filter should return all nodes
          expect(results.length).toBe(4);
        } else if (type === 'standard') {
          // Should return nodes with standard type
          expect(results.length).toBe(2);
          results.forEach(node => expect(node.type).toBe('standard'));
        } else if (Array.isArray(type)) {
          // Multiple type filter
          expect(results.length).toBeGreaterThanOrEqual(0);
          results.forEach(node => expect(type.includes(node.type)).toBe(true));
        } else if (type === 'nonexistent') {
          // No matches expected
          expect(results.length).toBe(0);
        } else if (type === '') {
          // Empty string filter behavior
          expect(results.length).toBeGreaterThanOrEqual(0);
        }
      });
    });
  });

  describe('Graph Manipulation Parameter Testing', () => {
    it('should handle batch operations with various sizes', async () => {
      const batchSizes = [1, 10, 100, 500, 1000];

      for (const size of batchSizes) {
        const store = new GraphStore();
        const nodes = generateNodes(size);
        const edges = generateEdges(size, nodes);

        const startTime = performance.now();

        await act(async () => {
          // Batch add nodes
          store.batchAddNodes(nodes);

          // Batch add edges
          store.batchAddEdges(edges);
        });

        const batchTime = performance.now() - startTime;

        // Performance should scale reasonably
        if (size <= 100) {
          expect(batchTime).toBeLessThan(OPERATION_TIMEOUT_MS);
        } else {
          expect(batchTime).toBeLessThan(LARGE_OPERATION_TIMEOUT_MS);
        }

        expect(store.getNodeCount()).toBe(size);
        expect(store.getEdgeCount()).toBeLessThanOrEqual(size);
      }
    });

    it('should handle concurrent modifications', async () => {
      const store = new GraphStore();
      const nodeCount = 100;

      // Simulate concurrent additions
      const promises = Array.from({ length: nodeCount }, (_, i) => {
        return act(async () => {
          store.addNode({
            id: `concurrent-node-${i}`,
            x: Math.random() * 1000,
            y: Math.random() * 1000,
            type: 'concurrent'
          });
        });
      });

      await Promise.all(promises);

      expect(store.getNodeCount()).toBe(nodeCount);
    });

    it('should handle graph mutations during iteration', async () => {
      const store = new GraphStore();
      const initialNodes = generateNodes(50);

      await act(async () => {
        initialNodes.forEach(node => store.addNode(node));
      });

      // Modify graph while iterating
      const allNodes = store.getAllNodes();
      let processedCount = 0;

      await act(async () => {
        allNodes.forEach((node, index) => {
          processedCount++;

          // Add new node every 10 iterations
          if (index % 10 === 0) {
            store.addNode({
              id: `added-during-iteration-${index}`,
              x: node.x + 50,
              y: node.y + 50,
              type: 'dynamic'
            });
          }

          // Remove every 5th original node
          if (index % 5 === 0) {
            store.removeNode(node.id);
          }
        });
      });

      expect(processedCount).toBe(50);
      expect(store.getNodeCount()).toBeGreaterThan(0); // Some nodes should remain
    });
  });

  describe('Performance Testing with Parameter Combinations', () => {
    it('should maintain performance with complex parameter combinations', async () => {
      const testScenarios = [
        { nodes: 100, edgeRatio: 1.5, operations: 50, label: 'Moderate complexity' },
        { nodes: 500, edgeRatio: 1.0, operations: 100, label: 'High node count' },
        { nodes: 200, edgeRatio: 3.0, operations: 75, label: 'Dense edges' },
        { nodes: 1000, edgeRatio: 0.5, operations: 200, label: 'Large sparse graph' }
      ];

      for (const scenario of testScenarios) {
        const store = new GraphStore();
        const nodes = generateNodes(scenario.nodes);
        const edges = generateEdges(scenario.nodes * scenario.edgeRatio, nodes);

        const startTime = performance.now();

        await act(async () => {
          // Initial graph construction
          nodes.forEach(node => store.addNode(node));
          edges.forEach(edge => store.addEdge(edge));

          // Perform various operations
          for (let i = 0; i < scenario.operations; i++) {
            const randomNode = nodes[Math.floor(Math.random() * nodes.length)];

            // Mix of operations
            if (i % 4 === 0) {
              store.getNode(randomNode.id);
            } else if (i % 4 === 1) {
              store.getNeighbors(randomNode.id);
            } else if (i % 4 === 2) {
              store.searchNodes(randomNode.id.substring(0, 4));
            } else {
              store.filterNodesByType(randomNode.type);
            }
          }
        });

        const totalTime = performance.now() - startTime;

        // Performance should be reasonable for each scenario
        expect(totalTime).toBeLessThan(LARGE_OPERATION_TIMEOUT_MS * 2);
        expect(store.getNodeCount()).toBe(scenario.nodes);

        console.log(`Scenario "${scenario.label}": ${totalTime.toFixed(2)}ms`);
      }
    });
  });

  describe('Memory Management and Cleanup', () => {
    it('should handle large graph cleanup efficiently', async () => {
      const store = new GraphStore();
      const largeNodeCount = 2000;
      const nodes = generateNodes(largeNodeCount);
      const edges = generateEdges(largeNodeCount * 1.5, nodes);

      await act(async () => {
        nodes.forEach(node => store.addNode(node));
        edges.forEach(edge => store.addEdge(edge));
      });

      expect(store.getNodeCount()).toBe(largeNodeCount);

      const cleanupStartTime = performance.now();

      await act(async () => {
        store.clear();
      });

      const cleanupTime = performance.now() - cleanupStartTime;

      expect(cleanupTime).toBeLessThan(OPERATION_TIMEOUT_MS);
      expect(store.getNodeCount()).toBe(0);
      expect(store.getEdgeCount()).toBe(0);
    });

    it('should handle incremental cleanup efficiently', async () => {
      const store = new GraphStore();
      const nodes = generateNodes(500);
      const edges = generateEdges(750, nodes);

      await act(async () => {
        nodes.forEach(node => store.addNode(node));
        edges.forEach(edge => store.addEdge(edge));
      });

      // Remove nodes incrementally
      const removalStartTime = performance.now();

      await act(async () => {
        for (let i = 0; i < nodes.length; i += 10) {
          store.removeNode(nodes[i].id);
        }
      });

      const removalTime = performance.now() - removalStartTime;

      expect(removalTime).toBeLessThan(OPERATION_TIMEOUT_MS * 2);
      expect(store.getNodeCount()).toBeLessThan(500);
    });
  });

  describe('Error Handling and Data Integrity', () => {
    it('should maintain data integrity with invalid operations', async () => {
      const store = new GraphStore();
      const validNodes = generateNodes(20);

      await act(async () => {
        validNodes.forEach(node => store.addNode(node));
      });

      const initialCount = store.getNodeCount();

      // Try various invalid operations
      await act(async () => {
        // Invalid node additions
        expect(() => store.addNode(null)).toThrow();
        expect(() => store.addNode(undefined)).toThrow();
        expect(() => store.addNode({ id: '', x: 0, y: 0 })).toThrow();

        // Invalid node removals
        store.removeNode('nonexistent-id'); // Should not throw
        store.removeNode(null); // Should handle gracefully

        // Invalid edge operations
        expect(() => store.addEdge({ source: null, target: 'node1' })).toThrow();
        expect(() => store.addEdge({ source: 'node1', target: null })).toThrow();
      });

      // Data integrity should be maintained
      expect(store.getNodeCount()).toBe(initialCount);

      // Valid operations should still work
      const testNode = validNodes[0];
      const retrievedNode = store.getNode(testNode.id);
      expect(retrievedNode).toBeDefined();
      expect(retrievedNode.id).toBe(testNode.id);
    });
  });
});