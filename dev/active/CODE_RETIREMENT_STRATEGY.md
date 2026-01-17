# FMEASTUDIO Code Retirement & Migration Strategy

**Purpose**: Systematic approach to deprecating, migrating, and removing old code during Phases 2-7 implementation
**Last Updated**: 2025-11-06 20:00
**Status**: Planning Document

---

## 🎯 Executive Summary

This strategy ensures clean, organized codebase as new features replace/enhance existing functionality. Rather than leaving old code to accumulate technical debt, we:

1. **Identify** what's being replaced vs enhanced vs deprecated
2. **Tag** old code with deprecation warnings
3. **Migrate** data and functionality incrementally
4. **Validate** no orphaned code remains
5. **Remove** deprecated code after migration complete

**Key Principles**:
- ✅ **No Big Bang**: Incremental removal, not one massive cleanup
- ✅ **Feature Parity First**: Don't remove until new feature is live
- ✅ **Data Safety**: Migrate data before removing old tables
- ✅ **User Communication**: Deprecation warnings in UI
- ✅ **Git History**: Archive, don't destroy (use git tags)

---

## 📊 Old vs New Code Mapping

### Category Definitions

| Category | Description | Action | Timeline |
|----------|-------------|--------|----------|
| **REPLACE** | Old code completely superseded by new feature | Remove after migration | 1-2 weeks post-launch |
| **ENHANCE** | Existing code gets new capabilities | Keep + extend | N/A |
| **DEPRECATE** | Functionality being sunset (not replaced) | Mark deprecated → Remove | 4-8 weeks post-launch |
| **KEEP** | Still needed, no changes | No action | N/A |
| **MERGE** | Multiple old features consolidated into one new | Remove after consolidation | 2-4 weeks post-launch |

---

## 🗺️ Comprehensive Code Audit

### Frontend Pages Analysis

| Existing Page | Status | New Feature | Action Required | Timeline |
|--------------|--------|-------------|-----------------|----------|
| **CauseEffectPage.tsx** | ENHANCE | State-Based Risk Assessment | Add Matrix view, keep List view | Wave 2 |
| **UserStoriesPage.tsx** | REPLACE | Operational User Stories | Remove old, implement new | Wave 3 |
| **RiskAssessmentPage.tsx** | MERGE | Risk Assessment Dashboard | Consolidate into new Dashboard | Wave 4 |
| **ExecutiveDashboard.tsx** | MERGE | Risk Assessment Dashboard | Consolidate into new Dashboard | Wave 4 |
| **CompletenessDashboard.tsx** | DEPRECATE | N/A (feature sunset) | Mark deprecated, remove in cleanup | Week 7 |
| **VisualizationsPage.tsx** | ENHANCE | Visualizations Phase 1 & 2 | Add 4+3 new visualizations | Wave 4-5 |
| **ImportWizard.tsx** | KEEP | N/A | No changes | N/A |
| **AuditTrail.tsx** | KEEP | N/A | No changes | N/A |
| **Notifications.tsx** | KEEP | N/A | No changes | N/A |
| **BackupRestore.tsx** | KEEP | N/A | No changes | N/A |

---

### Backend Routes Analysis

