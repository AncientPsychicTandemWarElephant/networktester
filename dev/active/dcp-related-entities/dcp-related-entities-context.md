# DCP Related Entities - Technical Context

**Last Updated:** 2025-11-24

## Overview

This document contains critical technical context for implementing the DCP Related Entities endpoints. It documents file paths, architecture decisions, database schemas, API contracts, and integration points.

## Relevant File Paths

### Backend Files (Primary Work Area)

**Routes:**
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/routes/designChangeProposals.routes.ts`
  - Current line count: ~210 lines
  - Add three new GET endpoints here
  - Located after existing CRUD endpoints

**Services:**
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/services/DesignChangeProposalService.ts`
  - Current line count: 452 lines
  - Add three new service methods at end of file (after line 452)
  - Existing link methods at lines 356-417 provide reference pattern

**Database Schema:**
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/prisma/schema.prisma`
  - DCPFailureLink model (defined)
  - DCPRequirementLink model (defined)
  - Check for DCPTestPlanLink model (may not exist)

### Frontend Files (Reference Only - No Changes Needed)

**Components:**
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/dcp/DCPManager.tsx`
  - Lines 255-326: Three RelatedEntitiesPanel components already configured
  - Line 270-278: Addressed Failure Modes panel
  - Line 294-301: Affected Requirements panel
  - Line 317-323: Related Test Plans panel

**Shared Component:**
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/RelatedEntitiesPanel.tsx`
  - Generic panel that calls API based on props
  - No changes needed - works once backend returns 200

### Reference Implementations

**Similar Endpoints (Copy Pattern From):**
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/routes/requirements.routes.ts`
  - Lines 411-531: Five related entity endpoints
  - Line 411-452: GET /:requirementId/components (BEST REFERENCE)
  - Shows proper error handling, response format, Prisma queries

- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/routes/components.routes.ts`
  - Lines 297-361: Three related entity endpoints
  - Line 297-329: GET /:componentId/failures (uses CauseEffect relationship)

**Service Layer Example:**
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/services/ComponentsService.ts`
  - Lines 245-280: getLinkedFailures method
  - Shows proper Prisma include syntax and data transformation

## Architecture Decisions

### Decision 1: No Frontend Changes Required

**Context:** The frontend RelatedEntitiesPanel is generic and already configured correctly in DCPManager.tsx. It makes API calls based on props passed in.

**Decision:** Only implement backend endpoints. No frontend modifications needed.

**Rationale:**
- Frontend code at DCPManager.tsx:270-323 already exists and is correct
- RelatedEntitiesPanel calls API using sourceEntityType/sourceEntityId/targetEntityType props
- Once backend returns 200 OK, panels will automatically populate
- Reduces scope and prevents introducing new bugs

**Implications:**
- Faster implementation (4-6 hours vs 6-8 hours)
- Lower risk (no UI changes)
- Follow existing API contract exactly

### Decision 2: Use Service Layer Methods

**Context:** DesignChangeProposalService.ts already has addFailureLink/removeFailureLink and addRequirementLink/removeRequirementLink methods (lines 356-417).

**Decision:** Add getLinkedFailureModes, getLinkedRequirements, getLinkedTestPlans methods to service layer instead of putting logic directly in routes.

**Rationale:**
- Consistent with existing service architecture
- Separation of concerns (routes handle HTTP, services handle business logic)
- Easier to test service methods in isolation
- Reusable if other parts of code need same data

**Implications:**
- Slightly more code to write (service methods + route handlers)
- Better maintainability
- Consistent with project patterns

### Decision 3: Standard Response Format

**Context:** All existing related entity endpoints return `{ success: true, data: [], total: number }` format (seen in requirements.routes.ts:445).

**Decision:** Use exact same response format for consistency.

**Rationale:**
- Frontend RelatedEntitiesPanel expects this format
- Consistency across all API endpoints
- Total field enables pagination in future

**Implications:**
- Must transform Prisma results to match format
- Include total field even if not using pagination yet

### Decision 4: Soft Delete Filtering

**Context:** All database queries in FMEASTUDIO use soft deletes (deletedAt: null) to filter out deleted records.

**Decision:** Apply deletedAt: null filter to all Prisma queries.

**Rationale:**
- Prevents showing deleted failure modes/requirements/test plans
- Consistent with all other endpoints
- Database uses soft deletes throughout

**Implications:**
- Every Prisma where clause must include deletedAt: null
- Both for DCP lookup and for linked entities

