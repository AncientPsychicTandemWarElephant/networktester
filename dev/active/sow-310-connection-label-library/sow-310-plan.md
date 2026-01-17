# SoW-310: Connection Label Library

## Executive Summary

Replace hardcoded connection labels with a managed database entity, allowing users to create reusable labels that appear in dropdowns across the entire project.

## Problem Statement

Current implementation uses:
1. Hardcoded `CONNECTION_LABELS` array in `connectionLabels.ts`
2. A `customLabel` text field for one-off labels
3. No persistence or reuse of custom labels

This forces users to retype custom labels or use inconsistent naming.

## Solution

Create a `ConnectionLabel` database entity with:
- System defaults (seeded, read-only)
- Project-level custom labels (user-created, editable)
- Enhanced dropdown with "Add New Label" option

## Implementation Phases

### Phase 1: Database & Backend (1-2 hours)

**Tasks:**
1. Add `ConnectionLabel` model to Prisma schema
2. Create migration
3. Seed system defaults from existing hardcoded labels
4. Create service layer (`connectionLabel.service.ts`)
5. Create API routes (`connectionLabels.ts`)
6. Add shared types

**API Endpoints:**
```
GET    /api/v1/connection-labels?connectionType=mechanical
POST   /api/v1/connection-labels
PUT    /api/v1/connection-labels/:id
DELETE /api/v1/connection-labels/:id
```

### Phase 2: Frontend Integration (1-2 hours)

**Tasks:**
1. Create `useConnectionLabels` hook
2. Create API client functions
3. Update `CreateConnectionModal` dropdown
4. Add inline "Add New Label" form
5. Update `ConnectionLabelManager` to use database

### Phase 3: Polish & Migration (30 mins)

**Tasks:**
1. Handle existing `customLabel` values gracefully
2. Add loading/error states
3. TypeScript cleanup

## Success Criteria

- [ ] Labels stored in database with project scope
- [ ] System defaults seeded and marked read-only
- [ ] Dropdown shows system + project labels + "Add New"
- [ ] New labels immediately available after creation
- [ ] Existing connections continue to work
- [ ] TypeScript compiles without errors

## Estimated Effort

- **Total:** 3-4 hours
- **Phase 1:** 1.5-2 hours
- **Phase 2:** 1-1.5 hours
- **Phase 3:** 30 mins

## Files to Create/Modify

**New Files:**
- `packages/backend/prisma/migrations/xxx_connection_labels/migration.sql`
- `packages/backend/src/services/connectionLabel.service.ts`
- `packages/backend/src/routes/v1/connectionLabels.ts`
- `packages/frontend/src/api/connectionLabels.ts`
- `packages/frontend/src/hooks/useConnectionLabels.ts`

**Modified Files:**
- `packages/backend/prisma/schema.prisma`
- `packages/backend/src/routes/v1/index.ts`
- `packages/shared/src/index.ts`
- `packages/frontend/src/components/block-diagram/CreateConnectionModal.tsx`
- `packages/frontend/src/config/connectionLabels.ts` (deprecate or keep as fallback)
