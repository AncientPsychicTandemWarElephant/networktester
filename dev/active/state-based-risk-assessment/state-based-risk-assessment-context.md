# State-Based Risk Assessment - Context

## Project Information
**Project:** FMEASTUDIO
**Architecture:** Monorepo with pnpm workspaces
**Stack:** React 18 + TypeScript + Node.js + Express + PostgreSQL + Prisma

## Relevant Files

### Core Implementation Files

**Backend:**
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/prisma/schema.prisma` - Add Failure, ComponentEffect, StateRiskOverride models
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/routes/failures.routes.ts` - NEW: Create CRUD routes
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/services/failures.service.ts` - NEW: Business logic service
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/utils/rpnCalculator.ts` - NEW: RPN calculation logic
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/middleware/validation.ts` - Add failure validation schemas
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/index.ts` - Register new routes

**Frontend:**
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/pages/CauseEffectPage.tsx` - NEW: Main page component
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/pages/CauseEffectPage.css` - NEW: Page styles
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/FailureListView.tsx` - NEW: List view component
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/MatrixView.tsx` - NEW: Matrix view component
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/FailureDetailPanel.tsx` - NEW: Detail panel
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/AddFailureForm.tsx` - NEW: Add/edit form
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/StateOverrideEditor.tsx` - NEW: Override editor
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/hooks/useFailures.ts` - NEW: React Query hooks
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/utils/rpnUtils.ts` - NEW: Frontend RPN helpers
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/App.tsx` - Add route for CauseEffectPage

**Shared Types:**
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/shared/src/types/failure.ts` - NEW: TypeScript type definitions
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/shared/src/types/rpn.ts` - NEW: RPN calculation types

### Test Files
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/__tests__/failures.test.ts` - NEW: Backend API tests
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/__tests__/rpnCalculator.test.ts` - NEW: RPN logic tests
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/__tests__/CauseEffectPage.test.tsx` - NEW: Component tests
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/tests/e2e/causeEffect.spec.ts` - NEW: E2E tests

## Key Decisions

### Decision 1: State Overrides, Not State-Specific Failures
**Choice:** Single failure with state-specific overrides, not separate failure records per state
**Rationale:**
- "Loss of 72V Power" is ONE failure that behaves differently in different states
- Avoids data duplication (same name, description, cause repeated)
- Easier to maintain (update base failure, overrides inherit)
- Clear default: base S/O/D values, override only when state-specific
**Alternatives Considered:**
- Separate failure per state → Rejected: Massive duplication
- State as a filter on failure table → Rejected: Doesn't allow different RPN

### Decision 2: S/O/D All Override Together (Not Individual)
**Choice:** When overriding for a state, provide all three values (S, O, D)
**Rationale:**
- Simplifies calculation logic (base or override, not mix-and-match)
- Clear mental model: "In GRINDING state, this failure is S=8, O=5, D=4"
- Prevents partial overrides causing confusion
**Alternatives Considered:**
- Override individual S/O/D → Rejected: Complex precedence rules
- Override only RPN directly → Rejected: Loses transparency of calculation

### Decision 3: Dual View Modes (List + Matrix)
**Choice:** Two completely different views, toggled via tab/button
**Rationale:**
- List view: Detail-oriented, best for creating/editing failures
- Matrix view: Comparison-oriented, best for risk analysis across states
- Different user tasks require different layouts
- Hard to combine both in one view without clutter
**Alternatives Considered:**
- Single table with expandable rows → Rejected: Too cluttered
- Matrix only → Rejected: Hard to edit detailed fields

### Decision 4: IEC 60812 Category Standard
**Choice:** Use IEC 60812 international standard for failure categories
**Rationale:**
- Industry standard for FMEA
- Comprehensive coverage (Electrical, Mechanical, Software, etc.)
- Enables benchmarking across projects
- Professional credibility
**Alternatives Considered:**
- Custom categories → Rejected: Reinventing the wheel
- No categories → Rejected: Loses organizational context

### Decision 5: RPN Calculated, Not Stored
**Choice:** RPN is computed on-the-fly from S × O × D, not saved in database
**Rationale:**
- Single source of truth (S, O, D values)
- Prevents inconsistency (RPN out of sync with S/O/D)
- Easy to recalculate if formula changes
- Minimal performance impact (multiplication is fast)
**Alternatives Considered:**
- Store RPN as field → Rejected: Redundant, can go stale
- Use database computed column → Considered for future optimization

## Architecture Overview

State-Based Risk Assessment is the **core innovation** of FMEASTUDIO. It provides:
- **Foundation for Phase 4:** User stories reference failures for off-ramps
- **Foundation for Phase 5:** Dashboard aggregates RPN data across states
- **Foundation for Phase 6:** Visualizations show risk heatmaps, cascades

