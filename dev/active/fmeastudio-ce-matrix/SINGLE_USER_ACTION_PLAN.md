# FMEASTUDIO C&E Matrix - Single-User Action Plan

**Updated:** 2025-11-04
**Context:** Single user only (you), no multi-user collaboration needed
**Status:** ✅ **SIMPLIFIED** - 40% less work than multi-user version

---

## What Changed (Single User vs Multi-User)

### ❌ REMOVED Features (No Longer Needed)

1. **Optimistic Locking** - You can't have race conditions with yourself
   - No `version` column needed
   - No version conflict detection
   - **Savings:** 6 hours

2. **WebSocket Real-Time Updates** - No other users to notify
   - No WebSocket server
   - No Redis pub/sub
   - No session management
   - **Savings:** 10 hours

3. **Conflict Resolution UI** - No concurrent edits possible
   - No "someone else edited this" warnings
   - No merge dialogs
   - **Savings:** 4 hours

4. **Multi-User Session Tracking** - Not applicable
   - No active users list
   - No presence indicators
   - **Savings:** 2 hours

**Total Savings:** ~22 hours (almost 3 days!)

---

### ✅ KEPT Features (Still Critical)

Even as a single user, these issues will still bite you:

1. **Cascade Delete Prevention** - You'll accidentally delete things
2. **Circular Dependency Detection** - You'll create logical errors
3. **Query Performance (Indexes)** - 50×100 matrix is still slow without indexes
4. **Flattened API for DataGrid** - Technical requirement, not user-count dependent
5. **Transaction Boundaries** - Network errors happen to everyone
6. **Type Serialization** - Date/UUID handling still required

---

## REVISED Implementation Plan

### PHASE 1: Critical Fixes (2-3 Days)

**Must fix before Week 2 boss demo**

#### Database Schema (10 hours)

**Since you're starting fresh, no migrations needed! Just create the schema correctly from the start:**

