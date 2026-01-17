/**
 * Core type definitions for NEXXISTECHMAP project
 * Used across all test files for comprehensive parameter validation
 */

// Graph-related types
export interface GraphNode {
  id: string;
  x: number;
  y: number;
  type?: string;
  data?: {
    name?: string;
    description?: string;
    category?: string;
    priority?: number;
    active?: boolean;
    created?: string;
    dependencies?: number;
    complexity?: number;
    tags?: string[];
    [key: string]: any;
  };
  style?: {
    size?: number;
    color?: string;
    shape?: 'circle' | 'square' | 'triangle' | 'diamond';
    [key: string]: any;
  };
}

export interface GraphEdge {
  id?: string;
  source: string;
  target: string;
  weight?: number;
  type?: string;
  data?: {
    strength?: number;
    bidirectional?: boolean;
    created?: string;
    active?: boolean;
    category?: string;
    [key: string]: any;
  };
  style?: {
    width?: number;
    color?: string;
    dashed?: boolean;
    [key: string]: any;
  };
}

export interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
  metadata?: {
    generated?: boolean;
    nodeCount?: number;
    edgeCount?: number;
    timestamp?: string;
    [key: string]: any;
  };
}

// Timeline-related types
export interface TimelineMilestone {
  id: string;
  date: Date;
  title: string;
  description?: string;
  type?: 'release' | 'milestone' | 'event' | 'deadline' | 'launch' | 'review';
  priority?: 'low' | 'medium' | 'high' | 'critical';
  status?: 'planned' | 'in-progress' | 'completed' | 'delayed' | 'cancelled';
  data?: {
    duration?: number;
    progress?: number;
    assignee?: string;
    tags?: string[];
    dependencies?: number;
    budget?: number;
    resources?: number;
    [key: string]: any;
  };
  style?: {
    color?: string;
    size?: number;
    icon?: string;
    [key: string]: any;
  };
}

export interface TimelineData {
  startDate: Date;
  endDate: Date;
  milestones: TimelineMilestone[];
  metadata?: {
    generated?: boolean;
    milestoneCount?: number;
    duration?: number;
    timestamp?: string;
    [key: string]: any;
  };
}

// TechTreeVisualization component props
export interface TechTreeVisualizationProps {
  data?: GraphData;
  width?: number;
  height?: number;
  zoomLevel?: number;
  layoutType?: 'force' | 'hierarchical' | 'circular' | 'tree' | 'grid' | 'radial';
  colorScheme?: 'default' | 'dark' | 'light' | 'high-contrast' | 'colorblind';
  showLabels?: boolean;
  showEdges?: boolean;
  interactive?: boolean;
  onNodeClick?: (node: GraphNode) => void;
  onNodeHover?: (node: GraphNode | null) => void;
  onZoomChange?: (zoom: number) => void;
  className?: string;
  style?: React.CSSProperties;
}

// Timeline component props
export interface TimelineProps {
  startDate?: Date;
  endDate?: Date;
  milestones?: TimelineMilestone[];
  width?: number;
  height?: number;
  scale?: 'linear' | 'logarithmic' | 'exponential';
  zoomLevel?: number;
  showLabels?: boolean;
  showDates?: boolean;
  showProgress?: boolean;
  animationSpeed?: 'none' | 'instant' | 'fast' | 'normal' | 'slow';
  allowDrag?: boolean;
  onMilestoneClick?: (milestone: TimelineMilestone) => void;
  onDateChange?: (date: Date) => void;
  className?: string;
  style?: React.CSSProperties;
}

// GraphStore types
export interface GraphStore {
  addNode(node: GraphNode): void;
  removeNode(nodeId: string): void;
  getNode(nodeId: string): GraphNode | undefined;
  getAllNodes(): GraphNode[];
  getNodeCount(): number;

  addEdge(edge: GraphEdge): void;
  removeEdge(edgeId: string): void;
  getEdge(edgeId: string): GraphEdge | undefined;
  getAllEdges(): GraphEdge[];
  getEdgeCount(): number;
  getEdgesFromNode(nodeId: string): GraphEdge[];
  getNeighbors(nodeId: string): GraphNode[];

  searchNodes(query: string): GraphNode[];
  filterNodesByType(type: string | string[] | null): GraphNode[];

  batchAddNodes(nodes: GraphNode[]): void;
  batchAddEdges(edges: GraphEdge[]): void;

  clear(): void;