### Data Flow

**Create Failure:**
1. User fills AddFailureForm (name, description, category, cause, effect, controls)
2. User sets base S/O/D values (used when no state override exists)
3. User selects affected components (multi-select)
4. POST /api/failures
5. Backend creates Failure record
6. Backend creates ComponentEffect records for each component
7. React Query optimistic update
8. UI shows new failure in list

**Add State Override:**
1. User selects failure in list or matrix
2. User clicks "Add Override" for specific state (e.g., GRINDING)
3. StateOverrideEditor opens
4. User sets state-specific S/O/D values
5. POST /api/failures/:id/overrides
6. Backend creates StateRiskOverride record
7. UI recalculates RPN for that state
8. Matrix view cell updates to show new RPN

**View in Matrix:**
1. User toggles to Matrix View
2. Frontend fetches all failures with overrides
3. Calculate RPN for each failure × state combination
4. Render grid: failures as rows, states as columns
5. Color-code cells by RPN severity
6. Show base RPN in default column, overrides in state columns

### Component Interaction

```
CauseEffectPage (Container)
├── ViewToggle (List ↔ Matrix)
├── SearchAndFilter
├── FailureListView (List Mode)
│   ├── FailureListItem (Repeating)
│   ├── FailureDetailPanel (Right Panel)
│   │   ├── BaseRiskDisplay (S, O, D, RPN)
│   │   ├── StateOverrideList
│   │   │   └── StateOverrideEditor (Modal)
│   │   ├── AffectedComponentsList
│   │   └── EditButton, DeleteButton
│   └── AddFailureButton
├── MatrixView (Matrix Mode)
│   ├── MatrixGrid (failures × states)
│   ├── RPNCell (Color-coded)
│   ├── QuickEditModal (Click cell to edit override)
│   └── ExportButton
└── useFailures (React Query Hook)
    ├── useFailures() - GET all
    ├── useCreateFailure() - POST
    ├── useUpdateFailure() - PUT
    ├── useDeleteFailure() - DELETE
    ├── useCreateOverride() - POST override
    ├── useDeleteOverride() - DELETE override
```

## Database Schema Changes

### New Table: Failure

```prisma
model Failure {
  id              String        @id @default(uuid())
  name            String
  description     String        @db.Text
  category        FailureCategory
  subcategory     String?

  // Cause & Effect
  cause           String        @db.Text
  effect          String        @db.Text
  currentControls String?       @db.Text

  // Base Risk (used when no state override)
  baseSeverity    Int           @default(5)    // 1-10
  baseOccurrence  Int           @default(5)    // 1-10
  baseDetection   Int           @default(5)    // 1-10
  // baseRPN calculated as baseSeverity × baseOccurrence × baseDetection

  // Metadata
  notes           String?       @db.Text
  createdAt       DateTime      @default(now())
  updatedAt       DateTime      @updatedAt
  deletedAt       DateTime?

  // Relationships
  componentEffects ComponentEffect[]
  stateRiskOverrides StateRiskOverride[]
  offRamps        OffRamp[]              // Phase 4

  @@index([category])
  @@index([deletedAt])
}

enum FailureCategory {
  ELECTRICAL
  MECHANICAL
  MACHINE
  TIMING
  SOFTWARE
  PROCESSING
  DATA_HANDLING
  ENVIRONMENTAL
  SAFETY_CRITICAL
  HUMAN_FACTORS
  DESIGN
  ASSEMBLY_MANUFACTURING
}
```

### New Table: ComponentEffect

```prisma
model ComponentEffect {
  id           String     @id @default(uuid())
  failureId    String
  componentId  String

  // Optional: Component-specific severity override
  // (e.g., same failure affects ComponentA critically but ComponentB moderately)
  severityOverride Int?   // 1-10, overrides baseSeverity for this component

  createdAt    DateTime   @default(now())
  deletedAt    DateTime?

  failure      Failure    @relation(fields: [failureId], references: [id], onDelete: Cascade)
  component    Component  @relation(fields: [componentId], references: [id], onDelete: Cascade)

  @@unique([failureId, componentId])
  @@index([failureId])
  @@index([componentId])
}
```

### New Table: StateRiskOverride

```prisma
model StateRiskOverride {
  id              String      @id @default(uuid())
  failureId       String
  stateId         String

  // State-specific risk values (override base values)
  severity        Int         // 1-10
  occurrence      Int         // 1-10
  detection       Int         // 1-10
  // RPN calculated as severity × occurrence × detection

  // Justification for why this state is different
  rationale       String?     @db.Text

  createdAt       DateTime    @default(now())
  updatedAt       DateTime    @updatedAt
  deletedAt       DateTime?

  failure         Failure     @relation(fields: [failureId], references: [id], onDelete: Cascade)
  state           SystemState @relation(fields: [stateId], references: [id], onDelete: Restrict)

  @@unique([failureId, stateId])
  @@index([failureId])
  @@index([stateId])
}
```

