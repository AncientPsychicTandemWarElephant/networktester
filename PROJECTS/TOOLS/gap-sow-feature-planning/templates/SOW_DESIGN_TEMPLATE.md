# SoW-[NNN]: G[X]-F[Y] - [Feature Title]

**Gap:** Gap [X] - [Gap Title]
**Feature:** G[X]-F[Y] - [Feature Name]
**Effort:** [X-Y] hours
**Priority:** P0 / P1 / P2 / P3 / P4
**Status:** ⏳ Planned / 🟡 In Progress / ✅ Complete

---

## Executive Summary

[2-3 paragraphs describing WHAT this feature does and WHY it matters]

**Use case:** [Concrete example showing before/after with this feature]
```
Example:
User has 100 components → Manual FMEA takes 8 hours →
With wizard: 1.5 hours → 80% time savings
```

---

## User Story

**As a** [user role]
**I want** [goal/desire]
**So that** [benefit/value]

**Acceptance Criteria:**
- [ ] [Criterion 1: Must be testable]
- [ ] [Criterion 2: Must be specific]
- [ ] [Criterion 3: Must define "done"]
- [ ] [Criterion 4]
- [ ] [Criterion 5]

---

## Technical Specification

### Database Schema

**File:** `packages/backend/prisma/schema.prisma`

```prisma
model [ModelName] {
  id              String   @id @default(uuid())

  // Foreign keys
  [parentId]      String
  [parent]        [ParentModel] @relation(fields: [parentId], references: [id], onDelete: Cascade)

  // Fields
  name            String
  description     String?
  status          [StatusEnum] @default([DEFAULT])

  // Relationships
  [children]      [ChildModel][]

  // Metadata
  createdAt       DateTime @default(now())
  updatedAt       DateTime @updatedAt
  deletedAt       DateTime?  // Soft delete

  @@index([parentId])
  @@index([status])
  @@unique([parentId, name])
}

enum [StatusEnum] {
  [VALUE_1]
  [VALUE_2]
  [VALUE_3]
}
```

**Migration Notes:**
- [Any data migration needed]
- [Backward compatibility considerations]
- [Seed data requirements]

---

### Backend Service

**File:** `packages/backend/src/services/[ServiceName].ts`

```typescript
export class [ServiceName] {
  constructor(private prisma: PrismaClient) {}

  async create[Entity](data: Create[Entity]Dto): Promise<[Entity]> {
    // Validation
    [Add any business logic validation]

    return this.prisma.[entity].create({
      data: {
        [field]: data.[field],
        // ... map all fields
      }
    });
  }

  async get[Entity](id: string): Promise<[Entity] | null> {
    return this.prisma.[entity].findUnique({
      where: { id },
      include: {
        [relation1]: true,
        [relation2]: true
      }
    });
  }

  async update[Entity](
    id: string,
    data: Partial<Create[Entity]Dto>
  ): Promise<[Entity]> {
    return this.prisma.[entity].update({
      where: { id },
      data: {
        ...data,
        updatedAt: new Date()
      }
    });
  }

  async delete[Entity](id: string): Promise<void> {
    // Soft delete
    await this.prisma.[entity].update({
      where: { id },
      data: { deletedAt: new Date() }
    });
  }

  async [customMethod](
    [params]: [types]
  ): Promise<[ReturnType]> {
    // Custom business logic
    [Implementation]
  }
}
```

---

### API Routes

**File:** `packages/backend/src/routes/[entity].ts`

```typescript
router.post('/[entities]', async (req, res) => {
  const data = req.body;
  // Validate with Yup/Zod
  const result = await [service].create[Entity](data);
  res.json(result);
});

router.get('/[entities]/:id', async (req, res) => {
  const result = await [service].get[Entity](req.params.id);
  res.json(result);
});

router.put('/[entities]/:id', async (req, res) => {
  const result = await [service].update[Entity](req.params.id, req.body);
  res.json(result);
});

router.delete('/[entities]/:id', async (req, res) => {
  await [service].delete[Entity](req.params.id);
  res.status(204).send();
});

router.get('/[entities]/[custom-endpoint]', async (req, res) => {
  const result = await [service].[customMethod](req.query);
  res.json(result);
});
```

**Endpoints:**
- `POST /[entities]` - Create
- `GET /[entities]/:id` - Get by ID
- `GET /[entities]` - List (with pagination)
- `PUT /[entities]/:id` - Update
- `DELETE /[entities]/:id` - Delete
- `GET /[entities]/[custom]` - Custom query

---

### Frontend Component

**File:** `packages/frontend/src/components/[ComponentName].tsx`

