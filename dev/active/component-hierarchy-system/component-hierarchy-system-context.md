# Component Hierarchy System - Technical Context

## Problem Statement

Real-world engineering systems are inherently hierarchical. A spacecraft contains systems (propulsion, avionics, thermal), each system contains subsystems (engine, fuel delivery, cooling), each subsystem contains components (pump, valve, sensor), and components contain parts (seal, bearing, connector).

FMEA analysis requires this hierarchy to:
1. **Organize complexity** - Break down systems into manageable pieces
2. **Track relationships** - Understand how failures propagate through levels
3. **Enable navigation** - Move from high-level system view to specific part details
4. **Support verification** - Track commissioning status at each level
5. **Facilitate reporting** - Roll up risk metrics by subsystem/system

The component hierarchy system must handle:
- **Arbitrary depth** - Some systems have 3 levels, others have 8+
- **Dynamic restructuring** - Components move between parents during design changes
- **Integrity constraints** - Prevent orphans, circular references, invalid moves
- **Performance** - Efficiently query full trees with 1000+ components
- **Atomicity** - Multi-component operations succeed or fail together

## Technical Approach

**Architecture Pattern:** Service Layer + Repository Pattern
- **Service Layer** (ComponentsService) - Business logic, validation, transactions
- **Repository** (Prisma Client) - Data access, queries
- **DTO Layer** - Input/output validation
- **Error Handling** - Custom error classes with HTTP status codes

**Self-Referencing Foreign Key:**
```sql
Component.parent_id → Component.id (nullable)
```
- Root components have `parent_id = null`
- Child components reference their parent
- Enables recursive queries via SQL CTEs or ORM includes

**Tree Operations:**
- **Top-Down Queries** (getHierarchy): Start at roots, include children recursively
- **Bottom-Up Queries** (getAncestors): Follow parent_id chain to root
- **Subtree Queries** (getSubtree): Start at arbitrary node, include descendants

**Validation Strategy:**
- **Existence Checks** - Parent must exist before assigning
- **Circular Reference Detection** - Walk ancestor chain, check for cycles
- **Depth Limits** - Prevent trees deeper than 10 levels
- **Orphan Prevention** - Block delete if component has children (optional)

**Transaction Support:**
- Use Prisma `$transaction` for multi-step operations
- Rollback on any error (all-or-nothing)
- Example: Move component + reorder siblings in one transaction

## Data Models

### Component Model (from F-001)
```prisma
model Component {
  id                  Int                 @id @default(autoincrement())
  name                String              @db.VarChar(200)
  type                ComponentType
  parent_id           Int?
  verification_status VerificationStatus  @default(NOT_STARTED)
  sort_order          Int                 @default(0)
  created_at          DateTime            @default(now())
  updated_at          DateTime            @updatedAt

  parent              Component?          @relation("ComponentHierarchy", fields: [parent_id], references: [id], onDelete: Cascade)
  children            Component[]         @relation("ComponentHierarchy")
  causeEffectLinks    CauseEffectLink[]

  @@index([parent_id])
  @@index([type])
  @@index([sort_order])
}
```

### ComponentNode (Tree Structure)
```typescript
interface ComponentNode {
  id: number;
  name: string;
  type: ComponentType;
  verification_status: VerificationStatus;
  children: ComponentNode[];  // Recursively nested
  depth: number;              // Calculated
  hasChildren: boolean;       // Computed
}
```

## API Endpoints

### Component CRUD

**GET /api/components**
```typescript
// List all components with optional filters
Query Params:
  - parent_id?: number      // Filter by parent (null = root components)
  - type?: ComponentType    // Filter by type

Response: 200 OK
[
  {
    id: 1,
    name: "Robot Assembly System",
    type: "SYSTEM",
    parent_id: null,
    verification_status: "NOT_STARTED",
    sort_order: 0,
    created_at: "2025-11-05T...",
    updated_at: "2025-11-05T..."
  },
  ...
]
```

**GET /api/components/hierarchy**
```typescript
// Get full tree structure
Response: 200 OK
[
  {
    id: 1,
    name: "Robot Assembly System",
    type: "SYSTEM",
    verification_status: "NOT_STARTED",
    children: [
      {
        id: 2,
        name: "Mechanical Subsystem",
        type: "SUBSYSTEM",
        children: [...]
      }
    ]
  }
]
```