**Indexes:**
- Failure: category, deletedAt
- ComponentEffect: failureId, componentId (for joins)
- StateRiskOverride: failureId, stateId (for matrix queries)

**Cascade Rules:**
- Delete failure → Cascade delete ComponentEffect, StateRiskOverride
- Delete component → Cascade delete ComponentEffect (safe, just unlinks)
- Delete state → RESTRICT (prevent if StateRiskOverride exists, show warning)

**Migrations:**
```bash
cd packages/backend
npx prisma migrate dev --name add-failure-tables
```

## API Contracts

### GET /api/failures
**Purpose:** Retrieve all failures with calculated RPN

**Query Params:**
- `includeDeleted` (boolean, optional) - Include soft-deleted failures
- `category` (string, optional) - Filter by category
- `componentId` (string, optional) - Filter by affected component
- `minRPN` (number, optional) - Filter by minimum RPN (base or max)

**Response:**
```json
{
  "failures": [
    {
      "id": "uuid",
      "name": "Loss of 72V Power",
      "description": "Main power supply fails, system loses electrical power",
      "category": "ELECTRICAL",
      "subcategory": "Power Supply",
      "cause": "Connector failure, fuse blown, wire damage",
      "effect": "Complete system shutdown, potential data loss",
      "currentControls": "Redundant power monitoring, emergency shutdown protocol",

      "baseSeverity": 8,
      "baseOccurrence": 2,
      "baseDetection": 5,
      "baseRPN": 80,

      "notes": null,
      "createdAt": "2025-11-06T12:00:00Z",
      "updatedAt": "2025-11-06T12:00:00Z",
      "deletedAt": null,

      "componentEffects": [
        {
          "id": "uuid",
          "componentId": "uuid",
          "componentName": "Grinding Head",
          "componentPath": "Robot System > Grinding Module > Grinding Head",
          "severityOverride": null
        }
      ],

      "stateRiskOverrides": [
        {
          "id": "uuid",
          "stateId": "uuid",
          "stateName": "GRINDING",
          "stateColor": "🔴",
          "severity": 10,
          "occurrence": 3,
          "detection": 5,
          "rpn": 150,
          "rationale": "Power loss during active grinding causes tool crash"
        }
      ],

      "maxRPN": 150,
      "maxRPNState": "GRINDING"
    }
  ]
}
```

### POST /api/failures
**Purpose:** Create new failure mode

**Request:**
```json
{
  "name": "Loss of 72V Power",
  "description": "Main power supply fails, system loses electrical power",
  "category": "ELECTRICAL",
  "subcategory": "Power Supply",
  "cause": "Connector failure, fuse blown, wire damage",
  "effect": "Complete system shutdown, potential data loss",
  "currentControls": "Redundant power monitoring, emergency shutdown protocol",

  "baseSeverity": 8,
  "baseOccurrence": 2,
  "baseDetection": 5,

  "affectedComponentIds": ["uuid1", "uuid2"],
  "notes": null
}
```

**Validation:**
- name: required, 5-200 chars
- description: required, 10-1000 chars
- category: required, must be valid FailureCategory enum
- baseSeverity: required, 1-10 integer
- baseOccurrence: required, 1-10 integer
- baseDetection: required, 1-10 integer
- affectedComponentIds: optional array of valid component UUIDs

**Response:** Created failure object with calculated baseRPN

**Error Responses:**
- 400: Validation error
- 404: Component ID not found
- 500: Server error

### PUT /api/failures/:id
**Purpose:** Update existing failure mode

**Request:** Same as POST (all fields optional except those being updated)

**Response:** Updated failure object

**Error Responses:**
- 404: Failure not found
- 400: Validation error
- 500: Server error

### DELETE /api/failures/:id
**Purpose:** Soft delete a failure mode

**Query Params:**
- `force` (boolean, optional) - Force delete even if used in stories

**Response:**
```json
{
  "success": true,
  "message": "Failure deleted successfully"
}
```

**Error Responses:**
- 404: Failure not found
- 400: Failure is used in user stories, cannot delete
- 500: Server error

### POST /api/failures/:id/overrides
**Purpose:** Create state-specific risk override

**Request:**
```json
{
  "stateId": "uuid",
  "severity": 10,
  "occurrence": 3,
  "detection": 5,
  "rationale": "Power loss during active grinding causes tool crash"
}
```

**Validation:**
- stateId: required, valid SystemState UUID
- severity: required, 1-10 integer
- occurrence: required, 1-10 integer
- detection: required, 1-10 integer
- rationale: optional, max 500 chars

