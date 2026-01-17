# SoW-BUGFIX-001: Related Entities Backend - Tasks

**Last Updated:** 2025-11-23
**Status:** READY TO START

## Implementation Checklist

### Phase 1: Get Related Components (60-90 mins)
- [ ] Open /packages/backend/src/services/causeEffect.service.ts
- [ ] Add getRelatedComponents() function
- [ ] Verify failure mode exists (throw 404 if not)
- [ ] Query ComponentFailureLink with include
- [ ] Apply soft delete filters
- [ ] Implement pagination (skip/take)
- [ ] Get total count with Promise.all
- [ ] Transform to RelatedEntity format
- [ ] Test with curl

### Phase 2: Get Related Requirements (60-90 mins)
- [ ] Add getRelatedRequirements() function
- [ ] Check Prisma schema for RequirementLink table structure
- [ ] Query with linkedEntityId and linkedEntityType filters
- [ ] Map verificationStatus to standard status
- [ ] Transform to RelatedEntity format
- [ ] Test with curl

### Phase 3: Get Related Test Plans (45-60 mins)
- [ ] Add getRelatedTestPlans() function
- [ ] Query TestPlan with failureModeId FK
- [ ] Transform to RelatedEntity format
- [ ] Test with curl

### Phase 4: Get Related Mitigations (45-60 mins)
- [ ] Add getRelatedMitigations() function
- [ ] Query MitigationAction with failureId FK
- [ ] Transform to RelatedEntity format
- [ ] Test with curl

### Phase 5: Get Related Scenarios (45-60 mins)
- [ ] Add getRelatedScenarios() function
- [ ] Query ScenarioFailure link table
- [ ] Include scenario details
- [ ] Transform to RelatedEntity format
- [ ] Test with curl

### Phase 6: Get Related DCPs (45-60 mins)
- [ ] Add getRelatedDCPs() function
- [ ] Query DCPImpactAnalysis with affectedFailureModeIds array
- [ ] Use { has: failureModeId } filter
- [ ] Include dcp details
- [ ] Transform to RelatedEntity format
- [ ] Test with curl

### Phase 7: Update Route Handlers (30-45 mins)
- [ ] Open /packages/backend/src/routes/causeEffect.routes.ts
- [ ] Replace components stub (line ~140) with service call
- [ ] Replace requirements stub (line ~156) with service call
- [ ] Replace test-plans stub (line ~172) with service call
- [ ] Replace mitigations stub (line ~188) with service call
- [ ] Replace scenarios stub (line ~204) with service call
- [ ] Replace dcps stub (line ~220) with service call
- [ ] Add query param parsing (limit, offset)
- [ ] Remove all "// Stub implementation" comments
- [ ] Restart backend

### Phase 8: Backend Testing (30 mins)
- [ ] Get test failure ID from database
- [ ] Test all 6 endpoints with curl
- [ ] Verify real data returned (not empty arrays)
- [ ] Test pagination with limit/offset
- [ ] Test with invalid ID → verify 404
- [ ] Check browser console has no 404 errors

### Phase 9: Frontend Testing (30 mins)
- [ ] Navigate to /cause-effect
- [ ] Click failure mode
- [ ] Verify Related Components shows data
- [ ] Click component link → verify navigation
- [ ] Test all 6 relationship types
- [ ] Navigate to /components
- [ ] Select component
- [ ] Verify Related Failure Modes shows data
- [ ] Test on Requirements, DCPs, Test Plans pages

### Phase 10: Create Test Data (if needed) (30 mins)
- [ ] Open Prisma Studio
- [ ] Create test failure mode
- [ ] Create 3 components
- [ ] Create ComponentFailureLink records (strength: 5-9)
- [ ] Create 2 requirements
- [ ] Create RequirementLink records
- [ ] Create 2 test plans with failureModeId
- [ ] Create 2 mitigations with failureId
- [ ] Verify data in Related Entities Panel

## Completion Criteria

- [ ] All 6 service functions return real Prisma data
- [ ] All 6 route handlers call service functions
- [ ] Backend tests pass (curl returns real data)
- [ ] Frontend Related Entities Panel shows real data
- [ ] Can navigate from panel to entity detail pages
- [ ] Pagination works correctly
- [ ] Empty state handled gracefully
- [ ] No console errors
- [ ] TypeScript compiles
- [ ] Screenshot taken showing populated panel

**Time Tracking:** ___ minutes (target: 360-510)

## Blockers

_None yet_

## Notes

_Add during implementation_
