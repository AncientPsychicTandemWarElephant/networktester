#!/usr/bin/env node

/**
 * user-story-gen - User Story Generator
 *
 * Generates comprehensive user story template with interaction matrix
 * for E2E test planning.
 *
 * Usage:
 *   user-story-gen --feature "Risk Dashboard" --input dev/active/risk-dashboard
 *   user-story-gen --from-plan dev/active/risk-dashboard/plan.md
 */

import { Command } from 'commander';
import chalk from 'chalk';
import ora from 'ora';
import inquirer from 'inquirer';
import { readFileSync, writeFileSync, existsSync } from 'fs';
import { join, basename } from 'path';
import { extractUIElements } from './lib/ui-analyzer.js';
import { generateInteractionMatrix } from './lib/interaction-generator.js';
import { renderUserStoryTemplate } from './lib/template-renderer.js';

const program = new Command();

program
  .name('user-story-gen')
  .description('Generate comprehensive user story with interaction matrix for E2E testing')
  .version('1.0.0')
  .option('-f, --feature <name>', 'Feature name (e.g., "Risk Dashboard")')
  .option('-i, --input <path>', 'Path to dev-docs folder (e.g., dev/active/risk-dashboard)')
  .option('--from-plan <path>', 'Generate from existing plan.md file')
  .option('--interactive', 'Interactive mode with prompts')
  .option('--dry-run', 'Preview output without writing files')
  .parse(process.argv);

const options = program.opts();

