# SoW-BUGFIX-002: Requirements CRUD Backend Fixes

**Priority:** P0 **Time:** 2-3 hours **Created:** 2025-11-23

## Problem
User reports: "when i try create a requirement on the requirements page it has an error"

**Root Cause:** Backend validation or schema mismatch between frontend and API

## Investigation Needed
1. Check backend logs for error message
2. Verify Prisma schema Requirement model matches CreateRequirementInput type
3. Test create endpoint directly with curl

## Implementation Plan

### Phase 1: Debug Create Endpoint (45-60 mins)
**Test endpoint:**
```bash
curl -X POST http://localhost:8001/api/requirements \
  -H "Content-Type: application/json" \
  -d '{
    "projectId": "prj_01",
    "title": "Test Requirement",
    "description": "Test description",
    "type": "FUNCTIONAL",
    "priority": "HIGH",
    "status": "DRAFT"
  }'
```

**Common Issues:**
- Missing projectId validation
- acceptanceCriteria field type mismatch (string vs array)
- verificationStatus default value missing
- Tags field handling

**Fix Pattern:**
```typescript
// In requirements.routes.ts
router.post('/', async (req, res, next) => {
  try {
    // Validate projectId
    if (!req.body.projectId) {
      return res.status(400).json({ error: 'projectId is required' })
    }

    // Verify project exists
    const project = await prisma.project.findUnique({
      where: { id: req.body.projectId }
    })
    if (!project) {
      return res.status(404).json({ error: 'Project not found' })
    }

    // Create requirement with defaults
    const requirement = await prisma.requirement.create({
      data: {
        ...req.body,
        verificationStatus: req.body.verificationStatus || 'NOT_STARTED',
        acceptanceCriteria: req.body.acceptanceCriteria || '',
        tags: req.body.tags || []
      }
    })

    res.status(201).json({ success: true, data: requirement })
  } catch (error) {
    next(error)
  }
})
```

### Phase 2: Test Update & Delete (30-45 mins)
- [ ] Test update endpoint
- [ ] Test delete endpoint (soft delete)
- [ ] Verify all CRUD operations work

### Phase 3: Frontend Integration Test (30 mins)
- [ ] Open Requirements page in browser
- [ ] Click "Create Requirement"
- [ ] Fill form and submit
- [ ] **Verify:** Requirement appears in list
- [ ] **Verify:** No console errors
- [ ] **Verify:** Requirement saved in database (Prisma Studio)

## Acceptance Test
```
1. Open http://localhost:4001/requirements
2. Click "+ New Requirement"
3. Fill form:
   - Title: "Safety Requirement 1"
   - Description: "System must fail safe"
   - Type: Safety
   - Priority: Critical
4. Click Save
5. **VERIFY:** Requirement appears in grid
6. **VERIFY:** Shows "Safety Requirement 1" in list
7. **VERIFY:** No error toast
8. **VERIFY:** Browser console has no errors
9. Open Prisma Studio → Requirement table
10. **VERIFY:** New requirement exists with correct data
```

## Success Criteria
- [ ] Create requirement works in browser
- [ ] Update requirement works
- [ ] Delete requirement works (soft delete)
- [ ] All operations persist to database
- [ ] No console errors
- [ ] Error messages user-friendly

## Files to Modify
- `/packages/backend/src/routes/requirements.routes.ts` - Fix create handler
- `/packages/backend/src/services/requirements.service.ts` - Add validation

**Estimated: 2-3 hours**
