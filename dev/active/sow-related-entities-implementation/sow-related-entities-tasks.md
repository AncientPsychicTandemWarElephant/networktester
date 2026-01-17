# SoW: Related Entities Implementation - Tasks

**Last Updated:** 2025-11-23 13:35
**Status:** READY TO START

## Task Checklist

### Phase 1: Database Schema Analysis (30 mins)

- [ ] Read Prisma schema file (`packages/backend/prisma/schema.prisma`)
- [ ] Document which link tables exist:
  - [ ] ComponentFailureLink (already confirmed to exist)
  - [ ] RequirementFailureLink (need to verify)
  - [ ] TestPlanFailureLink (need to verify)
  - [ ] MitigationAction or MitigationFailureLink (already confirmed to exist)
  - [ ] ScenarioFailureLink (need to verify)
  - [ ] DCPFailureLink (need to verify)
- [ ] Document field names for each link table (id, foreign keys, strength, notes, etc.)
- [ ] Verify soft delete support (deletedAt field) in each table
- [ ] Update context.md with findings

### Phase 2: Service Layer Implementation (60 mins)

#### Task 2.1: Create Status Mapper Function
- [ ] Add `mapVerificationStatus()` function to handle enum mapping
- [ ] Test mapper with all 4 VerificationStatus values

#### Task 2.2: Implement getRelatedComponents()
- [ ] Add function signature with TypeScript types
- [ ] Verify failure mode exists (throw 404 if not found)
- [ ] Query ComponentFailureLink with soft-delete filter
- [ ] Include component data with select (id, componentName, status, description, dates)
- [ ] Apply pagination (skip/take)
- [ ] Get total count
- [ ] Transform response to RelatedEntity format
- [ ] Handle errors with ServiceError class

