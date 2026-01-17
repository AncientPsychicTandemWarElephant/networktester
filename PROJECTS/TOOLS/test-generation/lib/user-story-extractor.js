/**
 * user-story-extractor.js - Extract structured data from user-story.md files
 *
 * Extracts:
 * - User story (As a/I want/So that)
 * - Acceptance criteria
 * - Interaction matrix table (all UI element interactions)
 * - Workflows (multi-step user tasks)
 * - Edge cases
 * - Error states
 */

import { readFileSync, existsSync } from 'fs';

/**
 * Extract structured data from user-story.md
 * @param {string} userStoryPath - Path to user-story.md file
 * @returns {object|null} Extracted user story data, or null if file doesn't exist
 */
export function extractUserStory(userStoryPath) {
  // Check if file exists
  if (!existsSync(userStoryPath)) {
    return null;
  }

  const content = readFileSync(userStoryPath, 'utf-8');

  return {
    userStory: extractUserStorySection(content),
    acceptanceCriteria: extractAcceptanceCriteria(content),
    interactions: extractInteractionMatrix(content),
    workflows: extractWorkflows(content),
    edgeCases: extractEdgeCases(content),
    errorStates: extractErrorStates(content),
    dataValidation: extractDataValidation(content),
    metadata: extractMetadata(content),
  };
}

/**
 * Extract user story (As a/I want/So that)
 */
