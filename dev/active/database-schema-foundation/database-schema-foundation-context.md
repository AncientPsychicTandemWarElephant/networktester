# Database Schema Foundation - Technical Context

## Problem Statement

FMEA Studio requires a relational database schema that accurately models real-world engineering component hierarchies and failure analysis workflows. The schema must support:

1. **Hierarchical Components**: Systems contain subsystems, subsystems contain components, components contain parts (unlimited depth)
2. **Many-to-Many Relationships**: One component can have multiple failure modes, one failure mode can affect multiple components
3. **FMEA Methodology**: Industry-standard Severity × Occurrence × Detection = RPN calculation
4. **5M Root Cause Analysis**: Categorize root causes by Man, Machine, Method, Material, Measurement, Environment
5. **Commissioning Workflow**: Track verification status (not started → in progress → verified/failed)
6. **Data Integrity**: Foreign key constraints, unique constraints, cascade rules

The schema forms the foundation for all backend services, API routes, and frontend components. It must be performant, maintainable, and extensible.

## Technical Approach

**Database:** PostgreSQL 15+ (chosen for robust JSON support, CTEs, full-text search in future phases)

**ORM:** Prisma 5.x (type-safe queries, automatic migrations, client generation)

**Schema Design Principles:**
- **Normalized:** Third normal form (3NF) to minimize data redundancy
- **Self-Referencing Hierarchy:** Component.parent_id references Component.id for tree structure
- **Junction Table Pattern:** CauseEffectLink for many-to-many relationships
- **Enum Type Safety:** Database enums for controlled vocabularies
- **Timestamp Tracking:** created_at, updated_at on all tables for audit trail
- **Soft Deletes (Future):** Phase 8.0 will add deleted_at for data recovery

**Performance Strategy:**
- Indexes on all foreign keys (automatic with Prisma @relation)
- Indexes on frequently queried fields (type, status, rpn)
- Composite unique index on CauseEffectLink [component_id, cause_effect_id]
- Order indexes on sort_order for sibling ordering

## Data Models

### Prisma Schema (Simplified)

```prisma
// Component Hierarchy
model Component {
  id                  Int                 @id @default(autoincrement())
  name                String              @db.VarChar(200)
  type                ComponentType
  parent_id           Int?
  verification_status VerificationStatus  @default(NOT_STARTED)
  sort_order          Int                 @default(0)
  created_at          DateTime            @default(now())
  updated_at          DateTime            @updatedAt

  // Self-referencing relationship
  parent              Component?          @relation("ComponentHierarchy", fields: [parent_id], references: [id], onDelete: Cascade)
  children            Component[]         @relation("ComponentHierarchy")

  // Many-to-many with CauseEffect
  causeEffectLinks    CauseEffectLink[]

  @@index([parent_id])
  @@index([type])
  @@index([verification_status])
  @@index([sort_order])
}

// Failure Modes and Root Causes
model CauseEffect {
  id                  Int                 @id @default(autoincrement())
  type                CauseType
  description         String              @db.VarChar(500)
  category5m          Category5M?
  severity            Int?                @db.SmallInt
  occurrence          Int?                @db.SmallInt
  detection           Int?                @db.SmallInt
  rpn                 Int?                @db.SmallInt
  mitigation_actions  String?             @db.Text
  created_at          DateTime            @default(now())
  updated_at          DateTime            @updatedAt

  // Many-to-many with Component
  componentLinks      CauseEffectLink[]

  @@index([type])
  @@index([category5m])
  @@index([rpn])
}

// Junction Table
model CauseEffectLink {
  id                Int         @id @default(autoincrement())
  component_id      Int
  cause_effect_id   Int
  created_at        DateTime    @default(now())

  component         Component   @relation(fields: [component_id], references: [id], onDelete: Cascade)
  causeEffect       CauseEffect @relation(fields: [cause_effect_id], references: [id], onDelete: Cascade)

  @@unique([component_id, cause_effect_id])
  @@index([component_id])
  @@index([cause_effect_id])
}

// Enums
enum ComponentType {
  SYSTEM
  SUBSYSTEM
  COMPONENT
  PART
}

enum CauseType {
  FAILURE_MODE
  ROOT_CAUSE
}

enum Category5M {
  MAN
  MACHINE
  METHOD
  MATERIAL
  MEASUREMENT
  ENVIRONMENT
}

enum VerificationStatus {
  NOT_STARTED
  IN_PROGRESS
  VERIFIED
  FAILED
}
```

## API Endpoints

**Note:** No direct API endpoints in this feature. Database schema is accessed via:
- `/api/components/*` (Phase 5-6, Agent 5)
- `/api/cause-effects/*` (Phase 5-6, Agent 5)

Database client exposed via singleton:
```typescript
import { db } from './db';

// Usage in services
const components = await db.component.findMany();
```

## Dependencies

### External Dependencies
- PostgreSQL 15+ (database server)
- Prisma 5.x (ORM)
- Node.js 18+ (runtime)
- TypeScript 5.3+ (type safety)

### Internal Dependencies
**Depends on:** None (foundational feature)

**Used by:**
- `@fmeastudio/shared` package (type definitions mirror schema)
- Backend services layer (ComponentsService, CauseEffectService)
- All API routes (read/write via Prisma Client)
- Validation schemas (Yup validators reference enum values)
- Frontend React Query hooks (fetch data from API)

