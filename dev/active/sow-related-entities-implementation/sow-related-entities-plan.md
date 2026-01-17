# SoW: Related Entities Implementation

## Executive Summary

Implement full relationship tracking and retrieval for the RelatedEntitiesPanel component. Currently, the panel shows stub endpoints that return empty arrays. This SoW will implement real database queries to show actual relationships between failure modes (cause-effects) and other entities (components, requirements, test plans, mitigations, scenarios, DCPs).

**Estimated Time:** 2-3 hours
**Priority:** P1 (High) - UX improvement, enables relationship exploration
**Complexity:** Medium - Requires Prisma queries across multiple link tables

## Problem Statement

The RelatedEntitiesPanel component displays related entities for a source entity, but the backend endpoints currently return empty arrays (stub implementation). Users cannot see:

- Which components are affected by a failure mode
- Which requirements trace to a failure mode
- Which test plans verify a failure mode
- Which mitigations address a failure mode
- Which scenarios involve a failure mode
- Which design change proposals (DCPs) relate to a failure mode

This prevents users from exploring the relationship graph and understanding cross-entity dependencies.

## Success Criteria

- [ ] All 6 relationship endpoints return real data from database
- [ ] Endpoints support pagination (limit/offset)
- [ ] Responses include entity metadata (name, status, dates)
- [ ] Queries use proper Prisma soft-delete filtering
- [ ] RelatedEntitiesPanel displays actual relationships in UI
- [ ] Performance: Queries execute in < 200ms for typical datasets
- [ ] Error handling for missing entities (404 when source not found)
- [ ] TypeScript types are accurate and complete

## Implementation Phases

### Phase 1: Database Schema Analysis (30 mins)

**Goal:** Understand existing link tables and relationship structure

**Tasks:**
1. Read Prisma schema to identify link tables:
   - ComponentFailureLink (Component ↔ Failure Mode)
   - RequirementFailureLink (Requirement ↔ Failure Mode)
   - TestPlanFailureLink (Test Plan ↔ Failure Mode)
   - MitigationFailureLink (Mitigation ↔ Failure Mode)
   - ScenarioFailureLink (Scenario ↔ Failure Mode)
   - DCPFailureLink (DCP ↔ Failure Mode)

2. Verify link table fields (strength, notes, deletedAt, etc.)
3. Check if link tables already exist or need to be created
4. Document relationship cardinality (one-to-many, many-to-many)

**Deliverables:**
- Schema analysis notes in context.md
- List of existing vs missing link tables
- Decision on whether migration is needed

### Phase 2: Service Layer Implementation (60 mins)

**Goal:** Implement service functions to fetch related entities

**Tasks:**
1. Create or update `causeEffect.service.ts` with 6 new functions:
   ```typescript
   getRelatedComponents(failureId: string, pagination)
   getRelatedRequirements(failureId: string, pagination)
   getRelatedTestPlans(failureId: string, pagination)
   getRelatedMitigations(failureId: string, pagination)
   getRelatedScenarios(failureId: string, pagination)
   getRelatedDCPs(failureId: string, pagination)
   ```

2. Each function should:
   - Query the appropriate link table with soft-delete filter
   - Include related entity data (join)
   - Support limit/offset pagination
   - Return format: `{ data: Entity[], total: number }`
   - Handle case where source failure mode doesn't exist

3. Add proper error handling with ServiceError class

**Deliverables:**
- Updated `causeEffect.service.ts` with 6 new functions
- Unit tests for each service function (optional, if time permits)

### Phase 3: Route Handler Updates (30 mins)

**Goal:** Replace stub implementations with real service calls

**Tasks:**
1. Update `causeEffect.routes.ts` to call service functions:
   ```typescript
   router.get('/:id/components', async (req, res, next) => {
     const { limit, offset } = req.query;
     const result = await causeEffectService.getRelatedComponents(
       req.params.id,
       { limit: Number(limit) || 10, offset: Number(offset) || 0 }
     );
     res.json(result);
   });
   ```

2. Add query parameter validation (limit: 1-100, offset: >=0)
3. Add error handling for 404 (failure mode not found)
4. Test each endpoint with curl/Postman

**Deliverables:**
- Updated route handlers in `causeEffect.routes.ts`
- Manual testing verification (curl commands)

