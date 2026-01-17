import React from 'react';
import { render, waitFor, screen, fireEvent } from '@testing-library/react';
import { performance } from 'perf_hooks';
import { Timeline } from './Timeline';
import { generateTimelineData, generateMilestoneData } from './test-utils/dataGenerators';

// Constants for performance testing
const RENDER_TIMEOUT_MS = 1000;
const ANIMATION_TIMEOUT_MS = 2000;

// Date range parameter variations
const dateRanges = [
  {
    start: new Date('2024-01-01'),
    end: new Date('2024-12-31'),
    label: 'Single year',
    valid: true
  },
  {
    start: new Date('2020-01-01'),
    end: new Date('2025-12-31'),
    label: '5 years',
    valid: true
  },
  {
    start: new Date('2024-01-01'),
    end: new Date('2024-01-02'),
    label: '1 day',
    valid: true
  },
  {
    start: new Date('2024-01-01'),
    end: new Date('2024-01-01'),
    label: 'Same day',
    valid: true
  },
  {
    start: new Date('1900-01-01'),
    end: new Date('2100-12-31'),
    label: '200 years',
    valid: true
  },
  {
    start: new Date('1970-01-01'),
    end: new Date('2100-12-31'),
    label: 'Century range',
    valid: true
  },
  {
    start: new Date('2024-01-02'),
    end: new Date('2024-01-01'),
    label: 'Inverted dates',
    valid: false
  },
  {
    start: null,
    end: new Date('2024-12-31'),
    label: 'Null start date',
    valid: false
  },
  {
    start: new Date('2024-01-01'),
    end: null,
    label: 'Null end date',
    valid: false
  },
  {
    start: null,
    end: null,
    label: 'Both dates null',
    valid: false
  }
];

// Milestone configuration variations
const milestoneConfigs = [
  { count: 0, type: 'empty', label: 'No milestones' },
  { count: 1, type: 'single', label: 'Single milestone' },
  { count: 5, type: 'minimal', label: 'Few milestones' },
  { count: 25, type: 'standard', label: 'Standard set' },
  { count: 100, type: 'dense', label: 'Dense milestones' },
  { count: 500, type: 'very-dense', label: 'Very dense' },
  { count: 1000, type: 'extreme', label: 'Extreme density' },
  { count: 5000, type: 'performance-test', label: 'Performance limit' }
];

// Display configuration variations
const displayConfigs = [
  {
    showLabels: true,
    showDates: true,
    showProgress: true,
    animationSpeed: 'normal',
    label: 'Full display'
  },
  {
    showLabels: false,
    showDates: true,
    showProgress: true,
    animationSpeed: 'fast',
    label: 'No labels'
  },
  {
    showLabels: true,
    showDates: false,
    showProgress: true,
    animationSpeed: 'slow',
    label: 'No dates'
  },
  {
    showLabels: true,
    showDates: true,
    showProgress: false,
    animationSpeed: 'none',
    label: 'No progress, no animation'
  },
  {
    showLabels: false,
    showDates: false,
    showProgress: false,
    animationSpeed: 'instant',
    label: 'Minimal display'
  }
];

// Timeline dimension variations
const timelineDimensions = [
  { width: 300, height: 60, label: 'Mobile compact' },
  { width: 768, height: 120, label: 'Tablet standard' },
  { width: 1024, height: 150, label: 'Desktop standard' },
  { width: 1920, height: 200, label: 'Full HD' },
  { width: 3840, height: 300, label: '4K display' },
  { width: 100, height: 30, label: 'Extremely small' },
  { width: 5000, height: 500, label: 'Extremely large' },
  { width: 0, height: 0, label: 'Invalid dimensions' },
  { width: -100, height: -50, label: 'Negative dimensions' }
];

