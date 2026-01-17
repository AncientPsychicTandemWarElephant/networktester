# DCP Related Entities - Implementation Plan

## Executive Summary

Complete the Design Change Proposal (DCP) related entities feature by implementing three missing API endpoints that enable the RelatedEntitiesPanel to display failure modes, requirements, and test plans associated with a DCP. This work addresses 404 errors currently appearing when viewing DCP details.

**Scope:** Backend API endpoints + integration with existing frontend RelatedEntitiesPanel
**Estimated Effort:** 4-6 hours
**Complexity:** Medium (follows existing patterns from Requirements/Components pages)

## Background

The DCP Manager (packages/frontend/src/components/dcp/DCPManager.tsx:255-326) displays three RelatedEntitiesPanel components when a DCP is selected:

1. **Addressed Failure Modes** (line 270-278) - Shows failure modes this DCP addresses
2. **Affected Requirements** (line 294-301) - Shows requirements affected by this DCP
3. **Related Test Plans** (line 317-323) - Shows test plans related to this DCP

Currently, these panels return 404 errors because the backend endpoints don't exist:
- `GET /api/design-change-proposals/:dcpId/cause-effects` (404)
- `GET /api/design-change-proposals/:dcpId/requirements` (404)
- `GET /api/design-change-proposals/:dcpId/test-plans` (404)

## Implementation Phases

### Phase 1: Backend API Endpoints (2-3 hours)

Create three new GET endpoints in `packages/backend/src/routes/designChangeProposals.routes.ts` that follow the established pattern from requirements.routes.ts and components.routes.ts.

**Tasks:**
1. Add `GET /:dcpId/cause-effects` endpoint (45-60 mins)
   - Query DCPFailureLink table to get linked failure IDs
   - Join with CauseEffect table to get failure details
   - Transform to standard response format: `{ success: true, data: [], total: number }`
   - Include fields: id, description (as name), category, severity, occurrence, detection, rpn, status

2. Add `GET /:dcpId/requirements` endpoint (45-60 mins)
   - Query DCPRequirementLink table to get linked requirement IDs
   - Join with Requirement table to get requirement details
   - Transform to standard response format
   - Include fields: id, name, description, status, priority, createdAt

3. Add `GET /:dcpId/test-plans` endpoint (45-60 mins)
   - Query DCPTestPlanLink table (or determine correct linking strategy)
   - Join with TestPlan table if direct links exist
   - Alternative: Query through RequirementTestPlanLink if DCPs link via requirements
   - Transform to standard response format
   - Include fields: id, name, description, status, totalTests, passedTests, createdAt

**Exit Criteria:**
- [ ] All three endpoints return 200 OK
- [ ] Response format matches existing pattern: `{ success: true, data: [], total: number }`
- [ ] Proper error handling (404 if DCP not found, 500 on database errors)
- [ ] Endpoints use soft delete filtering (deletedAt: null)

### Phase 2: Service Layer Methods (1-2 hours)

Add supporting methods to `packages/backend/src/services/DesignChangeProposalService.ts` for clean separation of concerns.

**Tasks:**
1. Add `getLinkedFailureModes(dcpId: string)` method (20-30 mins)
   - Encapsulates DCPFailureLink + CauseEffect join logic
   - Returns typed array of failure mode objects
   - Handles soft deletes and error cases

2. Add `getLinkedRequirements(dcpId: string)` method (20-30 mins)
   - Encapsulates DCPRequirementLink + Requirement join logic
   - Returns typed array of requirement objects
   - Handles soft deletes and error cases

3. Add `getLinkedTestPlans(dcpId: string)` method (20-30 mins)
   - Encapsulates test plan linking logic
   - Returns typed array of test plan objects
   - Handles soft deletes and error cases

**Exit Criteria:**
- [ ] Service methods properly typed with TypeScript
- [ ] Service methods handle null/undefined gracefully
- [ ] Service methods include JSDoc comments
- [ ] Service methods reuse existing Prisma patterns

### Phase 3: Testing & Verification (1 hour)

Manual testing and verification of the complete flow.

**Tasks:**
1. Test with existing DCP data (15 mins)
   - Open DCP Manager in browser
   - Select a DCP that has linked failure modes
   - Verify "Addressed Failure Modes" panel shows data
   - Verify "Affected Requirements" panel shows data
   - Verify "Related Test Plans" panel shows appropriate data

2. Test edge cases (15 mins)
   - Test DCP with no linked entities (empty state)
   - Test DCP with only some entity types linked
   - Test with invalid DCP ID (should gracefully handle)
   - Test network error handling in frontend

3. Browser console verification (15 mins)
   - Verify no 404 errors appear
   - Verify API responses match expected format
   - Check response times (< 500ms expected)
   - Verify proper loading states in UI

4. Code review & cleanup (15 mins)
   - Remove any console.log statements
   - Ensure consistent error handling
   - Verify TypeScript types are correct
   - Check code follows existing patterns

**Exit Criteria:**
- [ ] No 404 errors in browser console
- [ ] RelatedEntitiesPanel displays correctly for all three entity types
- [ ] Empty states show appropriate messages
- [ ] Error states handled gracefully
- [ ] Code passes TypeScript type checking