## Integration Points

### 1. Prisma Client Generation
```bash
cd packages/backend
npx prisma generate
# Generates @prisma/client with TypeScript types
```

### 2. Seed Data for Development
```bash
cd packages/backend
npx prisma db seed
# Loads SpaceX Robot Assembly scenario
```

### 3. Service Layer Integration
```typescript
// packages/backend/src/services/ComponentsService.ts
import { db } from '../db';

export class ComponentsService {
  async getHierarchy(): Promise<ComponentNode[]> {
    const components = await db.component.findMany({
      where: { parent_id: null },
      include: {
        children: {
          include: { children: true }
        }
      }
    });
    return components;
  }
}
```

### 4. Type Sharing with Frontend
```typescript
// packages/shared/src/types/component.types.ts
export enum ComponentType {
  SYSTEM = 'SYSTEM',
  SUBSYSTEM = 'SUBSYSTEM',
  COMPONENT = 'COMPONENT',
  PART = 'PART'
}

// Frontend components use shared types
import { ComponentType } from '@fmeastudio/shared';
```

## Architecture Decisions

### Decision 1: Self-Referencing Hierarchy vs Closure Table
**Choice:** Self-referencing (parent_id)
**Rationale:**
- Simpler schema (1 table vs 2)
- Adequate performance for typical FMEA hierarchies (< 100 nodes)
- Easier to understand and maintain
- Prisma has good support for recursive queries

**Trade-off:** Recursive queries for deep hierarchies can be expensive. Mitigated by:
- Service layer enforces max depth of 10 levels
- Use PostgreSQL CTEs (Common Table Expressions) for efficiency
- Future: Add closure table if performance becomes an issue

### Decision 2: Single CauseEffect Table vs Separate Tables
**Choice:** Single table with `type` enum (FAILURE_MODE | ROOT_CAUSE)
**Rationale:**
- Both share common fields (description, timestamps)
- Conditional validation handled in service layer
- Simpler queries (no UNIONs)
- Easier to link via CauseEffectLink

**Trade-off:** Some fields (severity, occurrence, detection) only apply to FAILURE_MODE. Mitigated by:
- Nullable fields for conditional attributes
- Service layer validates required fields based on type
- Frontend forms hide/show fields based on type

### Decision 3: RPN Calculation (Computed vs Stored)
**Choice:** Stored value (calculated in service layer, saved to database)
**Rationale:**
- Fast queries (no need to compute on every read)
- Enables sorting/filtering by RPN
- Supports RPN history tracking (Phase 8.0)

**Trade-off:** RPN can become stale if S/O/D updated directly in database. Mitigated by:
- Service layer always recalculates RPN on update
- API routes enforce service layer usage (no direct Prisma calls from routes)
- Future: Database triggers to auto-update RPN

### Decision 4: Cascade Deletes vs Soft Deletes
**Choice:** Cascade deletes (Phase 1-7), soft deletes added in Phase 8.0
**Rationale:**
- Simpler initial implementation
- Referential integrity enforced by database
- No orphaned records

**Phase 8.0 Enhancement:** Added `deleted_at` timestamp for data recovery

### Decision 5: Enums vs String Constants
**Choice:** Database enums
**Rationale:**
- Type safety at database level
- Prevents invalid values (e.g., "SYSTM" typo)
- Better query performance (enums are integers internally)
- Prisma generates TypeScript enums automatically

**Trade-off:** Schema migration required to add new enum values. Acceptable for controlled vocabularies like ComponentType.

## Performance Considerations

**Indexes:**
- All foreign keys indexed automatically by Prisma
- Additional indexes on frequently queried fields (type, status, rpn)
- Composite unique index prevents duplicate links

**Query Optimization:**
- Prisma's `include` for eager loading (prevents N+1 queries)
- `select` for field filtering (reduce data transfer)
- Pagination added in API routes (Phase 6)

**Connection Pooling:**
- Prisma manages connection pool (default 10 connections)
- Configurable via `DATABASE_URL` connection string

**Future Optimizations (Post-Phase 13):**
- Materialized views for complex aggregations
- Redis caching for read-heavy operations
- Database partitioning for large datasets (>10k components)

## Testing Strategy

**Unit Tests:**
- Prisma Client mocked in service layer tests
- Validates query parameters and return types

**Integration Tests:**
- Real database queries against test database
- Seed data loaded before each test suite
- Transaction rollback after each test

**E2E Tests:**
- Full API workflow tests (create component → link to failure → verify RPN)
- Playwright tests interact with real database

**Coverage Target:** 85%+ (achieved via service layer tests)

## Migration History

**Initial Migration:** `20251105_add_cause_effect_tables`
- Creates all 3 tables (Component, CauseEffect, CauseEffectLink)
- Creates 4 enums
- Creates 12 indexes
- No data migration (new database)

**Rollback:** `prisma migrate reset` (development only)

## Files

### Schema Definition
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/prisma/schema.prisma`

### Database Client
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/db.ts`

### Seed Data
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/prisma/seed.ts`

### Migrations
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/prisma/migrations/20251105_add_cause_effect_tables/`

### Environment Config
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/.env`
  ```
  DATABASE_URL="postgresql://fmeastudio_user:password@localhost:5432/fmeastudio?schema=public"
  ```

## Last Updated
2025-11-09 (retroactive documentation from Phase 5-6 completion summary)
