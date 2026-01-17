# SoW-BUGFIX-003: Design Change Proposals CRUD Backend Fixes

**Priority:** P0 **Time:** 2-3 hours **Created:** 2025-11-23

## Problem
User reports: "the same happens on the design changes page it has an error when i try add one"

**Root Cause:** Same as Requirements - backend validation or schema mismatch

## Investigation & Fix Pattern

### Phase 1: Debug Create DCP Endpoint (45-60 mins)

**Test endpoint:**
```bash
curl -X POST http://localhost:8001/api/design-change-proposals \
  -H "Content-Type: application/json" \
  -d '{
    "projectId": "prj_01",
    "title": "Test DCP",
    "description": "Test change",
    "type": "DESIGN_IMPROVEMENT",
    "priority": "HIGH",
    "status": "DRAFT"
  }'
```

**Common Issues:**
- Missing projectId validation
- dcpNumber auto-generation failing
- submittedBy field required but not provided
- estimatedEffort, estimatedCost handling

**Fix Pattern:**
```typescript
// In designChangeProposals.routes.ts
router.post('/', async (req, res, next) => {
  try {
    if (!req.body.projectId) {
      return res.status(400).json({ error: 'projectId is required' })
    }

    // Auto-generate dcpNumber
    const count = await prisma.designChangeProposal.count({
      where: { projectId: req.body.projectId }
    })
    const dcpNumber = `DCP-${String(count + 1).padStart(4, '0')}`

    // Create with defaults
    const dcp = await prisma.designChangeProposal.create({
      data: {
        ...req.body,
        dcpNumber,
        submittedBy: req.body.submittedBy || 'System',
        status: req.body.status || 'DRAFT',
        priority: req.body.priority || 'MEDIUM'
      }
    })

    res.status(201).json({ success: true, data: dcp })
  } catch (error) {
    next(error)
  }
})
```

### Phase 2: Test All CRUD Operations (45-60 mins)
- [ ] Test create DCP
- [ ] Test update DCP
- [ ] Test delete DCP (soft delete)
- [ ] Test list DCPs with filters
- [ ] Verify status workflow transitions

### Phase 3: Frontend Integration Test (30 mins)
- [ ] Open DCPs page
- [ ] Click "+ New DCP"
- [ ] Fill form and submit
- [ ] **Verify:** DCP appears in grid
- [ ] **Verify:** DCP number auto-generated
- [ ] **Verify:** Status badge shows correctly
- [ ] Test edit and delete

## Acceptance Test
```
1. Open http://localhost:4001/design-change-proposals
2. Click "+ New DCP"
3. Fill form:
   - Title: "Improve Motor Cooling"
   - Description: "Add cooling fins"
   - Type: Design Improvement
   - Priority: High
4. Click Save
5. **VERIFY:** DCP appears with number "DCP-0001"
6. **VERIFY:** Status shows "Draft"
7. **VERIFY:** Can edit DCP
8. **VERIFY:** Can change status to "Submitted"
9. **VERIFY:** No console errors
```

## Success Criteria
- [ ] Create DCP works
- [ ] DCP number auto-generated correctly
- [ ] Update DCP works
- [ ] Delete DCP works
- [ ] Status workflow transitions work
- [ ] All operations persist
- [ ] No console errors

**Files:** `/packages/backend/src/routes/designChangeProposals.routes.ts`

**Estimated: 2-3 hours**