**Response:**
```json
{
  "id": "uuid",
  "failureId": "uuid",
  "stateId": "uuid",
  "severity": 10,
  "occurrence": 3,
  "detection": 5,
  "rpn": 150,
  "rationale": "..."
}
```

**Error Responses:**
- 404: Failure or state not found
- 400: Validation error, duplicate override exists
- 500: Server error

### DELETE /api/failures/:id/overrides/:overrideId
**Purpose:** Delete state-specific risk override

**Response:**
```json
{
  "success": true,
  "message": "Override deleted successfully"
}
```

**Error Responses:**
- 404: Override not found
- 500: Server error

### GET /api/failures/matrix
**Purpose:** Get data optimized for matrix view (failures × states)

**Response:**
```json
{
  "failures": [...],  // Same as GET /api/failures
  "states": [...],    // All system states
  "matrix": [
    {
      "failureId": "uuid",
      "failureName": "Loss of 72V Power",
      "baseRPN": 80,
      "stateRPNs": {
        "stateId1": { "rpn": 80, "isOverride": false },
        "stateId2": { "rpn": 150, "isOverride": true, "overrideId": "uuid" }
      }
    }
  ]
}
```

## Integration Points

### Integrates With
- **System States (Phase 2):** StateRiskOverride references stateId
- **Component Hierarchy (Phase 1):** ComponentEffect references componentId
- **User Stories (Phase 4):** OffRamp references failureId
- **Risk Assessment Dashboard (Phase 5):** Aggregates RPN data
- **Visualizations (Phase 6):** Heatmaps, cascades use failure data
- **Component Hierarchy Enhancements:** Related data endpoint shows failures affecting component

### Shared Dependencies
- Prisma ORM (database access)
- Yup validation (backend + frontend)
- React Query (data fetching/caching)
- React Hook Form (form state management)

## Dependencies

### External Libraries
- **None new** - All dependencies already in project

### Internal Modules
- `packages/backend/src/utils/rpnCalculator.ts` - RPN calculation logic
- `packages/frontend/src/utils/rpnUtils.ts` - Frontend RPN helpers
- `packages/shared/src/types/` - Shared TypeScript types

## Technical Constraints

### Performance Requirements
- List view loads in < 200ms (even with 100+ failures)
- Matrix view renders in < 500ms (50 failures × 10 states)
- RPN calculation is instant (client-side)
- Filter/search responds in < 100ms

### Browser/Platform Support
- Modern browsers (Chrome, Firefox, Safari, Edge)
- Responsive design (desktop-first, tablet-friendly)
- Matrix view may need horizontal scroll on small screens

### Scalability Considerations
- Expected max failures per project: 50-100
- Expected max states: 10-15
- Matrix view: 100 × 15 = 1,500 cells (manageable, may need virtualization)
- Use pagination for list view if > 100 failures

## Environment Configuration

### Environment Variables
- `DATABASE_URL` - PostgreSQL connection string (existing)
- `PORT` - Backend port (default: 8001, existing)

### Feature Flags
- None needed for this feature

## Known Issues / Gotchas

### Issue 1: Matrix View Performance
With many failures and states, matrix view can have 1000+ cells. Mitigation: Virtualization (react-window), lazy rendering, consider pagination.

### Issue 2: RPN Calculation Precedence
When both ComponentEffect.severityOverride AND StateRiskOverride exist, which wins? Decision: StateRiskOverride takes precedence (state is more specific context).

### Issue 3: Deleting States with Overrides
If state is deleted, StateRiskOverride records become orphaned. Mitigation: RESTRICT on foreign key, show usage warning before state deletion.

### Issue 4: Export to Excel
Matrix view export needs to preserve color coding and formulas. Mitigation: Use library like xlsx that supports cell formatting.

## References

### Related Features
- Phase 2: System States Management (foundation)
- Phase 1: Component Hierarchy (existing)
- Phase 4: User Stories with Off-Ramps
- Phase 5: Risk Assessment Dashboard
- Phase 6: Visualizations

### Design Documents
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/CAUSE_AND_EFFECT_WITH_STATE_OVERRIDES_DESIGN.md` - Complete UI design spec
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/STATE_BASED_FMEA_COMPLETE_DESIGN.md` - Overall system design
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/IEC_60812_CATEGORIES.md` - Failure category reference

### External Documentation
- [IEC 60812 Standard](https://www.iso.org/standard/74167.html) - FMEA methodology
- [Prisma Cascade Deletes](https://www.prisma.io/docs/concepts/components/prisma-schema/relations#referential-actions)
- [React Query Optimistic Updates](https://tanstack.com/query/latest/docs/react/guides/optimistic-updates)

---
**Last Updated:** 2025-11-06 17:00
**Maintained By:** Development Team
**Status:** Ready for Implementation (after System States)