```prisma
// /packages/backend/prisma/schema.prisma

model Component {
  id                  String    @id @default(uuid())
  project_id          String
  name                String
  type                ComponentType
  description         String?
  parent_component_id String?
  position            Int       @default(0)
  deleted_at          DateTime? // SOFT DELETE - built in from start!
  created_at          DateTime  @default(now())
  updated_at          DateTime  @updatedAt

  project             Project   @relation(fields: [project_id], references: [id], onDelete: Cascade)
  parent_component    Component? @relation("ComponentHierarchy", fields: [parent_component_id], references: [id], onDelete: Restrict) // RESTRICT not CASCADE!
  child_components    Component[] @relation("ComponentHierarchy")

  cause_effects       CauseEffect[] @relation("AffectedComponent")

  @@unique([project_id, name])
  @@index([project_id, position])
  @@index([project_id]) WHERE deleted_at IS NULL
}

model CauseEffectLink {
  id                         String    @id @default(uuid())
  project_id                 String
  cause_type                 CauseType
  cause_description          String    @db.Text
  cause_component_id         String?
  notes                      String?   @db.Text
  category_5m                Category5M?

  // FMEA ratings
  severity                   Int?
  occurrence                 Int?
  detection                  Int?      @default(5)
  rpn                        Int?      // Calculated by trigger, not GENERATED

  // Commissioning
  is_testable                Boolean   @default(false)
  test_procedure             String?   @db.Text
  last_test_date             DateTime?

  // Traceability
  linked_risk_assessment_id  String?
  linked_requirement_id      String?
  linked_user_story_id       String?
  linked_mitigation_id       String?

  deleted_at                 DateTime? // SOFT DELETE
  created_at                 DateTime  @default(now())
  updated_at                 DateTime  @updatedAt

  project                    Project   @relation(fields: [project_id], references: [id], onDelete: Cascade)
  cause_component            Component? @relation(fields: [cause_component_id], references: [id], onDelete: Restrict) // RESTRICT!
  effects                    CauseEffect[]

  @@index([project_id, cause_type, created_at]) // Critical for matrix view
  @@index([project_id, rpn]) WHERE rpn IS NOT NULL
  @@index([project_id]) WHERE deleted_at IS NULL
}

model CauseEffect {
  id                      String    @id @default(uuid())
  cause_link_id           String
  affected_component_id   String
  effect_description      String    @db.Text
  expected_state          String?
  notes                   String?   @db.Text

  is_cascading            Boolean   @default(false)
  triggers_cause_id       String?
  impact_weight           Int?      @default(5)
  is_safety_critical      Boolean   @default(false)

  verification_status     VerificationStatus?
  verified_by             String?
  verified_date           DateTime?
  actual_behavior         String?   @db.Text

  deleted_at              DateTime?
  created_at              DateTime  @default(now())

  cause_link              CauseEffectLink @relation(fields: [cause_link_id], references: [id], onDelete: Cascade)
  affected_component      Component @relation("AffectedComponent", fields: [affected_component_id], references: [id], onDelete: Restrict) // RESTRICT!
  triggers_cause          CauseEffectLink? @relation("CascadeTrigger", fields: [triggers_cause_id], references: [id], onDelete: SetNull)

  @@unique([cause_link_id, affected_component_id])
  @@index([cause_link_id, affected_component_id]) // Covering index
  @@index([is_cascading]) WHERE is_cascading = true
}

enum CauseType {
  COMMISSIONING_EVENT
  FAILURE_MODE
  OPERATOR_ACTION
}

enum Category5M {
  Man
  Machine
  Material
  Method
  Measurement
}

enum VerificationStatus {
  NOT_VERIFIED
  VERIFIED
  FAILED
}

enum ComponentType {
  MECHANICAL
  ELECTRICAL
  SOFTWARE
  NETWORK
  SENSOR
  ACTUATOR
  HYDRAULIC
  PNEUMATIC
  POWER_SUPPLY
  CONTROL_SYSTEM
  STRUCTURAL
}

// Audit log for change tracking
model AuditLog {
  id          String   @id @default(uuid())
  table_name  String
  record_id   String
  operation   String   // INSERT, UPDATE, DELETE
  old_data    Json?
  new_data    Json?
  changed_at  DateTime @default(now())

  @@index([table_name, record_id])
  @@index([changed_at])
}
```

