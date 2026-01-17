import {
  normalizeGraphData,
  flattenTreeStructure,
  nestTreeStructure,
  aggregateNodeData,
  filterGraphData,
  transformTechTreeData,
  processTimelineData
} from '../../src/utils/dataTransformers';

interface GraphNode {
  id: string;
  name: string;
  type: string;
  data?: any;
  children?: GraphNode[];
  x?: number;
  y?: number;
}

interface GraphEdge {
  id: string;
  source: string;
  target: string;
  type?: string;
  weight?: number;
}

interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
  metadata?: any;
}

interface TreeNode {
  id: string;
  name: string;
  children?: TreeNode[];
  parent?: string;
  level?: number;
  path?: string[];
}

// Mock data generators
const generateLargeGraphData = (nodeCount: number): GraphData => {
  const nodes: GraphNode[] = [];
  const edges: GraphEdge[] = [];

  for (let i = 0; i < nodeCount; i++) {
    nodes.push({
      id: `node-${i}`,
      name: `Node ${i}`,
      type: i % 3 === 0 ? 'product' : i % 3 === 1 ? 'technology' : 'milestone',
      data: { value: Math.random() * 100, priority: Math.floor(Math.random() * 5) }
    });

    if (i > 0) {
      edges.push({
        id: `edge-${i}`,
        source: `node-${Math.floor(Math.random() * i)}`,
        target: `node-${i}`,
        weight: Math.random()
      });
    }
  }

  return { nodes, edges };
};

const generateTreeData = (depth: number, branchFactor: number): TreeNode => {
  const createNode = (id: string, level: number): TreeNode => {
    const node: TreeNode = {
      id,
      name: `Node ${id}`,
      level,
      children: []
    };

    if (level < depth) {
      for (let i = 0; i < branchFactor; i++) {
        const childId = `${id}-${i}`;
        const child = createNode(childId, level + 1);
        child.parent = id;
        node.children!.push(child);
      }
    }

    return node;
  };

  return createNode('root', 0);
};

