# SoW-[NNN]: [Feature Name] - Implementation Plan

**SoW Reference:** `docs/sow/phase-[X]/gap-[Y]/sow-[NNN]-*.md`
**Created:** [Date]
**Status:** Planning / In Progress / Complete

---

## Quick Summary

**What:** [1-2 sentences - what are we building?]

**Why:** [1 sentence - why is this valuable?]

**Estimated Effort:** [X-Y] hours

---

## Implementation Phases

### Phase 1: Database Schema ([X]h)

**Goal:** [What we're creating in the database]

**Tasks:**
1. Add [Model] to `prisma/schema.prisma`
2. Add [relationships] to existing models
3. Create migration: `npx prisma migrate dev --name [migration-name]`
4. Apply migration and verify schema
5. Generate Prisma client: `npx prisma generate`

**Files:**
- `packages/backend/prisma/schema.prisma`
- `packages/backend/prisma/migrations/[timestamp]_[name]/migration.sql`

**Success Criteria:**
- [ ] Schema includes all fields from design doc
- [ ] Relationships correctly defined
- [ ] Migration applies cleanly
- [ ] Prisma client generates without errors

---

### Phase 2: Backend Service ([X]h)

**Goal:** [Business logic implementation]

**Tasks:**
1. Create `[ServiceName].ts` in `backend/src/services/`
2. Implement CRUD methods (create, get, update, delete)
3. Implement custom methods: [list methods]
4. Add validation logic
5. Add error handling
6. Write unit tests

**Files:**
- `packages/backend/src/services/[ServiceName].ts`
- `packages/backend/src/services/__tests__/[ServiceName].test.ts`

**Success Criteria:**
- [ ] All CRUD methods work
- [ ] Custom business logic implemented
- [ ] Input validation prevents bad data
- [ ] Unit tests pass (>80% coverage)

---

### Phase 3: API Routes ([X]h)

**Goal:** [Expose service via REST API]

**Tasks:**
1. Create `[entity].ts` in `backend/src/routes/`
2. Implement endpoints:
   - POST /[entities]
   - GET /[entities]/:id
   - GET /[entities] (list with pagination)
   - PUT /[entities]/:id
   - DELETE /[entities]/:id
   - [Custom endpoints]
3. Add request validation (Yup/Zod)
4. Register routes in `backend/src/index.ts`
5. Test with Postman/curl

**Files:**
- `packages/backend/src/routes/[entity].ts`
- `packages/backend/src/index.ts` (modify)

**Success Criteria:**
- [ ] All endpoints respond correctly
- [ ] Validation catches invalid input
- [ ] Error responses are meaningful
- [ ] API follows REST conventions

---

### Phase 4: Frontend Component ([X]h)

**Goal:** [User interface for the feature]

**Tasks:**
1. Create main component: `[ComponentName].tsx`
2. Create dialog/form component: `[Entity]Dialog.tsx`
3. Implement React Query hooks:
   - useQuery for fetching
   - useMutation for create/update/delete
4. Add Material-UI components (Table, Dialog, Form)
5. Implement form validation
6. Add error handling and loading states
7. Add route in `App.tsx`
8. Write component tests

**Files:**
- `packages/frontend/src/components/[ComponentName].tsx`
- `packages/frontend/src/components/[Entity]Dialog.tsx`
- `packages/frontend/src/hooks/use[Entity].ts` (optional)
- `packages/frontend/src/App.tsx` (modify)
- `packages/frontend/src/components/__tests__/[ComponentName].test.tsx`

**Success Criteria:**
- [ ] UI displays data correctly
- [ ] Create/edit/delete operations work
- [ ] Form validation prevents bad input
- [ ] Loading states shown
- [ ] Error messages displayed
- [ ] Component tests pass

---

### Phase 5: Testing & Polish ([X]h)

**Goal:** [Ensure quality and completeness]

**Tasks:**
1. Run all unit tests: `pnpm test`
2. Run E2E tests (if applicable)
3. Manual testing of user workflows
4. Fix any bugs found
5. Update TypeScript types in `shared/src/types.ts`
6. Code review checklist
7. Update documentation

**Success Criteria:**
- [ ] All tests pass
- [ ] No TypeScript errors
- [ ] Manual testing complete
- [ ] Code reviewed
- [ ] Documentation updated

---

## Integration Points

**Depends on these existing features:**
- [Feature 1]: Provides [data/service]
- [Feature 2]: Required for [functionality]

**Will be used by these future features:**
- [Feature 3]: Needs [data/API]
- [Feature 4]: Extends [functionality]

---

## Rollback Plan

If something goes wrong:

1. **Database:** Revert migration
   ```bash
   npx prisma migrate reset  # (last resort)
   # Or manually rollback specific migration
   ```

2. **Code:** Revert commits
   ```bash
   git revert [commit-hash]
   # Or
   git reset --hard [previous-commit]
   ```

3. **Quick disable:** Feature flag or route removal

---

## Estimated Timeline

- **Phase 1 (Database):** [X] hours
- **Phase 2 (Service):** [X] hours
- **Phase 3 (API):** [X] hours
- **Phase 4 (Frontend):** [X] hours
- **Phase 5 (Testing):** [X] hours

**Total:** [X-Y] hours over [N] days

---

## Notes

**Important Considerations:**
- [Anything tricky or unusual about this implementation]
- [Performance considerations]
- [Security concerns]

**Shortcuts Taken:**
- [Any technical debt introduced]
- [Features deferred to later]

**Open Questions:**
- [ ] [Question 1]
- [ ] [Question 2]

---

**Status:** [Planning / In Progress / Complete]
**Last Updated:** [Date]