**GET /api/components/:id**
```typescript
// Get single component with immediate children
Response: 200 OK
{
  id: 2,
  name: "Mechanical Subsystem",
  type: "SUBSYSTEM",
  parent_id: 1,
  verification_status: "IN_PROGRESS",
  children: [
    { id: 5, name: "Arm Assembly", ... },
    { id: 6, name: "Base Platform", ... }
  ]
}

Response: 404 Not Found
{ error: "Component with id 999 not found" }
```

**POST /api/components**
```typescript
// Create new component
Request Body:
{
  name: "New Component",
  type: "COMPONENT",
  parent_id: 2,                  // Optional
  verification_status: "NOT_STARTED"  // Optional
}

Response: 201 Created
{ id: 15, name: "New Component", ... }

Response: 400 Bad Request (validation error)
{ error: "name is required" }

Response: 404 Not Found (parent doesn't exist)
{ error: "Parent component with id 999 not found" }

Response: 400 Bad Request (max depth exceeded)
{ error: "Cannot create component: max depth of 10 exceeded" }
```

**PUT /api/components/:id**
```typescript
// Update component (can move to new parent)
Request Body:
{
  name?: "Updated Name",
  type?: "PART",
  parent_id?: 5,              // Move to new parent
  verification_status?: "VERIFIED"
}

Response: 200 OK
{ id: 10, name: "Updated Name", parent_id: 5, ... }

Response: 409 Conflict (circular reference)
{ error: "Cannot move component: would create circular reference" }

Response: 404 Not Found
{ error: "Component with id 999 not found" }
```

**DELETE /api/components/:id**
```typescript
// Delete component (cascade deletes children)
Response: 204 No Content

Response: 404 Not Found
{ error: "Component with id 999 not found" }

Response: 409 Conflict (has children, cascade not allowed)
{ error: "Cannot delete component: has 3 children" }
```

**PUT /api/components/:id/reorder**
```typescript
// Reorder children (updates sort_order)
Request Body:
{
  childIds: [5, 7, 6]  // New order for children
}

Response: 204 No Content

Response: 400 Bad Request
{ error: "Invalid child IDs" }
```

## Dependencies

### External Dependencies
- Prisma Client (database queries)
- Express (API routes)
- Yup (validation)

### Internal Dependencies

**Depends on:**
- Database Schema Foundation (F-001) - Component model
- TypeScript Types (Wave 1, Agent 2) - DTO interfaces
- Error classes (ServiceError, NotFoundError, etc.)

**Used by:**
- Commissioning Matrix UI (F-005) - Displays hierarchy
- Cause & Effect Matrix (Phase 8) - Links components to failures
- Risk Assessment Dashboard (Phase 9) - Aggregates risk by component
- User Stories (Phase 10) - Links stories to components
- All frontend pages that need component selection

## Integration Points

### 1. Service Layer Usage
```typescript
import { ComponentsService } from './services/ComponentsService';

const service = new ComponentsService(db);

// Get full hierarchy
const tree = await service.getHierarchy();

// Create component with validation
const newComponent = await service.create({
  name: "New Subsystem",
  type: "SUBSYSTEM",
  parent_id: 1
});

// Move component (validates circular references)
await service.update(5, { parent_id: 3 });
```

### 2. API Route Registration
```typescript
// packages/backend/src/index.ts
import componentsRoutes from './routes/components.routes';

app.use('/api/components', componentsRoutes);
```

### 3. Frontend Integration
```typescript
// React Query hook
import { useQuery } from 'react-query';

function useComponentHierarchy() {
  return useQuery('componentHierarchy', async () => {
    const response = await fetch('/api/components/hierarchy');
    return response.json();
  });
}

// Usage in component
function ComponentTree() {
  const { data: tree, isLoading } = useComponentHierarchy();

  if (isLoading) return <Spinner />;

  return <TreeView data={tree} />;
}
```

## Architecture Decisions

### Decision 1: Service Layer vs Direct Prisma Calls
**Choice:** Service layer (ComponentsService)
**Rationale:**
- Centralizes business logic (circular reference detection, depth validation)
- Enables transaction support across operations
- Simplifies testing (mock service, not Prisma)
- Consistent error handling

**Alternative:** Routes call Prisma directly
**Rejected:** Duplicates validation logic, no transaction support

### Decision 2: Cascade Delete vs Orphan Prevention
**Choice:** Both modes supported (flag in delete method)
**Rationale:**
- Default: Cascade delete (removes all descendants)
- Optional: Block delete if children exist (orphan prevention)
- User chooses mode via API parameter