### Decision 5: Test Plan Linking Strategy (PENDING)

**Context:** Database schema may not have DCPTestPlanLink table. Test plans might link through requirements or failure modes.

**Decision:** DEFERRED - Investigate during implementation Phase 1, Task 3.

**Options:**
1. **Option A:** Direct DCPTestPlanLink table exists (easiest)
2. **Option B:** Link through requirements: DCP → DCPRequirementLink → Requirement → RequirementTestPlanLink → TestPlan
3. **Option C:** Link through failure modes: DCP → DCPFailureLink → CauseEffect → (check for links to test plans)
4. **Option D:** Return empty array for now, implement linking later

**Rationale:**
- Need to check schema.prisma to determine which relationships exist
- Implementation approach changes based on available relationships
- Can still complete failure modes and requirements endpoints regardless

**Next Step:** Check packages/backend/prisma/schema.prisma for TestPlan model and linking tables

## Database Schema

### DCPFailureLink Table

**Purpose:** Links Design Change Proposals to Failure Modes (CauseEffect table)

```prisma
model DCPFailureLink {
  id                 String                 @id @default(uuid())
  dcpId              String
  failureId          String
  addressesHow       String?               // Optional: How this DCP addresses the failure
  expectedImpact     String?               // Optional: Expected impact description
  createdAt          DateTime              @default(now())
  deletedAt          DateTime?             // Soft delete

  DesignChangeProposal  DesignChangeProposal  @relation(fields: [dcpId], references: [id])
  CauseEffect           CauseEffect           @relation(fields: [failureId], references: [id])

  @@index([dcpId])
  @@index([failureId])
}
```

**Query Pattern:**
```typescript
const links = await prisma.dCPFailureLink.findMany({
  where: { dcpId, deletedAt: null },
  include: {
    CauseEffect: {
      select: {
        id: true,
        description: true,
        category: true,
        severity: true,
        occurrence: true,
        detection: true,
        rpn: true,
        // ... other fields
      }
    }
  }
});
```

**Important:** Relationship name is `CauseEffect`, not `FailureMode` (common mistake)

### DCPRequirementLink Table

**Purpose:** Links Design Change Proposals to Requirements

```prisma
model DCPRequirementLink {
  id                 String                 @id @default(uuid())
  dcpId              String
  requirementId      String
  satisfiesHow       String?               // Optional: How this DCP satisfies the requirement
  createdAt          DateTime              @default(now())
  deletedAt          DateTime?             // Soft delete

  DesignChangeProposal  DesignChangeProposal  @relation(fields: [dcpId], references: [id])
  Requirement           Requirement           @relation(fields: [requirementId], references: [id])

  @@index([dcpId])
  @@index([requirementId])
}
```

**Query Pattern:**
```typescript
const links = await prisma.dCPRequirementLink.findMany({
  where: { dcpId, deletedAt: null },
  include: {
    Requirement: {
      select: {
        id: true,
        requirementId: true, // Custom ID field
        name: true,
        description: true,
        status: true,
        priority: true,
        createdAt: true,
        updatedAt: true,
      }
    }
  }
});
```

### Test Plan Linking (TO BE DETERMINED)

**Check for these models in schema.prisma:**
1. `DCPTestPlanLink` - Direct link (preferred if exists)
2. `TestPlan` - Test plan entity
3. `RequirementTestPlanLink` - Indirect link through requirements

**If no direct link exists:**
- Query through requirements: `DCP → Requirement → TestPlan`
- Requires joining three tables
- More complex query but achievable

## API Contracts

### Endpoint 1: GET /api/design-change-proposals/:dcpId/cause-effects

**Request:**
```
GET /api/design-change-proposals/dcp_1763952349111_om5y6jn/cause-effects
```

**Response (200 OK):**
```json
{
  "success": true,
  "data": [
    {
      "id": "ce_123456789_abcdefg",
      "name": "Battery thermal runaway",
      "description": "Battery thermal runaway",
      "category": "ELECTRICAL",
      "severity": 9,
      "occurrence": 3,
      "detection": 4,
      "rpn": 108,
      "status": "active",
      "createdAt": "2025-11-20T10:30:00.000Z",
      "updatedAt": "2025-11-20T10:30:00.000Z"
    }
  ],
  "total": 1
}
```

