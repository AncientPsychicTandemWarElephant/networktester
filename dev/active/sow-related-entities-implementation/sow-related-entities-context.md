# SoW: Related Entities Implementation - Context

**Last Updated:** 2025-11-23 13:35

## Relevant File Paths

### Backend Files
- **Service:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/services/causeEffect.service.ts`
- **Routes:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/routes/causeEffect.routes.ts`
- **Schema:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/prisma/schema.prisma`
- **Types:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/types/`

### Frontend Files
- **Component:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/RelatedEntitiesPanel.tsx`
- **Hooks:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/hooks/useCauseEffect.ts`
- **API Config:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/api/config.ts`

### Current Stub Implementation
**Location:** `packages/backend/src/routes/causeEffect.routes.ts` (lines 297-359)

Currently returns:
```typescript
res.status(200).json({
  data: [],
  total: 0,
})
```

## Architecture Decisions

### Why Implement Now?

1. **User-Reported Issue:** User discovered 404 errors in browser console
2. **UX Blocker:** Users cannot explore relationships between entities
3. **Data Exists:** Link tables likely already exist in database (from earlier phases)
4. **Quick Win:** 2-3 hours to unlock relationship exploration feature

### Relationship Design Pattern

The codebase uses **separate typed link tables** instead of polymorphic associations:

**Pattern:**
```prisma
model ComponentFailureLink {
  id           String    @id @default(cuid())
  componentId  String
  failureModeId String
  strength     Int?      // 1-10 scale
  notes        String?
  createdAt    DateTime  @default(now())
  updatedAt    DateTime  @updatedAt
  deletedAt    DateTime? // Soft delete

  component    Component @relation(...)
  CauseEffect  CauseEffect @relation(...)
}
```

**Rationale (from Phase 8.0 Foundation Fixes):**
- ✅ Enforce referential integrity at DB level
- ✅ Type-safe queries in TypeScript
- ✅ Clear schema (no nullable foreign keys)
- ❌ Polymorphic design allows invalid combinations

### Soft Delete Pattern

All queries must filter soft-deleted records:

```typescript
const links = await prisma.componentFailureLink.findMany({
  where: {
    failureModeId: id,
    deletedAt: null,  // Exclude soft-deleted links
    component: {
      deletedAt: null  // Exclude soft-deleted components
    }
  }
});
```

This prevents showing relationships to deleted entities.

### Response Format

**Standard:** Match existing API patterns
```typescript
{
  data: Entity[],
  total: number,
  page?: number,      // Optional (if paginated)
  pageSize?: number   // Optional (if paginated)
}
```

**RelatedEntitiesPanel expects:**
```typescript
interface RelatedEntitiesResponse {
  data: RelatedEntity[];
  total: number;
  page?: number;
  pageSize?: number;
}