## Technical Considerations

### Database Schema

The following Prisma relationships exist:

**DCPFailureLink Table:**
```prisma
model DCPFailureLink {
  id                 String                 @id @default(uuid())
  dcpId              String
  failureId          String
  addressesHow       String?               // How this DCP addresses the failure
  expectedImpact     String?               // Expected impact description
  createdAt          DateTime              @default(now())
  deletedAt          DateTime?

  DesignChangeProposal  DesignChangeProposal  @relation(fields: [dcpId], references: [id])
  CauseEffect           CauseEffect           @relation(fields: [failureId], references: [id])
}
```

**DCPRequirementLink Table:**
```prisma
model DCPRequirementLink {
  id                 String                 @id @default(uuid())
  dcpId              String
  requirementId      String
  satisfiesHow       String?               // How this DCP satisfies the requirement
  createdAt          DateTime              @default(now())
  deletedAt          DateTime?

  DesignChangeProposal  DesignChangeProposal  @relation(fields: [dcpId], references: [id])
  Requirement           Requirement           @relation(fields: [requirementId], references: [id])
}
```

**Test Plan Linking Strategy:**
There may not be a direct DCPTestPlanLink table. Instead:
- Option A: DCPs link to test plans through requirements (DCP → Requirement → TestPlan)
- Option B: DCPs link to test plans through failure modes (DCP → Failure → TestPlan)
- Option C: Need to create DCPTestPlanLink table if direct linking is required

**DECISION NEEDED:** Determine correct test plan linking strategy during implementation.

### API Response Format

All endpoints must return consistent format:

```typescript
{
  success: true,
  data: [
    {
      id: string,
      name: string,               // description for failure modes
      description?: string,
      status?: string,
      createdAt: string,
      updatedAt: string,
      // Entity-specific fields...
    }
  ],
  total: number
}
```

### Error Handling

Follow existing patterns from requirements.routes.ts:

```typescript
router.get('/:dcpId/cause-effects', async (req: Request, res: Response, next: NextFunction) => {
  try {
    const { dcpId } = req.params;

    // Verify DCP exists
    const dcp = await prisma.designChangeProposal.findFirst({
      where: { id: dcpId, deletedAt: null }
    });

    if (!dcp) {
      return res.status(404).json({
        success: false,
        error: 'DCP not found'
      });
    }

    // Get linked entities...
    const failureModes = await getLinkedFailureModes(dcpId);

    res.status(200).json({
      success: true,
      data: failureModes,
      total: failureModes.length
    });
  } catch (error) {
    next(error);
  }
});
```

### Frontend Integration

No frontend changes required. The RelatedEntitiesPanel already exists and is configured correctly in DCPManager.tsx. Once backend endpoints return 200 OK, the panels will automatically populate.

## Success Criteria

1. **Functional Requirements:**
   - [ ] All three endpoints return 200 OK with proper data
   - [ ] RelatedEntitiesPanel shows failure modes when DCP selected
   - [ ] RelatedEntitiesPanel shows requirements when DCP selected
   - [ ] RelatedEntitiesPanel shows test plans when DCP selected
   - [ ] Empty states display when no entities linked
   - [ ] No 404 errors in browser console

2. **Code Quality:**
   - [ ] TypeScript passes type checking (pnpm typecheck)
   - [ ] Code follows existing patterns from requirements/components routes
   - [ ] Service methods properly documented with JSDoc
   - [ ] Error handling consistent across all endpoints
   - [ ] Soft delete filtering applied (deletedAt: null)

3. **Performance:**
   - [ ] API responses < 500ms for typical dataset
   - [ ] No N+1 query issues (use proper Prisma includes/joins)
   - [ ] Frontend loading states show during data fetch

## Estimated Timeline

**Total: 4-6 hours**

- Phase 1 (Backend Endpoints): 2-3 hours
- Phase 2 (Service Methods): 1-2 hours
- Phase 3 (Testing): 1 hour

**Dependencies:**
- No blockers - database schema already exists
- Can start immediately

**Risk Factors:**
- Low: Following established patterns
- Medium: Test plan linking strategy needs clarification
- Low: Frontend already configured correctly

## References

**Similar Implementations:**
- packages/backend/src/routes/requirements.routes.ts:411-531 (related entities endpoints)
- packages/backend/src/routes/components.routes.ts:297-361 (related entities endpoints)
- packages/backend/src/services/ComponentsService.ts:getLinkedFailures (service layer example)

**Database Service:**
- packages/backend/src/services/DesignChangeProposalService.ts (existing DCP service)
- Lines 356-417 contain addFailureLink/removeFailureLink and addRequirementLink/removeRequirementLink

**Frontend Component:**
- packages/frontend/src/components/dcp/DCPManager.tsx:255-326 (RelatedEntitiesPanel usage)
- packages/frontend/src/components/RelatedEntitiesPanel.tsx (panel implementation)

**Prisma Schema:**
- packages/backend/prisma/schema.prisma (DCPFailureLink, DCPRequirementLink models)
