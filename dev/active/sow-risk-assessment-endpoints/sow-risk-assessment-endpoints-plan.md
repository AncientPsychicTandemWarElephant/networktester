# SoW: Risk Assessment Backend Endpoints Implementation

**Created:** 2025-11-23
**Status:** PLANNED
**Estimated Time:** 2-3 hours
**Priority:** P1 (High) - Blocking Risk Assessment Page functionality

## Executive Summary

The Risk Assessment Page frontend is implemented and expects two backend endpoints that don't exist:
1. `/api/risk-matrix/detection-distribution` - Returns failure count and average RPN per detection level (1-10)
2. `/api/risk-assessment/matrix-cell` - Returns all failures for a specific severity×occurrence cell

This SoW implements these missing endpoints to eliminate 404 errors and enable full Risk Assessment Page functionality.

## Problem Statement

**Current Issue:**
- Frontend hooks `useDetectionDistribution()` and `useRiskMatrixCell()` are calling backend endpoints that don't exist
- Browser console shows 404 errors when navigating to Risk Assessment Page
- Detection Distribution table and Risk Matrix cell details are non-functional

**Root Cause:**
- Phase 9 (Risk Assessment) backend implementation incomplete
- Frontend was implemented but backend routes were never added

**Impact:**
- Users cannot view detection level distribution data
- Users cannot click risk matrix cells to see detailed failure information
- Core FMEA risk analysis functionality is broken

## Implementation Phases

### Phase 1: Backend Routes Setup (30-45 mins)

**Tasks:**
- [ ] Create `/packages/backend/src/routes/riskAssessment.routes.ts` file
- [ ] Create `/packages/backend/src/routes/riskMatrix.routes.ts` file
- [ ] Register both routers in `/packages/backend/src/index.ts`
- [ ] Verify route mounting with curl tests

**Deliverables:**
- Two new route files with proper Express.js structure
- Routes registered at `/api/risk-assessment` and `/api/risk-matrix`

### Phase 2: Detection Distribution Endpoint (45-60 mins)

**Tasks:**
- [ ] Create service function `getDetectionDistribution(projectId, filters?)` in service layer
- [ ] Implement Prisma query to aggregate failures by detection level (1-10)
- [ ] Calculate count and average RPN for each detection level
- [ ] Add route handler `GET /api/risk-matrix/detection-distribution`
- [ ] Add query parameter validation (projectId required, filters optional)
- [ ] Test endpoint with curl

**Response Format:**
```typescript
{
  success: true,
  data: [
    { detectionLevel: 1, count: 5, averageRPN: 150 },
    { detectionLevel: 2, count: 8, averageRPN: 120 },
    // ... up to detection level 10
  ]
}
```

**Prisma Query Pattern:**
```typescript
const results = await prisma.causeEffect.groupBy({
  by: ['detection'],
  where: {
    projectId,
    type: 'FAILURE_MODE',
    deletedAt: null,
    ...filters
  },
  _count: true,
  _avg: { rpn: true }
})
```

### Phase 3: Matrix Cell Endpoint (45-60 mins)

**Tasks:**
- [ ] Create service function `getMatrixCellFailures(projectId, severity, occurrence, filters?)` in service layer
- [ ] Implement Prisma query to find all failures matching S×O criteria
- [ ] Include full failure details (description, category, S, O, D, RPN)
- [ ] Add route handler `GET /api/risk-assessment/matrix-cell`
- [ ] Add query parameter validation (projectId, severity, occurrence all required)
- [ ] Test endpoint with curl

**Response Format:**
```typescript
{
  success: true,
  data: {
    severity: 10,
    occurrence: 5,
    failures: [
      {
        id: 'ce_...',
        description: 'Motor overheating',
        category: 'MACHINE',
        severity: 10,
        occurrence: 5,
        detection: 3,
        rpn: 150
      },
      // ... all failures with S=10, O=5
    ]
  }
}
```

**Prisma Query Pattern:**
```typescript
const failures = await prisma.causeEffect.findMany({
  where: {
    projectId,
    type: 'FAILURE_MODE',
    severity,
    occurrence,
    deletedAt: null,
    ...filters
  },
  select: {
    id: true,
    description: true,
    category: true,
    severity: true,
    occurrence: true,
    detection: true,
    rpn: true
  },
  orderBy: { rpn: 'desc' }
})
```

