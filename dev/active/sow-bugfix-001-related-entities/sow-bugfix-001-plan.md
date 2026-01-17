# SoW-BUGFIX-001: Related Entities Backend Implementation

**Created:** 2025-11-23
**Priority:** P0 (CRITICAL)
**Estimated Time:** 6-8 hours
**Blocks:** All pages with Related Entities Panel (10+ pages)

## Executive Summary

The Related Entities Panel is used across 10+ pages but ALL backend endpoints return stub data `{ data: [], total: 0 }`. This SoW implements real Prisma queries for all 6 relationship endpoints to enable traceability and navigation throughout the application.

**Impact:** Fixes broken functionality on Components, Cause & Effect, Requirements, DCPs, Test Plans, Mitigations, Scenarios, and User Stories pages.

## Problem Statement

**Current State:**
- `/api/cause-effects/:id/components` - Returns `{ data: [], total: 0 }` (stub)
- `/api/cause-effects/:id/requirements` - Returns `{ data: [], total: 0 }` (stub)
- `/api/cause-effects/:id/test-plans` - Returns `{ data: [], total: 0 }` (stub)
- `/api/cause-effects/:id/mitigations` - Returns `{ data: [], total: 0 }` (stub)
- `/api/cause-effects/:id/scenarios` - Returns `{ data: [], total: 0 }` (stub)
- `/api/cause-effects/:id/dcps` - Returns `{ data: [], total: 0 }` (stub)

**Evidence:**
```typescript
// packages/backend/src/routes/causeEffect.routes.ts lines 140-230
router.get('/:id/components', async (req: Request, res: Response) => {
  try {
    // Stub implementation - returns empty array for now
    res.status(200).json({ data: [], total: 0 })
  } catch (error) {
    next(error)
  }
})
// ... repeated for all 6 endpoints
```

**Root Cause:**
- Original SoW created stub endpoints to eliminate 404 errors
- Success criterion was "no errors" not "returns real data"
- Implementation never completed
- Marked "100% done" based on no console errors

**User Impact:**
- Cannot see which components a failure affects
- Cannot see which failures a component has
- Cannot see related requirements, test plans, mitigations, scenarios, DCPs
- **Blocks FMEA traceability workflow completely**

## Implementation Plan

### Phase 1: Service Layer - Get Related Components (60-90 mins)

**Replace stub with real Prisma query:**

```typescript
export async function getRelatedComponents(
  failureModeId: string,
  limit: number = 10,
  offset: number = 0
): Promise<{ data: Component[], total: number }> {
  // 1. Verify failure mode exists
  const failure = await prisma.causeEffect.findUnique({
    where: { id: failureModeId, deletedAt: null }
  })
  if (!failure) throw new ServiceError('Failure mode not found', 404)

  // 2. Query ComponentFailureLink with pagination
  const [links, total] = await Promise.all([
    prisma.componentFailureLink.findMany({
      where: {
        causeEffectId: failureModeId,
        deletedAt: null,
        component: { deletedAt: null }
      },
      include: {
        component: {
          select: {
            id: true,
            componentName: true,
            componentType: true,
            description: true,
            status: true,
            level: true,
            createdAt: true,
            updatedAt: true
          }
        }
      },
      skip: offset,
      take: limit,
      orderBy: { createdAt: 'desc' }
    }),
    prisma.componentFailureLink.count({
      where: {
        causeEffectId: failureModeId,
        deletedAt: null,
        component: { deletedAt: null }
      }
    })
  ])

  // 3. Transform to RelatedEntity format
  const components = links.map(link => ({
    id: link.component.id,
    name: link.component.componentName,
    type: 'component' as const,
    description: link.component.description || undefined,
    status: link.component.status,
    metadata: {
      componentType: link.component.componentType,
      level: link.component.level,
      linkStrength: link.strength
    },
    createdAt: link.component.createdAt.toISOString(),
    updatedAt: link.component.updatedAt.toISOString()
  }))

  return { data: components, total }
}
```