| Existing Route | Status | New Feature | Action Required | Timeline |
|---------------|--------|-------------|-----------------|----------|
| **userStory.routes.ts** | REPLACE | Operational User Stories | Remove old CRUD, implement new | Wave 3 |
| **riskAnalytics.routes.ts** | MERGE | Risk Assessment Dashboard | Consolidate into analytics.routes.ts | Wave 4 |
| **executiveDashboard.routes.ts** | MERGE | Risk Assessment Dashboard | Consolidate into analytics.routes.ts | Wave 4 |
| **sankeyDiagram.routes.ts** | MERGE | Visualizations Phase 1 | Move to visualizations.routes.ts | Wave 4 |
| **flowDiagram.routes.ts** | MERGE | Visualizations Phase 1 | Move to visualizations.routes.ts | Wave 4 |
| **fishbone.routes.ts** | MERGE | Visualizations Phase 2 | Move to visualizations.routes.ts | Wave 5 |
| **paretoAnalysis.routes.ts** | MERGE | Risk Assessment Dashboard | Move to analytics.routes.ts | Wave 4 |
| **riskMatrix.routes.ts** | ENHANCE | State-Based Risk Assessment | Add state override logic | Wave 2 |
| **globalSearch.routes.ts** | ENHANCE | Cross-Linking Navigation | Extend search capabilities | Wave 5 |
| **components.routes.ts** | ENHANCE | Component Hierarchy Enhancements | Add /related endpoint | Wave 2 |
| **mitigation.routes.ts** | REPLACE | Operational User Stories | Remove, replace with MitigationLayer | Wave 3 |
| **links.routes.ts** | KEEP | N/A | No changes | N/A |
| **backup.routes.ts** | KEEP | N/A | No changes | N/A |
| **audit.routes.ts** | KEEP | N/A | No changes | N/A |
| **notification.routes.ts** | KEEP | N/A | No changes | N/A |
| **reportTemplate.routes.ts** | KEEP | N/A | No changes | N/A |
| **enhancedReportTemplate.routes.ts** | KEEP | N/A | No changes | N/A |
| **savedView.routes.ts** | KEEP | N/A | No changes | N/A |
| **excelExport.routes.ts** | ENHANCE | Risk Assessment Dashboard | Add new export formats | Wave 4 |

---

### Database Tables Analysis

| Existing Table | Status | New Table | Action Required | Timeline |
|---------------|--------|-----------|-----------------|----------|
| **CauseEffect** | ENHANCE | N/A (add state overrides) | Add stateRiskOverrides relation | Wave 2 |
| **Component** | ENHANCE | N/A (add component effects) | Add componentEffects relation | Wave 2 |
| **UserStory** | KEEP | OperationalStep (new) | Keep for backward compat | Wave 3 |
| **MitigationAction** | DEPRECATE | MitigationLayer (new) | Migrate data, then deprecate | Wave 3 |
| **ComponentFailureLink** | DEPRECATE | ComponentEffect (new) | Migrate data, then deprecate | Wave 2 |
| **FailureCascadeLink** | KEEP | N/A | Still used for root cause links | N/A |
| **ComponentStoryLink** | KEEP | N/A | Still needed | N/A |
| **AcceptanceCriteria** | DEPRECATE | OperationalStep (new) | Different purpose, sunset old | Wave 3 |

---

## 📋 Wave-by-Wave Retirement Plan

### Wave 1: System States (Week 1)
**New Code Added**:
- SystemState table
- SystemStatesPage.tsx
- system-states.routes.ts

**Old Code Affected**: None

**Cleanup Tasks**:
- None (greenfield feature)

**Quality Check**:
- ✅ No orphaned imports
- ✅ No dead code introduced

---

### Wave 2: State-Based Risk + Component Enhancements (Week 2-3)

**New Code Added**:
- StateRiskOverride table
- ComponentEffect table
- Enhanced CauseEffectPage with Matrix view
- Component Related API endpoint

**Old Code Affected**:
- ❌ **ComponentFailureLink** table (replaced by ComponentEffect)
- ⚠️ **CauseEffectPage.tsx** (enhanced, not replaced)
- ⚠️ **components.routes.ts** (enhanced, not replaced)

**Migration Required**:
```sql
-- Migrate ComponentFailureLink → ComponentEffect
INSERT INTO "ComponentEffect" (id, failureId, componentId, severityOverride, createdAt)
SELECT
  gen_random_uuid(),
  cfl."causeEffectId" as failureId,
  cfl."componentId",
  NULL as severityOverride,
  cfl."createdAt"
FROM "ComponentFailureLink" cfl
WHERE cfl."linkType" = 'AFFECTS'
  AND cfl."deletedAt" IS NULL;
```

**Cleanup Tasks**:
1. **Day 1 (Post-Launch)**:
   - Add deprecation warning to ComponentFailureLink usage
   - Add migration script to repo
   - Update API docs showing old vs new

2. **Week 1 Post-Launch**:
   - Run migration script in production
   - Verify data integrity
   - Monitor for issues

