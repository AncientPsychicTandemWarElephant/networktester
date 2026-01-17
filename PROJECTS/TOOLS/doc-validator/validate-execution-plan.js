#!/usr/bin/env node

/**
 * Documentation Quality Validator for AI Agent Task Plans
 *
 * PURPOSE:
 * Validates execution plans and contracts to ensure they have sufficient
 * detail for Task agents (like Claude Code's Task tool) to successfully
 * implement features without hallucinating.
 *
 * PROBLEM SOLVED:
 * Task agents need detailed implementation examples to succeed. High-level
 * specs cause agents to hallucinate success while creating no actual files.
 * This tool provides objective quality metrics to catch documentation gaps
 * BEFORE launching agents.
 *
 * USAGE:
 *   node validate-execution-plan.js <file1> [file2] [...]
 *
 * EXAMPLE:
 *   node validate-execution-plan.js docs/PHASE_8_EXECUTION_PLAN.md
 *
 * EXIT CODES:
 *   0 = All validations passed
 *   1 = One or more validations failed
 *
 * VALIDATION CRITERIA:
 * - Complexity detection (simple/complex, frontend/backend)
 * - Line count requirements (varies by complexity)
 * - Code example quantity and quality
 * - Required sections (step-by-step tasks, error handling, etc.)
 * - Pattern-specific checks (D3.js, validation schemas, etc.)
 *
 * AUTHOR: Claude Code
 * DATE: 2025-11-07
 * PROJECT: FMEASTUDIO (originated)
 * LICENSE: MIT
 */

const fs = require('fs');
const path = require('path');

// Complexity detection
function detectComplexity(content, filename) {
  const lowerContent = content.toLowerCase();
  const lowerFilename = filename.toLowerCase();

  if (lowerContent.includes('d3') || lowerContent.includes('visualization') ||
      lowerContent.includes('chart') || lowerContent.includes('graph')) {
    return 'complex-frontend';
  }
  if (lowerContent.includes('algorithm') || lowerContent.includes('cascade') ||
      lowerContent.includes('circular') || lowerContent.includes('tree traversal')) {
    return 'complex-backend';
  }
  if (lowerContent.includes('component') || lowerContent.includes('react') ||
      lowerFilename.includes('frontend')) {
    return 'simple-frontend';
  }
  if (lowerFilename.includes('backend') || lowerContent.includes('api') ||
      lowerContent.includes('endpoint')) {
    return 'simple-backend';
  }

  return 'unknown';
}

// Count code block lines
function countCodeBlockLines(content) {
  const codeBlocks = content.match(/```[\s\S]*?```/g) || [];
  let totalLines = 0;

  codeBlocks.forEach(block => {
    const lines = block.split('\n').length - 2; // Exclude ``` markers
    totalLines += Math.max(0, lines);
  });

  return totalLines;
}

// Extract code examples
function extractCodeExamples(content) {
  const codeBlocks = content.match(/```typescript[\s\S]*?```/g) || [];
  return codeBlocks.map((block, idx) => {
    const lines = block.split('\n').length - 2;
    const firstLine = block.split('\n')[1]?.trim() || '';
    return {
      index: idx + 1,
      lines,
      preview: firstLine.substring(0, 50) + (firstLine.length > 50 ? '...' : ''),
    };
  });
}

