# Component Hierarchy System - Implementation Tasks

## Backend Tasks

### Service Layer Implementation
- [x] Create `ComponentsService.ts` in `packages/backend/src/services/`
- [x] Implement constructor with Prisma Client injection
- [x] Implement `listComponents(filters?)` method
  - [x] Support parent_id filter (null = roots only)
  - [x] Support type filter
  - [x] Order by sort_order ascending
- [x] Implement `getById(id)` method
  - [x] Include immediate children
  - [x] Include parent reference
  - [x] Throw NotFoundError if not exists
- [x] Implement `create(dto)` method
  - [x] Validate parent exists (if parent_id provided)
  - [x] Validate max depth not exceeded
  - [x] Set default verification_status = NOT_STARTED
  - [x] Set default sort_order = max(siblings) + 1
  - [x] Return created component
- [x] Implement `update(id, dto)` method
  - [x] Validate component exists
  - [x] Validate new parent exists (if parent_id changed)
  - [x] Detect circular reference (if parent_id changed)
  - [x] Validate max depth (if parent_id changed)
  - [x] Update fields
  - [x] Return updated component
- [x] Implement `delete(id, cascade?)` method
  - [x] Validate component exists
  - [x] If cascade=false, check for children and throw ConflictError
  - [x] If cascade=true, delete recursively (Prisma handles via onDelete: Cascade)
  - [x] Return void
- [x] Implement `getHierarchy()` method
  - [x] Query all root components (parent_id = null)
  - [x] Include children recursively (use Prisma nested includes)
  - [x] Order by sort_order
  - [x] Return ComponentNode[] tree structure
- [x] Implement `getSubtree(id)` method
  - [x] Validate component exists
  - [x] Query component with recursive children
  - [x] Return ComponentNode tree
- [x] Implement `getAncestors(id)` method
  - [x] Validate component exists
  - [x] Walk parent_id chain to root
  - [x] Return Component[] array (bottom to top)
- [x] Implement `getDescendants(id)` method
  - [x] Validate component exists
  - [x] Query all children recursively
  - [x] Return flat Component[] array
- [x] Implement `reorderChildren(parentId, childIds)` method
  - [x] Validate all childIds belong to same parent
  - [x] Update sort_order for each child (0-based index)
  - [x] Use transaction for atomicity
  - [x] Return void

### Validation Helpers
- [x] Implement `validateParent(parentId)` private method
  - [x] Query parent component
  - [x] Throw NotFoundError if not exists
- [x] Implement `detectCircularReference(componentId, newParentId)` private method
  - [x] Check if componentId === newParentId (self-reference)
  - [x] Walk ancestor chain of newParentId
  - [x] If componentId found in chain, return true
  - [x] Otherwise return false
- [x] Implement `getDepth(componentId)` private method
  - [x] Walk parent_id chain counting steps
  - [x] Return depth (0 for root components)
- [x] Implement `enforceMaxDepth(parentId, maxDepth=10)` private method
  - [x] Calculate depth of parent
  - [x] If depth + 1 >= maxDepth, throw ValidationError

### Error Classes
- [x] Create `packages/backend/src/errors/ServiceError.ts`
- [x] Implement `ServiceError` base class (extends Error)
- [x] Implement `NotFoundError(entity, id)` class
  - [x] Sets statusCode = 404
  - [x] Sets message = "{entity} with id {id} not found"
- [x] Implement `ValidationError(message)` class
  - [x] Sets statusCode = 400
- [x] Implement `ConflictError(message)` class
  - [x] Sets statusCode = 409

## API Routes Implementation

### Routes File
- [x] Create `packages/backend/src/routes/components.routes.ts`
- [x] Import Express Router
- [x] Import ComponentsService
- [x] Import validation middleware
- [x] Create router instance

### Endpoints
- [x] GET `/api/components`
  - [x] Extract query params (parent_id, type)
  - [x] Call service.listComponents(filters)
  - [x] Return 200 OK with array
  - [x] Handle errors (500 Internal Server Error)
- [x] GET `/api/components/hierarchy`
  - [x] Call service.getHierarchy()
  - [x] Return 200 OK with tree
  - [x] Handle errors
