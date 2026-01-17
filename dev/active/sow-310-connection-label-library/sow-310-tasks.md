# SoW-310: Connection Label Library - Tasks

## Phase 1: Database & Backend

- [ ] Add ConnectionLabel model to Prisma schema
- [ ] Run prisma migrate to create table
- [ ] Create seed data for system defaults
- [ ] Create connectionLabel.service.ts
- [ ] Create connectionLabels.ts routes
- [ ] Register routes in v1/index.ts
- [ ] Add shared types to @fmeastudio/shared

## Phase 2: Frontend Integration

- [ ] Create API client functions (api/connectionLabels.ts)
- [ ] Create useConnectionLabels hook
- [ ] Update CreateConnectionModal dropdown
- [ ] Add "Add New Label" inline form
- [ ] Update ConnectionLabelManager to use database

## Phase 3: Polish

- [ ] Test full flow
- [ ] TypeScript check
- [ ] Handle edge cases (empty state, errors)

## Next Steps

1. Start with Prisma schema update

## Blockers

None

## Notes

- Keep hardcoded labels as fallback in case database is empty
- System labels seeded with isSystem=true
- Project labels have projectId set

## Last Updated

2025-11-27