### Phase 4: Testing & Validation (30 mins)

**Tasks:**
- [ ] Test detection distribution endpoint with curl (all detection levels 1-10)
- [ ] Test matrix cell endpoint with various S×O combinations
- [ ] Verify empty results when no failures match criteria
- [ ] Test with projectId filter
- [ ] Open browser and navigate to Risk Assessment Page
- [ ] Verify no 404 errors in console
- [ ] Verify Detection Distribution table renders with data
- [ ] Click risk matrix cells and verify modal shows correct failures
- [ ] Test with empty project (verify empty state UI)

## Success Criteria

- [ ] Route `/api/risk-matrix/detection-distribution` returns 200 with correct data
- [ ] Route `/api/risk-assessment/matrix-cell` returns 200 with correct data
- [ ] No 404 errors in browser console on Risk Assessment Page
- [ ] Detection Distribution table displays all 10 detection levels
- [ ] Risk Matrix cells show correct failure counts
- [ ] Clicking matrix cell opens modal with detailed failures
- [ ] Empty states display correctly when no data exists
- [ ] TypeScript compilation passes with no errors
- [ ] Backend starts without errors

## Technical Considerations

**Service Layer:**
- Create `/packages/backend/src/services/riskAssessment.service.ts` if doesn't exist
- Use existing Prisma client pattern from other services
- Apply soft delete filter (`deletedAt: null`) to all queries
- Handle projectId validation (throw 404 if project doesn't exist)

**Error Handling:**
- Invalid projectId → 404 "Project not found"
- Invalid severity/occurrence → 400 "Invalid parameters"
- Missing required params → 400 "Missing required parameter"
- Database errors → 500 with generic error message

**Query Optimization:**
- Use `groupBy` for detection distribution (efficient aggregation)
- Use indexes on `projectId`, `severity`, `occurrence`, `detection` fields
- Limit result size if needed (detection distribution max 10 rows, matrix cell could have many)

**Testing Strategy:**
- Manual curl tests for each endpoint
- Browser testing with DevTools console open
- Test with real project data from Prisma Studio
- Verify data matches expected format from frontend hooks

## Dependencies

**Required:**
- Prisma schema must have `CauseEffect` model with fields: `projectId`, `type`, `severity`, `occurrence`, `detection`, `rpn`, `deletedAt`
- Frontend hooks already implemented (no changes needed)

**Blocked By:**
- None (can implement immediately)

**Blocks:**
- Risk Assessment Page full functionality
- User ability to analyze detection effectiveness
- User ability to drill into risk matrix cells

## Estimated Timeline

- **Phase 1:** 30-45 mins (route setup)
- **Phase 2:** 45-60 mins (detection distribution)
- **Phase 3:** 45-60 mins (matrix cell)
- **Phase 4:** 30 mins (testing)

**Total: 2.5-3.5 hours**

## Risk Assessment

**Low Risk:**
- Straightforward Prisma queries following existing patterns
- Frontend already implemented and expecting these exact endpoints
- No database migrations needed
- No breaking changes to existing functionality

**Potential Issues:**
- Performance: Large datasets might need pagination (add later if needed)
- Edge cases: Empty detection levels should return count=0, averageRPN=0
- Null handling: Some failures might have null RPN values (filter or handle gracefully)

## Files to Create/Modify

**Create:**
- `/packages/backend/src/routes/riskAssessment.routes.ts` (new file, ~100 lines)
- `/packages/backend/src/routes/riskMatrix.routes.ts` (new file, ~80 lines)
- `/packages/backend/src/services/riskAssessment.service.ts` (new file, ~150 lines)

**Modify:**
- `/packages/backend/src/index.ts` (register 2 new routers, +6 lines)

**Total New Code:** ~330 lines

## Notes

- This SoW only implements the 2 missing endpoints causing 404s
- Other risk assessment endpoints (KPIs, trends, etc.) may also be missing but not causing immediate errors
- Follow existing patterns from `/packages/backend/src/routes/causeEffect.routes.ts` for consistency
- Use same error handling middleware and response format as other routes
