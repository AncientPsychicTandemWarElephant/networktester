# Component Hierarchy Enhancements - Context

## Project Information
**Project:** FMEASTUDIO
**Architecture:** Monorepo with pnpm workspaces
**Stack:** React 18 + TypeScript + Node.js + Express + PostgreSQL + Prisma

## Relevant Files

### Existing Files to Modify

**Backend:**
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/routes/components.routes.ts` - Add related data endpoint
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/services/components.service.ts` - Add related data service method

**Frontend:**
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/pages/ComponentHierarchy.tsx` - Enhance with new sections
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/pages/ComponentHierarchy.css` - Add styles for new sections
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/hooks/useComponents.ts` - Add useComponentRelated hook

### New Files to Create

**Frontend Components:**
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/RiskSummaryCard.tsx` - Risk summary display
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/QuickActionsBar.tsx` - Navigation buttons
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/RelatedItemsPreview.tsx` - Preview of related data
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/utils/navigationHelpers.ts` - Helper functions for cross-tab navigation

**Shared Types:**
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/shared/src/types/componentRelated.ts` - Type for related data response

### Test Files
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/__tests__/components.test.ts` - Add tests for related endpoint
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/__tests__/RiskSummaryCard.test.tsx` - Component tests
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/tests/e2e/cross-linking.spec.ts` - E2E navigation tests

## Shared Technical Decisions

**IMPORTANT:** This feature uses calculations and patterns defined in:
- `/home/nicktrevean/dev/active/SHARED_TECHNICAL_DECISIONS.md`
- RPN calculation logic
- Chart library (Recharts)
- Error response standards

## Forward Schema References

This feature references tables created in later phases. Implementation must handle cases where these tables don't exist yet:

### From Phase 3 (State-Based Risk Assessment):

**ComponentEffect Table:**
```prisma
model ComponentEffect {
  id               String    @id @default(uuid())
  failureId        String
  componentId      String
  severityOverride Int?      // Component-specific severity (1-10)
  createdAt        DateTime  @default(now())
  deletedAt        DateTime?

  failure   Failure   @relation(fields: [failureId], references: [id], onDelete: Cascade)
  component Component @relation(fields: [componentId], references: [id], onDelete: Cascade)

  @@unique([failureId, componentId])
  @@index([failureId])
  @@index([componentId])
}
```

**StateRiskOverride Table:**
```prisma
model StateRiskOverride {
  id         String      @id @default(uuid())
  failureId  String
  stateId    String
  severity   Int         // 1-10
  occurrence Int         // 1-10
  detection  Int         // 1-10
  rationale  String?     @db.Text
  createdAt  DateTime    @default(now())
  updatedAt  DateTime    @updatedAt
  deletedAt  DateTime?

  failure Failure     @relation(fields: [failureId], references: [id], onDelete: Cascade)
  state   SystemState @relation(fields: [stateId], references: [id], onDelete: Restrict)

  @@unique([failureId, stateId])
  @@index([failureId])
  @@index([stateId])
}
```

### From Phase 4 (Operational User Stories):

**OperationalStep Table:**
```prisma
model OperationalStep {
  id             String      @id @default(uuid())
  userStoryId    String
  stateId        String
  sequenceNumber Int
  description    String      @db.Text
  duration       Int?        // seconds
  notes          String?     @db.Text
  createdAt      DateTime    @default(now())
  updatedAt      DateTime    @updatedAt
  deletedAt      DateTime?

  userStory UserStory   @relation(fields: [userStoryId], references: [id], onDelete: Cascade)
  state     SystemState @relation(fields: [stateId], references: [id], onDelete: Restrict)
  offRamps  OffRamp[]

  @@unique([userStoryId, sequenceNumber])
  @@index([userStoryId])
  @@index([stateId])
}
```

**Until these tables exist:**
- Risk summary should show empty state with message: "Risk data available after Phase 3 (State-Based Risk Assessment)"
- User stories preview should show: "Story data available after Phase 4 (Operational User Stories)"
- Backend endpoint should return empty arrays with appropriate messages

## Key Decisions

### Decision 1: Single Endpoint for All Related Data
**Choice:** Create one `/api/components/:id/related` endpoint that returns all related data
**Rationale:**
- Reduces network requests (1 instead of 4-5)
- Simplifies frontend logic
- Backend can optimize queries together
**Alternatives Considered:**
- Separate endpoints for each data type → Rejected: Too many requests
- Client-side aggregation → Rejected: Too slow, multiple round-trips

### Decision 2: Top N Items Only in Preview
**Choice:** Show top 3 failures, 3 stories in preview with "View all" link
**Rationale:**
- Keeps UI clean and focused
- Faster queries (LIMIT 3)
- Encourages navigation to full view for details
**Alternatives Considered:**
- Show all items → Rejected: Clutters UI, slow with many items
- Pagination in preview → Rejected: Too complex for preview

### Decision 3: Risk Summary by State
**Choice:** Show base risk + risk in each state (collapsible)
**Rationale:**
- Highlights state-based FMEA innovation
- Users can see which states are riskiest for this component
- Aligns with design docs
**Alternatives Considered:**
- Show only base risk → Rejected: Misses the point of state-based FMEA
- Show only max risk → Rejected: Loses context

### Decision 4: Navigation via URL State
**Choice:** Pass filters via URL params when navigating (e.g., `/cause-effect?componentId=123`)
**Rationale:**
- Shareable URLs (can bookmark filtered views)
- Browser back button works correctly
- React Router standard pattern
**Alternatives Considered:**
- React Context for filters → Rejected: Not shareable, lost on refresh
- Local storage → Rejected: Stale data issues

## Architecture Overview

This enhancement creates Component Hierarchy as a **navigation hub** that shows relationships to other parts of the system.

### Data Flow

**Viewing Component:**
1. User selects component in tree
2. ComponentDetailPanel displays
3. Fetch GET `/api/components/:id/related`
4. Backend queries:
   - ComponentEffect table for failures affecting this component
   - StateRiskOverride for state-specific RPNs
   - OperationalStep to find stories using this component
   - Aggregate and calculate risk summaries
5. Return combined result
6. Frontend displays:
   - Risk Summary Card (by state)
   - Quick Actions (navigation buttons)
   - Related Items Preview (top failures, stories)

**Navigating to C&E:**
1. User clicks "View Failures (8) →"
2. navigationHelpers.navigateToCauseEffect(componentId)
3. Navigate to `/cause-effect?componentId=123`
4. C&E page loads and reads componentId from URL params
5. C&E page auto-filters to show only failures affecting component 123

### Component Interaction

```
ComponentHierarchy (Enhanced)
├── ComponentTree (Existing - no changes)
└── ComponentDetailPanel (Enhanced)
    ├── BasicInfo (Existing)
    ├── RiskSummaryCard (NEW)
    │   ├── BaseRiskDisplay
    │   └── StateRiskBreakdown (collapsible)
    ├── QuickActionsBar (NEW)
    │   ├── ViewFailuresButton
    │   ├── ViewRiskProfileButton
    │   ├── ViewStoriesButton
    │   └── VisualizeButton
    └── RelatedItemsPreview (NEW)
        ├── TopFailuresList (top 3)
        ├── RelatedStoriesList (top 3)
        └── ViewAllLinks