### Phase 4: Frontend Integration & Testing (30-60 mins)

**Goal:** Verify RelatedEntitiesPanel displays real data

**Tasks:**
1. Create test data in database:
   - Link at least 2 components to a failure mode
   - Link at least 1 requirement to a failure mode
   - Link at least 1 mitigation to a failure mode

2. Test RelatedEntitiesPanel in browser:
   - Open a failure mode detail page
   - Verify "Related Components" panel shows linked components
   - Verify "Related Requirements" panel shows linked requirements
   - Verify empty panels show "No related X found" (not errors)
   - Test pagination if more than maxItems

3. Check browser console for errors
4. Verify network requests return 200 (not 404)

**Deliverables:**
- Working RelatedEntitiesPanel with real data
- Screenshots of panels showing relationships (optional)
- Test data script or SQL to reproduce

## Technical Considerations

### Existing Link Tables

Based on the codebase, these link tables likely exist:
- `ComponentFailureLink` - Already used in causeEffect.service.ts (line 240)
- `MitigationAction` - Has links to failure modes
- Need to verify: RequirementFailureLink, TestPlanFailureLink, ScenarioFailureLink, DCPFailureLink

### Missing Link Tables

If any link tables don't exist, we have 2 options:

**Option A: Create migration (adds 30-60 mins)**
- Write Prisma migration to add missing link tables
- Run migration on dev database
- Update Prisma Client

**Option B: Stub missing relationships (adds 0 mins)**
- Keep stub implementation for missing link tables
- Document as TODO for future SoW
- Only implement relationships where link tables exist

**Recommendation:** Option B for this SoW (2-3 hour scope). Create follow-up SoW for missing link tables if needed.

### Pagination Strategy

Default pagination:
- `limit`: 10 (default), max 100
- `offset`: 0 (default)
- Return format: `{ data: Entity[], total: number }`

This matches the existing RelatedEntitiesPanel props.

### Soft Delete Filtering

All queries must filter out soft-deleted records:
```typescript
where: {
  deletedAt: null,
  causeEffect: {
    deletedAt: null
  }
}
```

### Performance Optimization

For typical datasets (< 100 relationships per failure mode):
- Use simple joins (no need for dataloader)
- Add index on link table foreign keys (if not present)
- Use `select` to only fetch needed fields

## Dependencies

- **Database:** PostgreSQL with existing Prisma schema
- **ORM:** Prisma Client
- **Backend:** Express routes already exist (stubs)
- **Frontend:** RelatedEntitiesPanel already implemented
- **Services:** causeEffect.service.ts exists, needs updates

## Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|-----------|
| Link tables don't exist | High - blocks implementation | Option B: Stub missing ones, document for future |
| Performance with large datasets | Medium - slow queries | Add pagination, indexes on FKs |
| Schema mismatch (field names) | Medium - type errors | Verify schema first in Phase 1 |
| Test data creation complex | Low - delays testing | Use Prisma Studio to create links manually |

## Success Metrics

- **Functionality:** All 6 endpoints return real data (or documented stubs)
- **Performance:** Query time < 200ms (measured via browser network tab)
- **UX:** RelatedEntitiesPanel shows relationships without console errors
- **Code Quality:** TypeScript compiles without errors, follows existing patterns

## Out of Scope

- Creating new link tables (if they don't exist) - see Option B
- Implementing CRUD operations for relationships (create/delete links)
- Advanced filtering (by status, date range, etc.)
- Caching or performance optimization beyond basic pagination
- Writing comprehensive unit tests (only manual testing)

## Next Steps After Completion

1. **Follow-up SoW:** Create missing link tables (if needed)
2. **Enhancement:** Add relationship CRUD (create/delete links from UI)
3. **Enhancement:** Add bidirectional relationships (e.g., Component → Failure Modes)
4. **Testing:** Write E2E tests for relationship exploration workflow

## Estimated Timeline

- **Phase 1:** 30 mins (schema analysis)
- **Phase 2:** 60 mins (service implementation)
- **Phase 3:** 30 mins (route updates)
- **Phase 4:** 30-60 mins (testing & verification)
- **Total:** 2.5-3 hours

**Start:** After dev-docs creation
**Target Completion:** Same session (single focused work block)