3. **Week 2 Post-Launch**:
   - Remove ComponentFailureLink table
   - Remove old query logic
   - Update tests

**Deprecation Code Example**:
```typescript
// packages/backend/src/services/ComponentsService.ts
/**
 * @deprecated Use ComponentEffect table instead
 * This method will be removed in v2.0
 * Migration guide: /docs/migration/componenteffect-migration.md
 */
async findComponentFailureLinks(componentId: string) {
  console.warn('DEPRECATED: findComponentFailureLinks is deprecated. Use findComponentEffects instead.');
  // ... old implementation
}
```

**Quality Check**:
- ✅ Migration script tested on staging
- ✅ Data integrity verified (count before = count after)
- ✅ Old table marked with `_deprecated` suffix
- ✅ No references to old table in new code
- ✅ Rollback script available

---

### Wave 3: Operational User Stories (Week 3-4)

**New Code Added**:
- OperationalStep, OffRamp, MitigationLayer tables
- New UserStoriesPage.tsx (complete rewrite)
- New userStories.routes.ts (different from old)

**Old Code Affected**:
- ❌ **Old UserStoriesPage.tsx** (replaced entirely)
- ❌ **Old userStory.routes.ts** (replaced entirely)
- ❌ **MitigationAction** table (replaced by MitigationLayer)
- ❌ **AcceptanceCriteria** table (different paradigm)

**Migration Required**:
```sql
-- Migrate MitigationAction → MitigationLayer
-- Note: Data structure is different, manual review needed
INSERT INTO "MitigationLayer" (id, offRampId, description, type, effectiveness, implemented, createdAt)
SELECT
  gen_random_uuid(),
  -- offRampId needs to be determined per use case
  NULL as offRampId,  -- MANUAL MAPPING REQUIRED
  ma.description,
  CASE
    WHEN ma.type = 'PREVENTIVE' THEN 'PREVENTIVE'::MitigationType
    WHEN ma.type = 'DETECTIVE' THEN 'DETECTIVE'::MitigationType
    ELSE 'CORRECTIVE'::MitigationType
  END as type,
  ma.effectiveness,
  ma.implemented,
  ma."createdAt"
FROM "MitigationAction" ma
WHERE ma."deletedAt" IS NULL;
```

**Cleanup Tasks**:
1. **Pre-Launch**:
   - Create side-by-side comparison doc (old vs new features)
   - Create data migration guide for users
   - Tag old code with `@deprecated`

2. **Launch Day**:
   - Deploy new UserStoriesPage with feature flag
   - Show modal: "New User Stories experience available! [Try it] [Keep old version]"
   - Log usage of old vs new version

3. **Week 1 Post-Launch**:
   - If new version adoption > 80%, remove feature flag
   - Redirect old route to new page with notice
   - Archive old UserStoriesPage → `packages/frontend/src/pages/_deprecated/UserStoriesPage.old.tsx`

4. **Week 2 Post-Launch**:
   - Remove old UserStoriesPage entirely
   - Remove old userStory.routes.ts
   - Remove MitigationAction table
   - Remove AcceptanceCriteria table (if not used elsewhere)

**Deprecation UI Notice**:
```tsx
// Old UserStoriesPage.tsx
useEffect(() => {
  toast.warning(
    'This version of User Stories is deprecated. Please switch to the new Operational User Stories. ' +
    'This page will be removed on [DATE].',
    { duration: 10000 }
  );
}, []);
```

**Quality Check**:
- ✅ Feature parity verified (old features exist in new version)
- ✅ User migration guide published
- ✅ Data migration script tested
- ✅ Old routes return 410 Gone after removal
- ✅ Rollback plan documented

---

### Wave 4: Dashboard + Visualizations P1 (Week 4-5)

**New Code Added**:
- RiskDashboardPage.tsx (consolidated dashboard)
- analytics.routes.ts (consolidated analytics)
- visualizations.routes.ts (4 new visualizations)
- Enhanced VisualizationsPage.tsx

