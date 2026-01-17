import React from 'react';
import { render, waitFor } from '@testing-library/react';
import { performance } from 'perf_hooks';
import {
  exportToJSON,
  exportToCSV,
  exportToPDF,
  exportToPNG,
  exportToSVG,
  exportToXML,
  ExportFormat,
  ExportOptions
} from './Export';
import { generateGraphData, generateTimelineData } from './test-utils/dataGenerators';

// Performance constants
const EXPORT_TIMEOUT_MS = 2000;
const LARGE_EXPORT_TIMEOUT_MS = 10000;

// Format parameter variations
const exportFormats: ExportFormat[] = [
  'json',
  'csv',
  'pdf',
  'png',
  'svg',
  'xml',
  'xlsx',
  'txt'
];

// Data size variations for export testing
const dataSizes = [
  { size: 0, label: 'Empty dataset', timeout: 500 },
  { size: 10, label: 'Small dataset', timeout: 1000 },
  { size: 100, label: 'Medium dataset', timeout: 2000 },
  { size: 500, label: 'Large dataset', timeout: 5000 },
  { size: 1000, label: 'Very large dataset', timeout: 8000 },
  { size: 5000, label: 'Extreme dataset', timeout: 15000 },
  { size: 10000, label: 'Performance limit', timeout: 20000 }
];

// Quality/Resolution parameter variations
const qualitySettings = [
  { quality: 0.1, resolution: 72, label: 'Low quality - Fast' },
  { quality: 0.5, resolution: 150, label: 'Medium quality' },
  { quality: 0.8, resolution: 300, label: 'High quality' },
  { quality: 1.0, resolution: 600, label: 'Maximum quality' },
  { quality: 0, resolution: 50, label: 'Minimum quality' },
  { quality: 2.0, resolution: 1200, label: 'Over-maximum quality' },
  { quality: -0.5, resolution: -100, label: 'Invalid quality settings' },
  { quality: NaN, resolution: Infinity, label: 'Invalid numeric values' }
];

// File size limit variations
const fileSizeLimits = [
  { limit: 1024, label: '1KB limit - Very restrictive' },
  { limit: 1024 * 10, label: '10KB limit - Restrictive' },
  { limit: 1024 * 100, label: '100KB limit - Moderate' },
  { limit: 1024 * 1024, label: '1MB limit - Standard' },
  { limit: 1024 * 1024 * 10, label: '10MB limit - Large' },
  { limit: 1024 * 1024 * 100, label: '100MB limit - Very large' },
  { limit: 0, label: 'No limit' },
  { limit: -1, label: 'Invalid negative limit' },
  { limit: Infinity, label: 'Infinite limit' }
];

// Export option combinations
const exportOptionCombinations: ExportOptions[] = [
  {
    includeMetadata: true,
    includeTimestamp: true,
    compression: 'none',
    encoding: 'utf-8'
  },
  {
    includeMetadata: false,
    includeTimestamp: false,
    compression: 'gzip',
    encoding: 'utf-8'
  },
  {
    includeMetadata: true,
    includeTimestamp: true,
    compression: 'zip',
    encoding: 'ascii'
  },
  {
    includeMetadata: true,
    includeTimestamp: false,
    compression: 'lzma',
    encoding: 'base64'
  },
  {
    includeMetadata: null,
    includeTimestamp: undefined,
    compression: 'invalid',
    encoding: 'invalid'
  }
];

// Image/Canvas export specific parameters
const canvasExportParams = [
  {
    width: 800,
    height: 600,
    pixelRatio: 1.0,
    backgroundColor: '#ffffff',
    label: 'Standard canvas'
  },
  {
    width: 320,
    height: 240,
    pixelRatio: 2.0,
    backgroundColor: '#000000',
    label: 'Mobile high-DPI'
  },
  {
    width: 1920,
    height: 1080,
    pixelRatio: 1.0,
    backgroundColor: 'transparent',
    label: 'Full HD transparent'
  },
  {
    width: 4000,
    height: 3000,
    pixelRatio: 1.5,
    backgroundColor: '#f5f5f5',
    label: 'High resolution'
  },
  {
    width: 0,
    height: 0,
    pixelRatio: 0,
    backgroundColor: '',
    label: 'Invalid dimensions'
  },
  {
    width: -100,
    height: -100,
    pixelRatio: -1,
    backgroundColor: 'invalid-color',
    label: 'Negative parameters'
  },
  {
    width: 50000,
    height: 50000,
    pixelRatio: 10.0,
    backgroundColor: '#ffffff',
    label: 'Extreme dimensions'
  }
];

