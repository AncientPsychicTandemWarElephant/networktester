/**
 * templates.js - Render markdown templates for test documentation
 */

/**
 * Render a template with data
 * @param {string} templateName - Name of template (test-plan, test-scenarios, etc.)
 * @param {object} data - Data to populate template
 * @returns {string} Rendered markdown
 */
export function renderTemplate(templateName, data) {
  switch (templateName) {
    case 'test-plan':
      return renderTestPlan(data);
    case 'test-scenarios':
      return renderTestScenarios(data);
    case 'test-data':
      return renderTestData(data);
    case 'coverage-matrix':
      return renderCoverageMatrix(data);
    default:
      throw new Error(`Unknown template: ${templateName}`);
  }
}

/**
 * Render test-plan.md template
 */
function renderTestPlan(data) {
  const { requirements, scenarios } = data;
  const { featureName, testingPhase } = requirements;

  const p0Count = scenarios.filter(s => s.priority === 'P0').length;
  const p1Count = scenarios.filter(s => s.priority === 'P1').length;
  const e2eCount = scenarios.filter(s => s.testType === 'E2E').length;
  const integrationCount = scenarios.filter(s => s.testType === 'Integration').length;
  const unitCount = scenarios.filter(s => s.testType === 'Unit').length;

  return `# Test Plan - ${featureName}

**Generated:** ${new Date().toISOString().split('T')[0]}
**Coverage Target:** ${testingPhase.coverageTarget}
**Frameworks:** ${testingPhase.frameworks.join(', ')}

---

## Overview

This test plan defines the testing strategy for **${featureName}** based on the requirements in plan.md.

### Test Strategy

**Primary Focus:** End-to-end (E2E) testing with Playwright
- **E2E Tests:** ${e2eCount} scenarios (${Math.round(e2eCount / scenarios.length * 100)}%)
- **Integration Tests:** ${integrationCount} scenarios (${Math.round(integrationCount / scenarios.length * 100)}%)
- **Unit Tests:** ${unitCount} scenarios (${Math.round(unitCount / scenarios.length * 100)}%)

**Priority Breakdown:**
- **P0 (Critical):** ${p0Count} scenarios - Must pass before release
- **P1 (High):** ${p1Count} scenarios - Core functionality
- **P2 (Medium):** ${scenarios.filter(s => s.priority === 'P2').length} scenarios - Nice-to-have
- **P3 (Low):** ${scenarios.filter(s => s.priority === 'P3').length} scenarios - Optional

---

## Testing Phases

### Phase 1: Smoke Tests (P0 scenarios)
**Goal:** Verify critical paths work
**Duration:** 1-2 hours
**Scenarios:** ${p0Count}

Run P0 scenarios first. If any fail, stop and fix before proceeding.

### Phase 2: Core Functionality (P1 scenarios)
**Goal:** Verify all main features work
**Duration:** 3-4 hours
**Scenarios:** ${p1Count}

Implement P1 scenarios to cover core user workflows.

### Phase 3: Full Coverage (P2/P3 scenarios)
**Goal:** Achieve ${testingPhase.coverageTarget} coverage
**Duration:** 2-3 hours
**Scenarios:** ${scenarios.filter(s => s.priority === 'P2' || s.priority === 'P3').length}

Implement remaining scenarios for comprehensive coverage.

---

## Test Frameworks

${testingPhase.frameworks.map(fw => `### ${fw}

${getFrameworkDescription(fw)}`).join('\n\n')}

---

## Success Criteria

Tests are considered complete when:
- [ ] All P0 scenarios pass (100%)
- [ ] All P1 scenarios pass (100%)
- [ ] ${testingPhase.coverageTarget} overall test coverage achieved
- [ ] No critical bugs remain open
- [ ] All tests run in CI/CD pipeline
- [ ] Test execution time < 15 minutes

---

## Test Data Requirements

See \`test-data.md\` for:
- Test fixtures (typical, minimal, large datasets)
- Seed data scripts
- Data cleanup strategies

---

## Test Execution

**Local execution:**
\`\`\`bash
# Run all tests
pnpm test:e2e

# Run specific test file
pnpm playwright test e2e/01-${featureName.toLowerCase().replace(/\s+/g, '-')}.spec.ts

# Run with UI
pnpm playwright test --ui
\`\`\`

**CI/CD:**
Tests run automatically on:
- Every pull request
- Merges to main branch
- Nightly builds

---

## Notes

- Update \`coverage-matrix.md\` as tests are implemented
- Mark scenarios as ✅ or ❌ in \`test-scenarios.md\`
- Add new scenarios as needed during implementation

---

**Last Updated:** ${new Date().toISOString().split('T')[0]}
`;
}

/**
 * Render test-scenarios.md template
 */
