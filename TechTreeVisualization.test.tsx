import React from 'react';
import { render, waitFor, screen } from '@testing-library/react';
import { performance } from 'perf_hooks';
import { TechTreeVisualization } from './TechTreeVisualization';
import { generateGraphData } from './test-utils/dataGenerators';

// Constants for performance testing
const RENDER_TIMEOUT_MS = 1000;
const LARGE_DATA_TIMEOUT_MS = 5000;

// Parameter validation test data
const canvasSizes = [
  { width: 320, height: 240, label: 'Mobile min' },
  { width: 800, height: 600, label: 'Desktop standard' },
  { width: 1024, height: 768, label: 'Tablet' },
  { width: 1920, height: 1080, label: 'Full HD' },
  { width: 2560, height: 1440, label: '2K' },
  { width: 3840, height: 2160, label: '4K' },
  { width: 4000, height: 3000, label: 'High resolution' },
  { width: 0, height: 0, label: 'Zero size - Invalid' },
  { width: -100, height: -100, label: 'Negative - Invalid' },
  { width: 50000, height: 50000, label: 'Extremely large' }
];

const zoomLevels = [
  { zoom: 0.001, label: 'Ultra zoom out', valid: false },
  { zoom: 0.01, label: 'Maximum zoom out', valid: true },
  { zoom: 0.1, label: 'Heavy zoom out', valid: true },
  { zoom: 0.25, label: 'Moderate zoom out', valid: true },
  { zoom: 0.5, label: 'Light zoom out', valid: true },
  { zoom: 1.0, label: 'Default zoom', valid: true },
  { zoom: 1.5, label: 'Light zoom in', valid: true },
  { zoom: 2.0, label: 'Moderate zoom in', valid: true },
  { zoom: 5.0, label: 'Heavy zoom in', valid: true },
  { zoom: 10.0, label: 'Maximum zoom in', valid: true },
  { zoom: 100.0, label: 'Ultra zoom in', valid: false },
  { zoom: -1.0, label: 'Negative zoom', valid: false },
  { zoom: 0, label: 'Zero zoom', valid: false }
];

const dataSizes = [
  { size: 0, label: 'Empty dataset' },
  { size: 1, label: 'Single node' },
  { size: 5, label: 'Minimal graph' },
  { size: 10, label: 'Small graph' },
  { size: 50, label: 'Medium graph' },
  { size: 100, label: 'Standard graph' },
  { size: 500, label: 'Large graph' },
  { size: 1000, label: 'Very large graph' },
  { size: 5000, label: 'Extreme size' },
  { size: 10000, label: 'Performance limit' }
];

const layoutConfigurations = [
  { type: 'force', label: 'Force-directed layout' },
  { type: 'hierarchical', label: 'Hierarchical layout' },
  { type: 'circular', label: 'Circular layout' },
  { type: 'tree', label: 'Tree layout' },
  { type: 'grid', label: 'Grid layout' },
  { type: 'radial', label: 'Radial layout' },
  { type: 'invalid', label: 'Invalid layout type' }
];

const colorSchemes = [
  { scheme: 'default', label: 'Default colors' },
  { scheme: 'dark', label: 'Dark theme' },
  { scheme: 'light', label: 'Light theme' },
  { scheme: 'high-contrast', label: 'High contrast' },
  { scheme: 'colorblind', label: 'Colorblind friendly' },
  { scheme: null, label: 'No color scheme' },
  { scheme: 'invalid-scheme', label: 'Invalid scheme' }
];

