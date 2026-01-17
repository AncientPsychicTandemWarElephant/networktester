#!/usr/bin/env node

/**
 * test-gen - Test Generation Tool
 *
 * Automatically generates testing/ folder with 4 test specification files
 * from dev-docs (plan.md, context.md, tasks.md).
 *
 * Usage:
 *   test-gen --input dev/active/sow-111-project-model
 *   test-gen --input dev/active/risk-assessment-dashboard --dry-run
 */

import { Command } from 'commander';
import chalk from 'chalk';
import ora from 'ora';
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'fs';
import { join, basename } from 'path';
import { extractTestRequirements } from './lib/extractor.js';
import { generateTestScenarios } from './lib/generator.js';
import { renderTemplate } from './lib/templates.js';
import { generateCoverageMatrix } from './lib/coverage.js';
import { extractUserStory, getInteractionStats } from './lib/user-story-extractor.js';

const program = new Command();

program
  .name('test-gen')
  .description('Generate test documentation from dev-docs (plan.md)')
  .version('1.0.0')
  .requiredOption('-i, --input <path>', 'Path to dev-docs folder (e.g., dev/active/sow-111-name)')
  .option('--dry-run', 'Preview output without writing files')
  .option('--force', 'Overwrite existing testing/ folder')
  .parse(process.argv);

const options = program.opts();

