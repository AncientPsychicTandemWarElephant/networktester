# sow-243: Batch Relationship Editor Enhancements

**SoW ID:** sow-243
**Wave:** 14.4 - Advanced Features
**Priority:** P2 (Medium)
**Estimated Effort:** 1-2 hours

---

## Executive Summary

Enhance existing bulk operations (Wave 11-12) with relationship editing. Select multiple entities and bulk link/unlink to targets.

---

## Implementation Phases

### Phase 1: Relationship Editor Modal (45 min)
- Modal: "Bulk Link Entities"
- Select source entities (multi-select)
- Select target entities (multi-select)
- Choose relationship type
- Link/Unlink actions

### Phase 2: Backend Batch Operations (30 min)
- Bulk create links
- Bulk delete links
- Transaction support

### Phase 3: Testing (30 min)

---

## Success Criteria

- [ ] Select multiple components → bulk link to requirements
- [ ] Bulk unlink works
- [ ] Transaction rollback on error
- [ ] Progress indicator during bulk operation
- [ ] E2E tests pass

---

## Files to Modify

- `packages/frontend/src/components/BulkOperationsModal.tsx` (enhance existing)
- `packages/backend/src/services/bulkOperations.ts` (add relationship methods)

---

## Estimated Timeline

**Total: 1-2 hours**
