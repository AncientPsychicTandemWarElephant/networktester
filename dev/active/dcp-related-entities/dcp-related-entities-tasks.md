# DCP Related Entities - Task Checklist

**Last Updated:** 2025-11-24
**Status:** Ready to implement
**Estimated Time:** 4-6 hours

## Task Checklist

### Phase 1: Backend API Endpoints (2-3 hours)

#### Task 1.1: Implement GET /:dcpId/cause-effects endpoint (45-60 mins)

- [ ] Open `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/routes/designChangeProposals.routes.ts`
- [ ] Add new GET endpoint after existing CRUD routes (around line 210)
- [ ] Copy pattern from `/packages/backend/src/routes/requirements.routes.ts:411-452`
- [ ] Implement endpoint handler:
  ```typescript
  router.get('/:dcpId/cause-effects', async (req: Request, res: Response, next: NextFunction) => {
    try {
      const { dcpId } = req.params;

      // 1. Verify DCP exists
      const dcp = await prisma.designChangeProposal.findFirst({
        where: { id: dcpId, deletedAt: null }
      });

      if (!dcp) {
        return res.status(404).json({
          success: false,
          error: 'DCP not found'
        });
      }

      // 2. Get linked failure modes
      const failureModes = await getLinkedFailureModes(dcpId);

      // 3. Return response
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
- [ ] Test endpoint manually: `curl http://localhost:8001/api/design-change-proposals/[dcpId]/cause-effects`
- [ ] Verify 200 OK response with proper data format
- [ ] Verify 404 response for invalid dcpId

#### Task 1.2: Implement GET /:dcpId/requirements endpoint (45-60 mins)

- [ ] Add new GET endpoint after cause-effects endpoint
- [ ] Implement endpoint handler following same pattern:
  ```typescript
  router.get('/:dcpId/requirements', async (req: Request, res: Response, next: NextFunction) => {
    try {
      const { dcpId } = req.params;

      // 1. Verify DCP exists
      const dcp = await prisma.designChangeProposal.findFirst({
        where: { id: dcpId, deletedAt: null }
      });

      if (!dcp) {
        return res.status(404).json({
          success: false,
          error: 'DCP not found'
        });
      }

      // 2. Get linked requirements
      const requirements = await getLinkedRequirements(dcpId);

      // 3. Return response
      res.status(200).json({
        success: true,
        data: requirements,
        total: requirements.length
      });
    } catch (error) {
      next(error);
    }
  });
  ```
- [ ] Test endpoint manually: `curl http://localhost:8001/api/design-change-proposals/[dcpId]/requirements`
- [ ] Verify 200 OK response with proper data format
- [ ] Verify 404 response for invalid dcpId

#### Task 1.3: Implement GET /:dcpId/test-plans endpoint (45-60 mins)

- [ ] **FIRST:** Check `/packages/backend/prisma/schema.prisma` for:
  - [ ] DCPTestPlanLink model (direct link)
  - [ ] TestPlan model
  - [ ] RequirementTestPlanLink model (indirect link)
- [ ] **DECISION:** Based on schema, choose linking strategy:
  - Option A: Direct DCPTestPlanLink exists → Use direct link
  - Option B: No direct link → Link through requirements
  - Option C: No linking available → Return empty array with TODO comment
- [ ] Add new GET endpoint after requirements endpoint
- [ ] Implement endpoint handler:
  ```typescript
  router.get('/:dcpId/test-plans', async (req: Request, res: Response, next: NextFunction) => {
    try {
      const { dcpId } = req.params;

      // 1. Verify DCP exists
      const dcp = await prisma.designChangeProposal.findFirst({
        where: { id: dcpId, deletedAt: null }
      });

      if (!dcp) {
        return res.status(404).json({
          success: false,
          error: 'DCP not found'
        });
      }

      // 2. Get linked test plans (strategy determined above)
      const testPlans = await getLinkedTestPlans(dcpId);

      // 3. Return response
      res.status(200).json({
        success: true,
        data: testPlans,
        total: testPlans.length
      });
    } catch (error) {
      next(error);
    }
  });
  ```
