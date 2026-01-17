import * as d3 from 'd3';

describe('D3 Scaling Functions Integration', () => {
  describe('Linear Scaling', () => {
    it('should create accurate linear scales', () => {
      const scale = d3.scaleLinear()
        .domain([0, 100])
        .range([0, 800]);

      expect(scale(0)).toBe(0);
      expect(scale(50)).toBe(400);
      expect(scale(100)).toBe(800);
    });

    it('should handle negative domains correctly', () => {
      const scale = d3.scaleLinear()
        .domain([-50, 50])
        .range([0, 100]);

      expect(scale(-50)).toBe(0);
      expect(scale(0)).toBe(50);
      expect(scale(50)).toBe(100);
    });

    it('should support clamping', () => {
      const scale = d3.scaleLinear()
        .domain([0, 100])
        .range([0, 800])
        .clamp(true);

      expect(scale(-10)).toBe(0);
      expect(scale(150)).toBe(800);
    });

    it('should maintain precision with floating point values', () => {
      const scale = d3.scaleLinear()
        .domain([0, 1])
        .range([0, 1000]);

      expect(scale(0.1)).toBeCloseTo(100, 5);
      expect(scale(0.333)).toBeCloseTo(333, 2);
      expect(scale(0.999)).toBeCloseTo(999, 2);
    });

    it('should handle inverted ranges', () => {
      const scale = d3.scaleLinear()
        .domain([0, 100])
        .range([800, 0]);

      expect(scale(0)).toBe(800);
      expect(scale(50)).toBe(400);
      expect(scale(100)).toBe(0);
    });
  });

  describe('Logarithmic Scaling', () => {
    it('should create accurate log scales', () => {
      const scale = d3.scaleLog()
        .domain([1, 1000])
        .range([0, 300]);

      expect(scale(1)).toBe(0);
      expect(scale(10)).toBeCloseTo(100, 1);
      expect(scale(100)).toBeCloseTo(200, 1);
      expect(scale(1000)).toBe(300);
    });

    it('should handle different bases', () => {
      const scale2 = d3.scaleLog()
        .domain([1, 16])
        .range([0, 400])
        .base(2);

      expect(scale2(1)).toBe(0);
      expect(scale2(2)).toBeCloseTo(100, 1);
      expect(scale2(4)).toBeCloseTo(200, 1);
      expect(scale2(8)).toBeCloseTo(300, 1);
      expect(scale2(16)).toBe(400);
    });

    it('should throw error for zero or negative domain values', () => {
      expect(() => {
        d3.scaleLog().domain([0, 100]);
      }).toThrow();

      expect(() => {
        d3.scaleLog().domain([-10, 100]);
      }).toThrow();
    });

    it('should handle very large ranges correctly', () => {
      const scale = d3.scaleLog()
        .domain([1, 1000000])
        .range([0, 600]);

      expect(scale(1)).toBe(0);
      expect(scale(1000000)).toBe(600);
      expect(scale(1000)).toBeCloseTo(300, 1);
    });
  });

  describe('Power Scaling', () => {
    it('should create accurate power scales', () => {
      const scale = d3.scalePow()
        .exponent(2)
        .domain([0, 10])
        .range([0, 100]);

      expect(scale(0)).toBe(0);
      expect(scale(5)).toBe(25);
      expect(scale(10)).toBe(100);
    });

    it('should handle square root scaling', () => {
      const scale = d3.scaleSqrt()
        .domain([0, 100])
        .range([0, 300]);

      expect(scale(0)).toBe(0);
      expect(scale(25)).toBeCloseTo(150, 1);
      expect(scale(100)).toBe(300);
    });

    it('should support fractional exponents', () => {
      const scale = d3.scalePow()
        .exponent(0.5)
        .domain([0, 100])
        .range([0, 200]);

      expect(scale(0)).toBe(0);
      expect(scale(25)).toBeCloseTo(100, 1);
      expect(scale(100)).toBe(200);
    });
  });

  describe('Time Scaling', () => {
    it('should handle date ranges correctly', () => {
      const startDate = new Date('2020-01-01');
      const endDate = new Date('2020-12-31');

      const scale = d3.scaleTime()
        .domain([startDate, endDate])
        .range([0, 365]);

      const midYear = new Date('2020-07-01');
      expect(scale(startDate)).toBe(0);
      expect(scale(endDate)).toBeCloseTo(365, 1);
      expect(scale(midYear)).toBeCloseTo(182.5, 5);
    });

    it('should support time intervals', () => {
      const scale = d3.scaleTime()
        .domain([new Date(2020, 0, 1), new Date(2020, 11, 31)])
        .range([0, 1200]);

      expect(scale.ticks(d3.timeMonth)).toHaveLength(12);
      expect(scale.ticks(d3.timeWeek)).toHaveLength(53);
    });
  });

  describe('Ordinal Scaling', () => {
    it('should map discrete values correctly', () => {
      const scale = d3.scaleOrdinal()
        .domain(['a', 'b', 'c'])
        .range(['red', 'green', 'blue']);

      expect(scale('a')).toBe('red');
      expect(scale('b')).toBe('green');
      expect(scale('c')).toBe('blue');
    });

    it('should handle unknown values with implicit domain', () => {
      const scale = d3.scaleOrdinal()
        .range(['red', 'green', 'blue']);

      expect(scale('a')).toBe('red');
      expect(scale('b')).toBe('green');
      expect(scale('c')).toBe('blue');
      expect(scale('d')).toBe('red'); // Cycles back
    });

    it('should support custom unknown values', () => {
      const scale = d3.scaleOrdinal()
        .domain(['a', 'b', 'c'])
        .range(['red', 'green', 'blue'])
        .unknown('gray');

      expect(scale('d')).toBe('gray');
    });
  });

  describe('Band and Point Scaling', () => {
    it('should create proper band scales', () => {
      const scale = d3.scaleBand()
        .domain(['A', 'B', 'C', 'D'])
        .range([0, 400])
        .padding(0.1);

      expect(scale.bandwidth()).toBeGreaterThan(0);
      expect(scale('A')).toBe(0);
      expect(scale('D')).toBeLessThan(400);
    });

    it('should handle point scales correctly', () => {
      const scale = d3.scalePoint()
        .domain(['A', 'B', 'C', 'D'])
        .range([0, 300])
        .padding(0.2);

      expect(scale('A')).toBeGreaterThan(0);
      expect(scale('D')).toBeLessThan(300);
      expect(scale.step()).toBeGreaterThan(0);
    });
  });

  describe('Color Scaling', () => {
    it('should create sequential color scales', () => {
      const scale = d3.scaleSequential(d3.interpolateViridis)
        .domain([0, 100]);

      const color1 = scale(0);
      const color2 = scale(50);
      const color3 = scale(100);

      expect(color1).toMatch(/^#[0-9a-f]{6}$/i);
      expect(color2).toMatch(/^#[0-9a-f]{6}$/i);
      expect(color3).toMatch(/^#[0-9a-f]{6}$/i);
      expect(color1).not.toBe(color3);
    });

    it('should create categorical color scales', () => {
      const scale = d3.scaleOrdinal(d3.schemeCategory10);

      const colors = ['A', 'B', 'C'].map(scale);
      expect(colors).toHaveLength(3);
      expect(new Set(colors)).toHaveLength(3); // All unique
    });

    it('should support custom color interpolation', () => {
      const customInterpolator = d3.interpolateRgb('red', 'blue');
      const scale = d3.scaleSequential(customInterpolator)
        .domain([0, 1]);

      expect(scale(0)).toBe('rgb(255, 0, 0)');
      expect(scale(1)).toBe('rgb(0, 0, 255)');
    });
  });

  describe('Performance Testing', () => {
    it('should handle frequent scale operations efficiently', () => {
      const scale = d3.scaleLinear()
        .domain([0, 1000])
        .range([0, 800]);

      const startTime = performance.now();
      const iterations = 10000;

      for (let i = 0; i < iterations; i++) {
        scale(Math.random() * 1000);
      }

      const endTime = performance.now();
      const timePerOperation = (endTime - startTime) / iterations;

      expect(timePerOperation).toBeLessThan(0.01); // Less than 0.01ms per operation
    });

    it('should handle domain/range updates efficiently', () => {
      const scale = d3.scaleLinear();
      const operations = 1000;
      const startTime = performance.now();

      for (let i = 0; i < operations; i++) {
        scale.domain([0, i]).range([0, i * 10]);
      }

      const endTime = performance.now();
      const timePerOperation = (endTime - startTime) / operations;

      expect(timePerOperation).toBeLessThan(0.1); // Less than 0.1ms per update
    });

    it('should perform well with large ordinal domains', () => {
      const largeDomain = Array.from({ length: 10000 }, (_, i) => `item-${i}`);
      const scale = d3.scaleOrdinal()
        .domain(largeDomain)
        .range(d3.schemeCategory10);

      const startTime = performance.now();

      // Test random access
      for (let i = 0; i < 1000; i++) {
        const randomIndex = Math.floor(Math.random() * largeDomain.length);
        scale(largeDomain[randomIndex]);
      }

      const endTime = performance.now();
      expect(endTime - startTime).toBeLessThan(100); // Should complete within 100ms
    });
  });

  describe('Edge Cases and Error Handling', () => {
    it('should handle zero-width domains', () => {
      const scale = d3.scaleLinear()
        .domain([5, 5])
        .range([0, 100]);

      expect(scale(5)).toBe(50); // Should return midpoint of range
      expect(scale(10)).toBe(50);
    });

    it('should handle infinite values', () => {
      const scale = d3.scaleLinear()
        .domain([0, 100])
        .range([0, 800]);

      expect(scale(Infinity)).toBe(Infinity);
      expect(scale(-Infinity)).toBe(-Infinity);
    });

    it('should handle NaN values', () => {
      const scale = d3.scaleLinear()
        .domain([0, 100])
        .range([0, 800]);

      expect(isNaN(scale(NaN))).toBe(true);
    });

    it('should handle very small domain ranges', () => {
      const scale = d3.scaleLinear()
        .domain([0.0000001, 0.0000002])
        .range([0, 1000]);

      expect(scale(0.00000015)).toBeCloseTo(500, 1);
    });

    it('should handle very large domain ranges', () => {
      const scale = d3.scaleLinear()
        .domain([0, 1e15])
        .range([0, 100]);

      expect(scale(5e14)).toBe(50);
    });
  });

  describe('Inversion and Interpolation', () => {
    it('should support scale inversion', () => {
      const scale = d3.scaleLinear()
        .domain([0, 100])
        .range([0, 800]);

      expect(scale.invert(400)).toBe(50);
      expect(scale.invert(0)).toBe(0);
      expect(scale.invert(800)).toBe(100);
    });

    it('should handle custom interpolators', () => {
      const customInterpolator = (a: number, b: number) => {
        return (t: number) => a + (b - a) * t * t; // Quadratic interpolation
      };

      const scale = d3.scaleLinear()
        .domain([0, 10])
        .range([0, 100])
        .interpolate(customInterpolator);

      expect(scale(5)).toBe(25); // Quadratic: (5/10)^2 * 100 = 25
    });

    it('should support multi-segment scales', () => {
      const scale = d3.scaleLinear()
        .domain([0, 50, 100])
        .range([0, 200, 300]);

      expect(scale(0)).toBe(0);
      expect(scale(25)).toBe(100);
      expect(scale(50)).toBe(200);
      expect(scale(75)).toBe(250);
      expect(scale(100)).toBe(300);
    });
  });

  describe('Scale Composition and Chaining', () => {
    it('should support scale composition', () => {
      const scale1 = d3.scaleLinear()
        .domain([0, 100])
        .range([0, 1]);

      const scale2 = d3.scaleLinear()
        .domain([0, 1])
        .range([0, 800]);

      const composedValue = scale2(scale1(50));
      expect(composedValue).toBe(400);
    });

    it('should handle scale copying correctly', () => {
      const originalScale = d3.scaleLinear()
        .domain([0, 100])
        .range([0, 800])
        .clamp(true);

      const copiedScale = originalScale.copy();

      expect(copiedScale(50)).toBe(originalScale(50));
      expect(copiedScale.domain()).toEqual(originalScale.domain());
      expect(copiedScale.range()).toEqual(originalScale.range());
      expect(copiedScale.clamp()).toBe(originalScale.clamp());

      // Modifying copy shouldn't affect original
      copiedScale.domain([0, 200]);
      expect(originalScale.domain()).toEqual([0, 100]);
    });

    it('should support nice() for clean domains', () => {
      const scale = d3.scaleLinear()
        .domain([0.201, 0.899])
        .nice();

      const niceDomain = scale.domain();
      expect(niceDomain[0]).toBeLessThanOrEqual(0.201);
      expect(niceDomain[1]).toBeGreaterThanOrEqual(0.899);
      expect(niceDomain[0] % 0.1).toBeCloseTo(0, 5);
      expect(niceDomain[1] % 0.1).toBeCloseTo(0, 5);
    });
  });

  describe('Quantile and Quantize Scales', () => {
    it('should create quantile scales correctly', () => {
      const data = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10];
      const scale = d3.scaleQuantile()
        .domain(data)
        .range(['low', 'medium', 'high']);

      expect(scale.quantiles()).toHaveLength(2);
      expect(scale(1)).toBe('low');
      expect(scale(5)).toBe('medium');
      expect(scale(10)).toBe('high');
    });

    it('should create quantize scales correctly', () => {
      const scale = d3.scaleQuantize()
        .domain([0, 100])
        .range(['red', 'orange', 'yellow', 'green']);

      expect(scale(10)).toBe('red');
      expect(scale(30)).toBe('orange');
      expect(scale(60)).toBe('yellow');
      expect(scale(90)).toBe('green');
    });

    it('should handle threshold scales', () => {
      const scale = d3.scaleThreshold()
        .domain([10, 20, 30])
        .range(['a', 'b', 'c', 'd']);

      expect(scale(5)).toBe('a');
      expect(scale(15)).toBe('b');
      expect(scale(25)).toBe('c');
      expect(scale(35)).toBe('d');
    });
  });

  describe('Memory and Performance Optimization', () => {
    it('should not leak memory with frequent scale creation', () => {
      const initialMemory = getMemoryUsage();
      const scales: d3.ScaleLinear<number, number, never>[] = [];

      // Create many scales
      for (let i = 0; i < 1000; i++) {
        scales.push(d3.scaleLinear()
          .domain([0, i])
          .range([0, i * 10]));
      }

      // Use scales
      scales.forEach((scale, i) => {
        scale(i / 2);
      });

      // Clear references
      scales.length = 0;

      if (global.gc) {
        global.gc();
      }

      const finalMemory = getMemoryUsage();
      const memoryIncrease = finalMemory - initialMemory;

      expect(memoryIncrease).toBeLessThan(10 * 1024 * 1024); // Less than 10MB
    });

    it('should efficiently handle scale updates', () => {
      const scale = d3.scaleLinear()
        .domain([0, 100])
        .range([0, 800]);

      const startTime = performance.now();

      // Rapidly update scale properties
      for (let i = 0; i < 10000; i++) {
        scale.domain([0, 100 + i]);
        scale.range([0, 800 + i]);
        scale(50);
      }

      const endTime = performance.now();
      expect(endTime - startTime).toBeLessThan(1000); // Should complete within 1 second
    });
  });

  // Helper function for memory usage (works in Node.js environment)
  function getMemoryUsage(): number {
    if (typeof process !== 'undefined' && process.memoryUsage) {
      return process.memoryUsage().heapUsed;
    }
    return 0;
  }
});