describe('dataTransformers', () => {
  describe('normalizeGraphData', () => {
    it('should handle valid graph data with complete structure', () => {
      const input: GraphData = {
        nodes: [
          { id: 'n1', name: 'Node 1', type: 'product', x: 100, y: 200 },
          { id: 'n2', name: 'Node 2', type: 'technology', x: 300, y: 400 }
        ],
        edges: [
          { id: 'e1', source: 'n1', target: 'n2', weight: 0.8 }
        ],
        metadata: { version: '1.0', created: new Date().toISOString() }
      };

      const result = normalizeGraphData(input);

      expect(result).toHaveProperty('nodes');
      expect(result).toHaveProperty('edges');
      expect(result.nodes).toHaveLength(2);
      expect(result.edges).toHaveLength(1);
      expect(result.nodes[0]).toHaveProperty('id', 'n1');
      expect(result.nodes[0]).toHaveProperty('name', 'Node 1');
      expect(result.edges[0]).toHaveProperty('source', 'n1');
      expect(result.edges[0]).toHaveProperty('target', 'n2');
    });

    it('should handle minimal graph data', () => {
      const input: GraphData = {
        nodes: [{ id: 'n1', name: 'Node 1', type: 'product' }],
        edges: []
      };

      const result = normalizeGraphData(input);

      expect(result.nodes).toHaveLength(1);
      expect(result.edges).toHaveLength(0);
      expect(result.nodes[0].x).toBeDefined();
      expect(result.nodes[0].y).toBeDefined();
    });

    it('should handle malformed data gracefully', () => {
      const malformedInputs = [
        null,
        undefined,
        {},
        { nodes: null },
        { edges: null },
        { nodes: [], edges: null },
        { nodes: [{ id: null }], edges: [] },
        { nodes: [{}], edges: [] },
        { nodes: [], edges: [{ source: 'missing', target: 'also-missing' }] }
      ];

      malformedInputs.forEach((input, index) => {
        expect(() => normalizeGraphData(input as any)).not.toThrow();
        const result = normalizeGraphData(input as any);
        expect(result).toHaveProperty('nodes');
        expect(result).toHaveProperty('edges');
        expect(Array.isArray(result.nodes)).toBe(true);
        expect(Array.isArray(result.edges)).toBe(true);
      });
    });

    it('should process large datasets efficiently', () => {
      const largeData = generateLargeGraphData(5000);
      const startTime = performance.now();
      const result = normalizeGraphData(largeData);
      const endTime = performance.now();

      expect(endTime - startTime).toBeLessThan(100); // 100ms threshold
      expect(result.nodes).toHaveLength(5000);
      expect(result.edges.length).toBeGreaterThan(0);
    });

    it('should validate node references in edges', () => {
      const input: GraphData = {
        nodes: [
          { id: 'n1', name: 'Node 1', type: 'product' },
          { id: 'n2', name: 'Node 2', type: 'technology' }
        ],
        edges: [
          { id: 'e1', source: 'n1', target: 'n2' },
          { id: 'e2', source: 'n1', target: 'missing-node' },
          { id: 'e3', source: 'missing-source', target: 'n2' }
        ]
      };

      const result = normalizeGraphData(input);

      // Should only keep valid edges
      expect(result.edges).toHaveLength(1);
      expect(result.edges[0].id).toBe('e1');
    });

    it('should handle duplicate node IDs', () => {
      const input: GraphData = {
        nodes: [
          { id: 'n1', name: 'Node 1', type: 'product' },
          { id: 'n1', name: 'Node 1 Duplicate', type: 'technology' },
          { id: 'n2', name: 'Node 2', type: 'milestone' }
        ],
        edges: []
      };

      const result = normalizeGraphData(input);

      // Should deduplicate nodes, keeping the first occurrence
      expect(result.nodes).toHaveLength(2);
      expect(result.nodes.find(n => n.id === 'n1')?.name).toBe('Node 1');
    });

    it('should preserve custom node data', () => {
      const input: GraphData = {
        nodes: [
          {
            id: 'n1',
            name: 'Node 1',
            type: 'product',
            data: {
              priority: 'high',
              tags: ['robotics', 'nexxis'],
              metrics: { performance: 95, reliability: 88 }
            }
          }
        ],
        edges: []
      };

      const result = normalizeGraphData(input);

      expect(result.nodes[0].data).toEqual({
        priority: 'high',
        tags: ['robotics', 'nexxis'],
        metrics: { performance: 95, reliability: 88 }
      });
    });
  });

  describe('flattenTreeStructure', () => {
    it('should flatten a simple tree structure', () => {
      const tree: TreeNode = {
        id: 'root',
        name: 'Root',
        children: [
          {
            id: 'child1',
            name: 'Child 1',
            children: [
              { id: 'grandchild1', name: 'Grandchild 1' }
            ]
          },
          { id: 'child2', name: 'Child 2' }
        ]
      };

      const result = flattenTreeStructure(tree);

      expect(result).toHaveLength(4);
      expect(result.map(n => n.id)).toEqual(['root', 'child1', 'grandchild1', 'child2']);
      expect(result[0].level).toBe(0);
      expect(result[1].level).toBe(1);
      expect(result[2].level).toBe(2);
      expect(result[3].level).toBe(1);
    });

    it('should handle empty tree', () => {
      const result = flattenTreeStructure(null);
      expect(result).toEqual([]);
    });

    it('should handle single node tree', () => {
      const tree: TreeNode = { id: 'root', name: 'Root' };
      const result = flattenTreeStructure(tree);

      expect(result).toHaveLength(1);
      expect(result[0].id).toBe('root');
      expect(result[0].level).toBe(0);
    });

    it('should maintain path information', () => {
      const tree: TreeNode = {
        id: 'root',
        name: 'Root',
        children: [
          {
            id: 'branch',
            name: 'Branch',
            children: [
              { id: 'leaf', name: 'Leaf' }
            ]
          }
        ]
      };

      const result = flattenTreeStructure(tree);

      expect(result[2].path).toEqual(['root', 'branch', 'leaf']);
    });

    it('should handle large tree structures efficiently', () => {
      const largeTree = generateTreeData(6, 3); // 3^6 = 729 nodes
      const startTime = performance.now();
      const result = flattenTreeStructure(largeTree);
      const endTime = performance.now();

      expect(endTime - startTime).toBeLessThan(50); // 50ms threshold
      expect(result.length).toBeGreaterThan(700);
    });
  });

  describe('nestTreeStructure', () => {
    it('should nest flattened tree structure', () => {
      const flatNodes = [
        { id: 'root', name: 'Root', level: 0, parent: null },
        { id: 'child1', name: 'Child 1', level: 1, parent: 'root' },
        { id: 'child2', name: 'Child 2', level: 1, parent: 'root' },
        { id: 'grandchild1', name: 'Grandchild 1', level: 2, parent: 'child1' }
      ];

      const result = nestTreeStructure(flatNodes);

      expect(result.id).toBe('root');
      expect(result.children).toHaveLength(2);
      expect(result.children![0].id).toBe('child1');
      expect(result.children![0].children).toHaveLength(1);
      expect(result.children![0].children![0].id).toBe('grandchild1');
      expect(result.children![1].id).toBe('child2');
    });

    it('should handle orphaned nodes gracefully', () => {
      const flatNodes = [
        { id: 'root', name: 'Root', level: 0, parent: null },
        { id: 'orphan', name: 'Orphan', level: 1, parent: 'missing-parent' }
      ];

      const result = nestTreeStructure(flatNodes);

      expect(result.id).toBe('root');
      expect(result.children).toHaveLength(0);
    });

    it('should handle empty input', () => {
      const result = nestTreeStructure([]);
      expect(result).toBeNull();
    });
  });

  describe('aggregateNodeData', () => {
    it('should aggregate numeric data by node type', () => {
      const nodes = [
        { id: 'n1', name: 'Node 1', type: 'product', data: { value: 100, priority: 1 } },
        { id: 'n2', name: 'Node 2', type: 'product', data: { value: 200, priority: 2 } },
        { id: 'n3', name: 'Node 3', type: 'technology', data: { value: 150, priority: 1 } }
      ];

      const result = aggregateNodeData(nodes, 'type', ['sum', 'avg', 'count']);

      expect(result.product).toEqual({
        sum: { value: 300, priority: 3 },
        avg: { value: 150, priority: 1.5 },
        count: 2
      });
      expect(result.technology).toEqual({
        sum: { value: 150, priority: 1 },
        avg: { value: 150, priority: 1 },
        count: 1
      });
    });

    it('should handle missing data gracefully', () => {
      const nodes = [
        { id: 'n1', name: 'Node 1', type: 'product', data: { value: 100 } },
        { id: 'n2', name: 'Node 2', type: 'product' }, // Missing data
        { id: 'n3', name: 'Node 3', type: 'product', data: null }
      ];

      const result = aggregateNodeData(nodes, 'type', ['sum', 'count']);

      expect(result.product.sum).toEqual({ value: 100 });
      expect(result.product.count).toBe(3);
    });
  });

  describe('filterGraphData', () => {
    it('should filter nodes by criteria', () => {
      const graphData: GraphData = {
        nodes: [
          { id: 'n1', name: 'Node 1', type: 'product', data: { priority: 'high' } },
          { id: 'n2', name: 'Node 2', type: 'technology', data: { priority: 'low' } },
          { id: 'n3', name: 'Node 3', type: 'product', data: { priority: 'high' } }
        ],
        edges: [
          { id: 'e1', source: 'n1', target: 'n2' },
          { id: 'e2', source: 'n2', target: 'n3' }
        ]
      };

      const criteria = {
        nodeFilters: [
          { field: 'type', operator: 'equals', value: 'product' },
          { field: 'data.priority', operator: 'equals', value: 'high' }
        ]
      };

      const result = filterGraphData(graphData, criteria);

      expect(result.nodes).toHaveLength(2);
      expect(result.nodes.map(n => n.id)).toEqual(['n1', 'n3']);
      expect(result.edges).toHaveLength(0); // No edges between filtered nodes
    });

    it('should maintain connected edges after filtering', () => {
      const graphData: GraphData = {
        nodes: [
          { id: 'n1', name: 'Node 1', type: 'product' },
          { id: 'n2', name: 'Node 2', type: 'product' },
          { id: 'n3', name: 'Node 3', type: 'technology' }
        ],
        edges: [
          { id: 'e1', source: 'n1', target: 'n2' },
          { id: 'e2', source: 'n2', target: 'n3' }
        ]
      };

      const criteria = {
        nodeFilters: [{ field: 'type', operator: 'equals', value: 'product' }]
      };

      const result = filterGraphData(graphData, criteria);

      expect(result.nodes).toHaveLength(2);
      expect(result.edges).toHaveLength(1);
      expect(result.edges[0].id).toBe('e1');
    });
  });

  describe('transformTechTreeData', () => {
    it('should transform tech tree data for visualization', () => {
      const techData = {
        technologies: [
          { id: 'tech1', name: 'AI Core', prerequisites: [], level: 1, category: 'AI' },
          { id: 'tech2', name: 'ML Framework', prerequisites: ['tech1'], level: 2, category: 'AI' },
          { id: 'tech3', name: 'Vision System', prerequisites: ['tech2'], level: 3, category: 'AI' }
        ],
        categories: ['AI', 'Robotics', 'Control']
      };

      const result = transformTechTreeData(techData);

      expect(result).toHaveProperty('nodes');
      expect(result).toHaveProperty('edges');
      expect(result.nodes).toHaveLength(3);
      expect(result.edges).toHaveLength(2);
      expect(result.nodes[0].data.level).toBe(1);
      expect(result.edges[0].source).toBe('tech1');
      expect(result.edges[0].target).toBe('tech2');
    });

    it('should handle circular dependencies', () => {
      const techData = {
        technologies: [
          { id: 'tech1', name: 'Tech 1', prerequisites: ['tech2'], level: 1, category: 'AI' },
          { id: 'tech2', name: 'Tech 2', prerequisites: ['tech1'], level: 1, category: 'AI' }
        ]
      };

      expect(() => transformTechTreeData(techData)).not.toThrow();
      const result = transformTechTreeData(techData);
      expect(result.edges).toHaveLength(0); // Circular dependencies removed
    });
  });

  describe('processTimelineData', () => {
    it('should process timeline data with milestones', () => {
      const timelineData = {
        events: [
          { id: 'e1', name: 'Project Start', date: '2024-01-01', type: 'milestone' },
          { id: 'e2', name: 'Alpha Release', date: '2024-06-01', type: 'release' },
          { id: 'e3', name: 'Beta Release', date: '2024-09-01', type: 'release' },
          { id: 'e4', name: 'Final Release', date: '2024-12-01', type: 'milestone' }
        ],
        dateRange: { start: '2024-01-01', end: '2024-12-31' }
      };

      const result = processTimelineData(timelineData);

      expect(result).toHaveProperty('processedEvents');
      expect(result).toHaveProperty('timeline');
      expect(result.processedEvents).toHaveLength(4);
      expect(result.timeline).toHaveProperty('duration');
      expect(result.timeline.duration).toBeGreaterThan(300); // Days
    });

    it('should handle invalid dates gracefully', () => {
      const timelineData = {
        events: [
          { id: 'e1', name: 'Event 1', date: 'invalid-date', type: 'milestone' },
          { id: 'e2', name: 'Event 2', date: '2024-01-01', type: 'milestone' }
        ]
      };

      const result = processTimelineData(timelineData);

      expect(result.processedEvents).toHaveLength(1);
      expect(result.processedEvents[0].id).toBe('e2');
    });

    it('should sort events chronologically', () => {
      const timelineData = {
        events: [
          { id: 'e3', name: 'Event 3', date: '2024-03-01', type: 'milestone' },
          { id: 'e1', name: 'Event 1', date: '2024-01-01', type: 'milestone' },
          { id: 'e2', name: 'Event 2', date: '2024-02-01', type: 'milestone' }
        ]
      };

      const result = processTimelineData(timelineData);

      expect(result.processedEvents.map(e => e.id)).toEqual(['e1', 'e2', 'e3']);
    });
  });

  describe('memory efficiency', () => {
    it('should not cause memory leaks with large datasets', () => {
      const initialMemory = process.memoryUsage().heapUsed;

      for (let i = 0; i < 10; i++) {
        const largeData = generateLargeGraphData(1000);
        normalizeGraphData(largeData);

        const largeTree = generateTreeData(4, 4);
        flattenTreeStructure(largeTree);
      }

      // Force garbage collection if available
      if (global.gc) {
        global.gc();
      }

      const finalMemory = process.memoryUsage().heapUsed;
      const memoryIncrease = finalMemory - initialMemory;

      // Memory increase should be reasonable (less than 50MB)
      expect(memoryIncrease).toBeLessThan(50 * 1024 * 1024);
    });
  });
});