- [ ] Test endpoint manually: `curl http://localhost:8001/api/design-change-proposals/[dcpId]/test-plans`
- [ ] Verify 200 OK response with proper data format
- [ ] Verify 404 response for invalid dcpId

### Phase 2: Service Layer Methods (1-2 hours)

#### Task 2.1: Implement getLinkedFailureModes service method (20-30 mins)

- [ ] Open `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/services/DesignChangeProposalService.ts`
- [ ] Scroll to end of file (after line 452)
- [ ] Add new service method:
  ```typescript
  /**
   * Get failure modes linked to a DCP
   */
  export async function getLinkedFailureModes(dcpId: string) {
    const links = await prisma.dCPFailureLink.findMany({
      where: {
        dcpId,
        deletedAt: null,
      },
      include: {
        CauseEffect: {
          where: { deletedAt: null },
          select: {
            id: true,
            description: true,
            category: true,
            severity: true,
            occurrence: true,
            detection: true,
            rpn: true,
            createdAt: true,
            updatedAt: true,
          },
        },
      },
    });

    return links
      .filter((link) => link.CauseEffect !== null)
      .map((link) => ({
        id: link.CauseEffect!.id,
        name: link.CauseEffect!.description,
        description: link.CauseEffect!.description,
        category: link.CauseEffect!.category,
        severity: link.CauseEffect!.severity,
        occurrence: link.CauseEffect!.occurrence,
        detection: link.CauseEffect!.detection,
        rpn: link.CauseEffect!.rpn,
        status: 'active', // Default status
        createdAt: link.CauseEffect!.createdAt,
        updatedAt: link.CauseEffect!.updatedAt,
      }));
  }
  ```
- [ ] Add TypeScript import if needed: `import type { ... } from '@prisma/client'`
- [ ] Verify no TypeScript errors: `cd packages/backend && pnpm typecheck`

#### Task 2.2: Implement getLinkedRequirements service method (20-30 mins)

- [ ] Add new service method after getLinkedFailureModes:
  ```typescript
  /**
   * Get requirements linked to a DCP
   */
  export async function getLinkedRequirements(dcpId: string) {
    const links = await prisma.dCPRequirementLink.findMany({
      where: {
        dcpId,
        deletedAt: null,
      },
      include: {
        Requirement: {
          where: { deletedAt: null },
          select: {
            id: true,
            requirementId: true, // Custom ID field
            name: true,
            description: true,
            status: true,
            priority: true,
            createdAt: true,
            updatedAt: true,
          },
        },
      },
    });

    return links
      .filter((link) => link.Requirement !== null)
      .map((link) => ({
        id: link.Requirement!.id,
        name: link.Requirement!.name || link.Requirement!.requirementId,
        description: link.Requirement!.description || '',
        status: link.Requirement!.status?.toLowerCase() || 'draft',
        priority: link.Requirement!.priority || 'MEDIUM',
        createdAt: link.Requirement!.createdAt,
        updatedAt: link.Requirement!.updatedAt,
      }));
  }
  ```
- [ ] Verify no TypeScript errors: `cd packages/backend && pnpm typecheck`

#### Task 2.3: Implement getLinkedTestPlans service method (20-30 mins)

- [ ] Add new service method after getLinkedRequirements
- [ ] Implementation depends on linking strategy from Task 1.3:

**Option A: Direct DCPTestPlanLink exists:**
```typescript
/**
 * Get test plans linked to a DCP
 */
export async function getLinkedTestPlans(dcpId: string) {
  const links = await prisma.dCPTestPlanLink.findMany({
    where: {
      dcpId,
      deletedAt: null,
    },
    include: {
      TestPlan: {
        where: { deletedAt: null },
        select: {
          id: true,
          name: true,
          description: true,
          status: true,
          totalTests: true,
          passedTests: true,
          createdAt: true,
          updatedAt: true,
        },
      },
    },
  });

  return links
    .filter((link) => link.TestPlan !== null)
    .map((link) => ({
      id: link.TestPlan!.id,
      name: link.TestPlan!.name,
      description: link.TestPlan!.description || '',
      status: link.TestPlan!.status?.toLowerCase() || 'draft',
      totalTests: link.TestPlan!.totalTests || 0,
      passedTests: link.TestPlan!.passedTests || 0,
      createdAt: link.TestPlan!.createdAt,
      updatedAt: link.TestPlan!.updatedAt,
    }));
}
```