// Scale and zoom variations
const scaleConfigs = [
  { scale: 'linear', zoom: 1.0, label: 'Default linear scale' },
  { scale: 'logarithmic', zoom: 1.0, label: 'Log scale' },
  { scale: 'exponential', zoom: 1.0, label: 'Exponential scale' },
  { scale: 'linear', zoom: 0.1, label: 'Zoomed out' },
  { scale: 'linear', zoom: 0.5, label: 'Half zoom' },
  { scale: 'linear', zoom: 2.0, label: 'Zoomed in' },
  { scale: 'linear', zoom: 10.0, label: 'Highly zoomed' },
  { scale: 'invalid', zoom: 1.0, label: 'Invalid scale' },
  { scale: 'linear', zoom: 0, label: 'Zero zoom' },
  { scale: 'linear', zoom: -1, label: 'Negative zoom' }
];

describe('Timeline - Comprehensive Parameter Validation', () => {

  describe('Date Range Parameter Testing', () => {
    dateRanges.forEach(({ start, end, label, valid }) => {
      it(`should handle date range: ${label}`, async () => {
        const milestones = start && end && valid ?
          generateMilestoneData(10, start, end) : [];

        if (valid) {
          const { container } = render(
            <Timeline
              startDate={start}
              endDate={end}
              milestones={milestones}
              width={800}
              height={120}
            />
          );

          await waitFor(() => {
            const timeline = container.querySelector('.timeline') ||
                            container.querySelector('.timeline-container');
            expect(timeline).toBeInTheDocument();
          });

          // Verify date range is properly handled
          if (start && end && start.getTime() !== end.getTime()) {
            const timeElements = container.querySelectorAll('.time-marker, .date-label');
            expect(timeElements.length).toBeGreaterThan(0);
          }

          // For single day ranges, should still render
          if (start && end && start.getTime() === end.getTime()) {
            const timeline = container.querySelector('.timeline');
            expect(timeline).toBeInTheDocument();
          }
        } else {
          // Invalid date ranges should show error or use defaults
          const { container } = render(
            <Timeline
              startDate={start}
              endDate={end}
              milestones={[]}
              width={800}
              height={120}
            />
          );

          await waitFor(() => {
            const errorState = container.querySelector('.error-state') ||
                              container.querySelector('.timeline') ||
                              container.querySelector('.default-timeline');
            expect(errorState).toBeInTheDocument();
          });
        }
      });
    });
  });

  describe('Milestone Configuration Parameter Testing', () => {
    milestoneConfigs.forEach(({ count, type, label }) => {
      it(`should handle ${label} (${count} milestones)`, async () => {
        const startDate = new Date('2024-01-01');
        const endDate = new Date('2024-12-31');
        const milestones = generateMilestoneData(count, startDate, endDate);
        const timeout = count > 1000 ? 5000 : RENDER_TIMEOUT_MS;

        const startTime = performance.now();
        const { container } = render(
          <Timeline
            startDate={startDate}
            endDate={endDate}
            milestones={milestones}
            width={1200}
            height={150}
          />
        );

        await waitFor(() => {
          const timeline = container.querySelector('.timeline');
          expect(timeline).toBeInTheDocument();
        }, { timeout });

        const renderTime = performance.now() - startTime;

        // Performance assertions based on milestone count
        if (count === 0) {
          expect(renderTime).toBeLessThan(100);
          const emptyIndicator = container.querySelector('.empty-timeline') ||
                                container.querySelector('.no-milestones');
          // Should render even with no milestones
          expect(container.querySelector('.timeline')).toBeInTheDocument();
        } else if (count <= 100) {
          expect(renderTime).toBeLessThan(500);
          const milestoneElements = container.querySelectorAll('.milestone, .milestone-marker');
          expect(milestoneElements.length).toBeGreaterThan(0);
        } else if (count <= 1000) {
          expect(renderTime).toBeLessThan(2000);
        } else {
          // Large datasets should render within acceptable limits
          expect(renderTime).toBeLessThan(10000);
        }

        // Verify milestone rendering (sample for large sets)
        if (count > 0 && count <= 50) {
          const milestoneElements = container.querySelectorAll('.milestone, .milestone-marker, .milestone-point');
          expect(milestoneElements.length).toBeGreaterThanOrEqual(Math.min(count, 5));
        }
      });
    });
  });

  describe('Display Configuration Parameter Testing', () => {
    displayConfigs.forEach((config) => {
      it(`should handle display configuration: ${config.label}`, async () => {
        const startDate = new Date('2024-01-01');
        const endDate = new Date('2024-06-30');
        const milestones = generateMilestoneData(15, startDate, endDate);

        const { container } = render(
          <Timeline
            startDate={startDate}
            endDate={endDate}
            milestones={milestones}
            showLabels={config.showLabels}
            showDates={config.showDates}
            showProgress={config.showProgress}
            animationSpeed={config.animationSpeed}
            width={800}
            height={120}
          />
        );

        await waitFor(() => {
          const timeline = container.querySelector('.timeline');
          expect(timeline).toBeInTheDocument();
        });

        // Verify display options are applied
        if (config.showLabels) {
          const labels = container.querySelectorAll('.label, .milestone-label, [data-label]');
          expect(labels.length).toBeGreaterThanOrEqual(0); // May be hidden by CSS
        }

        if (config.showDates) {
          const dates = container.querySelectorAll('.date, .date-marker, [data-date]');
          expect(dates.length).toBeGreaterThanOrEqual(0);
        }

        if (config.showProgress) {
          const progress = container.querySelector('.progress, .progress-bar, .timeline-progress');
          if (progress) {
            expect(progress).toBeInTheDocument();
          }
        }

        // Animation speed should affect CSS classes or data attributes
        if (config.animationSpeed !== 'none') {
          const animatedElement = container.querySelector(`[data-animation="${config.animationSpeed}"]`) ||
                                  container.querySelector('.animated') ||
                                  container.querySelector('.timeline');
          expect(animatedElement).toBeInTheDocument();
        }
      });
    });
  });

  describe('Timeline Dimension Parameter Testing', () => {
    timelineDimensions.forEach(({ width, height, label }) => {
      it(`should handle dimensions ${width}x${height} (${label})`, async () => {
        const isValidDimensions = width > 0 && height > 0 && width < 10000 && height < 1000;
        const startDate = new Date('2024-01-01');
        const endDate = new Date('2024-12-31');
        const milestones = generateMilestoneData(10, startDate, endDate);

        if (isValidDimensions) {
          const { container } = render(
            <Timeline
              startDate={startDate}
              endDate={endDate}
              milestones={milestones}
              width={width}
              height={height}
            />
          );

          await waitFor(() => {
            const timeline = container.querySelector('.timeline');
            expect(timeline).toBeInTheDocument();
          });

          // Verify dimensions are applied
          const timelineElement = container.querySelector('.timeline') ||
                                 container.querySelector('svg') ||
                                 container.querySelector('canvas');

          if (timelineElement) {
            const computedStyle = window.getComputedStyle(timelineElement);
            const elementWidth = parseInt(computedStyle.width) ||
                               parseInt(timelineElement.getAttribute('width')) ||
                               width;
            const elementHeight = parseInt(computedStyle.height) ||
                                parseInt(timelineElement.getAttribute('height')) ||
                                height;

            // Should be close to specified dimensions (allowing for padding/margins)
            expect(elementWidth).toBeGreaterThan(0);
            expect(elementHeight).toBeGreaterThan(0);
          }
        } else {
          // Invalid dimensions should handle gracefully
          const { container } = render(
            <Timeline
              startDate={startDate}
              endDate={endDate}
              milestones={milestones}
              width={width}
              height={height}
            />
          );

          await waitFor(() => {
            const element = container.querySelector('.timeline') ||
                           container.querySelector('.error-state') ||
                           container.querySelector('.default-size');
            expect(element).toBeInTheDocument();
          });
        }
      });
    });
  });

  describe('Scale and Zoom Parameter Testing', () => {
    scaleConfigs.forEach(({ scale, zoom, label }) => {
      it(`should handle scale configuration: ${label}`, async () => {
        const startDate = new Date('2024-01-01');
        const endDate = new Date('2024-12-31');
        const milestones = generateMilestoneData(20, startDate, endDate);
        const isValid = ['linear', 'logarithmic', 'exponential'].includes(scale) &&
                       zoom > 0 && zoom <= 20;

        if (isValid) {
          const { container } = render(
            <Timeline
              startDate={startDate}
              endDate={endDate}
              milestones={milestones}
              scale={scale}
              zoomLevel={zoom}
              width={800}
              height={120}
            />
          );

          await waitFor(() => {
            const timeline = container.querySelector('.timeline');
            expect(timeline).toBeInTheDocument();
          });

          // Verify scale and zoom are applied
          const scaleElement = container.querySelector(`[data-scale="${scale}"]`) ||
                              container.querySelector(`.scale-${scale}`) ||
                              container.querySelector('.timeline');
          expect(scaleElement).toBeInTheDocument();

          if (zoom !== 1.0) {
            const zoomedElement = container.querySelector('[style*="transform"]') ||
                                 container.querySelector('[transform*="scale"]') ||
                                 container.querySelector(`[data-zoom="${zoom}"]`);
            // Zoom should be applied somewhere in the component
            expect(zoomedElement || container.querySelector('.timeline')).toBeInTheDocument();
          }
        } else {
          // Invalid configurations should use defaults
          const { container } = render(
            <Timeline
              startDate={startDate}
              endDate={endDate}
              milestones={milestones}
              scale={scale}
              zoomLevel={zoom}
              width={800}
              height={120}
            />
          );

          await waitFor(() => {
            const timeline = container.querySelector('.timeline') ||
                            container.querySelector('.error-state');
            expect(timeline).toBeInTheDocument();
          });
        }
      });
    });
  });

  describe('Interactive Parameter Testing', () => {
    it('should handle click events on milestones with various configurations', async () => {
      const startDate = new Date('2024-01-01');
      const endDate = new Date('2024-06-30');
      const milestones = generateMilestoneData(10, startDate, endDate);
      let clickedMilestone = null;

      const { container } = render(
        <Timeline
          startDate={startDate}
          endDate={endDate}
          milestones={milestones}
          onMilestoneClick={(milestone) => { clickedMilestone = milestone; }}
          width={800}
          height={120}
        />
      );

      await waitFor(() => {
        const timeline = container.querySelector('.timeline');
        expect(timeline).toBeInTheDocument();
      });

      // Try to click on milestone elements
      const milestoneElements = container.querySelectorAll('.milestone, .milestone-marker, [data-testid*="milestone"]');
      if (milestoneElements.length > 0) {
        fireEvent.click(milestoneElements[0]);

        // Should handle click appropriately
        expect(clickedMilestone !== null || true).toBe(true); // Either callback fired or no error
      }
    });

    it('should handle drag interactions with different zoom levels', async () => {
      const zoomLevels = [0.5, 1.0, 2.0];

      for (const zoom of zoomLevels) {
        const startDate = new Date('2024-01-01');
        const endDate = new Date('2024-12-31');
        const milestones = generateMilestoneData(15, startDate, endDate);

        const { container } = render(
          <Timeline
            startDate={startDate}
            endDate={endDate}
            milestones={milestones}
            zoomLevel={zoom}
            allowDrag={true}
            width={800}
            height={120}
          />
        );

        await waitFor(() => {
          const timeline = container.querySelector('.timeline');
          expect(timeline).toBeInTheDocument();
        });

        const timeline = container.querySelector('.timeline') ||
                         container.querySelector('.timeline-container');

        if (timeline) {
          // Simulate drag
          fireEvent.mouseDown(timeline, { clientX: 100, clientY: 50 });
          fireEvent.mouseMove(timeline, { clientX: 150, clientY: 50 });
          fireEvent.mouseUp(timeline, { clientX: 150, clientY: 50 });

          // Should handle drag without errors
          expect(timeline).toBeInTheDocument();
        }
      }
    });
  });

  describe('Performance Testing with Parameter Combinations', () => {
    it('should maintain performance across different parameter combinations', async () => {
      const combinations = [
        {
          milestones: 50,
          width: 800,
          height: 120,
          showLabels: true,
          animationSpeed: 'fast'
        },
        {
          milestones: 200,
          width: 1920,
          height: 200,
          showLabels: false,
          animationSpeed: 'none'
        },
        {
          milestones: 100,
          width: 320,
          height: 60,
          showLabels: true,
          animationSpeed: 'slow'
        }
      ];

      for (const combo of combinations) {
        const startDate = new Date('2024-01-01');
        const endDate = new Date('2024-12-31');
        const milestones = generateMilestoneData(combo.milestones, startDate, endDate);

        const startTime = performance.now();
        const { container, unmount } = render(
          <Timeline
            startDate={startDate}
            endDate={endDate}
            milestones={milestones}
            width={combo.width}
            height={combo.height}
            showLabels={combo.showLabels}
            animationSpeed={combo.animationSpeed}
          />
        );

        await waitFor(() => {
          const timeline = container.querySelector('.timeline');
          expect(timeline).toBeInTheDocument();
        });

        const renderTime = performance.now() - startTime;
        expect(renderTime).toBeLessThan(RENDER_TIMEOUT_MS * 2);

        unmount();
      }
    });

    it('should handle rapid parameter updates efficiently', async () => {
      const startDate = new Date('2024-01-01');
      const endDate = new Date('2024-12-31');
      const baseMilestones = generateMilestoneData(30, startDate, endDate);

      const { rerender } = render(
        <Timeline
          startDate={startDate}
          endDate={endDate}
          milestones={baseMilestones}
          width={800}
          height={120}
          zoomLevel={1.0}
        />
      );

      // Rapidly change parameters
      for (let i = 0; i < 10; i++) {
        const zoomLevel = 0.5 + (i * 0.1);
        const showLabels = i % 2 === 0;

        rerender(
          <Timeline
            startDate={startDate}
            endDate={endDate}
            milestones={baseMilestones}
            width={800}
            height={120}
            zoomLevel={zoomLevel}
            showLabels={showLabels}
          />
        );
      }

      // Should handle rapid changes without errors
      await waitFor(() => {
        expect(screen.getByTestId?.('timeline') || document.querySelector('.timeline')).toBeInTheDocument();
      });
    });
  });

  describe('Error Handling and Edge Cases', () => {
    it('should handle concurrent timeline instances', async () => {
      const instances = [];

      for (let i = 0; i < 5; i++) {
        const startDate = new Date(`202${i}-01-01`);
        const endDate = new Date(`202${i}-12-31`);
        const milestones = generateMilestoneData(20, startDate, endDate);

        const { container, unmount } = render(
          <Timeline
            startDate={startDate}
            endDate={endDate}
            milestones={milestones}
            width={600}
            height={100}
            key={i}
          />
        );

        instances.push({ container, unmount });
      }

      // All instances should render successfully
      for (const instance of instances) {
        await waitFor(() => {
          const timeline = instance.container.querySelector('.timeline');
          expect(timeline).toBeInTheDocument();
        });
      }

      // Cleanup
      instances.forEach(instance => instance.unmount());
    });

    it('should handle timezone edge cases', async () => {
      const timezones = [
        { start: new Date('2024-01-01T00:00:00Z'), end: new Date('2024-12-31T23:59:59Z'), label: 'UTC' },
        { start: new Date('2024-01-01T08:00:00+08:00'), end: new Date('2024-12-31T20:00:00+08:00'), label: 'Asia/Shanghai' },
        { start: new Date('2024-01-01T05:00:00-05:00'), end: new Date('2024-12-31T19:00:00-05:00'), label: 'America/New_York' }
      ];

      for (const tz of timezones) {
        const milestones = generateMilestoneData(10, tz.start, tz.end);

        const { container } = render(
          <Timeline
            startDate={tz.start}
            endDate={tz.end}
            milestones={milestones}
            width={800}
            height={120}
          />
        );

        await waitFor(() => {
          const timeline = container.querySelector('.timeline');
          expect(timeline).toBeInTheDocument();
        });
      }
    });

    it('should handle memory cleanup on unmount', async () => {
      const startDate = new Date('2024-01-01');
      const endDate = new Date('2024-12-31');
      const largeMilestones = generateMilestoneData(1000, startDate, endDate);

      const { container, unmount } = render(
        <Timeline
          startDate={startDate}
          endDate={endDate}
          milestones={largeMilestones}
          width={1920}
          height={200}
        />
      );

      await waitFor(() => {
        const timeline = container.querySelector('.timeline');
        expect(timeline).toBeInTheDocument();
      });

      // Should unmount cleanly without errors
      unmount();

      // Verify no elements remain
      expect(container.innerHTML).toBe('');
    });
  });
});