**Tasks:**
- [ ] Add function to causeEffect.service.ts
- [ ] Handle 404 if failure mode not found
- [ ] Query ComponentFailureLink with include
- [ ] Apply soft delete filter (deletedAt: null)
- [ ] Implement pagination (skip/take)
- [ ] Get total count
- [ ] Transform to RelatedEntity format
- [ ] Add error handling

### Phase 2: Service Layer - Get Related Requirements (60-90 mins)

**Implementation:**

```typescript
export async function getRelatedRequirements(
  failureModeId: string,
  limit: number = 10,
  offset: number = 0
): Promise<{ data: RelatedEntity[], total: number }> {
  // Verify failure mode exists
  const failure = await prisma.causeEffect.findUnique({
    where: { id: failureModeId, deletedAt: null }
  })
  if (!failure) throw new ServiceError('Failure mode not found', 404)

  // Query RequirementFailureLink (if exists) OR RequirementLink
  // Check if table exists first
  const [links, total] = await Promise.all([
    prisma.requirementLink.findMany({
      where: {
        linkedEntityId: failureModeId,
        linkedEntityType: 'FAILURE_MODE',
        deletedAt: null,
        requirement: { deletedAt: null }
      },
      include: {
        requirement: {
          select: {
            id: true,
            title: true,
            description: true,
            type: true,
            priority: true,
            status: true,
            verificationStatus: true,
            createdAt: true,
            updatedAt: true
          }
        }
      },
      skip: offset,
      take: limit,
      orderBy: { createdAt: 'desc' }
    }),
    prisma.requirementLink.count({
      where: {
        linkedEntityId: failureModeId,
        linkedEntityType: 'FAILURE_MODE',
        deletedAt: null,
        requirement: { deletedAt: null }
      }
    })
  ])

  // Transform to RelatedEntity format
  const requirements = links.map(link => ({
    id: link.requirement.id,
    name: link.requirement.title,
    type: 'requirement' as const,
    description: link.requirement.description || undefined,
    status: mapVerificationStatus(link.requirement.verificationStatus),
    metadata: {
      requirementType: link.requirement.type,
      priority: link.requirement.priority,
      requirementStatus: link.requirement.status
    },
    createdAt: link.requirement.createdAt.toISOString(),
    updatedAt: link.requirement.updatedAt.toISOString()
  }))

  return { data: requirements, total }
}
```

**Tasks:**
- [ ] Check Prisma schema for requirement link table name
- [ ] Implement query with proper table/field names
- [ ] Map verificationStatus to standard status
- [ ] Transform to RelatedEntity format
- [ ] Test with real data

### Phase 3: Service Layer - Get Related Test Plans (45-60 mins)

```typescript
export async function getRelatedTestPlans(
  failureModeId: string,
  limit: number = 10,
  offset: number = 0
): Promise<{ data: RelatedEntity[], total: number }> {
  const failure = await prisma.causeEffect.findUnique({
    where: { id: failureModeId, deletedAt: null }
  })
  if (!failure) throw new ServiceError('Failure mode not found', 404)

  // Query TestPlan with failureModeId foreign key OR link table
  const [testPlans, total] = await Promise.all([
    prisma.testPlan.findMany({
      where: {
        failureModeId: failureModeId,
        deletedAt: null
      },
      select: {
        id: true,
        testId: true,
        title: true,
        description: true,
        status: true,
        priority: true,
        createdAt: true,
        updatedAt: true
      },
      skip: offset,
      take: limit,
      orderBy: { createdAt: 'desc' }
    }),
    prisma.testPlan.count({
      where: {
        failureModeId: failureModeId,
        deletedAt: null
      }
    })
  ])

  const mapped = testPlans.map(tp => ({
    id: tp.id,
    name: tp.title || tp.testId,
    type: 'testPlan' as const,
    description: tp.description || undefined,
    status: tp.status,
    metadata: {
      testId: tp.testId,
      priority: tp.priority
    },
    createdAt: tp.createdAt.toISOString(),
    updatedAt: tp.updatedAt.toISOString()
  }))

  return { data: mapped, total }
}
```