**Option B: Link through requirements:**
```typescript
/**
 * Get test plans linked to a DCP through requirements
 */
export async function getLinkedTestPlans(dcpId: string) {
  // 1. Get requirement IDs linked to this DCP
  const reqLinks = await prisma.dCPRequirementLink.findMany({
    where: { dcpId, deletedAt: null },
    select: { requirementId: true },
  });

  const requirementIds = reqLinks.map((link) => link.requirementId);

  if (requirementIds.length === 0) {
    return [];
  }

  // 2. Get test plans linked to those requirements
  const testPlanLinks = await prisma.requirementTestPlanLink.findMany({
    where: {
      requirementId: { in: requirementIds },
      deletedAt: null,
    },
    include: {
      TestPlan: {
        where: { deletedAt: null },
        select: {
          id: true,
          name: true,
          description: true,
          status: true,
          totalTests: true,
          passedTests: true,
          createdAt: true,
          updatedAt: true,
        },
      },
    },
  });

  // 3. Deduplicate and transform
  const uniqueTestPlans = new Map();
  testPlanLinks.forEach((link) => {
    if (link.TestPlan && !uniqueTestPlans.has(link.TestPlan.id)) {
      uniqueTestPlans.set(link.TestPlan.id, {
        id: link.TestPlan.id,
        name: link.TestPlan.name,
        description: link.TestPlan.description || '',
        status: link.TestPlan.status?.toLowerCase() || 'draft',
        totalTests: link.TestPlan.totalTests || 0,
        passedTests: link.TestPlan.passedTests || 0,
        createdAt: link.TestPlan.createdAt,
        updatedAt: link.TestPlan.updatedAt,
      });
    }
  });

  return Array.from(uniqueTestPlans.values());
}
```

**Option C: No linking available (temporary):**
```typescript
/**
 * Get test plans linked to a DCP
 * TODO: Implement test plan linking once schema is updated
 */
export async function getLinkedTestPlans(dcpId: string) {
  // Return empty array until test plan linking is implemented
  return [];
}
```

- [ ] Choose and implement appropriate option
- [ ] Verify no TypeScript errors: `cd packages/backend && pnpm typecheck`

#### Task 2.4: Import service methods in routes file (5 mins)

- [ ] Open `/packages/backend/src/routes/designChangeProposals.routes.ts`
- [ ] Add imports at top of file:
  ```typescript
  import {
    // ... existing imports
    getLinkedFailureModes,
    getLinkedRequirements,
    getLinkedTestPlans,
  } from '../services/DesignChangeProposalService';
  ```
- [ ] Verify imports work correctly

### Phase 3: Testing & Verification (1 hour)

#### Task 3.1: Manual testing with browser (15 mins)

- [ ] Ensure backend running: `cd packages/backend && pnpm dev`
- [ ] Ensure frontend running: `cd packages/frontend && pnpm dev`
- [ ] Open browser: `http://localhost:4001` or `http://10.0.0.22:4001`
- [ ] Navigate to Design Change Proposals page
- [ ] Create a test DCP if none exist
- [ ] Link test DCP to at least one failure mode and one requirement (use edit dialog)
- [ ] Click on the test DCP to select it
- [ ] Verify "Addressed Failure Modes" panel shows data
- [ ] Verify "Affected Requirements" panel shows data
- [ ] Verify "Related Test Plans" panel shows data or empty state
- [ ] Open browser console (F12)
- [ ] Verify no 404 errors appear

#### Task 3.2: Edge case testing (15 mins)

- [ ] **Test: DCP with no linked entities**
  - Select/create DCP with no links
  - Verify empty state messages appear in all panels
  - Verify API returns 200 OK with empty arrays