**Implementation:**
```typescript
async delete(id: number, cascade: boolean = true): Promise<void> {
  if (!cascade) {
    const childCount = await db.component.count({ where: { parent_id: id } });
    if (childCount > 0) {
      throw new ConflictError(`Cannot delete: component has ${childCount} children`);
    }
  }
  // Prisma cascade deletes automatically if cascade=true
  await db.component.delete({ where: { id } });
}
```

### Decision 3: Max Depth Limit (10 levels)
**Choice:** Enforce 10-level limit
**Rationale:**
- Prevents performance issues (recursive queries)
- Prevents UI display issues (deeply nested trees)
- Real-world FMEA hierarchies rarely exceed 7 levels

**Validation:**
```typescript
private async enforceMaxDepth(parentId: number | null, maxDepth: number = 10): Promise<void> {
  if (!parentId) return; // Root component, depth = 0

  let currentDepth = 1;
  let currentId = parentId;

  while (currentId !== null) {
    const parent = await db.component.findUnique({ where: { id: currentId } });
    if (!parent) break;
    currentId = parent.parent_id;
    currentDepth++;

    if (currentDepth >= maxDepth) {
      throw new ValidationError(`Max depth of ${maxDepth} levels exceeded`);
    }
  }
}
```

### Decision 4: Circular Reference Detection Algorithm
**Choice:** Walk ancestor chain, check for target component
**Rationale:**
- Simple to implement
- Guaranteed to detect cycles
- Performance acceptable for typical hierarchies

**Algorithm:**
```typescript
private async detectCircularReference(componentId: number, newParentId: number): Promise<boolean> {
  if (componentId === newParentId) return true; // Self-reference

  let currentId = newParentId;
  while (currentId !== null) {
    if (currentId === componentId) return true; // Found cycle
    const parent = await db.component.findUnique({ where: { id: currentId } });
    if (!parent) break;
    currentId = parent.parent_id;
  }
  return false;
}
```

**Complexity:** O(d) where d = depth (typically < 10)

### Decision 5: Sort Order for Siblings
**Choice:** Integer sort_order field (0-based)
**Rationale:**
- Enables drag-and-drop reordering in UI
- Supports arbitrary ordering (not alphabetical)
- Simple to update (batch update sort_order)

**Reorder Implementation:**
```typescript
async reorderChildren(parentId: number | null, childIds: number[]): Promise<void> {
  await db.$transaction(
    childIds.map((childId, index) =>
      db.component.update({
        where: { id: childId },
        data: { sort_order: index }
      })
    )
  );
}
```

## Performance Considerations

**Hierarchy Queries:**
- Use Prisma `include` to eager-load children (prevents N+1 queries)
- Limit depth to avoid loading entire tree unnecessarily
- Cache full hierarchy in React Query (30-second stale time)

**Circular Reference Detection:**
- O(d) complexity where d = depth (typically < 10)
- Future optimization: Maintain ancestor cache in database

**Transaction Overhead:**
- Minimal for single-row operations
- Justified for multi-step operations (move + reorder)

**Index Usage:**
- `parent_id` index enables fast child lookups
- `type` index enables fast filtering
- `sort_order` index enables fast sibling ordering

## Testing Strategy

**Unit Tests (62 tests):**
- ComponentsService.listComponents (5 tests)
- ComponentsService.getById (3 tests)
- ComponentsService.create (8 tests)
- ComponentsService.update (10 tests)
- ComponentsService.delete (6 tests)
- ComponentsService.getHierarchy (5 tests)
- ComponentsService.getSubtree (4 tests)
- ComponentsService.getAncestors (4 tests)
- ComponentsService.getDescendants (4 tests)
- ComponentsService.reorderChildren (5 tests)
- Validation helpers (8 tests)

**Integration Tests (32 tests):**
- API routes (all HTTP methods)
- Error responses (400, 404, 409, 500)
- Validation errors
- Cascade deletes

**E2E Tests:**
- Full workflow (create hierarchy → move components → reorder → delete)
- Covered by Wave 4, Agent 9

**Coverage:** 81.15% lines, 79.47% statements (exceeded 80% target)

## Files

### Service Layer
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/services/ComponentsService.ts`

### API Routes
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/routes/components.routes.ts`

### Error Classes
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/errors/ServiceError.ts`

### Tests
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/__tests__/ComponentsService.test.ts`
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/__tests__/components.routes.test.ts`

## Last Updated
2025-11-09 (retroactive documentation from Phase 5-6 completion summary)