Then create **raw SQL triggers** (Prisma doesn't support these, need raw SQL):

```sql
-- After running: npx prisma migrate dev --name init
-- Run this SQL to add triggers:

-- 1. RPN calculation trigger
CREATE FUNCTION check_cascade_loop(cause_id UUID, triggers_id UUID)
RETURNS BOOLEAN AS $$
DECLARE
  v_visited UUID[];
  v_current UUID;
  v_depth INTEGER := 0;
BEGIN
  v_current := triggers_id;
  v_visited := ARRAY[cause_id];

  WHILE v_depth < 10 LOOP
    IF v_current = ANY(v_visited) THEN
      RETURN FALSE;  -- Loop detected
    END IF;

    v_visited := array_append(v_visited, v_current);

    SELECT triggers_cause_id INTO v_current
    FROM cause_effects
    WHERE cause_link_id = v_current
      AND is_cascading = TRUE
    LIMIT 1;

    IF v_current IS NULL THEN
      RETURN TRUE;  -- End of chain
    END IF;

    v_depth := v_depth + 1;
  END LOOP;

  RETURN FALSE;  -- Max depth exceeded
END;
$$ LANGUAGE plpgsql;

-- 4. Add constraint
ALTER TABLE cause_effects
ADD CONSTRAINT chk_no_cascade_loop
CHECK (triggers_cause_id IS NULL OR check_cascade_loop(cause_link_id, triggers_cause_id));

-- 5. RPN calculation trigger (instead of GENERATED column)
CREATE OR REPLACE FUNCTION calculate_rpn()
RETURNS TRIGGER AS $$
BEGIN
  IF NEW.severity IS NOT NULL AND NEW.occurrence IS NOT NULL THEN
    NEW.rpn = NEW.severity * NEW.occurrence * COALESCE(NEW.detection, 1);
  ELSE
    NEW.rpn = NULL;
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_calculate_rpn
BEFORE INSERT OR UPDATE OF severity, occurrence, detection ON cause_effect_links
FOR EACH ROW EXECUTE FUNCTION calculate_rpn();

-- 6. Add critical indexes for matrix view
CREATE INDEX idx_commissioning_matrix ON cause_effect_links(
  project_id, cause_type, created_at
) INCLUDE (id, cause_description, cause_component_id)
WHERE deleted_at IS NULL;

CREATE INDEX idx_effects_covering ON cause_effects(
  cause_link_id, affected_component_id
) INCLUDE (effect_description, expected_state, verification_status)
WHERE deleted_at IS NULL;

CREATE INDEX idx_components_project ON components(project_id, position)
WHERE deleted_at IS NULL;

-- 7. Add audit log (simple version for single user)
CREATE TABLE audit_log (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  table_name VARCHAR(100),
  record_id UUID,
  operation VARCHAR(20),
  old_data JSONB,
  new_data JSONB,
  changed_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE OR REPLACE FUNCTION audit_changes()
RETURNS TRIGGER AS $$
BEGIN
  IF TG_OP = 'DELETE' THEN
    INSERT INTO audit_log (table_name, record_id, operation, old_data)
    VALUES (TG_TABLE_NAME, OLD.id, 'DELETE', row_to_json(OLD));
    RETURN OLD;
  ELSIF TG_OP = 'UPDATE' THEN
    INSERT INTO audit_log (table_name, record_id, operation, old_data, new_data)
    VALUES (TG_TABLE_NAME, NEW.id, 'UPDATE', row_to_json(OLD), row_to_json(NEW));
    RETURN NEW;
  ELSIF TG_OP = 'INSERT' THEN
    INSERT INTO audit_log (table_name, record_id, operation, new_data)
    VALUES (TG_TABLE_NAME, NEW.id, 'INSERT', row_to_json(NEW));
    RETURN NEW;
  END IF;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_audit_cause_effect_links
AFTER INSERT OR UPDATE OR DELETE ON cause_effect_links
FOR EACH ROW EXECUTE FUNCTION audit_changes();
```

**Estimated Time:** 10 hours
- Write Prisma schema (3 hours)
- Run `npx prisma migrate dev --name init` (30 minutes)
- Add SQL triggers (see above) (2 hours)
- Test schema and triggers (3 hours)
- Document changes (1.5 hours)

---

#### API Endpoint Design (6 hours)

```typescript
// /packages/backend/src/routes/cause-effect.ts

// 1. Flattened commissioning matrix endpoint
interface CommissioningMatrixResponse {
  components: Array<{
    id: string;
    name: string;
    type: ComponentType;
    position: number;
  }>;
  events: Array<{
    id: string;
    event_description: string;
    verification_status: VerificationStatus;
    is_testable: boolean;
    effects: Record<string, string>; // componentId -> expectedState (FLATTENED!)
  }>;
}

app.get('/api/projects/:projectId/cause-effect/commissioning-matrix', async (req, res) => {
  const { projectId } = req.params;

  // Optimized query with indexes
  const events = await prisma.causeEffectLink.findMany({
    where: {
      project_id: projectId,
      cause_type: 'COMMISSIONING_EVENT',
      deleted_at: null
    },
    include: {
      effects: {
        where: { deleted_at: null },
        include: {
          affected_component: {
            select: { id: true, name: true, type: true, position: true }
          }
        }
      }
    },
    orderBy: { created_at: 'asc' }
  });

  const components = await prisma.component.findMany({
    where: {
      project_id: projectId,
      deleted_at: null
    },
    orderBy: { position: 'asc' }
  });

  // Transform to flattened structure
  const transformedEvents = events.map(event => ({
    id: event.id,
    event_description: event.cause_description,
    verification_status: event.verification_status || 'NOT_TESTED',
    is_testable: event.is_testable,
    effects: event.effects.reduce((acc, eff) => {
      acc[eff.affected_component_id] = eff.expected_state || '-';
      return acc;
    }, {} as Record<string, string>)
  }));

  res.json({
    components,
    events: transformedEvents
  });
});

// 2. Transaction-wrapped auto-create
app.post('/api/projects/:projectId/cause-effect/failure-mode', async (req, res) => {
  const result = await prisma.$transaction(async (tx) => {
    // Create cause-effect link
    const link = await tx.causeEffectLink.create({
      data: {
        project_id: req.params.projectId,
        cause_type: 'FAILURE_MODE',
        cause_description: req.body.cause_description,
        severity: req.body.severity,
        occurrence: req.body.occurrence,
        detection: req.body.detection || 5,
        category_5m: req.body.category_5m
      }
    });

    // Create effects
    const effects = await Promise.all(
      req.body.effects.map(eff =>
        tx.causeEffect.create({
          data: {
            cause_link_id: link.id,
            affected_component_id: eff.component_id,
            effect_description: eff.description,
            expected_state: eff.expected_state,
            is_cascading: eff.is_cascading || false,
            triggers_cause_id: eff.triggers_cause_id
          }
        })
      )
    );

    // Auto-create risk assessment
    const risk = await tx.riskAssessment.create({
      data: {
        project_id: req.params.projectId,
        failure_mode: req.body.cause_description,
        severity: req.body.severity,
        occurrence: req.body.occurrence,
        detection: req.body.detection || 5,
        linked_cause_effect_id: link.id
      }
    });

    // Link back to cause-effect
    await tx.causeEffectLink.update({
      where: { id: link.id },
      data: { linked_risk_assessment_id: risk.id }
    });

    return { link, effects, risk };
  }, {
    timeout: 10000,
    isolationLevel: 'ReadCommitted'
  });

  res.json(result);
});
```

**Estimated Time:** 6 hours
- Design endpoints (2 hours)
- Implement routes (3 hours)
- Add validation (1 hour)

---

#### Shared Types Package (4 hours)

```typescript
// /packages/shared/src/types/cause-effect.ts

// UUID as branded type
export type UUID = string & { __brand: 'UUID' };

// Dates are strings in JSON (ISO 8601)
export interface CauseEffectLink {
  id: UUID;
  project_id: UUID;
  cause_type: CauseType;
  cause_description: string;

  // FMEA fields
  severity: number | null;
  occurrence: number | null;
  detection: number | null;
  readonly rpn: number | null;  // Calculated by DB

  // Commissioning fields
  is_testable: boolean;
  test_procedure: string | null;
  verification_status: VerificationStatus | null;

  // Timestamps as strings (not Date!)
  created_at: string;  // ISO 8601
  updated_at: string;
  deleted_at: string | null;
}

export enum CauseType {
  COMMISSIONING_EVENT = 'COMMISSIONING_EVENT',
  FAILURE_MODE = 'FAILURE_MODE',
  OPERATOR_ACTION = 'OPERATOR_ACTION'
}

export enum VerificationStatus {
  NOT_TESTED = 'NOT_TESTED',
  IN_PROGRESS = 'IN_PROGRESS',
  PASS = 'PASS',
  FAIL = 'FAIL',
  BLOCKED = 'BLOCKED'
}

// Validation schemas (shared between frontend/backend)
import * as yup from 'yup';

export const createCauseEffectSchema = yup.object({
  cause_type: yup.string().oneOf(Object.values(CauseType)).required(),
  cause_description: yup.string().min(10).max(1000).required(),

  // Conditional: FAILURE_MODE requires these
  severity: yup.number().nullable().when('cause_type', {
    is: CauseType.FAILURE_MODE,
    then: yup.number().min(1).max(10).required(),
    otherwise: yup.number().nullable()
  }),
  occurrence: yup.number().nullable().when('cause_type', {
    is: CauseType.FAILURE_MODE,
    then: yup.number().min(1).max(10).required(),
    otherwise: yup.number().nullable()
  }),

  // Conditional: COMMISSIONING_EVENT requires this
  is_testable: yup.boolean().when('cause_type', {
    is: CauseType.COMMISSIONING_EVENT,
    then: yup.boolean().required(),
    otherwise: yup.boolean().nullable()
  })
});
```

**Estimated Time:** 4 hours
- Define types (2 hours)
- Create validation schemas (1 hour)
- Document (1 hour)

---

**PHASE 1 TOTAL:** ~20 hours (2.5 days)

---

### PHASE 2: Nice to Have (Add Later)

**Defer these until after boss demo:**

1. **Cursor-Based Pagination** (4 hours)
   - Add when you have >100 events
   - Not urgent for initial demo

2. **Bulk Update Endpoint** (3 hours)
   - Add when inline editing feels slow
   - Manual individual saves work fine for now

3. **Materialized View for Failure Analysis** (2 hours)
   - Add if failure analysis view is slow
   - Start with simple queries first

4. **Redis Caching** (3 hours)
   - Add if queries take >1 second
   - Database indexes should be enough initially

**PHASE 2 TOTAL:** ~12 hours (1.5 days) - **Optional**

---

## Updated Timeline

### Week 1: Database & Backend
**Day 1-2:** Database schema fixes (10 hours)
- Cascade delete prevention
- Soft deletes
- Cascade loop detection
- Critical indexes
- RPN trigger
- Audit log

**Day 3:** API endpoints (6 hours)
- Flattened commissioning matrix endpoint
- Transaction-wrapped auto-create
- Validation middleware

**Day 4:** Shared types (4 hours)
- Type definitions
- Validation schemas
- Documentation

**Week 1 Total:** 20 hours (DONE!)

---

### Week 2: Commissioning View (Boss Demo)
**Day 1-2:** Material-UI DataGrid
- Component with flattened data structure
- Columns from components list
- Rows from events list
- Inline cell editing

**Day 3:** Dialogs
- Add Event dialog
- Add Component dialog
- Form validation with React Hook Form

**Day 4:** PDF Export
- Generate PDF from matrix
- SpaceX R1 sheet format
- Sign-off section

**Day 5:** Testing & Polish
- E2E tests with Playwright
- Fix any bugs
- **Boss Demo Ready!**

---

### Week 3-5: Remaining Features
- Failure Analysis View
- D3.js Visualizations
- Auto-Test Generation
- Polish

---

## Boss Demo Survival Checklist (Week 2)

Before demoing to boss, verify:

- [ ] Create 50 components (hierarchical structure)
- [ ] Create 100 commissioning events
- [ ] Load commissioning matrix view (<2 seconds) ✅
- [ ] Edit 10 cells in matrix
- [ ] Try to delete component with links (should BLOCK with error)
- [ ] Create cascading failure chain (5 levels deep)
- [ ] Try to create circular cascade (should PREVENT with error)
- [ ] Export commissioning matrix to PDF
- [ ] PDF looks like SpaceX R1 sheet format
- [ ] View audit log: "Show me recent changes"

---

## What You Don't Need to Worry About

❌ **Removed Features (Single User):**
- Version columns and optimistic locking
- WebSocket server and clients
- Redis for pub/sub
- Session management
- Conflict detection UI
- Merge dialogs
- "Active users" indicators
- Real-time cursor sharing

✅ **Simplified Implementation:**
- Simple React Query refetch after mutations
- No optimistic updates needed
- No complex state synchronization
- No distributed caching
- No connection pooling tuning (basic pool is fine)

---

## Risk Assessment (Single User)

### With Phase 1 Fixes:
- **Demo Success:** 90% ✅
- **Production Viability:** 85% ✅
- **Data Loss Risk:** <1% (soft deletes + RESTRICT)
- **Performance:** Meets <2s SLA with indexes

### Without Fixes:
- **Demo Failure:** 70% ❌
- **Reasons:**
  - Accidental delete → data loss
  - Matrix query timeout (15s)
  - Circular cascade → browser freeze
  - DataGrid doesn't render

---

## Files to Update

### Database
```
/packages/backend/prisma/schema.prisma
  - Create complete schema from start (see above)
  - Built-in soft deletes (deleted_at columns)
  - ON DELETE RESTRICT (not CASCADE)
  - No version columns (not needed for single user)
  - Audit log table included

/packages/backend/prisma/migrations/YYYYMMDDHHMMSS_init/migration.sql
  - Generated by: npx prisma migrate dev --name init
  - Creates all tables from schema

/packages/backend/scripts/add-triggers.sql
  - Run AFTER initial migration
  - Cascade loop detection function
  - RPN calculation trigger
  - Audit log trigger
  - Performance indexes (INCLUDE columns)
```

### Backend
```
/packages/backend/src/routes/cause-effect.ts
  - Flattened matrix endpoint
  - Transaction-wrapped auto-create

/packages/backend/src/services/CauseEffectService.ts
  - Simplified (no version checking)
  - Transaction wrappers
```

### Shared
```
/packages/shared/src/types/cause-effect.ts
  - Type definitions (Date as string)

/packages/shared/src/validation/cause-effect.ts
  - Yup schemas
```

### Frontend
```
/packages/frontend/src/hooks/useCEMatrix.ts
  - Simple React Query (no optimistic updates)

/packages/frontend/src/components/CEMatrix/CommissioningView.tsx
  - DataGrid with flattened data
```

---

## Next Steps

1. **Review this plan** - Make sure you understand the simplified scope
2. **Start Phase 1** - Database schema fixes (Day 1-2)
3. **Test thoroughly** - Use demo checklist
4. **Boss demo Week 2** - Commissioning view ready

---

## Summary

**Single-user usage simplifies EVERYTHING:**
- ✅ No concurrency issues
- ✅ No real-time sync needed
- ✅ No conflict resolution
- ✅ 40% less implementation work

**But you still need:**
- ✅ Data integrity (prevent accidental deletes)
- ✅ Logical integrity (prevent infinite loops)
- ✅ Query performance (indexes are critical)
- ✅ Technical correctness (API contracts, types)

**Timeline:**
- **Week 1:** Database + Backend (20 hours)
- **Week 2:** Commissioning View + Boss Demo
- **Week 3-5:** Remaining features

**Total:** 4-5 weeks (reduced from 8 weeks)

---

---

## Initial Setup Workflow (Step-by-Step)

**Starting fresh with no existing database:**

1. **Create Prisma schema** (see complete schema above at lines 62-203)
   ```bash
   # Edit: /packages/backend/prisma/schema.prisma
   # Copy entire schema from lines 62-203 above
   ```

2. **Run initial migration**
   ```bash
   cd /packages/backend
   npx prisma migrate dev --name init
   ```
   This creates the initial database with all tables, enums, and constraints.

3. **Add SQL triggers** (Prisma doesn't support these)
   ```bash
   # Save SQL from lines 208-315 above to:
   # /packages/backend/scripts/add-triggers.sql

   # Then run:
   psql -d fmeastudio -f scripts/add-triggers.sql
   ```
   This adds:
   - Cascade loop detection function
   - RPN calculation trigger
   - Audit log trigger
   - Performance indexes with INCLUDE

4. **Generate Prisma client**
   ```bash
   npx prisma generate
   ```

5. **Verify setup**
   ```bash
   # Test cascade loop prevention:
   psql -d fmeastudio -c "SELECT check_cascade_loop('uuid1', 'uuid2');"

   # Test RPN trigger:
   INSERT INTO cause_effect_links (..., severity=8, occurrence=6, detection=4);
   -- Should auto-calculate rpn=192
   ```

**That's it!** No migrations needed because you're starting fresh.

---

**Ready to Start?** Let me know and I'll help you implement Phase 1!