- [x] GET `/api/components/:id`
  - [x] Extract id from params
  - [x] Call service.getById(id)
  - [x] Return 200 OK with component
  - [x] Handle NotFoundError → 404
  - [x] Handle other errors → 500
- [x] POST `/api/components`
  - [x] Validate request body (Yup schema)
  - [x] Call service.create(dto)
  - [x] Return 201 Created with component
  - [x] Handle ValidationError → 400
  - [x] Handle NotFoundError → 404 (parent not found)
  - [x] Handle other errors → 500
- [x] PUT `/api/components/:id`
  - [x] Extract id from params
  - [x] Validate request body (Yup schema)
  - [x] Call service.update(id, dto)
  - [x] Return 200 OK with updated component
  - [x] Handle ValidationError → 400
  - [x] Handle NotFoundError → 404
  - [x] Handle ConflictError → 409 (circular reference)
  - [x] Handle other errors → 500
- [x] DELETE `/api/components/:id`
  - [x] Extract id from params
  - [x] Extract cascade query param (default true)
  - [x] Call service.delete(id, cascade)
  - [x] Return 204 No Content
  - [x] Handle NotFoundError → 404
  - [x] Handle ConflictError → 409 (has children)
  - [x] Handle other errors → 500
- [x] PUT `/api/components/:id/reorder`
  - [x] Extract id from params (parent_id or null for roots)
  - [x] Validate request body (array of childIds)
  - [x] Call service.reorderChildren(id, childIds)
  - [x] Return 204 No Content
  - [x] Handle ValidationError → 400
  - [x] Handle NotFoundError → 404
  - [x] Handle other errors → 500

### Middleware Integration
- [x] Register error handling middleware
- [x] Register validation middleware
- [x] Export router
- [x] Register in `packages/backend/src/index.ts`

## Testing Tasks

### Unit Tests (ComponentsService)
- [x] Create `packages/backend/src/__tests__/ComponentsService.test.ts`
- [x] Setup: Mock Prisma Client, create service instance
- [x] Test `listComponents()`
  - [x] Returns all components when no filters
  - [x] Filters by parent_id correctly
  - [x] Filters by type correctly
  - [x] Orders by sort_order
  - [x] Returns empty array when no results
- [x] Test `getById()`
  - [x] Returns component when exists
  - [x] Includes children
  - [x] Throws NotFoundError when not exists
- [x] Test `create()`
  - [x] Creates component with valid data
  - [x] Creates root component (parent_id = null)
  - [x] Creates child component with valid parent
  - [x] Throws NotFoundError when parent doesn't exist
  - [x] Throws ValidationError when max depth exceeded
  - [x] Sets default verification_status
  - [x] Sets correct sort_order
- [x] Test `update()`
  - [x] Updates component fields
  - [x] Allows moving to new parent
  - [x] Throws ConflictError on circular reference
  - [x] Throws ValidationError on max depth exceeded
  - [x] Throws NotFoundError when component doesn't exist
  - [x] Throws NotFoundError when new parent doesn't exist
- [x] Test `delete()`
  - [x] Deletes component with cascade=true
  - [x] Deletes all descendants with cascade=true
  - [x] Throws ConflictError with cascade=false and has children
  - [x] Allows delete with cascade=false and no children
  - [x] Throws NotFoundError when component doesn't exist
- [x] Test `getHierarchy()`
  - [x] Returns full tree structure
  - [x] Nests children correctly
  - [x] Orders by sort_order
  - [x] Returns empty array when no components
- [x] Test `getSubtree()`
  - [x] Returns subtree rooted at component
  - [x] Includes all descendants
  - [x] Throws NotFoundError when component doesn't exist
- [x] Test `getAncestors()`
  - [x] Returns path to root
  - [x] Returns empty array for root components
  - [x] Orders from child to root
  - [x] Throws NotFoundError when component doesn't exist
- [x] Test `getDescendants()`
  - [x] Returns all descendants (flat array)
  - [x] Returns empty array for leaf components
  - [x] Throws NotFoundError when component doesn't exist
- [x] Test `reorderChildren()`
  - [x] Updates sort_order correctly
  - [x] Uses transaction (rollback on error)
  - [x] Throws ValidationError on invalid childIds
  - [x] Throws NotFoundError when parent doesn't exist
