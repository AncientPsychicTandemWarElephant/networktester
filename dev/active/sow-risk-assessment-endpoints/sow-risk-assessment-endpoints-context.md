# SoW: Risk Assessment Backend Endpoints - Technical Context

**Last Updated:** 2025-11-23 14:05

## Problem Context

**Discovery:**
- User navigated to Risk Assessment Page and saw React warning about missing `key` prop
- Fixed warning by correcting field name mismatch (`detection` → `detectionLevel`, `avgRpn` → `averageRPN`)
- Discovered **two missing backend endpoints** causing 404 errors:
  1. `/api/risk-matrix/detection-distribution`
  2. `/api/risk-assessment/matrix-cell`

**Why These Endpoints Are Missing:**
- Phase 9 (Risk Assessment) was marked "100% complete" in CLAUDE.md
- Frontend hooks were implemented in `useRiskAssessment.ts`
- Backend routes were never created
- No one noticed because errors were hidden by other console noise

## Relevant File Paths

**Frontend (Already Implemented - No Changes Needed):**
```
/packages/frontend/src/hooks/useRiskAssessment.ts
  - Line 320: useDetectionDistribution() calls /api/risk-matrix/detection-distribution
  - Line 296: useRiskMatrixCell() calls /api/risk-assessment/matrix-cell

/packages/frontend/src/pages/RiskAssessmentPage.tsx
  - Line 222: Uses useDetectionDistribution() hook
  - Line 93: Uses useRiskMatrixCell() hook in modal
```

**Backend (To Be Created):**
```
/packages/backend/src/routes/riskAssessment.routes.ts  (NEW FILE)
  - Will contain matrix-cell endpoint

/packages/backend/src/routes/riskMatrix.routes.ts  (NEW FILE)
  - Will contain detection-distribution endpoint

/packages/backend/src/services/riskAssessment.service.ts  (NEW FILE)
  - Service layer functions for both endpoints

/packages/backend/src/index.ts  (MODIFY)
  - Register both routers
```

**Reference Files (Existing Patterns):**
```
/packages/backend/src/routes/causeEffect.routes.ts
  - Example of route structure, error handling, validation

/packages/backend/src/services/causeEffect.service.ts
  - Example of service layer, Prisma queries, soft delete handling
```

## Architecture Decisions

### Why Two Separate Route Files?

**Decision:** Split into `riskAssessment.routes.ts` and `riskMatrix.routes.ts`

**Rationale:**
- Frontend uses two different API base URLs:
  - `RISK_ASSESSMENT_ENDPOINT = ${API_BASE_URL}/risk-assessment`
  - `RISK_MATRIX_ENDPOINT = ${API_BASE_URL}/risk-matrix`
- This separation was intentional in Phase 9 design:
  - **risk-assessment**: Analytical endpoints (KPIs, trends, pareto)
  - **risk-matrix**: Visualization endpoints (heatmap, matrix cells, distribution)
- Splitting now maintains frontend expectations without breaking changes

**Alternative Considered:** Merge into single file
- Would require frontend changes to `useRiskAssessment.ts`
- Would break existing API contracts
- Not worth the refactoring effort

### Service Layer Design

**Pattern to Follow:**
```typescript
// Service function signature
export async function getDetectionDistribution(
  projectId: string,
  filters?: RiskDashboardFilters
): Promise<DetectionDistributionItem[]>

// Error handling
if (!projectId) throw new ServiceError('Project ID required', 400)
const project = await prisma.project.findUnique({ where: { id: projectId } })
if (!project) throw new ServiceError('Project not found', 404)

// Soft delete filter
where: {
  projectId,
  type: 'FAILURE_MODE',
  deletedAt: null,
  ...filters
}
```

### Response Format Standards

**All endpoints must return:**
```typescript
{
  success: true,
  data: <actual data>,
  // Optional metadata
  count?: number,
  timestamp?: string
}
```

**Error responses:**
```typescript
{
  success: false,
  error: string,
  statusCode: number
}
```

### Query Optimization Strategy

**Detection Distribution:**
- Use `groupBy` with `_count` and `_avg` aggregations
- Maximum 10 rows returned (detection levels 1-10)
- Include zero-count levels for complete UI rendering:
  ```typescript
  // Fill in missing levels
  const allLevels = Array.from({ length: 10 }, (_, i) => i + 1)
  return allLevels.map(level => {
    const found = results.find(r => r.detection === level)
    return {
      detectionLevel: level,
      count: found?._count || 0,
      averageRPN: found?._avg.rpn || 0
    }
  })
  ```

**Matrix Cell:**
- Direct `findMany` query with `where` filters
- Order by RPN descending (highest risk first)
- No pagination needed initially (typical cell has < 50 failures)
- Add pagination later if performance issue discovered

## Database Schema

