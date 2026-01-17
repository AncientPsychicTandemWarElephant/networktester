/**
 * scenario-parser.js
 * Parses test-scenarios.md files to extract structured scenario data
 */

import { readFileSync } from 'fs';

/**
 * Parse test-scenarios.md file
 * @param {string} scenariosPath - Path to test-scenarios.md file
 * @returns {Array} Array of scenario objects
 */
export function parseTestScenarios(scenariosPath) {
  const content = readFileSync(scenariosPath, 'utf-8');
  const scenarios = [];

  // Split by scenario headers
  const scenarioBlocks = content.split(/^### Scenario \d+:/gm).slice(1);

  scenarioBlocks.forEach((block, index) => {
    const scenario = parseScenarioBlock(block, index + 1);
    if (scenario) {
      scenarios.push(scenario);
    }
  });

  return scenarios;
}

/**
 * Parse individual scenario block
 */
function parseScenarioBlock(block, scenarioNumber) {
  const lines = block.split('\n');

  // Extract title from first line
  const title = lines[0].trim();

  const scenario = {
    number: scenarioNumber,
    title,
    id: null,
    source: null,
    priority: null,
    category: null,
    element: null,
    interaction: null,
    testType: null,
    testFile: null,
    tags: [],
    given: null,
    when: null,
    then: [],
    status: 'Not Started'
  };

  let currentSection = null;

  for (const line of lines) {
    const trimmed = line.trim();

    // Extract metadata
    if (trimmed.startsWith('**Scenario ID:**')) {
      scenario.id = extractValue(trimmed);
    } else if (trimmed.startsWith('**Source:**')) {
      scenario.source = extractValue(trimmed);
    } else if (trimmed.startsWith('**Priority:**')) {
      scenario.priority = extractValue(trimmed);
    } else if (trimmed.startsWith('**Category:**')) {
      scenario.category = extractValue(trimmed);
    } else if (trimmed.startsWith('**Element:**')) {
      scenario.element = extractValue(trimmed);
    } else if (trimmed.startsWith('**Interaction:**')) {
      scenario.interaction = extractValue(trimmed);
    } else if (trimmed.startsWith('**Test Type:**')) {
      scenario.testType = extractValue(trimmed);
    } else if (trimmed.startsWith('**Test File:**')) {
      scenario.testFile = extractValue(trimmed);
    } else if (trimmed.startsWith('**Tags:**')) {
      scenario.tags = extractValue(trimmed).split(',').map(t => t.trim());
    } else if (trimmed.startsWith('**Implementation Status:**')) {
      scenario.status = extractValue(trimmed).replace(/⏳|✅|❌/g, '').trim();
    }

    // Extract Given/When/Then sections
    if (trimmed.startsWith('**Given:**')) {
      currentSection = 'given';
      scenario.given = extractValue(trimmed) || '';
    } else if (trimmed.startsWith('**When:**')) {
      currentSection = 'when';
      scenario.when = extractValue(trimmed) || '';
    } else if (trimmed.startsWith('**Then:**')) {
      currentSection = 'then';
      const thenValue = extractValue(trimmed);
      if (thenValue) {
        scenario.then.push(thenValue);
      }
    } else if (currentSection && trimmed.startsWith('- [ ]')) {
      // Extract checklist items
      const item = trimmed.replace(/^- \[ \]/, '').trim();
      if (currentSection === 'then') {
        scenario.then.push(item);
      } else if (currentSection === 'given') {
        scenario.given += ' ' + item;
      } else if (currentSection === 'when') {
        scenario.when += ' ' + item;
      }
    }
  }

  // Only return scenarios with basic required fields
  if (scenario.id && scenario.priority) {
    return scenario;
  }

  return null;
}

/**
 * Extract value from metadata line
 * Example: "**Source:** Acceptance Criteria" -> "Acceptance Criteria"
 */
function extractValue(line) {
  const match = line.match(/\*\*[^*]+\*\*\s*(.+)/);
  return match ? match[1].trim() : null;
}

/**
 * Group scenarios by priority
 */
export function groupScenariosByPriority(scenarios) {
  const grouped = {
    P0: [],
    P1: [],
    P2: [],
    P3: []
  };

  scenarios.forEach(scenario => {
    const priority = scenario.priority || 'P2';
    if (grouped[priority]) {
      grouped[priority].push(scenario);
    }
  });

  return grouped;
}

/**
 * Get scenario statistics
 */
export function getScenarioStats(scenarios) {
  const stats = {
    total: scenarios.length,
    byPriority: {},
    bySource: {},
    byType: {}
  };

  scenarios.forEach(scenario => {
    // Count by priority
    const priority = scenario.priority || 'Unknown';
    stats.byPriority[priority] = (stats.byPriority[priority] || 0) + 1;

    // Count by source
    const source = scenario.source || 'Unknown';
    stats.bySource[source] = (stats.bySource[source] || 0) + 1;

    // Count by test type
    const type = scenario.testType || 'Unknown';
    stats.byType[type] = (stats.byType[type] || 0) + 1;
  });

  return stats;
}
