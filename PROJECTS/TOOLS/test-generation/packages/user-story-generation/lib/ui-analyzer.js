/**
 * ui-analyzer.js - Extract UI elements from plan.md and context.md
 *
 * Analyzes text descriptions to identify UI elements like:
 * - Buttons, inputs, dropdowns
 * - Charts, graphs, visualizations
 * - Cards, modals, panels
 * - Tables, grids, lists
 */

/**
 * Extract UI elements from plan.md and context.md
 * @param {string} planContent - Content of plan.md
 * @param {string} contextContent - Content of context.md
 * @returns {Array} Array of UI element objects
 */
export function extractUIElements(planContent, contextContent = '') {
  const elements = [];
  const combinedContent = planContent + '\n' + contextContent;

  // Extract different types of UI elements
  elements.push(...extractButtons(combinedContent));
  elements.push(...extractInputs(combinedContent));
  elements.push(...extractCharts(combinedContent));
  elements.push(...extractCards(combinedContent));
  elements.push(...extractTables(combinedContent));
  elements.push(...extractModals(combinedContent));
  elements.push(...extractNavigationElements(combinedContent));
  elements.push(...extractDataDisplays(combinedContent));

  // Remove duplicates
  const uniqueElements = deduplicateElements(elements);

  return uniqueElements;
}

/**
 * Extract button elements
 */
