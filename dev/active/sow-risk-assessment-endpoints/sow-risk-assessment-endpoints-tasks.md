# SoW: Risk Assessment Backend Endpoints - Task Checklist

**Last Updated:** 2025-11-23 14:05
**Status:** READY TO START

## Task Checklist

### Phase 1: Backend Routes Setup (30-45 mins)

#### Task 1.1: Create Risk Assessment Routes File
- [ ] Create `/packages/backend/src/routes/riskAssessment.routes.ts`
- [ ] Add Express.js router boilerplate
- [ ] Add JSDoc header comment describing purpose
- [ ] Export router as default

#### Task 1.2: Create Risk Matrix Routes File
- [ ] Create `/packages/backend/src/routes/riskMatrix.routes.ts`
- [ ] Add Express.js router boilerplate
- [ ] Add JSDoc header comment describing purpose
- [ ] Export router as default

#### Task 1.3: Register Routers
- [ ] Open `/packages/backend/src/index.ts`
- [ ] Import both routers
- [ ] Mount at `/api/risk-assessment` and `/api/risk-matrix`
- [ ] Verify no TypeScript errors

#### Task 1.4: Test Route Registration
- [ ] Start backend: `cd packages/backend && pnpm dev`
- [ ] Test 404 response (confirms route exists):
  ```bash
  curl -i http://localhost:8001/api/risk-matrix/detection-distribution
  curl -i http://localhost:8001/api/risk-assessment/matrix-cell
  ```
- [ ] Verify 404 or "Route not found" (not "Cannot GET")

---

### Phase 2: Detection Distribution Endpoint (45-60 mins)

#### Task 2.1: Create Service Function Stub
- [ ] Create `/packages/backend/src/services/riskAssessment.service.ts`
- [ ] Import Prisma client
- [ ] Import ServiceError class
- [ ] Add `getDetectionDistribution()` function signature:
  ```typescript
  export async function getDetectionDistribution(
    projectId: string,
    filters?: any
  ): Promise<Array<{ detectionLevel: number; count: number; averageRPN: number }>>
  ```

#### Task 2.2: Implement Project Validation
- [ ] Validate projectId is provided (throw 400 if missing)
- [ ] Query project existence with Prisma
- [ ] Throw 404 ServiceError if project not found

#### Task 2.3: Implement Detection Distribution Query
- [ ] Use Prisma `groupBy` on CauseEffect model
- [ ] Group by `detection` field
- [ ] Add where clause:
  - `projectId` equals parameter
  - `type` equals 'FAILURE_MODE'
  - `deletedAt` is null
- [ ] Calculate `_count` and `_avg: { rpn: true }`
- [ ] Map results to `{ detectionLevel, count, averageRPN }` format

#### Task 2.4: Fill Missing Detection Levels
- [ ] Create array of all levels 1-10
- [ ] For each level, find matching result or default to count=0, avgRPN=0
- [ ] Return complete array with all 10 levels

#### Task 2.5: Add Route Handler
- [ ] Open `/packages/backend/src/routes/riskMatrix.routes.ts`
- [ ] Import service function
- [ ] Add GET `/detection-distribution` route
- [ ] Parse query params (projectId, filters)
- [ ] Call service function
- [ ] Return response: `{ success: true, data: results }`
- [ ] Add error handling with try/catch

#### Task 2.6: Test Detection Distribution
- [ ] Test with curl:
  ```bash
  curl "http://localhost:8001/api/risk-matrix/detection-distribution?projectId=prj_01"
  ```
- [ ] Verify response has all 10 detection levels
- [ ] Verify response format matches API contract
- [ ] Test with invalid projectId → verify 404 error
- [ ] Test with missing projectId → verify 400 error

---

### Phase 3: Matrix Cell Endpoint (45-60 mins)

#### Task 3.1: Create Service Function
- [ ] Open `/packages/backend/src/services/riskAssessment.service.ts`
- [ ] Add `getMatrixCellFailures()` function signature:
  ```typescript
  export async function getMatrixCellFailures(
    projectId: string,
    severity: number,
    occurrence: number,
    filters?: any
  ): Promise<{ severity: number; occurrence: number; failures: CauseEffect[] }>
  ```

#### Task 3.2: Implement Parameter Validation
- [ ] Validate projectId provided (throw 400 if missing)
- [ ] Validate severity is number 1-10 (throw 400 if invalid)
- [ ] Validate occurrence is number 1-10 (throw 400 if invalid)
- [ ] Query project existence
- [ ] Throw 404 if project not found

#### Task 3.3: Implement Matrix Cell Query
- [ ] Use Prisma `findMany` on CauseEffect model
- [ ] Add where clause:
  - `projectId` equals parameter
  - `type` equals 'FAILURE_MODE'
  - `severity` equals parameter
  - `occurrence` equals parameter
  - `deletedAt` is null
- [ ] Select fields: id, description, category, severity, occurrence, detection, rpn
- [ ] Order by `rpn` descending (highest risk first)

#### Task 3.4: Format Response
- [ ] Return object with:
  - `severity` (from parameter)
  - `occurrence` (from parameter)
  - `failures` (array from query)

#### Task 3.5: Add Route Handler
- [ ] Open `/packages/backend/src/routes/riskAssessment.routes.ts`
- [ ] Import service function
- [ ] Add GET `/matrix-cell` route
- [ ] Parse query params (projectId, severity, occurrence, filters)
- [ ] Validate severity/occurrence are integers
- [ ] Call service function
- [ ] Return response: `{ success: true, data: result }`
- [ ] Add error handling with try/catch