```typescript
export function [ComponentName]({ [props] }: { [props]: [types] }) {
  const { data: [entities] } = useQuery({
    queryKey: ['[entities]', [params]],
    queryFn: () => apiClient.get('/[entities]', { params: [params] })
  });

  const create[Entity]Mutation = useMutation({
    mutationFn: (data: Create[Entity]Dto) =>
      apiClient.post('/[entities]', data),
    onSuccess: () => {
      queryClient.invalidateQueries(['[entities]']);
      toast.success('[Entity] created');
    }
  });

  const [dialogOpen, setDialogOpen] = useState(false);

  return (
    <Box>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 3 }}>
        <Typography variant="h4">[Title]</Typography>
        <Button
          variant="contained"
          onClick={() => setDialogOpen(true)}
        >
          Create [Entity]
        </Button>
      </Box>

      {/* Main content: Table/Grid/List */}
      <TableContainer component={Paper}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>[Column 1]</TableCell>
              <TableCell>[Column 2]</TableCell>
              <TableCell>Actions</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {[entities]?.map((entity: [Entity]) => (
              <TableRow key={entity.id}>
                <TableCell>{entity.[field]}</TableCell>
                <TableCell>{entity.[field]}</TableCell>
                <TableCell>
                  <IconButton onClick={() => handleEdit(entity)}>
                    <Edit />
                  </IconButton>
                  <IconButton onClick={() => handleDelete(entity.id)}>
                    <Delete />
                  </IconButton>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>

      {/* Dialog for create/edit */}
      {dialogOpen && (
        <[Entity]Dialog
          open={dialogOpen}
          onClose={() => setDialogOpen(false)}
          onSubmit={(data) => create[Entity]Mutation.mutate(data)}
        />
      )}
    </Box>
  );
}
```

**Key Components:**
- `[ComponentName]` - Main component
- `[Entity]Dialog` - Create/edit dialog
- `[Entity]Form` - Form component (if complex)

---

## Implementation Phases

1. **Database schema** ([X]h) - [What to do]
2. **Backend service** ([X]h) - [What to do]
3. **API routes** ([X]h) - [What to do]
4. **Frontend component** ([X]h) - [What to do]
5. **Testing** ([X]h) - [What to test]

**Total:** [X-Y] hours

---

## Success Criteria

- [ ] [Criterion 1: Database can store X]
- [ ] [Criterion 2: API endpoints return correct data]
- [ ] [Criterion 3: UI allows user to Y]
- [ ] [Criterion 4: Validation prevents Z]
- [ ] [Criterion 5: Tests cover happy path + edge cases]
- [ ] [Criterion 6: Performance meets target]
- [ ] [Criterion 7: Documentation updated]

---

## Testing Strategy

### Unit Tests
- [ ] Service methods
- [ ] Validation logic
- [ ] Business rules

### Integration Tests
- [ ] API endpoints
- [ ] Database operations
- [ ] Error handling

### E2E Tests
- [ ] User workflow
- [ ] Edge cases
- [ ] Performance

**Test Files:**
- `packages/backend/src/services/__tests__/[ServiceName].test.ts`
- `packages/frontend/src/components/__tests__/[ComponentName].test.tsx`

---

## Dependencies

**Depends on:**
- [ ] sow-[NNN] - [Reason: needs X feature]
- [ ] sow-[NNN] - [Reason: needs Y data model]

**Blocks:**
- [ ] sow-[NNN] - [This feature is required for Z]
- [ ] sow-[NNN] - [This feature enables W]

**External Dependencies:**
- [ ] [Package name @ version] - [Why needed]

---

## Files to Create/Modify

### Backend
- 🆕 `packages/backend/prisma/schema.prisma` - Add [Model]
- 🆕 `packages/backend/src/services/[ServiceName].ts`
- 🆕 `packages/backend/src/routes/[entity].ts`
- ✏️ `packages/backend/src/index.ts` - Register routes
- 🆕 `packages/backend/src/services/__tests__/[ServiceName].test.ts`

### Frontend
- 🆕 `packages/frontend/src/components/[ComponentName].tsx`
- 🆕 `packages/frontend/src/components/[Entity]Dialog.tsx`
- 🆕 `packages/frontend/src/hooks/use[Entity].ts`
- ✏️ `packages/frontend/src/App.tsx` - Add route
- 🆕 `packages/frontend/src/components/__tests__/[ComponentName].test.tsx`

### Shared
- ✏️ `packages/shared/src/types.ts` - Add [Entity] types

**Legend:** 🆕 = Create new | ✏️ = Modify existing

---

## Architecture Decisions

### Why [Decision 1]?
[Explanation of architectural choice]

### Why [Decision 2]?
[Explanation of another choice]

### Alternatives Considered
- **Option A:** [Pros/cons, why rejected]
- **Option B:** [Pros/cons, why chosen]

---

## Security Considerations

- [ ] [Input validation for X]
- [ ] [Authorization check for Y]
- [ ] [Rate limiting for Z]
- [ ] [SQL injection prevention]
- [ ] [XSS prevention]

---

## Performance Considerations

- [ ] [Database index on X for fast queries]
- [ ] [Pagination for large datasets]
- [ ] [Caching strategy for Y]
- [ ] [Expected load: N requests/second]

---

## Rollout Plan

1. **Development:** [Timeline]
2. **Testing:** [Timeline]
3. **Staging deployment:** [Timeline]
4. **Production deployment:** [Timeline]
5. **Monitoring:** [What to watch]

**Rollback Plan:** [How to undo if issues arise]

---

**Effort:** [X-Y] hours
**Depends on:** sow-[NNN], sow-[NNN]
**Blocks:** sow-[NNN], sow-[NNN]
**Priority:** P[X]

**Next:** sow-[NNN+1] ([Next feature name])
