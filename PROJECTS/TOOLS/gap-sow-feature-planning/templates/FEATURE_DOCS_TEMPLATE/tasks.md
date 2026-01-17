# SoW-[NNN]: [Feature Name] - Tasks

**Status:** ⏳ Planned / 🟡 In Progress / ✅ Complete
**Started:** [Date or blank]
**Completed:** [Date or blank]
**Last Updated:** [Date]

---

## Task Checklist

Update this file as you work. Mark tasks complete with ✅ and add notes.

---

### Phase 1: Database Schema

**Status:** ⏳ Pending / 🟡 In Progress / ✅ Complete

- [ ] Read SoW design doc database section
- [ ] Add `[Model]` to `packages/backend/prisma/schema.prisma`
  - [ ] Add fields: [list key fields]
  - [ ] Add relationships: [list relations]
  - [ ] Add indexes: [list indexes]
  - [ ] Add unique constraints
- [ ] Add enum types (if needed)
- [ ] Update related models (if needed)
- [ ] Run `npx prisma format` to validate syntax
- [ ] Create migration: `npx prisma migrate dev --name add_[model]`
- [ ] Verify migration applied successfully
- [ ] Run `npx prisma generate` to update client
- [ ] Check generated types in `node_modules/.prisma/client`

**Notes:**
- [Add any issues or decisions made]

---

### Phase 2: Backend Service

**Status:** ⏳ Pending / 🟡 In Progress / ✅ Complete

- [ ] Create `packages/backend/src/services/[ServiceName].ts`
- [ ] Implement constructor with PrismaClient injection
- [ ] Implement `create[Entity]` method
  - [ ] Input validation
  - [ ] Business logic
  - [ ] Error handling
- [ ] Implement `get[Entity]` method
  - [ ] Include relations
  - [ ] Handle not found
- [ ] Implement `list[Entities]` method
  - [ ] Pagination
  - [ ] Filtering
  - [ ] Sorting
- [ ] Implement `update[Entity]` method
  - [ ] Partial updates
  - [ ] Validation
- [ ] Implement `delete[Entity]` method (soft delete)
  - [ ] Update deletedAt
  - [ ] Preserve data
- [ ] Implement custom methods:
  - [ ] `[customMethod1]` - [Description]
  - [ ] `[customMethod2]` - [Description]
- [ ] Create `packages/backend/src/services/__tests__/[ServiceName].test.ts`
- [ ] Write unit tests:
  - [ ] Test create with valid data
  - [ ] Test validation errors
  - [ ] Test update
  - [ ] Test delete
  - [ ] Test custom methods
  - [ ] Test edge cases
- [ ] Run tests: `pnpm test [ServiceName]`
- [ ] Verify >80% code coverage

**Notes:**
- [Add any issues or decisions made]

---

### Phase 3: API Routes

**Status:** ⏳ Pending / 🟡 In Progress / ✅ Complete

- [ ] Create `packages/backend/src/routes/[entity].ts`
- [ ] Import service and create instance
- [ ] Implement POST `/[entities]` endpoint
  - [ ] Request validation (Yup/Zod)
  - [ ] Call service method
  - [ ] Return 201 Created
  - [ ] Error handling
- [ ] Implement GET `/[entities]/:id` endpoint
  - [ ] Call service method
  - [ ] Return 200 OK or 404 Not Found
- [ ] Implement GET `/[entities]` endpoint
  - [ ] Query param validation (page, limit)
  - [ ] Call service method
  - [ ] Return 200 OK with pagination
- [ ] Implement PUT `/[entities]/:id` endpoint
  - [ ] Request validation
  - [ ] Call service method
  - [ ] Return 200 OK
- [ ] Implement DELETE `/[entities]/:id` endpoint
  - [ ] Call service method
  - [ ] Return 204 No Content
- [ ] Implement custom endpoints:
  - [ ] GET `/[entities]/[custom]` - [Description]
- [ ] Register routes in `packages/backend/src/index.ts`
  - [ ] Import router
  - [ ] Add `app.use('/api/v1', [entity]Router)`
- [ ] Test with curl/Postman:
  - [ ] POST creates entity
  - [ ] GET by ID returns entity
  - [ ] GET list returns array with pagination
  - [ ] PUT updates entity
  - [ ] DELETE soft-deletes entity
  - [ ] Invalid input returns 400
  - [ ] Not found returns 404

**Notes:**
- [Add any issues or decisions made]

---

### Phase 4: Frontend Component

**Status:** ⏳ Pending / 🟡 In Progress / ✅ Complete

- [ ] Create `packages/frontend/src/components/[ComponentName].tsx`
- [ ] Set up component structure:
  - [ ] Import dependencies (React Query, MUI, etc.)
  - [ ] Define props interface
  - [ ] Create component function
- [ ] Implement data fetching:
  - [ ] useQuery for fetching [entities]
  - [ ] Loading state
  - [ ] Error state
  - [ ] Empty state
- [ ] Implement UI:
  - [ ] Page header with title
  - [ ] "Create [Entity]" button
  - [ ] Table/Grid/List showing [entities]
  - [ ] Columns: [list columns]
  - [ ] Action buttons (Edit, Delete)
