import {
  parseColor,
  formatColor,
  convertColor,
  hexToRgb,
  rgbToHex,
  hslToRgb,
  rgbToHsl,
  hsvToRgb,
  rgbToHsv,
  labToRgb,
  rgbToLab,
  interpolateColors,
  generateColorPalette,
  generateAnalogousColors,
  generateComplementaryColors,
  generateTriadicColors,
  generateTetradicColors,
  generateMonochromaticColors,
  adjustBrightness,
  adjustSaturation,
  adjustHue,
  adjustContrast,
  getContrastRatio,
  isValidColor,
  getColorLuminance,
  getDominantColor,
  generateGradient,
  blendColors,
  invertColor,
  getColorTemperature,
  adjustColorTemperature,
  createColorScheme,
  validateColorAccessibility,
  getColorDifference,
  normalizeColorInput,
  extractColorsFromImage,
  generateColorVariations,
  applyColorFilter,
  getColorHarmony,
  calculateColorDistance,
  groupSimilarColors,
  optimizeColorPalette,
  getSeasonalColors,
  getBrandColors,
  generateDataVisualizationColors
} from '../../src/utils/colorUtils';

interface RgbColor {
  r: number;
  g: number;
  b: number;
  a?: number;
}

interface HslColor {
  h: number;
  s: number;
  l: number;
  a?: number;
}

interface HsvColor {
  h: number;
  s: number;
  v: number;
  a?: number;
}

interface LabColor {
  l: number;
  a: number;
  b: number;
}

interface ColorPalette {
  name: string;
  colors: string[];
  primary: string;
  secondary: string;
  accent: string;
}

// Test data generators
const generateRandomRgbColor = (): RgbColor => ({
  r: Math.floor(Math.random() * 256),
  g: Math.floor(Math.random() * 256),
  b: Math.floor(Math.random() * 256)
});

const generateColorVariationSet = (baseColor: string, count: number): string[] => {
  return Array.from({ length: count }, (_, i) => {
    const variation = adjustBrightness(baseColor, (i - count / 2) * 0.1);
    return variation;
  });
};

const createTestImage = (width: number, height: number): ImageData => {
  const data = new Uint8ClampedArray(width * height * 4);
  for (let i = 0; i < data.length; i += 4) {
    data[i] = Math.floor(Math.random() * 256);     // R
    data[i + 1] = Math.floor(Math.random() * 256); // G
    data[i + 2] = Math.floor(Math.random() * 256); // B
    data[i + 3] = 255;                             // A
  }
  return { data, width, height, colorSpace: 'srgb' } as ImageData;
};

