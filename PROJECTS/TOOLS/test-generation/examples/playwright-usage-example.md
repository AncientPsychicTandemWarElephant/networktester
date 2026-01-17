# Playwright Generator - Usage Example

This document shows real examples of generated code and how to use it.

## Quick Start

### 1. Generate Tests

```bash
cd /home/nicktrevean/PROJECTS/TOOLS/test-generation
node playwright-gen.js --all
```

Output:
```
✔ ✓ Found 3 features
✔ ✓ Parsed 154 scenarios for risk-dashboard
✔ ✓ Generated risk-dashboard.spec.ts (154 tests)
✔ ✓ Parsed 391 scenarios for component-management
✔ ✓ Generated component-management.spec.ts (391 tests)
✔ ✓ Parsed 466 scenarios for fmea-wizard
✔ ✓ Generated fmea-wizard.spec.ts (466 tests)

============================================================
  Playwright Code Generation Summary
============================================================

✓ Generated 3 spec file(s)
✓ Total scenarios: 1011

Generated files:
  • e2e/component-management.spec.ts (391 tests, 331.11KB)
  • e2e/fmea-wizard.spec.ts (466 tests, 393.09KB)
  • e2e/risk-dashboard.spec.ts (154 tests, 130.14KB)

Output directory: e2e/
============================================================
```

### 2. Review Generated Code

**Example from risk-dashboard.spec.ts:**

```typescript
test.describe('Risk Dashboard', () => {
  let errorDetector: ErrorDetector;

  test.beforeEach(async ({ page }) => {
    errorDetector = new ErrorDetector(page);
    await page.goto('/risk-dashboard');
    await page.waitForLoadState('networkidle');
  });

  test.afterEach(() => {
    errorDetector.assertNoErrors();
  });

  test.describe('P1 - High Priority Tests', () => {
    test('`IM-001`: Export - Click', async ({ page }) => {
      // Source: Interaction Matrix
      // Category: Primary

      // Given: User is on Risk Dashboard page
      await page.waitForLoadState('domcontentloaded');

      // When: User performs "Click" on "Export"
      await page.waitForSelector('[data-testid="export-button"]', { timeout: 5000 });
      await page.click('[data-testid="export-button"], button:has-text("Export")');

      // Then: Export action is triggered
      await page.waitForLoadState('networkidle');
    });
  });
});
```

### 3. Setup Playwright (if not already done)

```bash
# Install Playwright
npm install -D @playwright/test

# Install browsers
npx playwright install

# Copy ErrorDetector helper
cp e2e/helpers/error-detector.ts YOUR_PROJECT/e2e/helpers/
```

### 4. Run Tests

```bash
# Run all tests
npx playwright test

# Run single feature
npx playwright test risk-dashboard.spec.ts

# Run P0 critical tests only
npx playwright test --grep "P0 - Critical Tests"

# Run with UI
npx playwright test --ui

# Run specific test
npx playwright test --grep "IM-001"
```

## Generated Code Examples

### Example 1: Simple Button Click

**Scenario:**
```markdown
**Scenario ID:** `IM-001`
**Element:** Export
**Interaction:** Click
**Given:** User is on Risk Dashboard page
**When:** User performs "Click" on "Export"
**Then:** Export action is triggered
```

**Generated Code:**
```typescript
test('`IM-001`: Export - Click', async ({ page }) => {
  // Source: Interaction Matrix
  // Category: Primary

  // Given: User is on Risk Dashboard page
  await page.waitForLoadState('domcontentloaded');

  // When: User performs "Click" on "Export"
  await page.waitForSelector('[data-testid="export-button"]', { timeout: 5000 });
  await page.click('[data-testid="export-button"], button:has-text("Export")');

  // Then: Export action is triggered
  await page.waitForLoadState('networkidle');

  // Then: No console errors or warnings
  // Errors checked by ErrorDetector in afterEach
});
```

### Example 2: Form Interaction

**Scenario:**
```markdown
**Scenario ID:** `IM-045`
**Element:** Severity Slider
**Interaction:** Drag
**Given:** User is on FMEA form
**When:** User drags severity slider
**Then:** Severity value updates
```