describe('Export Functions - Comprehensive Parameter Validation', () => {

  describe('Export Format Parameter Testing', () => {
    exportFormats.forEach((format) => {
      it(`should handle ${format.toUpperCase()} export format`, async () => {
        const testData = generateGraphData(50);
        const validFormats = ['json', 'csv', 'pdf', 'png', 'svg', 'xml'];
        const isValidFormat = validFormats.includes(format);

        if (isValidFormat) {
          const startTime = performance.now();
          let exportResult;

          switch (format) {
            case 'json':
              exportResult = await exportToJSON(testData);
              break;
            case 'csv':
              exportResult = await exportToCSV(testData);
              break;
            case 'pdf':
              exportResult = await exportToPDF(testData);
              break;
            case 'png':
              exportResult = await exportToPNG(testData);
              break;
            case 'svg':
              exportResult = await exportToSVG(testData);
              break;
            case 'xml':
              exportResult = await exportToXML(testData);
              break;
            default:
              exportResult = null;
          }

          const exportTime = performance.now() - startTime;

          expect(exportResult).toBeDefined();
          expect(exportTime).toBeLessThan(EXPORT_TIMEOUT_MS);

          // Verify export result structure
          if (format === 'json') {
            expect(typeof exportResult).toBe('string');
            expect(() => JSON.parse(exportResult)).not.toThrow();
          } else if (format === 'csv') {
            expect(typeof exportResult).toBe('string');
            expect(exportResult).toContain(','); // Should have CSV format
          } else if (['png', 'pdf'].includes(format)) {
            expect(exportResult).toBeInstanceOf(Blob) ||
            expect(typeof exportResult).toBe('string'); // Base64 or Blob
          }
        } else {
          // Invalid formats should throw or return error
          await expect(async () => {
            await exportToJSON(testData, { format: format as any });
          }).rejects.toThrow();
        }
      });
    });
  });

  describe('Data Size Parameter Testing', () => {
    dataSizes.forEach(({ size, label, timeout }) => {
      it(`should handle ${label} (${size} items) export`, async () => {
        const testData = generateGraphData(size);

        // Test JSON export as it's typically fastest
        const startTime = performance.now();
        const exportResult = await exportToJSON(testData);
        const exportTime = performance.now() - startTime;

        expect(exportTime).toBeLessThan(timeout);

        if (size === 0) {
          // Empty data should still produce valid export
          expect(exportResult).toBeDefined();
          const parsed = JSON.parse(exportResult);
          expect(parsed.nodes || parsed.data || []).toHaveLength(0);
        } else {
          expect(exportResult).toBeDefined();
          expect(exportResult.length).toBeGreaterThan(0);

          // Verify data integrity for smaller datasets
          if (size <= 100) {
            const parsed = JSON.parse(exportResult);
            const nodeCount = (parsed.nodes || parsed.data || []).length;
            expect(nodeCount).toBeGreaterThanOrEqual(0);
            expect(nodeCount).toBeLessThanOrEqual(size);
          }
        }

        // Memory usage should be reasonable
        const approximateSize = exportResult.length * 2; // Rough UTF-16 size
        if (size <= 1000) {
          expect(approximateSize).toBeLessThan(10 * 1024 * 1024); // 10MB limit
        }
      });
    });
  });

  describe('Quality and Resolution Parameter Testing', () => {
    qualitySettings.forEach(({ quality, resolution, label }) => {
      it(`should handle quality settings: ${label}`, async () => {
        const testData = generateGraphData(20);
        const isValidQuality = quality >= 0 && quality <= 1 && !isNaN(quality) && isFinite(quality);
        const isValidResolution = resolution > 0 && resolution <= 2400 && !isNaN(resolution) && isFinite(resolution);

        if (isValidQuality && isValidResolution) {
          const exportOptions = {
            quality: quality,
            resolution: resolution,
            format: 'png' as const
          };

          const startTime = performance.now();
          const exportResult = await exportToPNG(testData, exportOptions);
          const exportTime = performance.now() - startTime;

          expect(exportResult).toBeDefined();
          expect(exportTime).toBeLessThan(EXPORT_TIMEOUT_MS);

          // Higher quality should generally result in larger files (for reasonable ranges)
          if (quality >= 0.1 && quality <= 1.0) {
            expect(exportResult).toBeInstanceOf(Blob) || expect(typeof exportResult).toBe('string');
          }
        } else {
          // Invalid quality/resolution should use defaults or throw
          const exportOptions = {
            quality: quality,
            resolution: resolution,
            format: 'png' as const
          };

          try {
            const exportResult = await exportToPNG(testData, exportOptions);
            // Should use default values
            expect(exportResult).toBeDefined();
          } catch (error) {
            // Or should throw with meaningful error
            expect(error).toBeInstanceOf(Error);
          }
        }
      });
    });
  });

  describe('File Size Limit Parameter Testing', () => {
    fileSizeLimits.forEach(({ limit, label }) => {
      it(`should handle file size limit: ${label}`, async () => {
        // Use larger dataset for size limit testing
        const testData = generateGraphData(200);
        const isValidLimit = limit >= 0 && isFinite(limit);

        const exportOptions = {
          fileSizeLimit: limit,
          format: 'json' as const
        };

        if (isValidLimit && limit > 0) {
          const exportResult = await exportToJSON(testData, exportOptions);
          const resultSize = exportResult.length * 2; // UTF-16 byte estimate

          if (limit < 10240) { // Very restrictive limits
            // Should either compress, truncate, or reject
            expect(resultSize <= limit * 2 || // Might be compressed
                   exportResult.includes('truncated') ||
                   exportResult.includes('compressed')).toBeTruthy();
          } else {
            // Normal limits should produce normal results
            expect(exportResult).toBeDefined();
            expect(exportResult.length).toBeGreaterThan(0);
          }
        } else if (limit === 0) {
          // No limit should export normally
          const exportResult = await exportToJSON(testData, exportOptions);
          expect(exportResult).toBeDefined();
          expect(exportResult.length).toBeGreaterThan(0);
        } else {
          // Invalid limits should use defaults or throw
          try {
            const exportResult = await exportToJSON(testData, exportOptions);
            expect(exportResult).toBeDefined(); // Used default
          } catch (error) {
            expect(error).toBeInstanceOf(Error); // Threw error
          }
        }
      });
    });
  });

  describe('Export Options Combination Testing', () => {
    exportOptionCombinations.forEach((options, index) => {
      it(`should handle export options combination ${index + 1}`, async () => {
        const testData = generateGraphData(30);

        try {
          const startTime = performance.now();
          const exportResult = await exportToJSON(testData, options);
          const exportTime = performance.now() - startTime;

          expect(exportTime).toBeLessThan(EXPORT_TIMEOUT_MS);
          expect(exportResult).toBeDefined();

          if (options.includeMetadata) {
            const parsed = JSON.parse(exportResult);
            expect(parsed.metadata || parsed.meta).toBeDefined();
          }

          if (options.includeTimestamp) {
            expect(exportResult).toMatch(/timestamp|date|time/i);
          }

          // Compression should affect result size (if valid)
          if (['gzip', 'zip', 'lzma'].includes(options.compression)) {
            expect(exportResult).toBeDefined();
            // Compressed results might be binary or encoded
          }

          // Encoding should affect result format
          if (options.encoding === 'base64') {
            expect(exportResult).toMatch(/^[A-Za-z0-9+/]+=*$/);
          }
        } catch (error) {
          // Invalid options should throw meaningful errors
          if (options.compression === 'invalid' || options.encoding === 'invalid') {
            expect(error).toBeInstanceOf(Error);
          } else {
            throw error; // Re-throw unexpected errors
          }
        }
      });
    });
  });

  describe('Canvas Export Parameter Testing', () => {
    canvasExportParams.forEach(({ width, height, pixelRatio, backgroundColor, label }) => {
      it(`should handle canvas export parameters: ${label}`, async () => {
        const testData = generateGraphData(25);
        const isValidDimensions = width > 0 && height > 0 && width <= 32767 && height <= 32767;
        const isValidPixelRatio = pixelRatio > 0 && pixelRatio <= 5.0;
        const isValidBackgroundColor = backgroundColor &&
          (backgroundColor === 'transparent' ||
           backgroundColor.match(/^#[0-9A-Fa-f]{6}$/) ||
           backgroundColor.match(/^#[0-9A-Fa-f]{3}$/));

        const exportOptions = {
          width: width,
          height: height,
          pixelRatio: pixelRatio,
          backgroundColor: backgroundColor,
          format: 'png' as const
        };

        if (isValidDimensions && isValidPixelRatio && isValidBackgroundColor) {
          const startTime = performance.now();
          const exportResult = await exportToPNG(testData, exportOptions);
          const exportTime = performance.now() - startTime;

          expect(exportResult).toBeDefined();

          // Large canvases should take longer but still be reasonable
          const expectedTimeout = (width * height > 1000000) ?
                                 LARGE_EXPORT_TIMEOUT_MS : EXPORT_TIMEOUT_MS;
          expect(exportTime).toBeLessThan(expectedTimeout);

          // Result should be image data
          expect(exportResult).toBeInstanceOf(Blob) || expect(typeof exportResult).toBe('string');
        } else {
          // Invalid parameters should either use defaults or throw
          try {
            const exportResult = await exportToPNG(testData, exportOptions);
            // Should use default values for invalid parameters
            expect(exportResult).toBeDefined();
          } catch (error) {
            // Or should throw with meaningful error message
            expect(error).toBeInstanceOf(Error);
            expect(error.message).toMatch(/invalid|dimension|parameter/i);
          }
        }
      });
    });
  });

  describe('Performance Testing with Parameter Combinations', () => {
    it('should maintain performance across different export combinations', async () => {
      const testCombinations = [
        { data: 50, format: 'json', quality: 0.8, label: 'JSON medium data' },
        { data: 100, format: 'csv', quality: 0.5, label: 'CSV large data' },
        { data: 200, format: 'png', quality: 1.0, label: 'PNG high quality' },
        { data: 75, format: 'svg', quality: 0.7, label: 'SVG vector export' }
      ];

      for (const combo of testCombinations) {
        const testData = generateGraphData(combo.data);
        const startTime = performance.now();

        let exportResult;
        switch (combo.format) {
          case 'json':
            exportResult = await exportToJSON(testData, { quality: combo.quality });
            break;
          case 'csv':
            exportResult = await exportToCSV(testData, { quality: combo.quality });
            break;
          case 'png':
            exportResult = await exportToPNG(testData, { quality: combo.quality });
            break;
          case 'svg':
            exportResult = await exportToSVG(testData, { quality: combo.quality });
            break;
        }

        const exportTime = performance.now() - startTime;

        expect(exportResult).toBeDefined();
        expect(exportTime).toBeLessThan(EXPORT_TIMEOUT_MS * 2);

        console.log(`Export combination "${combo.label}": ${exportTime.toFixed(2)}ms`);
      }
    });

    it('should handle concurrent exports efficiently', async () => {
      const testData = generateGraphData(50);
      const concurrentExports = 5;

      const exportPromises = Array.from({ length: concurrentExports }, (_, i) => {
        return exportToJSON(testData, {
          includeMetadata: true,
          includeTimestamp: true,
          exportId: `concurrent-export-${i}`
        });
      });

      const startTime = performance.now();
      const results = await Promise.all(exportPromises);
      const totalTime = performance.now() - startTime;

      expect(results.length).toBe(concurrentExports);
      results.forEach(result => {
        expect(result).toBeDefined();
        expect(typeof result).toBe('string');
      });

      // Concurrent exports should be reasonably efficient
      expect(totalTime).toBeLessThan(EXPORT_TIMEOUT_MS * 3);
    });
  });

  describe('Error Handling and Edge Cases', () => {
    it('should handle malformed data gracefully', async () => {
      const malformedDataSets = [
        null,
        undefined,
        {},
        [],
        { nodes: null, edges: undefined },
        { nodes: [{ id: null }], edges: [] },
        { nodes: [], edges: [{ source: 'missing', target: 'also-missing' }] },
        'not-an-object',
        { circular: null }
      ];

      // Create circular reference for the last test case
      malformedDataSets[malformedDataSets.length - 1].circular = malformedDataSets[malformedDataSets.length - 1];

      for (const malformedData of malformedDataSets) {
        try {
          const result = await exportToJSON(malformedData);

          // Should either produce valid empty result or handle gracefully
          expect(result).toBeDefined();

          if (malformedData === null || malformedData === undefined) {
            const parsed = JSON.parse(result);
            expect(parsed).toEqual({}) || expect(parsed.nodes).toEqual([]);
          }
        } catch (error) {
          // Should throw meaningful error for truly invalid data
          expect(error).toBeInstanceOf(Error);
          expect(error.message).toMatch(/invalid|malformed|data/i);
        }
      }
    });

    it('should handle export interruption and cleanup', async () => {
      const largeTestData = generateGraphData(2000);

      // Start export
      const exportPromise = exportToPNG(largeTestData, {
        width: 2000,
        height: 2000,
        quality: 1.0
      });

      // Wait a bit then test if we can still handle new exports
      setTimeout(() => {
        // This should not interfere with ongoing export
        exportToJSON({ nodes: [], edges: [] });
      }, 100);

      const result = await exportPromise;
      expect(result).toBeDefined();
    });

    it('should handle memory pressure during large exports', async () => {
      const extremeDataSizes = [1000, 2000, 5000];

      for (const size of extremeDataSizes) {
        const testData = generateGraphData(size);

        // This test mainly ensures no memory leaks or crashes
        const result = await exportToJSON(testData, {
          compression: 'gzip',
          includeMetadata: true
        });

        expect(result).toBeDefined();

        // Force garbage collection if available
        if (global.gc) {
          global.gc();
        }
      }
    });

    it('should validate export parameters thoroughly', async () => {
      const invalidParameterSets = [
        { format: null },
        { format: 'invalid-format' },
        { quality: 'not-a-number' },
        { width: 'not-a-number' },
        { height: -1 },
        { pixelRatio: 'invalid' },
        { backgroundColor: 'not-a-color' },
        { compression: 123 },
        { encoding: [] }
      ];

      const testData = generateGraphData(10);

      for (const invalidParams of invalidParameterSets) {
        try {
          await exportToJSON(testData, invalidParams);
          // Should either work with defaults or throw
        } catch (error) {
          expect(error).toBeInstanceOf(Error);
          expect(error.message).toMatch(/invalid|parameter|type/i);
        }
      }
    });
  });

  describe('Integration Testing', () => {
    it('should integrate with Timeline data exports', async () => {
      const timelineData = generateTimelineData(50);

      const formats = ['json', 'csv', 'xml'];

      for (const format of formats) {
        let result;

        switch (format) {
          case 'json':
            result = await exportToJSON(timelineData);
            break;
          case 'csv':
            result = await exportToCSV(timelineData);
            break;
          case 'xml':
            result = await exportToXML(timelineData);
            break;
        }

        expect(result).toBeDefined();

        // Timeline-specific validation
        if (format === 'json') {
          const parsed = JSON.parse(result);
          expect(parsed.milestones || parsed.events || parsed.timeline).toBeDefined();
        } else if (format === 'csv') {
          expect(result).toMatch(/date|time|milestone|event/i);
        }
      }
    });

    it('should handle mixed data type exports', async () => {
      const mixedData = {
        graph: generateGraphData(30),
        timeline: generateTimelineData(20),
        metadata: {
          created: new Date().toISOString(),
          version: '1.0.0',
          author: 'test-suite'
        }
      };

      const result = await exportToJSON(mixedData);
      expect(result).toBeDefined();

      const parsed = JSON.parse(result);
      expect(parsed.graph).toBeDefined();
      expect(parsed.timeline).toBeDefined();
      expect(parsed.metadata).toBeDefined();
    });
  });
});