interface RelatedEntity {
  id: string;
  name: string;
  status?: 'verified' | 'partial' | 'failed' | 'pending';
  description?: string;
  createdAt?: string;
  updatedAt?: string;
}
```

## Database Schema (Verified)

### Link Tables Status

Based on existing code analysis:

**✅ Confirmed Existing:**
- `ComponentFailureLink` - Used in `causeEffect.service.ts:240`
- `MitigationAction` - Has `causeEffectId` field

**🔍 Need to Verify in Prisma Schema:**
- `RequirementFailureLink`
- `TestPlanFailureLink`
- `ScenarioFailureLink`
- `DCPFailureLink`

**Action:** Phase 1 will read `schema.prisma` to confirm which tables exist.

### Expected Schema Structure

Each link table should have:
```prisma
model XFailureLink {
  id            String    @id @default(cuid())
  xId           String    // Foreign key to entity X
  failureModeId String    // Foreign key to CauseEffect
  strength      Int?      // Optional 1-10 scale
  notes         String?   // Optional notes
  createdAt     DateTime  @default(now())
  updatedAt     DateTime  @updatedAt
  deletedAt     DateTime? // Soft delete

  x             X         @relation(...)
  causeEffect   CauseEffect @relation(...)
}
```

## API Contracts

### Endpoint: GET /api/cause-effects/:id/components

**Request:**
```
GET /api/cause-effects/ce_123456/components?limit=10&offset=0
```

**Response (200 OK):**
```json
{
  "data": [
    {
      "id": "cmp_789",
      "name": "Hydraulic Pump Assembly",
      "status": "verified",
      "description": "Main hydraulic pump",
      "createdAt": "2025-11-20T10:00:00Z",
      "updatedAt": "2025-11-21T14:30:00Z"
    }
  ],
  "total": 1
}
```

**Response (404 Not Found):**
```json
{
  "success": false,
  "error": "Failure mode not found"
}
```

### Endpoint: GET /api/cause-effects/:id/requirements

**Response (200 OK):**
```json
{
  "data": [
    {
      "id": "req_456",
      "name": "REQ-001: Pump must operate at 3000 PSI",
      "status": "verified",
      "description": "System pressure requirement",
      "createdAt": "2025-11-19T08:00:00Z",
      "updatedAt": "2025-11-20T16:00:00Z"
    }
  ],
  "total": 1
}
```

### Endpoint: GET /api/cause-effects/:id/test-plans

Similar structure, returns test plan entities.

### Endpoint: GET /api/cause-effects/:id/mitigations

Similar structure, returns mitigation action entities.

### Endpoint: GET /api/cause-effects/:id/scenarios

Similar structure, returns scenario entities.

### Endpoint: GET /api/cause-effects/:id/dcps

Similar structure, returns design change proposal entities.

## Integration Points

### Frontend → Backend

**Flow:**
1. User opens failure mode detail page
2. RelatedEntitiesPanel renders with `sourceEntityType="failureMode"` and `sourceEntityId="ce_123"`
3. Component calls `fetchRelatedEntities(failureMode, ce_123, component)`
4. Frontend converts to API path: `/api/cause-effects/ce_123/components`
5. Backend queries `ComponentFailureLink` table
6. Returns related components
7. Frontend renders EntityLink components in panel

### Service → Database

**Query Pattern:**
```typescript
export async function getRelatedComponents(
  failureId: string,
  pagination: { limit: number; offset: number }
) {
  // Verify failure mode exists
  const failureMode = await prisma.causeEffect.findUnique({
    where: { id: failureId, deletedAt: null }
  });

  if (!failureMode) {
    throw new ServiceError('Failure mode not found', 404);
  }

  // Query links with pagination
  const [links, total] = await Promise.all([
    prisma.componentFailureLink.findMany({
      where: {
        failureModeId: failureId,
        deletedAt: null,
        component: { deletedAt: null }
      },
      include: {
        component: {
          select: {
            id: true,
            componentName: true,
            verificationStatus: true,
            description: true,
            createdAt: true,
            updatedAt: true
          }
        }
      },
      skip: pagination.offset,
      take: pagination.limit
    }),
    prisma.componentFailureLink.count({
      where: {
        failureModeId: failureId,
        deletedAt: null,
        component: { deletedAt: null }
      }
    })
  ]);

  // Transform to expected format
  const data = links.map(link => ({
    id: link.component.id,
    name: link.component.componentName,
    status: mapVerificationStatus(link.component.verificationStatus),
    description: link.component.description || undefined,
    createdAt: link.component.createdAt.toISOString(),
    updatedAt: link.component.updatedAt.toISOString()
  }));

  return { data, total };
}
```

## Dependencies

### Prisma Client
- Must be regenerated after schema changes: `npx prisma generate`
- Service layer depends on Prisma types

### ServiceError Class
- Location: `src/errors/ServiceError.ts` (assumed)
- Used for 404 errors: `throw new ServiceError('Not found', 404)`

### Existing Services
- `causeEffect.service.ts` - Will add 6 new functions
- Pattern: Follows existing `getCauseEffectById()` function

## Known Issues & Gotchas

### Issue 1: Field Name Mapping

Component table uses `componentName` but RelatedEntity expects `name`.

**Solution:** Map in service layer:
```typescript
name: component.componentName
```

### Issue 2: Status Enum Mapping

Component uses `VerificationStatus` enum (NOT_STARTED, PARTIAL, VERIFIED, FAILED).
RelatedEntity expects lowercase strings ('verified', 'partial', 'failed', 'pending').

**Solution:** Create mapper function:
```typescript
function mapVerificationStatus(status: VerificationStatus): RelatedEntity['status'] {
  const map = {
    VERIFIED: 'verified' as const,
    PARTIAL: 'partial' as const,
    FAILED: 'failed' as const,
    NOT_STARTED: 'pending' as const
  };
  return map[status];
}
```

### Issue 3: Pagination Edge Cases

- `limit` could be undefined, 0, or > 100
- `offset` could be negative

**Solution:** Add query validation:
```typescript
const limit = Math.min(Math.max(Number(req.query.limit) || 10, 1), 100);
const offset = Math.max(Number(req.query.offset) || 0, 0);
```

### Issue 4: Empty Results vs 404

- Empty results (no links) → 200 with `{ data: [], total: 0 }`
- Failure mode doesn't exist → 404 with error message

**Solution:** Check if source entity exists first, then query links.

## Testing Strategy

### Manual Testing Checklist

1. **Create test data:**
   ```sql
   -- Link component to failure mode
   INSERT INTO "ComponentFailureLink" (id, componentId, failureModeId, strength)
   VALUES ('link_1', 'cmp_123', 'ce_456', 8);
   ```

2. **Test endpoint:**
   ```bash
   curl http://localhost:8001/api/cause-effects/ce_456/components
   ```

3. **Verify response:**
   - Status: 200
   - Data contains component with id 'cmp_123'
   - Total: 1

4. **Test 404:**
   ```bash
   curl http://localhost:8001/api/cause-effects/invalid_id/components
   ```
   - Status: 404
   - Error message present

5. **Test pagination:**
   ```bash
   curl http://localhost:8001/api/cause-effects/ce_456/components?limit=5&offset=0
   ```

6. **Test in UI:**
   - Open failure mode detail page
   - Verify RelatedEntitiesPanel shows components
   - Check browser console (no 404 errors)

### Performance Testing

**Target:** < 200ms per query

**Test with:**
- Small dataset: 5 relationships → should be < 50ms
- Medium dataset: 50 relationships → should be < 150ms
- Large dataset: 100+ relationships → should be < 200ms

**Measure:** Browser DevTools Network tab, "Time" column

## Success Criteria Checklist

- [ ] Prisma schema analysis complete
- [ ] 6 service functions implemented
- [ ] 6 route handlers updated
- [ ] Manual testing with curl passes
- [ ] Frontend displays relationships
- [ ] No console errors in browser
- [ ] TypeScript compilation succeeds
- [ ] Performance < 200ms verified

## Notes

- This SoW focuses on **read operations only** (GET endpoints)
- Creating/deleting relationships (POST/DELETE) is out of scope
- Bidirectional relationships (Component → Failures) is out of scope
- Follow-up SoW can add CRUD operations for relationships