```

## Database Schema Changes

**None** - This feature uses existing tables and relationships:
- Component (existing)
- ComponentEffect (future, Phase 3)
- StateRiskOverride (future, Phase 3)
- OperationalStep (future, Phase 4)

## API Contracts

### GET /api/components/:id/related
**Purpose:** Fetch all related data for a component in one request

**Path Params:**
- `id` (string, required) - Component UUID

**Query Params:**
- `includeDeleted` (boolean, optional) - Include soft-deleted related items

**Response:**
```json
{
  "componentId": "uuid",
  "componentName": "Grinding Head",
  "componentPath": "Robot System > Grinding Module > Grinding Head",

  "riskSummary": {
    "baseRPN": 80,
    "totalFailures": 8,
    "byState": [
      {
        "stateId": "uuid",
        "stateName": "IDLE",
        "stateColor": "🟢",
        "totalRPN": 30,
        "avgRPN": 15,
        "maxRPN": 30,
        "criticalCount": 0,
        "highCount": 0,
        "mediumCount": 2
      },
      {
        "stateId": "uuid",
        "stateName": "GRINDING",
        "stateColor": "🔴",
        "totalRPN": 620,
        "avgRPN": 155,
        "maxRPN": 200,
        "criticalCount": 3,
        "highCount": 3,
        "mediumCount": 2
      }
    ]
  },

  "failures": {
    "total": 8,
    "top3": [
      {
        "id": "uuid",
        "name": "Loss of 72V Power",
        "category": "Electrical",
        "baseRPN": 80,
        "maxRPN": 150,
        "maxRPNState": "GRINDING"
      },
      {
        "id": "uuid",
        "name": "Sensor Drift",
        "category": "Machine",
        "baseRPN": 70,
        "maxRPN": 140,
        "maxRPNState": "GRINDING"
      },
      {
        "id": "uuid",
        "name": "Mechanical Wear",
        "category": "Machine",
        "baseRPN": 65,
        "maxRPN": 130,
        "maxRPNState": "GRINDING"
      }
    ]
  },

  "userStories": {
    "total": 3,
    "top3": [
      {
        "id": "uuid",
        "title": "Weld Grinding Operation",
        "statesUsed": ["DEPLOYMENT", "GRINDING", "RETRACTION"],
        "offRampCount": 6
      },
      {
        "id": "uuid",
        "title": "Emergency Shutdown Procedure",
        "statesUsed": ["GRINDING", "RETRACTION", "IDLE"],
        "offRampCount": 3
      }
    ]
  },

  "statesReferenced": [
    { "id": "uuid", "name": "IDLE", "color": "🟢" },
    { "id": "uuid", "name": "DEPLOYMENT", "color": "🟡" },
    { "id": "uuid", "name": "GRINDING", "color": "🔴" },
    { "id": "uuid", "name": "RETRACTION", "color": "🟡" }
  ]
}
```

**Error Responses:**
- 404: Component not found
- 500: Server error

## Integration Points

### Integrates With
- **Component Hierarchy (existing):** Enhances detail view
- **Cause & Effect (Phase 3):** Navigation target, provides failure data
- **User Stories (Phase 4):** Navigation target, provides story data
- **Risk Assessment (Phase 5):** Navigation target for risk profile
- **Visualizations (Phase 6):** Navigation target for visual analysis

### Shared Dependencies
- React Router for navigation
- URL params for filter state
- Prisma for database queries
- React Query for data fetching

## Dependencies

### External Libraries
- **None new** - Uses existing project dependencies

### Internal Modules
- Component Hierarchy page (existing)
- Components service (existing, enhanced)
- Navigation utilities (new)

## Technical Constraints

### Performance Requirements
- Related data endpoint completes in < 200ms
- Risk summary calculation optimized with indexes
- Top N queries use LIMIT to avoid scanning all rows

### Browser/Platform Support
- Same as existing Component Hierarchy page
- Modern browsers only

### Scalability Considerations
- Tested with components having 50+ failures
- Pagination not needed for preview (top 3 only)
- Full lists viewed in destination tabs

## Environment Configuration

### Environment Variables
- None needed (uses existing config)

### Feature Flags
- None needed

## Known Issues / Gotchas

### Issue 1: Risk Summary Without Phase 3
Until Phase 3 (State-Based Risk) is implemented, risk summary will show placeholder data or "Coming Soon" message.

**Mitigation:** Show empty state with helpful message, or defer this feature until Phase 3 complete.

### Issue 2: Stale Related Data
Related data might become stale if failures/stories are updated in another tab while viewing component.

**Mitigation:** React Query cache invalidation, refetch on tab focus.

### Issue 3: Navigation Back Button
Users might get confused if back button doesn't preserve component selection.

**Mitigation:** Use URL params for selected component too, not just filters.

## References

### Related Features
- Phase 3: State-Based Risk Assessment
- Phase 4: User Stories with Operational Flow
- Phase 5: Risk Assessment Dashboard

### Design Documents
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/CROSS_LINKING_AND_NAVIGATION_ANALYSIS.md` - Complete cross-linking spec
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/COMPONENT_HIERARCHY_DESIGN_SPEC.md` - Original design

### External Documentation
- [React Router URL Params](https://reactrouter.com/en/main/hooks/use-search-params)
- [React Query Invalidation](https://tanstack.com/query/latest/docs/react/guides/query-invalidation)

## 🚨 CRITICAL: Schema Mapping & Implementation Guide

**READ FIRST**: This feature references documentation naming that differs from actual schema:

### Schema Reference
See **[SCHEMA_MAPPING.md](../SCHEMA_MAPPING.md)** for complete mapping:
- Documentation "Failure" → Actual schema: `CauseEffect` (filter by `type = 'FAILURE_MODE'`)
- Documentation `component.name` → Actual schema: `component.componentName`
- Tables `SystemState`, `StateRiskOverride`, `ComponentEffect`, `OperationalStep` are NEW - see [MISSING_SCHEMA_TABLES.prisma](../MISSING_SCHEMA_TABLES.prisma)

### Implementation Patterns
See **[IMPLEMENTATION_PATTERNS.md](../IMPLEMENTATION_PATTERNS.md)** for:
- Service layer pattern
- Route handler pattern
- React Query hooks pattern
- API client pattern

---

## 📝 Actual Implementation Queries

### Backend Service Method (ComponentsService.ts)

**IMPORTANT**: Use these actual queries, not the idealized documentation examples.

#### Option A: Using NEW Schema (After Migration)

```typescript
// Add this method to ComponentsService class
async getComponentRelated(componentId: string) {
  // Verify component exists
  const component = await this.prisma.component.findUnique({
    where: { id: componentId },
    select: { id: true, componentName: true, parentId: true }
  });

  if (!component) {
    throw new Error(`Component with id ${componentId} not found`);
  }

  // Calculate component path (recursive)
  const path = await this.getComponentPath(componentId);

  // Get failures affecting this component (NEW ComponentEffect table)
  const componentEffects = await this.prisma.componentEffect.findMany({
    where: {
      componentId,
      deletedAt: null
    },
    include: {
      failure: {
        include: {
          stateRiskOverrides: {
            where: { deletedAt: null },
            include: { state: true }
          }
        }
      }
    },
    orderBy: {
      failure: { rpn: 'desc' }
    },
    take: 3
  });

  // Get state-based risk summary
  const states = await this.prisma.systemState.findMany({
    where: { deletedAt: null },
    orderBy: { sortOrder: 'asc' }
  });

  const riskByState = states.map(state => {
    const stateFailures = componentEffects.filter(ce =>
      ce.failure.stateRiskOverrides.some(sro => sro.stateId === state.id)
    );

    const rpns = stateFailures.map(ce => {
      const override = ce.failure.stateRiskOverrides.find(sro => sro.stateId === state.id);
      return override
        ? override.severity * override.occurrence * override.detection
        : ce.failure.severity * ce.failure.occurrence * ce.failure.detection;
    });

    return {
      stateId: state.id,
      stateName: state.name,
      stateColor: state.colorCode,
      totalRPN: rpns.reduce((sum, rpn) => sum + rpn, 0),
      avgRPN: rpns.length > 0 ? Math.round(rpns.reduce((sum, rpn) => sum + rpn, 0) / rpns.length) : 0,
      maxRPN: rpns.length > 0 ? Math.max(...rpns) : 0,
      criticalCount: rpns.filter(r => r > 200).length,
      highCount: rpns.filter(r => r >= 100 && r <= 200).length,
      mediumCount: rpns.filter(r => r >= 40 && r < 100).length
    };
  });

  // Get user stories using this component (via OperationalStep)
  const storyLinks = await this.prisma.componentStoryLink.findMany({
    where: {
      componentId,
      deletedAt: null
    },
    include: {
      userStory: {
        include: {
          operationalSteps: {
            where: { deletedAt: null },
            include: {
              state: true,
              offRamps: { where: { deletedAt: null } }
            }
          }
        }
      }
    },
    take: 3
  });

  return {
    componentId: component.id,
    componentName: component.componentName,
    componentPath: path,
    riskSummary: {
      baseRPN: componentEffects.reduce((sum, ce) => sum + ce.failure.rpn, 0),
      totalFailures: componentEffects.length,
      byState: riskByState
    },
    failures: {
      total: componentEffects.length,
      top3: componentEffects.map(ce => ({
        id: ce.failure.id,
        name: ce.failure.name,
        category: ce.failure.category || 'Uncategorized',
        baseRPN: ce.failure.rpn,
        maxRPN: Math.max(
          ce.failure.rpn,
          ...ce.failure.stateRiskOverrides.map(sro => sro.severity * sro.occurrence * sro.detection)
        ),
        maxRPNState: ce.failure.stateRiskOverrides.length > 0
          ? ce.failure.stateRiskOverrides.reduce((max, sro) => {
              const rpn = sro.severity * sro.occurrence * sro.detection;
              return rpn > max.rpn ? { rpn, state: sro.state.name } : max;
            }, { rpn: 0, state: '' }).state
          : null
      }))
    },
    userStories: {
      total: storyLinks.length,
      top3: storyLinks.map(link => ({
        id: link.userStory.id,
        title: link.userStory.title,
        statesUsed: [...new Set(link.userStory.operationalSteps.map(step => step.state.name))],
        offRampCount: link.userStory.operationalSteps.reduce((sum, step) => sum + step.offRamps.length, 0)
      }))
    },
    statesReferenced: states.map(s => ({
      id: s.id,
      name: s.name,
      color: s.colorCode
    }))
  };
}

