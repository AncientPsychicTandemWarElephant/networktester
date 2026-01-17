import {
  calculateDistance,
  calculateAngle,
  normalizeVector,
  dotProduct,
  crossProduct,
  lerp,
  clamp,
  map,
  roundToNearest,
  calculateBezierPoint,
  calculateBoundingBox,
  isPointInPolygon,
  calculatePolygonArea,
  calculateCentroid,
  rotatePoint,
  scalePoint,
  translatePoint,
  matrixMultiply,
  calculateForceDirectedLayout,
  calculateTreeLayout,
  optimizeNodePositions,
  detectCollisions,
  calculateShortestPath,
  interpolateColor,
  generateFibonacci,
  isPrime,
  gcd,
  lcm,
  factorial,
  combinations,
  permutations,
  statisticalMean,
  statisticalMedian,
  statisticalMode,
  standardDeviation,
  linearRegression,
  exponentialSmoothing
} from '../../src/utils/mathUtils';

interface Point2D {
  x: number;
  y: number;
}

interface Point3D extends Point2D {
  z: number;
}

interface Vector2D {
  x: number;
  y: number;
}

interface Vector3D extends Vector2D {
  z: number;
}

interface BoundingBox {
  minX: number;
  minY: number;
  maxX: number;
  maxY: number;
  width: number;
  height: number;
}

interface GraphNode {
  id: string;
  x: number;
  y: number;
  mass?: number;
  charge?: number;
  fixed?: boolean;
}

interface GraphEdge {
  source: string;
  target: string;
  length?: number;
  strength?: number;
}

// Test data generators
const generateRandomPoints = (count: number, range: { min: number; max: number }): Point2D[] => {
  return Array.from({ length: count }, () => ({
    x: Math.random() * (range.max - range.min) + range.min,
    y: Math.random() * (range.max - range.min) + range.min
  }));
};

const generateLargeDataset = (size: number): number[] => {
  return Array.from({ length: size }, (_, i) => Math.sin(i / 100) * 1000 + Math.random() * 100);
};

const createComplexPolygon = (): Point2D[] => {
  return [
    { x: 0, y: 0 },
    { x: 100, y: 0 },
    { x: 120, y: 50 },
    { x: 100, y: 100 },
    { x: 80, y: 120 },
    { x: 50, y: 100 },
    { x: 20, y: 120 },
    { x: 0, y: 100 },
    { x: -20, y: 50 }
  ];
};

