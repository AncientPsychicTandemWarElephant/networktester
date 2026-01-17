/**
 * template-renderer.js - Render user story markdown template
 *
 * Generates comprehensive user-story.md with:
 * - Story overview (As a/I want/So that)
 * - Acceptance criteria
 * - User Interactions Matrix (every UI element + interaction)
 * - Multi-step workflows
 * - Edge cases
 * - Error states
 * - Data validation requirements
 */

import { groupInteractionsByCategory, getInteractionStats } from './interaction-generator.js';

/**
 * Render complete user story template
 * @param {Object} data - User story data
 * @returns {string} Rendered markdown template
 */
export function renderUserStoryTemplate(data) {
  const {
    featureName,
    storyId = 'US-XXX',
    userRole = 'User',
    userGoal = `use ${featureName}`,
    userBenefit = 'accomplish their goals',
    priority = 'P1',
    acceptanceCriteria = [],
    uiElements = [],
    interactions = [],
    planContent = '',
    contextContent = ''
  } = data;

  const sections = [];

  // Header
  sections.push(renderHeader(featureName, storyId, priority));

  // User Story
  sections.push(renderUserStory(userRole, userGoal, userBenefit));

  // Acceptance Criteria
  sections.push(renderAcceptanceCriteria(acceptanceCriteria));

  // User Interactions Matrix
  sections.push(renderInteractionMatrix(interactions, uiElements));

  // Workflows
  sections.push(renderWorkflows(featureName, interactions));

  // Edge Cases
  sections.push(renderEdgeCases(featureName, uiElements));

  // Error States
  sections.push(renderErrorStates(featureName));

  // Data Validation
  sections.push(renderDataValidation(featureName, planContent));

  // Test Coverage Summary
  sections.push(renderTestCoverageSummary(interactions, acceptanceCriteria));

  // Notes
  sections.push(renderNotes());

  return sections.join('\n\n');
}

/**
 * Render header section
 */
function renderHeader(featureName, storyId, priority) {
  return `# User Story: ${featureName}

**Story ID:** ${storyId}
**Priority:** ${priority}
**Status:** Draft
**Created:** ${new Date().toISOString().split('T')[0]}

---`;
}

/**
 * Render user story section
 */
function renderUserStory(userRole, userGoal, userBenefit) {
  return `## User Story

**As a** ${userRole},
**I want to** ${userGoal},
**So that** ${userBenefit}.`;
}

/**
 * Render acceptance criteria section
 */
function renderAcceptanceCriteria(criteria) {
  if (criteria.length === 0) {
    return `## Acceptance Criteria

> **TODO:** Add acceptance criteria below

- [ ] AC1: [Define first acceptance criterion]
- [ ] AC2: [Define second acceptance criterion]
- [ ] AC3: [Define third acceptance criterion]`;
  }

  const lines = [`## Acceptance Criteria\n`];

  criteria.forEach((criterion, index) => {
    lines.push(`- [ ] **AC${index + 1}:** ${criterion}`);
  });

  return lines.join('\n');
}

/**
 * Render interaction matrix section
 */
function renderInteractionMatrix(interactions, uiElements) {
  if (interactions.length === 0) {
    return `## User Interactions Matrix

> **TODO:** Add user interactions below

No UI elements detected. Review plan.md and add UI element descriptions.`;
  }

  const lines = [`## User Interactions Matrix

This matrix lists **every possible interaction** users can have with UI elements on this page.
Use this to ensure comprehensive E2E test coverage.

### UI Elements Detected

Total: **${uiElements.length}** UI elements

${renderUIElementsSummary(uiElements)}

### Interaction Matrix Table

| ID | UI Element | Interaction | Expected Behavior | Priority | Test Status |
|----|------------|-------------|-------------------|----------|-------------|`];

  interactions.forEach(interaction => {
    lines.push(
      `| ${interaction.id} | ${interaction.element} | ${interaction.interaction} | ${interaction.expectedBehavior} | ${interaction.priority} | ${interaction.testStatus} |`
    );
  });

  lines.push('');
  lines.push(renderInteractionsByCategory(interactions));

  return lines.join('\n');
}

/**
 * Render UI elements summary
 */
function renderUIElementsSummary(uiElements) {
  const grouped = {};

  uiElements.forEach(el => {
    if (!grouped[el.type]) {
      grouped[el.type] = [];
    }
    grouped[el.type].push(el.name);
  });

  const lines = [];
  Object.keys(grouped).sort().forEach(type => {
    const count = grouped[type].length;
    const names = grouped[type].join(', ');
    lines.push(`- **${type}** (${count}): ${names}`);
  });

  return lines.join('\n');
}