// Check for required sections
function checkRequiredSections(content, complexity) {
  const checks = {
    hasStepByStepTasks: {
      test: /Tasks?:\s*\n\s*(?:\/\/\s*)?[0-9]\./m.test(content) || /[0-9]\.\s+[A-Z][a-z]+/m.test(content),
      name: 'Step-by-step task lists',
    },
    hasErrorHandling: {
      test: /error handling|try.*catch|onError|error state/i.test(content),
      name: 'Error handling patterns',
    },
    hasTestingExamples: {
      test: /describe\(|it\(|test\(|testing|test coverage/i.test(content),
      name: 'Testing examples',
    },
    hasCompleteInterfaces: {
      test: /interface\s+\w+\s*\{[\s\S]{20,}?\}/g.test(content),
      name: 'Complete TypeScript interfaces',
    },
    hasDependencyList: {
      test: /import.*from|dependencies|npm install|pnpm add/i.test(content),
      name: 'Dependency information',
    },
    hasLoadingStates: {
      test: /loading|isLoading|skeleton|spinner/i.test(content),
      name: 'Loading state handling',
    },
  };

  // Add complexity-specific checks
  if (complexity === 'complex-frontend') {
    checks.hasD3Setup = {
      test: /useRef|useEffect.*d3|svg.*ref|d3\.select/i.test(content),
      name: 'D3.js setup patterns (useRef, useEffect)',
    };
    checks.hasResizeHandling = {
      test: /resize|ResizeObserver|window\.addEventListener.*resize/i.test(content),
      name: 'Resize handling',
    };
    checks.hasSVGStructure = {
      test: /<svg|viewBox|preserveAspectRatio/i.test(content),
      name: 'SVG structure examples',
    };
  }

  if (complexity === 'complex-backend') {
    checks.hasValidationSchema = {
      test: /yup\.|zod\.|\.shape\(|\.object\(/i.test(content),
      name: 'Complete validation schemas',
    };
    checks.hasDatabaseQueries = {
      test: /prisma\.|findMany|findUnique|create\(|update\(/i.test(content),
      name: 'Database query examples',
    };
  }

  const results = {};
  for (const [key, check] of Object.entries(checks)) {
    results[key] = check.test;
  }

  return { checks, results };
}

// Calculate metrics
function calculateMetrics(content, filename) {
  const lines = content.split('\n');
  const totalLines = lines.length;
  const codeExampleLines = countCodeBlockLines(content);
  const codeExamples = extractCodeExamples(content);
  const codeExampleCount = codeExamples.length;

  const complexity = detectComplexity(content, filename);
  const { checks, results } = checkRequiredSections(content, complexity);

  return {
    totalLines,
    codeExampleLines,
    codeExampleCount,
    codeExamples,
    complexity,
    checks,
    results,
  };
}

// Validation rules by complexity
const validationRules = {
  'simple-backend': {
    minLines: 300,
    minCodeLines: 50,
    minExamples: 2,
    minExampleAvgLines: 20,
    requiredChecks: ['hasStepByStepTasks', 'hasErrorHandling', 'hasTestingExamples'],
  },
  'complex-backend': {
    minLines: 1500,
    minCodeLines: 200,
    minExamples: 5,
    minExampleAvgLines: 30,
    requiredChecks: [
      'hasStepByStepTasks',
      'hasErrorHandling',
      'hasTestingExamples',
      'hasValidationSchema',
      'hasDatabaseQueries',
    ],
  },
  'simple-frontend': {
    minLines: 400,
    minCodeLines: 80,
    minExamples: 3,
    minExampleAvgLines: 25,
    requiredChecks: ['hasStepByStepTasks', 'hasTestingExamples', 'hasLoadingStates'],
  },
  'complex-frontend': {
    minLines: 2000,
    minCodeLines: 300,
    minExamples: 6,
    minExampleAvgLines: 40,
    requiredChecks: [
      'hasStepByStepTasks',
      'hasTestingExamples',
      'hasLoadingStates',
      'hasD3Setup',
      'hasResizeHandling',
      'hasSVGStructure',
    ],
  },
  'unknown': {
    minLines: 500,
    minCodeLines: 100,
    minExamples: 3,
    minExampleAvgLines: 25,
    requiredChecks: ['hasStepByStepTasks', 'hasTestingExamples'],
  },
};

// Validate metrics against rules
function validateMetrics(metrics) {
  const rules = validationRules[metrics.complexity];
  const avgExampleLines = metrics.codeExampleCount > 0
    ? metrics.codeExampleLines / metrics.codeExampleCount
    : 0;

  const validations = {
    totalLines: {
      passed: metrics.totalLines >= rules.minLines,
      actual: metrics.totalLines,
      required: rules.minLines,
      message: `Total lines: ${metrics.totalLines} (need ${rules.minLines}+)`,
    },
    codeLines: {
      passed: metrics.codeExampleLines >= rules.minCodeLines,
      actual: metrics.codeExampleLines,
      required: rules.minCodeLines,
      message: `Code example lines: ${metrics.codeExampleLines} (need ${rules.minCodeLines}+)`,
    },
    exampleCount: {
      passed: metrics.codeExampleCount >= rules.minExamples,
      actual: metrics.codeExampleCount,
      required: rules.minExamples,
      message: `Code examples: ${metrics.codeExampleCount} (need ${rules.minExamples}+)`,
    },
    exampleQuality: {
      passed: avgExampleLines >= rules.minExampleAvgLines,
      actual: Math.round(avgExampleLines),
      required: rules.minExampleAvgLines,
      message: `Avg lines per example: ${Math.round(avgExampleLines)} (need ${rules.minExampleAvgLines}+)`,
    },
  };

  // Check required sections
  rules.requiredChecks.forEach(checkKey => {
    const check = metrics.checks[checkKey];
    const passed = metrics.results[checkKey];
    validations[checkKey] = {
      passed,
      message: `${check.name}: ${passed ? '✅' : '❌'}`,
    };
  });

  const allPassed = Object.values(validations).every(v => v.passed);
  const passedCount = Object.values(validations).filter(v => v.passed).length;
  const totalCount = Object.keys(validations).length;

  return { validations, allPassed, passedCount, totalCount };
}

// Print report
function printReport(filename, metrics, validation) {
  console.log('\n' + '='.repeat(80));
  console.log(`📄 ${path.basename(filename)}`);
  console.log('='.repeat(80));

  console.log(`\n📊 Complexity Level: ${metrics.complexity.toUpperCase()}`);
  console.log(`\n📈 Quality Score: ${validation.passedCount}/${validation.totalCount} checks passed`);

  console.log('\n📋 Metrics:');
  console.log(`   ${validation.validations.totalLines.message} ${validation.validations.totalLines.passed ? '✅' : '❌'}`);
  console.log(`   ${validation.validations.codeLines.message} ${validation.validations.codeLines.passed ? '✅' : '❌'}`);
  console.log(`   ${validation.validations.exampleCount.message} ${validation.validations.exampleCount.passed ? '✅' : '❌'}`);
  console.log(`   ${validation.validations.exampleQuality.message} ${validation.validations.exampleQuality.passed ? '✅' : '❌'}`);

  console.log('\n🔍 Required Sections:');
  Object.entries(validation.validations)
    .filter(([key]) => !['totalLines', 'codeLines', 'exampleCount', 'exampleQuality'].includes(key))
    .forEach(([key, val]) => {
      console.log(`   ${val.message}`);
    });

  if (metrics.codeExampleCount > 0) {
    console.log('\n💻 Code Examples:');
    metrics.codeExamples.forEach(example => {
      console.log(`   ${example.index}. ${example.lines} lines - ${example.preview}`);
    });
  }

  console.log('\n' + '='.repeat(80));
  if (validation.allPassed) {
    console.log('✅ VALIDATION PASSED - Documentation is sufficient for agents');
  } else {
    console.log('❌ VALIDATION FAILED - Documentation needs improvement');
    console.log('\n💡 Recommendations:');

    Object.entries(validation.validations)
      .filter(([_, val]) => !val.passed)
      .forEach(([key, val]) => {
        if (val.required) {
          console.log(`   - Add more content: ${val.actual}/${val.required} (${val.message})`);
        } else {
          console.log(`   - Add missing section: ${val.message}`);
        }
      });
  }
  console.log('='.repeat(80) + '\n');

  return validation.allPassed;
}

// Main function
function main() {
  const args = process.argv.slice(2);

  if (args.length === 0) {
    console.error('Usage: node validate-execution-plan.js <file1> [file2] [...]');
    process.exit(1);
  }

  let allPassed = true;

  args.forEach(filename => {
    if (!fs.existsSync(filename)) {
      console.error(`❌ File not found: ${filename}`);
      allPassed = false;
      return;
    }

    const content = fs.readFileSync(filename, 'utf-8');
    const metrics = calculateMetrics(content, filename);
    const validation = validateMetrics(metrics);
    const passed = printReport(filename, metrics, validation);

    allPassed = allPassed && passed;
  });

  process.exit(allPassed ? 0 : 1);
}

main();
