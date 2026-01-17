/**
 * playwright-generator.js
 * Generates Playwright .spec.ts files from parsed scenarios
 */

import { groupScenariosByPriority } from './scenario-parser.js';
import {
  mapElementToSelector,
  mapInteractionToPlaywright,
  generateAssertion,
  getElementTypeHint
} from './selector-mapper.js';

/**
 * Generate complete Playwright spec file
 * @param {string} featureName - Feature name (e.g., "risk-dashboard")
 * @param {Array} scenarios - Array of scenario objects
 * @returns {string} Complete .spec.ts file content
 */
export function generatePlaywrightSpec(featureName, scenarios) {
  const formattedFeatureName = formatFeatureName(featureName);
  const groupedScenarios = groupScenariosByPriority(scenarios);

  let code = generateFileHeader(formattedFeatureName);
  code += generateImports();
  code += generateDescribeBlock(formattedFeatureName, groupedScenarios);

  return code;
}

/**
 * Generate file header comment
 */
function generateFileHeader(featureName) {
  const now = new Date().toISOString().split('T')[0];
  return `/**
 * ${featureName} - Playwright Tests
 *
 * Auto-generated from test-scenarios.md
 * Generated: ${now}
 *
 * These tests cover:
 * - Acceptance Criteria (AC) tests
 * - Interaction Matrix (IM) tests
 * - Edge cases and error scenarios
 */

`;
}

/**
 * Generate imports
 */
function generateImports() {
  return `import { test, expect } from '@playwright/test';
import { ErrorDetector } from '../helpers/error-detector';

`;
}

/**
 * Generate main describe block with all test groups
 */
function generateDescribeBlock(featureName, groupedScenarios) {
  let code = `test.describe('${featureName}', () => {\n`;
  code += `  let errorDetector: ErrorDetector;\n\n`;

  // beforeEach
  code += generateBeforeEach(featureName);

  // afterEach
  code += generateAfterEach();

  // Generate test groups by priority
  const priorities = ['P0', 'P1', 'P2', 'P3'];

  for (const priority of priorities) {
    const scenarios = groupedScenarios[priority] || [];
    if (scenarios.length > 0) {
      code += generatePriorityGroup(priority, scenarios);
    }
  }

  code += `});\n`;

  return code;
}

/**
 * Generate beforeEach hook
 */
function generateBeforeEach(featureName) {
  const route = '/' + featureName.toLowerCase().replace(/\s+/g, '-');

  return `  test.beforeEach(async ({ page }) => {
    errorDetector = new ErrorDetector(page);
    await page.goto('${route}');
    await page.waitForLoadState('networkidle');
  });

`;
}

/**
 * Generate afterEach hook
 */
function generateAfterEach() {
  return `  test.afterEach(() => {
    errorDetector.assertNoErrors();
  });

`;
}

/**
 * Generate priority group (describe block for P0, P1, etc.)
 */
function generatePriorityGroup(priority, scenarios) {
  const priorityLabels = {
    P0: 'P0 - Critical Tests',
    P1: 'P1 - High Priority Tests',
    P2: 'P2 - Medium Priority Tests',
    P3: 'P3 - Low Priority Tests'
  };

  let code = `  test.describe('${priorityLabels[priority]}', () => {\n`;

  scenarios.forEach(scenario => {
    code += generateTestFunction(scenario);
  });

  code += `  });\n\n`;

  return code;
}

/**
 * Generate individual test function
 */
export function generateTestFunction(scenario) {
  const testName = generateTestName(scenario);
  const testBody = generateTestBody(scenario);

  let code = `    test('${testName}', async ({ page }) => {\n`;
  code += testBody;
  code += `    });\n\n`;

  return code;
}

/**
 * Generate test name
 */
function generateTestName(scenario) {
  const id = scenario.id || `test-${scenario.number}`;
  const title = scenario.title || scenario.element || 'Untitled test';

  // Clean up title
  const cleanTitle = title
    .replace(/[^\w\s-:]/g, '')
    .replace(/\s+/g, ' ')
    .trim();

  return `${id}: ${cleanTitle}`;
}

/**
 * Generate test body with Given/When/Then structure
 */
function generateTestBody(scenario) {
  let code = '';

  // Add comment with scenario metadata
  if (scenario.source) {
    code += `      // Source: ${scenario.source}\n`;
  }
  if (scenario.category) {
    code += `      // Category: ${scenario.category}\n`;
  }
  code += '\n';

  // Given section
  if (scenario.given) {
    code += `      // Given: ${scenario.given}\n`;
    code += generateGivenCode(scenario);
  }

  // When section
  if (scenario.when) {
    code += `      // When: ${scenario.when}\n`;
    code += generateWhenCode(scenario);
  }

  // Then section
  if (scenario.then && scenario.then.length > 0) {
    scenario.then.forEach(thenItem => {
      code += `      // Then: ${thenItem}\n`;
      code += generateThenCode(thenItem, scenario);
    });
  }

  // Add fallback assertion if no Then statements
  if (!scenario.then || scenario.then.length === 0) {
    code += `      // Then: Verify action completed\n`;
    code += `      await page.waitForLoadState('networkidle');\n`;
  }

  return code;
}