// Helper method to calculate component path
private async getComponentPath(componentId: string): Promise<string> {
  const parts: string[] = [];
  let currentId: string | null = componentId;

  while (currentId) {
    const component = await this.prisma.component.findUnique({
      where: { id: currentId },
      select: { componentName: true, parentId: true }
    });

    if (!component) break;
    parts.unshift(component.componentName);
    currentId = component.parentId;
  }

  return parts.join(' > ');
}
```

#### Option B: Using CURRENT Schema (Until Migration)

```typescript
// Fallback version using existing ComponentFailureLink
async getComponentRelated(componentId: string) {
  const component = await this.prisma.component.findUnique({
    where: { id: componentId },
    select: { id: true, componentName: true, parentId: true }
  });

  if (!component) {
    throw new Error(`Component with id ${componentId} not found`);
  }

  const path = await this.getComponentPath(componentId);

  // Use existing ComponentFailureLink table
  const failureLinks = await this.prisma.componentFailureLink.findMany({
    where: {
      componentId,
      deletedAt: null
    },
    include: {
      causeEffect: {
        where: {
          type: 'FAILURE_MODE',
          deletedAt: null
        }
      }
    },
    take: 3
  });

  const failures = failureLinks
    .filter(link => link.causeEffect)
    .map(link => ({
      id: link.causeEffect.id,
      name: link.causeEffect.name,
      category: 'Uncategorized', // Not in current schema
      baseRPN: link.causeEffect.rpn,
      maxRPN: link.causeEffect.rpn, // No state overrides in current schema
      maxRPNState: null
    }));

  // User stories via ComponentStoryLink
  const storyLinks = await this.prisma.componentStoryLink.findMany({
    where: {
      componentId,
      deletedAt: null
    },
    include: {
      userStory: true
    },
    take: 3
  });

  return {
    componentId: component.id,
    componentName: component.componentName,
    componentPath: path,
    riskSummary: {
      baseRPN: failures.reduce((sum, f) => sum + f.baseRPN, 0),
      totalFailures: failures.length,
      byState: [], // Empty until SystemState table exists
      message: 'State-based risk data available after Phase 2 migration'
    },
    failures: {
      total: failures.length,
      top3: failures
    },
    userStories: {
      total: storyLinks.length,
      top3: storyLinks.map(link => ({
        id: link.userStory.id,
        title: link.userStory.title,
        statesUsed: [], // Empty until OperationalStep table exists
        offRampCount: 0,
        message: 'Story workflow data available after Phase 4 migration'
      }))
    },
    statesReferenced: []
  };
}
```

### Route Handler (components.routes.ts)

```typescript
// Add this route to existing components.routes.ts
router.get('/:id/related', async (req: Request, res: Response) => {
  try {
    const data = await componentsService.getComponentRelated(req.params.id);

    res.json({
      success: true,
      data
    });
  } catch (error) {
    const status = error.message.includes('not found') ? 404 : 500;
    res.status(status).json({
      success: false,
      error: error instanceof Error ? error.message : 'Unknown error'
    });
  }
});
```

### Frontend Hook (useComponents.ts)

```typescript
// Add to existing useComponents.ts
export function useComponentRelated(componentId: string) {
  return useQuery({
    queryKey: componentKeys.related(componentId),
    queryFn: () => componentsApi.getRelated(componentId),
    enabled: !!componentId,
    staleTime: 2 * 60 * 1000, // 2 minutes
  });
}