function renderTestScenarios(data) {
  const { scenarios, userStoryData, interactionStats } = data;

  const groupedByPriority = {
    P0: scenarios.filter(s => s.priority === 'P0'),
    P1: scenarios.filter(s => s.priority === 'P1'),
    P2: scenarios.filter(s => s.priority === 'P2'),
    P3: scenarios.filter(s => s.priority === 'P3'),
  };

  // Group by source if user story data available
  const groupedBySource = {
    'acceptance-criteria': scenarios.filter(s => s.source === 'acceptance-criteria'),
    'interaction-matrix': scenarios.filter(s => s.source === 'interaction-matrix'),
    'workflow': scenarios.filter(s => s.source === 'workflow'),
    'edge-case': scenarios.filter(s => s.source === 'edge-case'),
    'error-state': scenarios.filter(s => s.source === 'error-state'),
    'plan-md': scenarios.filter(s => !s.source),
  };

  let md = `# Test Scenarios

**Generated:** ${new Date().toISOString().split('T')[0]}
**Total Scenarios:** ${scenarios.length}

---

## Overview

This document contains all test scenarios in Given/When/Then format${userStoryData ? ', organized by source and priority' : ', organized by priority'}.

### Priority Legend
- **P0 (Critical):** Must work for release - smoke tests
- **P1 (High):** Core functionality - main user workflows
- **P2 (Medium):** Nice-to-have features
- **P3 (Low):** Optional enhancements

${userStoryData ? `
### Scenario Sources

${groupedBySource['plan-md'].length > 0 ? `**Plan.md (${groupedBySource['plan-md'].length}):** Generated from success criteria and testing tasks\n` : ''}${groupedBySource['acceptance-criteria'].length > 0 ? `**Acceptance Criteria (${groupedBySource['acceptance-criteria'].length}):** From user story acceptance criteria\n` : ''}${groupedBySource['interaction-matrix'].length > 0 ? `**Interaction Matrix (${groupedBySource['interaction-matrix'].length}):** UI element interactions - ${interactionStats ? interactionStats.total : 0} total\n` : ''}${groupedBySource['workflow'].length > 0 ? `**Workflows (${groupedBySource['workflow'].length}):** Multi-step user workflows\n` : ''}${groupedBySource['edge-case'].length > 0 ? `**Edge Cases (${groupedBySource['edge-case'].length}):** Boundary and edge case testing\n` : ''}${groupedBySource['error-state'].length > 0 ? `**Error States (${groupedBySource['error-state'].length}):** Error handling and recovery\n` : ''}
` : ''}
---\n\n`;

  ['P0', 'P1', 'P2', 'P3'].forEach(priority => {
    const scenarios = groupedByPriority[priority];
    if (scenarios.length === 0) return;

    md += `## ${priority} Scenarios (${scenarios.length})\n\n`;

    scenarios.forEach((scenario, index) => {
      md += `### Scenario ${index + 1}: ${scenario.title}\n\n`;
      md += `**Scenario ID:** \`${scenario.id}\`\n`;

      // Add source information if available
      if (scenario.source) {
        const sourceLabels = {
          'acceptance-criteria': 'Acceptance Criteria',
          'interaction-matrix': 'Interaction Matrix',
          'workflow': 'Workflow',
          'edge-case': 'Edge Case',
          'error-state': 'Error State',
        };
        md += `**Source:** ${sourceLabels[scenario.source] || scenario.source}\n`;
      }

      md += `**Priority:** ${scenario.priority}\n`;

      // Add category for interaction matrix scenarios
      if (scenario.category) {
        md += `**Category:** ${scenario.category}\n`;
      }

      // Add element and interaction for interaction matrix scenarios
      if (scenario.element && scenario.interaction) {
        md += `**Element:** ${scenario.element}\n`;
        md += `**Interaction:** ${scenario.interaction}\n`;
      }

      md += `**Test Type:** ${scenario.testType}\n`;
      md += `**Test File:** \`${scenario.testFile}\`\n`;
      if (scenario.tags.length > 0) {
        md += `**Tags:** ${scenario.tags.map(t => `#${t}`).join(', ')}\n`;
      }
      md += `\n`;
      md += `**Given:** ${scenario.given}\n\n`;
      md += `**When:** ${scenario.when}\n\n`;
      md += `**Then:**\n`;

      if (Array.isArray(scenario.then)) {
        scenario.then.forEach(assertion => {
          md += `- [ ] ${assertion}\n`;
        });
      } else {
        md += `- [ ] ${scenario.then}\n`;
      }

      md += `\n**Implementation Status:** ⏳ Not Started\n\n`;
      md += `---\n\n`;
    });
  });

  md += `\n---\n\n**Last Updated:** ${new Date().toISOString().split('T')[0]}\n`;

  return md;
}

/**
 * Render test-data.md template
 */