**Old Code Affected**:
- ❌ **RiskAssessmentPage.tsx** (merged into RiskDashboardPage)
- ❌ **ExecutiveDashboard.tsx** (merged into RiskDashboardPage)
- ❌ **CompletenessDashboard.tsx** (sunset, not replaced)
- ❌ **riskAnalytics.routes.ts** (merged into analytics.routes.ts)
- ❌ **executiveDashboard.routes.ts** (merged into analytics.routes.ts)
- ❌ **sankeyDiagram.routes.ts** (merged into visualizations.routes.ts)
- ❌ **flowDiagram.routes.ts** (merged into visualizations.routes.ts)
- ❌ **paretoAnalysis.routes.ts** (merged into analytics.routes.ts)

**Migration Required**: None (UI only, no data migration)

**Cleanup Tasks**:
1. **Pre-Launch**:
   - Create feature comparison matrix (old dashboards vs new)
   - Document what's moving where

2. **Launch Day**:
   - Deploy new RiskDashboardPage
   - Add redirects:
     - `/risk-assessment` → `/dashboard` (with notice)
     - `/executive-dashboard` → `/dashboard` (with notice)
   - Show banner: "Dashboards have been consolidated into one unified Risk Dashboard"

3. **Week 1 Post-Launch**:
   - Remove old dashboard pages
   - Remove old analytics routes
   - Consolidate tests into new dashboard tests

4. **Week 2 Post-Launch**:
   - Remove CompletenessDashboard (no replacement)
   - Clean up CSS files for old dashboards
   - Remove old chart components (if not reused)

**Route Redirects**:
```typescript
// packages/frontend/src/App.tsx
<Route
  path="/risk-assessment"
  element={<Navigate to="/dashboard" replace />}
/>
<Route
  path="/executive-dashboard"
  element={<Navigate to="/dashboard" replace />}
/>
// Add 410 Gone responses in backend for old API routes
```

**Quality Check**:
- ✅ All old dashboard features exist in new dashboard
- ✅ Old routes redirect to new dashboard
- ✅ No broken links in documentation
- ✅ Old CSS classes removed from stylesheets
- ✅ Bundle size reduced (old code removed)

---

### Wave 5: Cross-Linking + Viz P2 (Week 6)

**New Code Added**:
- Global search enhancements
- Breadcrumbs component
- 3 advanced visualizations (optional)

**Old Code Affected**:
- ⚠️ **globalSearch.routes.ts** (enhanced, not replaced)
- ❌ **fishbone.routes.ts** (merged into visualizations.routes.ts)

**Migration Required**: None

**Cleanup Tasks**:
1. **Post-Launch**:
   - Merge fishbone route into visualizations.routes.ts
   - Remove old fishbone.routes.ts
   - Update navigation to use new routes

2. **Week 1 Post-Launch**:
   - Verify no dead routes
   - Remove unused imports

**Quality Check**:
- ✅ All visualizations accessible from VisualizationsPage
- ✅ No orphaned routes
- ✅ Navigation updated

---

## 🔧 Automated Cleanup Tools

### 1. Deprecation Detector Script

**File**: `.ccswarm/scripts/detect-deprecated-code.sh`

```bash
#!/bin/bash
# Detects usage of deprecated code patterns

echo "🔍 Scanning for deprecated code usage..."

# Check for deprecated table usage
echo "\n📊 Deprecated Table Usage:"
grep -r "ComponentFailureLink" packages/backend/src --exclude-dir=_deprecated
grep -r "MitigationAction" packages/backend/src --exclude-dir=_deprecated
grep -r "AcceptanceCriteria" packages/backend/src --exclude-dir=_deprecated

# Check for deprecated imports
echo "\n📦 Deprecated Import Usage:"
grep -r "from.*_deprecated" packages/frontend/src
grep -r "import.*old" packages/frontend/src

# Check for deprecated routes
echo "\n🛣️ Deprecated Route References:"
grep -r "/risk-assessment" packages/frontend/src --exclude=App.tsx
grep -r "/executive-dashboard" packages/frontend/src --exclude=App.tsx

# Check for TODO deprecation comments
echo "\n📝 Deprecation TODOs:"
grep -r "TODO.*deprecat" packages/
grep -r "FIXME.*remove" packages/

echo "\n✅ Scan complete!"
```