/**
 * Generate Given section code
 */
function generateGivenCode(scenario) {
  let code = '';

  const lower = scenario.given.toLowerCase();

  // Check if page navigation is needed
  if (lower.includes('logged in') || lower.includes('authenticated')) {
    code += `      // TODO: Add authentication setup\n`;
    code += `      // await page.goto('/login');\n`;
    code += `      // await page.fill('[name="username"]', 'testuser');\n`;
    code += `      // await page.fill('[name="password"]', 'password');\n`;
    code += `      // await page.click('button[type="submit"]');\n`;
  }

  if (lower.includes('data exists') || lower.includes('has data')) {
    code += `      // TODO: Set up test data\n`;
  }

  // Wait for page to be ready
  code += `      await page.waitForLoadState('domcontentloaded');\n`;

  return code + '\n';
}

/**
 * Generate When section code
 */
function generateWhenCode(scenario) {
  let code = '';

  // If element and interaction are specified, generate the action
  if (scenario.element && scenario.interaction) {
    const elementType = getElementTypeHint(scenario.interaction);
    const selector = mapElementToSelector(scenario.element, elementType);
    const action = mapInteractionToPlaywright(scenario.interaction, selector);

    // Wait for element to be available
    code += `      await page.waitForSelector('${selector.split(',')[0]}', { timeout: 5000 });\n`;
    code += `      ${action}\n`;
  } else {
    // Generic action based on When description
    const lower = scenario.when.toLowerCase();

    if (lower.includes('click')) {
      const match = scenario.when.match(/click[s]?\s+(?:on\s+)?(?:the\s+)?["']?([^"']+)["']?/i);
      if (match) {
        const element = match[1];
        const selector = mapElementToSelector(element);
        code += `      await page.click('${selector}');\n`;
      }
    } else if (lower.includes('type') || lower.includes('enter')) {
      code += `      await page.fill('input', 'test input');\n`;
    } else if (lower.includes('select')) {
      code += `      await page.selectOption('select', 'option1');\n`;
    } else if (lower.includes('navigate') || lower.includes('goes to')) {
      code += `      // Navigation handled in beforeEach\n`;
    } else {
      code += `      // TODO: Implement action: ${scenario.when}\n`;
    }
  }

  return code + '\n';
}

/**
 * Generate Then section code
 */
function generateThenCode(thenItem, scenario) {
  let code = '';

  const assertion = generateAssertion(thenItem, scenario.element);
  code += `      ${assertion}\n`;

  return code + '\n';
}

/**
 * Format feature name for display
 */
function formatFeatureName(name) {
  return name
    .split(/[-_]/)
    .map(word => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ');
}

/**
 * Generate test helper functions (can be added to spec file)
 */
export function generateHelperFunctions() {
  return `
/**
 * Helper: Wait for element and perform action
 */
async function waitAndClick(page, selector: string) {
  await page.waitForSelector(selector, { timeout: 5000 });
  await page.click(selector);
}

/**
 * Helper: Fill form field
 */
async function fillField(page, selector: string, value: string) {
  await page.waitForSelector(selector);
  await page.fill(selector, value);
}

/**
 * Helper: Verify element visible
 */
async function verifyVisible(page, selector: string) {
  await expect(page.locator(selector)).toBeVisible();
}
`;
}

/**
 * Generate Page Object Model class (optional)
 */
export function generatePageObject(featureName, scenarios) {
  const className = formatFeatureName(featureName).replace(/\s+/g, '') + 'Page';

  // Extract unique elements from scenarios
  const elements = new Set();
  scenarios.forEach(s => {
    if (s.element) elements.add(s.element);
  });

  let code = `import { Page } from '@playwright/test';\n\n`;
  code += `export class ${className} {\n`;
  code += `  constructor(private page: Page) {}\n\n`;

  // Generate element locators
  code += `  // Element locators\n`;
  elements.forEach(element => {
    const methodName = element
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, '_')
      .replace(/^_|_$/g, '');
    const selector = mapElementToSelector(element);

    code += `  get ${methodName}() {\n`;
    code += `    return this.page.locator('${selector.split(',')[0]}');\n`;
    code += `  }\n\n`;
  });

  code += `}\n`;

  return code;
}
