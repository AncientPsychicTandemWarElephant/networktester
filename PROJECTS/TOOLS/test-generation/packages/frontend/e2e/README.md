# FMEASTUDIO E2E Test Suite

Comprehensive E2E test suite for FMEASTUDIO using Playwright, covering 94 test scenarios across 5 features.

## Overview

This test suite implements Wave 1 (Quick Wins) from the TEST_EXECUTION_PLAN.md, providing comprehensive coverage of:

- **Feature 1: Database Schema Foundation** (22 scenarios)
- **Feature 2: State-Based Risk Assessment** (19 scenarios)
- **Feature 3: Operational User Stories** (17 scenarios)
- **Feature 4: Component Hierarchy System** (20 scenarios)
- **Feature 5: Risk Assessment Dashboard** (16 scenarios)

**Total: 94 P1 test scenarios**

## Test Files

```
packages/frontend/e2e/
├── helpers/
│   └── api.ts                                    # API helper functions
├── fixtures/
│   └── test-data-factory.ts                      # Test data factories
├── 01-database-schema-foundation.spec.ts         # 22 scenarios
├── 02-state-based-risk-assessment.spec.ts        # 19 scenarios
├── 03-operational-user-stories.spec.ts           # 17 scenarios
├── 04-component-hierarchy-system.spec.ts         # 20 scenarios
├── 05-risk-assessment-dashboard.spec.ts          # 16 scenarios
└── README.md                                      # This file
```

## Prerequisites

1. **Node.js** (v18 or higher)
2. **PostgreSQL** database running
3. **Backend server** running on http://localhost:8001
4. **Frontend server** running on http://localhost:4001

## Installation

```bash
# Install Playwright and dependencies
npm install -D @playwright/test
npx playwright install
```

## Running Tests

### Run All Tests

```bash
# Run all 94 test scenarios
npx playwright test

# Run with UI mode
npx playwright test --ui

# Run with headed browser (see what's happening)
npx playwright test --headed
```

### Run Specific Feature

```bash
# Database Schema Foundation (22 scenarios)
npx playwright test 01-database-schema-foundation

# State-Based Risk Assessment (19 scenarios)
npx playwright test 02-state-based-risk-assessment

# Operational User Stories (17 scenarios)
npx playwright test 03-operational-user-stories

# Component Hierarchy System (20 scenarios)
npx playwright test 04-component-hierarchy-system

# Risk Assessment Dashboard (16 scenarios)
npx playwright test 05-risk-assessment-dashboard
```

### Run Specific Test

```bash
# Run specific test by name
npx playwright test -g "DSF--S001"

# Run specific test file
npx playwright test e2e/01-database-schema-foundation.spec.ts
```

### Debug Mode

```bash
# Run in debug mode
npx playwright test --debug

# Debug specific test
npx playwright test --debug -g "DSF--S001"
```

## Test Reports

### View HTML Report

```bash
# Generate and open HTML report
npx playwright show-report
```

### View Test Results

```bash
# View test results in terminal
npx playwright test --reporter=list

# View JSON results
cat test-results.json

# View JUnit XML (for CI/CD)
cat test-results.xml
```

## Test Structure

Each test follows the **Given/When/Then** pattern:

```typescript
test('Scenario ID: Description', async ({ page }) => {
  // GIVEN: Preconditions
  await setupTestData();

  // WHEN: Action to perform
  await performAction();

  // THEN: Assertions to verify
  expect(result).toBe(expected);
});
```

## Test Data Management

### API Helpers (`helpers/api.ts`)

Provides functions for:
- Component CRUD operations
- Cause & Effect operations
- Link management
- Operational story management
- Database operations
- Cleanup utilities

Example:
```typescript
import { createComponent, cleanupTestData } from './helpers/api';

test('My test', async () => {
  const component = await createComponent({
    name: 'Test Component',
    type: 'SYSTEM',
  });

  // ... test logic ...

  await cleanupTestData();
});
```

### Test Data Factory (`fixtures/test-data-factory.ts`)

Provides factory functions for:
- Component data (System, Subsystem, Assembly, Part)
- Cause & Effect data (Failure Modes, Root Causes)
- Links and relationships
- Operational stories and steps
- Complex test scenarios

Example:
```typescript
import { createSystemData, createFailureModeData } from './fixtures/test-data-factory';

const component = await createComponent(createSystemData());
const failure = await createCauseEffect(createFailureModeData());
```

## Cleanup Strategy

Each test includes automatic cleanup:

```typescript
test.beforeEach(async () => {
  await cleanupTestData(); // Clean before test
});

test.afterEach(async () => {
  await cleanupTestData(); // Clean after test
});
```

## Configuration

See `playwright.config.ts` for:
- Browser configuration
- Timeout settings
- Parallel execution settings
- Reporter configuration
- Web server setup