**CauseEffect Model (Existing):**
```prisma
model CauseEffect {
  id              String   @id @default(cuid())
  projectId       String
  type            CauseEffectType  // FAILURE_MODE | ROOT_CAUSE
  description     String
  category        Category5M
  severity        Int?     // 1-10
  occurrence      Int?     // 1-10
  detection       Int?     // 1-10
  rpn             Int?     // severity × occurrence × detection
  deletedAt       DateTime?
  createdAt       DateTime @default(now())
  updatedAt       DateTime @updatedAt

  project         Project  @relation(fields: [projectId], references: [id])

  @@index([projectId])
  @@index([type])
  @@index([severity, occurrence])
  @@index([detection])
  @@index([deletedAt])
}
```

**Indexes Already Exist:**
- `projectId` - for project filtering
- `type` - for filtering FAILURE_MODE vs ROOT_CAUSE
- `severity, occurrence` - composite for matrix cell queries
- `detection` - for detection distribution groupBy
- `deletedAt` - for soft delete filtering

**No Migration Needed** - Schema is already correct.

## API Contracts

### Endpoint 1: Detection Distribution

**Request:**
```
GET /api/risk-matrix/detection-distribution?projectId=prj_01&filters={...}
```

**Response:**
```json
{
  "success": true,
  "data": [
    { "detectionLevel": 1, "count": 5, "averageRPN": 150 },
    { "detectionLevel": 2, "count": 3, "averageRPN": 120 },
    { "detectionLevel": 3, "count": 0, "averageRPN": 0 },
    ...
    { "detectionLevel": 10, "count": 12, "averageRPN": 45 }
  ]
}
```

**Frontend Usage:**
```typescript
// RiskAssessmentPage.tsx line 262
{data.map((item: any) => (
  <tr key={item.detectionLevel}>
    <td>D{item.detectionLevel}</td>
    <td>{item.count}</td>
    <td>{formatRpn(item.averageRPN)}</td>
  </tr>
))}
```

### Endpoint 2: Matrix Cell

**Request:**
```
GET /api/risk-assessment/matrix-cell?projectId=prj_01&severity=10&occurrence=5
```

**Response:**
```json
{
  "success": true,
  "data": {
    "severity": 10,
    "occurrence": 5,
    "failures": [
      {
        "id": "ce_abc123",
        "description": "Motor overheating during extended operation",
        "category": "MACHINE",
        "severity": 10,
        "occurrence": 5,
        "detection": 3,
        "rpn": 150
      },
      {
        "id": "ce_def456",
        "description": "Control board short circuit",
        "category": "MACHINE",
        "severity": 10,
        "occurrence": 5,
        "detection": 2,
        "rpn": 100
      }
    ]
  }
}
```

**Frontend Usage:**
```typescript
// RiskAssessmentPage.tsx line 171
{data.failures.map((failure: CauseEffect) => (
  <tr key={failure.id}>
    <td><EntityLink entityType="failureMode" entityId={failure.id} entityName={failure.description} /></td>
    <td>{failure.category}</td>
    <td>{failure.severity}</td>
    <td>{failure.occurrence}</td>
    <td>{failure.detection}</td>
    <td>{failure.rpn}</td>
  </tr>
))}
```

## Integration Points

**Express.js Router Registration:**
```typescript
// packages/backend/src/index.ts
import riskAssessmentRouter from './routes/riskAssessment.routes'
import riskMatrixRouter from './routes/riskMatrix.routes'

app.use('/api/risk-assessment', riskAssessmentRouter)
app.use('/api/risk-matrix', riskMatrixRouter)
```

**Service Layer Pattern:**
```typescript
// packages/backend/src/services/riskAssessment.service.ts
import { prisma } from '../lib/prisma'
import { ServiceError } from '../errors/ServiceError'

export async function getDetectionDistribution(projectId: string) {
  // Validate project exists
  // Query with groupBy
  // Fill missing levels
  // Return formatted data
}

export async function getMatrixCellFailures(projectId: string, severity: number, occurrence: number) {
  // Validate project exists
  // Validate severity/occurrence range (1-10)
  // Query failures
  // Return formatted data
}
```

## Dependencies

**Required Packages (Already Installed):**
- `@prisma/client` - Database access
- `express` - HTTP routing
- `yup` or `zod` - Request validation (optional, can use manual validation)

**Related Hooks (No Changes):**
- `useDetectionDistribution()` at `/packages/frontend/src/hooks/useRiskAssessment.ts:320`
- `useRiskMatrixCell()` at `/packages/frontend/src/hooks/useRiskAssessment.ts:281`

**Related Pages (No Changes):**
- `RiskAssessmentPage.tsx` - Consumes both hooks
- `DetectionDistribution` component - Line 221-274

## Testing Strategy