function renderTestData(data) {
  const { requirements } = data;
  const { featureName, dataModels } = requirements;

  return `# Test Data - ${featureName}

**Generated:** ${new Date().toISOString().split('T')[0]}

---

## Overview

This document defines test data fixtures, seed data, and data generation strategies for testing **${featureName}**.

---

## Test Fixtures

### Fixture Types

1. **Typical Data** - Realistic production-like data
2. **Minimal Data** - Minimum required fields only
3. **Large Data** - High-volume datasets for performance testing

${dataModels.length > 0 ? `
---

## Data Models

${dataModels.map(model => `### ${model} Fixtures

**Typical ${model}:**
\`\`\`json
{
  "id": "test-${model.toLowerCase()}-001",
  "name": "Test ${model} 1",
  "createdAt": "2025-01-01T00:00:00Z"
}
\`\`\`

**Minimal ${model}:**
\`\`\`json
{
  "name": "Minimal ${model}"
}
\`\`\`

**Large Dataset:**
- Generate 1000+ ${model} records
- Use factory pattern for creation
`).join('\n\n')}
` : ''}

---

## Seed Data Scripts

**Location:** \`packages/backend/prisma/seed-test-data.ts\`

\`\`\`typescript
// Seed test data for ${featureName}
export async function seed${featureName.replace(/\s+/g, '')}() {
  // TODO: Implement seed data
  console.log('Seeding ${featureName} test data...');
}
\`\`\`

**Run seed:**
\`\`\`bash
pnpm --filter backend prisma db seed
\`\`\`

---

## Data Cleanup

**After each test:**
\`\`\`typescript
afterEach(async () => {
  // Clean up test data
  await prisma.testModel.deleteMany({
    where: { id: { startsWith: 'test-' } }
  });
});
\`\`\`

**After all tests:**
\`\`\`typescript
afterAll(async () => {
  await prisma.$disconnect();
});
\`\`\`

---

## Data Generation Strategies

### Factory Pattern

\`\`\`typescript
class TestDataFactory {
  static createTypical() {
    return {
      // Typical data
    };
  }

  static createMinimal() {
    return {
      // Minimal data
    };
  }

  static createMany(count: number) {
    return Array.from({ length: count }, (_, i) => ({
      id: \`test-\${i}\`,
      // Generate data
    }));
  }
}
\`\`\`

---

**Last Updated:** ${new Date().toISOString().split('T')[0]}
`;
}

/**
 * Render coverage-matrix.md template
 */
function renderCoverageMatrix(data) {
  const { coverageMatrix } = data;
  const { features, totalCoverage } = coverageMatrix;

  return `# Coverage Matrix

**Generated:** ${new Date().toISOString().split('T')[0]}
**Overall Coverage:** ${totalCoverage}%

---

## Feature Coverage

| Feature ID | Feature | Test Scenarios | Coverage | Status |
|------------|---------|----------------|----------|--------|
${features.map(f => `| ${f.id} | ${f.name} | ${f.scenarios.join(', ')} | ${f.coverage}% | ${f.coverage === 0 ? '❌ Not Covered' : f.coverage === 100 ? '✅ Complete' : '🟡 Partial'} |`).join('\n')}

---

## Coverage by Priority

${coverageMatrix.byPriority ? Object.entries(coverageMatrix.byPriority).map(([priority, coverage]) =>
  `**${priority}:** ${coverage.covered}/${coverage.total} (${coverage.percentage}%)`
).join('\n') : ''}

---

## Coverage Gaps

${coverageMatrix.gaps && coverageMatrix.gaps.length > 0 ?
  coverageMatrix.gaps.map(gap => `- [ ] ${gap}`).join('\n') :
  '_No coverage gaps identified_'}

---

## Update Instructions

**As you implement tests:**
1. Mark scenario as implemented in \`test-scenarios.md\`
2. Update this matrix with new coverage percentage
3. Link test file to feature

**Example:**
\`\`\`markdown
| F1 | User Login | S001, S002, S003 | 100% | ✅ Complete |
\`\`\`

---

**Last Updated:** ${new Date().toISOString().split('T')[0]}
`;
}

/**
 * Get framework description
 */
function getFrameworkDescription(framework) {
  const descriptions = {
    'Playwright': '**Playwright** - E2E testing framework for web applications\n- Fast, reliable cross-browser testing\n- Auto-wait for elements\n- Network interception\n- Screenshots and videos',
    'Jest': '**Jest** - Unit testing framework for JavaScript\n- Fast test execution\n- Snapshot testing\n- Mock functions\n- Code coverage reports',
    'Vitest': '**Vitest** - Fast unit testing for Vite projects\n- Native ESM support\n- Fast HMR\n- Compatible with Jest API',
    'Cypress': '**Cypress** - E2E testing framework\n- Time-travel debugging\n- Real-time reloads\n- Automatic screenshots',
  };

  return descriptions[framework] || `**${framework}** - Testing framework`;
}
