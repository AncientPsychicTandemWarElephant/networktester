/**
 * test-data-generator.js
 * Generates test data fixtures for Playwright tests
 */

/**
 * Generate test data fixtures
 * @param {string} featureName - Feature name
 * @param {Array} scenarios - Array of scenario objects
 * @returns {string} Test data fixture file content
 */
export function generateTestData(featureName, scenarios) {
  const fixtures = extractFixturesFromScenarios(scenarios);

  if (Object.keys(fixtures).length === 0) {
    return null; // No fixtures needed
  }

  let code = generateDataFileHeader(featureName);
  code += generateFixtures(fixtures);
  code += generateExports(fixtures);

  return code;
}

/**
 * Generate file header
 */
function generateDataFileHeader(featureName) {
  const now = new Date().toISOString().split('T')[0];
  return `/**
 * ${featureName} - Test Data Fixtures
 *
 * Auto-generated test data for Playwright tests
 * Generated: ${now}
 */

`;
}

/**
 * Extract fixtures from scenarios
 */
function extractFixturesFromScenarios(scenarios) {
  const fixtures = {};

  // Analyze scenarios to determine what test data is needed
  scenarios.forEach(scenario => {
    const lower = (scenario.given || '') + ' ' + (scenario.when || '');

    // Check for common data needs
    if (lower.includes('user') || lower.includes('login') || lower.includes('authenticated')) {
      fixtures.users = true;
    }

    if (lower.includes('fmea') || lower.includes('risk')) {
      fixtures.fmeaData = true;
    }

    if (lower.includes('component')) {
      fixtures.components = true;
    }

    if (lower.includes('kpi') || lower.includes('dashboard')) {
      fixtures.dashboardData = true;
    }

    if (lower.includes('form') || lower.includes('input')) {
      fixtures.formData = true;
    }
  });

  return fixtures;
}

/**
 * Generate fixture definitions
 */
function generateFixtures(fixtures) {
  let code = '';

  if (fixtures.users) {
    code += generateUserFixtures();
  }

  if (fixtures.fmeaData) {
    code += generateFMEAFixtures();
  }

  if (fixtures.components) {
    code += generateComponentFixtures();
  }

  if (fixtures.dashboardData) {
    code += generateDashboardFixtures();
  }

  if (fixtures.formData) {
    code += generateFormFixtures();
  }

  return code;
}

/**
 * Generate user fixtures
 */
function generateUserFixtures() {
  return `/**
 * User test data
 */
export const testUsers = {
  admin: {
    username: 'admin@test.com',
    password: 'Test123!',
    role: 'admin',
    displayName: 'Test Admin'
  },
  user: {
    username: 'user@test.com',
    password: 'Test123!',
    role: 'user',
    displayName: 'Test User'
  },
  viewer: {
    username: 'viewer@test.com',
    password: 'Test123!',
    role: 'viewer',
    displayName: 'Test Viewer'
  }
};

`;
}

/**
 * Generate FMEA fixtures
 */
function generateFMEAFixtures() {
  return `/**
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
      id: \`fmea-\${String(i).padStart(3, '0')}\`,
      name: \`Test FMEA \${i}\`,
      description: \`Auto-generated FMEA for testing #\${i}\`,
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

`;
}

/**
 * Generate component fixtures
 */
function generateComponentFixtures() {
  return `/**
 * Component test data
 */
export const testComponents = {
  minimal: {
    id: 'comp-001',
    name: 'Test Component',
    type: 'Hardware',
    status: 'Active'
  },
  typical: {
    id: 'comp-002',
    name: 'Typical Component',
    type: 'Software',
    status: 'Active',
    description: 'Standard test component',
    owner: 'Test User',
    fmeaCount: 5,
    riskScore: 125
  },
  withFMEAs: {
    id: 'comp-003',
    name: 'Component with FMEAs',
    type: 'Hardware',
    status: 'Active',
    fmeas: [
      { id: 'fmea-001', name: 'FMEA 1', rpn: 60 },
      { id: 'fmea-002', name: 'FMEA 2', rpn: 120 },
      { id: 'fmea-003', name: 'FMEA 3', rpn: 180 }
    ]
  }
};

`;
}

/**
 * Generate dashboard fixtures
 */
function generateDashboardFixtures() {
  return `/**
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

`;
}

/**
 * Generate form fixtures
 */
function generateFormFixtures() {
  return `/**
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

`;
}

/**
 * Generate exports
 */
function generateExports(fixtures) {
  return `/**
 * Export all fixtures
 */
export const testData = {
${fixtures.users ? '  users: testUsers,\n' : ''}${fixtures.fmeaData ? '  fmea: testFMEAData,\n' : ''}${fixtures.components ? '  components: testComponents,\n' : ''}${fixtures.dashboardData ? '  dashboard: testDashboardData,\n' : ''}${fixtures.formData ? '  forms: testFormData,\n' : ''}};

export default testData;
`;
}

/**
 * Generate random test data helpers
 */
export function generateDataHelpers() {
  return `
/**
 * Random data generators
 */
export const randomData = {
  string: (length = 10) => {
    const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789';
    let result = '';
    for (let i = 0; i < length; i++) {
      result += chars.charAt(Math.floor(Math.random() * chars.length));
    }
    return result;
  },

  number: (min = 1, max = 10) => {
    return Math.floor(Math.random() * (max - min + 1)) + min;
  },

  email: () => {
    return \`test.\${randomData.string(8)}@example.com\`;
  },

  date: () => {
    const start = new Date(2024, 0, 1);
    const end = new Date();
    return new Date(start.getTime() + Math.random() * (end.getTime() - start.getTime()))
      .toISOString()
      .split('T')[0];
  }
};
`;
}