**Usage in Quality Gate**:
```yaml
# .ccswarm/workflows/deprecation-check.yaml
name: Deprecation Code Check

on:
  - pull_request
  - pre_merge

checks:
  - name: "Detect Deprecated Code Usage"
    command: ".ccswarm/scripts/detect-deprecated-code.sh"
    fail_on_output: true
    message: "PR introduces usage of deprecated code. Please use new APIs."
```

---

### 2. Dead Code Elimination Script

**File**: `.ccswarm/scripts/remove-dead-code.sh`

```bash
#!/bin/bash
# Removes files that have been deprecated for > 2 weeks

echo "🗑️ Removing dead code..."

# Move to _deprecated archive first (safety net)
mkdir -p packages/frontend/src/pages/_deprecated
mkdir -p packages/backend/src/routes/_deprecated

# Find files marked for removal
find packages/ -name "*.deprecated.tsx" -o -name "*.deprecated.ts" | while read file; do
  echo "Archiving: $file"
  # Move to deprecated folder with timestamp
  archive_name="${file}.$(date +%Y%m%d)"
  mv "$file" "$archive_name"
done

# After 4 weeks, permanently delete archived files
find packages/ -path "*/_deprecated/*" -mtime +28 -delete

echo "✅ Dead code removal complete!"
```

---

### 3. Dependency Pruner Script

**File**: `.ccswarm/scripts/prune-unused-dependencies.sh`

```bash
#!/bin/bash
# Removes unused npm dependencies

echo "📦 Checking for unused dependencies..."

cd packages/frontend
npx depcheck --json > /tmp/depcheck-frontend.json

cd ../backend
npx depcheck --json > /tmp/depcheck-backend.json

cd ../shared
npx depcheck --json > /tmp/depcheck-shared.json

# Parse results and suggest removals
echo "Unused dependencies found:"
cat /tmp/depcheck-*.json | jq '.dependencies'

echo "\n💡 Run 'pnpm remove [package]' to clean up"
```

---

## 📅 Retirement Schedule

### Week 1 (Foundation)
- **Added**: System States
- **Removed**: None
- **Cleanup**: None

---

### Week 2-3 (Core FMEA)
- **Added**: StateRiskOverride, ComponentEffect, Matrix view
- **Deprecated**: ComponentFailureLink table
- **Cleanup Tasks**:
  - [ ] Tag ComponentFailureLink as deprecated
  - [ ] Create migration script
  - [ ] Run migration on staging
  - [ ] Verify data integrity

---

### Week 3-4 (User Stories)
- **Added**: Operational User Stories (new paradigm)
- **Replaced**: Old UserStoriesPage, userStory.routes.ts
- **Deprecated**: MitigationAction, AcceptanceCriteria
- **Cleanup Tasks**:
  - [ ] Deploy new UserStoriesPage with feature flag
  - [ ] Track adoption metrics
  - [ ] Migrate MitigationAction data
  - [ ] Archive old UserStoriesPage
  - [ ] Remove old routes (week 4)

---

### Week 4-5 (Dashboard + Viz)
- **Added**: Unified Risk Dashboard, 4 new visualizations
- **Merged**: RiskAssessmentPage, ExecutiveDashboard → RiskDashboardPage
- **Deprecated**: CompletenessDashboard (sunset)
- **Removed**: Old dashboard routes, analytics routes
- **Cleanup Tasks**:
  - [ ] Add route redirects
  - [ ] Remove old dashboard pages (week 5)
  - [ ] Remove old analytics routes (week 5)
  - [ ] Remove CompletenessDashboard (week 5)
  - [ ] Consolidate tests

---

### Week 6 (Navigation + Polish)
- **Added**: Enhanced search, breadcrumbs, advanced viz
- **Merged**: fishbone → visualizations.routes.ts
- **Cleanup Tasks**:
  - [ ] Remove fishbone.routes.ts
  - [ ] Verify no orphaned routes
  - [ ] Run dependency pruner

---