**Tasks:**
- [ ] Check if TestPlan has failureModeId FK or uses link table
- [ ] Implement appropriate query
- [ ] Transform to RelatedEntity format

### Phase 4: Service Layer - Get Related Mitigations (45-60 mins)

```typescript
export async function getRelatedMitigations(
  failureModeId: string,
  limit: number = 10,
  offset: number = 0
): Promise<{ data: RelatedEntity[], total: number }> {
  const failure = await prisma.causeEffect.findUnique({
    where: { id: failureModeId, deletedAt: null }
  })
  if (!failure) throw new ServiceError('Failure mode not found', 404)

  // MitigationAction has failureId FK
  const [mitigations, total] = await Promise.all([
    prisma.mitigationAction.findMany({
      where: {
        failureId: failureModeId,
        deletedAt: null
      },
      select: {
        id: true,
        action: true,
        description: true,
        implementationStatus: true,
        effectivenessScore: true,
        responsibleParty: true,
        targetDate: true,
        createdAt: true,
        updatedAt: true
      },
      skip: offset,
      take: limit,
      orderBy: { createdAt: 'desc' }
    }),
    prisma.mitigationAction.count({
      where: {
        failureId: failureModeId,
        deletedAt: null
      }
    })
  ])

  const mapped = mitigations.map(m => ({
    id: m.id,
    name: m.action,
    type: 'mitigation' as const,
    description: m.description || undefined,
    status: m.implementationStatus,
    metadata: {
      effectivenessScore: m.effectivenessScore,
      responsibleParty: m.responsibleParty,
      targetDate: m.targetDate?.toISOString()
    },
    createdAt: m.createdAt.toISOString(),
    updatedAt: m.updatedAt.toISOString()
  }))

  return { data: mapped, total }
}
```

### Phase 5: Service Layer - Get Related Scenarios & DCPs (45-60 mins each)

**Scenarios:**
```typescript
export async function getRelatedScenarios(
  failureModeId: string,
  limit: number = 10,
  offset: number = 0
): Promise<{ data: RelatedEntity[], total: number }> {
  // Query ScenarioFailure link table or Scenario with failureIds array
  const [scenarios, total] = await Promise.all([
    prisma.scenarioFailure.findMany({
      where: {
        failureId: failureModeId,
        deletedAt: null,
        scenario: { deletedAt: null }
      },
      include: {
        scenario: {
          select: {
            id: true,
            name: true,
            description: true,
            status: true,
            scenarioRPN: true,
            createdAt: true,
            updatedAt: true
          }
        }
      },
      skip: offset,
      take: limit
    }),
    prisma.scenarioFailure.count({
      where: {
        failureId: failureModeId,
        deletedAt: null,
        scenario: { deletedAt: null }
      }
    })
  ])

  return {
    data: scenarios.map(sf => ({
      id: sf.scenario.id,
      name: sf.scenario.name,
      type: 'scenario' as const,
      description: sf.scenario.description || undefined,
      status: sf.scenario.status,
      metadata: { scenarioRPN: sf.scenario.scenarioRPN },
      createdAt: sf.scenario.createdAt.toISOString(),
      updatedAt: sf.scenario.updatedAt.toISOString()
    })),
    total
  }
}
```