async function main() {
  const spinner = ora('Initializing test generation...').start();

  try {
    // Step 1: Validate input directory
    spinner.text = 'Validating input directory...';
    const inputPath = options.input;

    if (!existsSync(inputPath)) {
      spinner.fail(chalk.red(`Input directory not found: ${inputPath}`));
      process.exit(1);
    }

    // Try both naming conventions: sow-XXX-name-plan.md and plan.md
    let planPath = join(inputPath, `${basename(inputPath)}-plan.md`);
    let contextPath = join(inputPath, `${basename(inputPath)}-context.md`);
    let tasksPath = join(inputPath, `${basename(inputPath)}-tasks.md`);

    // Fallback to simple naming if prefixed version doesn't exist
    if (!existsSync(planPath)) {
      planPath = join(inputPath, 'plan.md');
    }
    if (!existsSync(contextPath)) {
      contextPath = join(inputPath, 'context.md');
    }
    if (!existsSync(tasksPath)) {
      tasksPath = join(inputPath, 'tasks.md');
    }

    if (!existsSync(planPath)) {
      spinner.fail(chalk.red(`plan.md not found in: ${inputPath}`));
      process.exit(1);
    }

    spinner.succeed('Input directory validated');

    // Step 2: Read dev-docs files
    spinner.start('Reading dev-docs files...');

    const planContent = readFileSync(planPath, 'utf-8');
    const contextContent = existsSync(contextPath) ? readFileSync(contextPath, 'utf-8') : '';
    const tasksContent = existsSync(tasksPath) ? readFileSync(tasksPath, 'utf-8') : '';

    // Check for user-story.md file
    const userStoryPath = join(inputPath, 'user-story.md');
    const hasUserStory = existsSync(userStoryPath);

    spinner.succeed(`Read ${planContent.length + contextContent.length + tasksContent.length} characters from dev-docs${hasUserStory ? ' + user-story.md found' : ''}`);

    // Step 3: Extract test requirements from plan.md
    spinner.start('Extracting test requirements from plan.md...');

    const requirements = extractTestRequirements(planContent, contextContent);

    spinner.succeed(`Extracted ${requirements.successCriteria.length} success criteria, ${requirements.testingTasks.length} testing tasks`);

    // Step 3.5: Extract user story data if available
    let userStoryData = null;
    let interactionStats = null;

    if (hasUserStory) {
      spinner.start('Extracting user story and interaction matrix...');

      userStoryData = extractUserStory(userStoryPath);

      if (userStoryData) {
        interactionStats = getInteractionStats(userStoryData.interactions);
        spinner.succeed(`Extracted ${userStoryData.acceptanceCriteria.length} acceptance criteria, ${userStoryData.interactions.length} interactions, ${userStoryData.workflows.length} workflows, ${userStoryData.edgeCases.length} edge cases, ${userStoryData.errorStates.length} error states`);
      } else {
        spinner.warn('user-story.md found but could not be parsed');
      }
    }

    // Step 4: Generate test scenarios
    spinner.start('Generating test scenarios...');

    const scenarios = generateTestScenarios(requirements, userStoryData);

    spinner.succeed(`Generated ${scenarios.length} test scenarios`);

    // Step 5: Generate coverage matrix
    spinner.start('Generating coverage matrix...');

    const coverageMatrix = generateCoverageMatrix(requirements, scenarios);

    spinner.succeed(`Generated coverage matrix with ${coverageMatrix.features.length} features`);

    // Step 6: Render templates
    spinner.start('Rendering test documentation templates...');

    const testPlan = renderTemplate('test-plan', { requirements, scenarios, userStoryData, interactionStats });
    const testScenarios = renderTemplate('test-scenarios', { scenarios, userStoryData, interactionStats });
    const testData = renderTemplate('test-data', { requirements });
    const coverageDoc = renderTemplate('coverage-matrix', { coverageMatrix });

    spinner.succeed('Templates rendered');

    // Step 7: Write files (or preview if dry-run)
    const testingPath = join(inputPath, 'testing');

    if (options.dryRun) {
      spinner.info(chalk.yellow('DRY RUN MODE - No files will be written'));

      console.log('\n' + chalk.cyan('═══════════════════════════════════════════════════════'));
      console.log(chalk.cyan('Preview: test-plan.md'));
      console.log(chalk.cyan('═══════════════════════════════════════════════════════'));
      console.log(testPlan.substring(0, 500) + '...\n');

      console.log(chalk.cyan('═══════════════════════════════════════════════════════'));
      console.log(chalk.cyan('Preview: test-scenarios.md'));
      console.log(chalk.cyan('═══════════════════════════════════════════════════════'));
      console.log(testScenarios.substring(0, 500) + '...\n');

      console.log(chalk.cyan('═══════════════════════════════════════════════════════'));
      console.log(chalk.cyan('Statistics'));
      console.log(chalk.cyan('═══════════════════════════════════════════════════════'));
      console.log(`Test Plan:         ${testPlan.length} characters`);
      console.log(`Test Scenarios:    ${testScenarios.length} characters`);
      console.log(`Test Data:         ${testData.length} characters`);
      console.log(`Coverage Matrix:   ${coverageDoc.length} characters`);
      console.log(`Total Scenarios:   ${scenarios.length}`);
      console.log(`Coverage Features: ${coverageMatrix.features.length}`);

      if (userStoryData && interactionStats) {
        console.log('\n' + chalk.cyan('User Story Statistics:'));
        console.log(`Acceptance Criteria:   ${userStoryData.acceptanceCriteria.length}`);
        console.log(`Interactions:          ${interactionStats.total}`);
        console.log(`  - Primary:           ${interactionStats.byCategory['Primary'] || 0}`);
        console.log(`  - Accessibility:     ${interactionStats.byCategory['Accessibility'] || 0}`);
        console.log(`  - Validation:        ${interactionStats.byCategory['Validation'] || 0}`);
        console.log(`  - Edge Cases:        ${interactionStats.byCategory['Edge-case'] || 0}`);
        console.log(`  - Usability:         ${interactionStats.byCategory['Usability'] || 0}`);
        console.log(`Workflows:             ${userStoryData.workflows.length}`);
        console.log(`Edge Cases:            ${userStoryData.edgeCases.length}`);
        console.log(`Error States:          ${userStoryData.errorStates.length}`);
      }

    } else {
      // Check if testing/ folder exists
      if (existsSync(testingPath) && !options.force) {
        spinner.fail(chalk.red(`testing/ folder already exists. Use --force to overwrite.`));
        process.exit(1);
      }

      spinner.start('Writing test documentation files...');

      // Create testing/ directory
      mkdirSync(testingPath, { recursive: true });

      // Write 4 files
      writeFileSync(join(testingPath, 'test-plan.md'), testPlan);
      writeFileSync(join(testingPath, 'test-scenarios.md'), testScenarios);
      writeFileSync(join(testingPath, 'test-data.md'), testData);
      writeFileSync(join(testingPath, 'coverage-matrix.md'), coverageDoc);

      spinner.succeed(chalk.green('✅ Test documentation generated successfully!'));

      console.log('\n' + chalk.cyan('═══════════════════════════════════════════════════════'));
      console.log(chalk.cyan('Generated Files'));
      console.log(chalk.cyan('═══════════════════════════════════════════════════════'));
      console.log(`📄 ${testingPath}/test-plan.md`);
      console.log(`📄 ${testingPath}/test-scenarios.md`);
      console.log(`📄 ${testingPath}/test-data.md`);
      console.log(`📄 ${testingPath}/coverage-matrix.md`);

      console.log('\n' + chalk.cyan('═══════════════════════════════════════════════════════'));
      console.log(chalk.cyan('Statistics'));
      console.log(chalk.cyan('═══════════════════════════════════════════════════════'));
      console.log(`Total Scenarios:   ${scenarios.length}`);
      console.log(`P0 (Critical):     ${scenarios.filter(s => s.priority === 'P0').length}`);
      console.log(`P1 (High):         ${scenarios.filter(s => s.priority === 'P1').length}`);
      console.log(`P2 (Medium):       ${scenarios.filter(s => s.priority === 'P2').length}`);
      console.log(`P3 (Low):          ${scenarios.filter(s => s.priority === 'P3').length}`);
      console.log(`Coverage Features: ${coverageMatrix.features.length}`);

      if (userStoryData && interactionStats) {
        console.log('\n' + chalk.cyan('User Story Breakdown:'));
        console.log(`From Acceptance Criteria: ${scenarios.filter(s => s.source === 'acceptance-criteria').length}`);
        console.log(`From Interaction Matrix:  ${scenarios.filter(s => s.source === 'interaction-matrix').length}`);
        console.log(`From Workflows:           ${scenarios.filter(s => s.source === 'workflow').length}`);
        console.log(`From Edge Cases:          ${scenarios.filter(s => s.source === 'edge-case').length}`);
        console.log(`From Error States:        ${scenarios.filter(s => s.source === 'error-state').length}`);
      }

      console.log('\n' + chalk.green('Next Steps:'));
      console.log('1. Review generated test scenarios in testing/test-scenarios.md');
      console.log('2. Implement P0/P1 scenarios in Playwright');
      console.log('3. Update coverage-matrix.md as tests are implemented');
    }

  } catch (error) {
    spinner.fail(chalk.red('Test generation failed'));
    console.error(chalk.red(error.message));
    if (error.stack) {
      console.error(chalk.gray(error.stack));
    }
    process.exit(1);
  }
}

main();
