# sow-240: Enhanced Traceability Matrix - Context

**Last Updated:** 2025-11-22

---

## Relevant File Paths

**Frontend:**
- `/packages/frontend/src/pages/CoverageMatrixPage.tsx` (existing - enhance)
- `/packages/frontend/src/components/MatrixGrid.tsx` (existing - make reusable)

**Backend:**
- `/packages/backend/src/services/coverageMatrix.service.ts` (existing - add methods)

---

## Matrix Combinations

### 1. Requirements ↔ Components (Existing)
- Rows: Requirements
- Columns: Components
- Link: RequirementComponentLink

### 2. Requirements ↔ Failure Modes (NEW)
- Rows: Requirements
- Columns: Failure Modes
- Link: RequirementFailureLink
- Purpose: Which failures violate requirements

### 3. Components ↔ Test Plans (NEW)
- Rows: Components
- Columns: Test Plans / Scenarios
- Link: ScenarioComponent
- Purpose: Test coverage for components

### 4. Failure Modes ↔ Mitigations (NEW)
- Rows: Failure Modes
- Columns: Mitigations
- Link: causeEffectId in MitigationAction
- Purpose: Which failures have mitigations

---

## Coverage Calculation

```typescript
const coverage = (linkedCount / totalCount) * 100;

const coverageLevel =
  coverage >= 90 ? 'full' :    // Green
  coverage >= 50 ? 'partial' : // Yellow
  'none';                      // Red
```

---

## API Contracts

### GET /api/v1/coverage-matrix/:type

**Types:** requirements-components | requirements-failures | components-tests | failures-mitigations

**Response:**
```typescript
{
  rows: Entity[];
  columns: Entity[];
  matrix: boolean[][]; // true if link exists
  coverage: {
    overall: number;
    byRow: number[];
    byColumn: number[];
  };
}
```

---

## Excel Export

**Sheet 1:** Requirements ↔ Components
**Sheet 2:** Requirements ↔ Failures
**Sheet 3:** Components ↔ Tests
**Sheet 4:** Failures ↔ Mitigations
**Sheet 5:** Coverage Summary

---

**Last Updated:** 2025-11-22
