#!/usr/bin/env node

/**
 * playwright-gen - Playwright Code Generator
 *
 * Converts test-scenarios.md files into executable Playwright .spec.ts files
 *
 * Usage:
 *   playwright-gen --input test-data/risk-dashboard
 *   playwright-gen --input test-data/component-management --output custom/path
 *   playwright-gen --all
 */

import { Command } from 'commander';
import chalk from 'chalk';
import ora from 'ora';
import { readFileSync, writeFileSync, mkdirSync, existsSync, readdirSync } from 'fs';
import { join, basename } from 'path';
import { parseTestScenarios } from './lib/scenario-parser.js';
import { generatePlaywrightSpec } from './lib/playwright-generator.js';
import { generateTestData } from './lib/test-data-generator.js';

const program = new Command();

program
  .name('playwright-gen')
  .description('Generate Playwright .spec.ts files from test-scenarios.md')
  .version('1.0.0')
  .option('-i, --input <path>', 'Path to feature folder (e.g., test-data/risk-dashboard)')
  .option('-o, --output <path>', 'Output directory for .spec.ts files (default: e2e/)')
  .option('--all', 'Generate for all features in test-data/')
  .option('--dry-run', 'Preview generated code without writing files')
  .option('--force', 'Overwrite existing .spec.ts files')
  .parse(process.argv);

const options = program.opts();

async function processFeature(featurePath, outputDir, isDryRun, isForce) {
  const featureName = basename(featurePath);
  const scenariosPath = join(featurePath, 'testing', 'test-scenarios.md');

  if (!existsSync(scenariosPath)) {
    console.log(chalk.yellow(`⚠ Skipping ${featureName}: test-scenarios.md not found`));
    return null;
  }

  const spinner = ora(`Processing ${featureName}...`).start();

  try {
    // Parse scenarios
    spinner.text = `Parsing scenarios for ${featureName}...`;
    const scenarios = parseTestScenarios(scenariosPath);
    spinner.succeed(chalk.green(`✓ Parsed ${scenarios.length} scenarios for ${featureName}`));

    // Generate Playwright spec
    spinner.start(`Generating Playwright code for ${featureName}...`);
    const specCode = generatePlaywrightSpec(featureName, scenarios);

    // Generate test data fixtures
    const fixturesCode = generateTestData(featureName, scenarios);

    if (isDryRun) {
      spinner.succeed(chalk.cyan(`✓ [DRY RUN] Generated code for ${featureName}`));
      console.log(chalk.gray('\n--- Preview (first 50 lines) ---'));
      console.log(specCode.split('\n').slice(0, 50).join('\n'));
      console.log(chalk.gray('...\n'));
      return { featureName, scenarios: scenarios.length, dryRun: true };
    }

    // Write spec file
    const specFileName = `${featureName.replace(/[^a-z0-9-]/gi, '-')}.spec.ts`;
    const specFilePath = join(outputDir, specFileName);

    if (existsSync(specFilePath) && !isForce) {
      spinner.warn(chalk.yellow(`⚠ ${specFileName} already exists (use --force to overwrite)`));
      return null;
    }

    if (!existsSync(outputDir)) {
      mkdirSync(outputDir, { recursive: true });
    }

    writeFileSync(specFilePath, specCode, 'utf-8');

    // Write fixtures if there's test data
    if (fixturesCode) {
      const fixturesDir = join(outputDir, 'fixtures');
      if (!existsSync(fixturesDir)) {
        mkdirSync(fixturesDir, { recursive: true });
      }
      const fixturesFileName = `${featureName}-data.ts`;
      const fixturesFilePath = join(fixturesDir, fixturesFileName);
      writeFileSync(fixturesFilePath, fixturesCode, 'utf-8');
    }

    spinner.succeed(chalk.green(`✓ Generated ${specFileName} (${scenarios.length} tests)`));

    return {
      featureName,
      specFile: specFilePath,
      scenarios: scenarios.length,
      size: (specCode.length / 1024).toFixed(2) + 'KB'
    };

  } catch (error) {
    spinner.fail(chalk.red(`✗ Failed to process ${featureName}`));
    console.error(chalk.red(error.message));
    return null;
  }
}

async function main() {
  const spinner = ora('Initializing Playwright code generation...').start();

  try {
    const outputDir = options.output || 'e2e';
    const isDryRun = options.dryRun || false;
    const isForce = options.force || false;

    let featurePaths = [];

    if (options.all) {
      // Process all features in test-data/
      spinner.text = 'Scanning test-data/ for features...';
      const testDataDir = 'test-data';

      if (!existsSync(testDataDir)) {
        spinner.fail(chalk.red('test-data/ directory not found'));
        process.exit(1);
      }

      const entries = readdirSync(testDataDir, { withFileTypes: true });
      featurePaths = entries
        .filter(e => e.isDirectory())
        .map(e => join(testDataDir, e.name));

      spinner.succeed(chalk.green(`✓ Found ${featurePaths.length} features`));
    } else if (options.input) {
      // Process single feature
      if (!existsSync(options.input)) {
        spinner.fail(chalk.red(`Input path not found: ${options.input}`));
        process.exit(1);
      }
      featurePaths = [options.input];
      spinner.succeed(chalk.green('✓ Input validated'));
    } else {
      spinner.fail(chalk.red('Please specify --input <path> or --all'));
      process.exit(1);
    }

    spinner.stop();

    // Process each feature
    const results = [];
    for (const featurePath of featurePaths) {
      const result = await processFeature(featurePath, outputDir, isDryRun, isForce);
      if (result) {
        results.push(result);
      }
    }

    // Summary
    console.log(chalk.bold('\n' + '='.repeat(60)));
    console.log(chalk.bold.cyan('  Playwright Code Generation Summary'));
    console.log(chalk.bold('='.repeat(60)));

    if (results.length === 0) {
      console.log(chalk.yellow('\nNo files generated.'));
    } else {
      console.log(chalk.green(`\n✓ Generated ${results.length} spec file(s)`));
      console.log(chalk.green(`✓ Total scenarios: ${results.reduce((sum, r) => sum + r.scenarios, 0)}`));

      if (!isDryRun) {
        console.log(chalk.gray('\nGenerated files:'));
        results.forEach(r => {
          console.log(chalk.gray(`  • ${r.specFile} (${r.scenarios} tests, ${r.size})`));
        });
        console.log(chalk.cyan(`\nOutput directory: ${outputDir}/`));
      }
    }

    console.log(chalk.bold('='.repeat(60) + '\n'));

  } catch (error) {
    spinner.fail(chalk.red('Generation failed'));
    console.error(chalk.red(error.message));
    if (error.stack) {
      console.error(chalk.gray(error.stack));
    }
    process.exit(1);
  }
}

main();