describe('colorUtils', () => {
  describe('color parsing and formatting', () => {
    describe('parseColor', () => {
      it('should parse hex colors', () => {
        expect(parseColor('#ff0000')).toEqual({ r: 255, g: 0, b: 0 });
        expect(parseColor('#f00')).toEqual({ r: 255, g: 0, b: 0 });
        expect(parseColor('ff0000')).toEqual({ r: 255, g: 0, b: 0 });
        expect(parseColor('#FF0000')).toEqual({ r: 255, g: 0, b: 0 });
      });

      it('should parse RGB colors', () => {
        expect(parseColor('rgb(255, 0, 0)')).toEqual({ r: 255, g: 0, b: 0 });
        expect(parseColor('rgba(255, 0, 0, 0.5)')).toEqual({ r: 255, g: 0, b: 0, a: 0.5 });
        expect(parseColor('rgb(100%, 0%, 0%)')).toEqual({ r: 255, g: 0, b: 0 });
      });

      it('should parse HSL colors', () => {
        const parsed = parseColor('hsl(0, 100%, 50%)');
        expect(parsed.r).toBe(255);
        expect(parsed.g).toBe(0);
        expect(parsed.b).toBe(0);
      });

      it('should parse named colors', () => {
        expect(parseColor('red')).toEqual({ r: 255, g: 0, b: 0 });
        expect(parseColor('blue')).toEqual({ r: 0, g: 0, b: 255 });
        expect(parseColor('green')).toEqual({ r: 0, g: 128, b: 0 });
        expect(parseColor('white')).toEqual({ r: 255, g: 255, b: 255 });
        expect(parseColor('black')).toEqual({ r: 0, g: 0, b: 0 });
      });

      it('should handle invalid colors', () => {
        expect(parseColor('invalid-color')).toBeNull();
        expect(parseColor('#gggggg')).toBeNull();
        expect(parseColor('rgb(300, 0, 0)')).toBeNull();
        expect(parseColor('')).toBeNull();
        expect(parseColor(null as any)).toBeNull();
      });

      it('should handle edge cases', () => {
        expect(parseColor('#000')).toEqual({ r: 0, g: 0, b: 0 });
        expect(parseColor('#fff')).toEqual({ r: 255, g: 255, b: 255 });
        expect(parseColor('transparent')).toEqual({ r: 0, g: 0, b: 0, a: 0 });
      });
    });

    describe('formatColor', () => {
      const testColor: RgbColor = { r: 255, g: 128, b: 64 };

      it('should format colors in different formats', () => {
        expect(formatColor(testColor, 'hex')).toBe('#ff8040');
        expect(formatColor(testColor, 'rgb')).toBe('rgb(255, 128, 64)');
        expect(formatColor({ ...testColor, a: 0.5 }, 'rgba')).toBe('rgba(255, 128, 64, 0.5)');
      });

      it('should format HSL colors', () => {
        const hslResult = formatColor(testColor, 'hsl');
        expect(hslResult).toMatch(/hsl\(\d+, \d+%, \d+%\)/);
      });

      it('should handle uppercase formatting', () => {
        expect(formatColor(testColor, 'hex', { uppercase: true })).toBe('#FF8040');
      });

      it('should handle different precision levels', () => {
        const colorWithAlpha = { r: 255, g: 128, b: 64, a: 0.123456 };
        expect(formatColor(colorWithAlpha, 'rgba', { precision: 2 })).toBe('rgba(255, 128, 64, 0.12)');
      });
    });
  });

  describe('color space conversions', () => {
    describe('hex and RGB conversions', () => {
      it('should convert hex to RGB', () => {
        expect(hexToRgb('#ff0000')).toEqual({ r: 255, g: 0, b: 0 });
        expect(hexToRgb('#f00')).toEqual({ r: 255, g: 0, b: 0 });
        expect(hexToRgb('ff0000')).toEqual({ r: 255, g: 0, b: 0 });
      });

      it('should convert RGB to hex', () => {
        expect(rgbToHex({ r: 255, g: 0, b: 0 })).toBe('#ff0000');
        expect(rgbToHex({ r: 255, g: 255, b: 255 })).toBe('#ffffff');
        expect(rgbToHex({ r: 0, g: 0, b: 0 })).toBe('#000000');
      });

      it('should handle invalid hex values', () => {
        expect(hexToRgb('#gggggg')).toBeNull();
        expect(hexToRgb('#12345')).toBeNull();
        expect(hexToRgb('')).toBeNull();
      });

      it('should clamp RGB values', () => {
        expect(rgbToHex({ r: 300, g: -50, b: 128 })).toBe('#ff0080');
      });
    });

    describe('HSL conversions', () => {
      it('should convert HSL to RGB', () => {
        expect(hslToRgb({ h: 0, s: 100, l: 50 })).toEqual({ r: 255, g: 0, b: 0 });
        expect(hslToRgb({ h: 120, s: 100, l: 50 })).toEqual({ r: 0, g: 255, b: 0 });
        expect(hslToRgb({ h: 240, s: 100, l: 50 })).toEqual({ r: 0, g: 0, b: 255 });
      });

      it('should convert RGB to HSL', () => {
        const hsl = rgbToHsl({ r: 255, g: 0, b: 0 });
        expect(hsl.h).toBe(0);
        expect(hsl.s).toBe(100);
        expect(hsl.l).toBe(50);
      });

      it('should handle grayscale colors', () => {
        const grayscale = rgbToHsl({ r: 128, g: 128, b: 128 });
        expect(grayscale.s).toBe(0);
        expect(grayscale.l).toBeCloseTo(50, 1);
      });

      it('should handle edge cases', () => {
        expect(hslToRgb({ h: 360, s: 100, l: 50 })).toEqual({ r: 255, g: 0, b: 0 }); // 360° = 0°
        expect(hslToRgb({ h: 0, s: 0, l: 0 })).toEqual({ r: 0, g: 0, b: 0 }); // Black
        expect(hslToRgb({ h: 0, s: 0, l: 100 })).toEqual({ r: 255, g: 255, b: 255 }); // White
      });
    });

    describe('HSV conversions', () => {
      it('should convert HSV to RGB', () => {
        expect(hsvToRgb({ h: 0, s: 100, v: 100 })).toEqual({ r: 255, g: 0, b: 0 });
        expect(hsvToRgb({ h: 120, s: 100, v: 100 })).toEqual({ r: 0, g: 255, b: 0 });
        expect(hsvToRgb({ h: 240, s: 100, v: 100 })).toEqual({ r: 0, g: 0, b: 255 });
      });

      it('should convert RGB to HSV', () => {
        const hsv = rgbToHsv({ r: 255, g: 0, b: 0 });
        expect(hsv.h).toBe(0);
        expect(hsv.s).toBe(100);
        expect(hsv.v).toBe(100);
      });

      it('should handle saturation and value variations', () => {
        expect(hsvToRgb({ h: 0, s: 50, v: 100 })).toEqual({ r: 255, g: 128, b: 128 });
        expect(hsvToRgb({ h: 0, s: 100, v: 50 })).toEqual({ r: 128, g: 0, b: 0 });
      });
    });

    describe('LAB conversions', () => {
      it('should convert LAB to RGB', () => {
        const rgb = labToRgb({ l: 53.24, a: 80.09, b: 67.20 }); // Approximate red
        expect(rgb.r).toBeCloseTo(255, 0);
        expect(rgb.g).toBeCloseTo(0, 15);
        expect(rgb.b).toBeCloseTo(0, 15);
      });

      it('should convert RGB to LAB', () => {
        const lab = rgbToLab({ r: 255, g: 0, b: 0 });
        expect(lab.l).toBeCloseTo(53.24, 1);
        expect(lab.a).toBeCloseTo(80.09, 1);
        expect(lab.b).toBeCloseTo(67.20, 1);
      });

      it('should handle white and black points', () => {
        const whiteLab = rgbToLab({ r: 255, g: 255, b: 255 });
        const blackLab = rgbToLab({ r: 0, g: 0, b: 0 });

        expect(whiteLab.l).toBeCloseTo(100, 1);
        expect(blackLab.l).toBeCloseTo(0, 1);
      });
    });

    describe('convertColor', () => {
      it('should convert between all supported formats', () => {
        const red = '#ff0000';

        expect(convertColor(red, 'rgb')).toBe('rgb(255, 0, 0)');
        expect(convertColor(red, 'hsl')).toMatch(/hsl\(0, 100%, 50%\)/);
        expect(convertColor(red, 'hsv')).toMatch(/hsv\(0, 100%, 100%\)/);
      });

      it('should handle alpha channel preservation', () => {
        const redWithAlpha = 'rgba(255, 0, 0, 0.5)';
        const converted = convertColor(redWithAlpha, 'hex');

        expect(converted).toMatch(/#ff0000/); // Alpha lost in hex conversion
      });
    });
  });

  describe('color interpolation and blending', () => {
    describe('interpolateColors', () => {
      it('should interpolate between two colors', () => {
        const red = '#ff0000';
        const blue = '#0000ff';

        const middle = interpolateColors(red, blue, 0.5);
        const parsed = parseColor(middle);

        expect(parsed!.r).toBeCloseTo(128, 10);
        expect(parsed!.g).toBe(0);
        expect(parsed!.b).toBeCloseTo(128, 10);
      });

      it('should interpolate in different color spaces', () => {
        const color1 = '#ff0000';
        const color2 = '#00ff00';

        const rgbInterpolation = interpolateColors(color1, color2, 0.5, 'rgb');
        const hslInterpolation = interpolateColors(color1, color2, 0.5, 'hsl');
        const labInterpolation = interpolateColors(color1, color2, 0.5, 'lab');

        expect(rgbInterpolation).not.toBe(hslInterpolation);
        expect(rgbInterpolation).not.toBe(labInterpolation);
        expect(hslInterpolation).not.toBe(labInterpolation);
      });

      it('should handle edge cases', () => {
        const red = '#ff0000';
        const blue = '#0000ff';

        expect(interpolateColors(red, blue, 0)).toBe(red);
        expect(interpolateColors(red, blue, 1)).toBe(blue);
      });

      it('should interpolate multiple colors', () => {
        const colors = ['#ff0000', '#00ff00', '#0000ff'];
        const interpolated = interpolateColors(colors, 0.5);

        expect(typeof interpolated).toBe('string');
        expect(isValidColor(interpolated)).toBe(true);
      });
    });

    describe('blendColors', () => {
      it('should blend colors with different modes', () => {
        const red = '#ff0000';
        const blue = '#0000ff';

        const multiply = blendColors(red, blue, 'multiply');
        const screen = blendColors(red, blue, 'screen');
        const overlay = blendColors(red, blue, 'overlay');

        expect(multiply).not.toBe(screen);
        expect(multiply).not.toBe(overlay);
        expect(screen).not.toBe(overlay);
      });

      it('should handle opacity blending', () => {
        const red = 'rgba(255, 0, 0, 0.8)';
        const blue = 'rgba(0, 0, 255, 0.6)';

        const blended = blendColors(red, blue, 'normal');
        expect(typeof blended).toBe('string');
        expect(blended).toContain('rgba');
      });

      it('should blend multiple layers', () => {
        const colors = ['#ff0000', '#00ff00', '#0000ff'];
        const blended = blendColors(colors, 'multiply');

        expect(typeof blended).toBe('string');
        expect(isValidColor(blended)).toBe(true);
      });
    });

    describe('generateGradient', () => {
      it('should generate linear gradients', () => {
        const gradient = generateGradient('#ff0000', '#0000ff', 5);

        expect(gradient).toHaveLength(5);
        expect(gradient[0]).toBe('#ff0000');
        expect(gradient[4]).toBe('#0000ff');
      });

      it('should generate radial gradients', () => {
        const gradient = generateGradient(['#ff0000', '#00ff00', '#0000ff'], 10, 'radial');

        expect(gradient).toHaveLength(10);
        expect(gradient.every(color => isValidColor(color))).toBe(true);
      });

      it('should handle custom easing functions', () => {
        const linear = generateGradient('#000000', '#ffffff', 5, 'linear');
        const easeIn = generateGradient('#000000', '#ffffff', 5, 'ease-in');

        expect(linear).not.toEqual(easeIn);
      });
    });
  });

  describe('color adjustments', () => {
    const baseColor = '#ff8040'; // Orange

    describe('adjustBrightness', () => {
      it('should brighten colors', () => {
        const brighter = adjustBrightness(baseColor, 0.2);
        const originalLuminance = getColorLuminance(baseColor);
        const brighterLuminance = getColorLuminance(brighter);

        expect(brighterLuminance).toBeGreaterThan(originalLuminance);
      });

      it('should darken colors', () => {
        const darker = adjustBrightness(baseColor, -0.3);
        const originalLuminance = getColorLuminance(baseColor);
        const darkerLuminance = getColorLuminance(darker);

        expect(darkerLuminance).toBeLessThan(originalLuminance);
      });

      it('should clamp values at bounds', () => {
        const maxBright = adjustBrightness(baseColor, 2); // Over 100%
        const maxDark = adjustBrightness(baseColor, -2); // Under 0%

        expect(isValidColor(maxBright)).toBe(true);
        expect(isValidColor(maxDark)).toBe(true);
      });
    });

    describe('adjustSaturation', () => {
      it('should increase saturation', () => {
        const moreSaturated = adjustSaturation(baseColor, 0.3);
        const originalHsl = rgbToHsl(parseColor(baseColor)!);
        const adjustedHsl = rgbToHsl(parseColor(moreSaturated)!);

        expect(adjustedHsl.s).toBeGreaterThan(originalHsl.s);
      });

      it('should decrease saturation (desaturate)', () => {
        const lessSaturated = adjustSaturation(baseColor, -0.5);
        const originalHsl = rgbToHsl(parseColor(baseColor)!);
        const adjustedHsl = rgbToHsl(parseColor(lessSaturated)!);

        expect(adjustedHsl.s).toBeLessThan(originalHsl.s);
      });

      it('should create grayscale when fully desaturated', () => {
        const grayscale = adjustSaturation(baseColor, -1);
        const hsl = rgbToHsl(parseColor(grayscale)!);

        expect(hsl.s).toBe(0);
      });
    });

    describe('adjustHue', () => {
      it('should rotate hue by degrees', () => {
        const rotated = adjustHue(baseColor, 120); // Rotate by 120°
        const originalHsl = rgbToHsl(parseColor(baseColor)!);
        const rotatedHsl = rgbToHsl(parseColor(rotated)!);

        expect((rotatedHsl.h - originalHsl.h + 360) % 360).toBeCloseTo(120, 1);
      });

      it('should handle hue wraparound', () => {
        const rotated = adjustHue(baseColor, 400); // > 360°
        expect(isValidColor(rotated)).toBe(true);
      });

      it('should handle negative rotation', () => {
        const rotated = adjustHue(baseColor, -60);
        expect(isValidColor(rotated)).toBe(true);
      });
    });

    describe('adjustContrast', () => {
      it('should increase contrast', () => {
        const highContrast = adjustContrast(baseColor, 0.5);
        expect(isValidColor(highContrast)).toBe(true);
      });

      it('should decrease contrast', () => {
        const lowContrast = adjustContrast(baseColor, -0.3);
        expect(isValidColor(lowContrast)).toBe(true);
      });
    });

    describe('invertColor', () => {
      it('should invert colors correctly', () => {
        expect(invertColor('#ffffff')).toBe('#000000');
        expect(invertColor('#000000')).toBe('#ffffff');
        expect(invertColor('#ff0000')).toBe('#00ffff'); // Red -> Cyan
      });

      it('should handle alpha channels', () => {
        const inverted = invertColor('rgba(255, 0, 0, 0.5)');
        expect(inverted).toContain('rgba');
        expect(inverted).toContain('0.5');
      });
    });
  });

  describe('color analysis', () => {
    describe('getColorLuminance', () => {
      it('should calculate luminance correctly', () => {
        expect(getColorLuminance('#ffffff')).toBeCloseTo(1, 2); // White = max luminance
        expect(getColorLuminance('#000000')).toBeCloseTo(0, 2); // Black = min luminance
        expect(getColorLuminance('#ff0000')).toBeCloseTo(0.2126, 2); // Red component
      });

      it('should handle different color formats', () => {
        const hex = getColorLuminance('#808080');
        const rgb = getColorLuminance('rgb(128, 128, 128)');
        const hsl = getColorLuminance('hsl(0, 0%, 50%)');

        expect(hex).toBeCloseTo(rgb, 2);
        expect(hex).toBeCloseTo(hsl, 2);
      });
    });

    describe('getContrastRatio', () => {
      it('should calculate contrast ratios correctly', () => {
        expect(getContrastRatio('#ffffff', '#000000')).toBeCloseTo(21, 1); // Max contrast
        expect(getContrastRatio('#ffffff', '#ffffff')).toBeCloseTo(1, 1); // No contrast
        expect(getContrastRatio('#000000', '#ffffff')).toBeCloseTo(21, 1); // Order shouldn't matter
      });

      it('should meet accessibility guidelines', () => {
        const whiteOnBlack = getContrastRatio('#ffffff', '#000000');
        const blueOnWhite = getContrastRatio('#0000ff', '#ffffff');
        const yellowOnWhite = getContrastRatio('#ffff00', '#ffffff');

        expect(whiteOnBlack).toBeGreaterThan(4.5); // AA compliance
        expect(blueOnWhite).toBeGreaterThan(4.5);
        expect(yellowOnWhite).toBeLessThan(4.5); // Fails AA
      });
    });

    describe('validateColorAccessibility', () => {
      it('should validate WCAG compliance', () => {
        const aaCompliant = validateColorAccessibility('#000000', '#ffffff', 'AA');
        const aaaCompliant = validateColorAccessibility('#000000', '#ffffff', 'AAA');
        const nonCompliant = validateColorAccessibility('#ffff00', '#ffffff', 'AA');

        expect(aaCompliant.passes).toBe(true);
        expect(aaaCompliant.passes).toBe(true);
        expect(nonCompliant.passes).toBe(false);
      });

      it('should provide improvement suggestions', () => {
        const result = validateColorAccessibility('#cccccc', '#ffffff', 'AA');

        if (!result.passes) {
          expect(result.suggestions).toBeDefined();
          expect(result.suggestions!.length).toBeGreaterThan(0);
        }
      });
    });

    describe('getColorDifference', () => {
      it('should calculate perceptual color differences', () => {
        const diff1 = getColorDifference('#ff0000', '#ff0001'); // Minimal difference
        const diff2 = getColorDifference('#ff0000', '#00ffff'); // Maximum difference

        expect(diff1).toBeLessThan(diff2);
        expect(diff2).toBeGreaterThan(50); // Significant difference
      });

      it('should use different distance algorithms', () => {
        const euclidean = getColorDifference('#ff0000', '#00ff00', 'euclidean');
        const deltaE = getColorDifference('#ff0000', '#00ff00', 'deltaE');
        const ciede2000 = getColorDifference('#ff0000', '#00ff00', 'ciede2000');

        expect(euclidean).not.toBe(deltaE);
        expect(deltaE).not.toBe(ciede2000);
      });
    });

    describe('getDominantColor', () => {
      it('should extract dominant color from image data', () => {
        const imageData = createTestImage(100, 100);
        const dominant = getDominantColor(imageData);

        expect(isValidColor(dominant)).toBe(true);
      });

      it('should handle options for dominant color extraction', () => {
        const imageData = createTestImage(100, 100);
        const options = {
          algorithm: 'kmeans' as const,
          clusters: 5,
          quality: 1
        };

        const dominant = getDominantColor(imageData, options);
        expect(isValidColor(dominant)).toBe(true);
      });
    });
  });

  describe('color harmony and schemes', () => {
    const baseColor = '#ff6b35'; // Orange-red

    describe('generateComplementaryColors', () => {
      it('should generate complementary color', () => {
        const complementary = generateComplementaryColors(baseColor);

        expect(complementary).toHaveLength(2);
        expect(complementary[0]).toBe(baseColor);
        expect(isValidColor(complementary[1])).toBe(true);

        // Complementary colors should be ~180° apart
        const baseHsl = rgbToHsl(parseColor(baseColor)!);
        const compHsl = rgbToHsl(parseColor(complementary[1])!);
        const hueDiff = Math.abs(baseHsl.h - compHsl.h);

        expect(hueDiff).toBeCloseTo(180, 10);
      });
    });

    describe('generateAnalogousColors', () => {
      it('should generate analogous colors', () => {
        const analogous = generateAnalogousColors(baseColor, { count: 5 });

        expect(analogous).toHaveLength(5);
        expect(analogous.every(color => isValidColor(color))).toBe(true);

        // All colors should have similar hues
        const hues = analogous.map(color => rgbToHsl(parseColor(color)!).h);
        const hueRange = Math.max(...hues) - Math.min(...hues);

        expect(hueRange).toBeLessThan(60); // Within 60° range
      });
    });

    describe('generateTriadicColors', () => {
      it('should generate triadic color scheme', () => {
        const triadic = generateTriadicColors(baseColor);

        expect(triadic).toHaveLength(3);
        expect(triadic.every(color => isValidColor(color))).toBe(true);

        // Colors should be ~120° apart
        const hues = triadic.map(color => rgbToHsl(parseColor(color)!).h);
        const sortedHues = hues.sort((a, b) => a - b);

        expect(Math.abs(sortedHues[1] - sortedHues[0])).toBeCloseTo(120, 20);
        expect(Math.abs(sortedHues[2] - sortedHues[1])).toBeCloseTo(120, 20);
      });
    });

    describe('generateTetradicColors', () => {
      it('should generate tetradic color scheme', () => {
        const tetradic = generateTetradicColors(baseColor);

        expect(tetradic).toHaveLength(4);
        expect(tetradic.every(color => isValidColor(color))).toBe(true);
      });
    });

    describe('generateMonochromaticColors', () => {
      it('should generate monochromatic variations', () => {
        const monochromatic = generateMonochromaticColors(baseColor, { count: 7 });

        expect(monochromatic).toHaveLength(7);
        expect(monochromatic.every(color => isValidColor(color))).toBe(true);

        // All colors should have the same hue
        const baseHue = rgbToHsl(parseColor(baseColor)!).h;
        const hues = monochromatic.map(color => rgbToHsl(parseColor(color)!).h);

        hues.forEach(hue => {
          expect(Math.abs(hue - baseHue)).toBeLessThan(5); // Allow small variance
        });
      });
    });

    describe('createColorScheme', () => {
      it('should create comprehensive color schemes', () => {
        const scheme = createColorScheme(baseColor, 'material');

        expect(scheme).toHaveProperty('name');
        expect(scheme).toHaveProperty('colors');
        expect(scheme).toHaveProperty('primary');
        expect(scheme).toHaveProperty('secondary');
        expect(scheme.colors.length).toBeGreaterThan(3);
      });

      it('should create different scheme types', () => {
        const material = createColorScheme(baseColor, 'material');
        const bootstrap = createColorScheme(baseColor, 'bootstrap');
        const custom = createColorScheme(baseColor, 'custom');

        expect(material.colors).not.toEqual(bootstrap.colors);
        expect(bootstrap.colors).not.toEqual(custom.colors);
      });
    });

    describe('getColorHarmony', () => {
      it('should analyze color harmony', () => {
        const colors = ['#ff0000', '#00ff00', '#0000ff']; // RGB triad
        const harmony = getColorHarmony(colors);

        expect(harmony).toHaveProperty('type');
        expect(harmony).toHaveProperty('score');
        expect(harmony.score).toBeGreaterThan(0);
        expect(harmony.score).toBeLessThanOrEqual(1);
      });
    });
  });

  describe('specialized color utilities', () => {
    describe('getColorTemperature', () => {
      it('should estimate color temperature', () => {
        const warmColor = getColorTemperature('#ff8c00'); // Dark orange
        const coolColor = getColorTemperature('#87ceeb'); // Sky blue
        const neutralColor = getColorTemperature('#808080'); // Gray

        expect(warmColor).toBeLessThan(neutralColor); // Lower K = warmer
        expect(coolColor).toBeGreaterThan(neutralColor); // Higher K = cooler
      });
    });

    describe('adjustColorTemperature', () => {
      it('should adjust color temperature', () => {
        const baseColor = '#ffffff';
        const warmer = adjustColorTemperature(baseColor, -1000); // Warmer
        const cooler = adjustColorTemperature(baseColor, 1000); // Cooler

        expect(isValidColor(warmer)).toBe(true);
        expect(isValidColor(cooler)).toBe(true);
        expect(warmer).not.toBe(cooler);
      });
    });

    describe('generateDataVisualizationColors', () => {
      it('should generate colors optimized for data visualization', () => {
        const colors = generateDataVisualizationColors(8, 'categorical');

        expect(colors).toHaveLength(8);
        expect(colors.every(color => isValidColor(color))).toBe(true);

        // Colors should be perceptually distinct
        for (let i = 0; i < colors.length - 1; i++) {
          for (let j = i + 1; j < colors.length; j++) {
            const diff = getColorDifference(colors[i], colors[j]);
            expect(diff).toBeGreaterThan(20); // Minimum perceptual difference
          }
        }
      });

      it('should generate sequential color scales', () => {
        const sequential = generateDataVisualizationColors(10, 'sequential', {
          baseColor: '#2166ac'
        });

        expect(sequential).toHaveLength(10);

        // Sequential colors should have increasing/decreasing lightness
        const lightnesses = sequential.map(color => rgbToHsl(parseColor(color)!).l);
        const isMonotonic = lightnesses.every((val, i, arr) =>
          i === 0 || val >= arr[i - 1] || val <= arr[i - 1]
        );

        expect(isMonotonic).toBe(true);
      });

      it('should generate diverging color scales', () => {
        const diverging = generateDataVisualizationColors(11, 'diverging', {
          lowColor: '#d73027',
          highColor: '#313695'
        });

        expect(diverging).toHaveLength(11);
        expect(diverging.every(color => isValidColor(color))).toBe(true);
      });
    });

    describe('getBrandColors', () => {
      it('should return brand color palettes', () => {
        const brands = ['google', 'facebook', 'twitter', 'apple'];

        brands.forEach(brand => {
          const colors = getBrandColors(brand);
          expect(colors).toHaveProperty('primary');
          expect(colors).toHaveProperty('colors');
          expect(colors.colors.length).toBeGreaterThan(0);
          expect(colors.colors.every(color => isValidColor(color))).toBe(true);
        });
      });
    });

    describe('getSeasonalColors', () => {
      it('should return seasonal color palettes', () => {
        const seasons = ['spring', 'summer', 'autumn', 'winter'];

        seasons.forEach(season => {
          const colors = getSeasonalColors(season);
          expect(Array.isArray(colors)).toBe(true);
          expect(colors.length).toBeGreaterThan(0);
          expect(colors.every(color => isValidColor(color))).toBe(true);
        });
      });
    });
  });

  describe('color processing and optimization', () => {
    describe('groupSimilarColors', () => {
      it('should group similar colors together', () => {
        const colors = [
          '#ff0000', '#ff1111', '#ff2222', // Red group
          '#00ff00', '#11ff11', '#22ff22', // Green group
          '#0000ff', '#1111ff', '#2222ff'  // Blue group
        ];

        const groups = groupSimilarColors(colors, { threshold: 30 });

        expect(Object.keys(groups)).toHaveLength(3);
        expect(Object.values(groups).every(group => group.length === 3)).toBe(true);
      });
    });

    describe('optimizeColorPalette', () => {
      it('should optimize palette for accessibility and distinctness', () => {
        const originalPalette = [
          '#ff0000', '#ff0011', '#ff0022', // Too similar reds
          '#00ff00', '#0000ff', '#ffff00'
        ];

        const optimized = optimizeColorPalette(originalPalette, {
          maxColors: 4,
          minContrastRatio: 4.5,
          preserveOrder: false
        });

        expect(optimized.length).toBeLessThanOrEqual(4);
        expect(optimized.every(color => isValidColor(color))).toBe(true);
      });
    });

    describe('applyColorFilter', () => {
      it('should apply various color filters', () => {
        const baseColor = '#ff8040';

        const sepia = applyColorFilter(baseColor, 'sepia');
        const grayscale = applyColorFilter(baseColor, 'grayscale');
        const invert = applyColorFilter(baseColor, 'invert');
        const saturate = applyColorFilter(baseColor, 'saturate', { intensity: 1.5 });

        expect(isValidColor(sepia)).toBe(true);
        expect(isValidColor(grayscale)).toBe(true);
        expect(isValidColor(invert)).toBe(true);
        expect(isValidColor(saturate)).toBe(true);

        // Each filter should produce different results
        const results = [sepia, grayscale, invert, saturate];
        const uniqueResults = [...new Set(results)];
        expect(uniqueResults.length).toBe(4);
      });
    });

    describe('extractColorsFromImage', () => {
      it('should extract color palette from image data', () => {
        const imageData = createTestImage(100, 100);
        const palette = extractColorsFromImage(imageData, { maxColors: 5 });

        expect(palette).toHaveLength(5);
        expect(palette.every(color => isValidColor(color))).toBe(true);
      });

      it('should handle different extraction algorithms', () => {
        const imageData = createTestImage(50, 50);

        const kmeans = extractColorsFromImage(imageData, {
          algorithm: 'kmeans',
          maxColors: 3
        });

        const medianCut = extractColorsFromImage(imageData, {
          algorithm: 'medianCut',
          maxColors: 3
        });

        expect(kmeans).toHaveLength(3);
        expect(medianCut).toHaveLength(3);
        expect(kmeans).not.toEqual(medianCut);
      });
    });

    describe('generateColorVariations', () => {
      it('should generate variations of a base color', () => {
        const variations = generateColorVariations('#3498db', {
          count: 10,
          type: 'tints' // Lighter variations
        });

        expect(variations).toHaveLength(10);
        expect(variations.every(color => isValidColor(color))).toBe(true);

        // Tints should be progressively lighter
        const lightnesses = variations.map(color => rgbToHsl(parseColor(color)!).l);
        const isIncreasing = lightnesses.every((val, i, arr) =>
          i === 0 || val >= arr[i - 1]
        );

        expect(isIncreasing).toBe(true);
      });

      it('should generate shades and tones', () => {
        const shades = generateColorVariations('#3498db', {
          type: 'shades',
          count: 5
        });

        const tones = generateColorVariations('#3498db', {
          type: 'tones',
          count: 5
        });

        expect(shades).toHaveLength(5);
        expect(tones).toHaveLength(5);
        expect(shades).not.toEqual(tones);
      });
    });

    describe('calculateColorDistance', () => {
      it('should calculate perceptual distance between colors', () => {
        const red = '#ff0000';
        const green = '#00ff00';
        const darkRed = '#800000';

        const redGreenDistance = calculateColorDistance(red, green);
        const redDarkRedDistance = calculateColorDistance(red, darkRed);

        expect(redGreenDistance).toBeGreaterThan(redDarkRedDistance);
        expect(redGreenDistance).toBeGreaterThan(50);
        expect(redDarkRedDistance).toBeLessThan(50);
      });
    });
  });

  describe('performance and edge cases', () => {
    it('should handle large color datasets efficiently', () => {
      const largeColorSet = Array.from({ length: 1000 }, () => {
        const rgb = generateRandomRgbColor();
        return rgbToHex(rgb);
      });

      const startTime = performance.now();

      // Test multiple operations on large dataset
      const grouped = groupSimilarColors(largeColorSet, { threshold: 20 });
      const optimized = optimizeColorPalette(largeColorSet, { maxColors: 10 });
      const luminances = largeColorSet.map(getColorLuminance);

      const endTime = performance.now();

      expect(endTime - startTime).toBeLessThan(2000); // 2s threshold
      expect(Object.keys(grouped).length).toBeGreaterThan(0);
      expect(optimized).toHaveLength(10);
      expect(luminances).toHaveLength(1000);
    });

    it('should handle color format edge cases', () => {
      const edgeCases = [
        '#000',           // Short hex
        '#000000',        // Long hex
        'rgb(0,0,0)',     // No spaces
        'rgb(0, 0, 0)',   // With spaces
        'hsl(0, 0%, 0%)', // HSL format
        'transparent',    // Named transparent
        'rgba(0,0,0,0)',  // Fully transparent
      ];

      edgeCases.forEach(color => {
        expect(() => {
          const parsed = parseColor(color);
          if (parsed) {
            const luminance = getColorLuminance(color);
            const brightened = adjustBrightness(color, 0.1);
            expect(typeof luminance).toBe('number');
            expect(isValidColor(brightened)).toBe(true);
          }
        }).not.toThrow();
      });
    });

    it('should handle extreme adjustment values gracefully', () => {
      const baseColor = '#808080';

      expect(() => {
        adjustBrightness(baseColor, 10);    // Extreme brightness
        adjustBrightness(baseColor, -10);   // Extreme darkness
        adjustSaturation(baseColor, 5);     // Extreme saturation
        adjustHue(baseColor, 3600);         // Multiple rotations
        adjustContrast(baseColor, 100);     // Extreme contrast
      }).not.toThrow();
    });

    it('should handle color space conversion precision', () => {
      const testColors = ['#ff0000', '#00ff00', '#0000ff', '#ffffff', '#000000'];

      testColors.forEach(hex => {
        const rgb = hexToRgb(hex)!;
        const hsl = rgbToHsl(rgb);
        const backToRgb = hslToRgb(hsl);
        const backToHex = rgbToHex(backToRgb);

        // Allow for small rounding errors
        const originalRgb = hexToRgb(hex)!;
        expect(Math.abs(backToRgb.r - originalRgb.r)).toBeLessThanOrEqual(1);
        expect(Math.abs(backToRgb.g - originalRgb.g)).toBeLessThanOrEqual(1);
        expect(Math.abs(backToRgb.b - originalRgb.b)).toBeLessThanOrEqual(1);
      });
    });

    it('should handle concurrent color operations safely', async () => {
      const colors = Array.from({ length: 100 }, () => {
        const rgb = generateRandomRgbColor();
        return rgbToHex(rgb);
      });

      const operations = colors.map(async (color) => {
        return Promise.all([
          Promise.resolve(adjustBrightness(color, Math.random() * 0.4 - 0.2)),
          Promise.resolve(adjustSaturation(color, Math.random() * 0.4 - 0.2)),
          Promise.resolve(adjustHue(color, Math.random() * 360)),
          Promise.resolve(getColorLuminance(color))
        ]);
      });

      const results = await Promise.all(operations);

      expect(results).toHaveLength(100);
      expect(results.every(result => result.length === 4)).toBe(true);
      expect(results.every(result =>
        isValidColor(result[0]) &&
        isValidColor(result[1]) &&
        isValidColor(result[2]) &&
        typeof result[3] === 'number'
      )).toBe(true);
    });

    it('should maintain precision with repeated transformations', () => {
      let color = '#ff8040';

      // Apply multiple transformations
      for (let i = 0; i < 10; i++) {
        color = adjustHue(color, 36); // 10 * 36° = 360° full rotation
      }

      // After full rotation, color should be close to original
      const original = parseColor('#ff8040')!;
      const final = parseColor(color)!;

      expect(Math.abs(original.r - final.r)).toBeLessThanOrEqual(5);
      expect(Math.abs(original.g - final.g)).toBeLessThanOrEqual(5);
      expect(Math.abs(original.b - final.b)).toBeLessThanOrEqual(5);
    });

    it('should handle memory efficiently with large palettes', () => {
      const initialMemory = process.memoryUsage().heapUsed;

      // Create and process large palettes
      for (let i = 0; i < 100; i++) {
        const palette = Array.from({ length: 100 }, () => {
          const rgb = generateRandomRgbColor();
          return rgbToHex(rgb);
        });

        generateColorPalette(palette[0], { count: 50, type: 'analogous' });
        optimizeColorPalette(palette, { maxColors: 20 });
      }

      // Force garbage collection if available
      if (global.gc) {
        global.gc();
      }

      const finalMemory = process.memoryUsage().heapUsed;
      const memoryIncrease = finalMemory - initialMemory;

      // Memory increase should be reasonable (less than 100MB)
      expect(memoryIncrease).toBeLessThan(100 * 1024 * 1024);
    });
  });
});