// Add to componentKeys object
export const componentKeys = {
  all: ['components'] as const,
  // ... existing keys
  related: (id: string) => [...componentKeys.all, 'related', id] as const,
};
```

### Frontend API Client (components.api.ts)

```typescript
// Add to existing componentsApi object
export const componentsApi = {
  // ... existing methods

  async getRelated(id: string): Promise<ComponentRelatedData> {
    const response = await apiClient.get(`/components/${id}/related`);
    return response.data.data;
  }
};
```

---

## 📋 Pre-Implementation Checklist

Before starting implementation:

- [ ] Read [SCHEMA_MAPPING.md](../SCHEMA_MAPPING.md) - Understand actual vs documentation table/field names
- [ ] Read [IMPLEMENTATION_PATTERNS.md](../IMPLEMENTATION_PATTERNS.md) - Understand codebase patterns
- [ ] Verify if NEW schema tables exist (SystemState, ComponentEffect, etc.):
  ```bash
  cd /home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend
  npx prisma studio  # Visual check
  # OR
  psql fmeastudio -c "\dt"  # List all tables
  ```
- [ ] If NEW tables DON'T exist:
  - Use "Option B" queries (current schema)
  - Return empty arrays with messages for missing data
  - Plan migration using [MISSING_SCHEMA_TABLES.prisma](../MISSING_SCHEMA_TABLES.prisma)
- [ ] If NEW tables DO exist:
  - Use "Option A" queries (new schema)
  - Implement full state-based risk summaries
- [ ] Verify existing files:
  - Check if ComponentHierarchy.tsx exists (may need to create from scratch)
  - Check if ComponentsService.ts exists (should exist, enhance it)
  - Check if useComponents.ts exists (may need to create)

---

**Last Updated:** 2025-11-06 19:00
**Maintained By:** Development Team
**Status:** Implementation-ready with schema migration plan
