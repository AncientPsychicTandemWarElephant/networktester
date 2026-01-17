import {
  parseDate,
  formatDate,
  formatDateTime,
  formatRelativeTime,
  formatDuration,
  addDays,
  addWeeks,
  addMonths,
  addYears,
  subtractDays,
  subtractWeeks,
  subtractMonths,
  subtractYears,
  differenceInDays,
  differenceInWeeks,
  differenceInMonths,
  differenceInYears,
  differenceInHours,
  differenceInMinutes,
  differenceInSeconds,
  isLeapYear,
  getDaysInMonth,
  getWeekNumber,
  getQuarter,
  isWeekend,
  isBusinessDay,
  getBusinessDays,
  getNextBusinessDay,
  getPreviousBusinessDay,
  createDateRange,
  intersectDateRanges,
  isDateInRange,
  getTimezone,
  convertTimezone,
  formatWithTimezone,
  parseDuration,
  formatDateRange,
  getRelativeTimeConfig,
  createRecurringDates,
  validateDateFormat,
  normalizeDateInput,
  getDateBoundaries,
  calculateAge,
  getTimeUntilDate,
  formatTimeUntil,
  isValidDateRange,
  sortDates,
  groupDatesByPeriod
} from '../../src/utils/dateUtils';

interface DateRange {
  start: Date;
  end: Date;
}

interface RecurrenceRule {
  frequency: 'daily' | 'weekly' | 'monthly' | 'yearly';
  interval?: number;
  endDate?: Date;
  count?: number;
  byWeekday?: number[];
  byMonthday?: number[];
}

// Test data generators
const generateDateSequence = (start: Date, count: number, intervalDays: number): Date[] => {
  return Array.from({ length: count }, (_, i) => {
    const date = new Date(start);
    date.setDate(date.getDate() + (i * intervalDays));
    return date;
  });
};

const generateRandomDates = (count: number, range: DateRange): Date[] => {
  const startTime = range.start.getTime();
  const endTime = range.end.getTime();

  return Array.from({ length: count }, () => {
    const randomTime = Math.random() * (endTime - startTime) + startTime;
    return new Date(randomTime);
  });
};

