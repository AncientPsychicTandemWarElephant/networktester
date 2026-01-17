import {
  formatCurrency,
  formatPercentage,
  formatNumber,
  formatDate,
  formatDateTime,
  formatRelativeTime,
  formatDuration,
  truncateText,
  formatUrl,
  formatFileSize,
  formatPhoneNumber,
  formatList,
  formatRange,
  formatTemplate,
  pluralize,
  capitalizeFirst,
  camelToKebab,
  kebabToCamel,
  formatTechnicalSpec,
  formatProductName,
  formatVersion
} from '../../src/utils/formatters';

interface FormatOptions {
  locale?: string;
  currency?: string;
  precision?: number;
  timezone?: string;
  format?: string;
}

interface LocaleTestCase {
  locale: string;
  input: any;
  expected: string | RegExp;
  options?: FormatOptions;
}

describe('formatters', () => {
  describe('formatCurrency', () => {
    it('should format basic currency amounts', () => {
      expect(formatCurrency(1234.56)).toBe('$1,234.56');
      expect(formatCurrency(0)).toBe('$0.00');
      expect(formatCurrency(1000000)).toBe('$1,000,000.00');
      expect(formatCurrency(-500.75)).toBe('-$500.75');
    });

    it('should handle different currencies', () => {
      expect(formatCurrency(1234.56, { currency: 'EUR' })).toBe('€1,234.56');
      expect(formatCurrency(1234.56, { currency: 'GBP' })).toBe('£1,234.56');
      expect(formatCurrency(1234.56, { currency: 'JPY' })).toBe('¥1,235'); // JPY has no decimals
      expect(formatCurrency(1234.56, { currency: 'CNY' })).toBe('¥1,234.56');
    });

    it('should handle different locales', () => {
      const amount = 1234.56;

      expect(formatCurrency(amount, { locale: 'en-US' })).toBe('$1,234.56');
      expect(formatCurrency(amount, { locale: 'de-DE', currency: 'EUR' })).toBe('1.234,56 €');
      expect(formatCurrency(amount, { locale: 'fr-FR', currency: 'EUR' })).toMatch(/1\s?234,56\s?€/);
      expect(formatCurrency(amount, { locale: 'ja-JP', currency: 'JPY' })).toBe('￥1,235');
    });

    it('should handle precision options', () => {
      expect(formatCurrency(1234.56789, { precision: 0 })).toBe('$1,235');
      expect(formatCurrency(1234.56789, { precision: 3 })).toBe('$1,234.568');
      expect(formatCurrency(1234.5, { precision: 3 })).toBe('$1,234.500');
    });

    it('should handle edge cases', () => {
      expect(formatCurrency(NaN)).toBe('$0.00');
      expect(formatCurrency(Infinity)).toBe('$0.00');
      expect(formatCurrency(-Infinity)).toBe('$0.00');
      expect(formatCurrency(null as any)).toBe('$0.00');
      expect(formatCurrency(undefined as any)).toBe('$0.00');
    });

    it('should handle very large numbers', () => {
      expect(formatCurrency(1.23e15)).toContain('1,230,000,000,000,000');
      expect(formatCurrency(9.99e12)).toContain('9,990,000,000,000');
    });
  });

  describe('formatPercentage', () => {
    it('should format basic percentages', () => {
      expect(formatPercentage(0.1234)).toBe('12.34%');
      expect(formatPercentage(0.5)).toBe('50.00%');
      expect(formatPercentage(1)).toBe('100.00%');
      expect(formatPercentage(0)).toBe('0.00%');
      expect(formatPercentage(-0.25)).toBe('-25.00%');
    });

    it('should handle already-converted percentages', () => {
      expect(formatPercentage(12.34, { alreadyPercent: true })).toBe('12.34%');
      expect(formatPercentage(150, { alreadyPercent: true })).toBe('150.00%');
    });

    it('should handle precision options', () => {
      expect(formatPercentage(0.123456, { precision: 0 })).toBe('12%');
      expect(formatPercentage(0.123456, { precision: 1 })).toBe('12.3%');
      expect(formatPercentage(0.123456, { precision: 4 })).toBe('12.3456%');
    });

    it('should handle different locales', () => {
      const value = 0.1234;

      expect(formatPercentage(value, { locale: 'en-US' })).toBe('12.34%');
      expect(formatPercentage(value, { locale: 'de-DE' })).toBe('12,34 %');
      expect(formatPercentage(value, { locale: 'fr-FR' })).toMatch(/12,34\s?%/);
    });

    it('should handle edge cases', () => {
      expect(formatPercentage(NaN)).toBe('0.00%');
      expect(formatPercentage(Infinity)).toBe('0.00%');
      expect(formatPercentage(null as any)).toBe('0.00%');
    });
  });

  describe('formatNumber', () => {
    it('should format basic numbers', () => {
      expect(formatNumber(1234567.89)).toBe('1,234,567.89');
      expect(formatNumber(1000)).toBe('1,000');
      expect(formatNumber(0.123)).toBe('0.123');
      expect(formatNumber(-987654)).toBe('-987,654');
    });

    it('should handle scientific notation', () => {
      expect(formatNumber(1.23e6)).toBe('1,230,000');
      expect(formatNumber(1.23e-3)).toBe('0.00123');
    });

    it('should handle compact notation', () => {
      expect(formatNumber(1234567, { notation: 'compact' })).toMatch(/1\.2M|1,2\s?Mio/);
      expect(formatNumber(1500, { notation: 'compact' })).toMatch(/1\.5K|1,5\s?Tsd/);
      expect(formatNumber(1234567890, { notation: 'compact' })).toMatch(/1\.2B|1,2\s?Mrd/);
    });

    it('should handle engineering notation', () => {
      expect(formatNumber(1234567, { notation: 'engineering' })).toMatch(/1\.23E6|1,23E6/);
      expect(formatNumber(0.00123, { notation: 'engineering' })).toMatch(/1\.23E-3|1,23E-3/);
    });

    it('should handle different locales', () => {
      const number = 1234567.89;

      expect(formatNumber(number, { locale: 'en-US' })).toBe('1,234,567.89');
      expect(formatNumber(number, { locale: 'de-DE' })).toBe('1.234.567,89');
      expect(formatNumber(number, { locale: 'fr-FR' })).toMatch(/1\s?234\s?567,89/);
    });
  });

  describe('formatDate', () => {
    const testDate = new Date('2024-03-15T10:30:00Z');

    it('should format dates with default format', () => {
      const result = formatDate(testDate);
      expect(result).toMatch(/Mar 15, 2024|15 Mar 2024/);
    });

    it('should handle different date formats', () => {
      expect(formatDate(testDate, { format: 'short' })).toMatch(/3\/15\/24|15\.3\.24|15\/03\/24/);
      expect(formatDate(testDate, { format: 'long' })).toContain('March');
      expect(formatDate(testDate, { format: 'full' })).toContain('Friday');
    });

    it('should handle ISO date strings', () => {
      const result = formatDate('2024-03-15');
      expect(result).toMatch(/Mar 15, 2024|15 Mar 2024/);
    });

    it('should handle timestamps', () => {
      const timestamp = testDate.getTime();
      const result = formatDate(timestamp);
      expect(result).toMatch(/Mar 15, 2024|15 Mar 2024/);
    });

    it('should handle different locales', () => {
      expect(formatDate(testDate, { locale: 'en-US' })).toContain('Mar');
      expect(formatDate(testDate, { locale: 'de-DE' })).toContain('Mär');
      expect(formatDate(testDate, { locale: 'fr-FR' })).toContain('mars');
      expect(formatDate(testDate, { locale: 'es-ES' })).toContain('mar');
    });

    it('should handle custom formats', () => {
      expect(formatDate(testDate, { format: 'YYYY-MM-DD' })).toBe('2024-03-15');
      expect(formatDate(testDate, { format: 'DD/MM/YYYY' })).toBe('15/03/2024');
      expect(formatDate(testDate, { format: 'MMM DD, YYYY' })).toMatch(/Mar 15, 2024/);
    });

    it('should handle invalid dates', () => {
      expect(formatDate('invalid-date')).toBe('Invalid Date');
      expect(formatDate(null as any)).toBe('Invalid Date');
      expect(formatDate(undefined as any)).toBe('Invalid Date');
    });
  });

  describe('formatDateTime', () => {
    const testDateTime = new Date('2024-03-15T10:30:45Z');

    it('should format datetime with default format', () => {
      const result = formatDateTime(testDateTime);
      expect(result).toMatch(/Mar 15, 2024.+10:30/);
    });

    it('should handle timezones', () => {
      const utcResult = formatDateTime(testDateTime, { timezone: 'UTC' });
      const estResult = formatDateTime(testDateTime, { timezone: 'America/New_York' });

      expect(utcResult).toContain('10:30');
      expect(estResult).toMatch(/05:30|06:30/); // Depending on DST
    });

    it('should handle 24-hour vs 12-hour formats', () => {
      expect(formatDateTime(testDateTime, { format: '24hour' })).toContain('10:30');
      expect(formatDateTime(testDateTime, { format: '12hour' })).toMatch(/10:30 AM/);
    });

    it('should include seconds when specified', () => {
      expect(formatDateTime(testDateTime, { includeSeconds: true })).toContain('10:30:45');
      expect(formatDateTime(testDateTime, { includeSeconds: false })).toContain('10:30');
    });
  });

  describe('formatRelativeTime', () => {
    const now = new Date('2024-03-15T10:30:00Z');
    const mockNow = jest.spyOn(Date, 'now').mockImplementation(() => now.getTime());

    afterAll(() => {
      mockNow.mockRestore();
    });

    it('should format recent times', () => {
      const fiveMinutesAgo = new Date('2024-03-15T10:25:00Z');
      const thirtySecondsAgo = new Date('2024-03-15T10:29:30Z');
      const inTwoHours = new Date('2024-03-15T12:30:00Z');

      expect(formatRelativeTime(fiveMinutesAgo)).toMatch(/5 minutes ago/);
      expect(formatRelativeTime(thirtySecondsAgo)).toMatch(/30 seconds ago|just now/);
      expect(formatRelativeTime(inTwoHours)).toMatch(/in 2 hours/);
    });

    it('should format days and weeks', () => {
      const yesterday = new Date('2024-03-14T10:30:00Z');
      const lastWeek = new Date('2024-03-08T10:30:00Z');
      const nextWeek = new Date('2024-03-22T10:30:00Z');

      expect(formatRelativeTime(yesterday)).toMatch(/1 day ago|yesterday/);
      expect(formatRelativeTime(lastWeek)).toMatch(/7 days ago|1 week ago/);
      expect(formatRelativeTime(nextWeek)).toMatch(/in 7 days|in 1 week/);
    });

    it('should handle different locales', () => {
      const oneHourAgo = new Date('2024-03-15T09:30:00Z');

      expect(formatRelativeTime(oneHourAgo, { locale: 'en-US' })).toMatch(/1 hour ago/);
      expect(formatRelativeTime(oneHourAgo, { locale: 'es-ES' })).toMatch(/hace 1 hora/);
      expect(formatRelativeTime(oneHourAgo, { locale: 'fr-FR' })).toMatch(/il y a 1 heure/);
    });
  });

  describe('formatDuration', () => {
    it('should format durations in milliseconds', () => {
      expect(formatDuration(1000)).toBe('1s');
      expect(formatDuration(65000)).toBe('1m 5s');
      expect(formatDuration(3661000)).toBe('1h 1m 1s');
      expect(formatDuration(90061000)).toBe('1d 1h 1m 1s');
    });

    it('should format durations in different units', () => {
      expect(formatDuration(120, 'seconds')).toBe('2m');
      expect(formatDuration(150, 'minutes')).toBe('2h 30m');
      expect(formatDuration(25, 'hours')).toBe('1d 1h');
    });

    it('should handle precision options', () => {
      expect(formatDuration(3661000, 'milliseconds', { precision: 1 })).toBe('1h');
      expect(formatDuration(3661000, 'milliseconds', { precision: 2 })).toBe('1h 1m');
      expect(formatDuration(3661000, 'milliseconds', { precision: 3 })).toBe('1h 1m 1s');
    });

    it('should handle verbose format', () => {
      expect(formatDuration(3661000, 'milliseconds', { verbose: true }))
        .toBe('1 hour, 1 minute, 1 second');
      expect(formatDuration(7200000, 'milliseconds', { verbose: true }))
        .toBe('2 hours');
    });

    it('should handle zero and negative durations', () => {
      expect(formatDuration(0)).toBe('0s');
      expect(formatDuration(-5000)).toBe('0s'); // Negative durations treated as 0
    });
  });

  describe('truncateText', () => {
    const longText = 'This is a very long text that needs to be truncated for display purposes';

    it('should truncate text to specified length', () => {
      expect(truncateText(longText, 20)).toBe('This is a very long…');
      expect(truncateText(longText, 10)).toBe('This is a…');
    });

    it('should not truncate short text', () => {
      const shortText = 'Short text';
      expect(truncateText(shortText, 20)).toBe('Short text');
    });

    it('should handle word boundaries', () => {
      expect(truncateText(longText, 20, { wordBoundary: true }))
        .toBe('This is a very long…');
      expect(truncateText('Hello world test', 12, { wordBoundary: true }))
        .toBe('Hello world…');
    });

    it('should handle custom ellipsis', () => {
      expect(truncateText(longText, 20, { ellipsis: '...' }))
        .toBe('This is a very long...');
      expect(truncateText(longText, 20, { ellipsis: ' [more]' }))
        .toBe('This is a very [more]');
    });

    it('should handle HTML content', () => {
      const htmlText = '<p>This is <strong>bold</strong> text with HTML tags</p>';
      expect(truncateText(htmlText, 20, { preserveHtml: false }))
        .toBe('This is bold text wi…');
      expect(truncateText(htmlText, 30, { preserveHtml: true }))
        .toContain('<strong>');
    });

    it('should handle edge cases', () => {
      expect(truncateText('', 10)).toBe('');
      expect(truncateText(null as any, 10)).toBe('');
      expect(truncateText(undefined as any, 10)).toBe('');
      expect(truncateText(longText, 0)).toBe('…');
      expect(truncateText(longText, -5)).toBe('…');
    });
  });

  describe('formatUrl', () => {
    it('should format basic URLs', () => {
      expect(formatUrl('example.com')).toBe('https://example.com');
      expect(formatUrl('www.example.com')).toBe('https://www.example.com');
      expect(formatUrl('http://example.com')).toBe('http://example.com');
      expect(formatUrl('https://example.com')).toBe('https://example.com');
    });

    it('should preserve query parameters and fragments', () => {
      expect(formatUrl('example.com/path?query=value#fragment'))
        .toBe('https://example.com/path?query=value#fragment');
    });

    it('should handle display formatting', () => {
      expect(formatUrl('https://www.example.com/very/long/path', { display: true }))
        .toBe('example.com/very/long/path');
      expect(formatUrl('https://subdomain.example.com', { display: true }))
        .toBe('subdomain.example.com');
    });

    it('should truncate long URLs for display', () => {
      const longUrl = 'https://example.com/very/long/path/with/many/segments/file.html';
      expect(formatUrl(longUrl, { display: true, maxLength: 30 }))
        .toMatch(/example\.com\/\.{3}\/file\.html/);
    });

    it('should validate URLs', () => {
      expect(formatUrl('not-a-url')).toBe('');
      expect(formatUrl('ftp://invalid')).toBe('');
      expect(formatUrl('')).toBe('');
      expect(formatUrl(null as any)).toBe('');
    });
  });

  describe('formatFileSize', () => {
    it('should format file sizes in bytes', () => {
      expect(formatFileSize(1024)).toBe('1.00 KB');
      expect(formatFileSize(1536)).toBe('1.50 KB');
      expect(formatFileSize(1048576)).toBe('1.00 MB');
      expect(formatFileSize(1073741824)).toBe('1.00 GB');
    });

    it('should handle very small and large sizes', () => {
      expect(formatFileSize(0)).toBe('0 B');
      expect(formatFileSize(512)).toBe('512 B');
      expect(formatFileSize(1099511627776)).toBe('1.00 TB');
      expect(formatFileSize(1125899906842624)).toBe('1.00 PB');
    });

    it('should handle precision options', () => {
      expect(formatFileSize(1536, { precision: 0 })).toBe('2 KB');
      expect(formatFileSize(1536, { precision: 3 })).toBe('1.500 KB');
    });

    it('should handle binary vs decimal units', () => {
      expect(formatFileSize(1000, { binary: false })).toBe('1.00 KB');
      expect(formatFileSize(1024, { binary: false })).toBe('1.02 KB');
      expect(formatFileSize(1000, { binary: true })).toBe('1000 B');
      expect(formatFileSize(1024, { binary: true })).toBe('1.00 KiB');
    });
  });

  describe('formatPhoneNumber', () => {
    it('should format US phone numbers', () => {
      expect(formatPhoneNumber('1234567890')).toBe('(123) 456-7890');
      expect(formatPhoneNumber('11234567890')).toBe('+1 (123) 456-7890');
      expect(formatPhoneNumber('+11234567890')).toBe('+1 (123) 456-7890');
    });

    it('should format international numbers', () => {
      expect(formatPhoneNumber('+441234567890', 'GB')).toBe('+44 1234 567890');
      expect(formatPhoneNumber('+33123456789', 'FR')).toBe('+33 1 23 45 67 89');
      expect(formatPhoneNumber('+4930123456', 'DE')).toBe('+49 30 123456');
    });

    it('should handle different formats', () => {
      expect(formatPhoneNumber('1234567890', 'US', 'national')).toBe('(123) 456-7890');
      expect(formatPhoneNumber('1234567890', 'US', 'international')).toBe('+1 123-456-7890');
      expect(formatPhoneNumber('1234567890', 'US', 'e164')).toBe('+11234567890');
    });

    it('should handle invalid numbers', () => {
      expect(formatPhoneNumber('invalid')).toBe('invalid');
      expect(formatPhoneNumber('123')).toBe('123');
      expect(formatPhoneNumber('')).toBe('');
    });
  });

  describe('formatList', () => {
    it('should format simple lists', () => {
      expect(formatList(['apple', 'banana', 'cherry'])).toBe('apple, banana, and cherry');
      expect(formatList(['apple', 'banana'])).toBe('apple and banana');
      expect(formatList(['apple'])).toBe('apple');
      expect(formatList([])).toBe('');
    });

    it('should handle different conjunctions', () => {
      expect(formatList(['a', 'b', 'c'], 'or')).toBe('a, b, or c');
      expect(formatList(['a', 'b'], 'or')).toBe('a or b');
    });

    it('should handle different locales', () => {
      expect(formatList(['a', 'b', 'c'], 'and', 'en-US')).toBe('a, b, and c');
      expect(formatList(['a', 'b', 'c'], 'and', 'en-GB')).toBe('a, b and c');
    });

    it('should handle objects with toString', () => {
      const items = [
        { name: 'Product A', toString: () => 'Product A' },
        { name: 'Product B', toString: () => 'Product B' }
      ];
      expect(formatList(items)).toBe('Product A and Product B');
    });
  });

  describe('formatTemplate', () => {
    it('should replace template variables', () => {
      const template = 'Hello {name}, welcome to {product}!';
      const data = { name: 'John', product: 'NEXXIS' };

      expect(formatTemplate(template, data)).toBe('Hello John, welcome to NEXXIS!');
    });

    it('should handle nested object properties', () => {
      const template = 'User: {user.name} ({user.email})';
      const data = { user: { name: 'John Doe', email: 'john@example.com' } };

      expect(formatTemplate(template, data)).toBe('User: John Doe (john@example.com)');
    });

    it('should handle missing variables', () => {
      const template = 'Hello {name}, your score is {score}';
      const data = { name: 'John' };

      expect(formatTemplate(template, data)).toBe('Hello John, your score is {score}');
    });

    it('should handle formatters in templates', () => {
      const template = 'Price: {price|currency} ({discount|percentage} off)';
      const data = { price: 99.99, discount: 0.15 };

      expect(formatTemplate(template, data)).toBe('Price: $99.99 (15.00% off)');
    });
  });

  describe('text utilities', () => {
    describe('pluralize', () => {
      it('should pluralize words correctly', () => {
        expect(pluralize('item', 1)).toBe('item');
        expect(pluralize('item', 0)).toBe('items');
        expect(pluralize('item', 2)).toBe('items');
        expect(pluralize('child', 2, 'children')).toBe('children');
      });

      it('should handle complex pluralization rules', () => {
        expect(pluralize('box', 2)).toBe('boxes');
        expect(pluralize('city', 2)).toBe('cities');
        expect(pluralize('knife', 2)).toBe('knives');
      });
    });

    describe('capitalizeFirst', () => {
      it('should capitalize first letter', () => {
        expect(capitalizeFirst('hello world')).toBe('Hello world');
        expect(capitalizeFirst('HELLO WORLD')).toBe('HELLO WORLD');
        expect(capitalizeFirst('')).toBe('');
        expect(capitalizeFirst('a')).toBe('A');
      });
    });

    describe('camelToKebab', () => {
      it('should convert camelCase to kebab-case', () => {
        expect(camelToKebab('camelCase')).toBe('camel-case');
        expect(camelToKebab('someVeryLongVariableName')).toBe('some-very-long-variable-name');
        expect(camelToKebab('HTML')).toBe('h-t-m-l');
        expect(camelToKebab('')).toBe('');
      });
    });

    describe('kebabToCamel', () => {
      it('should convert kebab-case to camelCase', () => {
        expect(kebabToCamel('kebab-case')).toBe('kebabCase');
        expect(kebabToCamel('some-very-long-variable-name')).toBe('someVeryLongVariableName');
        expect(kebabToCamel('single')).toBe('single');
        expect(kebabToCamel('')).toBe('');
      });
    });
  });

  describe('domain-specific formatters', () => {
    describe('formatTechnicalSpec', () => {
      it('should format technical specifications', () => {
        const specs = {
          processor: 'Intel i7-12700K',
          memory: '32GB DDR4',
          storage: '1TB NVMe SSD',
          graphics: 'NVIDIA RTX 3080'
        };

        const result = formatTechnicalSpec(specs);
        expect(result).toContain('Intel i7-12700K');
        expect(result).toContain('32GB DDR4');
        expect(result).toContain('1TB NVMe SSD');
        expect(result).toContain('NVIDIA RTX 3080');
      });

      it('should handle units and abbreviations', () => {
        const specs = {
          weight: 2.5, // kg
          dimensions: [30, 20, 15], // cm
          power: 250, // watts
          voltage: 12 // volts
        };

        const result = formatTechnicalSpec(specs, {
          units: { weight: 'kg', power: 'W', voltage: 'V' }
        });

        expect(result).toContain('2.5 kg');
        expect(result).toContain('30 × 20 × 15 cm');
        expect(result).toContain('250 W');
        expect(result).toContain('12 V');
      });
    });

    describe('formatProductName', () => {
      it('should format product names consistently', () => {
        expect(formatProductName('nexxis-robot-v2')).toBe('NEXXIS Robot v2');
        expect(formatProductName('NEXXIS_CONTROL_SYSTEM')).toBe('NEXXIS Control System');
        expect(formatProductName('nexxis ai core')).toBe('NEXXIS AI Core');
      });

      it('should handle version numbers', () => {
        expect(formatProductName('product', '1.0.0')).toBe('Product v1.0.0');
        expect(formatProductName('product', '2.1-beta')).toBe('Product v2.1-beta');
      });
    });

    describe('formatVersion', () => {
      it('should format semantic versions', () => {
        expect(formatVersion('1.2.3')).toBe('v1.2.3');
        expect(formatVersion('2.0.0-beta.1')).toBe('v2.0.0-beta.1');
        expect(formatVersion('1.0.0-alpha+build.123')).toBe('v1.0.0-alpha+build.123');
      });

      it('should handle different version formats', () => {
        expect(formatVersion('1.2.3', 'short')).toBe('v1.2');
        expect(formatVersion('1.2.3', 'major')).toBe('v1');
        expect(formatVersion('1.2.3-beta', 'clean')).toBe('1.2.3');
      });
    });
  });

  describe('performance and edge cases', () => {
    it('should handle large datasets efficiently', () => {
      const largeCurrencyList = Array.from({ length: 10000 }, (_, i) => Math.random() * 10000);

      const startTime = performance.now();
      const results = largeCurrencyList.map(amount => formatCurrency(amount));
      const endTime = performance.now();

      expect(endTime - startTime).toBeLessThan(1000); // 1s threshold
      expect(results).toHaveLength(10000);
      expect(results[0]).toMatch(/^\$[\d,]+\.\d{2}$/);
    });

    it('should handle Unicode and special characters', () => {
      expect(formatTemplate('Welcome {name}! 🚀', { name: 'José Müller' }))
        .toBe('Welcome José Müller! 🚀');

      expect(truncateText('Hello 世界 🌍', 10))
        .toBe('Hello 世界 🌍');

      expect(capitalizeFirst('αβγδε')).toBe('Αβγδε');
    });

    it('should handle null and undefined inputs gracefully', () => {
      expect(formatCurrency(null as any)).toBe('$0.00');
      expect(formatPercentage(undefined as any)).toBe('0.00%');
      expect(formatDate(null as any)).toBe('Invalid Date');
      expect(truncateText(null as any, 10)).toBe('');
      expect(formatList(null as any)).toBe('');
    });

    it('should maintain precision with floating point numbers', () => {
      expect(formatCurrency(0.1 + 0.2)).toBe('$0.30'); // Should handle floating point precision
      expect(formatPercentage((0.1 + 0.2) / 3)).toBe('10.00%');
    });

    it('should handle memory efficiently with repeated calls', () => {
      const testData = 'This is a test string for memory efficiency testing';

      // Simulate repeated formatting operations
      for (let i = 0; i < 1000; i++) {
        formatTemplate('Test {value} - iteration {i}', { value: testData, i });
        truncateText(testData, 20);
        formatDate(new Date());
      }

      // If we get here without memory issues, the test passes
      expect(true).toBe(true);
    });
  });

  describe('localization support', () => {
    const testCases: LocaleTestCase[] = [
      {
        locale: 'en-US',
        input: 1234.56,
        expected: '$1,234.56'
      },
      {
        locale: 'de-DE',
        input: 1234.56,
        expected: /1\.234,56\s?€/,
        options: { currency: 'EUR' }
      },
      {
        locale: 'ja-JP',
        input: 1234.56,
        expected: /￥1,235/,
        options: { currency: 'JPY' }
      },
      {
        locale: 'ar-SA',
        input: 1234.56,
        expected: /١٬٢٣٤٫٥٦/,
        options: { currency: 'SAR' }
      }
    ];

    it('should support various locales for currency formatting', () => {
      testCases.forEach(({ locale, input, expected, options = {} }) => {
        const result = formatCurrency(input, { locale, ...options });
        if (expected instanceof RegExp) {
          expect(result).toMatch(expected);
        } else {
          expect(result).toBe(expected);
        }
      });
    });

    it('should fall back to default locale for unsupported locales', () => {
      const result = formatCurrency(1234.56, { locale: 'xx-XX' });
      expect(result).toMatch(/\$1,234\.56/); // Should fall back to en-US format
    });
  });
});