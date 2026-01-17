import { GraphNode, GraphEdge, TimelineMilestone, GraphData, TimelineData } from '../types';

/**
 * Generates test graph data with specified number of nodes
 */
export function generateGraphData(nodeCount: number): GraphData {
  const nodes = generateNodes(nodeCount);
  const edges = generateEdges(Math.floor(nodeCount * 1.2), nodes);

  return {
    nodes,
    edges,
    metadata: {
      generated: true,
      nodeCount,
      edgeCount: edges.length,
      timestamp: new Date().toISOString()
    }
  };
}

/**
 * Generates test nodes with various properties
 */
export function generateNodes(count: number): GraphNode[] {
  const nodes: GraphNode[] = [];
  const types = ['standard', 'special', 'unique', 'important', 'deprecated'];
  const categories = ['technology', 'research', 'development', 'testing', 'production'];

  for (let i = 0; i < count; i++) {
    const node: GraphNode = {
      id: `node-${i.toString().padStart(4, '0')}`,
      x: Math.random() * 1000 - 500, // Range: -500 to 500
      y: Math.random() * 1000 - 500,
      type: types[i % types.length],
      data: {
        name: `Node ${i + 1}`,
        description: `Generated test node number ${i + 1}`,
        category: categories[i % categories.length],
        priority: Math.floor(Math.random() * 10) + 1,
        active: Math.random() > 0.3,
        created: new Date(Date.now() - Math.random() * 365 * 24 * 60 * 60 * 1000).toISOString(),
        dependencies: Math.floor(Math.random() * 5),
        complexity: Math.random(),
        tags: generateRandomTags(Math.floor(Math.random() * 5) + 1)
      },
      style: {
        size: Math.random() * 20 + 10,
        color: generateRandomColor(),
        shape: ['circle', 'square', 'triangle', 'diamond'][i % 4]
      }
    };

    nodes.push(node);
  }

  return nodes;
}

/**
 * Generates test edges connecting provided nodes
 */
export function generateEdges(count: number, nodes: GraphNode[]): GraphEdge[] {
  if (nodes.length === 0) return [];

  const edges: GraphEdge[] = [];
  const edgeTypes = ['dependency', 'relationship', 'hierarchy', 'reference', 'flow'];
  const usedConnections = new Set<string>();

  for (let i = 0; i < count && edges.length < count; i++) {
    const sourceNode = nodes[Math.floor(Math.random() * nodes.length)];
    const targetNode = nodes[Math.floor(Math.random() * nodes.length)];

    // Avoid duplicate edges
    const connectionKey = `${sourceNode.id}->${targetNode.id}`;
    const reverseKey = `${targetNode.id}->${sourceNode.id}`;

    if (usedConnections.has(connectionKey) || usedConnections.has(reverseKey)) {
      continue;
    }

    const edge: GraphEdge = {
      id: `edge-${i.toString().padStart(4, '0')}`,
      source: sourceNode.id,
      target: targetNode.id,
      weight: Math.random() * 2,
      type: edgeTypes[i % edgeTypes.length],
      data: {
        strength: Math.random(),
        bidirectional: Math.random() > 0.7,
        created: new Date(Date.now() - Math.random() * 365 * 24 * 60 * 60 * 1000).toISOString(),
        active: Math.random() > 0.2,
        category: 'generated'
      },
      style: {
        width: Math.random() * 5 + 1,
        color: generateRandomColor(),
        dashed: Math.random() > 0.8
      }
    };

    edges.push(edge);
    usedConnections.add(connectionKey);
  }

  return edges;
}

/**
 * Generates random graph with specified parameters
 */
export function generateRandomGraph(nodeCount: number, edgeRatio: number = 1.0): GraphData {
  const nodes = generateNodes(nodeCount);
  const edgeCount = Math.floor(nodeCount * edgeRatio);
  const edges = generateEdges(edgeCount, nodes);

  return { nodes, edges };
}

/**
 * Generates timeline data with milestones
 */
export function generateTimelineData(milestoneCount: number): TimelineData {
  const startDate = new Date('2024-01-01');
  const endDate = new Date('2024-12-31');
  const milestones = generateMilestoneData(milestoneCount, startDate, endDate);

  return {
    startDate,
    endDate,
    milestones,
    metadata: {
      generated: true,
      milestoneCount,
      duration: endDate.getTime() - startDate.getTime(),
      timestamp: new Date().toISOString()
    }
  };
}

/**
 * Generates milestone data between specified dates
 */
