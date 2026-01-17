# SoW-BUGFIX-001: Related Entities Backend - Technical Context

**Last Updated:** 2025-11-23

## Problem Discovery

User reported: "when i look on components, commissioning tabs any tab where we have these 'related' side bar. its always broken"

**Root Cause:** ALL 6 related entities endpoints in causeEffect.routes.ts (lines 140-230) return stub data.

## Database Schema

**Link Tables (Existing):**
- ComponentFailureLink: component ↔ failure mode
- RequirementLink: requirement ↔ any entity (polymorphic)
- TestPlan: has failureModeId FK
- MitigationAction: has failureId FK
- ScenarioFailure: scenario ↔ failure
- DCPImpactAnalysis: has affectedFailureModeIds array

## API Response Format

```typescript
interface RelatedEntitiesResponse {
  data: RelatedEntity[]
  total: number
}

interface RelatedEntity {
  id: string
  name: string
  type: 'component' | 'requirement' | 'testPlan' | 'mitigation' | 'scenario' | 'dcp'
  description?: string
  status: string
  metadata: Record<string, any>
  createdAt: string
  updatedAt: string
}
```

## Files to Modify

**Backend:**
- `/packages/backend/src/services/causeEffect.service.ts` - Add 6 functions
- `/packages/backend/src/routes/causeEffect.routes.ts` - Replace stubs (lines 140-230)

**No Frontend Changes Needed** - Already implemented and working

## Query Patterns

**Pattern 1: Link Table Query (Components)**
```typescript
const links = await prisma.componentFailureLink.findMany({
  where: {
    causeEffectId: failureModeId,
    deletedAt: null,
    component: { deletedAt: null }
  },
  include: { component: { select: { ...fields } } },
  skip: offset,
  take: limit
})
```

**Pattern 2: Foreign Key Query (Test Plans)**
```typescript
const testPlans = await prisma.testPlan.findMany({
  where: {
    failureModeId: failureModeId,
    deletedAt: null
  },
  select: { ...fields },
  skip: offset,
  take: limit
})
```

**Pattern 3: Array Contains Query (DCPs)**
```typescript
const dcps = await prisma.dCPImpactAnalysis.findMany({
  where: {
    affectedFailureModeIds: { has: failureModeId },
    dcp: { deletedAt: null }
  },
  include: { dcp: { select: { ...fields } } },
  skip: offset,
  take: limit
})
```

## Status Mapping

Requirements have custom VerificationStatus enum:
```typescript
function mapVerificationStatus(status: VerificationStatus): string {
  const map = {
    NOT_STARTED: 'pending',
    IN_PROGRESS: 'in-progress',
    VERIFIED: 'verified',
    FAILED: 'failed'
  }
  return map[status] || 'pending'
}
```