/**
 * Render interactions grouped by category
 */
function renderInteractionsByCategory(interactions) {
  const grouped = groupInteractionsByCategory(interactions);

  const lines = ['### Interactions by Category\n'];

  Object.keys(grouped).forEach(category => {
    const categoryInteractions = grouped[category];
    if (categoryInteractions.length > 0) {
      lines.push(`**${capitalizeFirst(category)}** (${categoryInteractions.length}):`);
      categoryInteractions.forEach(i => {
        lines.push(`- ${i.id}: ${i.element} → ${i.interaction}`);
      });
      lines.push('');
    }
  });

  return lines.join('\n');
}

/**
 * Render workflows section
 */
function renderWorkflows(featureName, interactions) {
  return `## User Workflows

> **TODO:** Define complete multi-step workflows below

### Workflow 1: [Primary User Task]

**Goal:** [Describe what user wants to accomplish]

**Steps:**
1. [Step 1: Initial action]
2. [Step 2: Next action]
3. [Step 3: Next action]
4. [Step 4: Final action]

**Expected Outcome:** [What user should see/achieve at the end]

**Related Interactions:** ${interactions.slice(0, 3).map(i => i.id).join(', ')}

---

### Workflow 2: [Secondary User Task]

**Goal:** [Describe what user wants to accomplish]

**Steps:**
1. [Step 1]
2. [Step 2]
3. [Step 3]

**Expected Outcome:** [What user should see/achieve]

**Related Interactions:** ${interactions.slice(3, 6).map(i => i.id).join(', ')}`;
}

/**
 * Render edge cases section
 */
function renderEdgeCases(featureName, uiElements) {
  return `## Edge Cases

> **TODO:** Review and expand edge cases below

### Data Edge Cases

- [ ] **Empty State:** No data available
  - Expected: Display empty state message with helpful guidance
  - Test: Load page with no data in database

- [ ] **Maximum Data:** Large dataset (1000+ items)
  - Expected: Pagination/virtualization works, performance acceptable
  - Test: Load page with 1000+ data items

- [ ] **Minimum Values:** Boundary conditions (e.g., RPN = 1)
  - Expected: UI handles minimum values correctly
  - Test: Enter/display minimum allowed values

- [ ] **Maximum Values:** Boundary conditions (e.g., RPN = 1000)
  - Expected: UI handles maximum values correctly
  - Test: Enter/display maximum allowed values

### Interaction Edge Cases

- [ ] **Rapid Interactions:** User clicks/types very quickly
  - Expected: UI handles rapid input without errors
  - Test: Rapid-fire clicks, fast typing

- [ ] **Incomplete Workflow:** User abandons task mid-way
  - Expected: No data corruption, can resume or cancel cleanly
  - Test: Start workflow, navigate away, return

- [ ] **Concurrent Actions:** Multiple UI actions triggered simultaneously
  - Expected: UI handles gracefully, no race conditions
  - Test: Trigger overlapping actions

### Browser Edge Cases

- [ ] **Window Resize:** User resizes browser window
  - Expected: Responsive layout adapts correctly
  - Test: Resize from desktop to mobile sizes

- [ ] **Slow Network:** Simulated slow connection
  - Expected: Loading states shown, no broken UI
  - Test: Chrome DevTools network throttling

- [ ] **Offline Mode:** Network disconnected
  - Expected: Graceful error message, can recover when online
  - Test: Disable network, attempt actions`;
}

/**
 * Render error states section
 */
function renderErrorStates(featureName) {
  return `## Error States

> **TODO:** Review and expand error states below

### Backend Errors

- [ ] **500 Server Error:** Backend throws exception
  - Expected: User-friendly error message displayed
  - Test: Mock 500 response from API

- [ ] **404 Not Found:** Resource doesn't exist
  - Expected: Clear "not found" message with next steps
  - Test: Request non-existent resource ID

- [ ] **Network Timeout:** Request takes > 30s
  - Expected: Timeout message, option to retry
  - Test: Mock delayed response

### Validation Errors

- [ ] **Invalid Input:** User enters invalid data
  - Expected: Inline validation error with clear message
  - Test: Enter invalid data in all form fields

- [ ] **Required Field Missing:** User submits without required field
  - Expected: Highlight missing field, show error message
  - Test: Submit form with missing required fields

- [ ] **Data Constraint Violation:** Value violates business rule
  - Expected: Error message explaining the rule
  - Test: Enter data that violates constraints

### Permission Errors

- [ ] **Unauthorized Access:** User lacks permission
  - Expected: Access denied message, redirect to appropriate page
  - Test: Attempt action without required permission

### Console Errors

- [ ] **No Console Errors:** All interactions execute cleanly
  - Expected: Zero console errors/warnings during normal use
  - Test: Use ErrorDetector in all E2E tests`;
}

