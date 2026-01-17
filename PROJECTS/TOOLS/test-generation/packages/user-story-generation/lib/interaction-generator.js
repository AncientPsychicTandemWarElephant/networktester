/**
 * interaction-generator.js - Generate interaction matrix from UI elements
 *
 * Takes UI elements and generates all possible user interactions:
 * - Click, hover, focus for buttons
 * - Type, clear, paste for inputs
 * - Drag, change for sliders
 * - Hover, click for charts
 * - View, scroll for displays
 */

/**
 * Generate interaction matrix from UI elements
 * @param {Array} uiElements - Array of UI element objects from ui-analyzer
 * @returns {Array} Array of interaction objects
 */
export function generateInteractionMatrix(uiElements) {
  const interactions = [];

  uiElements.forEach(element => {
    const elementInteractions = getInteractionsForElement(element);

    elementInteractions.forEach(interaction => {
      interactions.push({
        id: generateInteractionId(interactions.length + 1),
        element: element.name,
        elementType: element.type,
        interaction: interaction.action,
        expectedBehavior: interaction.expectedBehavior,
        testId: element.testId,
        selector: element.selector,
        priority: interaction.priority,
        testStatus: '❌', // Default: not tested
        category: interaction.category
      });
    });
  });

  return interactions;
}

/**
 * Get all possible interactions for a UI element based on its type
 */
function getInteractionsForElement(element) {
  const type = element.type.toLowerCase();
  const name = element.name;

  switch (type) {
    case 'button':
      return getButtonInteractions(name);

    case 'text':
    case 'search':
    case 'email':
    case 'password':
      return getTextInputInteractions(name);

    case 'number':
    case 'range':
      return getNumberInputInteractions(name);

    case 'select':
    case 'dropdown':
      return getSelectInteractions(name);

    case 'textarea':
      return getTextareaInteractions(name);

    case 'chart':
      return getChartInteractions(name);

    case 'card':
      return getCardInteractions(name);

    case 'grid':
    case 'table':
      return getGridInteractions(name);

    case 'modal':
    case 'dialog':
      return getModalInteractions(name);

    case 'navigation':
      return getNavigationInteractions(name);

    case 'display':
      return getDisplayInteractions(name);

    default:
      return getDefaultInteractions(name);
  }
}

/**
 * Button interactions
 */
function getButtonInteractions(name) {
  return [
    {
      action: 'Click',
      expectedBehavior: `${name} action is triggered`,
      priority: 'P1',
      category: 'primary'
    },
    {
      action: 'Hover',
      expectedBehavior: 'Visual feedback displayed (e.g., tooltip, highlight)',
      priority: 'P2',
      category: 'accessibility'
    },
    {
      action: 'Keyboard (Enter/Space)',
      expectedBehavior: `${name} action triggered via keyboard`,
      priority: 'P1',
      category: 'accessibility'
    },
    {
      action: 'Focus',
      expectedBehavior: 'Button receives focus indicator',
      priority: 'P2',
      category: 'accessibility'
    }
  ];
}

/**
 * Text input interactions
 */
function getTextInputInteractions(name) {
  return [
    {
      action: 'Type text',
      expectedBehavior: `${name} field accepts and displays text`,
      priority: 'P1',
      category: 'primary'
    },
    {
      action: 'Clear text',
      expectedBehavior: `${name} field clears successfully`,
      priority: 'P1',
      category: 'primary'
    },
    {
      action: 'Paste text',
      expectedBehavior: `${name} field accepts pasted text`,
      priority: 'P2',
      category: 'edge-case'
    },
    {
      action: 'Focus',
      expectedBehavior: 'Field receives focus and shows cursor',
      priority: 'P2',
      category: 'accessibility'
    },
    {
      action: 'Blur (lose focus)',
      expectedBehavior: 'Field validation triggered on blur',
      priority: 'P2',
      category: 'validation'
    },
    {
      action: 'Enter invalid data',
      expectedBehavior: 'Validation error displayed',
      priority: 'P1',
      category: 'validation'
    }
  ];
}

/**
 * Number/Range input interactions
 */
