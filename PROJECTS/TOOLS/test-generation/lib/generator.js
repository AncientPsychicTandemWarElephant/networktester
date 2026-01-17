/**
 * generator.js - Generate test scenarios from extracted requirements
 *
 * Converts success criteria and testing tasks into structured
 * Given/When/Then test scenarios with priorities and test file paths.
 */

/**
 * Generate test scenarios from requirements
 * @param {object} requirements - Extracted requirements from plan.md
 * @param {object} userStoryData - Optional user story data from user-story.md
 * @returns {Array} Array of test scenario objects
 */
export function generateTestScenarios(requirements, userStoryData = null) {
  const scenarios = [];

  // Generate scenarios from success criteria
  requirements.successCriteria.forEach((criterion, index) => {
    const scenario = generateScenarioFromCriterion(criterion, index + 1, requirements);
    if (scenario) {
      scenarios.push(scenario);
    }
  });

  // Generate scenarios from testing tasks
  requirements.testingTasks.forEach((task, index) => {
    const scenario = generateScenarioFromTask(task, scenarios.length + 1, requirements);
    if (scenario) {
      scenarios.push(scenario);
    }
  });

  // If user story data is provided, generate additional scenarios
  if (userStoryData) {
    // Generate scenarios from acceptance criteria
    if (userStoryData.acceptanceCriteria && userStoryData.acceptanceCriteria.length > 0) {
      const acScenarios = generateAcceptanceCriteriaScenarios(userStoryData.acceptanceCriteria, scenarios.length, requirements);
      scenarios.push(...acScenarios);
    }

    // Generate scenarios from interaction matrix
    if (userStoryData.interactions && userStoryData.interactions.length > 0) {
      const interactionScenarios = generateInteractionScenarios(userStoryData.interactions, scenarios.length, requirements);
      scenarios.push(...interactionScenarios);
    }

    // Generate scenarios from workflows
    if (userStoryData.workflows && userStoryData.workflows.length > 0) {
      const workflowScenarios = generateWorkflowScenarios(userStoryData.workflows, scenarios.length, requirements);
      scenarios.push(...workflowScenarios);
    }

    // Generate scenarios from edge cases
    if (userStoryData.edgeCases && userStoryData.edgeCases.length > 0) {
      const edgeCaseScenarios = generateEdgeCaseScenarios(userStoryData.edgeCases, scenarios.length, requirements);
      scenarios.push(...edgeCaseScenarios);
    }

    // Generate scenarios from error states
    if (userStoryData.errorStates && userStoryData.errorStates.length > 0) {
      const errorScenarios = generateErrorStateScenarios(userStoryData.errorStates, scenarios.length, requirements);
      scenarios.push(...errorScenarios);
    }
  } else {
    // Ensure we have at least 10 scenarios by generating additional ones
    if (scenarios.length < 10) {
      const additionalScenarios = generateDefaultScenarios(requirements, scenarios.length);
      scenarios.push(...additionalScenarios);
    }
  }

  return scenarios;
}

/**
 * Generate a test scenario from a success criterion
 */
function generateScenarioFromCriterion(criterion, index, requirements) {
  // Parse criterion to extract action and expected result
  const parsed = parseCriterion(criterion);

  if (!parsed) return null;

  const scenario = {
    id: `${getFeaturePrefix(requirements.featureName)}-S${String(index).padStart(3, '0')}`,
    title: parsed.title,
    given: parsed.given,
    when: parsed.when,
    then: parsed.then,
    testType: determineTestType(criterion),
    priority: determinePriority(criterion),
    testFile: suggestTestFile(requirements.featureName, index),
    tags: extractTags(criterion),
  };

  return scenario;
}

/**
 * Generate a test scenario from a testing task
 */
function generateScenarioFromTask(task, index, requirements) {
  const parsed = parseTestingTask(task);

  if (!parsed) return null;

  const scenario = {
    id: `${getFeaturePrefix(requirements.featureName)}-S${String(index).padStart(3, '0')}`,
    title: parsed.title,
    given: parsed.given,
    when: parsed.when,
    then: parsed.then,
    testType: parsed.testType || 'E2E',
    priority: parsed.priority || 'P1',
    testFile: suggestTestFile(requirements.featureName, index),
    tags: parsed.tags || [],
  };

  return scenario;
}

/**
 * Parse success criterion into Given/When/Then
 */