/**
 * Render data validation section
 */
function renderDataValidation(featureName, planContent) {
  // Try to detect data validation rules from plan content
  const validationRules = extractValidationRules(planContent);

  const lines = [`## Data Validation Requirements

> **TODO:** Define data validation rules below`];

  if (validationRules.length > 0) {
    lines.push('\n### Auto-Detected Validation Rules\n');
    validationRules.forEach(rule => {
      lines.push(`- [ ] ${rule}`);
    });
  }

  lines.push(`
### Input Validation

- [ ] **Field Format:** Each input field validates format (email, phone, etc.)
- [ ] **Required Fields:** All required fields enforced
- [ ] **Character Limits:** Min/max length enforced
- [ ] **Special Characters:** Handled or rejected appropriately

### Business Logic Validation

- [ ] **Calculated Values:** All calculations correct (e.g., RPN = S × O × D)
- [ ] **Data Relationships:** Related data stays consistent
- [ ] **Unique Constraints:** Duplicate prevention works

### Display Validation

- [ ] **Data Formatting:** Numbers, dates, currencies formatted correctly
- [ ] **Null/Undefined:** Missing data displays placeholder or message
- [ ] **Long Text:** Text truncation/wrapping works`);

  return lines.join('\n');
}

/**
 * Extract validation rules from plan content
 */
function extractValidationRules(planContent) {
  const rules = [];

  if (!planContent) return rules;

  // Look for RPN calculation
  if (planContent.match(/RPN\s*=\s*S\s*[×x*]\s*O\s*[×x*]\s*D/i)) {
    rules.push('**RPN Calculation:** RPN = Severity × Occurrence × Detection');
  }

  // Look for risk levels
  if (planContent.match(/risk\s+level/i)) {
    rules.push('**Risk Level:** Risk badge matches RPN range (Low: 1-49, Medium: 50-99, High: 100+)');
  }

  // Look for date validation
  if (planContent.match(/date/i)) {
    rules.push('**Date Format:** Dates displayed in consistent format');
  }

  // Look for percentage validation
  if (planContent.match(/percent|%/i)) {
    rules.push('**Percentage:** Percentages calculated and displayed correctly (0-100%)');
  }

  return rules;
}

/**
 * Render test coverage summary
 */
function renderTestCoverageSummary(interactions, acceptanceCriteria = []) {
  const stats = getInteractionStats(interactions);

  return `## Test Coverage Summary

**Total Interactions:** ${stats.total}

**By Priority:**
- P1 (Critical): ${stats.byPriority.P1} interactions
- P2 (High): ${stats.byPriority.P2} interactions
- P3 (Low): ${stats.byPriority.P3} interactions

**By Category:**
- Primary: ${stats.byCategory.primary} interactions
- Accessibility: ${stats.byCategory.accessibility} interactions
- Validation: ${stats.byCategory.validation} interactions
- Edge Cases: ${stats.byCategory['edge-case']} interactions
- Usability: ${stats.byCategory.usability} interactions

**Test Status:**
- ✅ Tested: ${stats.tested}
- ❌ Not Tested: ${stats.untested}
- **Coverage:** ${stats.coverage}%

---

## E2E Test Generation

Once this user story is complete, generate comprehensive E2E tests with:

\`\`\`bash
test-gen --input [path-to-this-folder] --mode comprehensive
\`\`\`

This will generate:
- **${stats.byPriority.P1 + acceptanceCriteria.length}+ test scenarios** from acceptance criteria and interactions
- **Actual Playwright .spec.ts code** ready to run
- **ErrorDetector auto-included** in all tests to catch console errors
- **Complete workflow tests** covering multi-step user tasks`;
}

/**
 * Render notes section
 */
function renderNotes() {
  return `## Notes

> Use this section for additional context, design decisions, or implementation notes

- [Add notes here]

---

**Instructions:**
1. ✅ Review auto-generated sections above
2. ✏️ Fill in TODO sections with specific details
3. ✅ Mark acceptance criteria as complete when implemented
4. 🧪 Update interaction test status (❌ → ✅) as tests pass
5. 🚀 Run \`test-gen\` to generate comprehensive E2E tests

**Last Updated:** ${new Date().toISOString().split('T')[0]}`;
}

/**
 * Helper: Capitalize first letter
 */
function capitalizeFirst(str) {
  return str.charAt(0).toUpperCase() + str.slice(1);
}