### Week 7 (Post-Launch Cleanup)
**DEDICATED CLEANUP SPRINT**

- **Focus**: Remove all deprecated code
- **Tasks**:
  - [ ] Run deprecation detector (should show zero results)
  - [ ] Remove all `_deprecated` folders
  - [ ] Remove all `.deprecated.*` files
  - [ ] Prune unused npm dependencies
  - [ ] Update all documentation
  - [ ] Git tag: `v2.0-migration-complete`

---

## 🚨 Safety Mechanisms

### 1. Deprecation Warning System

**UI Warnings** (Frontend):
```typescript
// packages/frontend/src/utils/deprecationWarnings.ts
export function showDeprecationWarning(
  feature: string,
  removalDate: string,
  migrationGuide: string
) {
  toast.warning(
    `${feature} is deprecated and will be removed on ${removalDate}. ` +
    `Migration guide: ${migrationGuide}`,
    {
      duration: 10000,
      action: {
        label: 'Learn More',
        onClick: () => window.open(migrationGuide, '_blank')
      }
    }
  );
}

// Usage in old components
useEffect(() => {
  showDeprecationWarning(
    'Old User Stories',
    '2025-12-01',
    '/docs/migration/operational-user-stories.md'
  );
}, []);
```

**API Warnings** (Backend):
```typescript
// packages/backend/src/middleware/deprecation.middleware.ts
export function deprecationWarning(removalVersion: string, message: string) {
  return (req, res, next) => {
    res.set('X-Deprecated', 'true');
    res.set('X-Removal-Version', removalVersion);
    res.set('X-Deprecation-Message', message);

    console.warn(`DEPRECATED API accessed: ${req.path} - ${message}`);
    next();
  };
}

// Usage in routes
router.get('/old-endpoint',
  deprecationWarning('2.0', 'Use /api/new-endpoint instead'),
  handler
);
```

---

### 2. Feature Flag System

**Configuration**:
```typescript
// packages/shared/src/constants/featureFlags.ts
export const FEATURE_FLAGS = {
  NEW_USER_STORIES: {
    enabled: process.env.ENABLE_NEW_USER_STORIES === 'true',
    rolloutPercentage: 100, // % of users who see new version
    removalDate: '2025-12-01'
  },
  OLD_USER_STORIES: {
    enabled: true, // Keep old version available during transition
    deprecationDate: '2025-11-15',
    removalDate: '2025-12-01'
  }
};
```

**Frontend Usage**:
```tsx
// Gradual rollout of new feature
{FEATURE_FLAGS.NEW_USER_STORIES.enabled ? (
  <NewUserStoriesPage />
) : (
  <OldUserStoriesPage />
)}
```

---

### 3. Data Migration Validation

**Script**: `.ccswarm/scripts/validate-migration.sql`

```sql
-- Validate ComponentFailureLink → ComponentEffect migration
-- Run after migration to verify data integrity

-- Check record counts match
DO $$
DECLARE
  old_count INTEGER;
  new_count INTEGER;
BEGIN
  SELECT COUNT(*) INTO old_count
  FROM "ComponentFailureLink"
  WHERE "deletedAt" IS NULL AND "linkType" = 'AFFECTS';

  SELECT COUNT(*) INTO new_count
  FROM "ComponentEffect"
  WHERE "deletedAt" IS NULL;

  IF old_count != new_count THEN
    RAISE EXCEPTION 'Migration count mismatch: Old=%, New=%', old_count, new_count;
  END IF;

  RAISE NOTICE 'Migration validated: % records migrated successfully', new_count;
END $$;

-- Verify no orphaned records
SELECT 'Orphaned Components' as check_type, COUNT(*)
FROM "ComponentEffect" ce
LEFT JOIN "Component" c ON ce."componentId" = c.id
WHERE c.id IS NULL;

SELECT 'Orphaned Failures' as check_type, COUNT(*)
FROM "ComponentEffect" ce
LEFT JOIN "CauseEffect" f ON ce."failureId" = f.id
WHERE f.id IS NULL;
```

---

### 4. Rollback Procedures