function parseCriterion(criterion) {
  // Common patterns:
  // "Users can create projects" → WHEN user clicks Create, THEN project created
  // "Dashboard loads in < 2s" → WHEN user loads dashboard, THEN loads in < 2s
  // "Export to PDF preserves layout" → WHEN user exports, THEN PDF has correct layout

  const lowerCriterion = criterion.toLowerCase();

  // Pattern 1: "Users can [action]"
  const canMatch = criterion.match(/(?:users?|user|system)\s+(?:can|should|must)\s+(.+)/i);
  if (canMatch) {
    const action = canMatch[1].trim();
    return {
      title: `User ${action}`,
      given: 'User is logged in and on the main page',
      when: `User attempts to ${action}`,
      then: [`Action completes successfully`, `User sees confirmation`],
    };
  }

  // Pattern 2: "[Something] loads/displays/shows"
  const loadMatch = criterion.match(/(.+?)\s+(loads?|displays?|shows?|appears?)\s+(.+)/i);
  if (loadMatch) {
    const subject = loadMatch[1].trim();
    const object = loadMatch[3].trim();
    return {
      title: `${subject} ${loadMatch[2]} ${object}`,
      given: `User navigates to ${subject.toLowerCase()} page`,
      when: 'Page finishes loading',
      then: [`${subject} ${loadMatch[2]} ${object}`, `No errors displayed`],
    };
  }

  // Pattern 3: "Export to [format]"
  const exportMatch = criterion.match(/export\s+to\s+(\w+)/i);
  if (exportMatch) {
    const format = exportMatch[1].toUpperCase();
    return {
      title: `Export to ${format}`,
      given: 'User has data loaded',
      when: `User clicks "Export ${format}" button`,
      then: [`${format} file downloads`, `${format} contains correct data`, `Layout is preserved`],
    };
  }

  // Pattern 4: Performance criteria "< X seconds/ms"
  const perfMatch = criterion.match(/(.+?)\s+(?:in\s+)?<\s*(\d+)\s*(s|ms|seconds?|milliseconds?)/i);
  if (perfMatch) {
    const action = perfMatch[1].trim();
    const time = perfMatch[2];
    const unit = perfMatch[3];
    return {
      title: `${action} within ${time}${unit}`,
      given: 'System is under normal load',
      when: `User performs ${action.toLowerCase()}`,
      then: [`Operation completes in < ${time}${unit}`, `No timeout errors`],
    };
  }

  // Default: Generic conversion
  return {
    title: criterion,
    given: 'User is on the application',
    when: 'User performs the action described in criterion',
    then: [criterion],
  };
}

/**
 * Parse testing task into test scenario
 */
function parseTestingTask(task) {
  const lowerTask = task.toLowerCase();

  // Identify test type from task description
  let testType = 'E2E';
  if (lowerTask.includes('unit test')) testType = 'Unit';
  else if (lowerTask.includes('integration test')) testType = 'Integration';
  else if (lowerTask.includes('e2e') || lowerTask.includes('end-to-end')) testType = 'E2E';
  else if (lowerTask.includes('performance')) testType = 'Performance';
  else if (lowerTask.includes('accessibility')) testType = 'Accessibility';

  // Identify priority
  let priority = 'P1';
  if (lowerTask.includes('critical') || lowerTask.includes('must')) priority = 'P0';
  else if (lowerTask.includes('should')) priority = 'P1';
  else if (lowerTask.includes('nice to have') || lowerTask.includes('optional')) priority = 'P2';

  // Parse action
  const actionMatch = task.match(/test\s+(.+?)(?:\s+for|\s+to|\s+with|$)/i);
  const action = actionMatch ? actionMatch[1].trim() : task;

  return {
    title: `Test ${action}`,
    given: 'Test environment is set up',
    when: `Test runs for ${action}`,
    then: ['Test passes', 'No errors or warnings'],
    testType,
    priority,
    tags: [testType.toLowerCase()],
  };
}

/**
 * Generate default scenarios for common CRUD operations
 */