function extractUserStorySection(content) {
  const section = content.match(/## User Story[\s\S]+?(?=##|$)/);
  if (!section) return null;

  const text = section[0];

  const roleMatch = text.match(/\*\*As a\*\*\s+(.+?)(?:,|\n)/i);
  const goalMatch = text.match(/\*\*I want to\*\*\s+(.+?)(?:,|\n)/i);
  const benefitMatch = text.match(/\*\*So that\*\*\s+(.+?)(?:\n|$)/i);

  return {
    role: roleMatch ? roleMatch[1].trim() : 'User',
    goal: goalMatch ? goalMatch[1].trim() : '',
    benefit: benefitMatch ? benefitMatch[1].trim() : '',
  };
}

/**
 * Extract acceptance criteria
 */
function extractAcceptanceCriteria(content) {
  const criteria = [];
  const section = content.match(/## Acceptance Criteria[\s\S]+?(?=##|$)/);

  if (!section) return criteria;

  const lines = section[0].split('\n');

  for (const line of lines) {
    // Match: - [ ] **AC1:** Description
    const match = line.match(/^-\s+\[\s*[xX ]?\s*\]\s+\*\*AC(\d+):\*\*\s+(.+)/);
    if (match) {
      criteria.push({
        id: `AC${match[1]}`,
        description: match[2].trim(),
        checked: line.includes('[x]') || line.includes('[X]'),
      });
    }
  }

  return criteria;
}

/**
 * Extract interaction matrix table
 * This is the key function that parses the markdown table of interactions
 */
function extractInteractionMatrix(content) {
  const interactions = [];
  const section = content.match(/### Interaction Matrix Table[\s\S]+?(?=###|##|$)/);

  if (!section) return interactions;

  const lines = section[0].split('\n');
  let inTable = false;

  for (const line of lines) {
    // Skip header and separator rows
    if (line.includes('| ID |') || line.includes('|---|') || line.includes('|----|')) {
      inTable = true;
      continue;
    }

    if (!inTable || !line.trim().startsWith('|')) continue;

    // Parse table row: | IM-001 | Export | Click | Export action is triggered | P1 | ❌ |
    const parts = line.split('|').map(p => p.trim()).filter(p => p);

    if (parts.length >= 5) {
      const [id, element, interaction, expectedBehavior, priority, status] = parts;

      // Determine category based on interaction type
      const category = categorizeInteraction(interaction, expectedBehavior);

      interactions.push({
        id,
        element,
        interaction,
        expectedBehavior,
        priority: priority || 'P1',
        status: status || '❌',
        category,
      });
    }
  }

  return interactions;
}

/**
 * Categorize interaction based on type and behavior
 */
function categorizeInteraction(interaction, expectedBehavior) {
  const lower = (interaction + ' ' + expectedBehavior).toLowerCase();

  // Primary interactions - core functionality
  if (lower.includes('click') && !lower.includes('outside')) return 'Primary';
  if (lower.includes('type text') || lower.includes('enter number')) return 'Primary';
  if (lower.includes('view') || lower.includes('display')) return 'Primary';
  if (lower.includes('drag slider')) return 'Primary';
  if (lower.includes('submit')) return 'Primary';
  if (lower.includes('open modal')) return 'Primary';
  if (lower.includes('sort') || lower.includes('filter data')) return 'Primary';

  // Accessibility interactions
  if (lower.includes('keyboard') || lower.includes('enter/space')) return 'Accessibility';
  if (lower.includes('focus')) return 'Accessibility';
  if (lower.includes('escape key')) return 'Accessibility';
  if (lower.includes('arrow')) return 'Accessibility';

  // Validation interactions
  if (lower.includes('blur') || lower.includes('lose focus')) return 'Validation';
  if (lower.includes('invalid') || lower.includes('validation error')) return 'Validation';
  if (lower.includes('out-of-range')) return 'Validation';
  if (lower.includes('max length') || lower.includes('character limit')) return 'Validation';

  // Edge case interactions
  if (lower.includes('paste')) return 'Edge-case';
  if (lower.includes('empty')) return 'Edge-case';
  if (lower.includes('min/max') || lower.includes('boundary')) return 'Edge-case';
  if (lower.includes('large data') || lower.includes('1000+')) return 'Edge-case';

  // Usability interactions
  if (lower.includes('hover') && !lower.includes('data point')) return 'Usability';
  if (lower.includes('resize')) return 'Usability';
  if (lower.includes('zoom') || lower.includes('pan')) return 'Usability';
  if (lower.includes('click outside')) return 'Usability';

  return 'Primary'; // Default category
}

/**
 * Extract workflows from user story
 */
function extractWorkflows(content) {
  const workflows = [];
  const section = content.match(/## User Workflows[\s\S]+?(?=##|$)/);

  if (!section) return workflows;

  // Match workflow sections: ### Workflow 1: [Name]
  const workflowMatches = section[0].matchAll(/###\s+Workflow\s+\d+:\s+(.+?)[\s\S]+?\*\*Goal:\*\*\s+(.+?)[\s\S]+?\*\*Steps:\*\*([\s\S]+?)\*\*Expected Outcome:\*\*\s+(.+?)(?:\*\*Related Interactions:\*\*\s+(.+?))?(?=###|##|$)/g);

  for (const match of workflowMatches) {
    const [, name, goal, stepsText, outcome, relatedInteractions] = match;

    // Parse steps
    const steps = [];
    const stepLines = stepsText.split('\n');
    for (const line of stepLines) {
      const stepMatch = line.match(/^\d+\.\s+(.+)/);
      if (stepMatch) {
        steps.push(stepMatch[1].trim());
      }
    }

    // Skip TODO placeholder workflows
    if (name.includes('[') || goal.includes('[')) continue;

    workflows.push({
      name: name.trim(),
      goal: goal.trim(),
      steps,
      expectedOutcome: outcome.trim(),
      relatedInteractions: relatedInteractions ? relatedInteractions.split(',').map(s => s.trim()) : [],
    });
  }

  return workflows;
}

/**
 * Extract edge cases
 */
function extractEdgeCases(content) {
  const edgeCases = [];
  const section = content.match(/## Edge Cases[\s\S]+?(?=##|$)/);

  if (!section) return edgeCases;

  const text = section[0];

  // Match edge case items: - [ ] **Name:** Description
  const matches = text.matchAll(/^-\s+\[\s*[xX ]?\s*\]\s+\*\*(.+?):\*\*\s+(.+?)(?:\n\s+-\s+Expected:\s+(.+?))?(?:\n\s+-\s+Test:\s+(.+?))?/gm);

  for (const match of matches) {
    const [, name, description, expected, test] = match;

    edgeCases.push({
      name: name.trim(),
      description: description.trim(),
      expected: expected ? expected.trim() : '',
      testApproach: test ? test.trim() : '',
    });
  }

  return edgeCases;
}

/**
 * Extract error states
 */
function extractErrorStates(content) {
  const errorStates = [];
  const section = content.match(/## Error States[\s\S]+?(?=##|$)/);

  if (!section) return errorStates;

  const text = section[0];

  // Match error state items: - [ ] **Name:** Description
  const matches = text.matchAll(/^-\s+\[\s*[xX ]?\s*\]\s+\*\*(.+?):\*\*\s+(.+?)(?:\n\s+-\s+Expected:\s+(.+?))?(?:\n\s+-\s+Test:\s+(.+?))?/gm);

  for (const match of matches) {
    const [, name, description, expected, test] = match;

    errorStates.push({
      name: name.trim(),
      description: description.trim(),
      expected: expected ? expected.trim() : '',
      testApproach: test ? test.trim() : '',
    });
  }

  return errorStates;
}

/**
 * Extract data validation requirements
 */
function extractDataValidation(content) {
  const validation = {
    rules: [],
    inputValidation: [],
    businessLogic: [],
    displayValidation: [],
  };

  const section = content.match(/## Data Validation Requirements[\s\S]+?(?=##|$)/);

  if (!section) return validation;

  const text = section[0];

  // Extract validation rules from checkbox items
  const matches = text.matchAll(/^-\s+\[\s*[xX ]?\s*\]\s+\*\*(.+?):\*\*\s+(.+)/gm);

  for (const match of matches) {
    const [, name, description] = match;
    validation.rules.push({
      name: name.trim(),
      description: description.trim(),
    });
  }

  return validation;
}

/**
 * Extract metadata from user story header
 */
function extractMetadata(content) {
  const metadata = {};

  const idMatch = content.match(/\*\*Story ID:\*\*\s+(.+)/);
  const priorityMatch = content.match(/\*\*Priority:\*\*\s+(.+)/);
  const statusMatch = content.match(/\*\*Status:\*\*\s+(.+)/);
  const createdMatch = content.match(/\*\*Created:\*\*\s+(.+)/);

  if (idMatch) metadata.storyId = idMatch[1].trim();
  if (priorityMatch) metadata.priority = priorityMatch[1].trim();
  if (statusMatch) metadata.status = statusMatch[1].trim();
  if (createdMatch) metadata.created = createdMatch[1].trim();

  return metadata;
}

/**
 * Get interaction statistics
 */
export function getInteractionStats(interactions) {
  const stats = {
    total: interactions.length,
    byPriority: {},
    byCategory: {},
    tested: 0,
    untested: 0,
  };

  for (const interaction of interactions) {
    // Count by priority
    stats.byPriority[interaction.priority] = (stats.byPriority[interaction.priority] || 0) + 1;

    // Count by category
    stats.byCategory[interaction.category] = (stats.byCategory[interaction.category] || 0) + 1;

    // Count test status
    if (interaction.status === '✅') {
      stats.tested++;
    } else {
      stats.untested++;
    }
  }

  return stats;
}