**Manual Testing:**
1. Create test data in Prisma Studio:
   - Add 5-10 failure modes with various detection levels (1-10)
   - Add 3-5 failure modes with severity=10, occurrence=5
   - Add 2-3 failure modes with severity=5, occurrence=3

2. Test detection distribution:
   ```bash
   curl "http://localhost:8001/api/risk-matrix/detection-distribution?projectId=prj_01"
   ```
   - Verify all 10 detection levels returned
   - Verify counts match database
   - Verify averageRPN calculations correct

3. Test matrix cell:
   ```bash
   curl "http://localhost:8001/api/risk-assessment/matrix-cell?projectId=prj_01&severity=10&occurrence=5"
   ```
   - Verify only failures with S=10, O=5 returned
   - Verify failures ordered by RPN descending
   - Verify all required fields present

4. Browser testing:
   - Navigate to http://localhost:4000/risk-assessment (or :4001)
   - Open DevTools → Console
   - Verify no 404 errors
   - Scroll to Detection Distribution section → verify table populated
   - Click any risk matrix cell with count > 0
   - Verify modal opens with failure list
   - Verify all failure details display correctly

**Edge Cases to Test:**
- Empty project (no failures) → empty arrays, no errors
- Project doesn't exist → 404 error
- Invalid severity/occurrence (< 1 or > 10) → 400 error
- Missing required parameters → 400 error
- Null RPN values → handle gracefully (exclude from averages)

## Known Issues / Gotchas

**Issue 1: Detection levels with zero failures**
- **Problem:** groupBy only returns levels with data
- **Solution:** Fill in missing levels 1-10 with count=0, averageRPN=0
- **Why:** Frontend expects all 10 levels for complete table rendering

**Issue 2: RPN can be null**
- **Problem:** Failures without severity/occurrence/detection have null RPN
- **Solution:** Filter out nulls in query or use `_avg` which handles nulls automatically
- **Code:**
  ```typescript
  where: {
    rpn: { not: null }  // Exclude failures with incomplete FMEA data
  }
  ```

**Issue 3: Matrix cells can have 0 failures**
- **Problem:** User might click empty cell
- **Solution:** Return empty failures array, not an error
- **Frontend:** Already handles this (shows "No failures in this cell" message)

**Issue 4: Large result sets**
- **Problem:** Matrix cell might have 100+ failures (unlikely but possible)
- **Solution:** Accept for MVP, add pagination if performance issue emerges
- **Monitor:** Log query execution time in production

## Security Considerations

**Input Validation:**
- projectId must be valid UUID format
- severity/occurrence must be integers 1-10
- Filters (if implemented) must be sanitized JSON

**Authorization:**
- Single-user app, no auth needed (per CLAUDE.md scope)
- In production, would need to verify user owns projectId

**SQL Injection:**
- Prisma parameterizes all queries automatically
- No raw SQL used
- Safe by default

## Performance Considerations

**Detection Distribution:**
- Fast: groupBy with aggregation, max 10 rows
- Indexed by: `detection`, `projectId`, `deletedAt`
- Expected latency: < 50ms

**Matrix Cell:**
- Fast for typical cells (< 20 failures)
- Could be slow for cells with 100+ failures
- Indexed by: composite `(severity, occurrence)`, `projectId`
- Expected latency: < 100ms
- **If slow:** Add pagination with limit/offset

**Query Examples:**
```sql
-- Detection Distribution (fast)
SELECT detection, COUNT(*), AVG(rpn)
FROM CauseEffect
WHERE projectId = ? AND type = 'FAILURE_MODE' AND deletedAt IS NULL
GROUP BY detection

-- Matrix Cell (fast with composite index)
SELECT *
FROM CauseEffect
WHERE projectId = ? AND severity = ? AND occurrence = ?
  AND type = 'FAILURE_MODE' AND deletedAt IS NULL
ORDER BY rpn DESC
```

## Historical Context

**Why Was This Missed?**
- Phase 9 marked "100% complete" in CLAUDE.md
- Backend implementation focused on other endpoints (KPIs, trends, pareto)
- These 2 endpoints were listed in plan but never implemented
- Frontend was completed before backend, assumed backend existed
- No E2E tests caught the 404 errors
- User discovered issue by manually navigating to Risk Assessment Page

**Lessons Learned:**
- Mark phases complete only after E2E testing
- Check browser console for 404s before marking complete
- Maintain endpoint checklist per phase
- Frontend/backend parity validation needed

## Future Enhancements (Out of Scope)

**Not Implementing Now:**
- Pagination for matrix cell (add if performance issue)
- Caching of detection distribution (low change frequency)
- WebSocket for real-time updates
- Export detection distribution to CSV/PDF
- Filter detection distribution by category/severity
- Drill-down from detection level to individual failures

**Might Add Later:**
- Unit tests for service layer functions
- Integration tests for endpoints
- E2E Playwright tests for Risk Assessment Page