function extractButtons(content) {
  const buttons = [];
  const patterns = [
    /(\w+)\s+button/gi,
    /button\s+(?:to|for)\s+(\w+)/gi,
    /click(?:ing|s)?\s+(?:the\s+)?["']?(\w+)["']?\s+button/gi,
    /"(\w+)"\s+button/gi,
    /\[(\w+)\]\s+button/gi,
  ];

  patterns.forEach(pattern => {
    const matches = content.matchAll(pattern);
    for (const match of matches) {
      const name = match[1];
      if (name && name.length > 2 && !isCommonWord(name)) {
        buttons.push({
          type: 'button',
          name: capitalizeWords(name),
          description: `${capitalizeWords(name)} button`,
          selector: `button:has-text("${capitalizeWords(name)}")`,
          testId: `${kebabCase(name)}-btn`
        });
      }
    }
  });

  // Look for explicit button mentions (Add, Create, Save, Delete, Export, etc.)
  const commonButtons = ['Add', 'Create', 'Save', 'Delete', 'Export', 'Import', 'Search', 'Filter', 'Reset', 'Cancel', 'Submit', 'Edit', 'Update', 'Remove', 'Download'];
  commonButtons.forEach(btnName => {
    if (content.toLowerCase().includes(btnName.toLowerCase())) {
      buttons.push({
        type: 'button',
        name: btnName,
        description: `${btnName} button`,
        selector: `button:has-text("${btnName}")`,
        testId: `${kebabCase(btnName)}-btn`
      });
    }
  });

  return buttons;
}

/**
 * Extract input elements (text, number, range, etc.)
 */
function extractInputs(content) {
  const inputs = [];
  const patterns = [
    /(\w+)\s+(?:input|field|textbox)/gi,
    /(?:enter|type|input)\s+(\w+)/gi,
    /search\s+(?:for|by)\s+(\w+)/gi,
    /filter\s+by\s+(\w+)/gi,
    /(\w+)\s+slider/gi,
    /(\w+)\s+dropdown/gi,
    /(\w+)\s+select/gi,
  ];

  patterns.forEach(pattern => {
    const matches = content.matchAll(pattern);
    for (const match of matches) {
      const name = match[1];
      if (name && name.length > 2 && !isCommonWord(name)) {
        const inputType = determineInputType(name, content);
        inputs.push({
          type: inputType,
          name: capitalizeWords(name),
          description: `${capitalizeWords(name)} ${inputType}`,
          selector: `input[name="${kebabCase(name)}"]`,
          testId: `${kebabCase(name)}-input`
        });
      }
    }
  });

  // Common form fields
  const commonInputs = [
    { name: 'Search', type: 'search' },
    { name: 'Filter', type: 'text' },
    { name: 'Name', type: 'text' },
    { name: 'Description', type: 'textarea' },
    { name: 'RPN', type: 'number' },
    { name: 'Severity', type: 'number' },
    { name: 'Occurrence', type: 'number' },
    { name: 'Detection', type: 'number' },
  ];

  commonInputs.forEach(({ name, type }) => {
    if (content.toLowerCase().includes(name.toLowerCase())) {
      inputs.push({
        type,
        name,
        description: `${name} ${type}`,
        selector: `${type === 'textarea' ? 'textarea' : 'input'}[name="${kebabCase(name)}"]`,
        testId: `${kebabCase(name)}-input`
      });
    }
  });

  return inputs;
}

/**
 * Extract chart/visualization elements
 */
function extractCharts(content) {
  const charts = [];
  const patterns = [
    /(\w+)\s+(?:chart|graph|visualization|diagram)/gi,
    /(?:chart|graph)\s+(?:of|for|showing)\s+(\w+)/gi,
    /D3\.js\s+(\w+)/gi,
    /SVG\s+(\w+)/gi,
  ];

  patterns.forEach(pattern => {
    const matches = content.matchAll(pattern);
    for (const match of matches) {
      const name = match[1];
      if (name && name.length > 2 && !isCommonWord(name)) {
        charts.push({
          type: 'chart',
          name: capitalizeWords(name),
          description: `${capitalizeWords(name)} chart/visualization`,
          selector: `svg[data-chart="${kebabCase(name)}"], canvas[data-chart="${kebabCase(name)}"]`,
          testId: `${kebabCase(name)}-chart`
        });
      }
    }
  });

  // Common chart types
  const commonCharts = ['Risk Matrix', 'Pareto', 'Fishbone', 'Sankey', 'Trend', 'Heatmap', 'Bar Chart', 'Line Chart'];
  commonCharts.forEach(chartName => {
    if (content.toLowerCase().includes(chartName.toLowerCase())) {
      charts.push({
        type: 'chart',
        name: chartName,
        description: `${chartName} visualization`,
        selector: `svg[data-chart="${kebabCase(chartName)}"], #${kebabCase(chartName)}-svg`,
        testId: `${kebabCase(chartName)}-chart`
      });
    }
  });

  return charts;
}

/**
 * Extract card/widget elements
 */
function extractCards(content) {
  const cards = [];
  const patterns = [
    /(\w+)\s+card/gi,
    /KPI\s+(?:card\s+)?(?:for\s+)?(\w+)/gi,
    /metric\s+(?:card\s+)?(?:for\s+)?(\w+)/gi,
  ];

  patterns.forEach(pattern => {
    const matches = content.matchAll(pattern);
    for (const match of matches) {
      const name = match[1];
      if (name && name.length > 2 && !isCommonWord(name)) {
        cards.push({
          type: 'card',
          name: capitalizeWords(name),
          description: `${capitalizeWords(name)} card/widget`,
          selector: `.card[data-card="${kebabCase(name)}"], [data-testid="${kebabCase(name)}-card"]`,
          testId: `${kebabCase(name)}-card`
        });
      }
    }
  });

  // KPI cards
  if (content.toLowerCase().includes('kpi')) {
    const kpiTypes = ['Total', 'High Risk', 'Critical', 'Average RPN', 'Components'];
    kpiTypes.forEach(kpiName => {
      cards.push({
        type: 'card',
        name: `KPI: ${kpiName}`,
        description: `${kpiName} KPI card`,
        selector: `[data-testid="kpi-${kebabCase(kpiName)}"]`,
        testId: `kpi-${kebabCase(kpiName)}`
      });
    });
  }

  return cards;
}

/**
 * Extract table/grid elements
 */
function extractTables(content) {
  const tables = [];

  if (content.match(/grid|table|list|data\s+table/i)) {
    tables.push({
      type: 'grid',
      name: 'Data Grid',
      description: 'Main data grid/table',
      selector: '.ag-root-wrapper, [role="grid"], table',
      testId: 'data-grid'
    });
  }

  return tables;
}

/**
 * Extract modal/dialog elements
 */
function extractModals(content) {
  const modals = [];
  const patterns = [
    /(\w+)\s+(?:modal|dialog|popup)/gi,
    /(?:open|show|display)\s+(?:a\s+)?(?:modal|dialog)\s+(?:for|to)\s+(\w+)/gi,
  ];

  patterns.forEach(pattern => {
    const matches = content.matchAll(pattern);
    for (const match of matches) {
      const name = match[1];
      if (name && name.length > 2 && !isCommonWord(name)) {
        modals.push({
          type: 'modal',
          name: capitalizeWords(name),
          description: `${capitalizeWords(name)} modal/dialog`,
          selector: `[role="dialog"][data-modal="${kebabCase(name)}"]`,
          testId: `${kebabCase(name)}-modal`
        });
      }
    }
  });

  return modals;
}

/**
 * Extract navigation elements
 */
function extractNavigationElements(content) {
  const nav = [];

  if (content.match(/navigation|nav bar|menu/i)) {
    nav.push({
      type: 'navigation',
      name: 'Navigation Bar',
      description: 'Main navigation bar',
      selector: 'nav, [role="navigation"]',
      testId: 'main-nav'
    });
  }

  return nav;
}

/**
 * Extract data display elements
 */
function extractDataDisplays(content) {
  const displays = [];

  // Look for specific data displays mentioned
  const patterns = [
    /displays?\s+(\w+)/gi,
    /shows?\s+(\w+)/gi,
    /(\w+)\s+(?:value|count|total|sum)/gi,
  ];

  patterns.forEach(pattern => {
    const matches = content.matchAll(pattern);
    for (const match of matches) {
      const name = match[1];
      if (name && name.length > 3 && !isCommonWord(name) && !['data', 'the', 'all', 'this'].includes(name.toLowerCase())) {
        displays.push({
          type: 'display',
          name: capitalizeWords(name),
          description: `${capitalizeWords(name)} display/value`,
          selector: `[data-testid="${kebabCase(name)}-value"]`,
          testId: `${kebabCase(name)}-value`
        });
      }
    }
  });

  return displays;
}

/**
 * Determine input type from name and context
 */
function determineInputType(name, content) {
  const lowerName = name.toLowerCase();

  if (lowerName.includes('search')) return 'search';
  if (lowerName.includes('email')) return 'email';
  if (lowerName.includes('password')) return 'password';
  if (lowerName.includes('number') || lowerName.includes('rpn') || lowerName.includes('count')) return 'number';
  if (lowerName.includes('date')) return 'date';
  if (lowerName.includes('slider') || lowerName.includes('range')) return 'range';
  if (lowerName.includes('dropdown') || lowerName.includes('select')) return 'select';
  if (lowerName.includes('description') || lowerName.includes('comment') || lowerName.includes('note')) return 'textarea';

  return 'text'; // Default
}

/**
 * Remove duplicate elements
 */
function deduplicateElements(elements) {
  const seen = new Set();
  const unique = [];

  elements.forEach(element => {
    const key = `${element.type}-${element.name.toLowerCase()}`;
    if (!seen.has(key)) {
      seen.add(key);
      unique.push(element);
    }
  });

  return unique;
}

/**
 * Check if word is too common to be a UI element name
 */
function isCommonWord(word) {
  const commonWords = [
    'the', 'and', 'for', 'with', 'from', 'that', 'this', 'have', 'has',
    'are', 'can', 'will', 'when', 'where', 'how', 'what', 'user', 'system',
    'page', 'data', 'item', 'all', 'new', 'old', 'get', 'set', 'use'
  ];

  return commonWords.includes(word.toLowerCase());
}

/**
 * Capitalize words
 */
function capitalizeWords(str) {
  return str
    .split(/[\s-_]+/)
    .map(word => word.charAt(0).toUpperCase() + word.slice(1).toLowerCase())
    .join(' ');
}

/**
 * Convert to kebab-case
 */
function kebabCase(str) {
  return str
    .replace(/([a-z])([A-Z])/g, '$1-$2')
    .replace(/[\s_]+/g, '-')
    .toLowerCase();
}