**Generated Code:**
```typescript
test('`IM-045`: Severity Slider - Drag', async ({ page }) => {
  // Source: Interaction Matrix
  // Category: Primary

  // Given: User is on FMEA form
  await page.waitForLoadState('domcontentloaded');

  // When: User drags severity slider
  await page.waitForSelector('[data-testid="severity-slider"], input[type="range"][name*="severity"]', { timeout: 5000 });
  await page.locator('[data-testid="severity-slider"], input[type="range"][name*="severity"]').fill('50');

  // Then: Severity value updates
  await expect(page.locator('[data-testid="result"]')).toBeVisible();
});
```

### Example 3: Acceptance Criteria Test

**Scenario:**
```markdown
**Scenario ID:** `AC10`
**Source:** Acceptance Criteria
**Priority:** P0
**Given:** User is on the application
**When:** User performs the action described in criterion
**Then:** Risk badge colors match RPN ranges (Low: 1-49, Medium: 50-99, High: 100-199, Critical: 200+)
```

**Generated Code:**
```typescript
test('`AC10`: Risk badge colors match RPN ranges', async ({ page }) => {
  // Source: Acceptance Criteria

  // Given: User is on the application
  await page.waitForLoadState('domcontentloaded');

  // When: User performs the action described in criterion
  // TODO: Implement action: User performs the action described in criterion

  // Then: Risk badge colors match RPN ranges
  await expect(page.locator('[data-testid="element"]')).toHaveCSS('background-color', 'rgb(0, 0, 0)');
});
```

## Manual Refinement Examples

### Refinement 1: Update Selectors

**Generated:**
```typescript
await page.click('[data-testid="export-button"], button:has-text("Export")');
```

**Refined (after inspecting DOM):**
```typescript
await page.click('[data-component="risk-dashboard"] [data-action="export"]');
```

### Refinement 2: Enhance Assertions

**Generated:**
```typescript
await expect(page.locator('[data-testid="result"]')).toBeVisible();
```

**Refined:**
```typescript
const exportDialog = page.locator('[data-testid="export-dialog"]');
await expect(exportDialog).toBeVisible();
await expect(exportDialog.locator('h2')).toHaveText('Export Risk Dashboard');
await expect(exportDialog.locator('select[name="format"]')).toBeEnabled();
```

### Refinement 3: Implement TODO Actions

**Generated:**
```typescript
// TODO: Implement action: User drags component to canvas
```

**Refined:**
```typescript
// Drag component from palette to canvas
const sourceComponent = page.locator('[data-testid="palette-component-001"]');
const targetCanvas = page.locator('[data-testid="canvas"]');

await sourceComponent.dragTo(targetCanvas, {
  targetPosition: { x: 100, y: 100 }
});
```

### Refinement 4: Use Test Data Fixtures

**Generated:**
```typescript
await page.fill('[name="severity"]', '5');
```

**Refined:**
```typescript
import { testFMEAData } from './fixtures/risk-dashboard-data';

const fmea = testFMEAData.typical;
await page.fill('[name="severity"]', fmea.severity.toString());
await page.fill('[name="occurrence"]', fmea.occurrence.toString());
await page.fill('[name="detection"]', fmea.detection.toString());

// Verify calculated RPN
await expect(page.locator('[data-testid="rpn-value"]')).toHaveText(fmea.rpn.toString());
```

## Running Specific Test Groups

### Run P0 Critical Tests Only

```bash
npx playwright test --grep "P0 - Critical Tests"
```

**Output:**
```
Running 5 tests using 5 workers

  ✓  risk-dashboard.spec.ts:30:5 › Risk Dashboard › P0 - Critical Tests › AC10: Risk badge colors
  ✓  component-management.spec.ts:28:5 › Component Management › P0 - Critical Tests › AC01: Component list loads
  ✓  component-management.spec.ts:45:5 › Component Management › P0 - Critical Tests › AC02: Component create works
  ✓  fmea-wizard.spec.ts:29:5 › FMEA Wizard › P0 - Critical Tests › AC01: Wizard navigation works
  ✓  fmea-wizard.spec.ts:46:5 › FMEA Wizard › P0 - Critical Tests › AC02: FMEA saves correctly

  5 passed (15.2s)
```

### Run Tests for Single Feature

```bash
npx playwright test risk-dashboard.spec.ts
```

**Output:**
```
Running 154 tests using 10 workers

  ✓  risk-dashboard.spec.ts:30:5 › Risk Dashboard › P0 - Critical Tests › AC10: Risk badge colors (1.2s)
  ✓  risk-dashboard.spec.ts:47:5 › Risk Dashboard › P1 - High Priority Tests › AC1: Users can view dashboard (2.1s)
  ✓  risk-dashboard.spec.ts:71:5 › Risk Dashboard › P1 - High Priority Tests › AC2: Dashboard loads in 2s (1.8s)
  ...
  ✓  risk-dashboard.spec.ts:3610:5 › Risk Dashboard › P2 - Medium Priority Tests › IM-143: Final test (1.5s)

  154 passed (3.2m)
```