describe('mathUtils', () => {
  describe('basic geometry', () => {
    describe('calculateDistance', () => {
      it('should calculate distance between 2D points', () => {
        const p1: Point2D = { x: 0, y: 0 };
        const p2: Point2D = { x: 3, y: 4 };

        expect(calculateDistance(p1, p2)).toBe(5); // 3-4-5 triangle
      });

      it('should calculate distance between 3D points', () => {
        const p1: Point3D = { x: 0, y: 0, z: 0 };
        const p2: Point3D = { x: 2, y: 2, z: 1 };

        expect(calculateDistance(p1, p2)).toBe(3); // √(4 + 4 + 1)
      });

      it('should handle identical points', () => {
        const p1: Point2D = { x: 5, y: 10 };
        const p2: Point2D = { x: 5, y: 10 };

        expect(calculateDistance(p1, p2)).toBe(0);
      });

      it('should handle negative coordinates', () => {
        const p1: Point2D = { x: -3, y: -4 };
        const p2: Point2D = { x: 0, y: 0 };

        expect(calculateDistance(p1, p2)).toBe(5);
      });

      it('should handle very large numbers', () => {
        const p1: Point2D = { x: 1e6, y: 1e6 };
        const p2: Point2D = { x: 1e6 + 3, y: 1e6 + 4 };

        expect(calculateDistance(p1, p2)).toBeCloseTo(5, 10);
      });
    });

    describe('calculateAngle', () => {
      it('should calculate angle between points', () => {
        const center: Point2D = { x: 0, y: 0 };
        const point: Point2D = { x: 1, y: 0 };

        expect(calculateAngle(center, point)).toBe(0);
      });

      it('should calculate angle in different quadrants', () => {
        const center: Point2D = { x: 0, y: 0 };

        expect(calculateAngle(center, { x: 0, y: 1 })).toBeCloseTo(Math.PI / 2);
        expect(calculateAngle(center, { x: -1, y: 0 })).toBeCloseTo(Math.PI);
        expect(calculateAngle(center, { x: 0, y: -1 })).toBeCloseTo(-Math.PI / 2);
      });

      it('should handle angle between three points', () => {
        const p1: Point2D = { x: 0, y: 0 };
        const vertex: Point2D = { x: 1, y: 0 };
        const p2: Point2D = { x: 1, y: 1 };

        expect(calculateAngle(p1, vertex, p2)).toBeCloseTo(Math.PI / 2);
      });
    });
  });

  describe('vector operations', () => {
    describe('normalizeVector', () => {
      it('should normalize 2D vectors', () => {
        const vector: Vector2D = { x: 3, y: 4 };
        const normalized = normalizeVector(vector);

        expect(normalized.x).toBeCloseTo(0.6);
        expect(normalized.y).toBeCloseTo(0.8);
        expect(Math.sqrt(normalized.x ** 2 + normalized.y ** 2)).toBeCloseTo(1);
      });

      it('should normalize 3D vectors', () => {
        const vector: Vector3D = { x: 2, y: 2, z: 1 };
        const normalized = normalizeVector(vector);

        const length = Math.sqrt(normalized.x ** 2 + normalized.y ** 2 + normalized.z ** 2);
        expect(length).toBeCloseTo(1);
      });

      it('should handle zero vectors', () => {
        const vector: Vector2D = { x: 0, y: 0 };
        const normalized = normalizeVector(vector);

        expect(normalized.x).toBe(0);
        expect(normalized.y).toBe(0);
      });

      it('should handle very small vectors', () => {
        const vector: Vector2D = { x: 1e-10, y: 1e-10 };
        const normalized = normalizeVector(vector);

        expect(Math.sqrt(normalized.x ** 2 + normalized.y ** 2)).toBeCloseTo(1);
      });
    });

    describe('dotProduct', () => {
      it('should calculate dot product of 2D vectors', () => {
        const v1: Vector2D = { x: 2, y: 3 };
        const v2: Vector2D = { x: 4, y: 1 };

        expect(dotProduct(v1, v2)).toBe(11); // 2*4 + 3*1
      });

      it('should calculate dot product of 3D vectors', () => {
        const v1: Vector3D = { x: 1, y: 2, z: 3 };
        const v2: Vector3D = { x: 4, y: 5, z: 6 };

        expect(dotProduct(v1, v2)).toBe(32); // 1*4 + 2*5 + 3*6
      });

      it('should handle orthogonal vectors', () => {
        const v1: Vector2D = { x: 1, y: 0 };
        const v2: Vector2D = { x: 0, y: 1 };

        expect(dotProduct(v1, v2)).toBe(0);
      });
    });

    describe('crossProduct', () => {
      it('should calculate cross product of 2D vectors (z-component)', () => {
        const v1: Vector2D = { x: 2, y: 3 };
        const v2: Vector2D = { x: 4, y: 1 };

        expect(crossProduct(v1, v2)).toBe(-10); // 2*1 - 3*4
      });

      it('should calculate cross product of 3D vectors', () => {
        const v1: Vector3D = { x: 1, y: 0, z: 0 };
        const v2: Vector3D = { x: 0, y: 1, z: 0 };
        const result = crossProduct(v1, v2) as Vector3D;

        expect(result.x).toBe(0);
        expect(result.y).toBe(0);
        expect(result.z).toBe(1);
      });
    });
  });

  describe('interpolation and mapping', () => {
    describe('lerp', () => {
      it('should linearly interpolate between values', () => {
        expect(lerp(0, 10, 0)).toBe(0);
        expect(lerp(0, 10, 0.5)).toBe(5);
        expect(lerp(0, 10, 1)).toBe(10);
        expect(lerp(10, 20, 0.25)).toBe(12.5);
      });

      it('should handle negative values', () => {
        expect(lerp(-10, 10, 0.5)).toBe(0);
        expect(lerp(-5, -2, 0.5)).toBe(-3.5);
      });

      it('should extrapolate beyond bounds', () => {
        expect(lerp(0, 10, -0.5)).toBe(-5);
        expect(lerp(0, 10, 1.5)).toBe(15);
      });

      it('should interpolate points', () => {
        const p1: Point2D = { x: 0, y: 0 };
        const p2: Point2D = { x: 10, y: 20 };
        const result = lerp(p1, p2, 0.5);

        expect(result.x).toBe(5);
        expect(result.y).toBe(10);
      });
    });

    describe('clamp', () => {
      it('should clamp values within range', () => {
        expect(clamp(5, 0, 10)).toBe(5);
        expect(clamp(-5, 0, 10)).toBe(0);
        expect(clamp(15, 0, 10)).toBe(10);
        expect(clamp(7.5, 5, 8)).toBe(7.5);
      });

      it('should handle edge cases', () => {
        expect(clamp(0, 0, 10)).toBe(0);
        expect(clamp(10, 0, 10)).toBe(10);
        expect(clamp(5, 5, 5)).toBe(5);
      });
    });

    describe('map', () => {
      it('should map values between ranges', () => {
        expect(map(5, 0, 10, 0, 100)).toBe(50);
        expect(map(0, 0, 10, 50, 150)).toBe(50);
        expect(map(10, 0, 10, 50, 150)).toBe(150);
        expect(map(2.5, 0, 10, -10, 10)).toBe(-5);
      });

      it('should handle reverse mapping', () => {
        expect(map(5, 0, 10, 100, 0)).toBe(50);
        expect(map(0, 0, 10, 100, 0)).toBe(100);
        expect(map(10, 0, 10, 100, 0)).toBe(0);
      });

      it('should handle negative ranges', () => {
        expect(map(-5, -10, 10, 0, 100)).toBe(25);
        expect(map(0, -5, 5, -100, 100)).toBe(0);
      });
    });

    describe('roundToNearest', () => {
      it('should round to nearest increment', () => {
        expect(roundToNearest(23, 5)).toBe(25);
        expect(roundToNearest(22, 5)).toBe(20);
        expect(roundToNearest(12.7, 0.5)).toBe(12.5);
        expect(roundToNearest(12.8, 0.5)).toBe(13);
      });

      it('should handle edge cases', () => {
        expect(roundToNearest(0, 5)).toBe(0);
        expect(roundToNearest(2.5, 5)).toBe(0);
        expect(roundToNearest(2.6, 5)).toBe(5);
      });
    });
  });

  describe('curves and bezier', () => {
    describe('calculateBezierPoint', () => {
      it('should calculate points on quadratic bezier curve', () => {
        const p0: Point2D = { x: 0, y: 0 };
        const p1: Point2D = { x: 50, y: 100 };
        const p2: Point2D = { x: 100, y: 0 };

        const start = calculateBezierPoint([p0, p1, p2], 0);
        const middle = calculateBezierPoint([p0, p1, p2], 0.5);
        const end = calculateBezierPoint([p0, p1, p2], 1);

        expect(start.x).toBe(0);
        expect(start.y).toBe(0);
        expect(end.x).toBe(100);
        expect(end.y).toBe(0);
        expect(middle.x).toBe(50);
        expect(middle.y).toBe(50);
      });

      it('should calculate points on cubic bezier curve', () => {
        const p0: Point2D = { x: 0, y: 0 };
        const p1: Point2D = { x: 0, y: 100 };
        const p2: Point2D = { x: 100, y: 100 };
        const p3: Point2D = { x: 100, y: 0 };

        const start = calculateBezierPoint([p0, p1, p2, p3], 0);
        const end = calculateBezierPoint([p0, p1, p2, p3], 1);

        expect(start.x).toBe(0);
        expect(start.y).toBe(0);
        expect(end.x).toBe(100);
        expect(end.y).toBe(0);
      });
    });
  });

  describe('geometric calculations', () => {
    describe('calculateBoundingBox', () => {
      it('should calculate bounding box for points', () => {
        const points: Point2D[] = [
          { x: 10, y: 5 },
          { x: 30, y: 25 },
          { x: 0, y: 15 },
          { x: 20, y: 0 }
        ];

        const bbox = calculateBoundingBox(points);

        expect(bbox.minX).toBe(0);
        expect(bbox.minY).toBe(0);
        expect(bbox.maxX).toBe(30);
        expect(bbox.maxY).toBe(25);
        expect(bbox.width).toBe(30);
        expect(bbox.height).toBe(25);
      });

      it('should handle single point', () => {
        const points: Point2D[] = [{ x: 10, y: 20 }];
        const bbox = calculateBoundingBox(points);

        expect(bbox.minX).toBe(10);
        expect(bbox.minY).toBe(20);
        expect(bbox.maxX).toBe(10);
        expect(bbox.maxY).toBe(20);
        expect(bbox.width).toBe(0);
        expect(bbox.height).toBe(0);
      });

      it('should handle empty array', () => {
        const bbox = calculateBoundingBox([]);

        expect(bbox.minX).toBe(Infinity);
        expect(bbox.minY).toBe(Infinity);
        expect(bbox.maxX).toBe(-Infinity);
        expect(bbox.maxY).toBe(-Infinity);
      });
    });

    describe('isPointInPolygon', () => {
      const polygon = createComplexPolygon();

      it('should detect points inside polygon', () => {
        expect(isPointInPolygon({ x: 50, y: 50 }, polygon)).toBe(true);
        expect(isPointInPolygon({ x: 10, y: 10 }, polygon)).toBe(true);
      });

      it('should detect points outside polygon', () => {
        expect(isPointInPolygon({ x: -50, y: -50 }, polygon)).toBe(false);
        expect(isPointInPolygon({ x: 200, y: 200 }, polygon)).toBe(false);
      });

      it('should handle points on edge', () => {
        expect(isPointInPolygon({ x: 0, y: 0 }, polygon)).toBe(true); // Vertex
        expect(isPointInPolygon({ x: 50, y: 0 }, polygon)).toBe(true); // Edge
      });

      it('should handle degenerate polygons', () => {
        const line = [{ x: 0, y: 0 }, { x: 10, y: 0 }]; // Two points
        expect(isPointInPolygon({ x: 5, y: 0 }, line)).toBe(false);
      });
    });

    describe('calculatePolygonArea', () => {
      it('should calculate area of simple polygons', () => {
        const square = [
          { x: 0, y: 0 },
          { x: 10, y: 0 },
          { x: 10, y: 10 },
          { x: 0, y: 10 }
        ];

        expect(calculatePolygonArea(square)).toBe(100);
      });

      it('should calculate area of triangle', () => {
        const triangle = [
          { x: 0, y: 0 },
          { x: 10, y: 0 },
          { x: 5, y: 10 }
        ];

        expect(calculatePolygonArea(triangle)).toBe(50);
      });

      it('should handle complex polygons', () => {
        const polygon = createComplexPolygon();
        const area = calculatePolygonArea(polygon);

        expect(area).toBeGreaterThan(0);
        expect(typeof area).toBe('number');
      });
    });

    describe('calculateCentroid', () => {
      it('should calculate centroid of simple shapes', () => {
        const square = [
          { x: 0, y: 0 },
          { x: 10, y: 0 },
          { x: 10, y: 10 },
          { x: 0, y: 10 }
        ];

        const centroid = calculateCentroid(square);

        expect(centroid.x).toBeCloseTo(5);
        expect(centroid.y).toBeCloseTo(5);
      });

      it('should calculate centroid of irregular polygons', () => {
        const polygon = createComplexPolygon();
        const centroid = calculateCentroid(polygon);

        expect(typeof centroid.x).toBe('number');
        expect(typeof centroid.y).toBe('number');
        expect(isFinite(centroid.x)).toBe(true);
        expect(isFinite(centroid.y)).toBe(true);
      });
    });
  });

  describe('transformations', () => {
    describe('rotatePoint', () => {
      it('should rotate point around origin', () => {
        const point: Point2D = { x: 1, y: 0 };
        const rotated = rotatePoint(point, Math.PI / 2);

        expect(rotated.x).toBeCloseTo(0);
        expect(rotated.y).toBeCloseTo(1);
      });

      it('should rotate point around custom center', () => {
        const point: Point2D = { x: 2, y: 1 };
        const center: Point2D = { x: 1, y: 1 };
        const rotated = rotatePoint(point, Math.PI / 2, center);

        expect(rotated.x).toBeCloseTo(1);
        expect(rotated.y).toBeCloseTo(2);
      });

      it('should handle full rotation', () => {
        const point: Point2D = { x: 3, y: 4 };
        const rotated = rotatePoint(point, 2 * Math.PI);

        expect(rotated.x).toBeCloseTo(3);
        expect(rotated.y).toBeCloseTo(4);
      });
    });

    describe('scalePoint', () => {
      it('should scale point uniformly', () => {
        const point: Point2D = { x: 10, y: 20 };
        const scaled = scalePoint(point, 2);

        expect(scaled.x).toBe(20);
        expect(scaled.y).toBe(40);
      });

      it('should scale point non-uniformly', () => {
        const point: Point2D = { x: 10, y: 20 };
        const scaled = scalePoint(point, { x: 2, y: 0.5 });

        expect(scaled.x).toBe(20);
        expect(scaled.y).toBe(10);
      });

      it('should scale around custom center', () => {
        const point: Point2D = { x: 10, y: 10 };
        const center: Point2D = { x: 5, y: 5 };
        const scaled = scalePoint(point, 2, center);

        expect(scaled.x).toBe(15);
        expect(scaled.y).toBe(15);
      });
    });

    describe('translatePoint', () => {
      it('should translate point by vector', () => {
        const point: Point2D = { x: 10, y: 20 };
        const offset: Vector2D = { x: 5, y: -3 };
        const translated = translatePoint(point, offset);

        expect(translated.x).toBe(15);
        expect(translated.y).toBe(17);
      });

      it('should handle 3D translation', () => {
        const point: Point3D = { x: 1, y: 2, z: 3 };
        const offset: Vector3D = { x: 4, y: 5, z: 6 };
        const translated = translatePoint(point, offset);

        expect(translated.x).toBe(5);
        expect(translated.y).toBe(7);
        expect(translated.z).toBe(9);
      });
    });
  });

  describe('matrix operations', () => {
    describe('matrixMultiply', () => {
      it('should multiply 2x2 matrices', () => {
        const a = [[1, 2], [3, 4]];
        const b = [[5, 6], [7, 8]];
        const result = matrixMultiply(a, b);

        expect(result).toEqual([[19, 22], [43, 50]]);
      });

      it('should multiply 3x3 matrices', () => {
        const a = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]; // Identity matrix
        const b = [[5, 6, 7], [8, 9, 10], [11, 12, 13]];
        const result = matrixMultiply(a, b);

        expect(result).toEqual(b);
      });

      it('should handle non-square matrices', () => {
        const a = [[1, 2, 3], [4, 5, 6]]; // 2x3
        const b = [[7, 8], [9, 10], [11, 12]]; // 3x2
        const result = matrixMultiply(a, b); // 2x2

        expect(result).toEqual([[58, 64], [139, 154]]);
      });

      it('should throw error for incompatible dimensions', () => {
        const a = [[1, 2], [3, 4]]; // 2x2
        const b = [[1, 2, 3]]; // 1x3

        expect(() => matrixMultiply(a, b)).toThrow();
      });
    });
  });

  describe('graph layout algorithms', () => {
    describe('calculateForceDirectedLayout', () => {
      it('should position nodes using force-directed algorithm', () => {
        const nodes: GraphNode[] = [
          { id: 'a', x: 0, y: 0 },
          { id: 'b', x: 10, y: 10 },
          { id: 'c', x: 20, y: 0 }
        ];

        const edges: GraphEdge[] = [
          { source: 'a', target: 'b' },
          { source: 'b', target: 'c' }
        ];

        const result = calculateForceDirectedLayout(nodes, edges, { iterations: 10 });

        expect(result).toHaveLength(3);
        expect(result.every(node => isFinite(node.x) && isFinite(node.y))).toBe(true);
      });

      it('should handle isolated nodes', () => {
        const nodes: GraphNode[] = [
          { id: 'a', x: 0, y: 0 },
          { id: 'b', x: 100, y: 100 } // Isolated node
        ];

        const edges: GraphEdge[] = [];

        const result = calculateForceDirectedLayout(nodes, edges, { iterations: 5 });

        expect(result).toHaveLength(2);
        expect(result.every(node => isFinite(node.x) && isFinite(node.y))).toBe(true);
      });

      it('should respect fixed nodes', () => {
        const nodes: GraphNode[] = [
          { id: 'a', x: 0, y: 0, fixed: true },
          { id: 'b', x: 10, y: 10 }
        ];

        const edges: GraphEdge[] = [{ source: 'a', target: 'b' }];

        const result = calculateForceDirectedLayout(nodes, edges, { iterations: 10 });
        const fixedNode = result.find(n => n.id === 'a');

        expect(fixedNode!.x).toBe(0);
        expect(fixedNode!.y).toBe(0);
      });
    });

    describe('calculateTreeLayout', () => {
      it('should layout tree nodes hierarchically', () => {
        const nodes = [
          { id: 'root', level: 0 },
          { id: 'child1', level: 1, parent: 'root' },
          { id: 'child2', level: 1, parent: 'root' },
          { id: 'grandchild', level: 2, parent: 'child1' }
        ];

        const result = calculateTreeLayout(nodes, { width: 400, height: 300 });

        expect(result).toHaveLength(4);
        expect(result.every(node => isFinite(node.x) && isFinite(node.y))).toBe(true);

        // Root should be at top
        const root = result.find(n => n.id === 'root');
        const children = result.filter(n => n.parent === 'root');

        expect(root!.y).toBeLessThan(children[0].y);
      });

      it('should handle different layout orientations', () => {
        const nodes = [
          { id: 'root', level: 0 },
          { id: 'child', level: 1, parent: 'root' }
        ];

        const topDown = calculateTreeLayout(nodes, { orientation: 'topDown' });
        const leftRight = calculateTreeLayout(nodes, { orientation: 'leftRight' });

        expect(topDown[0].y).toBeLessThan(topDown[1].y); // Root above child
        expect(leftRight[0].x).toBeLessThan(leftRight[1].x); // Root left of child
      });
    });

    describe('optimizeNodePositions', () => {
      it('should optimize node positions to minimize overlaps', () => {
        const nodes = [
          { id: 'a', x: 0, y: 0, width: 50, height: 30 },
          { id: 'b', x: 10, y: 10, width: 50, height: 30 }, // Overlapping
          { id: 'c', x: 100, y: 100, width: 50, height: 30 }
        ];

        const result = optimizeNodePositions(nodes);

        expect(result).toHaveLength(3);

        // Check that nodes are no longer overlapping
        const distanceAB = calculateDistance(result[0], result[1]);
        expect(distanceAB).toBeGreaterThan(50); // Minimum distance for no overlap
      });
    });

    describe('detectCollisions', () => {
      it('should detect colliding rectangles', () => {
        const rect1 = { x: 0, y: 0, width: 50, height: 30 };
        const rect2 = { x: 25, y: 15, width: 50, height: 30 }; // Overlapping
        const rect3 = { x: 100, y: 100, width: 50, height: 30 }; // Separate

        const collisions = detectCollisions([rect1, rect2, rect3]);

        expect(collisions).toHaveLength(1);
        expect(collisions[0]).toEqual([0, 1]); // Indices of colliding rectangles
      });

      it('should detect colliding circles', () => {
        const circle1 = { x: 0, y: 0, radius: 25 };
        const circle2 = { x: 30, y: 0, radius: 25 }; // Overlapping
        const circle3 = { x: 100, y: 100, radius: 25 }; // Separate

        const collisions = detectCollisions([circle1, circle2, circle3], 'circle');

        expect(collisions).toHaveLength(1);
        expect(collisions[0]).toEqual([0, 1]);
      });
    });

    describe('calculateShortestPath', () => {
      it('should find shortest path using Dijkstra algorithm', () => {
        const graph = {
          a: { b: 1, c: 4 },
          b: { c: 2, d: 5 },
          c: { d: 1 },
          d: {}
        };

        const path = calculateShortestPath(graph, 'a', 'd');

        expect(path.path).toEqual(['a', 'b', 'c', 'd']);
        expect(path.distance).toBe(4); // 1 + 2 + 1
      });

      it('should handle unreachable nodes', () => {
        const graph = {
          a: { b: 1 },
          b: {},
          c: { d: 1 },
          d: {}
        };

        const path = calculateShortestPath(graph, 'a', 'c');

        expect(path.path).toEqual([]);
        expect(path.distance).toBe(Infinity);
      });
    });
  });

  describe('color interpolation', () => {
    describe('interpolateColor', () => {
      it('should interpolate between RGB colors', () => {
        const color1 = { r: 255, g: 0, b: 0 }; // Red
        const color2 = { r: 0, g: 0, b: 255 }; // Blue
        const middle = interpolateColor(color1, color2, 0.5);

        expect(middle.r).toBeCloseTo(127);
        expect(middle.g).toBe(0);
        expect(middle.b).toBeCloseTo(127);
      });

      it('should interpolate hex colors', () => {
        const result = interpolateColor('#ff0000', '#0000ff', 0.5);

        expect(result).toMatch(/#[0-9a-f]{6}/i);
      });

      it('should interpolate HSL colors', () => {
        const color1 = { h: 0, s: 100, l: 50 }; // Red
        const color2 = { h: 240, s: 100, l: 50 }; // Blue
        const middle = interpolateColor(color1, color2, 0.5, 'hsl');

        expect(middle.h).toBeCloseTo(120); // Green
        expect(middle.s).toBe(100);
        expect(middle.l).toBe(50);
      });
    });
  });

  describe('number theory', () => {
    describe('generateFibonacci', () => {
      it('should generate Fibonacci sequence', () => {
        expect(generateFibonacci(10)).toEqual([0, 1, 1, 2, 3, 5, 8, 13, 21, 34]);
        expect(generateFibonacci(5)).toEqual([0, 1, 1, 2, 3]);
        expect(generateFibonacci(0)).toEqual([]);
        expect(generateFibonacci(1)).toEqual([0]);
      });
    });

    describe('isPrime', () => {
      it('should identify prime numbers', () => {
        expect(isPrime(2)).toBe(true);
        expect(isPrime(3)).toBe(true);
        expect(isPrime(17)).toBe(true);
        expect(isPrime(97)).toBe(true);

        expect(isPrime(1)).toBe(false);
        expect(isPrime(4)).toBe(false);
        expect(isPrime(15)).toBe(false);
        expect(isPrime(100)).toBe(false);
      });

      it('should handle large primes efficiently', () => {
        const startTime = performance.now();
        expect(isPrime(982451653)).toBe(true); // Large prime
        const endTime = performance.now();

        expect(endTime - startTime).toBeLessThan(100); // Should be fast
      });
    });

    describe('gcd and lcm', () => {
      it('should calculate greatest common divisor', () => {
        expect(gcd(48, 18)).toBe(6);
        expect(gcd(17, 13)).toBe(1);
        expect(gcd(100, 25)).toBe(25);
      });

      it('should calculate least common multiple', () => {
        expect(lcm(4, 6)).toBe(12);
        expect(lcm(7, 21)).toBe(21);
        expect(lcm(12, 8)).toBe(24);
      });
    });

    describe('combinatorics', () => {
      it('should calculate factorial', () => {
        expect(factorial(5)).toBe(120);
        expect(factorial(0)).toBe(1);
        expect(factorial(1)).toBe(1);
      });

      it('should calculate combinations', () => {
        expect(combinations(5, 2)).toBe(10);
        expect(combinations(5, 0)).toBe(1);
        expect(combinations(5, 5)).toBe(1);
      });

      it('should calculate permutations', () => {
        expect(permutations(5, 2)).toBe(20);
        expect(permutations(5, 5)).toBe(120);
        expect(permutations(5, 0)).toBe(1);
      });
    });
  });

  describe('statistics', () => {
    describe('basic statistics', () => {
      const data = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10];

      it('should calculate mean', () => {
        expect(statisticalMean(data)).toBe(5.5);
        expect(statisticalMean([1, 2, 3])).toBe(2);
      });

      it('should calculate median', () => {
        expect(statisticalMedian(data)).toBe(5.5);
        expect(statisticalMedian([1, 2, 3, 4, 5])).toBe(3);
        expect(statisticalMedian([5, 1, 3, 2, 4])).toBe(3);
      });

      it('should calculate mode', () => {
        expect(statisticalMode([1, 2, 2, 3, 4, 4, 4])).toEqual([4]);
        expect(statisticalMode([1, 1, 2, 2, 3])).toEqual([1, 2]);
        expect(statisticalMode([1, 2, 3, 4])).toEqual([]);
      });

      it('should calculate standard deviation', () => {
        const result = standardDeviation([2, 4, 4, 4, 5, 5, 7, 9]);
        expect(result).toBeCloseTo(2, 1);
      });
    });

    describe('linearRegression', () => {
      it('should perform linear regression', () => {
        const x = [1, 2, 3, 4, 5];
        const y = [2, 4, 6, 8, 10]; // Perfect linear relationship

        const result = linearRegression(x, y);

        expect(result.slope).toBeCloseTo(2);
        expect(result.intercept).toBeCloseTo(0);
        expect(result.rSquared).toBeCloseTo(1);
      });

      it('should handle noisy data', () => {
        const x = [1, 2, 3, 4, 5];
        const y = [2.1, 3.9, 6.2, 7.8, 10.1]; // Noisy linear relationship

        const result = linearRegression(x, y);

        expect(result.slope).toBeCloseTo(2, 1);
        expect(result.intercept).toBeCloseTo(0, 1);
        expect(result.rSquared).toBeGreaterThan(0.9);
      });
    });

    describe('exponentialSmoothing', () => {
      it('should smooth time series data', () => {
        const data = [10, 12, 13, 12, 14, 16, 15, 17, 19, 18];
        const smoothed = exponentialSmoothing(data, 0.3);

        expect(smoothed).toHaveLength(data.length);
        expect(smoothed[0]).toBe(data[0]);
        expect(smoothed[smoothed.length - 1]).toBeCloseTo(16, 0);
      });
    });
  });

  describe('performance tests', () => {
    it('should handle large datasets efficiently', () => {
      const largeDataset = generateLargeDataset(10000);

      const startTime = performance.now();

      // Test multiple operations on large dataset
      const mean = statisticalMean(largeDataset);
      const median = statisticalMedian(largeDataset);
      const stdDev = standardDeviation(largeDataset);

      const endTime = performance.now();

      expect(endTime - startTime).toBeLessThan(1000); // 1s threshold
      expect(typeof mean).toBe('number');
      expect(typeof median).toBe('number');
      expect(typeof stdDev).toBe('number');
    });

    it('should handle large point sets efficiently', () => {
      const largePointSet = generateRandomPoints(5000, { min: -1000, max: 1000 });

      const startTime = performance.now();

      const bbox = calculateBoundingBox(largePointSet);
      const centroid = calculateCentroid(largePointSet);

      const endTime = performance.now();

      expect(endTime - startTime).toBeLessThan(500); // 500ms threshold
      expect(typeof bbox.minX).toBe('number');
      expect(typeof centroid.x).toBe('number');
    });

    it('should handle force-directed layout on large graphs', () => {
      const nodeCount = 100;
      const nodes: GraphNode[] = Array.from({ length: nodeCount }, (_, i) => ({
        id: `node-${i}`,
        x: Math.random() * 1000,
        y: Math.random() * 1000
      }));

      const edges: GraphEdge[] = [];
      for (let i = 0; i < nodeCount * 2; i++) {
        const source = Math.floor(Math.random() * nodeCount);
        const target = Math.floor(Math.random() * nodeCount);
        if (source !== target) {
          edges.push({ source: `node-${source}`, target: `node-${target}` });
        }
      }

      const startTime = performance.now();
      const result = calculateForceDirectedLayout(nodes, edges, { iterations: 50 });
      const endTime = performance.now();

      expect(endTime - startTime).toBeLessThan(2000); // 2s threshold
      expect(result).toHaveLength(nodeCount);
    });
  });

  describe('edge cases and error handling', () => {
    it('should handle NaN and Infinity gracefully', () => {
      expect(clamp(NaN, 0, 10)).toBe(0);
      expect(clamp(Infinity, 0, 10)).toBe(10);
      expect(clamp(-Infinity, 0, 10)).toBe(0);

      expect(lerp(0, 10, NaN)).toBe(0);
      expect(lerp(NaN, 10, 0.5)).toBe(5);
    });

    it('should handle empty or invalid inputs', () => {
      expect(statisticalMean([])).toBe(0);
      expect(statisticalMedian([])).toBe(0);
      expect(calculateBoundingBox([])).toEqual({
        minX: Infinity, minY: Infinity,
        maxX: -Infinity, maxY: -Infinity,
        width: -Infinity, height: -Infinity
      });
    });

    it('should handle floating point precision issues', () => {
      // Test that operations handle floating point precision correctly
      const a = 0.1;
      const b = 0.2;
      const sum = a + b;

      // Our math functions should handle this correctly
      expect(roundToNearest(sum, 0.1)).toBeCloseTo(0.3);
      expect(clamp(sum, 0, 1)).toBeCloseTo(0.3);
    });

    it('should handle very small and very large numbers', () => {
      const verySmall = 1e-100;
      const veryLarge = 1e100;

      expect(normalizeVector({ x: verySmall, y: verySmall })).toEqual({ x: 0, y: 0 });
      expect(isFinite(calculateDistance({ x: 0, y: 0 }, { x: veryLarge, y: veryLarge }))).toBe(true);
    });
  });
});