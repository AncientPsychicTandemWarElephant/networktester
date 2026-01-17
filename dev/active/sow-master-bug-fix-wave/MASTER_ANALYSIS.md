# Master Analysis: Broken Functionality Across FMEA Studio

**Date:** 2025-11-23
**Issue:** User reports multiple pages broken despite SoWs marked "100% complete"
**Severity:** HIGH - Core CRUD functionality non-functional

## Executive Summary

After systematic audit of all pages with "Related Entities Panel" and pages reported as broken, discovered **5 major categories of incomplete work**:

1. **Related Entities Backend Endpoints** - All stub implementations (returning empty arrays)
2. **Requirements CRUD** - Frontend complete, backend partially complete
3. **Design Change Proposals CRUD** - Frontend complete, backend partially complete
4. **Scenarios Management** - Frontend skeleton only, backend exists but not integrated
5. **Cross-Entity Navigation** - Missing bidirectional links throughout system

## Detailed Findings

### 1. Related Entities Panel - CRITICAL BUG

**Files Affected:**
- `/packages/frontend/src/components/RelatedEntitiesPanel.tsx` (used on 10+ pages)
- `/packages/backend/src/routes/causeEffect.routes.ts` (lines 136-230)
- All entity detail pages (Components, Failures, Requirements, DCPs, etc.)

**Problem:**
- RelatedEntitiesPanel is used across **10+ pages** to show relationships
- Backend endpoints exist at `/api/cause-effects/:id/components`, `/api/cause-effects/:id/requirements`, etc.
- **ALL endpoints return stub data: `{ data: [], total: 0 }`** (lines 140-230 in causeEffect.routes.ts)
- No actual Prisma queries implemented

**Impact:**
- Users cannot see related components when viewing a failure mode
- Users cannot see related failures when viewing a component
- Users cannot see related requirements, test plans, mitigations, scenarios, DCPs
- **Broken on:** Components page, Cause & Effect page, Requirements page, DCP page, Scenarios page, Mitigations page, Test Plans page

**Root Cause:**
- SoW for "Related Entities Implementation" was created (sow-related-entities-implementation)
- Stub endpoints were added to satisfy "no 404 errors" success criterion
- Full implementation was never completed
- Phase marked "100% complete" based on no errors, not actual functionality

**Evidence:**
```typescript
// packages/backend/src/routes/causeEffect.routes.ts:140-150
router.get('/:id/components', async (req: Request, res: Response, next: NextFunction) => {
  try {
    // Stub implementation - returns empty array for now
    res.status(200).json({
      data: [],
      total: 0,
    })
  } catch (error) {
    next(error)
  }
})
```

---

### 2. Requirements Page - CRUD Partially Broken

**Files Affected:**
- `/packages/frontend/src/pages/RequirementsPage.tsx`
- `/packages/frontend/src/components/requirements/RequirementsManager.tsx`
- `/packages/frontend/src/components/requirements/CreateRequirementDialog.tsx`
- `/packages/backend/src/routes/requirements.routes.ts`
- `/packages/frontend/src/hooks/useRequirements.ts`

**Problem:**
- Frontend has full UI (RequirementsManager, CreateRequirementDialog)
- Hooks exist and make API calls (`useRequirements`, `useCreateRequirement`)
- Backend route file exists (`requirements.routes.ts`)
- **Error when creating requirement** - User reported error (need to check backend implementation)

**What Works:**
- Page loads
- Can select requirement (shows Related Entities Panel on right)
- Related Entities Panel shows accordions for Components, Failure Modes, Test Plans