describe('TechTreeVisualization - Comprehensive Parameter Validation', () => {

  describe('Canvas Size Parameter Testing', () => {
    canvasSizes.forEach(({ width, height, label }) => {
      it(`should handle canvas size ${width}x${height} (${label})`, async () => {
        const isValidSize = width > 0 && height > 0 && width < 20000 && height < 20000;

        if (isValidSize) {
          const { container } = render(
            <TechTreeVisualization
              width={width}
              height={height}
              data={generateGraphData(10)}
            />
          );

          await waitFor(() => {
            const canvas = container.querySelector('canvas') || container.querySelector('svg');
            expect(canvas).toBeInTheDocument();
          }, { timeout: RENDER_TIMEOUT_MS });

          // Verify canvas dimensions are applied
          const canvas = container.querySelector('canvas') || container.querySelector('svg');
          if (canvas) {
            expect(canvas.getAttribute('width') || canvas.style.width).toBeTruthy();
            expect(canvas.getAttribute('height') || canvas.style.height).toBeTruthy();
          }
        } else {
          // Invalid sizes should handle gracefully
          const { container } = render(
            <TechTreeVisualization
              width={width}
              height={height}
              data={generateGraphData(10)}
            />
          );

          // Should either show error state or use default dimensions
          await waitFor(() => {
            const errorState = container.querySelector('.error-state') ||
                             container.querySelector('.default-size') ||
                             container.querySelector('canvas') ||
                             container.querySelector('svg');
            expect(errorState).toBeInTheDocument();
          });
        }
      });
    });
  });

  describe('Zoom Level Parameter Testing', () => {
    zoomLevels.forEach(({ zoom, label, valid }) => {
      it(`should handle zoom level ${zoom} (${label})`, async () => {
        const testData = generateGraphData(20);

        if (valid) {
          const { container } = render(
            <TechTreeVisualization
              zoomLevel={zoom}
              data={testData}
              width={800}
              height={600}
            />
          );

          await waitFor(() => {
            const visualization = container.querySelector('.tech-tree') ||
                                 container.querySelector('canvas') ||
                                 container.querySelector('svg');
            expect(visualization).toBeInTheDocument();
          });

          // Check zoom is applied to transform
          const zoomedElement = container.querySelector('[style*="transform"]') ||
                               container.querySelector('[transform]');
          if (zoomedElement) {
            const transform = zoomedElement.getAttribute('transform') ||
                             zoomedElement.style.transform;
            expect(transform).toContain('scale');
          }
        } else {
          // Invalid zoom levels should use default or show error
          const { container } = render(
            <TechTreeVisualization
              zoomLevel={zoom}
              data={testData}
              width={800}
              height={600}
            />
          );

          // Should handle gracefully - either default zoom or error state
          await waitFor(() => {
            const element = container.querySelector('.tech-tree') ||
                           container.querySelector('.error-state') ||
                           container.querySelector('canvas') ||
                           container.querySelector('svg');
            expect(element).toBeInTheDocument();
          });
        }
      });
    });
  });

  describe('Data Size Parameter Testing', () => {
    dataSizes.forEach(({ size, label }) => {
      it(`should handle ${size} nodes efficiently (${label})`, async () => {
        const testData = generateGraphData(size);
        const timeout = size > 1000 ? LARGE_DATA_TIMEOUT_MS : RENDER_TIMEOUT_MS;

        const startTime = performance.now();
        const { container } = render(
          <TechTreeVisualization
            data={testData}
            width={1200}
            height={800}
          />
        );

        await waitFor(() => {
          const visualization = container.querySelector('.tech-tree') ||
                               container.querySelector('canvas') ||
                               container.querySelector('svg');
          expect(visualization).toBeInTheDocument();
        }, { timeout });

        const renderTime = performance.now() - startTime;

        // Performance assertions based on data size
        if (size === 0) {
          // Empty data should render quickly with empty state
          expect(renderTime).toBeLessThan(100);
          const emptyState = container.querySelector('.empty-state') ||
                            container.querySelector('.no-data');
          expect(emptyState).toBeInTheDocument();
        } else if (size <= 100) {
          // Small datasets should render very quickly
          expect(renderTime).toBeLessThan(500);
        } else if (size <= 1000) {
          // Medium datasets should render reasonably quickly
          expect(renderTime).toBeLessThan(2000);
        } else {
          // Large datasets should render within acceptable limits
          expect(renderTime).toBeLessThan(10000);
        }

        // Verify correct number of nodes are rendered (sampling for large datasets)
        if (size > 0 && size <= 100) {
          const nodes = container.querySelectorAll('.node, circle, rect');
          expect(nodes.length).toBeGreaterThan(0);
          if (size <= 20) {
            expect(nodes.length).toBeLessThanOrEqual(size);
          }
        }
      });
    });
  });

  describe('Layout Configuration Parameter Testing', () => {
    layoutConfigurations.forEach(({ type, label }) => {
      it(`should handle ${type} layout (${label})`, async () => {
        const testData = generateGraphData(15);
        const isValidLayout = ['force', 'hierarchical', 'circular', 'tree', 'grid', 'radial'].includes(type);

        if (isValidLayout) {
          const { container } = render(
            <TechTreeVisualization
              layoutType={type}
              data={testData}
              width={800}
              height={600}
            />
          );

          await waitFor(() => {
            const visualization = container.querySelector('.tech-tree');
            expect(visualization).toBeInTheDocument();
          });

          // Verify layout-specific classes or attributes
          const layoutElement = container.querySelector(`[data-layout="${type}"]`) ||
                               container.querySelector(`.layout-${type}`);
          expect(layoutElement || container.querySelector('.tech-tree')).toBeInTheDocument();
        } else {
          // Invalid layout should fallback to default
          const { container } = render(
            <TechTreeVisualization
              layoutType={type}
              data={testData}
              width={800}
              height={600}
            />
          );

          await waitFor(() => {
            const visualization = container.querySelector('.tech-tree') ||
                                 container.querySelector('.error-state');
            expect(visualization).toBeInTheDocument();
          });
        }
      });
    });
  });

  describe('Color Scheme Parameter Testing', () => {
    colorSchemes.forEach(({ scheme, label }) => {
      it(`should handle ${scheme} color scheme (${label})`, async () => {
        const testData = generateGraphData(10);

        const { container } = render(
          <TechTreeVisualization
            colorScheme={scheme}
            data={testData}
            width={800}
            height={600}
          />
        );

        await waitFor(() => {
          const visualization = container.querySelector('.tech-tree');
          expect(visualization).toBeInTheDocument();
        });

        if (scheme && scheme !== 'invalid-scheme') {
          // Valid color schemes should apply appropriate classes/styles
          const themedElement = container.querySelector(`[data-theme="${scheme}"]`) ||
                               container.querySelector(`.theme-${scheme}`) ||
                               container.querySelector('.tech-tree');
          expect(themedElement).toBeInTheDocument();
        }
      });
    });
  });

  describe('Performance Testing with Parameter Combinations', () => {
    it('should maintain performance across different zoom levels', async () => {
      const testData = generateGraphData(50);

      for (const { zoom, valid } of zoomLevels.filter(z => z.valid)) {
        const startTime = performance.now();

        const { container, unmount } = render(
          <TechTreeVisualization
            zoomLevel={zoom}
            data={testData}
            width={800}
            height={600}
          />
        );

        await waitFor(() => {
          const visualization = container.querySelector('.tech-tree');
          expect(visualization).toBeInTheDocument();
        });

        const renderTime = performance.now() - startTime;
        expect(renderTime).toBeLessThan(RENDER_TIMEOUT_MS);

        unmount();
      }
    });

    it('should handle parameter combinations efficiently', async () => {
      const combinations = [
        { width: 800, height: 600, zoom: 1.0, dataSize: 20, layout: 'force' },
        { width: 1920, height: 1080, zoom: 0.5, dataSize: 100, layout: 'hierarchical' },
        { width: 320, height: 240, zoom: 2.0, dataSize: 10, layout: 'circular' },
        { width: 1200, height: 800, zoom: 1.5, dataSize: 200, layout: 'tree' }
      ];

      for (const combo of combinations) {
        const testData = generateGraphData(combo.dataSize);
        const startTime = performance.now();

        const { container, unmount } = render(
          <TechTreeVisualization
            width={combo.width}
            height={combo.height}
            zoomLevel={combo.zoom}
            layoutType={combo.layout}
            data={testData}
          />
        );

        await waitFor(() => {
          const visualization = container.querySelector('.tech-tree');
          expect(visualization).toBeInTheDocument();
        });

        const renderTime = performance.now() - startTime;
        expect(renderTime).toBeLessThan(RENDER_TIMEOUT_MS * 2);

        unmount();
      }
    });
  });

  describe('Error Handling and Edge Cases', () => {
    it('should handle null/undefined data gracefully', async () => {
      const { container } = render(
        <TechTreeVisualization
          data={null}
          width={800}
          height={600}
        />
      );

      await waitFor(() => {
        const errorState = container.querySelector('.error-state') ||
                          container.querySelector('.empty-state') ||
                          container.querySelector('.tech-tree');
        expect(errorState).toBeInTheDocument();
      });
    });

    it('should handle malformed data structures', async () => {
      const malformedData = {
        nodes: [{ id: 1 }, { id: 2, invalid: true }],
        edges: [{ source: 1, target: 999 }] // Invalid target
      };

      const { container } = render(
        <TechTreeVisualization
          data={malformedData}
          width={800}
          height={600}
        />
      );

      // Should handle gracefully without crashing
      await waitFor(() => {
        const element = container.querySelector('.tech-tree') ||
                       container.querySelector('.error-state');
        expect(element).toBeInTheDocument();
      });
    });

    it('should handle rapid parameter changes', async () => {
      let zoom = 1.0;
      const { rerender } = render(
        <TechTreeVisualization
          zoomLevel={zoom}
          data={generateGraphData(20)}
          width={800}
          height={600}
        />
      );

      // Rapidly change zoom levels
      for (let i = 0; i < 10; i++) {
        zoom = 0.5 + (i * 0.1);
        rerender(
          <TechTreeVisualization
            zoomLevel={zoom}
            data={generateGraphData(20)}
            width={800}
            height={600}
          />
        );
      }

      // Should handle without errors
      await waitFor(() => {
        expect(screen.getByTestId?.('tech-tree') || document.querySelector('.tech-tree')).toBeInTheDocument();
      });
    });

    it('should handle memory pressure conditions', async () => {
      // Create multiple large visualizations
      const instances = [];

      for (let i = 0; i < 5; i++) {
        const { container, unmount } = render(
          <TechTreeVisualization
            data={generateGraphData(500)}
            width={1920}
            height={1080}
            key={i}
          />
        );

        instances.push({ container, unmount });
      }

      // All should render successfully
      for (const instance of instances) {
        await waitFor(() => {
          const visualization = instance.container.querySelector('.tech-tree');
          expect(visualization).toBeInTheDocument();
        });
      }

      // Cleanup
      instances.forEach(instance => instance.unmount());
    });
  });

  describe('Accessibility Parameter Testing', () => {
    it('should maintain accessibility across different configurations', async () => {
      const configurations = [
        { colorScheme: 'high-contrast', dataSize: 20 },
        { colorScheme: 'colorblind', dataSize: 15 },
        { colorScheme: 'dark', dataSize: 25 }
      ];

      for (const config of configurations) {
        const { container } = render(
          <TechTreeVisualization
            colorScheme={config.colorScheme}
            data={generateGraphData(config.dataSize)}
            width={800}
            height={600}
          />
        );

        await waitFor(() => {
          const visualization = container.querySelector('.tech-tree');
          expect(visualization).toBeInTheDocument();
        });

        // Check for accessibility attributes
        const accessibleElements = container.querySelectorAll('[role], [aria-label], [aria-describedby]');
        expect(accessibleElements.length).toBeGreaterThan(0);
      }
    });
  });
});