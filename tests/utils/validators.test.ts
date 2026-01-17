import {
  validateGraphData,
  validateNodeSchema,
  validateEdgeSchema,
  sanitizeInput,
  validateBusinessRules,
  validateTechTreeData,
  validateTimelineData,
  isValidEmail,
  isValidUrl,
  isValidDate,
  validateNumericRange,
  validateRequiredFields,
  generateValidationErrors
} from '../../src/utils/validators';

interface ValidationResult {
  isValid: boolean;
  errors: ValidationError[];
  sanitized?: any;
}

interface ValidationError {
  field: string;
  message: string;
  code: string;
  severity: 'error' | 'warning' | 'info';
}

interface GraphNode {
  id: string;
  name: string;
  type: string;
  data?: any;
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

const createLargeDataset = (size: number) => {
  return Array.from({ length: size }, (_, i) => ({
    id: `item-${i}`,
    name: `Item ${i}`,
    value: Math.random() * 1000,
    category: i % 3 === 0 ? 'A' : i % 3 === 1 ? 'B' : 'C',
    tags: [`tag-${i % 10}`, `tag-${(i + 1) % 10}`],
    metadata: {
      created: new Date(2024, 0, 1 + (i % 365)).toISOString(),
      priority: Math.floor(Math.random() * 5) + 1
    }
  }));
};

describe('validators', () => {
  describe('validateGraphData', () => {
    it('should validate correct graph data structure', () => {
      const graphData: GraphData = {
        nodes: [
          { id: 'n1', name: 'Node 1', type: 'product', x: 100, y: 200 },
          { id: 'n2', name: 'Node 2', type: 'technology', x: 300, y: 400 }
        ],
        edges: [
          { id: 'e1', source: 'n1', target: 'n2', weight: 0.8 }
        ],
        metadata: { version: '1.0' }
      };

      const result = validateGraphData(graphData);

      expect(result.isValid).toBe(true);
      expect(result.errors).toHaveLength(0);
    });

    it('should detect missing required fields', () => {
      const invalidGraphData = {
        nodes: [
          { name: 'Node 1', type: 'product' }, // Missing id
          { id: 'n2', type: 'technology' }, // Missing name
          { id: 'n3', name: 'Node 3' } // Missing type
        ],
        edges: [
          { source: 'n1', target: 'n2' }, // Missing id
          { id: 'e2', target: 'n3' }, // Missing source
          { id: 'e3', source: 'n2' } // Missing target
        ]
      };

      const result = validateGraphData(invalidGraphData as any);

      expect(result.isValid).toBe(false);
      expect(result.errors.length).toBeGreaterThan(0);
      expect(result.errors.some(e => e.field === 'nodes[0].id')).toBe(true);
      expect(result.errors.some(e => e.field === 'nodes[1].name')).toBe(true);
      expect(result.errors.some(e => e.field === 'nodes[2].type')).toBe(true);
    });

    it('should detect invalid edge references', () => {
      const graphData = {
        nodes: [
          { id: 'n1', name: 'Node 1', type: 'product' },
          { id: 'n2', name: 'Node 2', type: 'technology' }
        ],
        edges: [
          { id: 'e1', source: 'n1', target: 'n2' }, // Valid
          { id: 'e2', source: 'n1', target: 'missing-node' }, // Invalid target
          { id: 'e3', source: 'missing-source', target: 'n2' } // Invalid source
        ]
      };

      const result = validateGraphData(graphData);

      expect(result.isValid).toBe(false);
      expect(result.errors.length).toBe(2);
      expect(result.errors.some(e => e.message.includes('missing-node'))).toBe(true);
      expect(result.errors.some(e => e.message.includes('missing-source'))).toBe(true);
    });

    it('should handle null and undefined inputs gracefully', () => {
      const invalidInputs = [null, undefined, {}, { nodes: null }, { edges: null }];

      invalidInputs.forEach(input => {
        const result = validateGraphData(input as any);
        expect(result.isValid).toBe(false);
        expect(result.errors.length).toBeGreaterThan(0);
      });
    });

    it('should validate large datasets efficiently', () => {
      const largeGraphData = {
        nodes: createLargeDataset(5000).map(item => ({
          id: item.id,
          name: item.name,
          type: item.category,
          data: item.metadata
        })),
        edges: []
      };

      const startTime = performance.now();
      const result = validateGraphData(largeGraphData);
      const endTime = performance.now();

      expect(endTime - startTime).toBeLessThan(200); // 200ms threshold
      expect(result.isValid).toBe(true);
    });
  });

  describe('validateNodeSchema', () => {
    it('should validate node with all required fields', () => {
      const node = {
        id: 'node-123',
        name: 'Test Node',
        type: 'product',
        x: 100,
        y: 200,
        data: { priority: 'high', tags: ['robotics'] }
      };

      const result = validateNodeSchema(node);

      expect(result.isValid).toBe(true);
      expect(result.errors).toHaveLength(0);
    });

    it('should detect invalid node types', () => {
      const node = {
        id: 'node-123',
        name: 'Test Node',
        type: 'invalid-type' // Not in allowed types
      };

      const allowedTypes = ['product', 'technology', 'milestone', 'process'];
      const result = validateNodeSchema(node, { allowedTypes });

      expect(result.isValid).toBe(false);
      expect(result.errors.some(e => e.field === 'type')).toBe(true);
    });

    it('should validate coordinate ranges', () => {
      const node = {
        id: 'node-123',
        name: 'Test Node',
        type: 'product',
        x: -100, // Invalid: negative
        y: 10000 // Invalid: too large
      };

      const result = validateNodeSchema(node, {
        coordinateRange: { min: 0, max: 5000 }
      });

      expect(result.isValid).toBe(false);
      expect(result.errors.some(e => e.field === 'x')).toBe(true);
      expect(result.errors.some(e => e.field === 'y')).toBe(true);
    });

    it('should validate custom data schemas', () => {
      const node = {
        id: 'node-123',
        name: 'Test Node',
        type: 'product',
        data: {
          priority: 'invalid-priority', // Should be 1-5 or low/medium/high
          tags: 'not-an-array', // Should be array
          metrics: {
            performance: 150 // Should be 0-100
          }
        }
      };

      const dataSchema = {
        priority: { type: 'string', enum: ['low', 'medium', 'high'] },
        tags: { type: 'array', items: { type: 'string' } },
        metrics: {
          type: 'object',
          properties: {
            performance: { type: 'number', minimum: 0, maximum: 100 }
          }
        }
      };

      const result = validateNodeSchema(node, { dataSchema });

      expect(result.isValid).toBe(false);
      expect(result.errors.length).toBeGreaterThan(0);
    });
  });

  describe('validateEdgeSchema', () => {
    it('should validate edge with all required fields', () => {
      const edge = {
        id: 'edge-123',
        source: 'node-1',
        target: 'node-2',
        type: 'dependency',
        weight: 0.75
      };

      const result = validateEdgeSchema(edge);

      expect(result.isValid).toBe(true);
      expect(result.errors).toHaveLength(0);
    });

    it('should validate weight ranges', () => {
      const edges = [
        { id: 'e1', source: 'n1', target: 'n2', weight: -0.5 }, // Invalid: negative
        { id: 'e2', source: 'n1', target: 'n2', weight: 1.5 }, // Invalid: > 1
        { id: 'e3', source: 'n1', target: 'n2', weight: 0.5 } // Valid
      ];

      edges.forEach((edge, index) => {
        const result = validateEdgeSchema(edge);
        if (index < 2) {
          expect(result.isValid).toBe(false);
          expect(result.errors.some(e => e.field === 'weight')).toBe(true);
        } else {
          expect(result.isValid).toBe(true);
        }
      });
    });

    it('should prevent self-referencing edges', () => {
      const edge = {
        id: 'edge-123',
        source: 'node-1',
        target: 'node-1' // Self-reference
      };

      const result = validateEdgeSchema(edge, { allowSelfReference: false });

      expect(result.isValid).toBe(false);
      expect(result.errors.some(e => e.message.includes('self-reference'))).toBe(true);
    });
  });

  describe('sanitizeInput', () => {
    it('should sanitize string inputs', () => {
      const maliciousInputs = [
        '<script>alert("xss")</script>',
        'DROP TABLE users;',
        '${process.env.SECRET}',
        '../../../etc/passwd',
        'javascript:void(0)',
        'data:text/html,<script>alert(1)</script>'
      ];

      maliciousInputs.forEach(input => {
        const result = sanitizeInput(input);
        expect(result).not.toContain('<script>');
        expect(result).not.toContain('DROP TABLE');
        expect(result).not.toContain('${');
        expect(result).not.toContain('../');
        expect(result).not.toContain('javascript:');
        expect(result).not.toContain('data:text/html');
      });
    });

    it('should preserve safe content', () => {
      const safeInputs = [
        'Normal text content',
        'Product Name v2.1',
        'Tech Stack: React + TypeScript',
        'Email: user@example.com',
        'Date: 2024-01-15',
        'Value: $1,234.56'
      ];

      safeInputs.forEach(input => {
        const result = sanitizeInput(input);
        expect(result).toBe(input);
      });
    });

    it('should handle object sanitization', () => {
      const maliciousObject = {
        name: 'Product <script>alert(1)</script>',
        description: 'DROP TABLE products;',
        tags: ['tag1', '<img src=x onerror=alert(1)>', 'tag2'],
        metadata: {
          author: 'User ${process.env.HOME}',
          notes: 'Normal notes'
        }
      };

      const result = sanitizeInput(maliciousObject);

      expect(result.name).not.toContain('<script>');
      expect(result.description).not.toContain('DROP TABLE');
      expect(result.tags[1]).not.toContain('<img');
      expect(result.metadata.author).not.toContain('${');
      expect(result.metadata.notes).toBe('Normal notes');
    });

    it('should handle array sanitization', () => {
      const maliciousArray = [
        'safe string',
        '<script>alert(1)</script>',
        { name: 'Product', code: 'rm -rf /' },
        ['nested', '<iframe src=evil.com>']
      ];

      const result = sanitizeInput(maliciousArray);

      expect(result[0]).toBe('safe string');
      expect(result[1]).not.toContain('<script>');
      expect(result[2].code).not.toContain('rm -rf');
      expect(result[3][1]).not.toContain('<iframe');
    });

    it('should process large inputs efficiently', () => {
      const largeInput = {
        items: createLargeDataset(1000)
      };

      const startTime = performance.now();
      const result = sanitizeInput(largeInput);
      const endTime = performance.now();

      expect(endTime - startTime).toBeLessThan(100); // 100ms threshold
      expect(result.items).toHaveLength(1000);
    });
  });

  describe('validateBusinessRules', () => {
    it('should validate tech tree business rules', () => {
      const techData = {
        technologies: [
          { id: 'tech1', name: 'Basic AI', level: 1, prerequisites: [] },
          { id: 'tech2', name: 'Advanced AI', level: 3, prerequisites: ['tech1'] }, // Skip level 2
          { id: 'tech3', name: 'Expert AI', level: 2, prerequisites: ['tech2'] } // Lower level depends on higher
        ]
      };

      const rules = {
        maxLevelJump: 1,
        preventLevelInversion: true
      };

      const result = validateBusinessRules(techData, rules);

      expect(result.isValid).toBe(false);
      expect(result.errors.some(e => e.message.includes('level jump'))).toBe(true);
      expect(result.errors.some(e => e.message.includes('level inversion'))).toBe(true);
    });

    it('should validate project timeline rules', () => {
      const projectData = {
        milestones: [
          { id: 'm1', name: 'Project Start', date: '2024-01-01', type: 'start' },
          { id: 'm2', name: 'Alpha Release', date: '2023-12-01', type: 'milestone' }, // Before start
          { id: 'm3', name: 'Beta Release', date: '2024-06-01', type: 'milestone' },
          { id: 'm4', name: 'Final Release', date: '2024-05-01', type: 'end' } // Before beta
        ]
      };

      const rules = {
        chronologicalOrder: true,
        minimumSpacing: 30 // days
      };

      const result = validateBusinessRules(projectData, rules);

      expect(result.isValid).toBe(false);
      expect(result.errors.some(e => e.message.includes('chronological'))).toBe(true);
    });

    it('should validate resource allocation rules', () => {
      const resourceData = {
        allocations: [
          { resource: 'engineer-1', project: 'proj-a', allocation: 0.8 },
          { resource: 'engineer-1', project: 'proj-b', allocation: 0.5 }, // Total > 100%
          { resource: 'engineer-2', project: 'proj-a', allocation: 1.2 } // > 100% on single project
        ]
      };

      const rules = {
        maxTotalAllocation: 1.0,
        maxSingleAllocation: 1.0
      };

      const result = validateBusinessRules(resourceData, rules);

      expect(result.isValid).toBe(false);
      expect(result.errors.length).toBeGreaterThan(0);
    });

    it('should validate dependency rules', () => {
      const dependencyData = {
        items: [
          { id: 'a', dependencies: ['b'] },
          { id: 'b', dependencies: ['c'] },
          { id: 'c', dependencies: ['a'] } // Circular dependency
        ]
      };

      const rules = {
        preventCircularDependencies: true,
        maxDependencyDepth: 5
      };

      const result = validateBusinessRules(dependencyData, rules);

      expect(result.isValid).toBe(false);
      expect(result.errors.some(e => e.message.includes('circular'))).toBe(true);
    });
  });

  describe('field validators', () => {
    describe('isValidEmail', () => {
      it('should validate correct email addresses', () => {
        const validEmails = [
          'user@example.com',
          'test.email+tag@domain.co.uk',
          'user123@subdomain.domain.org',
          'firstname.lastname@company.com'
        ];

        validEmails.forEach(email => {
          expect(isValidEmail(email)).toBe(true);
        });
      });

      it('should reject invalid email addresses', () => {
        const invalidEmails = [
          'invalid-email',
          '@example.com',
          'user@',
          'user..name@example.com',
          'user@example',
          'user@.example.com',
          'user name@example.com',
          ''
        ];

        invalidEmails.forEach(email => {
          expect(isValidEmail(email)).toBe(false);
        });
      });
    });

    describe('isValidUrl', () => {
      it('should validate correct URLs', () => {
        const validUrls = [
          'https://example.com',
          'http://subdomain.example.org/path?query=value',
          'https://api.service.com/v1/endpoint',
          'ftp://files.example.com/download',
          'https://localhost:3000/app'
        ];

        validUrls.forEach(url => {
          expect(isValidUrl(url)).toBe(true);
        });
      });

      it('should reject invalid URLs', () => {
        const invalidUrls = [
          'not-a-url',
          'htp://example.com',
          '//example.com',
          'javascript:void(0)',
          'data:text/html,content',
          ''
        ];

        invalidUrls.forEach(url => {
          expect(isValidUrl(url)).toBe(false);
        });
      });
    });

    describe('isValidDate', () => {
      it('should validate correct date formats', () => {
        const validDates = [
          '2024-01-15',
          '2024-12-31',
          '2023-02-28',
          '2024-02-29' // Leap year
        ];

        validDates.forEach(date => {
          expect(isValidDate(date)).toBe(true);
        });
      });

      it('should reject invalid dates', () => {
        const invalidDates = [
          '2024-13-01', // Invalid month
          '2024-02-30', // Invalid day for February
          '2023-02-29', // Not a leap year
          '24-01-15', // Wrong format
          '2024/01/15', // Wrong separator
          'invalid-date',
          ''
        ];

        invalidDates.forEach(date => {
          expect(isValidDate(date)).toBe(false);
        });
      });
    });

    describe('validateNumericRange', () => {
      it('should validate numbers within range', () => {
        expect(validateNumericRange(50, 0, 100)).toBe(true);
        expect(validateNumericRange(0, 0, 100)).toBe(true);
        expect(validateNumericRange(100, 0, 100)).toBe(true);
        expect(validateNumericRange(-5, -10, 10)).toBe(true);
      });

      it('should reject numbers outside range', () => {
        expect(validateNumericRange(-1, 0, 100)).toBe(false);
        expect(validateNumericRange(101, 0, 100)).toBe(false);
        expect(validateNumericRange(15, -10, 10)).toBe(false);
      });

      it('should handle invalid inputs', () => {
        expect(validateNumericRange(NaN, 0, 100)).toBe(false);
        expect(validateNumericRange(Infinity, 0, 100)).toBe(false);
        expect(validateNumericRange('50' as any, 0, 100)).toBe(false);
      });
    });
  });

  describe('validateRequiredFields', () => {
    it('should validate objects with all required fields', () => {
      const obj = {
        id: 'test-123',
        name: 'Test Object',
        type: 'product',
        data: { priority: 'high' }
      };

      const requiredFields = ['id', 'name', 'type'];
      const result = validateRequiredFields(obj, requiredFields);

      expect(result.isValid).toBe(true);
      expect(result.errors).toHaveLength(0);
    });

    it('should detect missing required fields', () => {
      const obj = {
        id: 'test-123',
        type: 'product'
        // Missing 'name'
      };

      const requiredFields = ['id', 'name', 'type'];
      const result = validateRequiredFields(obj, requiredFields);

      expect(result.isValid).toBe(false);
      expect(result.errors.some(e => e.field === 'name')).toBe(true);
    });

    it('should validate nested required fields', () => {
      const obj = {
        id: 'test-123',
        metadata: {
          author: 'John Doe'
          // Missing 'version'
        }
      };

      const requiredFields = ['id', 'metadata.author', 'metadata.version'];
      const result = validateRequiredFields(obj, requiredFields);

      expect(result.isValid).toBe(false);
      expect(result.errors.some(e => e.field === 'metadata.version')).toBe(true);
    });
  });

  describe('generateValidationErrors', () => {
    it('should generate comprehensive error messages', () => {
      const validationContext = {
        field: 'nodes[0].name',
        value: '',
        rule: 'required',
        constraint: 'non-empty string'
      };

      const error = generateValidationErrors(validationContext);

      expect(error.field).toBe('nodes[0].name');
      expect(error.message).toContain('required');
      expect(error.code).toBeDefined();
      expect(error.severity).toBe('error');
    });

    it('should categorize error severity', () => {
      const contexts = [
        { field: 'id', rule: 'required', value: null },
        { field: 'description', rule: 'maxLength', value: 'very long text...', constraint: 100 },
        { field: 'tags', rule: 'deprecated', value: ['old-tag'], constraint: 'use new-tag' }
      ];

      const errors = contexts.map(generateValidationErrors);

      expect(errors[0].severity).toBe('error');
      expect(errors[1].severity).toBe('warning');
      expect(errors[2].severity).toBe('info');
    });
  });

  describe('performance validation', () => {
    it('should validate large datasets within performance thresholds', () => {
      const largeDataset = createLargeDataset(10000);
      const requiredFields = ['id', 'name', 'value', 'category'];

      const startTime = performance.now();
      const results = largeDataset.map(item => validateRequiredFields(item, requiredFields));
      const endTime = performance.now();

      expect(endTime - startTime).toBeLessThan(500); // 500ms threshold
      expect(results.every(r => r.isValid)).toBe(true);
    });

    it('should handle concurrent validation efficiently', async () => {
      const datasets = Array.from({ length: 10 }, () => createLargeDataset(1000));

      const startTime = performance.now();
      const promises = datasets.map(dataset =>
        Promise.resolve(dataset.map(item => sanitizeInput(item)))
      );
      await Promise.all(promises);
      const endTime = performance.now();

      expect(endTime - startTime).toBeLessThan(1000); // 1s threshold
    });
  });

  describe('edge cases and error handling', () => {
    it('should handle circular references in objects', () => {
      const obj: any = { id: 'test', name: 'Test' };
      obj.self = obj; // Circular reference

      expect(() => sanitizeInput(obj)).not.toThrow();
      expect(() => validateRequiredFields(obj, ['id', 'name'])).not.toThrow();
    });

    it('should handle extremely deep nested objects', () => {
      let deepObj: any = { value: 'deep' };
      for (let i = 0; i < 1000; i++) {
        deepObj = { nested: deepObj };
      }

      expect(() => sanitizeInput(deepObj)).not.toThrow();
    });

    it('should handle unicode and special characters', () => {
      const unicodeInput = {
        name: '测试产品 🚀',
        description: 'Ürün açıklaması с кириллицей',
        tags: ['العربية', 'हिन्दी', '日本語']
      };

      const result = sanitizeInput(unicodeInput);
      expect(result.name).toBe('测试产品 🚀');
      expect(result.tags).toEqual(['العربية', 'हिन्दी', '日本語']);
    });

    it('should gracefully handle out-of-memory scenarios', () => {
      // Simulate large input without actually consuming too much memory
      const mockLargeInput = {
        get items() {
          return new Proxy([], {
            get: (target, prop) => {
              if (prop === 'length') return 1000000;
              return `item-${prop}`;
            }
          });
        }
      };

      expect(() => validateRequiredFields(mockLargeInput, ['items'])).not.toThrow();
    });
  });
});