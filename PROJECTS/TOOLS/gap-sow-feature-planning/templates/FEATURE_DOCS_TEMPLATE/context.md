# SoW-[NNN]: [Feature Name] - Context

**Last Updated:** [Date]
**SoW Reference:** `docs/sow/phase-[X]/gap-[Y]/sow-[NNN]-*.md`

---

## What You Need to Know

This file contains **critical context** needed to work on this feature. Read this BEFORE starting implementation.

---

## Relevant File Paths

### Backend
```
packages/backend/
├── prisma/
│   ├── schema.prisma              ← Add [Model] here
│   └── migrations/                ← Migration files generated here
├── src/
│   ├── services/
│   │   ├── [ServiceName].ts       ← CREATE: Business logic
│   │   └── __tests__/
│   │       └── [ServiceName].test.ts  ← CREATE: Tests
│   ├── routes/
│   │   └── [entity].ts            ← CREATE: API endpoints
│   └── index.ts                   ← MODIFY: Register routes
```

### Frontend
```
packages/frontend/
├── src/
│   ├── components/
│   │   ├── [ComponentName].tsx        ← CREATE: Main component
│   │   ├── [Entity]Dialog.tsx         ← CREATE: Dialog/form
│   │   └── __tests__/
│   │       └── [ComponentName].test.tsx  ← CREATE: Tests
│   ├── hooks/
│   │   └── use[Entity].ts         ← CREATE (optional): Custom hooks
│   └── App.tsx                    ← MODIFY: Add route
```

### Shared
```
packages/shared/
└── src/
    └── types.ts                   ← MODIFY: Add type definitions
```

---

## Architecture Decisions

### Why We Chose [Approach]

**Decision:** [Brief description]

**Rationale:**
- [Reason 1]
- [Reason 2]
- [Reason 3]

**Alternatives Considered:**
- **Option A:** [Rejected because...]
- **Option B:** [Rejected because...]

**Trade-offs:**
- ✅ Pro: [Benefit]
- ❌ Con: [Downside]

---

### Database Schema Design

**Key Design Points:**
1. **[Model] includes [fields]** because [reason]
2. **Relationship with [OtherModel]** is [type] because [reason]
3. **Soft deletes used** (deletedAt) to prevent data loss
4. **Indexes on [fields]** for performance on [query type]

**Constraints:**
- Unique: [field1, field2] - prevents duplicates
- Required: [field] - cannot be null
- Default: [field] = [value] - sensible default

---

### Service Layer Patterns

**Standard Pattern:**
```typescript
class [ServiceName] {
  constructor(private prisma: PrismaClient) {}

  // CRUD methods
  async create[Entity](data: Dto): Promise<Entity>
  async get[Entity](id: string): Promise<Entity | null>
  async update[Entity](id: string, data: Partial<Dto>): Promise<Entity>
  async delete[Entity](id: string): Promise<void>  // Soft delete

  // Custom business logic
  async [customMethod](...): Promise<...>
}
```

**Validation:**
- Input validation in service (business rules)
- Request validation in routes (schema validation)

**Error Handling:**
- Throw errors for invalid input
- Routes catch and return appropriate HTTP status

---

### API Contracts

**Endpoint Patterns:**
```
POST   /[entities]           - Create new
GET    /[entities]/:id       - Get by ID
GET    /[entities]           - List (with ?page=1&limit=20)
PUT    /[entities]/:id       - Update
DELETE /[entities]/:id       - Soft delete
GET    /[entities]/[custom]  - Custom queries
```

**Response Format:**
```json
{
  "data": { ... },
  "error": null
}
```

**Error Format:**
```json
{
  "data": null,
  "error": {
    "message": "Validation failed",
    "details": [...]
  }
}
```

---

### Frontend State Management

**React Query Pattern:**
```typescript
// Fetching
const { data, isLoading, error } = useQuery({
  queryKey: ['[entities]', filters],
  queryFn: () => apiClient.get('/[entities]', { params: filters })
});

// Mutations
const createMutation = useMutation({
  mutationFn: (data) => apiClient.post('/[entities]', data),
  onSuccess: () => {
    queryClient.invalidateQueries(['[entities]']);
    toast.success('Created successfully');
  },
  onError: (error) => {
    toast.error(error.message);
  }
});
```

**Component Structure:**
- Main component: List/table view
- Dialog component: Create/edit form
- Form validation: React Hook Form + Yup

---

## Integration Points

### Depends On (Existing Features)

**[Feature 1]:** [How we use it]
- **Location:** `[file path]`
- **Interface:** `[method/API]`
- **Example:** `[code snippet]`

**[Feature 2]:** [How we use it]
- **Location:** `[file path]`
- **Interface:** `[method/API]`
- **Example:** `[code snippet]`

### Used By (Future Features)

**[Feature 3]:** Will need [data/API]
- **What it needs:** [Description]
- **Interface to provide:** [API/method]

**[Feature 4]:** Will extend [functionality]
- **What it needs:** [Description]
- **Interface to provide:** [API/method]

---

## Database Schema

**Full Schema Reference:**