- [ ] Create `packages/frontend/src/components/[Entity]Dialog.tsx`
  - [ ] Dialog wrapper
  - [ ] Form fields: [list fields]
  - [ ] Field validation
  - [ ] Submit button
  - [ ] Cancel button
- [ ] Implement mutations:
  - [ ] useMutation for create
  - [ ] useMutation for update
  - [ ] useMutation for delete
  - [ ] Optimistic updates (optional)
  - [ ] Success toast notifications
  - [ ] Error toast notifications
- [ ] Implement dialog state:
  - [ ] Open/close dialog
  - [ ] Pass data for edit mode
  - [ ] Clear form on close
- [ ] Add route in `packages/frontend/src/App.tsx`:
  - [ ] Import component
  - [ ] Add Route element
  - [ ] Add navigation link (if needed)
- [ ] Test in browser:
  - [ ] Page loads without errors
  - [ ] List displays [entities]
  - [ ] Create dialog opens
  - [ ] Form submits and creates entity
  - [ ] Edit works
  - [ ] Delete works with confirmation
  - [ ] Validation prevents bad input
  - [ ] Error messages display correctly
- [ ] Create `packages/frontend/src/components/__tests__/[ComponentName].test.tsx`
- [ ] Write component tests:
  - [ ] Renders list
  - [ ] Opens dialog on button click
  - [ ] Submits form
  - [ ] Shows validation errors
  - [ ] Deletes with confirmation
- [ ] Run tests: `pnpm test [ComponentName]`

**Notes:**
- [Add any issues or decisions made]

---

### Phase 5: Types & Integration

**Status:** ⏳ Pending / 🟡 In Progress / ✅ Complete

- [ ] Update `packages/shared/src/types.ts`:
  - [ ] Export [Entity] type
  - [ ] Export Create[Entity]Dto type
  - [ ] Export Update[Entity]Dto type
  - [ ] Export [StatusEnum] enum
- [ ] Run TypeScript compiler:
  - [ ] `cd packages/backend && pnpm typecheck`
  - [ ] `cd packages/frontend && pnpm typecheck`
  - [ ] Fix any TypeScript errors
- [ ] Integration testing:
  - [ ] Start backend: `pnpm dev`
  - [ ] Start frontend: `pnpm dev`
  - [ ] Test full workflow in browser
  - [ ] Verify data persists in database
- [ ] Code review:
  - [ ] Self-review code
  - [ ] Check for TODOs
  - [ ] Remove debug code
  - [ ] Check formatting: `pnpm format`
  - [ ] Check linting: `pnpm lint`

**Notes:**
- [Add any issues or decisions made]

---

### Phase 6: Testing & Documentation

**Status:** ⏳ Pending / 🟡 In Progress / ✅ Complete

- [ ] Run all tests:
  - [ ] Backend unit tests: `cd packages/backend && pnpm test`
  - [ ] Frontend component tests: `cd packages/frontend && pnpm test`
  - [ ] All tests pass ✅
- [ ] Manual testing:
  - [ ] Happy path workflow
  - [ ] Edge cases
  - [ ] Error scenarios
  - [ ] Performance (large datasets)
- [ ] Update documentation:
  - [ ] Update this tasks.md with final notes
  - [ ] Update context.md with any new decisions
  - [ ] Add comments to complex code
- [ ] Git commit:
  - [ ] Stage all changes
  - [ ] Write clear commit message
  - [ ] Reference SoW number: "feat(sow-[NNN]): [description]"
- [ ] Code review (if applicable):
  - [ ] Create PR
  - [ ] Request review
  - [ ] Address feedback
- [ ] Merge:
  - [ ] Merge to main branch
  - [ ] Delete feature branch/worktree
  - [ ] Mark SoW as complete

**Notes:**
- [Add any issues or decisions made]

---

## Next Steps

Once this SoW is complete:

- [ ] Mark SoW-[NNN] as ✅ Complete in SOW_INDEX.md
- [ ] Move dev-docs to `dev/completed/sow-[NNN]-*/`
- [ ] Delete git worktree: `git worktree remove worktrees/sow-[NNN]-*`
- [ ] Start next SoW: sow-[NNN+1]

---

## Blockers & Issues

**Current Blockers:**
- [ ] [None / List any blockers]

**Issues Encountered:**
- [Date]: [Issue description] - [Resolution]
- [Date]: [Issue description] - [Resolution]

---

## Time Tracking

| Phase | Estimated | Actual | Notes |
|-------|-----------|--------|-------|
| Database | [X]h | [Y]h | [Notes] |
| Service | [X]h | [Y]h | [Notes] |
| API | [X]h | [Y]h | [Notes] |
| Frontend | [X]h | [Y]h | [Notes] |
| Testing | [X]h | [Y]h | [Notes] |
| **Total** | **[X]h** | **[Y]h** | |

---

## Success Criteria

From SoW design doc:

- [ ] [Criterion 1 from design doc]
- [ ] [Criterion 2 from design doc]
- [ ] [Criterion 3 from design doc]
- [ ] [Criterion 4 from design doc]
- [ ] [Criterion 5 from design doc]

**All criteria met?** ⏳ Pending / ✅ Yes / ❌ No (with explanation)

---

**Status:** ⏳ Planned / 🟡 In Progress / ✅ Complete
**Last Updated:** [Date]
**Completed:** [Date or blank]
