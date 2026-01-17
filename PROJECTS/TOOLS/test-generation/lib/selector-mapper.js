/**
 * selector-mapper.js
 * Maps UI elements and interactions to Playwright selectors and actions
 */

/**
 * Map element description to Playwright selector
 * @param {string} element - Element description (e.g., "Export button", "RPN slider")
 * @param {string} elementType - Type hint from context
 * @returns {string} Playwright selector
 */
export function mapElementToSelector(element, elementType = null) {
  if (!element) return 'page';

  const lowerElement = element.toLowerCase();

  // Prefer data-testid selectors
  const testIdName = element
    .toLowerCase()
    .replace(/\s+/g, '-')
    .replace(/[^a-z0-9-]/g, '');

  // Map common UI patterns to selectors
  const selectorMap = {
    // Buttons
    'export': '[data-testid="export-button"], button:has-text("Export")',
    'save': '[data-testid="save-button"], button:has-text("Save")',
    'cancel': '[data-testid="cancel-button"], button:has-text("Cancel")',
    'submit': '[data-testid="submit-button"], button[type="submit"]',
    'add': '[data-testid="add-button"], button:has-text("Add")',
    'delete': '[data-testid="delete-button"], button:has-text("Delete")',
    'edit': '[data-testid="edit-button"], button:has-text("Edit")',

    // Charts and visualizations
    'risk matrix': '[data-testid="risk-matrix"], svg.risk-matrix',
    'chart': '[data-testid="chart"], .chart-container',
    'graph': '[data-testid="graph"], svg',
    'timeline': '[data-testid="timeline"], .timeline',

    // Form elements
    'slider': 'input[type="range"]',
    'rpn slider': '[data-testid="rpn-slider"], input[type="range"][name*="rpn"]',
    'severity slider': '[data-testid="severity-slider"], input[type="range"][name*="severity"]',
    'occurrence slider': '[data-testid="occurrence-slider"], input[type="range"][name*="occurrence"]',
    'detection slider': '[data-testid="detection-slider"], input[type="range"][name*="detection"]',

    // Data grids
    'data grid': '[data-testid="data-grid"], .ag-root-wrapper',
    'table': '[data-testid="table"], table',
    'grid': '[data-testid="grid"], .grid-container',

    // Cards and panels
    'kpi card': '[data-testid="kpi-card"], .kpi-card',
    'card': '[data-testid="card"], .card',
    'panel': '[data-testid="panel"], .panel',

    // Navigation
    'menu': '[data-testid="menu"], nav',
    'tab': '[data-testid="tab"], [role="tab"]',
    'link': 'a',

    // Dialogs and modals
    'modal': '[data-testid="modal"], [role="dialog"]',
    'dialog': '[data-testid="dialog"], [role="dialog"]',
    'popup': '[data-testid="popup"], .popup',

    // Inputs
    'input': 'input',
    'text input': 'input[type="text"]',
    'search': 'input[type="search"], [data-testid="search-input"]',
    'textarea': 'textarea',
    'checkbox': 'input[type="checkbox"]',
    'radio': 'input[type="radio"]',
    'select': 'select',
    'dropdown': '[data-testid="dropdown"], select',

    // Status indicators
    'badge': '[data-testid="badge"], .badge',
    'risk badge': '[data-testid="risk-badge"], .risk-badge',
    'indicator': '[data-testid="indicator"], .indicator',
    'tooltip': '[data-testid="tooltip"], [role="tooltip"]',
  };

  // Check exact matches first
  for (const [key, selector] of Object.entries(selectorMap)) {
    if (lowerElement.includes(key)) {
      return selector;
    }
  }

  // Button pattern
  if (lowerElement.includes('button') || elementType === 'button') {
    const buttonText = element.replace(/button/i, '').trim();
    if (buttonText) {
      return `[data-testid="${testIdName}"], button:has-text("${buttonText}")`;
    }
    return `[data-testid="${testIdName}"], button`;
  }

  // Generic fallback with data-testid
  return `[data-testid="${testIdName}"]`;
}

/**
 * Map interaction to Playwright action code
 * @param {string} interaction - Interaction type (e.g., "Click", "Type text", "Hover")
 * @param {string} selector - Playwright selector
 * @param {object} options - Additional options (e.g., text to type, value to set)
 * @returns {string} Playwright code
 */
