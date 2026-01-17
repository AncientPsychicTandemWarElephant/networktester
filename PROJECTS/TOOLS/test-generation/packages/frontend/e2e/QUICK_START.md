# FMEASTUDIO E2E Tests - Quick Start Guide

**Total Tests:** 94 scenarios across 5 features
**Framework:** Playwright
**Status:** ✅ Ready to Run

---

## 🚀 Quick Commands

### Run All Tests
```bash
npx playwright test
```

### Run with UI (Interactive Mode)
```bash
npx playwright test --ui
```

### Run Specific Feature
```bash
# Database Schema Foundation (22 tests)
npx playwright test 01-database-schema-foundation

# State-Based Risk Assessment (19 tests)
npx playwright test 02-state-based-risk-assessment

# Operational User Stories (17 tests)
npx playwright test 03-operational-user-stories

# Component Hierarchy System (20 tests)
npx playwright test 04-component-hierarchy-system

# Risk Assessment Dashboard (16 tests)
npx playwright test 05-risk-assessment-dashboard
```

### Run Single Test
```bash
npx playwright test -g "DSF--S001"
```

### Debug Mode
```bash
npx playwright test --debug
```

### View Report
```bash
npx playwright show-report
```

---

## 📋 Prerequisites Checklist

Before running tests, ensure:

- [ ] Node.js installed (v18+)
- [ ] Dependencies installed (`npm install`)
- [ ] Playwright installed (`npx playwright install`)
- [ ] PostgreSQL running
- [ ] Backend running on http://localhost:8001
- [ ] Frontend running on http://localhost:4001

### Quick Check Script
```bash
# Check services are running
curl http://localhost:8001/api/health  # Backend
curl http://localhost:4001              # Frontend
```

---

## 📁 Test Files Overview

| File | Scenarios | Focus |
|------|-----------|-------|
| `01-database-schema-foundation.spec.ts` | 22 | Prisma, DB, Schema |
| `02-state-based-risk-assessment.spec.ts` | 19 | FMEA, Risk, RPN |
| `03-operational-user-stories.spec.ts` | 17 | Stories, Workflows |
| `04-component-hierarchy-system.spec.ts` | 20 | Components, Hierarchy |
| `05-risk-assessment-dashboard.spec.ts` | 16 | Dashboard, Analytics |

---

## 🎯 Common Test Patterns

### Using API Helpers
```typescript
import { createComponent, cleanupTestData } from './helpers/api';

test('My test', async () => {
  // Create test data
  const component = await createComponent({
    name: 'Test Component',
    type: 'SYSTEM',
  });

  // Your test logic...

  // Cleanup
  await cleanupTestData();
});
```

### Using Test Data Factories
```typescript
import { createSystemData, createFailureModeData } from './fixtures/test-data-factory';

// Generate test data
const componentData = createSystemData();
const failureData = createFailureModeData();

// Create via API
const component = await createComponent(componentData);
const failure = await createCauseEffect(failureData);
```

---

## 🔍 Debugging Tips

### View Browser While Testing
```bash
npx playwright test --headed
```

### Slow Down Test Execution
```bash
npx playwright test --headed --slow-mo=1000
```

### Generate Code (Record Actions)
```bash
npx playwright codegen http://localhost:4001
```

### Check Screenshots on Failure
Screenshots saved to: `test-results/`

### View Traces
```bash
npx playwright show-trace trace.zip
```

---

## 📊 Test Reports

### HTML Report (Best for Humans)
```bash
npx playwright show-report
```

### JSON Report (Best for Scripts)
```bash
cat test-results.json | jq
```

### JUnit XML (Best for CI/CD)
```bash
cat test-results.xml
```

---

## ⚙️ Configuration Options

### Run Tests in Parallel
```bash
npx playwright test --workers=4
```

### Run Only Failed Tests
```bash
npx playwright test --last-failed
```

### Run Tests by Tag
```bash
npx playwright test --grep @performance
```

### Run Tests by File Pattern
```bash
npx playwright test e2e/01-*.spec.ts
```

---

## 🛠️ Troubleshooting

### "Backend not running"
```bash
# Start backend
npm run dev:backend

# Or check if running
curl http://localhost:8001/api/health
```

### "Frontend not running"
```bash
# Start frontend
npm run dev:frontend

# Or check if running
curl http://localhost:4001
```

### "Database connection failed"
```bash
# Check PostgreSQL
psql -h localhost -U postgres -l

# Reset database
npm run db:reset
```

### "Port already in use"
```bash
# Kill process on port 8001
lsof -ti:8001 | xargs kill -9

# Kill process on port 4001
lsof -ti:4001 | xargs kill -9
```

### "Tests timing out"
```bash
# Increase timeout
npx playwright test --timeout=120000
```

---

## 📚 Learn More

- **Full Documentation:** See `README.md`
- **Implementation Details:** See `TEST_IMPLEMENTATION_SUMMARY.md`
- **Playwright Docs:** https://playwright.dev
- **Test Scenarios:** See `~/dev/active/*/testing/test-scenarios.md`

---

## 🎓 Example Workflows

### 1. Run Tests Before Commit
```bash
# Quick smoke test
npx playwright test 01-database-schema-foundation

# All tests
npx playwright test
```

### 2. Debug Failing Test
```bash
# Run specific test in debug mode
npx playwright test --debug -g "DSF--S001"

# Or use UI mode
npx playwright test --ui
```

### 3. Generate Test Report
```bash
# Run tests
npx playwright test

# View report
npx playwright show-report
```

### 4. Test Specific Feature
```bash
# Test dashboard only
npx playwright test 05-risk-assessment-dashboard --headed
```

---

## 💡 Pro Tips

1. **Use UI Mode for Development**
   ```bash
   npx playwright test --ui
   ```
   Interactive, visual, step-through debugging

2. **Filter Tests with Grep**
   ```bash
   npx playwright test -g "RPN calculation"
   ```
   Run only tests matching pattern

3. **Run Single Worker for Debugging**
   ```bash
   npx playwright test --workers=1
   ```
   Prevents parallel execution issues

4. **Clean Test Data Before Running**
   ```bash
   curl -X POST http://localhost:8001/api/reset-database
   ```

5. **Check Test Status Quickly**
   ```bash
   npx playwright test --reporter=list
   ```
   Minimal output, just pass/fail

---

## 📞 Need Help?

- **Check logs:** `test-results/` directory
- **View screenshots:** Screenshots on failure
- **Read traces:** Detailed execution traces
- **Full docs:** `README.md` and `TEST_IMPLEMENTATION_SUMMARY.md`

---

**Happy Testing!** 🎉

All 94 scenarios are ready to run. Start with:
```bash
npx playwright test --ui
```