- [ ] **Test: Invalid DCP ID**
  - Manually test: `curl http://localhost:8001/api/design-change-proposals/invalid_id/cause-effects`
  - Verify 404 response with error message

- [ ] **Test: Mixed link states**
  - Select DCP with only failure mode links (no requirements)
  - Verify failure modes show, requirements show empty state

- [ ] **Test: Performance with multiple links**
  - If possible, create DCP with 5+ failure mode links
  - Verify API responds in < 500ms
  - Check Network tab for response time

#### Task 3.3: Console verification (15 mins)

- [ ] Open browser DevTools → Network tab
- [ ] Clear network log
- [ ] Click on a DCP to select it
- [ ] Verify three API calls appear:
  - `GET /api/design-change-proposals/[dcpId]/cause-effects`
  - `GET /api/design-change-proposals/[dcpId]/requirements`
  - `GET /api/design-change-proposals/[dcpId]/test-plans`
- [ ] Click on each network request
- [ ] Verify response format matches API contract:
  ```json
  {
    "success": true,
    "data": [...],
    "total": <number>
  }
  ```
- [ ] Verify status codes are all 200 OK
- [ ] Check Console tab for any errors or warnings

#### Task 3.4: Code review & cleanup (15 mins)

- [ ] Search codebase for any `console.log` statements added during development
- [ ] Remove any debug logging
- [ ] Verify consistent error handling across all three endpoints
- [ ] Verify all Prisma queries include `deletedAt: null` filter
- [ ] Run TypeScript type checker: `cd packages/backend && pnpm typecheck`
- [ ] Fix any TypeScript errors if present
- [ ] Review code follows existing patterns from requirements.routes.ts
- [ ] Verify JSDoc comments are present on service methods
- [ ] Optional: Format code with Prettier: `pnpm format`

## Next Steps

After completing all tasks:

1. **Commit changes:**
   ```bash
   cd /home/nicktrevean/PROJECTS/FMEASTUDIO
   git add packages/backend/src/routes/designChangeProposals.routes.ts
   git add packages/backend/src/services/DesignChangeProposalService.ts
   git commit -m "Add DCP related entities endpoints

   - Implement GET /api/design-change-proposals/:dcpId/cause-effects
   - Implement GET /api/design-change-proposals/:dcpId/requirements
   - Implement GET /api/design-change-proposals/:dcpId/test-plans
   - Add service layer methods for data retrieval
   - Fix 404 errors in DCPManager RelatedEntitiesPanel"
   ```

2. **Update documentation:**
   - Mark tasks as complete in this file
   - Move dev-docs to `~/dev/completed/dcp-related-entities/` when done

3. **Optional future enhancements:**
   - Add pagination support for large result sets
   - Add filtering/sorting options
   - Add caching for frequently accessed DCPs
   - Write automated tests (unit + integration)

## Blockers

**Current Blockers:** None

**Potential Blockers:**
- Test plan linking strategy unclear → **Resolution:** Check schema in Task 1.3, implement appropriate option
- TypeScript errors → **Resolution:** Verify types match Prisma schema, use type assertions if needed
- Performance issues with large datasets → **Resolution:** Add pagination if needed

## Notes

**Implementation Notes:**
- All three endpoints follow the same pattern for consistency
- Service methods handle all database logic
- Route handlers only handle HTTP concerns
- Response format matches existing related entity endpoints
- No frontend changes required - RelatedEntitiesPanel already configured

**Testing Notes:**
- Manual testing sufficient for this feature
- Automated tests can be added in future sprint
- Focus on verifying 200 OK responses and proper data format
- Test edge cases (empty results, invalid IDs, deleted entities)

**Performance Notes:**
- Prisma includes are optimized (single query vs N+1)
- Indexes exist on dcpId and foreign keys
- Expected response time < 500ms for typical datasets
- If performance issues arise, consider pagination

**Last Updated:** 2025-11-24
**Status:** Ready to implement
**Estimated Completion:** 4-6 hours from start