**Migration Rollback Template**:
```sql
-- Rollback script for ComponentEffect migration
-- Run if issues discovered post-migration

BEGIN;

-- Restore ComponentFailureLink from ComponentEffect
INSERT INTO "ComponentFailureLink" (id, componentId, causeEffectId, linkType, createdAt, deletedAt)
SELECT
  gen_random_uuid(),
  ce."componentId",
  ce."failureId" as causeEffectId,
  'AFFECTS' as linkType,
  ce."createdAt",
  ce."deletedAt"
FROM "ComponentEffect" ce
WHERE NOT EXISTS (
  SELECT 1 FROM "ComponentFailureLink" cfl
  WHERE cfl."componentId" = ce."componentId"
    AND cfl."causeEffectId" = ce."failureId"
    AND cfl."deletedAt" IS NULL
);

-- Verify rollback
SELECT 'Rollback verification: ' || COUNT(*) || ' records restored'
FROM "ComponentFailureLink";

-- Only commit if verification passes
COMMIT;
-- If issues: ROLLBACK;
```

---

## 📊 Cleanup Metrics & Reporting

### Weekly Deprecation Report

**Generated by**: `.ccswarm/scripts/deprecation-report.sh`

```bash
#!/bin/bash
# Generates weekly report on deprecation progress

echo "# Deprecation Progress Report - $(date +%Y-%m-%d)"
echo "## Summary"

# Count deprecated files
deprecated_files=$(find packages/ -path "*/_deprecated/*" -type f | wc -l)
echo "- Deprecated files archived: $deprecated_files"

# Count deprecated code markers
deprecated_markers=$(grep -r "@deprecated" packages/ | wc -l)
echo "- Deprecated code markers: $deprecated_markers"

# Check API deprecation headers
deprecated_api_calls=$(grep -r "X-Deprecated" logs/ | wc -l)
echo "- Deprecated API calls (last 7 days): $deprecated_api_calls"

# Old route access
old_route_access=$(grep -E "(risk-assessment|executive-dashboard)" logs/access.log | wc -l)
echo "- Old route access (last 7 days): $old_route_access"

# Feature flag usage
echo "\n## Feature Flag Status"
# Query application metrics for feature flag usage
# (implementation depends on metrics system)

echo "\n## Ready for Removal"
# List files deprecated > 2 weeks ago
find packages/ -path "*/_deprecated/*" -mtime +14 -type f

echo "\n## Action Items"
# Generate checklist of cleanup tasks
```

**Weekly Review**: Every Friday, review report with team, decide what to remove next week

---

## 🎯 Cleanup Quality Gates

### Pre-Removal Checklist

Before removing any deprecated code, verify:

- [ ] **Feature parity**: New feature has 100% of old feature's capabilities
- [ ] **Data migration**: All data migrated and validated
- [ ] **Deprecation period**: At least 2 weeks since deprecation notice
- [ ] **Usage metrics**: < 5% of users accessing old version
- [ ] **Documentation**: Migration guide published and reviewed
- [ ] **Tests updated**: Old tests removed, new tests cover same scenarios
- [ ] **Dependencies removed**: No other code depends on deprecated code
- [ ] **Rollback plan**: Documented procedure to restore if needed
- [ ] **Stakeholder approval**: Product owner approves removal
- [ ] **Git tag**: Create tag for last commit with old code (archive point)

### Post-Removal Validation

After removing deprecated code, verify:

- [ ] **Build succeeds**: No broken imports or missing dependencies
- [ ] **Tests pass**: 100% of test suite passes
- [ ] **No dead links**: Documentation links updated
- [ ] **Bundle size reduced**: Frontend bundle smaller than before
- [ ] **Performance maintained**: No degradation in app performance
- [ ] **Monitoring clean**: No errors in logs related to removed code
- [ ] **User reports**: No user complaints about missing features

---

## 🔗 Integration with ccswarm Execution Plan

### Updated Wave Definitions

Each wave now includes **Cleanup Agent** tasks:

**Wave 1**: No cleanup needed (greenfield)

