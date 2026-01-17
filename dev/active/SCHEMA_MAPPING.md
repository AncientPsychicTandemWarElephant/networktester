# FMEASTUDIO Schema Mapping Guide

**Purpose**: Maps documentation terminology to actual Prisma schema
**Last Updated**: 2025-11-06
**Status**: CRITICAL REFERENCE - Read this first before implementing any feature

---

## 📋 Quick Reference Table

| Documentation Term | Actual Schema Table | Type Filter | Notes |
|-------------------|---------------------|-------------|-------|
| **Failure** | `CauseEffect` | `type = 'FAILURE_MODE'` | Failures are a subset of CauseEffect |
| **Root Cause** | `CauseEffect` | `type = 'ROOT_CAUSE'` | Root causes are also CauseEffect |
| **System State** | `SystemState` | N/A | ⚠️ NEW TABLE - must be created |
| **Component** | `Component` | N/A | ✅ Exists in current schema |
| **User Story** | `UserStory` | N/A | ✅ Exists in current schema |
| **Mitigation** | `MitigationAction` | N/A | ✅ Exists (different from MitigationLayer) |

---

## 🔄 Data Model Evolution

### Current Schema (Phase 1-7)
The existing database uses this model:

```
CauseEffect (type: FAILURE_MODE | ROOT_CAUSE)
├── FailureCascadeLink (failure → downstream failures)
├── FailureCauseLink (failure → root causes)
├── ComponentFailureLink (component ↔ failure)
└── MitigationAction (mitigation strategies)

Component (hierarchical)
├── ComponentStoryLink (component ↔ user story)
└── ComponentFailureLink (component ↔ failure)

UserStory
└── ComponentStoryLink (story ↔ component)
```

### New Schema (Phases 2-4) - TO BE ADDED
Documentation references this enhanced model:

```
SystemState (NEW - operational states like IDLE, GRINDING)
└── StateRiskOverride (NEW - state-specific S.O.D values)

CauseEffect (same, but now has state overrides)
├── StateRiskOverride (NEW - failure risk changes by state)
├── ComponentEffect (NEW - replaces ComponentFailureLink)
└── OffRamp (NEW - failure points in operational stories)

Component
└── ComponentEffect (NEW - replaces ComponentFailureLink)

UserStory
└── OperationalStep (NEW - step-by-step workflow)
    └── OffRamp (NEW - where failures can occur in steps)
        └── MitigationLayer (NEW - protective measures per off-ramp)
```

---

## 🗺️ Field Name Mappings

### CauseEffect Table

| Documentation | Actual Field | Type | Notes |
|--------------|--------------|------|-------|
| `failure.name` | `name` | String | ✅ Correct |
| `failure.baseSeverity` | `severity` | Int | ⚠️ No "base" prefix in schema |
| `failure.baseOccurrence` | `occurrence` | Int | ⚠️ No "base" prefix in schema |
| `failure.baseDetection` | `detection` | Int | ⚠️ No "base" prefix in schema |
| `failure.baseRPN` | `rpn` | Int | ⚠️ No "base" prefix in schema |
| `failure.category` | N/A | N/A | ❌ MISSING - must add to schema |
| `failure.description` | N/A | N/A | ❌ MISSING - currently only has `cause` and `effect` |

### Component Table

| Documentation | Actual Field | Type | Notes |
|--------------|--------------|------|-------|
| `component.name` | `componentName` | String | ⚠️ Different field name! |
| `component.description` | `description` | String? | ✅ Correct |
| `component.path` | N/A | N/A | ❌ Must be calculated from `parentId` hierarchy |
| `component.parentId` | `parentId` | String? | ✅ Correct |

### UserStory Table

| Documentation | Actual Field | Type | Notes |
|--------------|--------------|------|-------|
| `userStory.title` | `title` | String | ✅ Correct |
| `userStory.description` | N/A | N/A | ❌ MISSING - schema has `goal` and `benefit` instead |
| `userStory.role` | `role` | String | ✅ Exists |
| `userStory.goal` | `goal` | String | ✅ Exists |
| `userStory.benefit` | `benefit` | String | ✅ Exists |

---

## 🔧 Relationship Mappings

### Component ↔ Failure

**Documentation says**:
```prisma
model ComponentEffect {
  failureId String
  componentId String
  severityOverride Int?
}
```

**Current schema has**:
```prisma
model ComponentFailureLink {
  componentId String
  causeEffectId String
  linkType String
}
```

**Migration strategy**:
- Keep existing `ComponentFailureLink` for backward compatibility
- Add new `ComponentEffect` table for state-based FMEA features
- Eventually migrate data from old → new table

### Mitigation Actions

**Documentation references two models**:
1. `MitigationAction` (current) - Simple mitigation strategies
2. `MitigationLayer` (new) - Detailed mitigation layers per off-ramp

**Schema evolution**:
```
OLD: CauseEffect ─→ MitigationAction
NEW: CauseEffect ─→ OffRamp ─→ MitigationLayer
```

---

## ⚠️ Critical Schema Gaps

### 1. SystemState Table (MISSING)
**Impact**: Blocks 5 features
**Required for**: State-based RPN, State Transitions, Story Workflows