export function mapInteractionToPlaywright(interaction, selector, options = {}) {
  if (!interaction) return '';

  const lowerInteraction = interaction.toLowerCase();

  const actionMap = {
    'click': `await page.click('${selector}');`,
    'double-click': `await page.dblclick('${selector}');`,
    'right-click': `await page.click('${selector}', { button: 'right' });`,

    'hover': `await page.hover('${selector}');`,
    'focus': `await page.focus('${selector}');`,
    'blur': `await page.evaluate(() => document.activeElement.blur());`,

    'type': `await page.fill('${selector}', '${options.text || 'test input'}');`,
    'type text': `await page.fill('${selector}', '${options.text || 'test input'}');`,
    'fill': `await page.fill('${selector}', '${options.text || 'test input'}');`,
    'clear': `await page.fill('${selector}', '');`,

    'select': `await page.selectOption('${selector}', '${options.value || 'option1'}');`,
    'check': `await page.check('${selector}');`,
    'uncheck': `await page.uncheck('${selector}');`,

    'drag': `await page.dragAndDrop('${selector}', '${options.target || '.drop-target'}');`,
    'drag slider': `await page.locator('${selector}').fill('${options.value || '50'}');`,
    'scroll': `await page.locator('${selector}').scrollIntoViewIfNeeded();`,

    'press enter': `await page.press('${selector}', 'Enter');`,
    'press escape': `await page.keyboard.press('Escape');`,
    'press tab': `await page.keyboard.press('Tab');`,

    'upload': `await page.setInputFiles('${selector}', '${options.filePath || 'test-file.txt'}');`,

    'resize': `await page.setViewportSize({ width: ${options.width || 1280}, height: ${options.height || 720} });`,
  };

  // Check exact matches
  for (const [key, code] of Object.entries(actionMap)) {
    if (lowerInteraction === key || lowerInteraction.includes(key)) {
      return code;
    }
  }

  // Default to click
  return `await page.click('${selector}');`;
}

/**
 * Generate assertion code from "Then" statement
 * @param {string} thenStatement - Then statement from scenario
 * @param {string} element - Element being tested
 * @returns {string} Playwright assertion code
 */
export function generateAssertion(thenStatement, element = null) {
  if (!thenStatement) return '';

  const lower = thenStatement.toLowerCase();

  // Common assertion patterns
  if (lower.includes('is visible') || lower.includes('displays') || lower.includes('shown')) {
    const selector = element ? mapElementToSelector(element) : '[data-testid="result"]';
    return `await expect(page.locator('${selector}')).toBeVisible();`;
  }

  if (lower.includes('is not visible') || lower.includes('hidden') || lower.includes('does not display')) {
    const selector = element ? mapElementToSelector(element) : '[data-testid="result"]';
    return `await expect(page.locator('${selector}')).toBeHidden();`;
  }

  if (lower.includes('is enabled')) {
    const selector = element ? mapElementToSelector(element) : 'button';
    return `await expect(page.locator('${selector}')).toBeEnabled();`;
  }

  if (lower.includes('is disabled')) {
    const selector = element ? mapElementToSelector(element) : 'button';
    return `await expect(page.locator('${selector}')).toBeDisabled();`;
  }

  if (lower.includes('contains text') || lower.includes('has text')) {
    const textMatch = thenStatement.match(/["']([^"']+)["']/);
    const text = textMatch ? textMatch[1] : 'expected text';
    return `await expect(page.locator('body')).toContainText('${text}');`;
  }

  if (lower.includes('is triggered') || lower.includes('action') || lower.includes('completes')) {
    return `// Assert action completed successfully\nawait page.waitForLoadState('networkidle');`;
  }

  if (lower.includes('count') || lower.includes('number')) {
    const countMatch = thenStatement.match(/\d+/);
    const count = countMatch ? countMatch[0] : '1';
    return `await expect(page.locator('[data-testid="item"]')).toHaveCount(${count});`;
  }

  if (lower.includes('no error') || lower.includes('no console error')) {
    return `// Errors checked by ErrorDetector in afterEach`;
  }

  if (lower.includes('color') || lower.includes('css')) {
    return `await expect(page.locator('[data-testid="element"]')).toHaveCSS('background-color', 'rgb(0, 0, 0)');`;
  }

  if (lower.includes('url') || lower.includes('navigates')) {
    return `await expect(page).toHaveURL(/expected-path/);`;
  }

  // Generic assertion
  return `// Assert: ${thenStatement}\nawait expect(page.locator('[data-testid="result"]')).toBeVisible();`;
}

/**
 * Get element type hint from interaction
 */
export function getElementTypeHint(interaction) {
  const lower = interaction?.toLowerCase() || '';

  if (lower.includes('click') || lower.includes('press')) return 'button';
  if (lower.includes('type') || lower.includes('fill')) return 'input';
  if (lower.includes('select')) return 'select';
  if (lower.includes('check')) return 'checkbox';
  if (lower.includes('hover')) return 'interactive';
  if (lower.includes('drag')) return 'draggable';

  return null;
}