function getNumberInputInteractions(name) {
  return [
    {
      action: 'Enter number',
      expectedBehavior: `${name} field accepts valid number`,
      priority: 'P1',
      category: 'primary'
    },
    {
      action: 'Drag slider',
      expectedBehavior: `${name} value updates and filters data`,
      priority: 'P1',
      category: 'primary'
    },
    {
      action: 'Keyboard arrows',
      expectedBehavior: `${name} increments/decrements via keyboard`,
      priority: 'P2',
      category: 'accessibility'
    },
    {
      action: 'Enter min/max values',
      expectedBehavior: 'Boundary values handled correctly',
      priority: 'P1',
      category: 'edge-case'
    },
    {
      action: 'Enter out-of-range value',
      expectedBehavior: 'Validation error displayed',
      priority: 'P1',
      category: 'validation'
    }
  ];
}

/**
 * Select/Dropdown interactions
 */
function getSelectInteractions(name) {
  return [
    {
      action: 'Click to open',
      expectedBehavior: `${name} dropdown opens with options`,
      priority: 'P1',
      category: 'primary'
    },
    {
      action: 'Select option',
      expectedBehavior: 'Selected option applied and dropdown closes',
      priority: 'P1',
      category: 'primary'
    },
    {
      action: 'Keyboard navigation',
      expectedBehavior: 'Options navigable via arrow keys',
      priority: 'P2',
      category: 'accessibility'
    },
    {
      action: 'Click outside',
      expectedBehavior: 'Dropdown closes without selecting',
      priority: 'P2',
      category: 'edge-case'
    }
  ];
}

/**
 * Textarea interactions
 */
function getTextareaInteractions(name) {
  return [
    {
      action: 'Type multi-line text',
      expectedBehavior: `${name} field accepts multi-line text`,
      priority: 'P1',
      category: 'primary'
    },
    {
      action: 'Paste formatted text',
      expectedBehavior: 'Text pasted and formatting handled',
      priority: 'P2',
      category: 'edge-case'
    },
    {
      action: 'Resize textarea',
      expectedBehavior: 'Textarea resizes if resizable',
      priority: 'P3',
      category: 'usability'
    },
    {
      action: 'Enter max length text',
      expectedBehavior: 'Character limit enforced',
      priority: 'P2',
      category: 'validation'
    }
  ];
}

/**
 * Chart/Visualization interactions
 */
function getChartInteractions(name) {
  return [
    {
      action: 'View chart',
      expectedBehavior: `${name} chart renders with correct data`,
      priority: 'P1',
      category: 'primary'
    },
    {
      action: 'Hover data point',
      expectedBehavior: 'Tooltip displays data point details',
      priority: 'P1',
      category: 'primary'
    },
    {
      action: 'Click data point',
      expectedBehavior: 'Data point action triggered (e.g., opens modal, filters)',
      priority: 'P2',
      category: 'primary'
    },
    {
      action: 'Zoom/Pan',
      expectedBehavior: 'Chart zooms/pans smoothly if supported',
      priority: 'P2',
      category: 'usability'
    },
    {
      action: 'View with empty data',
      expectedBehavior: 'Empty state message displayed',
      priority: 'P1',
      category: 'edge-case'
    }
  ];
}

/**
 * Card/Widget interactions
 */
function getCardInteractions(name) {
  return [
    {
      action: 'View card',
      expectedBehavior: `${name} card displays with correct data`,
      priority: 'P1',
      category: 'primary'
    },
    {
      action: 'Click card',
      expectedBehavior: 'Card action triggered (e.g., opens details, filters)',
      priority: 'P1',
      category: 'primary'
    },
    {
      action: 'Hover card',
      expectedBehavior: 'Visual feedback or tooltip displayed',
      priority: 'P2',
      category: 'usability'
    }
  ];
}

/**
 * Grid/Table interactions
 */
function getGridInteractions(name) {
  return [
    {
      action: 'View grid',
      expectedBehavior: `${name} displays with correct data`,
      priority: 'P1',
      category: 'primary'
    },
    {
      action: 'Sort column',
      expectedBehavior: 'Data sorts by selected column',
      priority: 'P1',
      category: 'primary'
    },
    {
      action: 'Filter data',
      expectedBehavior: 'Grid filters to show matching rows',
      priority: 'P1',
      category: 'primary'
    },
    {
      action: 'Click row',
      expectedBehavior: 'Row action triggered (e.g., opens details)',
      priority: 'P2',
      category: 'primary'
    },
    {
      action: 'Pagination',
      expectedBehavior: 'Next/previous page loads correctly',
      priority: 'P1',
      category: 'primary'
    },
    {
      action: 'View empty state',
      expectedBehavior: 'Empty state message displayed',
      priority: 'P1',
      category: 'edge-case'
    }
  ];
}