  // Event handling
  on(event: string, callback: Function): void;
  off(event: string, callback: Function): void;
  emit(event: string, data?: any): void;
}

// Export-related types
export type ExportFormat = 'json' | 'csv' | 'pdf' | 'png' | 'svg' | 'xml' | 'xlsx' | 'txt';

export interface ExportOptions {
  format?: ExportFormat;
  quality?: number;
  resolution?: number;
  width?: number;
  height?: number;
  pixelRatio?: number;
  backgroundColor?: string;
  includeMetadata?: boolean;
  includeTimestamp?: boolean;
  compression?: 'none' | 'gzip' | 'zip' | 'lzma';
  encoding?: 'utf-8' | 'ascii' | 'base64';
  fileSizeLimit?: number;
  exportId?: string;
  [key: string]: any;
}

// Test utility types
export interface TestDataGeneratorOptions {
  nodeCount?: number;
  edgeRatio?: number;
  includeMetadata?: boolean;
  includeStyles?: boolean;
  randomSeed?: number;
}

export interface PerformanceMetrics {
  renderTime: number;
  memoryUsage: number;
  operationCount: number;
  errorCount: number;
  timestamp: number;
}

export interface TestScenario {
  name: string;
  description: string;
  parameters: any;
  expectedResult: any;
  timeout?: number;
  performance?: {
    maxRenderTime: number;
    maxMemoryMB: number;
  };
}

// Component state types
export interface ComponentState {
  loading: boolean;
  error: Error | null;
  data: GraphData | TimelineData | null;
  renderCount: number;
  lastUpdate: number;
}

// Animation and interaction types
export interface AnimationConfig {
  duration: number;
  easing: 'linear' | 'ease' | 'ease-in' | 'ease-out' | 'ease-in-out';
  delay?: number;
  loop?: boolean;
}

export interface InteractionState {
  hoveredNode: string | null;
  selectedNodes: string[];
  dragging: boolean;
  panning: boolean;
  zooming: boolean;
  lastInteraction: number;
}

// Layout and positioning types
export interface LayoutConfig {
  type: 'force' | 'hierarchical' | 'circular' | 'tree' | 'grid' | 'radial';
  iterations?: number;
  strength?: number;
  distance?: number;
  centerForce?: number;
  collisionRadius?: number;
  linkDistance?: number;
  linkStrength?: number;
}

export interface ViewportConfig {
  x: number;
  y: number;
  width: number;
  height: number;
  scale: number;
  rotation?: number;
}

// Error types
export interface ValidationError {
  field: string;
  value: any;
  message: string;
  code: string;
}

export interface ComponentError extends Error {
  component: string;
  props: any;
  stack: string;
  timestamp: number;
  context?: any;
}

// Event types
export interface NodeEvent {
  type: 'click' | 'hover' | 'drag' | 'select';
  node: GraphNode;
  position: { x: number; y: number };
  timestamp: number;
  modifiers?: {
    ctrl: boolean;
    shift: boolean;
    alt: boolean;
  };
}

export interface EdgeEvent {
  type: 'click' | 'hover' | 'select';
  edge: GraphEdge;
  position: { x: number; y: number };
  timestamp: number;
}

export interface ViewportEvent {
  type: 'zoom' | 'pan' | 'resize';
  viewport: ViewportConfig;
  delta?: { x: number; y: number; scale: number };
  timestamp: number;
}

// Configuration types
export interface AppConfig {
  theme: 'light' | 'dark' | 'auto';
  performance: {
    maxNodes: number;
    maxEdges: number;
    renderThrottle: number;
    animationEnabled: boolean;
  };
  features: {
    exportEnabled: boolean;
    timelineEnabled: boolean;
    searchEnabled: boolean;
    filtersEnabled: boolean;
  };
  api: {
    endpoint: string;
    timeout: number;
    retries: number;
  };
}

// Mock and testing types
export interface MockGraphStore extends GraphStore {
  _internal: {
    nodes: Map<string, GraphNode>;
    edges: Map<string, GraphEdge>;
    listeners: Map<string, Function[]>;
  };
  reset(): void;
  simulate(event: string, data?: any): void;
}

export interface TestContext {
  store: MockGraphStore;
  renderer: any;
  cleanup: () => void;
  utils: {
    generateData: (count: number) => GraphData;
    measurePerformance: () => PerformanceMetrics;
    waitForRender: () => Promise<void>;
  };
}