```prisma
model [ModelName] {
  id              String   @id @default(uuid())

  // Foreign keys
  [parentId]      String
  [parent]        [ParentModel] @relation(fields: [parentId], references: [id], onDelete: Cascade)

  // Fields
  name            String
  description     String?
  [field1]        [Type]
  [field2]        [Type]?

  // Enums
  status          [StatusEnum] @default([DEFAULT])

  // Relationships
  [children]      [ChildModel][]

  // Metadata
  createdAt       DateTime @default(now())
  updatedAt       DateTime @updatedAt
  deletedAt       DateTime?

  @@index([parentId])
  @@index([status])
  @@unique([parentId, name])
}

enum [StatusEnum] {
  [VALUE_1]
  [VALUE_2]
}
```

**Migration Command:**
```bash
cd packages/backend
npx prisma migrate dev --name add_[model]_table
```

---

## API Endpoints

### POST /[entities]
**Purpose:** Create new [entity]

**Request Body:**
```json
{
  "[field1]": "value",
  "[field2]": "value"
}
```

**Response:**
```json
{
  "id": "uuid",
  "[field1]": "value",
  "createdAt": "2025-11-08T..."
}
```

### GET /[entities]/:id
**Purpose:** Get single [entity]

**Response:**
```json
{
  "id": "uuid",
  // ... all fields
  "[relation]": { ... }
}
```

### GET /[entities]
**Purpose:** List [entities] with pagination

**Query Params:**
- `page=1` (default: 1)
- `limit=20` (default: 20)
- `[filter]=value` (optional filters)

**Response:**
```json
{
  "data": [ ... ],
  "pagination": {
    "page": 1,
    "limit": 20,
    "total": 100
  }
}
```

---

## Testing Strategy

### Unit Tests (Service Layer)
**File:** `packages/backend/src/services/__tests__/[ServiceName].test.ts`

**Test Cases:**
- ✅ Creates [entity] with valid data
- ✅ Validates required fields
- ✅ Updates [entity] correctly
- ✅ Soft deletes [entity]
- ✅ [Custom method] returns expected result
- ✅ Error handling for edge cases

### Integration Tests (API Layer)
**File:** `packages/backend/src/routes/__tests__/[entity].test.ts`

**Test Cases:**
- ✅ POST returns 201 with created entity
- ✅ GET by ID returns 200 with entity
- ✅ GET list returns 200 with pagination
- ✅ PUT returns 200 with updated entity
- ✅ DELETE returns 204
- ✅ Invalid input returns 400
- ✅ Not found returns 404

### Component Tests (Frontend)
**File:** `packages/frontend/src/components/__tests__/[ComponentName].test.tsx`

**Test Cases:**
- ✅ Renders list of [entities]
- ✅ Opens dialog on "Create" button
- ✅ Submits form with valid data
- ✅ Shows validation errors for invalid data
- ✅ Deletes [entity] with confirmation
- ✅ Shows loading state
- ✅ Shows error message on failure

---

## Performance Considerations

**Expected Load:**
- [X] entities created per day
- [Y] queries per minute
- [Z] concurrent users

**Optimizations:**
- Database index on `[field]` for fast lookups
- Pagination to limit response size
- React Query caching (5-minute stale time)

**Monitoring:**
- Query performance in PostgreSQL
- API response times
- Frontend render times

---

## Security Considerations

**Input Validation:**
- [Field]: Max length [X], pattern [regex]
- [Field]: Must be valid [type]
- [Field]: Cannot contain [characters]

**Authorization:**
- (Currently single-user, no auth needed)
- (Future: Check user permissions)

**SQL Injection:**
- Prevented by Prisma parameterized queries

**XSS Prevention:**
- React escapes by default
- Sanitize user input in [specific fields]

---

## Common Pitfalls

### ❌ Mistake 1: [Description]
**Why it fails:** [Explanation]
**Correct approach:** [Solution]

### ❌ Mistake 2: [Description]
**Why it fails:** [Explanation]
**Correct approach:** [Solution]

---

## Useful Code Snippets

### Prisma Query Examples

```typescript
// Create with relation
await prisma.[entity].create({
  data: {
    name: 'Example',
    [parent]: {
      connect: { id: [parentId] }
    }
  }
});

// Get with relations
await prisma.[entity].findUnique({
  where: { id },
  include: {
    [relation1]: true,
    [relation2]: {
      include: { [nested]: true }
    }
  }
});

// Update
await prisma.[entity].update({
  where: { id },
  data: { name: 'Updated' }
});

// Soft delete
await prisma.[entity].update({
  where: { id },
  data: { deletedAt: new Date() }
});

// List with filters
await prisma.[entity].findMany({
  where: {
    [field]: { contains: 'search' },
    deletedAt: null
  },
  orderBy: { createdAt: 'desc' },
  skip: (page - 1) * limit,
  take: limit
});
```

### React Query Patterns

```typescript
// useQuery hook
export function use[Entities]([params]) {
  return useQuery({
    queryKey: ['[entities]', [params]],
    queryFn: () => apiClient.get('/[entities]', { params: [params] }),
    staleTime: 5 * 60 * 1000  // 5 minutes
  });
}

// useMutation hook
export function useCreate[Entity]() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: Create[Entity]Dto) =>
      apiClient.post('/[entities]', data),
    onSuccess: () => {
      queryClient.invalidateQueries(['[entities]']);
      toast.success('[Entity] created');
    },
    onError: (error) => {
      toast.error(error.message);
    }
  });
}
```

---

## Questions & Decisions Log

**[Date]:** [Question asked]
- **Decision:** [What we decided]
- **Reason:** [Why]

**[Date]:** [Another question]
- **Decision:** [What we decided]
- **Reason:** [Why]

---

**Last Updated:** [Date]
**Next Review:** When implementation starts