/**
 * Modal/Dialog interactions
 */
function getModalInteractions(name) {
  return [
    {
      action: 'Open modal',
      expectedBehavior: `${name} modal opens and displays content`,
      priority: 'P1',
      category: 'primary'
    },
    {
      action: 'Close modal (X button)',
      expectedBehavior: 'Modal closes without saving',
      priority: 'P1',
      category: 'primary'
    },
    {
      action: 'Close modal (Escape key)',
      expectedBehavior: 'Modal closes via keyboard',
      priority: 'P2',
      category: 'accessibility'
    },
    {
      action: 'Click outside modal',
      expectedBehavior: 'Modal closes or stays open (based on design)',
      priority: 'P2',
      category: 'usability'
    },
    {
      action: 'Submit modal form',
      expectedBehavior: 'Form submits and modal closes',
      priority: 'P1',
      category: 'primary'
    }
  ];
}

/**
 * Navigation interactions
 */
function getNavigationInteractions(name) {
  return [
    {
      action: 'View navigation',
      expectedBehavior: `${name} displays with all menu items`,
      priority: 'P1',
      category: 'primary'
    },
    {
      action: 'Click menu item',
      expectedBehavior: 'Navigates to correct page',
      priority: 'P1',
      category: 'primary'
    },
    {
      action: 'Keyboard navigation',
      expectedBehavior: 'Menu items navigable via Tab/Arrow keys',
      priority: 'P2',
      category: 'accessibility'
    }
  ];
}

/**
 * Display/Value interactions
 */
function getDisplayInteractions(name) {
  return [
    {
      action: 'View value',
      expectedBehavior: `${name} displays correct value`,
      priority: 'P1',
      category: 'primary'
    },
    {
      action: 'Verify data updates',
      expectedBehavior: `${name} updates when data changes`,
      priority: 'P1',
      category: 'primary'
    }
  ];
}

/**
 * Default interactions for unknown element types
 */
function getDefaultInteractions(name) {
  return [
    {
      action: 'View element',
      expectedBehavior: `${name} displays correctly`,
      priority: 'P1',
      category: 'primary'
    },
    {
      action: 'Interact with element',
      expectedBehavior: 'Element responds to user interaction',
      priority: 'P2',
      category: 'primary'
    }
  ];
}

/**
 * Generate interaction ID (IM-001, IM-002, etc.)
 */
function generateInteractionId(index) {
  return `IM-${String(index).padStart(3, '0')}`;
}

/**
 * Group interactions by category for reporting
 */
export function groupInteractionsByCategory(interactions) {
  const grouped = {
    primary: [],
    accessibility: [],
    validation: [],
    'edge-case': [],
    usability: []
  };

  interactions.forEach(interaction => {
    const category = interaction.category || 'primary';
    if (grouped[category]) {
      grouped[category].push(interaction);
    }
  });

  return grouped;
}

/**
 * Get interaction statistics
 */
export function getInteractionStats(interactions) {
  const stats = {
    total: interactions.length,
    byPriority: {
      P1: interactions.filter(i => i.priority === 'P1').length,
      P2: interactions.filter(i => i.priority === 'P2').length,
      P3: interactions.filter(i => i.priority === 'P3').length
    },
    byCategory: {
      primary: interactions.filter(i => i.category === 'primary').length,
      accessibility: interactions.filter(i => i.category === 'accessibility').length,
      validation: interactions.filter(i => i.category === 'validation').length,
      'edge-case': interactions.filter(i => i.category === 'edge-case').length,
      usability: interactions.filter(i => i.category === 'usability').length
    },
    tested: interactions.filter(i => i.testStatus === '✅').length,
    untested: interactions.filter(i => i.testStatus === '❌').length
  };

  stats.coverage = stats.total > 0
    ? Math.round((stats.tested / stats.total) * 100)
    : 0;

  return stats;
}
