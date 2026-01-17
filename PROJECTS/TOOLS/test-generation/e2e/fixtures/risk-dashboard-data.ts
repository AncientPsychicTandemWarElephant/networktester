/**
 * risk-dashboard - Test Data Fixtures
 *
 * Auto-generated test data for Playwright tests
 * Generated: 2025-11-10
 */

/**
 * FMEA test data
 */
export const testFMEAData = {
  minimal: {
    id: 'fmea-001',
    name: 'Test FMEA',
    description: 'Minimal test FMEA',
    severity: 5,
    occurrence: 4,
    detection: 3,
    rpn: 60,
    riskLevel: 'Medium'
  },
  typical: {
    id: 'fmea-002',
    name: 'Typical FMEA',
    description: 'Standard test FMEA with typical data',
    severity: 7,
    occurrence: 6,
    detection: 5,
    rpn: 210,
    riskLevel: 'Critical',
    failureMode: 'Component failure',
    effects: 'System shutdown',
    causes: ['Wear and tear', 'Manufacturing defect'],
    currentControls: 'Regular inspection',
    recommendedActions: ['Increase inspection frequency', 'Improve quality control']
  },
  large: generateLargeFMEADataset(100)
};

/**
 * Generate large FMEA dataset for performance testing
 */
function generateLargeFMEADataset(count: number) {
  const data = [];
  for (let i = 1; i <= count; i++) {
    const s = Math.floor(Math.random() * 10) + 1;
    const o = Math.floor(Math.random() * 10) + 1;
    const d = Math.floor(Math.random() * 10) + 1;
    const rpn = s * o * d;

    data.push({
      id: `fmea-${String(i).padStart(3, '0')}`,
      name: `Test FMEA ${i}`,
      description: `Auto-generated FMEA for testing #${i}`,
      severity: s,
      occurrence: o,
      detection: d,
      rpn: rpn,
      riskLevel: getRiskLevel(rpn)
    });
  }
  return data;
}

function getRiskLevel(rpn: number): string {
  if (rpn >= 200) return 'Critical';
  if (rpn >= 100) return 'High';
  if (rpn >= 50) return 'Medium';
  return 'Low';
}

/**
 * Dashboard test data
 */
export const testDashboardData = {
  kpis: {
    totalFMEAs: 150,
    criticalRisks: 12,
    highRisks: 28,
    mediumRisks: 45,
    lowRisks: 65,
    averageRPN: 85.5
  },
  riskMatrix: {
    data: [
      { severity: 1, occurrence: 1, count: 5 },
      { severity: 5, occurrence: 5, count: 20 },
      { severity: 10, occurrence: 10, count: 3 }
    ]
  },
  timeline: {
    data: [
      { date: '2025-01-01', count: 10 },
      { date: '2025-02-01', count: 15 },
      { date: '2025-03-01', count: 12 }
    ]
  }
};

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
  fmea: testFMEAData,
  dashboard: testDashboardData,
  forms: testFormData,
};

export default testData;