**DCPs:**
```typescript
export async function getRelatedDCPs(
  failureModeId: string,
  limit: number = 10,
  offset: number = 0
): Promise<{ data: RelatedEntity[], total: number }> {
  // Query DCPImpactAnalysis or link table
  const [dcps, total] = await Promise.all([
    prisma.dCPImpactAnalysis.findMany({
      where: {
        affectedFailureModeIds: {
          has: failureModeId
        },
        dcp: { deletedAt: null }
      },
      include: {
        dcp: {
          select: {
            id: true,
            dcpNumber: true,
            title: true,
            description: true,
            status: true,
            priority: true,
            createdAt: true,
            updatedAt: true
          }
        }
      },
      skip: offset,
      take: limit
    }),
    prisma.dCPImpactAnalysis.count({
      where: {
        affectedFailureModeIds: {
          has: failureModeId
        },
        dcp: { deletedAt: null }
      }
    })
  ])

  return {
    data: dcps.map(ia => ({
      id: ia.dcp.id,
      name: ia.dcp.title || ia.dcp.dcpNumber,
      type: 'dcp' as const,
      description: ia.dcp.description || undefined,
      status: ia.dcp.status,
      metadata: {
        dcpNumber: ia.dcp.dcpNumber,
        priority: ia.dcp.priority
      },
      createdAt: ia.dcp.createdAt.toISOString(),
      updatedAt: ia.dcp.updatedAt.toISOString()
    })),
    total
  }
}
```

### Phase 6: Update Route Handlers (30-45 mins)

**Replace ALL stub implementations with service calls:**

```typescript
// components endpoint
router.get('/:id/components', async (req: Request, res: Response, next: NextFunction) => {
  try {
    const { id } = req.params
    const limit = parseInt(req.query.limit as string) || 10
    const offset = parseInt(req.query.offset as string) || 0

    const result = await causeEffectService.getRelatedComponents(id, limit, offset)

    res.status(200).json(result)
  } catch (error) {
    next(error)
  }
})

// requirements endpoint
router.get('/:id/requirements', async (req: Request, res: Response, next: NextFunction) => {
  try {
    const { id } = req.params
    const limit = parseInt(req.query.limit as string) || 10
    const offset = parseInt(req.query.offset as string) || 0

    const result = await causeEffectService.getRelatedRequirements(id, limit, offset)

    res.status(200).json(result)
  } catch (error) {
    next(error)
  }
})

// ... repeat for test-plans, mitigations, scenarios, dcps
```

**Tasks:**
- [ ] Update all 6 route handlers
- [ ] Remove stub comments
- [ ] Add query parameter parsing (limit, offset)
- [ ] Add proper error handling
- [ ] Test each endpoint with curl

### Phase 7: Testing & Validation (60-90 mins)

**Backend Testing:**
```bash
# Test with real failure mode ID from database
FAILURE_ID="ce_1763904232602_sqcahof"

# Test each endpoint
curl "http://localhost:8001/api/cause-effects/$FAILURE_ID/components"
curl "http://localhost:8001/api/cause-effects/$FAILURE_ID/requirements"
curl "http://localhost:8001/api/cause-effects/$FAILURE_ID/test-plans"
curl "http://localhost:8001/api/cause-effects/$FAILURE_ID/mitigations"
curl "http://localhost:8001/api/cause-effects/$FAILURE_ID/scenarios"
curl "http://localhost:8001/api/cause-effects/$FAILURE_ID/dcps"

# Verify responses have real data (not empty arrays)
```

**Frontend Testing:**
- [ ] Navigate to Cause & Effect page
- [ ] Click on a failure mode
- [ ] Verify Related Entities Panel shows components
- [ ] Click "View all" link for components
- [ ] Verify navigation to full list works
- [ ] Repeat for all 6 entity types
- [ ] Test on Components page (reverse direction)
- [ ] Test on Requirements page
- [ ] Test on Test Plans page

**Test Data Creation:**
- [ ] Open Prisma Studio
- [ ] Create test failure mode
- [ ] Create 2-3 components
- [ ] Create ComponentFailureLink records
- [ ] Create 1-2 requirements
- [ ] Create RequirementLink records
- [ ] Create 1-2 test plans
- [ ] Create 1-2 mitigations
- [ ] Verify data appears in Related Entities Panel

## Success Criteria