**Solution**: Create table using `/home/nicktrevean/dev/active/MISSING_SCHEMA_TABLES.prisma`

### 2. StateRiskOverride Table (MISSING)
**Impact**: Blocks state-based RPN calculations
**Required for**: Dashboard KPIs, Risk Heatmap, Component Risk Summary

**Solution**: Create after SystemState exists

### 3. OperationalStep + OffRamp Tables (MISSING)
**Impact**: Blocks User Stories and Flow Visualizations
**Required for**: Story Builder, Timeline Viz, Mitigation Tracking

**Solution**: Create after SystemState exists

### 4. ComponentEffect Table (MISSING)
**Impact**: Blocks component-specific severity overrides
**Workaround**: Use ComponentFailureLink until ComponentEffect created

**Solution**: Create alongside StateRiskOverride

---

## 📝 Writing Queries: Current Schema

### Query Failures (CauseEffect with type filter)

```typescript
// ❌ WRONG (documentation example)
const failures = await prisma.failure.findMany({
  where: { deletedAt: null }
});

// ✅ CORRECT (actual schema)
const failures = await prisma.causeEffect.findMany({
  where: {
    deletedAt: null,
    type: 'FAILURE_MODE'
  }
});
```

### Query Component Name

```typescript
// ❌ WRONG (documentation example)
const component = await prisma.component.findUnique({
  where: { id },
  select: { name: true }
});

// ✅ CORRECT (actual schema)
const component = await prisma.component.findUnique({
  where: { id },
  select: { componentName: true }
});
```

### Calculate Component Path

```typescript
// Component path must be calculated, not queried directly
async function getComponentPath(componentId: string): Promise<string> {
  const parts: string[] = [];
  let currentId: string | null = componentId;

  while (currentId) {
    const component = await prisma.component.findUnique({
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

### Query Failures Affecting Component

```typescript
// ❌ WRONG (documentation uses ComponentEffect)
const failures = await prisma.componentEffect.findMany({
  where: { componentId },
  include: { failure: true }
});

// ✅ CORRECT (use ComponentFailureLink)
const links = await prisma.componentFailureLink.findMany({
  where: {
    componentId,
    deletedAt: null
  },
  include: {
    causeEffect: {
      where: { type: 'FAILURE_MODE' }
    }
  }
});

const failures = links.map(link => link.causeEffect);
```

---

## 📝 Writing Queries: NEW Schema (After Migration)

### Query State-Specific RPN

```typescript
// Once StateRiskOverride table exists
const stateOverrides = await prisma.stateRiskOverride.findMany({
  where: {
    failureId: 'uuid',
    deletedAt: null
  },
  include: { state: true }
});

// Calculate RPN for each state
stateOverrides.forEach(override => {
  const stateRPN = override.severity * override.occurrence * override.detection;
  console.log(`${override.state.name}: RPN ${stateRPN}`);
});
```

### Query User Story Steps

```typescript
// Once OperationalStep table exists
const story = await prisma.userStory.findUnique({
  where: { id: 'uuid' },
  include: {
    operationalSteps: {
      where: { deletedAt: null },
      orderBy: { sequenceNumber: 'asc' },
      include: {
        state: true,
        offRamps: {
          where: { deletedAt: null },
          include: {
            failure: true,
            mitigationLayers: { where: { deletedAt: null } }
          }
        }
      }
    }
  }
});
```

---

## 🎯 Migration Strategy

### Phase 1: Add Missing Tables (This PR)
```bash
cd /home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend
cp /home/nicktrevean/dev/active/MISSING_SCHEMA_TABLES.prisma prisma/schema.prisma
# Manually add relation fields to existing models (see file comments)
npx prisma migrate dev --name add-phase-2-4-tables
npx prisma generate
```

### Phase 2: Update Documentation (In Progress)
- Rewrite all Prisma query examples
- Update field name references
- Add schema version notes

### Phase 3: Implement Features
- Use NEW schema for Phases 2-4 features
- Keep OLD schema for backward compatibility
- Eventually deprecate old tables

---

## 🚀 Quick Start Checklist

Before implementing ANY feature, verify:

- [ ] Read this SCHEMA_MAPPING.md document
- [ ] Check if feature requires NEW tables (SystemState, StateRiskOverride, etc.)
- [ ] If yes, run migration first
- [ ] Use correct field names (`componentName` not `name`)
- [ ] Filter CauseEffect by type ('FAILURE_MODE' vs 'ROOT_CAUSE')
- [ ] Calculate component paths, don't query them
- [ ] Use ComponentFailureLink (current) or ComponentEffect (new)

---

## 📚 See Also

- `/home/nicktrevean/dev/active/MISSING_SCHEMA_TABLES.prisma` - Full schema definitions for new tables
- `/home/nicktrevean/dev/active/SHARED_TECHNICAL_DECISIONS.md` - RPN calculations and other shared logic
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/prisma/schema.prisma` - Current schema

---

**CRITICAL REMINDER**: Always use `CauseEffect` with type filter, never query a table called `Failure` (it doesn't exist).