**Wave 2**:
- **Agent-10-Cleanup** assigned to:
  - Tag ComponentFailureLink as deprecated
  - Create migration scripts
  - Run migration on staging
  - Validate migration

**Wave 3**:
- **Agent-10-Cleanup** assigned to:
  - Archive old UserStoriesPage
  - Remove old userStory.routes.ts
  - Migrate MitigationAction data
  - Update documentation

**Wave 4**:
- **Agent-10-Cleanup** assigned to:
  - Remove old dashboard pages
  - Consolidate analytics routes
  - Remove CompletenessDashboard
  - Update navigation

**Wave 5**:
- **Agent-10-Cleanup** assigned to:
  - Remove fishbone.routes.ts
  - Prune unused dependencies
  - Verify no orphaned routes

**Wave 6** (Post-Launch):
- **Agent-10-Cleanup** assigned to:
  - Final cleanup sprint
  - Remove all `_deprecated` folders
  - Generate final report

---

## 📚 Migration Guides for Users

### Example: User Stories Migration Guide

**File**: `/docs/migration/operational-user-stories.md`

```markdown
# Migrating to Operational User Stories

## What's Changing?

The User Stories feature has been completely redesigned to support operational workflows with state-based analysis.

### Old Version (Deprecated)
- Simple user story cards
- Acceptance criteria checklist
- Basic mitigation association

### New Version (Operational User Stories)
- Step-by-step operational workflows
- State transitions at each step
- Off-ramp failure points
- Multi-layer mitigation strategies
- Flow visualization

## Migration Steps

### 1. Export Your Existing User Stories
Before [REMOVAL_DATE], export your data:
- Go to User Stories page
- Click "Export to JSON"
- Save backup file

### 2. Review New Feature
- Watch tutorial video: [link]
- Read user guide: [link]
- Try sample workflow

### 3. Recreate Stories in New Format
Your old stories won't auto-migrate due to paradigm shift. Manually recreate:

**Old Story Example**:
```
Title: Welding Operation
Role: Robot Operator
Goal: Complete weld on part
Benefit: Part ready for assembly
Acceptance Criteria:
- Weld seam is continuous
- No spatter on part
```

**New Story Equivalent**:
```
Title: Welding Operation Workflow
Steps:
1. IDLE → DEPLOYMENT: Move to weld position
   - Off-Ramp: Position sensor fails (RPN: 150)
   - Mitigation: Redundant sensor (Effectiveness: 8)
2. DEPLOYMENT → WELDING: Start welding
   - Off-Ramp: Arc instability (RPN: 200)
   - Mitigation: Real-time arc monitoring (Effectiveness: 9)
3. WELDING → RETRACTION: Complete weld
4. RETRACTION → IDLE: Return to home
```

### 4. Test New Workflows
- Verify all steps captured
- Check off-ramps identified
- Confirm mitigations assigned

## Support
- Questions: [support email]
- Issues: [GitHub issues link]
- Office hours: Fridays 2-4pm

## Timeline
- ✅ Nov 15: New version available (feature flag)
- ⚠️ Nov 30: Old version shows deprecation warning
- ❌ Dec 15: Old version removed
```

---

## 🏁 Success Criteria

### Code Retirement Goals

By end of Week 7:

- ✅ **Zero deprecated code in main branch**
- ✅ **Zero `@deprecated` markers**
- ✅ **Zero files in `_deprecated` folders**
- ✅ **All old routes return 410 Gone**
- ✅ **Bundle size reduced by estimated 15-20%**
- ✅ **Test suite runs 10-15% faster (less code to test)**
- ✅ **Documentation 100% accurate (no references to old features)**
- ✅ **User migration guides published for all replaced features**

### Organizational Benefits

- 📉 **Reduced cognitive load**: Developers don't see old code
- 📈 **Improved maintainability**: Single source of truth
- 🔒 **Reduced attack surface**: Less code = fewer vulnerabilities
- ⚡ **Better performance**: Smaller bundles, faster builds
- 📚 **Cleaner documentation**: No confusion about which version to use

---

**Document Version**: 1.0
**Last Updated**: 2025-11-06 20:00
**Status**: Ready for Integration with Execution Plan