async function main() {
  const spinner = ora('Initializing user story generation...').start();

  try {
    let featureName = options.feature;
    let inputPath = options.input;
    let planContent = '';
    let contextContent = '';

    // Step 1: Determine input mode
    if (options.fromPlan) {
      spinner.text = 'Reading plan.md...';

      if (!existsSync(options.fromPlan)) {
        spinner.fail(chalk.red(`plan.md not found: ${options.fromPlan}`));
        process.exit(1);
      }

      planContent = readFileSync(options.fromPlan, 'utf-8');

      // Extract feature name from plan.md
      const titleMatch = planContent.match(/^#\s+(.+?)(?:\s+-\s+Plan)?$/m);
      featureName = titleMatch ? titleMatch[1].trim() : 'Unknown Feature';

      // Determine input path from plan.md location
      const planDir = options.fromPlan.substring(0, options.fromPlan.lastIndexOf('/'));
      inputPath = planDir;

      // Try to read context.md if it exists
      const contextPath = join(planDir, `${basename(planDir)}-context.md`);
      if (existsSync(contextPath)) {
        contextContent = readFileSync(contextPath, 'utf-8');
      }

      spinner.succeed(`Read plan.md (${planContent.length} characters)`);
    } else if (inputPath) {
      spinner.text = 'Reading dev-docs...';

      if (!existsSync(inputPath)) {
        spinner.fail(chalk.red(`Input directory not found: ${inputPath}`));
        process.exit(1);
      }

      const planPath = join(inputPath, `${basename(inputPath)}-plan.md`);
      const contextPath = join(inputPath, `${basename(inputPath)}-context.md`);

      if (existsSync(planPath)) {
        planContent = readFileSync(planPath, 'utf-8');
      }

      if (existsSync(contextPath)) {
        contextContent = readFileSync(contextPath, 'utf-8');
      }

      if (!featureName && planContent) {
        const titleMatch = planContent.match(/^#\s+(.+?)(?:\s+-\s+Plan)?$/m);
        featureName = titleMatch ? titleMatch[1].trim() : basename(inputPath);
      }

      spinner.succeed(`Read dev-docs (${planContent.length + contextContent.length} characters)`);
    }

    // Step 2: Interactive prompts if needed
    if (options.interactive || !featureName) {
      spinner.stop();

      const answers = await inquirer.prompt([
        {
          type: 'input',
          name: 'featureName',
          message: 'Feature name:',
          default: featureName || 'New Feature',
          when: !featureName
        },
        {
          type: 'input',
          name: 'storyId',
          message: 'Story ID (e.g., US-007):',
          default: 'US-XXX'
        },
        {
          type: 'input',
          name: 'userRole',
          message: 'User role (As a...):',
          default: 'User'
        },
        {
          type: 'input',
          name: 'userGoal',
          message: 'User goal (I want to...):',
          default: ''
        },
        {
          type: 'input',
          name: 'userBenefit',
          message: 'User benefit (So that...):',
          default: ''
        },
        {
          type: 'list',
          name: 'priority',
          message: 'Priority:',
          choices: ['P0 (Critical)', 'P1 (High)', 'P2 (Medium)', 'P3 (Low)'],
          default: 'P1 (High)'
        }
      ]);

      featureName = answers.featureName || featureName;
      options.storyId = answers.storyId;
      options.userRole = answers.userRole;
      options.userGoal = answers.userGoal;
      options.userBenefit = answers.userBenefit;
      options.priority = answers.priority.split(' ')[0]; // Extract P0, P1, etc.

      spinner.start();
    }

    // Step 3: Analyze plan.md for UI elements
    spinner.text = 'Analyzing plan.md for UI elements...';

    const uiElements = extractUIElements(planContent, contextContent);

    spinner.succeed(`Found ${uiElements.length} UI elements`);

    // Step 4: Generate interaction matrix
    spinner.text = 'Generating interaction matrix...';

    const interactions = generateInteractionMatrix(uiElements);

    spinner.succeed(`Generated ${interactions.length} possible interactions`);

    // Step 5: Extract acceptance criteria from plan.md
    spinner.text = 'Extracting acceptance criteria...';

    const acceptanceCriteria = extractAcceptanceCriteria(planContent);

    spinner.succeed(`Extracted ${acceptanceCriteria.length} acceptance criteria`);

    // Step 6: Render user story template
    spinner.text = 'Rendering user story template...';

    const userStoryContent = renderUserStoryTemplate({
      featureName,
      storyId: options.storyId || 'US-XXX',
      userRole: options.userRole || 'User',
      userGoal: options.userGoal || `use ${featureName}`,
      userBenefit: options.userBenefit || 'accomplish their goals',
      priority: options.priority || 'P1',
      acceptanceCriteria,
      uiElements,
      interactions,
      planContent,
      contextContent
    });

    spinner.succeed('User story template rendered');

    // Step 7: Write file or preview
    if (options.dryRun) {
      spinner.info(chalk.yellow('DRY RUN MODE - No files will be written'));

      console.log('\n' + chalk.cyan('═══════════════════════════════════════════════════════'));
      console.log(chalk.cyan('Preview: user-story.md'));
      console.log(chalk.cyan('═══════════════════════════════════════════════════════'));
      console.log(userStoryContent.substring(0, 1000) + '...\n');

      console.log(chalk.cyan('═══════════════════════════════════════════════════════'));
      console.log(chalk.cyan('Statistics'));
      console.log(chalk.cyan('═══════════════════════════════════════════════════════'));
      console.log(`Feature Name:        ${featureName}`);
      console.log(`UI Elements:         ${uiElements.length}`);
      console.log(`Interactions:        ${interactions.length}`);
      console.log(`Acceptance Criteria: ${acceptanceCriteria.length}`);
      console.log(`Document Size:       ${userStoryContent.length} characters`);

    } else {
      if (!inputPath) {
        spinner.fail(chalk.red('--input path required when not using --dry-run'));
        process.exit(1);
      }

      const outputPath = join(inputPath, 'user-story.md');

      if (existsSync(outputPath)) {
        spinner.warn(chalk.yellow(`user-story.md already exists at ${outputPath}`));

        const { overwrite } = await inquirer.prompt([
          {
            type: 'confirm',
            name: 'overwrite',
            message: 'Overwrite existing user-story.md?',
            default: false
          }
        ]);

        if (!overwrite) {
          spinner.info('User story generation cancelled');
          process.exit(0);
        }
      }

      spinner.start('Writing user-story.md...');

      writeFileSync(outputPath, userStoryContent);

      spinner.succeed(chalk.green('✅ User story generated successfully!'));

      console.log('\n' + chalk.cyan('═══════════════════════════════════════════════════════'));
      console.log(chalk.cyan('Generated File'));
      console.log(chalk.cyan('═══════════════════════════════════════════════════════'));
      console.log(`📄 ${outputPath}`);

      console.log('\n' + chalk.cyan('═══════════════════════════════════════════════════════'));
      console.log(chalk.cyan('Statistics'));
      console.log(chalk.cyan('═══════════════════════════════════════════════════════'));
      console.log(`Feature Name:        ${featureName}`);
      console.log(`UI Elements:         ${uiElements.length}`);
      console.log(`Interactions:        ${interactions.length}`);
      console.log(`Acceptance Criteria: ${acceptanceCriteria.length}`);

      console.log('\n' + chalk.green('Next Steps:'));
      console.log('1. Review and edit user-story.md');
      console.log('2. Fill in any missing details');
      console.log('3. Run test-gen to generate comprehensive E2E tests');
      console.log(`   ${chalk.gray('test-gen --input ' + inputPath + ' --mode comprehensive')}`);
    }

  } catch (error) {
    spinner.fail(chalk.red('User story generation failed'));
    console.error(chalk.red(error.message));
    if (error.stack) {
      console.error(chalk.gray(error.stack));
    }
    process.exit(1);
  }
}

/**
 * Extract acceptance criteria from plan.md
 */
function extractAcceptanceCriteria(planContent) {
  const criteria = [];

  if (!planContent) return criteria;

  // Find "Success Criteria" section
  const criteriaMatch = planContent.match(/##\s+Success Criteria([\s\S]+?)(?=##|$)/);

  if (criteriaMatch) {
    const section = criteriaMatch[1];
    const lines = section.split('\n');

    for (const line of lines) {
      const match = line.match(/^[-*]\s+(?:\[[ xX]\]\s+)?(.+)/);
      if (match) {
        const criterion = match[1].trim();
        if (criterion.length > 10) {
          criteria.push(criterion);
        }
      }
    }
  }

  return criteria;
}

main();