describe('dateUtils', () => {
  const fixedDate = new Date('2024-03-15T10:30:00.000Z');
  const mockNow = jest.spyOn(Date, 'now').mockImplementation(() => fixedDate.getTime());

  afterAll(() => {
    mockNow.mockRestore();
  });

  describe('parsing and formatting', () => {
    describe('parseDate', () => {
      it('should parse various date formats', () => {
        expect(parseDate('2024-03-15')).toEqual(new Date('2024-03-15'));
        expect(parseDate('03/15/2024')).toEqual(new Date('2024-03-15'));
        expect(parseDate('15/03/2024', 'dd/mm/yyyy')).toEqual(new Date('2024-03-15'));
        expect(parseDate('March 15, 2024')).toEqual(new Date('2024-03-15'));
        expect(parseDate('15 Mar 2024')).toEqual(new Date('2024-03-15'));
      });

      it('should parse ISO strings', () => {
        const isoString = '2024-03-15T10:30:00.000Z';
        expect(parseDate(isoString)).toEqual(new Date(isoString));
      });

      it('should handle timestamps', () => {
        const timestamp = 1710499800000; // 2024-03-15T10:30:00.000Z
        expect(parseDate(timestamp)).toEqual(new Date(timestamp));
      });

      it('should handle relative date strings', () => {
        expect(parseDate('today')).toEqual(new Date('2024-03-15'));
        expect(parseDate('tomorrow')).toEqual(new Date('2024-03-16'));
        expect(parseDate('yesterday')).toEqual(new Date('2024-03-14'));
      });

      it('should handle invalid dates', () => {
        expect(parseDate('invalid-date')).toBeNull();
        expect(parseDate('')).toBeNull();
        expect(parseDate(null as any)).toBeNull();
        expect(parseDate(undefined as any)).toBeNull();
      });

      it('should handle different locales', () => {
        expect(parseDate('15/03/2024', 'dd/mm/yyyy', 'en-GB')).toEqual(new Date('2024-03-15'));
        expect(parseDate('15.03.2024', 'dd.mm.yyyy', 'de-DE')).toEqual(new Date('2024-03-15'));
      });
    });

    describe('formatDate', () => {
      it('should format dates with various patterns', () => {
        const date = new Date('2024-03-15T10:30:45.123Z');

        expect(formatDate(date, 'yyyy-MM-dd')).toBe('2024-03-15');
        expect(formatDate(date, 'dd/MM/yyyy')).toBe('15/03/2024');
        expect(formatDate(date, 'MMM dd, yyyy')).toBe('Mar 15, 2024');
        expect(formatDate(date, 'EEEE, MMMM do, yyyy')).toBe('Friday, March 15th, 2024');
      });

      it('should handle different locales', () => {
        const date = new Date('2024-03-15');

        expect(formatDate(date, 'MMM dd, yyyy', 'en-US')).toBe('Mar 15, 2024');
        expect(formatDate(date, 'dd MMM yyyy', 'de-DE')).toBe('15 Mär 2024');
        expect(formatDate(date, 'dd MMM yyyy', 'fr-FR')).toBe('15 mars 2024');
        expect(formatDate(date, 'dd MMM yyyy', 'es-ES')).toBe('15 mar 2024');
      });

      it('should format time components', () => {
        const date = new Date('2024-03-15T14:30:45.123Z');

        expect(formatDate(date, 'HH:mm:ss')).toBe('14:30:45');
        expect(formatDate(date, 'h:mm a')).toBe('2:30 PM');
        expect(formatDate(date, 'HH:mm:ss.SSS')).toBe('14:30:45.123');
      });

      it('should handle edge cases', () => {
        expect(formatDate(null as any, 'yyyy-MM-dd')).toBe('Invalid Date');
        expect(formatDate(new Date('invalid'), 'yyyy-MM-dd')).toBe('Invalid Date');
      });
    });

    describe('formatDateTime', () => {
      it('should format date and time together', () => {
        const date = new Date('2024-03-15T14:30:00Z');

        expect(formatDateTime(date)).toMatch(/Mar 15, 2024.*2:30 PM/);
        expect(formatDateTime(date, { format: '24hour' })).toMatch(/Mar 15, 2024.*14:30/);
        expect(formatDateTime(date, { includeSeconds: true })).toContain('14:30:00');
      });

      it('should handle timezones', () => {
        const date = new Date('2024-03-15T14:30:00Z');

        const utc = formatDateTime(date, { timezone: 'UTC' });
        const est = formatDateTime(date, { timezone: 'America/New_York' });
        const pst = formatDateTime(date, { timezone: 'America/Los_Angeles' });

        expect(utc).toContain('14:30');
        expect(est).toMatch(/09:30|10:30/); // Depending on DST
        expect(pst).toMatch(/06:30|07:30/); // Depending on DST
      });
    });

    describe('formatRelativeTime', () => {
      it('should format recent relative times', () => {
        const now = new Date('2024-03-15T10:30:00Z');

        expect(formatRelativeTime(new Date('2024-03-15T10:29:30Z'), now)).toMatch(/30 seconds ago|just now/);
        expect(formatRelativeTime(new Date('2024-03-15T10:25:00Z'), now)).toBe('5 minutes ago');
        expect(formatRelativeTime(new Date('2024-03-15T09:30:00Z'), now)).toBe('1 hour ago');
        expect(formatRelativeTime(new Date('2024-03-14T10:30:00Z'), now)).toBe('1 day ago');
      });

      it('should format future relative times', () => {
        const now = new Date('2024-03-15T10:30:00Z');

        expect(formatRelativeTime(new Date('2024-03-15T10:35:00Z'), now)).toBe('in 5 minutes');
        expect(formatRelativeTime(new Date('2024-03-15T11:30:00Z'), now)).toBe('in 1 hour');
        expect(formatRelativeTime(new Date('2024-03-16T10:30:00Z'), now)).toBe('in 1 day');
      });

      it('should handle different locales', () => {
        const now = new Date('2024-03-15T10:30:00Z');
        const oneHourAgo = new Date('2024-03-15T09:30:00Z');

        expect(formatRelativeTime(oneHourAgo, now, 'en-US')).toBe('1 hour ago');
        expect(formatRelativeTime(oneHourAgo, now, 'es-ES')).toBe('hace 1 hora');
        expect(formatRelativeTime(oneHourAgo, now, 'fr-FR')).toBe('il y a 1 heure');
      });

      it('should handle very old dates', () => {
        const now = new Date('2024-03-15T10:30:00Z');
        const veryOld = new Date('2020-03-15T10:30:00Z');

        expect(formatRelativeTime(veryOld, now)).toBe('4 years ago');
      });
    });

    describe('formatDuration', () => {
      it('should format durations in different units', () => {
        expect(formatDuration(0)).toBe('0 seconds');
        expect(formatDuration(30)).toBe('30 seconds');
        expect(formatDuration(90)).toBe('1 minute, 30 seconds');
        expect(formatDuration(3661)).toBe('1 hour, 1 minute, 1 second');
        expect(formatDuration(90061)).toBe('1 day, 1 hour, 1 minute, 1 second');
      });

      it('should handle different precision levels', () => {
        const duration = 3661; // 1h 1m 1s

        expect(formatDuration(duration, { precision: 1 })).toBe('1 hour');
        expect(formatDuration(duration, { precision: 2 })).toBe('1 hour, 1 minute');
        expect(formatDuration(duration, { precision: 3 })).toBe('1 hour, 1 minute, 1 second');
      });

      it('should handle short format', () => {
        expect(formatDuration(3661, { short: true })).toBe('1h 1m 1s');
        expect(formatDuration(90, { short: true })).toBe('1m 30s');
      });

      it('should handle negative durations', () => {
        expect(formatDuration(-3600)).toBe('0 seconds');
      });
    });
  });

  describe('date arithmetic', () => {
    const baseDate = new Date('2024-03-15T10:30:00Z');

    describe('addition operations', () => {
      it('should add days correctly', () => {
        expect(addDays(baseDate, 1)).toEqual(new Date('2024-03-16T10:30:00Z'));
        expect(addDays(baseDate, 7)).toEqual(new Date('2024-03-22T10:30:00Z'));
        expect(addDays(baseDate, -1)).toEqual(new Date('2024-03-14T10:30:00Z'));
      });

      it('should add weeks correctly', () => {
        expect(addWeeks(baseDate, 1)).toEqual(new Date('2024-03-22T10:30:00Z'));
        expect(addWeeks(baseDate, 2)).toEqual(new Date('2024-03-29T10:30:00Z'));
      });

      it('should add months correctly', () => {
        expect(addMonths(baseDate, 1)).toEqual(new Date('2024-04-15T10:30:00Z'));
        expect(addMonths(baseDate, -1)).toEqual(new Date('2024-02-15T10:30:00Z'));
      });

      it('should handle month-end edge cases', () => {
        const endOfMonth = new Date('2024-01-31T10:30:00Z');
        expect(addMonths(endOfMonth, 1)).toEqual(new Date('2024-02-29T10:30:00Z')); // Leap year

        const febEnd = new Date('2023-02-28T10:30:00Z');
        expect(addMonths(febEnd, 12)).toEqual(new Date('2024-02-28T10:30:00Z'));
      });

      it('should add years correctly', () => {
        expect(addYears(baseDate, 1)).toEqual(new Date('2025-03-15T10:30:00Z'));
        expect(addYears(baseDate, -1)).toEqual(new Date('2023-03-15T10:30:00Z'));
      });

      it('should handle leap year transitions', () => {
        const leapDay = new Date('2024-02-29T10:30:00Z');
        expect(addYears(leapDay, 1)).toEqual(new Date('2025-02-28T10:30:00Z'));
      });
    });

    describe('subtraction operations', () => {
      it('should subtract days correctly', () => {
        expect(subtractDays(baseDate, 1)).toEqual(new Date('2024-03-14T10:30:00Z'));
        expect(subtractDays(baseDate, 15)).toEqual(new Date('2024-02-29T10:30:00Z')); // Leap year
      });

      it('should subtract weeks correctly', () => {
        expect(subtractWeeks(baseDate, 1)).toEqual(new Date('2024-03-08T10:30:00Z'));
        expect(subtractWeeks(baseDate, 4)).toEqual(new Date('2024-02-16T10:30:00Z'));
      });

      it('should subtract months correctly', () => {
        expect(subtractMonths(baseDate, 1)).toEqual(new Date('2024-02-15T10:30:00Z'));
        expect(subtractMonths(baseDate, 3)).toEqual(new Date('2023-12-15T10:30:00Z'));
      });

      it('should subtract years correctly', () => {
        expect(subtractYears(baseDate, 1)).toEqual(new Date('2023-03-15T10:30:00Z'));
        expect(subtractYears(baseDate, 10)).toEqual(new Date('2014-03-15T10:30:00Z'));
      });
    });
  });

  describe('date differences', () => {
    const date1 = new Date('2024-01-15T10:00:00Z');
    const date2 = new Date('2024-03-20T14:30:00Z');

    it('should calculate differences in various units', () => {
      expect(differenceInDays(date2, date1)).toBe(65);
      expect(differenceInWeeks(date2, date1)).toBe(9);
      expect(differenceInMonths(date2, date1)).toBe(2);
      expect(differenceInYears(date2, date1)).toBe(0);
    });

    it('should calculate time differences', () => {
      expect(differenceInHours(date2, date1)).toBe(1564); // 65 days * 24 + 4.5 hours
      expect(differenceInMinutes(date2, date1)).toBe(93870); // 1564 hours * 60 + 30 minutes
      expect(differenceInSeconds(date2, date1)).toBe(5632200);
    });

    it('should handle negative differences', () => {
      expect(differenceInDays(date1, date2)).toBe(-65);
      expect(differenceInHours(date1, date2)).toBe(-1564);
    });

    it('should handle same dates', () => {
      expect(differenceInDays(date1, date1)).toBe(0);
      expect(differenceInHours(date1, date1)).toBe(0);
    });
  });

  describe('date properties and utilities', () => {
    describe('isLeapYear', () => {
      it('should identify leap years correctly', () => {
        expect(isLeapYear(2024)).toBe(true);
        expect(isLeapYear(2020)).toBe(true);
        expect(isLeapYear(2000)).toBe(true);

        expect(isLeapYear(2023)).toBe(false);
        expect(isLeapYear(1900)).toBe(false); // Divisible by 100 but not 400
        expect(isLeapYear(1999)).toBe(false);
      });
    });

    describe('getDaysInMonth', () => {
      it('should return correct number of days for each month', () => {
        expect(getDaysInMonth(2024, 1)).toBe(31); // January
        expect(getDaysInMonth(2024, 2)).toBe(29); // February (leap year)
        expect(getDaysInMonth(2023, 2)).toBe(28); // February (non-leap year)
        expect(getDaysInMonth(2024, 4)).toBe(30); // April
        expect(getDaysInMonth(2024, 12)).toBe(31); // December
      });

      it('should handle edge cases', () => {
        expect(getDaysInMonth(2000, 2)).toBe(29); // Century leap year
        expect(getDaysInMonth(1900, 2)).toBe(28); // Century non-leap year
      });
    });

    describe('getWeekNumber', () => {
      it('should calculate ISO week numbers', () => {
        expect(getWeekNumber(new Date('2024-01-01'))).toBe(1);
        expect(getWeekNumber(new Date('2024-01-07'))).toBe(1);
        expect(getWeekNumber(new Date('2024-01-08'))).toBe(2);
        expect(getWeekNumber(new Date('2024-12-30'))).toBe(1); // Week 1 of next year
      });

      it('should handle year boundaries correctly', () => {
        expect(getWeekNumber(new Date('2023-01-01'))).toBe(52); // Belongs to previous year
        expect(getWeekNumber(new Date('2023-01-02'))).toBe(1);
      });
    });

    describe('getQuarter', () => {
      it('should return correct quarters', () => {
        expect(getQuarter(new Date('2024-01-15'))).toBe(1);
        expect(getQuarter(new Date('2024-04-15'))).toBe(2);
        expect(getQuarter(new Date('2024-07-15'))).toBe(3);
        expect(getQuarter(new Date('2024-10-15'))).toBe(4);
      });

      it('should handle month boundaries', () => {
        expect(getQuarter(new Date('2024-03-31'))).toBe(1);
        expect(getQuarter(new Date('2024-04-01'))).toBe(2);
        expect(getQuarter(new Date('2024-12-31'))).toBe(4);
      });
    });

    describe('weekend and business day utilities', () => {
      it('should identify weekends', () => {
        expect(isWeekend(new Date('2024-03-16'))).toBe(true); // Saturday
        expect(isWeekend(new Date('2024-03-17'))).toBe(true); // Sunday
        expect(isWeekend(new Date('2024-03-15'))).toBe(false); // Friday
        expect(isWeekend(new Date('2024-03-18'))).toBe(false); // Monday
      });

      it('should identify business days', () => {
        expect(isBusinessDay(new Date('2024-03-15'))).toBe(true); // Friday
        expect(isBusinessDay(new Date('2024-03-16'))).toBe(false); // Saturday
        expect(isBusinessDay(new Date('2024-03-17'))).toBe(false); // Sunday
        expect(isBusinessDay(new Date('2024-03-18'))).toBe(true); // Monday
      });

      it('should count business days between dates', () => {
        const start = new Date('2024-03-11'); // Monday
        const end = new Date('2024-03-15'); // Friday

        expect(getBusinessDays(start, end)).toBe(5); // Mon, Tue, Wed, Thu, Fri
      });

      it('should find next business day', () => {
        expect(getNextBusinessDay(new Date('2024-03-15'))).toEqual(new Date('2024-03-18')); // Friday -> Monday
        expect(getNextBusinessDay(new Date('2024-03-14'))).toEqual(new Date('2024-03-15')); // Thursday -> Friday
      });

      it('should find previous business day', () => {
        expect(getPreviousBusinessDay(new Date('2024-03-18'))).toEqual(new Date('2024-03-15')); // Monday -> Friday
        expect(getPreviousBusinessDay(new Date('2024-03-15'))).toEqual(new Date('2024-03-14')); // Friday -> Thursday
      });
    });
  });

  describe('date ranges', () => {
    describe('createDateRange', () => {
      it('should create date ranges', () => {
        const start = new Date('2024-01-01');
        const end = new Date('2024-01-31');
        const range = createDateRange(start, end);

        expect(range.start).toEqual(start);
        expect(range.end).toEqual(end);
      });

      it('should handle inverted dates', () => {
        const start = new Date('2024-01-31');
        const end = new Date('2024-01-01');
        const range = createDateRange(start, end);

        expect(range.start).toEqual(end);
        expect(range.end).toEqual(start);
      });
    });

    describe('intersectDateRanges', () => {
      it('should find intersection of overlapping ranges', () => {
        const range1 = { start: new Date('2024-01-01'), end: new Date('2024-01-31') };
        const range2 = { start: new Date('2024-01-15'), end: new Date('2024-02-15') };

        const intersection = intersectDateRanges(range1, range2);

        expect(intersection?.start).toEqual(new Date('2024-01-15'));
        expect(intersection?.end).toEqual(new Date('2024-01-31'));
      });

      it('should return null for non-overlapping ranges', () => {
        const range1 = { start: new Date('2024-01-01'), end: new Date('2024-01-31') };
        const range2 = { start: new Date('2024-02-01'), end: new Date('2024-02-28') };

        const intersection = intersectDateRanges(range1, range2);

        expect(intersection).toBeNull();
      });

      it('should handle identical ranges', () => {
        const range1 = { start: new Date('2024-01-01'), end: new Date('2024-01-31') };
        const range2 = { start: new Date('2024-01-01'), end: new Date('2024-01-31') };

        const intersection = intersectDateRanges(range1, range2);

        expect(intersection).toEqual(range1);
      });
    });

    describe('isDateInRange', () => {
      const range = { start: new Date('2024-01-01'), end: new Date('2024-01-31') };

      it('should detect dates within range', () => {
        expect(isDateInRange(new Date('2024-01-15'), range)).toBe(true);
        expect(isDateInRange(new Date('2024-01-01'), range)).toBe(true); // Boundary
        expect(isDateInRange(new Date('2024-01-31'), range)).toBe(true); // Boundary
      });

      it('should detect dates outside range', () => {
        expect(isDateInRange(new Date('2023-12-31'), range)).toBe(false);
        expect(isDateInRange(new Date('2024-02-01'), range)).toBe(false);
      });

      it('should handle inclusive/exclusive boundaries', () => {
        expect(isDateInRange(new Date('2024-01-01'), range, { inclusive: false })).toBe(false);
        expect(isDateInRange(new Date('2024-01-31'), range, { inclusive: false })).toBe(false);
      });
    });

    describe('formatDateRange', () => {
      it('should format date ranges', () => {
        const range = {
          start: new Date('2024-01-01'),
          end: new Date('2024-01-31')
        };

        expect(formatDateRange(range)).toMatch(/Jan 1, 2024.*Jan 31, 2024/);
        expect(formatDateRange(range, { separator: ' to ' })).toContain(' to ');
      });

      it('should handle same-day ranges', () => {
        const range = {
          start: new Date('2024-01-15T09:00:00Z'),
          end: new Date('2024-01-15T17:00:00Z')
        };

        const formatted = formatDateRange(range, { sameDay: true });
        expect(formatted).toContain('Jan 15, 2024');
        expect(formatted).toContain('9:00 AM');
        expect(formatted).toContain('5:00 PM');
      });
    });
  });

  describe('timezone handling', () => {
    describe('getTimezone', () => {
      it('should get system timezone', () => {
        const tz = getTimezone();
        expect(typeof tz).toBe('string');
        expect(tz.length).toBeGreaterThan(0);
      });

      it('should get timezone for date', () => {
        const date = new Date('2024-03-15T10:30:00Z');
        const tz = getTimezone(date);
        expect(typeof tz).toBe('string');
      });
    });

    describe('convertTimezone', () => {
      it('should convert between timezones', () => {
        const utcDate = new Date('2024-03-15T12:00:00Z');

        const estDate = convertTimezone(utcDate, 'America/New_York');
        const pstDate = convertTimezone(utcDate, 'America/Los_Angeles');

        expect(estDate.getUTCHours()).toMatch(/07|08/); // Depending on DST
        expect(pstDate.getUTCHours()).toMatch(/04|05/); // Depending on DST
      });

      it('should handle invalid timezones gracefully', () => {
        const date = new Date('2024-03-15T12:00:00Z');
        const result = convertTimezone(date, 'Invalid/Timezone');

        expect(result).toEqual(date); // Should return original date
      });
    });

    describe('formatWithTimezone', () => {
      it('should format dates with timezone information', () => {
        const date = new Date('2024-03-15T12:00:00Z');

        const utcFormatted = formatWithTimezone(date, 'UTC');
        const estFormatted = formatWithTimezone(date, 'America/New_York');

        expect(utcFormatted).toContain('UTC');
        expect(estFormatted).toMatch(/EST|EDT/);
      });
    });
  });

  describe('recurring dates and patterns', () => {
    describe('createRecurringDates', () => {
      it('should create daily recurring dates', () => {
        const rule: RecurrenceRule = {
          frequency: 'daily',
          interval: 1,
          count: 5
        };

        const start = new Date('2024-01-01');
        const dates = createRecurringDates(start, rule);

        expect(dates).toHaveLength(5);
        expect(dates[0]).toEqual(start);
        expect(dates[1]).toEqual(new Date('2024-01-02'));
        expect(dates[4]).toEqual(new Date('2024-01-05'));
      });

      it('should create weekly recurring dates', () => {
        const rule: RecurrenceRule = {
          frequency: 'weekly',
          interval: 1,
          count: 3
        };

        const start = new Date('2024-01-01'); // Monday
        const dates = createRecurringDates(start, rule);

        expect(dates).toHaveLength(3);
        expect(dates[1]).toEqual(new Date('2024-01-08'));
        expect(dates[2]).toEqual(new Date('2024-01-15'));
      });

      it('should create monthly recurring dates', () => {
        const rule: RecurrenceRule = {
          frequency: 'monthly',
          interval: 1,
          count: 3
        };

        const start = new Date('2024-01-15');
        const dates = createRecurringDates(start, rule);

        expect(dates).toHaveLength(3);
        expect(dates[1]).toEqual(new Date('2024-02-15'));
        expect(dates[2]).toEqual(new Date('2024-03-15'));
      });

      it('should handle weekday restrictions', () => {
        const rule: RecurrenceRule = {
          frequency: 'weekly',
          interval: 1,
          byWeekday: [1, 3, 5], // Monday, Wednesday, Friday
          count: 6
        };

        const start = new Date('2024-01-01'); // Monday
        const dates = createRecurringDates(start, rule);

        expect(dates).toHaveLength(6);
        dates.forEach(date => {
          const day = date.getDay();
          expect([1, 3, 5]).toContain(day);
        });
      });

      it('should handle end date restrictions', () => {
        const rule: RecurrenceRule = {
          frequency: 'daily',
          interval: 1,
          endDate: new Date('2024-01-05')
        };

        const start = new Date('2024-01-01');
        const dates = createRecurringDates(start, rule);

        expect(dates.length).toBeLessThanOrEqual(5);
        expect(dates[dates.length - 1]).toBeLessThanOrEqual(rule.endDate!);
      });
    });
  });

  describe('validation and normalization', () => {
    describe('validateDateFormat', () => {
      it('should validate various date formats', () => {
        expect(validateDateFormat('2024-03-15', 'yyyy-MM-dd')).toBe(true);
        expect(validateDateFormat('03/15/2024', 'MM/dd/yyyy')).toBe(true);
        expect(validateDateFormat('15/03/2024', 'dd/MM/yyyy')).toBe(true);

        expect(validateDateFormat('2024-13-15', 'yyyy-MM-dd')).toBe(false);
        expect(validateDateFormat('invalid-date', 'yyyy-MM-dd')).toBe(false);
      });
    });

    describe('normalizeDateInput', () => {
      it('should normalize various date inputs', () => {
        expect(normalizeDateInput('2024-03-15')).toEqual(new Date('2024-03-15'));
        expect(normalizeDateInput(1710499800000)).toEqual(new Date(1710499800000));
        expect(normalizeDateInput(new Date('2024-03-15'))).toEqual(new Date('2024-03-15'));
      });

      it('should handle invalid inputs', () => {
        expect(normalizeDateInput('invalid')).toBeNull();
        expect(normalizeDateInput(null as any)).toBeNull();
        expect(normalizeDateInput(undefined as any)).toBeNull();
      });
    });

    describe('isValidDateRange', () => {
      it('should validate date ranges', () => {
        const validRange = {
          start: new Date('2024-01-01'),
          end: new Date('2024-01-31')
        };

        const invalidRange = {
          start: new Date('2024-01-31'),
          end: new Date('2024-01-01')
        };

        expect(isValidDateRange(validRange)).toBe(true);
        expect(isValidDateRange(invalidRange)).toBe(false);
      });

      it('should handle null and invalid dates', () => {
        const invalidRange = {
          start: new Date('invalid'),
          end: new Date('2024-01-31')
        };

        expect(isValidDateRange(invalidRange)).toBe(false);
        expect(isValidDateRange(null as any)).toBe(false);
      });
    });
  });

  describe('utility functions', () => {
    describe('calculateAge', () => {
      it('should calculate age correctly', () => {
        const birthDate = new Date('1990-03-15');
        const referenceDate = new Date('2024-03-15');

        expect(calculateAge(birthDate, referenceDate)).toBe(34);
      });

      it('should handle birthday not yet occurred this year', () => {
        const birthDate = new Date('1990-03-20');
        const referenceDate = new Date('2024-03-15');

        expect(calculateAge(birthDate, referenceDate)).toBe(33);
      });

      it('should use current date when no reference provided', () => {
        const birthDate = new Date('1990-03-15');
        const age = calculateAge(birthDate);

        expect(typeof age).toBe('number');
        expect(age).toBeGreaterThan(30);
      });
    });

    describe('getTimeUntilDate', () => {
      it('should calculate time until future date', () => {
        const now = new Date('2024-03-15T10:30:00Z');
        const future = new Date('2024-03-15T12:30:00Z');

        const timeUntil = getTimeUntilDate(future, now);

        expect(timeUntil.hours).toBe(2);
        expect(timeUntil.minutes).toBe(0);
        expect(timeUntil.seconds).toBe(0);
      });

      it('should handle past dates', () => {
        const now = new Date('2024-03-15T10:30:00Z');
        const past = new Date('2024-03-15T08:30:00Z');

        const timeUntil = getTimeUntilDate(past, now);

        expect(timeUntil.days).toBeLessThan(0);
      });
    });

    describe('formatTimeUntil', () => {
      it('should format time until date', () => {
        const now = new Date('2024-03-15T10:30:00Z');
        const future = new Date('2024-03-16T14:45:30Z');

        const formatted = formatTimeUntil(future, now);

        expect(formatted).toMatch(/1 day.*4 hours.*15 minutes.*30 seconds/);
      });

      it('should handle short format', () => {
        const now = new Date('2024-03-15T10:30:00Z');
        const future = new Date('2024-03-15T12:30:00Z');

        const formatted = formatTimeUntil(future, now, { short: true });

        expect(formatted).toBe('2h');
      });
    });

    describe('sortDates', () => {
      it('should sort dates ascending', () => {
        const dates = [
          new Date('2024-03-20'),
          new Date('2024-01-15'),
          new Date('2024-02-10')
        ];

        const sorted = sortDates(dates, 'asc');

        expect(sorted[0]).toEqual(new Date('2024-01-15'));
        expect(sorted[1]).toEqual(new Date('2024-02-10'));
        expect(sorted[2]).toEqual(new Date('2024-03-20'));
      });

      it('should sort dates descending', () => {
        const dates = [
          new Date('2024-01-15'),
          new Date('2024-03-20'),
          new Date('2024-02-10')
        ];

        const sorted = sortDates(dates, 'desc');

        expect(sorted[0]).toEqual(new Date('2024-03-20'));
        expect(sorted[1]).toEqual(new Date('2024-02-10'));
        expect(sorted[2]).toEqual(new Date('2024-01-15'));
      });
    });

    describe('groupDatesByPeriod', () => {
      it('should group dates by month', () => {
        const dates = [
          new Date('2024-01-15'),
          new Date('2024-01-20'),
          new Date('2024-02-10'),
          new Date('2024-02-25')
        ];

        const grouped = groupDatesByPeriod(dates, 'month');

        expect(Object.keys(grouped)).toHaveLength(2);
        expect(grouped['2024-01']).toHaveLength(2);
        expect(grouped['2024-02']).toHaveLength(2);
      });

      it('should group dates by year', () => {
        const dates = [
          new Date('2023-06-15'),
          new Date('2023-12-20'),
          new Date('2024-01-10'),
          new Date('2024-06-25')
        ];

        const grouped = groupDatesByPeriod(dates, 'year');

        expect(Object.keys(grouped)).toHaveLength(2);
        expect(grouped['2023']).toHaveLength(2);
        expect(grouped['2024']).toHaveLength(2);
      });

      it('should group dates by week', () => {
        const dates = generateDateSequence(new Date('2024-01-01'), 14, 1);
        const grouped = groupDatesByPeriod(dates, 'week');

        expect(Object.keys(grouped).length).toBeGreaterThan(1);
      });
    });
  });

  describe('performance and edge cases', () => {
    it('should handle large date ranges efficiently', () => {
      const start = new Date('2020-01-01');
      const end = new Date('2024-12-31');
      const largeDateRange = { start, end };

      const randomDates = generateRandomDates(10000, largeDateRange);

      const startTime = performance.now();
      const sortedDates = sortDates(randomDates, 'asc');
      const endTime = performance.now();

      expect(endTime - startTime).toBeLessThan(1000); // 1s threshold
      expect(sortedDates).toHaveLength(10000);
    });

    it('should handle edge case dates', () => {
      // Test with dates at boundaries
      const edgeCases = [
        new Date('1970-01-01T00:00:00.000Z'), // Unix epoch
        new Date('2038-01-19T03:14:07.000Z'), // 32-bit timestamp limit
        new Date('1900-01-01'), // Century boundary
        new Date('2000-01-01'), // Millennium boundary
        new Date('2100-12-31') // Future date
      ];

      edgeCases.forEach(date => {
        expect(() => {
          formatDate(date, 'yyyy-MM-dd');
          isLeapYear(date.getFullYear());
          addYears(date, 1);
        }).not.toThrow();
      });
    });

    it('should handle invalid date operations gracefully', () => {
      const invalidDate = new Date('invalid');

      expect(() => addDays(invalidDate, 1)).not.toThrow();
      expect(() => formatDate(invalidDate)).not.toThrow();
      expect(() => differenceInDays(invalidDate, new Date())).not.toThrow();
    });

    it('should maintain precision with milliseconds', () => {
      const date1 = new Date('2024-03-15T10:30:00.123Z');
      const date2 = new Date('2024-03-15T10:30:00.456Z');

      const diff = differenceInSeconds(date2, date1);
      expect(Math.abs(diff - 0.333)).toBeLessThan(0.001);
    });

    it('should handle DST transitions correctly', () => {
      // Test dates around DST transitions
      const beforeDST = new Date('2024-03-10T06:00:00-05:00'); // EST
      const afterDST = new Date('2024-03-10T07:00:00-04:00'); // EDT

      expect(differenceInHours(afterDST, beforeDST)).toBe(0); // Same moment in time
    });

    it('should handle concurrent operations safely', async () => {
      const dates = generateRandomDates(1000, {
        start: new Date('2024-01-01'),
        end: new Date('2024-12-31')
      });

      const operations = dates.map(async (date) => {
        return Promise.all([
          formatDate(date, 'yyyy-MM-dd'),
          addDays(date, Math.floor(Math.random() * 365)),
          isWeekend(date)
        ]);
      });

      const results = await Promise.all(operations);

      expect(results).toHaveLength(1000);
      expect(results.every(result => result.length === 3)).toBe(true);
    });
  });
});