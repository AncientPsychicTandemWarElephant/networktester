/**
 * extractor.js - Extract test requirements from plan.md and context.md
 *
 * Extracts:
 * - Phase 4: Testing & Polish section
 * - Success criteria
 * - Features from executive summary
 * - Data models from context.md
 */

/**
 * Extract test requirements from plan.md
 * @param {string} planContent - Content of plan.md
 * @param {string} contextContent - Content of context.md (optional)
 * @returns {object} Extracted requirements
 */
export function extractTestRequirements(planContent, contextContent = '') {
  const requirements = {
    featureName: extractFeatureName(planContent),
    features: extractFeatures(planContent),
    successCriteria: extractSuccessCriteria(planContent),
    testingTasks: extractTestingTasks(planContent),
    dataModels: extractDataModels(contextContent),
    apis: extractAPIs(contextContent),
    testingPhase: extractTestingPhase(planContent),
  };

  return requirements;
}

/**
 * Extract feature name from plan.md title
 */
function extractFeatureName(planContent) {
  const match = planContent.match(/^#\s+(.+?)(?:\s+-\s+Plan)?$/m);
  return match ? match[1].trim() : 'Unknown Feature';
}

/**
 * Extract features from Executive Summary or Implementation Phases
 */
function extractFeatures(planContent) {
  const features = [];

  // Try to extract from bullet lists in executive summary
  const lines = planContent.split('\n');
  let inSummary = false;

  for (const line of lines) {
    if (line.match(/##\s+Executive Summary/i)) {
      inSummary = true;
      continue;
    }

    if (inSummary && line.match(/^##\s+/)) {
      break; // End of summary section
    }

    if (inSummary) {
      // Match bullet points with feature descriptions
      const featureMatch = line.match(/^[-*]\s+\*\*(.+?)\*\*:?\s*(.+)/);
      if (featureMatch) {
        features.push({
          id: `F${features.length + 1}`,
          name: featureMatch[1].trim(),
          description: featureMatch[2].trim(),
        });
      }
    }
  }

  // If no features found in summary, try extracting from headers
  if (features.length === 0) {
    const headerMatches = planContent.matchAll(/###\s+(.+?)$/gm);
    for (const match of headerMatches) {
      const name = match[1].trim();
      if (!name.match(/Phase \d+|Testing|Success Criteria|Technical/i)) {
        features.push({
          id: `F${features.length + 1}`,
          name,
          description: '',
        });
      }
    }
  }

  return features;
}

/**
 * Extract success criteria checklist items
 */
function extractSuccessCriteria(planContent) {
  const criteria = [];

  // Find "Success Criteria" section
  const criteriaMatch = planContent.match(/##\s+Success Criteria([\s\S]+?)(?=##|$)/);

  if (criteriaMatch) {
    const section = criteriaMatch[1];
    const lines = section.split('\n');

    for (const line of lines) {
      // Match checkbox items: - [ ] or - [x] or -
      const match = line.match(/^[-*]\s+(?:\[[ xX]\]\s+)?(.+)/);
      if (match) {
        const criterion = match[1].trim();
        if (criterion.length > 10) { // Filter out too-short lines
          criteria.push(criterion);
        }
      }
    }
  }

  return criteria;
}

/**
 * Extract testing tasks from Phase 4: Testing section
 */
function extractTestingTasks(planContent) {
  const tasks = [];

  // Find "Phase 4: Testing" or "Testing & Polish" section
  const testingMatch = planContent.match(/##\s+Phase 4:?\s*Testing[\s\S]+?(?=##|$)/i);

  if (testingMatch) {
    const section = testingMatch[0];
    const lines = section.split('\n');

    for (const line of lines) {
      // Match task items
      const match = line.match(/^[-*]\s+(?:\[[ xX]\]\s+)?(.+)/);
      if (match) {
        const task = match[1].trim();
        if (task.length > 10) {
          tasks.push(task);
        }
      }
    }
  }

  return tasks;
}

/**
 * Extract testing phase details (coverage target, frameworks, etc.)
 */
function extractTestingPhase(planContent) {
  const testingPhase = {
    coverageTarget: '85%', // Default
    frameworks: ['Playwright'], // Default
    duration: '',
  };

  const testingMatch = planContent.match(/##\s+Phase 4:?\s*Testing[\s\S]+?(?=##|$)/i);

  if (testingMatch) {
    const section = testingMatch[0];

    // Extract coverage target (e.g., "85%+ coverage" or "90% test coverage")
    const coverageMatch = section.match(/(\d+)%\+?\s+(?:test\s+)?coverage/i);
    if (coverageMatch) {
      testingPhase.coverageTarget = `${coverageMatch[1]}%`;
    }

    // Extract duration
    const durationMatch = section.match(/\((\d+-?\d*\s*hours?)\)/);
    if (durationMatch) {
      testingPhase.duration = durationMatch[1];
    }

    // Extract frameworks (Playwright, Jest, Vitest, etc.)
    if (section.match(/playwright/i)) testingPhase.frameworks.push('Playwright');
    if (section.match(/jest/i) && !testingPhase.frameworks.includes('Jest')) testingPhase.frameworks.push('Jest');
    if (section.match(/vitest/i)) testingPhase.frameworks.push('Vitest');
    if (section.match(/cypress/i)) testingPhase.frameworks.push('Cypress');
  }

  return testingPhase;
}

/**
 * Extract data models from context.md
 */
function extractDataModels(contextContent) {
  const models = [];

  if (!contextContent) return models;

  // Look for Database Schema or Data Models section
  const schemaMatch = contextContent.match(/##\s+(?:Database Schema|Data Models)[\s\S]+?(?=##|$)/i);

  if (schemaMatch) {
    const section = schemaMatch[0];

    // Extract model names from headers or code blocks
    const modelMatches = section.matchAll(/###\s+(.+?)(?:\s+Model)?$/gm);
    for (const match of modelMatches) {
      models.push(match[1].trim());
    }

    // Also try extracting from TypeScript/Prisma code blocks
    const codeMatches = section.matchAll(/(?:model|interface|type)\s+(\w+)/g);
    for (const match of codeMatches) {
      if (!models.includes(match[1])) {
        models.push(match[1]);
      }
    }
  }

  return models;
}

/**
 * Extract API endpoints from context.md
 */
function extractAPIs(contextContent) {
  const apis = [];

  if (!contextContent) return apis;

  // Look for API Endpoints or Routes section
  const apiMatch = contextContent.match(/##\s+(?:API Endpoints|Routes)[\s\S]+?(?=##|$)/i);

  if (apiMatch) {
    const section = apiMatch[0];

    // Extract API endpoints (GET /api/..., POST /api/..., etc.)
    const endpointMatches = section.matchAll(/(GET|POST|PUT|PATCH|DELETE)\s+([/\w:-]+)/g);
    for (const match of endpointMatches) {
      apis.push({
        method: match[1],
        path: match[2],
      });
    }
  }

  return apis;
}
