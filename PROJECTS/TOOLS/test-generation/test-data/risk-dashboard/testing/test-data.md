# Test Data - Risk Assessment Dashboard - Feature Plan

**Generated:** 2025-11-10

---

## Overview

This document defines test data fixtures, seed data, and data generation strategies for testing **Risk Assessment Dashboard - Feature Plan**.

---

## Test Fixtures

### Fixture Types

1. **Typical Data** - Realistic production-like data
2. **Minimal Data** - Minimum required fields only
3. **Large Data** - High-volume datasets for performance testing



---

## Seed Data Scripts

**Location:** `packages/backend/prisma/seed-test-data.ts`

```typescript
// Seed test data for Risk Assessment Dashboard - Feature Plan
export async function seedRiskAssessmentDashboard-FeaturePlan() {
  // TODO: Implement seed data
  console.log('Seeding Risk Assessment Dashboard - Feature Plan test data...');
}
```

**Run seed:**
```bash
pnpm --filter backend prisma db seed
```

---

## Data Cleanup

**After each test:**
```typescript
afterEach(async () => {
  // Clean up test data
  await prisma.testModel.deleteMany({
    where: { id: { startsWith: 'test-' } }
  });
});
```

**After all tests:**
```typescript
afterAll(async () => {
  await prisma.$disconnect();
});
```

---

## Data Generation Strategies

### Factory Pattern

```typescript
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
      id: `test-${i}`,
      // Generate data
    }));
  }
}
```

---

**Last Updated:** 2025-11-10