function generateDefaultScenarios(requirements, startIndex) {
  const scenarios = [];
  const prefix = getFeaturePrefix(requirements.featureName);

  // Default scenario 1: Page loads without errors
  scenarios.push({
    id: `${prefix}-S${String(startIndex + 1).padStart(3, '0')}`,
    title: 'Page loads without errors',
    given: 'User is authenticated',
    when: 'User navigates to the page',
    then: ['Page loads successfully', 'No JavaScript errors in console', 'All UI elements render correctly'],
    testType: 'E2E',
    priority: 'P0',
    testFile: suggestTestFile(requirements.featureName, startIndex + 1),
    tags: ['smoke'],
  });

  // Default scenario 2: Navigation works
  scenarios.push({
    id: `${prefix}-S${String(startIndex + 2).padStart(3, '0')}`,
    title: 'Navigation elements work correctly',
    given: 'User is on the page',
    when: 'User clicks navigation links',
    then: ['Navigation works without errors', 'Active page is highlighted', 'Back button works'],
    testType: 'E2E',
    priority: 'P1',
    testFile: suggestTestFile(requirements.featureName, startIndex + 2),
    tags: ['navigation'],
  });

  // Default scenario 3: Form validation (if forms mentioned)
  if (requirements.features.some(f => f.description.toLowerCase().includes('form'))) {
    scenarios.push({
      id: `${prefix}-S${String(startIndex + 3).padStart(3, '0')}`,
      title: 'Form validation prevents invalid submissions',
      given: 'User is on a form page',
      when: 'User submits invalid data',
      then: ['Validation errors are displayed', 'Form is not submitted', 'Error messages are helpful'],
      testType: 'E2E',
      priority: 'P1',
      testFile: suggestTestFile(requirements.featureName, startIndex + 3),
      tags: ['validation'],
    });
  }

  return scenarios.slice(0, 10 - startIndex); // Don't exceed 10 total
}

/**
 * Determine test type based on criterion keywords
 */
function determineTestType(criterion) {
  const lower = criterion.toLowerCase();

  if (lower.includes('api') || lower.includes('endpoint')) return 'Integration';
  if (lower.includes('calculate') || lower.includes('function')) return 'Unit';
  if (lower.includes('performance') || lower.includes('< ')) return 'Performance';
  if (lower.includes('accessibility') || lower.includes('screen reader')) return 'Accessibility';

  return 'E2E'; // Default to E2E tests
}

/**
 * Determine priority based on criterion keywords
 */
function determinePriority(criterion) {
  const lower = criterion.toLowerCase();

  // P0 (Critical) - Must-have functionality
  if (lower.includes('critical') || lower.includes('must') || lower.includes('required')) return 'P0';
  if (lower.includes('login') || lower.includes('auth') || lower.includes('security')) return 'P0';
  if (lower.includes('data loss') || lower.includes('corruption')) return 'P0';

  // P1 (High) - Core functionality
  if (lower.includes('should') || lower.includes('core') || lower.includes('main')) return 'P1';
  if (lower.includes('create') || lower.includes('update') || lower.includes('delete')) return 'P1';
  if (lower.includes('search') || lower.includes('filter')) return 'P1';

  // P2 (Medium) - Nice-to-have
  if (lower.includes('nice to have') || lower.includes('enhance')) return 'P2';
  if (lower.includes('export') || lower.includes('import')) return 'P2';

  // P3 (Low) - Optional
  if (lower.includes('optional') || lower.includes('future')) return 'P3';

  return 'P1'; // Default to high priority
}

/**
 * Suggest test file path based on feature name
 */
function suggestTestFile(featureName, index) {
  // Convert feature name to kebab-case
  const kebab = featureName
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '');

  // Determine test number (group scenarios into files of ~5)
  const fileNumber = Math.floor((index - 1) / 5) + 1;

  return `packages/frontend/e2e/${String(fileNumber).padStart(2, '0')}-${kebab}.spec.ts`;
}

/**
 * Extract tags from criterion (e.g., #performance, #security)
 */
function extractTags(criterion) {
  const tags = [];
  const lower = criterion.toLowerCase();

  if (lower.includes('performance')) tags.push('performance');
  if (lower.includes('security')) tags.push('security');
  if (lower.includes('accessibility')) tags.push('accessibility');
  if (lower.includes('export') || lower.includes('import')) tags.push('data-exchange');
  if (lower.includes('search')) tags.push('search');
  if (lower.includes('validation')) tags.push('validation');

  return tags;
}

/**
 * Get feature prefix for scenario IDs (e.g., "Risk Dashboard" → "RD")
 */
function getFeaturePrefix(featureName) {
  // Take first letter of each word
  const words = featureName.split(/\s+/);
  const prefix = words
    .map(w => w[0])
    .join('')
    .toUpperCase()
    .slice(0, 4); // Max 4 characters

  return prefix || 'FEAT';
}

/**
 * Generate scenarios from acceptance criteria (from user-story.md)
 */
