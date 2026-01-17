/**
 * ErrorDetector - Console Error Tracking Helper
 *
 * Automatically tracks and asserts no console errors during tests.
 * Used by all generated Playwright tests.
 */

import { Page } from '@playwright/test';
import { expect } from '@playwright/test';

export class ErrorDetector {
  private errors: ConsoleError[] = [];
  private warnings: string[] = [];

  constructor(private page: Page, private options: ErrorDetectorOptions = {}) {
    const {
      captureErrors = true,
      captureWarnings = false,
      ignorePatterns = []
    } = options;

    if (captureErrors) {
      this.setupErrorListeners();
    }

    if (captureWarnings) {
      this.setupWarningListeners();
    }

    this.ignorePatterns = ignorePatterns;
  }

  private ignorePatterns: string[] = [];

  /**
   * Setup console error listeners
   */
  private setupErrorListeners() {
    this.page.on('console', (msg) => {
      if (msg.type() === 'error') {
        const text = msg.text();
        if (!this.shouldIgnore(text)) {
          this.errors.push({
            type: 'console',
            message: text,
            timestamp: new Date()
          });
        }
      }
    });

    this.page.on('pageerror', (error) => {
      const message = error.message;
      if (!this.shouldIgnore(message)) {
        this.errors.push({
          type: 'page',
          message: message,
          stack: error.stack,
          timestamp: new Date()
        });
      }
    });

    // Track failed requests as potential errors
    this.page.on('requestfailed', (request) => {
      const failure = request.failure();
      if (failure && !this.shouldIgnore(failure.errorText)) {
        this.errors.push({
          type: 'network',
          message: `Request failed: ${request.url()} - ${failure.errorText}`,
          timestamp: new Date()
        });
      }
    });
  }

  /**
   * Setup warning listeners
   */
  private setupWarningListeners() {
    this.page.on('console', (msg) => {
      if (msg.type() === 'warning') {
        const text = msg.text();
        if (!this.shouldIgnore(text)) {
          this.warnings.push(text);
        }
      }
    });
  }

  /**
   * Check if error should be ignored based on patterns
   */
  private shouldIgnore(message: string): boolean {
    return this.ignorePatterns.some(pattern => {
      if (pattern instanceof RegExp) {
        return pattern.test(message);
      }
      return message.includes(pattern);
    });
  }

  /**
   * Assert no errors were captured
   */
  assertNoErrors() {
    if (this.errors.length > 0) {
      const errorMessages = this.errors.map(e =>
        `[${e.type}] ${e.message}${e.stack ? '\n' + e.stack : ''}`
      ).join('\n\n');

      expect(
        this.errors,
        `Console errors detected:\n${errorMessages}`
      ).toEqual([]);
    }
  }

  /**
   * Assert no warnings were captured (if warning capture is enabled)
   */
  assertNoWarnings() {
    if (this.warnings.length > 0) {
      expect(
        this.warnings,
        `Console warnings detected: ${this.warnings.join(', ')}`
      ).toEqual([]);
    }
  }

  /**
   * Get all captured errors
   */
  getErrors(): ConsoleError[] {
    return this.errors;
  }

  /**
   * Get all captured warnings
   */
  getWarnings(): string[] {
    return this.warnings;
  }

  /**
   * Get error count
   */
  getErrorCount(): number {
    return this.errors.length;
  }

  /**
   * Get warning count
   */
  getWarningCount(): number {
    return this.warnings.length;
  }

  /**
   * Check if any errors were captured
   */
  hasErrors(): boolean {
    return this.errors.length > 0;
  }

  /**
   * Check if any warnings were captured
   */
  hasWarnings(): boolean {
    return this.warnings.length > 0;
  }

  /**
   * Clear all captured errors and warnings
   */
  clear() {
    this.errors = [];
    this.warnings = [];
  }

  /**
   * Get formatted error report
   */
  getErrorReport(): string {
    if (this.errors.length === 0) {
      return 'No errors detected';
    }

    let report = `Detected ${this.errors.length} error(s):\n\n`;

    this.errors.forEach((error, index) => {
      report += `${index + 1}. [${error.type.toUpperCase()}] ${error.message}\n`;
      if (error.stack) {
        report += `   Stack: ${error.stack}\n`;
      }
      report += `   Time: ${error.timestamp.toISOString()}\n\n`;
    });

    return report;
  }
}

/**
 * Console error interface
 */
interface ConsoleError {
  type: 'console' | 'page' | 'network';
  message: string;
  stack?: string;
  timestamp: Date;
}

/**
 * ErrorDetector options
 */
interface ErrorDetectorOptions {
  captureErrors?: boolean;
  captureWarnings?: boolean;
  ignorePatterns?: (string | RegExp)[];
}

/**
 * Common ignore patterns for known safe warnings/errors
 */
export const COMMON_IGNORE_PATTERNS = [
  // React DevTools
  /Download the React DevTools/,

  // HMR/Development mode
  /webpack-internal/,
  /hot-update/,

  // Third-party analytics (adjust as needed)
  /google-analytics/,
  /googletagmanager/,

  // Known safe warnings
  /ResizeObserver loop limit exceeded/,
];

/**
 * Create ErrorDetector with common ignore patterns
 */
export function createErrorDetector(page: Page, additionalIgnorePatterns: (string | RegExp)[] = []): ErrorDetector {
  return new ErrorDetector(page, {
    captureErrors: true,
    captureWarnings: false,
    ignorePatterns: [...COMMON_IGNORE_PATTERNS, ...additionalIgnorePatterns]
  });
}