**Response (404 Not Found - DCP doesn't exist):**
```json
{
  "success": false,
  "error": "DCP not found"
}
```

**Response (200 OK - No linked failures):**
```json
{
  "success": true,
  "data": [],
  "total": 0
}
```

### Endpoint 2: GET /api/design-change-proposals/:dcpId/requirements

**Request:**
```
GET /api/design-change-proposals/dcp_1763952349111_om5y6jn/requirements
```

**Response (200 OK):**
```json
{
  "success": true,
  "data": [
    {
      "id": "req_987654321_xyz",
      "name": "REQ-001 Battery Safety",
      "description": "Battery must prevent thermal runaway",
      "status": "approved",
      "priority": "HIGH",
      "createdAt": "2025-11-15T14:20:00.000Z",
      "updatedAt": "2025-11-20T09:15:00.000Z"
    }
  ],
  "total": 1
}
```

### Endpoint 3: GET /api/design-change-proposals/:dcpId/test-plans

**Request:**
```
GET /api/design-change-proposals/dcp_1763952349111_om5y6jn/test-plans
```

**Response (200 OK):**
```json
{
  "success": true,
  "data": [
    {
      "id": "tp_555666777_test",
      "name": "Battery Safety Test Plan",
      "description": "Comprehensive battery safety testing",
      "status": "in_progress",
      "totalTests": 15,
      "passedTests": 12,
      "createdAt": "2025-11-18T11:00:00.000Z",
      "updatedAt": "2025-11-22T16:45:00.000Z"
    }
  ],
  "total": 1
}
```

## Integration Points

### Frontend Integration

**RelatedEntitiesPanel Component:**
- Location: packages/frontend/src/components/RelatedEntitiesPanel.tsx
- Props passed from DCPManager.tsx:
  - `sourceEntityType="dcp"`
  - `sourceEntityId={selectedDCP.id}`
  - `targetEntityType="failureMode" | "requirement" | "testPlan"`

**API Call Logic:**
- RelatedEntitiesPanel constructs URL: `/api/${sourceEntityType}s/${sourceEntityId}/${targetEntityType}s`
- Example: `/api/dcps/dcp_123/cause-effects` (when targetEntityType="failureMode")
- Expects response format: `{ success: true, data: [], total: number }`

**Important URL Mappings:**
- Frontend passes `targetEntityType="failureMode"` → Backend endpoint `/cause-effects`
- Frontend passes `targetEntityType="requirement"` → Backend endpoint `/requirements`
- Frontend passes `targetEntityType="testPlan"` → Backend endpoint `/test-plans`

**NOTE:** Check RelatedEntitiesPanel.tsx to verify exact URL construction logic

### Backend Service Integration

**DesignChangeProposalService Integration:**
- New service methods will be called from route handlers
- Service methods should match signature pattern:
  ```typescript
  export async function getLinkedFailureModes(dcpId: string): Promise<FailureMode[]> {
    // Implementation
  }
  ```
- Service methods should handle all Prisma queries and data transformation
- Route handlers should only handle HTTP concerns

### Database Integration

**Prisma Client:**
- Import: `import { prisma } from '../db';`
- All queries must filter soft deletes: `where: { deletedAt: null }`
- Use Prisma include/select to join related tables
- Prisma automatically generates types from schema

**Performance Considerations:**
- Use Prisma `select` to only fetch needed fields (avoid fetching entire records)
- Single query with include is faster than multiple separate queries
- Indexes exist on dcpId and failureId/requirementId for fast lookups

## Dependencies

### Existing Dependencies (No Installation Needed)

**Backend:**
- `@prisma/client` - Already configured
- `express` - Already configured
- TypeScript types already defined

**Frontend:**
- RelatedEntitiesPanel component already exists
- React Query hooks already configured
- No new dependencies needed

### No Migration Required

**Database:**
- DCPFailureLink and DCPRequirementLink tables already exist
- No schema changes needed
- No migration files to create

## Known Issues & Gotchas

### Issue 1: Prisma Relationship Naming

**Problem:** Common mistake is using `FailureMode` instead of `CauseEffect` in Prisma includes.

**Correct:**
```typescript
include: {
  CauseEffect: {
    select: { ... }
  }
}
```

**Incorrect:**
```typescript
include: {
  FailureMode: {  // ❌ This will cause "Unknown field 'FailureMode'" error
    select: { ... }
  }
}
```

**Why:** The Prisma relationship name is `CauseEffect`, matching the model name, even though we call them "failure modes" in the UI.

**Reference:** See packages/backend/src/services/ComponentsService.ts:260 for correct usage

### Issue 2: Response Transformation

**Problem:** Prisma returns nested objects, but API expects flat objects.

**Prisma Returns:**
```typescript
{
  id: "link_123",
  CauseEffect: {
    id: "ce_456",
    description: "Battery failure",
    severity: 9
  }
}
```

**API Must Return:**
```typescript
{
  id: "ce_456",
  name: "Battery failure",
  severity: 9
}
```

**Solution:** Map and flatten:
```typescript
const failureModes = links.map(link => ({
  id: link.CauseEffect.id,
  name: link.CauseEffect.description,  // Note: description → name
  description: link.CauseEffect.description,
  severity: link.CauseEffect.severity,
  // ... other fields
}));
```

### Issue 3: Empty Array vs 404

**Problem:** Should endpoint return 404 if DCP has no linked entities, or 200 with empty array?

**Decision:** Return 200 with empty array if DCP exists.

**Rationale:**
- 404 only if DCP itself doesn't exist
- Empty array is valid response (DCP might legitimately have no linked failures)
- Frontend handles empty state properly

**Pattern:**
```typescript
// 1. Check DCP exists
const dcp = await prisma.designChangeProposal.findFirst({
  where: { id: dcpId, deletedAt: null }
});

if (!dcp) {
  return res.status(404).json({ success: false, error: 'DCP not found' });
}

// 2. Get linked entities (might be empty array)
const entities = await getLinkedEntities(dcpId);

// 3. Return 200 even if empty
res.status(200).json({ success: true, data: entities, total: entities.length });
```

### Issue 4: TypeScript Typing

**Problem:** Prisma includes create deeply nested types that are complex to work with.

**Solution:** Use type assertions and explicit return types:

```typescript
// Define clean return type
interface FailureMode {
  id: string;
  name: string;
  description: string;
  category: string;
  severity: number;
  occurrence: number;
  detection: number;
  rpn: number;
  status: string;
  createdAt: Date;
  updatedAt: Date;
}

// Use in service method
export async function getLinkedFailureModes(dcpId: string): Promise<FailureMode[]> {
  const links = await prisma.dCPFailureLink.findMany({ ... });

  return links
    .filter(link => link.CauseEffect !== null)
    .map(link => ({
      id: link.CauseEffect!.id,  // Use ! to assert non-null
      name: link.CauseEffect!.description,
      // ...
    }));
}
```

## Testing Strategy

### Manual Testing Checklist

**Before Testing:**
1. Ensure backend is running on port 8001
2. Ensure frontend is running on port 4001
3. Create test DCP with linked failure modes and requirements
4. Open browser console to monitor network requests

**Test Cases:**

**TC-1: DCP with linked failure modes**
- Navigate to Design Change Proposals page
- Click on DCP that has failure mode links
- Verify "Addressed Failure Modes" panel shows data
- Verify no 404 errors in console

**TC-2: DCP with linked requirements**
- Click on DCP that has requirement links
- Verify "Affected Requirements" panel shows data
- Verify no 404 errors in console

**TC-3: DCP with no linked entities**
- Click on DCP with no links
- Verify empty state message appears
- Verify 200 OK response (not 404)

**TC-4: Invalid DCP ID**
- Manually test: `GET /api/design-change-proposals/invalid_id/cause-effects`
- Verify 404 response with proper error message

**TC-5: Network tab verification**
- Open DevTools → Network tab
- Click on DCP
- Verify three API calls made
- Verify all return 200 OK
- Verify response format matches API contract

### Edge Cases to Test

1. DCP deleted (soft delete) - should return 404
2. Linked failure mode deleted - should not appear in results
3. Linked requirement deleted - should not appear in results
4. Large number of links (50+) - should perform well
5. Concurrent requests - should handle multiple users

## Timeline & Effort

**Phase 1: Backend Endpoints (2-3 hours)**
- 45-60 mins per endpoint × 3 endpoints
- Includes route handlers, error handling, testing

**Phase 2: Service Methods (1-2 hours)**
- 20-30 mins per service method × 3 methods
- Includes TypeScript typing, JSDoc, testing

**Phase 3: Testing (1 hour)**
- 15 mins manual testing per endpoint
- 15 mins edge case testing
- 15 mins code review

**Total: 4-6 hours**

## Next Steps

After reading this context document:

1. Check `packages/backend/prisma/schema.prisma` for TestPlan model and links
2. Read `packages/backend/src/routes/requirements.routes.ts:411-452` for endpoint pattern
3. Read `packages/backend/src/services/ComponentsService.ts:245-280` for service pattern
4. Proceed to tasks.md for concrete implementation checklist