#### Task 3.6: Test Matrix Cell
- [ ] Test with curl:
  ```bash
  curl "http://localhost:8001/api/risk-assessment/matrix-cell?projectId=prj_01&severity=10&occurrence=5"
  ```
- [ ] Verify response contains severity, occurrence, failures array
- [ ] Verify failures match S×O criteria
- [ ] Verify failures ordered by RPN descending
- [ ] Test with cell that has 0 failures → verify empty array (not error)
- [ ] Test with invalid severity (0 or 11) → verify 400 error
- [ ] Test with missing parameters → verify 400 error

---

### Phase 4: Testing & Validation (30 mins)

#### Task 4.1: Comprehensive Backend Testing
- [ ] Restart backend to ensure fresh start
- [ ] Test detection distribution with real project:
  ```bash
  curl "http://localhost:8001/api/risk-matrix/detection-distribution?projectId=<real-id>"
  ```
- [ ] Verify all 10 levels returned
- [ ] Test matrix cell with real data:
  ```bash
  curl "http://localhost:8001/api/risk-assessment/matrix-cell?projectId=<real-id>&severity=5&occurrence=5"
  ```
- [ ] Verify response matches expected format

#### Task 4.2: Frontend Integration Testing
- [ ] Ensure frontend is running: `cd packages/frontend && pnpm dev`
- [ ] Open browser to Risk Assessment Page: http://localhost:4000/risk-assessment (or :4001)
- [ ] Open DevTools → Console tab
- [ ] **Check for 404 errors** - should be GONE
- [ ] Scroll to "Detection Level Distribution" section
- [ ] Verify table displays all 10 detection levels
- [ ] Verify counts and average RPNs display correctly

#### Task 4.3: Risk Matrix Cell Modal Testing
- [ ] On Risk Assessment Page, locate risk matrix (10×10 grid)
- [ ] Click on a cell with count > 0 (shows number in cell)
- [ ] Verify modal opens with title "Risk Matrix Cell: S{x} × O{y}"
- [ ] Verify modal shows:
  - Severity value
  - Occurrence value
  - Total Failures count
  - Risk Level badge (critical/high/medium/low)
- [ ] Verify failures table displays:
  - Description column with EntityLink
  - Category column
  - S, O, D columns
  - RPN column
  - Test Plans link
- [ ] Click on failure description link → verify navigation works
- [ ] Close modal with X button
- [ ] Click on empty cell (count = 0) → verify modal shows "No failures in this cell"

#### Task 4.4: Empty State Testing
- [ ] Test with empty project (no failure modes):
  ```bash
  # Create empty project in Prisma Studio if needed
  ```
- [ ] Navigate to Risk Assessment Page for empty project
- [ ] Verify Detection Distribution shows all 10 levels with count=0
- [ ] Verify risk matrix cells all show empty (no counts)
- [ ] Verify no JavaScript errors in console

#### Task 4.5: Error Handling Verification
- [ ] Test with invalid projectId in URL
- [ ] Verify graceful error handling (no crashes)
- [ ] Test backend with malformed requests:
  ```bash
  curl "http://localhost:8001/api/risk-assessment/matrix-cell?severity=99"
  curl "http://localhost:8001/api/risk-matrix/detection-distribution"
  ```
- [ ] Verify 400 errors returned

#### Task 4.6: TypeScript Validation
- [ ] Run TypeScript check: `cd packages/backend && pnpm typecheck`
- [ ] Verify no compilation errors
- [ ] If errors, fix and re-run

#### Task 4.7: Performance Check
- [ ] Check backend response times in Network tab
- [ ] Detection distribution should be < 100ms
- [ ] Matrix cell should be < 200ms
- [ ] If slower, note for optimization later

---

## Completion Checklist

- [ ] Both route files created and registered
- [ ] Service layer implemented with proper error handling
- [ ] All curl tests pass with expected responses
- [ ] Browser console has no 404 errors for these endpoints
- [ ] Detection Distribution table renders correctly
- [ ] Risk Matrix cell modal works with real data
- [ ] Empty states handled gracefully
- [ ] TypeScript compilation passes
- [ ] Backend starts without errors
- [ ] Performance is acceptable (< 200ms per request)

## Blockers

_Document any blockers encountered during implementation:_

- None identified yet

## Notes

_Add notes during implementation:_

- **2025-11-23 14:05:** Dev-docs created, ready to start Phase 1

## Test Data Setup

_If test data needed, document IDs here:_

**Test Project ID:** (to be filled)

**Test Failures:**
- Detection Level 1: (count, IDs)
- Detection Level 5: (count, IDs)
- Detection Level 10: (count, IDs)

**Matrix Cell Test Cases:**
- S=10, O=5: (expected count, IDs)
- S=5, O=5: (expected count, IDs)
- S=1, O=1: (expected count, IDs)

## Time Tracking

_Track actual time spent per phase:_

- **Phase 1:** ___ minutes (target: 30-45)
- **Phase 2:** ___ minutes (target: 45-60)
- **Phase 3:** ___ minutes (target: 45-60)
- **Phase 4:** ___ minutes (target: 30)
- **Total:** ___ minutes (target: 150-210)

## Next Steps After Completion

1. [ ] Update this task file with completion timestamp
2. [ ] Move dev-docs to `~/dev/completed/` directory
3. [ ] Update CLAUDE.md Phase 9 status (confirm truly 100% complete)
4. [ ] Check for other missing risk assessment endpoints
5. [ ] Consider writing E2E tests for Risk Assessment Page