function generateAcceptanceCriteriaScenarios(acceptanceCriteria, startIndex, requirements) {
  const scenarios = [];

  acceptanceCriteria.forEach((ac, index) => {
    const parsed = parseCriterion(ac.description);

    if (!parsed) return;

    const scenario = {
      id: ac.id,
      title: `${ac.description}`,
      given: parsed.given,
      when: parsed.when,
      then: parsed.then,
      testType: determineTestType(ac.description),
      priority: determinePriority(ac.description),
      testFile: suggestTestFile(requirements.featureName, startIndex + index + 1),
      tags: ['acceptance-criteria', ...extractTags(ac.description)],
      source: 'acceptance-criteria',
    };

    scenarios.push(scenario);
  });

  return scenarios;
}

/**
 * Generate scenarios from interaction matrix
 * This creates one test scenario per interaction
 */
export function generateInteractionScenarios(interactions, startIndex, requirements) {
  const scenarios = [];

  interactions.forEach((interaction, index) => {
    const scenario = {
      id: interaction.id,
      title: `${interaction.element} - ${interaction.interaction}`,
      given: `User is on ${requirements.featureName} page`,
      when: `User performs "${interaction.interaction}" on "${interaction.element}"`,
      then: [
        interaction.expectedBehavior,
        'No console errors or warnings',
        'UI remains responsive',
      ],
      testType: 'E2E',
      priority: interaction.priority,
      testFile: suggestTestFile(requirements.featureName, startIndex + index + 1),
      tags: ['interaction-matrix', interaction.category.toLowerCase()],
      source: 'interaction-matrix',
      category: interaction.category,
      element: interaction.element,
      interaction: interaction.interaction,
    };

    scenarios.push(scenario);
  });

  return scenarios;
}

/**
 * Generate scenarios from workflows
 * Each workflow becomes an end-to-end test scenario
 */
export function generateWorkflowScenarios(workflows, startIndex, requirements) {
  const scenarios = [];

  workflows.forEach((workflow, index) => {
    // Convert steps into Then assertions
    const thenStatements = [
      ...workflow.steps.map(step => `Step ${workflow.steps.indexOf(step) + 1}: ${step}`),
      workflow.expectedOutcome,
      'Workflow completes without errors',
    ];

    const scenario = {
      id: `WF-${String(index + 1).padStart(3, '0')}`,
      title: `Workflow: ${workflow.name}`,
      given: `User wants to ${workflow.goal}`,
      when: 'User follows the complete workflow',
      then: thenStatements,
      testType: 'E2E',
      priority: 'P1',
      testFile: suggestTestFile(requirements.featureName, startIndex + index + 1),
      tags: ['workflow', 'end-to-end'],
      source: 'workflow',
      workflowName: workflow.name,
      steps: workflow.steps,
    };

    scenarios.push(scenario);
  });

  return scenarios;
}

/**
 * Generate scenarios from edge cases
 */
export function generateEdgeCaseScenarios(edgeCases, startIndex, requirements) {
  const scenarios = [];

  edgeCases.forEach((edgeCase, index) => {
    const scenario = {
      id: `EDGE-${String(index + 1).padStart(3, '0')}`,
      title: `Edge Case: ${edgeCase.name}`,
      given: edgeCase.description,
      when: edgeCase.testApproach || 'User triggers edge case condition',
      then: [
        edgeCase.expected || 'System handles edge case gracefully',
        'No errors or crashes',
        'User sees appropriate feedback',
      ],
      testType: 'E2E',
      priority: 'P2',
      testFile: suggestTestFile(requirements.featureName, startIndex + index + 1),
      tags: ['edge-case', 'boundary-testing'],
      source: 'edge-case',
      edgeCaseName: edgeCase.name,
    };

    scenarios.push(scenario);
  });

  return scenarios;
}

/**
 * Generate scenarios from error states
 */
export function generateErrorStateScenarios(errorStates, startIndex, requirements) {
  const scenarios = [];

  errorStates.forEach((errorState, index) => {
    const scenario = {
      id: `ERR-${String(index + 1).padStart(3, '0')}`,
      title: `Error State: ${errorState.name}`,
      given: errorState.description,
      when: errorState.testApproach || 'User triggers error condition',
      then: [
        errorState.expected || 'User sees clear error message',
        'Error is handled gracefully',
        'User can recover or retry',
        'No system crashes or data loss',
      ],
      testType: 'E2E',
      priority: 'P1',
      testFile: suggestTestFile(requirements.featureName, startIndex + index + 1),
      tags: ['error-handling', 'negative-testing'],
      source: 'error-state',
      errorStateName: errorState.name,
    };

    scenarios.push(scenario);
  });

  return scenarios;
}
