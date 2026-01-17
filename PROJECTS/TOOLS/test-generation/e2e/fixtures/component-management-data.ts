/**
 * component-management - Test Data Fixtures
 *
 * Auto-generated test data for Playwright tests
 * Generated: 2025-11-10
 */

/**
 * Form test data
 */
export const testFormData = {
  valid: {
    name: 'Test Name',
    description: 'Test description',
    severity: 5,
    occurrence: 4,
    detection: 3,
    email: 'test@example.com',
    date: '2025-01-01'
  },
  invalid: {
    name: '', // Empty required field
    description: 'a', // Too short
    severity: 15, // Out of range
    occurrence: -1, // Invalid value
    detection: 0, // Invalid value
    email: 'invalid-email', // Invalid format
    date: 'not-a-date' // Invalid date
  },
  boundary: {
    name: 'A'.repeat(255), // Maximum length
    description: 'X'.repeat(1000), // Very long
    severity: 10, // Max value
    occurrence: 10, // Max value
    detection: 10, // Max value
    email: 'a@b.c', // Minimum valid email
    date: '9999-12-31' // Far future date
  }
};

/**
 * Export all fixtures
 */
export const testData = {
  forms: testFormData,
};

export default testData;