- [x] Test validation helpers
  - [x] `detectCircularReference()` detects self-reference
  - [x] `detectCircularReference()` detects ancestor reference
  - [x] `detectCircularReference()` allows valid moves
  - [x] `getDepth()` calculates depth correctly
  - [x] `enforceMaxDepth()` allows valid depths
  - [x] `enforceMaxDepth()` blocks depths > 10

### Integration Tests (API Routes)
- [x] Create `packages/backend/src/__tests__/components.routes.test.ts`
- [x] Setup: Start test server, seed test database
- [x] Test GET `/api/components`
  - [x] Returns 200 OK with components
  - [x] Filters by parent_id
  - [x] Filters by type
- [x] Test GET `/api/components/hierarchy`
  - [x] Returns 200 OK with tree structure
- [x] Test GET `/api/components/:id`
  - [x] Returns 200 OK with component
  - [x] Returns 404 Not Found for invalid id
- [x] Test POST `/api/components`
  - [x] Returns 201 Created with valid data
  - [x] Returns 400 Bad Request on validation error
  - [x] Returns 404 Not Found on invalid parent_id
- [x] Test PUT `/api/components/:id`
  - [x] Returns 200 OK on successful update
  - [x] Returns 404 Not Found for invalid id
  - [x] Returns 409 Conflict on circular reference
  - [x] Returns 400 Bad Request on validation error
- [x] Test DELETE `/api/components/:id`
  - [x] Returns 204 No Content on successful delete
  - [x] Returns 404 Not Found for invalid id
  - [x] Returns 409 Conflict when has children (cascade=false)
- [x] Test PUT `/api/components/:id/reorder`
  - [x] Returns 204 No Content on successful reorder
  - [x] Returns 400 Bad Request on invalid childIds
  - [x] Returns 404 Not Found for invalid parent id

### E2E Tests
- [x] Covered by Wave 4, Agent 9 (frontend E2E tests)

## Documentation Tasks

- [x] Add JSDoc comments to all service methods
- [x] Document error handling patterns
- [x] Document transaction usage
- [x] Create API reference documentation
- [x] Update CLAUDE.md with component hierarchy details

## Next Steps

1. **Cause & Effect Data Model (F-003):** Link components to failure modes
2. **Backend Services Layer (F-004):** CauseEffectService with FMEA calculations
3. **Commissioning Matrix UI (F-005):** Display hierarchy in frontend grid

## Blockers

None remaining

## Notes

### Circular Reference Detection Example
```typescript
// Component 1 → 2 → 3
// Trying to move 1 under 3 (would create: 3 → 1 → 2 → 3 cycle)

const isCircular = await service.detectCircularReference(1, 3);
// Returns true (1 is ancestor of 3)

// Validation blocks the move:
throw new ConflictError("Cannot move component: would create circular reference");
```

### Max Depth Enforcement Example
```typescript
// Hierarchy: System (0) → Subsystem (1) → Component (2) → Part (3)
// Trying to add another level under Part (would be depth 4)
// Max depth = 10, so this is allowed

// But if hierarchy is already 10 levels deep:
// System (0) → ... → Part (9)
// Trying to add another level (would be depth 10)
// Validation blocks:
throw new ValidationError("Max depth of 10 levels exceeded");
```

### Transaction Usage Example
```typescript
// Reorder children atomically
await db.$transaction([
  db.component.update({ where: { id: 5 }, data: { sort_order: 0 } }),
  db.component.update({ where: { id: 7 }, data: { sort_order: 1 } }),
  db.component.update({ where: { id: 6 }, data: { sort_order: 2 } }),
]);
// All updates succeed or all fail (no partial reorders)
```

### Performance Optimization Notes
- Prisma `include` prevents N+1 queries (eager loading)
- Limit tree depth to avoid loading too much data
- Index on parent_id speeds up hierarchy queries
- Consider caching full hierarchy (changes infrequently)

### Future Enhancements (Phase 8.0)
- Add soft deletes (deleted_at timestamp)
- Add optimistic locking (version field)
- Add audit log (track who changed what)
- Materialized path for faster ancestor queries
- Closure table for complex tree operations

## Last Updated
2025-11-09 (retroactive documentation)
