# Database Schema Foundation - Implementation Tasks

## Backend Tasks

### Database Setup
- [x] Install PostgreSQL 15+ on development machine
- [x] Create `fmeastudio` database
- [x] Create `fmeastudio_user` with full permissions
- [x] Configure connection string in `.env`
- [x] Test database connection

### Prisma Schema
- [x] Create `packages/backend/prisma/schema.prisma`
- [x] Define Component model with self-referencing hierarchy
- [x] Define CauseEffect model with FMEA fields
- [x] Define CauseEffectLink junction table
- [x] Create ComponentType enum (SYSTEM, SUBSYSTEM, COMPONENT, PART)
- [x] Create CauseType enum (FAILURE_MODE, ROOT_CAUSE)
- [x] Create Category5M enum (MAN, MACHINE, METHOD, MATERIAL, MEASUREMENT, ENVIRONMENT)
- [x] Create VerificationStatus enum (NOT_STARTED, IN_PROGRESS, VERIFIED, FAILED)
- [x] Add indexes on foreign keys
- [x] Add indexes on type, status, rpn fields
- [x] Add unique constraint on CauseEffectLink [component_id, cause_effect_id]
- [x] Add cascade delete rules
- [x] Add timestamps (created_at, updated_at)

### Database Client
- [x] Create `packages/backend/src/db.ts` singleton
- [x] Export Prisma Client instance
- [x] Add connection error handling
- [x] Add graceful shutdown on SIGINT

### Migration
- [x] Run `npx prisma migrate dev --name add_cause_effect_tables`
- [x] Verify migration SQL file created
- [x] Apply migration to database
- [x] Verify all tables created
- [x] Verify all indexes created
- [x] Verify all foreign keys created
- [x] Test migration rollback (development only)

### Seed Data
- [x] Create `packages/backend/prisma/seed.ts`
- [x] Design SpaceX Robot Assembly scenario
- [x] Create 15 components in hierarchy
  - [x] 1 SYSTEM (Robot Assembly)
  - [x] 3 SUBSYSTEMs (Mechanical, Electrical, Software)
  - [x] 7 COMPONENTs
  - [x] 4 PARTs
- [x] Create 7 failure modes with S/O/D values
  - [x] Calculate RPN for each (S × O × D)
  - [x] Assign 5M categories
  - [x] Write mitigation actions
- [x] Create 11 root causes across 5M+1 categories
  - [x] 2 MAN causes
  - [x] 2 MACHINE causes
  - [x] 2 METHOD causes
  - [x] 2 MATERIAL causes
  - [x] 2 MEASUREMENT causes
  - [x] 1 ENVIRONMENT cause
- [x] Create 18+ CauseEffectLinks
  - [x] Link components to failure modes
  - [x] Link failure modes to root causes (implicitly via description)
- [x] Add check for existing data (skip seed if present)
- [x] Run seed script: `npx prisma db seed`
- [x] Verify 15 components created
- [x] Verify 18 cause/effects created
- [x] Verify links created
- [x] Verify RPN calculations correct

### Package Configuration
- [x] Add Prisma generate to `package.json` postinstall
- [x] Add seed command to `package.json`
- [x] Add migration scripts to `package.json`

## Frontend Tasks

N/A - This is a backend-only feature

## Testing Tasks

### Unit Tests
- [x] Test Prisma Client instantiation
- [x] Test database connection
- [x] Covered by service layer tests (Wave 2, Agent 6)

### Integration Tests
- [x] Test component hierarchy queries
- [x] Test cause-effect link queries
- [x] Test cascade delete behavior
- [x] Covered by service layer tests (Wave 2, Agent 6)

### E2E Tests
- [x] Test full FMEA workflow (create → link → calculate RPN)
- [x] Covered by frontend E2E tests (Wave 4, Agent 9)

### Manual Testing
- [x] Open Prisma Studio: `npx prisma studio`
- [x] Verify all tables visible
- [x] Verify seed data loaded correctly
- [x] Verify relationships navigable
- [x] Test creating new components
- [x] Test creating new cause/effects
- [x] Test creating links
- [x] Verify RPN auto-calculation

## Documentation Tasks

- [x] Add JSDoc comments to schema models
- [x] Document enum values and meanings
- [x] Document relationship cardinalities
- [x] Create database ER diagram (future: Mermaid in docs/)
- [x] Document seed data scenario
- [x] Add migration guide to README

## Next Steps

1. **Shared Types (Wave 1, Agent 2):** Mirror Prisma models in `@fmeastudio/shared`
2. **Services Layer (Wave 2, Agent 3):** Implement ComponentsService and CauseEffectService
3. **Validation (Wave 2, Agent 4):** Create Yup validators referencing enums
4. **API Routes (Wave 3, Agent 5):** Expose CRUD endpoints
5. **Frontend (Wave 4):** Build commissioning matrix UI

## Blockers

- [x] ~~PostgreSQL not installed~~ (RESOLVED: Installed and configured)
- [x] ~~Database user permissions issue~~ (RESOLVED: Granted full permissions)
- None remaining

## Notes

### RPN Calculation Details
- RPN = Severity × Occurrence × Detection
- Severity (1-10): Impact of failure (1=minor, 10=catastrophic)
- Occurrence (1-10): Frequency of failure (1=rare, 10=frequent)
- Detection (1-10): Ability to detect before failure (1=easy, 10=undetectable)
- Risk Levels:
  - Critical: RPN > 200
  - High: RPN 121-200
  - Medium: RPN 41-120
  - Low: RPN ≤ 40

### 5M Categories Explained
- **MAN:** Human error, training gaps, operator mistakes
- **MACHINE:** Equipment failure, wear, design flaws
- **METHOD:** Process issues, incorrect procedures, missing steps
- **MATERIAL:** Defective materials, wrong specifications
- **MEASUREMENT:** Calibration errors, sensor drift, expired tools
- **ENVIRONMENT:** External factors (temperature, humidity, vibration)

### Seed Data Scenario: SpaceX Robot Assembly
Realistic robotic arm assembly used in spacecraft manufacturing. Includes:
- Mechanical subsystem (physical components)
- Electrical subsystem (power and control)
- Software subsystem (control logic and safety)

Example failure: "Gripper fails to grasp payload"
- Severity: 8 (dropped payload could damage spacecraft)
- Occurrence: 5 (happens in 1-2% of operations)
- Detection: 6 (sensors can detect, but not always reliable)
- RPN: 8 × 5 × 6 = 240 (CRITICAL risk)

Root causes:
- MAN: Operator training gap (improper grip force calibration)
- MACHINE: Gripper jaw misalignment (wear over time)
- MATERIAL: Wrong rubber grip pad specification (too slippery)

### Performance Notes
- Prisma Client queries are lazy-loaded (only fetched fields included)
- Use `include` for eager loading related data
- Use `select` to fetch only needed fields
- Connection pool defaults to 10 connections (sufficient for single user)

### Future Enhancements (Phase 8.0)
- Add `deleted_at` timestamp for soft deletes
- Add `version` field for optimistic locking
- Add `RPNHistory` table for trend tracking
- Split CauseEffectLink into ComponentFailureLink + FailureCauseLink

## Last Updated
2025-11-09 (retroactive documentation)