export function generateMilestoneData(count: number, startDate: Date, endDate: Date): TimelineMilestone[] {
  const milestones: TimelineMilestone[] = [];
  const types = ['release', 'milestone', 'event', 'deadline', 'launch', 'review'];
  const priorities = ['low', 'medium', 'high', 'critical'];
  const statuses = ['planned', 'in-progress', 'completed', 'delayed', 'cancelled'];

  const timeSpan = endDate.getTime() - startDate.getTime();

  for (let i = 0; i < count; i++) {
    const date = new Date(startDate.getTime() + (Math.random() * timeSpan));

    const milestone: TimelineMilestone = {
      id: `milestone-${i.toString().padStart(4, '0')}`,
      date,
      title: `Milestone ${i + 1}`,
      description: `Generated test milestone number ${i + 1}`,
      type: types[i % types.length],
      priority: priorities[i % priorities.length],
      status: statuses[i % statuses.length],
      data: {
        duration: Math.floor(Math.random() * 30) + 1, // 1-30 days
        progress: Math.random(),
        assignee: `user-${Math.floor(Math.random() * 10) + 1}`,
        tags: generateRandomTags(Math.floor(Math.random() * 3) + 1),
        dependencies: Math.floor(Math.random() * 3),
        budget: Math.floor(Math.random() * 100000),
        resources: Math.floor(Math.random() * 10) + 1
      },
      style: {
        color: generateRandomColor(),
        size: Math.random() * 10 + 5,
        icon: ['📅', '🎯', '🚀', '⭐', '🔥', '💎'][i % 6]
      }
    };

    milestones.push(milestone);
  }

  // Sort milestones by date
  milestones.sort((a, b) => a.date.getTime() - b.date.getTime());

  return milestones;
}

/**
 * Generates random tags
 */
function generateRandomTags(count: number): string[] {
  const possibleTags = [
    'important', 'urgent', 'research', 'development', 'testing',
    'production', 'backend', 'frontend', 'api', 'database',
    'security', 'performance', 'ui', 'ux', 'mobile',
    'web', 'cloud', 'infrastructure', 'monitoring', 'analytics'
  ];

  const tags: string[] = [];
  const usedTags = new Set<string>();

  while (tags.length < count && tags.length < possibleTags.length) {
    const tag = possibleTags[Math.floor(Math.random() * possibleTags.length)];
    if (!usedTags.has(tag)) {
      tags.push(tag);
      usedTags.add(tag);
    }
  }

  return tags;
}

/**
 * Generates random color in hex format
 */
function generateRandomColor(): string {
  const colors = [
    '#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FFEAA7',
    '#DDA0DD', '#98D8C8', '#F7DC6F', '#BB8FCE', '#85C1E9',
    '#F8C471', '#82E0AA', '#F1948A', '#85C1E9', '#D5A6BD'
  ];

  return colors[Math.floor(Math.random() * colors.length)];
}

/**
 * Generates test data with specific characteristics for boundary testing
 */
export function generateBoundaryTestData() {
  return {
    empty: { nodes: [], edges: [] },
    single: { nodes: [generateNodes(1)[0]], edges: [] },
    minimal: generateGraphData(2),
    small: generateGraphData(10),
    medium: generateGraphData(100),
    large: generateGraphData(1000),
    extreme: generateGraphData(5000)
  };
}

/**
 * Generates malformed data for error testing
 */
export function generateMalformedData() {
  return {
    nullNodes: { nodes: null, edges: [] },
    undefinedEdges: { nodes: [], edges: undefined },
    invalidNode: {
      nodes: [{ id: null, x: 'invalid', y: undefined }],
      edges: []
    },
    invalidEdge: {
      nodes: [{ id: 'node1', x: 0, y: 0 }],
      edges: [{ source: null, target: '', weight: 'invalid' }]
    },
    circularReference: (() => {
      const data: any = { nodes: [], edges: [] };
      data.circular = data;
      return data;
    })(),
    mixedTypes: {
      nodes: ['not-a-node', { id: 'valid', x: 0, y: 0 }, null],
      edges: [42, { source: 'a', target: 'b' }, 'not-an-edge']
    }
  };
}

/**
 * Generates performance test data sets
 */
export function generatePerformanceTestData() {
  const sizes = [10, 50, 100, 500, 1000, 2000, 5000];
  const datasets: { [key: string]: GraphData } = {};

  sizes.forEach(size => {
    datasets[`size_${size}`] = generateGraphData(size);
  });

  return datasets;
}

/**
 * Generates stress test data with extreme parameters
 */
export function generateStressTestData() {
  return {
    massiveNodes: generateNodes(10000),
    denseEdges: generateEdges(50000, generateNodes(1000)),
    deepNesting: generateGraphData(100), // Could be modified for deep hierarchies
    wideSpread: generateGraphData(5000), // Wide, shallow graph
    extremeCoordinates: generateNodes(100).map(node => ({
      ...node,
      x: (Math.random() - 0.5) * 1000000,
      y: (Math.random() - 0.5) * 1000000
    })),
    largeData: generateNodes(100).map(node => ({
      ...node,
      data: {
        ...node.data,
        largeString: 'x'.repeat(10000),
        largeArray: Array(1000).fill().map((_, i) => ({ index: i, value: Math.random() }))
      }
    }))
  };
}