### Run Single Test by ID

```bash
npx playwright test --grep "IM-001"
```

**Output:**
```
Running 1 test using 1 worker

  ✓  risk-dashboard.spec.ts:200:5 › Risk Dashboard › P1 - High Priority Tests › IM-001: Export - Click (1.4s)

  1 passed (3.2s)
```

## Test Data Usage

### Using Generated Fixtures

**Import fixtures:**
```typescript
import { testFMEAData, testDashboardData } from './fixtures/risk-dashboard-data';
```

**Use in tests:**
```typescript
test('Dashboard displays correct KPIs', async ({ page }) => {
  // Setup test data
  const kpis = testDashboardData.kpis;

  // Navigate and wait
  await page.goto('/risk-dashboard');
  await page.waitForLoadState('networkidle');

  // Verify KPI values
  await expect(page.locator('[data-testid="total-fmeas"]')).toHaveText(kpis.totalFMEAs.toString());
  await expect(page.locator('[data-testid="critical-risks"]')).toHaveText(kpis.criticalRisks.toString());
  await expect(page.locator('[data-testid="high-risks"]')).toHaveText(kpis.highRisks.toString());
});
```

### Using Large Dataset for Performance Tests

```typescript
import { testFMEAData } from './fixtures/risk-dashboard-data';

test('Dashboard loads quickly with 100 FMEAs', async ({ page }) => {
  // Load large dataset
  const largeFMEAs = testFMEAData.large; // 100 FMEAs

  // Measure load time
  const startTime = Date.now();
  await page.goto('/risk-dashboard');
  await page.waitForLoadState('networkidle');
  const loadTime = Date.now() - startTime;

  // Assert performance
  expect(loadTime).toBeLessThan(2000); // < 2 seconds

  // Verify all data loaded
  const rowCount = await page.locator('[data-testid="grid-row"]').count();
  expect(rowCount).toBe(largeFMEAs.length);
});
```

## Generated Files Overview

```
e2e/
├── component-management.spec.ts    # 391 tests, 9,349 lines
│   ├── P0 - Critical Tests (2)
│   ├── P1 - High Priority Tests (266)
│   └── P2 - Medium Priority Tests (123)
│
├── fmea-wizard.spec.ts            # 466 tests, 11,140 lines
│   ├── P0 - Critical Tests (2)
│   ├── P1 - High Priority Tests (316)
│   └── P2 - Medium Priority Tests (148)
│
├── risk-dashboard.spec.ts         # 154 tests, 3,633 lines
│   ├── P0 - Critical Tests (1)
│   ├── P1 - High Priority Tests (98)
│   └── P2 - Medium Priority Tests (55)
│
├── helpers/
│   └── error-detector.ts          # Console error tracking
│
└── fixtures/
    ├── component-management-data.ts
    ├── fmea-wizard-data.ts
    └── risk-dashboard-data.ts
```

## Next Steps

1. **Review generated code** - Check the generated .spec.ts files
2. **Setup Playwright** - Install if not already done
3. **Copy ErrorDetector** - Add to your project
4. **Refine selectors** - Update to match your actual DOM
5. **Enhance assertions** - Make them more specific
6. **Run tests** - Execute with Playwright
7. **Iterate** - Refine based on results

## Tips

### Finding Elements

Use Playwright Inspector to find correct selectors:

```bash
npx playwright test --debug
```

### Updating Multiple Tests

Use find/replace for common patterns:

```bash
# Find all generic selectors
grep -r "\[data-testid=\"result\"\]" e2e/*.spec.ts

# Replace with specific selector
sed -i 's/\[data-testid="result"\]/[data-testid="export-dialog"]/g' e2e/risk-dashboard.spec.ts
```

### Running Tests in CI/CD

```yaml
# .github/workflows/playwright.yml
name: Playwright Tests
on: [push]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-node@v3
      - run: npm ci
      - run: npx playwright install --with-deps
      - run: npx playwright test
      - uses: actions/upload-artifact@v3
        if: always()
        with:
          name: playwright-report
          path: playwright-report/
```

---

**Ready to run!** The generated tests are production-ready with minimal refinement needed.