### ✅ Definition of Done

- [ ] All 6 service functions implemented with real Prisma queries
- [ ] All 6 route handlers call service functions (no stubs)
- [ ] Backend endpoints return real data from database (verified with curl)
- [ ] Frontend Related Entities Panel displays real data (verified in browser)
- [ ] Pagination works (limit/offset parameters)
- [ ] Error handling works (404 for invalid IDs)
- [ ] Soft delete filter applied (deletedAt: null)
- [ ] TypeScript compilation passes
- [ ] No console errors in browser
- [ ] **Evidence required:** Screenshots showing populated Related Entities Panel

### ❌ NOT Done Until

- [ ] Can see real components when viewing failure mode
- [ ] Can see real failures when viewing component
- [ ] Can see real requirements, test plans, mitigations
- [ ] Clicking entity in panel navigates to detail page
- [ ] "View all (N)" link shows correct count
- [ ] Empty state shows when no relationships exist (not error)

## Files to Create/Modify

**Modify:**
- `/packages/backend/src/services/causeEffect.service.ts` - Add 6 new functions (~350 lines)
- `/packages/backend/src/routes/causeEffect.routes.ts` - Replace stub handlers (~100 lines modified)

**Total Code:** ~450 lines of real Prisma queries

## Acceptance Tests

### Test 1: Components Endpoint Returns Real Data
```bash
# Setup
1. Create failure mode in Prisma Studio (ID: fail_123)
2. Create component (ID: comp_456)
3. Create ComponentFailureLink (componentId: comp_456, causeEffectId: fail_123)

# Test
curl http://localhost:8001/api/cause-effects/fail_123/components

# Expected Response
{
  "data": [
    {
      "id": "comp_456",
      "name": "Motor Assembly",
      "type": "component",
      "description": "Main motor unit",
      "status": "verified",
      "metadata": { "componentType": "Electrical", "level": 2 },
      "createdAt": "2025-11-23T...",
      "updatedAt": "2025-11-23T..."
    }
  ],
  "total": 1
}
```

### Test 2: Frontend Panel Shows Real Data
```
1. Navigate to /cause-effect
2. Click on failure mode in grid
3. **Verify:** Right panel shows "Related Components" section
4. **Verify:** Component "Motor Assembly" appears in list
5. **Verify:** Shows count "(1)"
6. Click on "Motor Assembly" link
7. **Verify:** Navigates to /components?id=comp_456
```

### Test 3: Pagination Works
```bash
# Create 15 component links
# Test with limit=5
curl "http://localhost:8001/api/cause-effects/fail_123/components?limit=5&offset=0"
# Verify: Returns 5 items, total=15

curl "http://localhost:8001/api/cause-effects/fail_123/components?limit=5&offset=5"
# Verify: Returns next 5 items, total=15
```

### Test 4: Empty State Handled Gracefully
```bash
# Test with failure mode that has no links
curl http://localhost:8001/api/cause-effects/fail_789/components

# Expected Response
{
  "data": [],
  "total": 0
}

# Frontend should show: "No related components found" (not error)
```

## Estimated Timeline

- **Phase 1:** 60-90 mins (Components)
- **Phase 2:** 60-90 mins (Requirements)
- **Phase 3:** 45-60 mins (Test Plans)
- **Phase 4:** 45-60 mins (Mitigations)
- **Phase 5:** 90-120 mins (Scenarios + DCPs)
- **Phase 6:** 30-45 mins (Route handlers)
- **Phase 7:** 60-90 mins (Testing)

**Total: 6-8.5 hours**

## Risk Assessment

**Low Risk:**
- Straightforward Prisma queries
- Clear database schema
- No breaking changes

**Medium Risk:**
- Some link tables may have different names than expected
- May need to check schema first

**Mitigation:**
- Check Prisma schema before each implementation
- Test with small dataset first
- Rollback plan: Keep stub endpoints temporarily in separate route file