#### Task 2.3: Implement getRelatedRequirements()
- [ ] Follow same pattern as getRelatedComponents()
- [ ] Query RequirementFailureLink (or stub if doesn't exist)
- [ ] Map requirement fields to RelatedEntity format
- [ ] Test with curl

#### Task 2.4: Implement getRelatedTestPlans()
- [ ] Follow same pattern as getRelatedComponents()
- [ ] Query TestPlanFailureLink (or stub if doesn't exist)
- [ ] Map test plan fields to RelatedEntity format
- [ ] Test with curl

#### Task 2.5: Implement getRelatedMitigations()
- [ ] Follow same pattern as getRelatedComponents()
- [ ] Query MitigationAction or MitigationFailureLink
- [ ] Map mitigation fields to RelatedEntity format
- [ ] Test with curl

#### Task 2.6: Implement getRelatedScenarios()
- [ ] Follow same pattern as getRelatedComponents()
- [ ] Query ScenarioFailureLink (or stub if doesn't exist)
- [ ] Map scenario fields to RelatedEntity format
- [ ] Test with curl

#### Task 2.7: Implement getRelatedDCPs()
- [ ] Follow same pattern as getRelatedComponents()
- [ ] Query DCPFailureLink (or stub if doesn't exist)
- [ ] Map DCP fields to RelatedEntity format
- [ ] Test with curl

### Phase 3: Route Handler Updates (30 mins)

#### Task 3.1: Add Query Validation Middleware
- [ ] Create validation logic for limit (1-100, default 10)
- [ ] Create validation logic for offset (>=0, default 0)

#### Task 3.2: Update Route: GET /:id/components
- [ ] Parse and validate query params (limit, offset)
- [ ] Call `causeEffectService.getRelatedComponents()`
- [ ] Handle 404 errors (failure mode not found)
- [ ] Return JSON response with data/total
- [ ] Test with curl (valid ID)
- [ ] Test with curl (invalid ID → 404)
- [ ] Test with curl (pagination params)

#### Task 3.3: Update Route: GET /:id/requirements
- [ ] Follow same pattern as components route
- [ ] Call `causeEffectService.getRelatedRequirements()`
- [ ] Test with curl

#### Task 3.4: Update Route: GET /:id/test-plans
- [ ] Follow same pattern as components route
- [ ] Call `causeEffectService.getRelatedTestPlans()`
- [ ] Test with curl

#### Task 3.5: Update Route: GET /:id/mitigations
- [ ] Follow same pattern as components route
- [ ] Call `causeEffectService.getRelatedMitigations()`
- [ ] Test with curl

#### Task 3.6: Update Route: GET /:id/scenarios
- [ ] Follow same pattern as components route
- [ ] Call `causeEffectService.getRelatedScenarios()`
- [ ] Test with curl

#### Task 3.7: Update Route: GET /:id/dcps
- [ ] Follow same pattern as components route
- [ ] Call `causeEffectService.getRelatedDCPs()`
- [ ] Test with curl

### Phase 4: Frontend Integration & Testing (30-60 mins)

#### Task 4.1: Create Test Data
- [ ] Open Prisma Studio: `cd packages/backend && npx prisma studio`
- [ ] Find or create a test failure mode (CauseEffect with type=FAILURE_MODE)
- [ ] Find or create test components
- [ ] Create ComponentFailureLink records linking components to failure mode
- [ ] Create at least 2 component links for testing pagination
- [ ] If RequirementFailureLink exists, create 1-2 requirement links
- [ ] If MitigationAction exists, create 1-2 mitigation links
- [ ] Document test data IDs in this file

#### Task 4.2: Browser Testing
- [ ] Start frontend: `cd packages/frontend && pnpm dev`
- [ ] Navigate to failure mode detail page (use test failure mode ID)
- [ ] Open browser DevTools (F12) → Console tab
- [ ] Verify "Related Components" panel shows linked components
- [ ] Verify each component has name, description displayed
- [ ] Verify status badge shows correct color (verified=green, etc.)
- [ ] Click on component link → verify navigation works
- [ ] Check "Related Requirements" panel (if test data exists)
- [ ] Check "Related Mitigations" panel (if test data exists)
- [ ] Verify empty panels show "No related X found" (not error messages)

#### Task 4.3: Network Inspection
- [ ] Open browser DevTools → Network tab
- [ ] Reload failure mode detail page
- [ ] Filter for XHR/Fetch requests
- [ ] Verify GET requests to `/api/cause-effects/{id}/components` return 200
- [ ] Verify GET requests to `/api/cause-effects/{id}/requirements` return 200
- [ ] Verify GET requests to `/api/cause-effects/{id}/mitigations` return 200
- [ ] Check response time for each request (should be < 200ms)
- [ ] Verify response format matches RelatedEntitiesResponse type

#### Task 4.4: Console Error Check
- [ ] Verify no 404 errors in console (previously saw these)
- [ ] Verify no React errors or warnings
- [ ] Verify no TypeScript errors in browser console

#### Task 4.5: Pagination Testing (if time permits)
- [ ] Create 15+ component links to test pagination
- [ ] Set maxItems=5 in RelatedEntitiesPanel props
- [ ] Verify "View all (15)" link appears
- [ ] Click "View all" → verify navigation to full list page

### Final Verification

- [ ] Run TypeScript check: `cd packages/backend && pnpm typecheck`
- [ ] Verify no compilation errors
- [ ] Restart backend: `pnpm dev`
- [ ] Verify backend starts without errors
- [ ] Smoke test all 6 endpoints with curl
- [ ] Smoke test UI in browser
- [ ] Update this task file with completion timestamp

## Next Steps

After completing all tasks:

1. [ ] Update context.md with final notes
2. [ ] Document which link tables were implemented vs stubbed
3. [ ] Create follow-up SoW if any link tables are missing
4. [ ] Take screenshots of working RelatedEntitiesPanel (optional)
5. [ ] Move dev-docs to completed folder

## Blockers

_Document any blockers encountered during implementation:_

- None yet

## Notes

_Add notes during implementation:_

- **2025-11-23 13:35:** Dev-docs created, ready to start Phase 1

## Test Data IDs

_Document test data created for testing:_

- **Failure Mode ID:** (to be filled)
- **Component IDs:** (to be filled)
- **Requirement IDs:** (to be filled)
- **Test Plan IDs:** (to be filled)
- **Mitigation IDs:** (to be filled)