## CI/CD Integration

### GitHub Actions Example

```yaml
name: E2E Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-node@v3
        with:
          node-version: '18'

      - name: Install dependencies
        run: npm ci

      - name: Install Playwright
        run: npx playwright install --with-deps

      - name: Run E2E tests
        run: npx playwright test

      - name: Upload test results
        if: always()
        uses: actions/upload-artifact@v3
        with:
          name: playwright-report
          path: playwright-report/
```

## Coverage Summary

| Feature | Scenarios | Priority | Status |
|---------|-----------|----------|--------|
| Database Schema Foundation | 22 | P1 | ✅ Implemented |
| State-Based Risk Assessment | 19 | P1 | ✅ Implemented |
| Operational User Stories | 17 | P1 | ✅ Implemented |
| Component Hierarchy System | 20 | P1 | ✅ Implemented |
| Risk Assessment Dashboard | 16 | P1 | ✅ Implemented |
| **Total** | **94** | **P1** | **✅ Complete** |

## Scenario Coverage

### Database Schema Foundation (22 scenarios)
- ✅ Prisma schema structure (3 models, 4 enums)
- ✅ Self-referencing hierarchy
- ✅ Many-to-many linking
- ✅ FMEA fields and RPN calculations
- ✅ Performance indexes
- ✅ Migration and seed data
- ✅ Data integrity and validation

### State-Based Risk Assessment (19 scenarios)
- ✅ Failure mode CRUD with IEC 60812 fields
- ✅ Multi-component linking
- ✅ State-specific S/O/D overrides
- ✅ RPN calculations (base + state-specific)
- ✅ List and matrix views
- ✅ Visual risk indicators
- ✅ Search and filtering

### Operational User Stories (17 scenarios)
- ✅ Story CRUD operations
- ✅ Steps with state assignments
- ✅ Failure linkage via off-ramps
- ✅ Mitigation layers
- ✅ Step reordering
- ✅ Story flow visualization
- ✅ Performance with complex stories

### Component Hierarchy System (20 scenarios)
- ✅ ComponentsService (12 methods)
- ✅ CRUD operations
- ✅ Hierarchy queries
- ✅ Circular reference detection
- ✅ Max depth validation (10 levels)
- ✅ Sibling reordering
- ✅ Cascade deletes
- ✅ Orphan prevention
- ✅ Transaction atomicity

### Risk Assessment Dashboard (16 scenarios)
- ✅ Load performance (< 2s)
- ✅ KPI calculations
- ✅ Pareto chart (80/20)
- ✅ Real-time updates
- ✅ Drill-down interactions
- ✅ Export functionality
- ✅ Accessibility
- ✅ Cross-browser testing

## Best Practices

1. **Independent Tests**: Each test cleans up after itself
2. **Atomic Tests**: Tests focus on single scenarios
3. **Clear Naming**: Test IDs match scenario IDs from test-scenarios.md
4. **Proper Waits**: Uses Playwright's auto-waiting features
5. **Error Handling**: Handles async operations properly
6. **Data Cleanup**: Automatic cleanup in beforeEach/afterEach
7. **Meaningful Assertions**: All "Then" checklist items implemented

## Troubleshooting

### Tests Failing Due to Timeout

```bash
# Increase timeout
npx playwright test --timeout=120000
```

### Backend Not Running

```bash
# Check backend is accessible
curl http://localhost:8001/api/health

# Start backend manually
npm run dev:backend
```

### Database Connection Issues

```bash
# Check PostgreSQL is running
psql -h localhost -U postgres -l

# Reset database
npm run db:reset
```

### Port Already in Use

```bash
# Kill process on port 8001
lsof -ti:8001 | xargs kill -9

# Kill process on port 4001
lsof -ti:4001 | xargs kill -9
```

## Performance Tips

1. **Run in Headless Mode**: Faster execution
   ```bash
   npx playwright test --headed=false
   ```

2. **Disable Video Recording**: Save disk space
   ```typescript
   // In playwright.config.ts
   use: { video: 'off' }
   ```

3. **Run Specific Features**: Test incrementally
   ```bash
   npx playwright test 01-database-schema-foundation
   ```

4. **Use API for Setup**: Faster than UI interactions
   ```typescript
   // Use API helpers instead of UI clicks
   await createComponent(data);
   ```

## Contributing

When adding new tests:

1. Follow the existing file structure
2. Use the Given/When/Then pattern
3. Add cleanup in afterEach
4. Use API helpers for data setup
5. Use test data factories for consistent data
6. Add meaningful test descriptions
7. Update this README if adding new features

## Support

For issues or questions:
- Check the test logs: `cat playwright-report/index.html`
- Review failed screenshots in `test-results/`
- Run in debug mode: `npx playwright test --debug`

## License

Same as FMEASTUDIO project.