**What's Broken:**
- Creating new requirement throws error
- Related entities return empty arrays (see Finding #1)
- May have backend validation/schema issues

**Root Cause:**
- Gap 5 (Requirements Traceability) was implemented in multiple SoWs
- Frontend was completed first
- Backend may have incomplete validation or missing fields
- Related entities were stubbed

---

### 3. Design Change Proposals Page - CRUD Partially Broken

**Files Affected:**
- `/packages/frontend/src/pages/DesignChangeProposalsPage.tsx`
- `/packages/frontend/src/components/dcp/DCPManager.tsx`
- `/packages/frontend/src/components/dcp/CreateDCPDialog.tsx`
- `/packages/backend/src/routes/designChangeProposals.routes.ts`
- `/packages/frontend/src/hooks/useDCPs.ts`

**Problem:**
- Frontend has full UI (DCPManager, CreateDCPDialog)
- Hooks exist and make API calls (`useDCPs`, `useCreateDCP`)
- Backend route file exists (`designChangeProposals.routes.ts`)
- **Error when creating DCP** - User reported error

**What Works:**
- Page loads
- Shows DCP grid with filters (status, priority, type)
- Can select DCP (shows Related Entities Panel on right)

**What's Broken:**
- Creating new DCP throws error
- Related entities return empty arrays (see Finding #1)
- May have backend validation/schema issues

**Root Cause:**
- Gap 6 (Design Change Feedback Loop) was implemented in multiple SoWs
- Frontend was completed first
- Backend may have incomplete validation or missing fields
- Related entities were stubbed

---

### 4. Scenarios Page - COMPLETELY NON-FUNCTIONAL

**Files Affected:**
- `/packages/frontend/src/pages/ScenariosPage.tsx`
- `/packages/backend/src/routes/scenarios.ts`
- `/packages/frontend/src/hooks/useScenarios.ts`
- `/packages/frontend/src/api/scenarios.ts`

**Problem:**
- Frontend page has **mock empty data** hardcoded
- No Create button
- No ScenarioManager component
- Backend route exists (`scenarios.ts`)
- Hooks exist but not used by page

**Evidence:**
```typescript
// ScenariosPage.tsx lines 44-45
const scenarios: Scenario[] = [];  // ← HARDCODED EMPTY ARRAY
const isLoading = false;           // ← FAKE LOADING STATE
```

**What Works:**
- Page loads
- Shows empty state message
- Has Related Entities Panel structure

**What's Broken:**
- No data loading from backend
- No create/edit/delete functionality
- useScenarios hook exists but not called
- Page is just a shell

**Root Cause:**
- Gap 4 (What-If Scenario Analysis) was partially implemented
- Backend was completed (scenarios.ts route exists)
- Frontend page was created as skeleton only
- Never connected to backend
- Marked "complete" based on "page exists" not "page works"

---

### 5. Cross-Entity Navigation - MISSING LINKS

**Files Affected:**
- All entity detail pages
- All relationship tables in database

**Problem:**
- Can navigate Component → Failure → Cause (via links)
- **Cannot** navigate backwards: Cause → Failure, Failure → Component
- **Cannot** navigate sideways: Requirement → Component, TestPlan → Failure
- Related Entities Panel is supposed to provide this but returns empty (see Finding #1)

**Example Missing Paths:**
- From Failure Mode detail → Cannot see which Components it affects
- From Requirement detail → Cannot see which Components it validates
- From Test Plan detail → Cannot see which Failures it tests
- From Mitigation detail → Cannot see which Failures it mitigates
- From DCP detail → Cannot see which Components/Failures it impacts

**Root Cause:**
- Phase 15 SoWs (sow-186 through sow-238) were created for bidirectional navigation
- Many marked as "complete"
- But backend implementation is stub data (see Finding #1)
- Navigation links exist in UI but return no data

---

## Why Was This Marked "100% Complete"?

After reviewing completed SoWs, identified **3 common failure patterns**:

### Pattern 1: "No Errors = Complete"
- Success criterion: "No 404 errors in console"
- Implementation: Add stub endpoint returning empty array
- Result: ✅ No errors, but ❌ No functionality

### Pattern 2: "Frontend Complete = Done"
- Frontend UI implemented with hooks
- Hooks make API calls to backend
- Backend endpoint exists but returns stub/mock data
- Marked complete because "UI works"

### Pattern 3: "Page Exists = Feature Complete"
- Page file created with basic structure
- Breadcrumb, header, empty state UI added
- No actual data loading or CRUD operations
- Marked complete because "page renders"

## Impact Assessment

**Pages Completely Broken:**
1. Scenarios Page (no data, no CRUD)

**Pages Partially Broken:**
2. Requirements Page (CRUD errors, no related entities)
3. Design Change Proposals Page (CRUD errors, no related entities)
4. Components Page (no related entities visible)
5. Cause & Effect Page (no related entities visible)
6. User Stories Page (no related entities visible)
7. Test Plans Page (no related entities visible)
8. Mitigations Page (no related entities visible)
9. Risk Assessment Page (missing backend endpoints)
10. Entity Graph Page (route doesn't exist)

**User Impact:**
- Cannot create Requirements → **Blocks FMEA workflow**
- Cannot create DCPs → **Blocks change management**
- Cannot use Scenarios → **Blocks what-if analysis**
- Cannot see relationships → **Blocks traceability**
- Cannot navigate backwards → **Poor UX**

## Gaps in SoW Process

### Gap 1: Unclear Success Criteria
**Problem:** SoWs have vague success criteria like "endpoint returns 200"

**Should Be:**
- "Endpoint returns real data from database"
- "CRUD operations persist to database and can be retrieved"
- "Related entities queries use Prisma joins and return linked data"

### Gap 2: No Integration Testing
**Problem:** Backend and frontend tested separately

**Should Be:**
- E2E tests that create entity, query related entities, verify data
- Browser tests that click "Create", fill form, verify saved in DB

### Gap 3: Stub Data Accepted as Complete
**Problem:** Stubs added to eliminate errors, marked complete

**Should Be:**
- Stubs are temporary (< 1 hour to real implementation)
- SoW not complete until real Prisma queries implemented
- Code review checks for `// Stub` or `// TODO` comments

### Gap 4: Phase Marked Complete Prematurely
**Problem:** Phase 11 marked "100% complete" but missing Entity Graph

**Should Be:**
- Checklist of all deliverables per phase
- Each deliverable has acceptance test
- Phase complete only when ALL deliverables pass tests

## Recommendations for SoW Improvements

### Recommendation 1: Add Acceptance Test Section
Every SoW should include:
```markdown
## Acceptance Tests

### Test 1: Create Entity E2E
1. Start backend and frontend
2. Open browser to /requirements
3. Click "Create Requirement"
4. Fill form, click Save
5. **Verify:** Requirement appears in list
6. **Verify:** Requirement exists in database (check Prisma Studio)
7. **Verify:** Requirement has valid ID returned from API

### Test 2: Query Related Entities
1. Create Component with ID comp_123
2. Create Failure linked to comp_123
3. Navigate to Failure detail page
4. **Verify:** Related Components panel shows comp_123
5. **Verify:** Clicking comp_123 navigates to component detail
```

### Recommendation 2: Add "Implementation Complete" Checklist
Every SoW should include:
```markdown
## Implementation Complete Checklist
- [ ] All Prisma queries use real database tables (no mock/stub data)
- [ ] All CRUD operations persist to database
- [ ] All relationships use proper foreign keys and joins
- [ ] All hooks return real data (checked in browser DevTools)
- [ ] All forms submit successfully and show success message
- [ ] All error cases handled with user-friendly messages
- [ ] No `// Stub` or `// TODO` comments in production code
- [ ] TypeScript compilation passes with no errors
- [ ] Browser console has no errors during normal operation
```

### Recommendation 3: Require Browser Evidence
Every SoW should require:
- Screenshot of working feature
- Video of CRUD operation E2E
- Network tab showing 200 responses with real data
- Database screenshot showing created record

### Recommendation 4: Define "Done" Clearly
```markdown
## Definition of Done

A feature is NOT done until:
1. Code is written and committed
2. TypeScript compiles with no errors
3. Backend API returns real data from database
4. Frontend displays real data (verified in browser)
5. CRUD operations work (Create, Read, Update, Delete all tested)
6. Error handling works (tested with invalid inputs)
7. Related entities show connected data (not empty arrays)
8. Acceptance tests pass (manual browser test)
9. No console errors during normal operation
10. Code review completed (check for stubs/TODOs)
```

## Next Steps

Create **5 comprehensive SoWs** to fix all issues:

1. **SoW-BUGFIX-001: Related Entities Backend Implementation**
   - Replace ALL stub endpoints with real Prisma queries
   - Implement queries for: components, requirements, test-plans, mitigations, scenarios, dcps
   - Test with real data from database
   - Estimated: 6-8 hours

2. **SoW-BUGFIX-002: Requirements CRUD Backend Fixes**
   - Debug create requirement endpoint
   - Fix validation/schema issues
   - Test create, update, delete operations
   - Estimated: 2-3 hours

3. **SoW-BUGFIX-003: DCP CRUD Backend Fixes**
   - Debug create DCP endpoint
   - Fix validation/schema issues
   - Test create, update, delete operations
   - Estimated: 2-3 hours

4. **SoW-BUGFIX-004: Scenarios Page Complete Implementation**
   - Remove hardcoded empty data
   - Integrate useScenarios hook
   - Add CreateScenarioDialog component
   - Test with backend scenarios.ts route
   - Estimated: 3-4 hours

5. **SoW-BUGFIX-005: Missing Pages Implementation**
   - Risk Assessment backend endpoints (detection-distribution, matrix-cell)
   - Entity Graph page (route + D3.js visualization)
   - Estimated: 6-8 hours (already have dev-docs)

**Total Estimated Effort:** 19-26 hours

**Priority:** All P0 (Critical) - Blocks core FMEA functionality
