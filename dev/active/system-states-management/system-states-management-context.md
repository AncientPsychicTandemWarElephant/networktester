# System States Management - Context

## Project Information
**Project:** FMEASTUDIO
**Architecture:** Monorepo with pnpm workspaces
**Stack:** React 18 + TypeScript + Node.js + Express + PostgreSQL + Prisma

## Relevant Files

### Core Implementation Files

**Backend:**
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/prisma/schema.prisma` - Add SystemState model here
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/routes/systemStates.routes.ts` - NEW: Create CRUD routes
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/services/systemStates.service.ts` - NEW: Create business logic service
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/middleware/validation.ts` - Add SystemState validation schemas
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/index.ts` - Register new routes

**Frontend:**
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/pages/SystemStatesPage.tsx` - NEW: Main page component
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/pages/SystemStatesPage.css` - NEW: Page styles
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/SystemStatesList.tsx` - NEW: List view component
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/SystemStateDetail.tsx` - NEW: Detail panel
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/AddStateForm.tsx` - NEW: Add/edit form
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/hooks/useSystemStates.ts` - NEW: React Query hooks
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/App.tsx` - Add route for SystemStatesPage

**Shared Types:**
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/shared/src/types/systemState.ts` - NEW: TypeScript type definitions

### Test Files
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/__tests__/systemStates.test.ts` - NEW: Backend API tests
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/__tests__/SystemStatesPage.test.tsx` - NEW: Component tests
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/tests/e2e/systemStates.spec.ts` - NEW: E2E tests

### Configuration Files
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/package.json` - No changes needed
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/package.json` - No changes needed

### Reference Files (Existing Patterns)
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/routes/causeEffect.routes.ts` - Reference for route patterns
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/pages/CauseEffectPage.tsx` - Reference for page structure

## Key Decisions

### Decision 1: User-Defined States (Not Hardcoded)
**Choice:** States are user-defined via the app, not hardcoded in code
**Rationale:**
- Different systems have different operational modes
- FMEA tool must be reusable across domains (robotics, automotive, medical, etc.)
- Examples: IDLE, DEPLOYMENT, GRINDING, RETRACTION for robotics; STANDBY, CHARGING, DRIVING, EMERGENCY for automotive
**Alternatives Considered:**
- Hardcoded state templates → Rejected: Not flexible enough
- Complex state machine editor → Rejected: Too complex for MVP

### Decision 2: Global States (Not Per Story)
**Choice:** States are global (system-wide), not scoped to individual user stories
**Rationale:**
- A system operates in the same states regardless of which user story you're executing
- Simplifies data model (no userStoryId foreign key)
- Enables state-based risk comparisons across the entire system
**Alternatives Considered:**
- Per-story states → Rejected: Would duplicate state definitions
- Hierarchical states → Deferred: Too complex for MVP

### Decision 3: Optional Metadata Fields
**Choice:** PowerLevel, motionLevel, toolEngaged are optional, not required
**Rationale:**
- Provides context for understanding states
- Helps with risk assessment (high power = higher risk typically)
- But not all domains need these specific fields
**Alternatives Considered:**
- Custom field builder → Deferred: Phase 13S feature
- No metadata → Rejected: Loses valuable context

### Decision 4: Soft Delete Pattern
**Choice:** Use deletedAt timestamp, don't hard delete
**Rationale:**
- Prevents accidental data loss
- Allows "undo" functionality
- Audit trail of what existed
**Alternatives Considered:**
- Hard delete → Rejected: Too dangerous
- Archive table → Rejected: Over-engineered for single-user MVP

### Decision 5: Split View Layout
**Choice:** List on left, detail panel on right (similar to email clients)
**Rationale:**
- Familiar UI pattern (Gmail, Outlook, Slack)
- See all states at once
- Quick switching between states
**Alternatives Considered:**
- Table view → Rejected: Less visual, harder to show detail
- Cards/grid → Rejected: Doesn't scale well with many states

## Architecture Overview

System States is a **foundation feature**. It provides the operational context for:
- **State-Based Risk Assessment (Phase 3):** Same failure has different RPN in different states
- **User Stories (Phase 4):** Operational steps are grouped by state
- **Risk Assessment Dashboard (Phase 5):** Compare risk across states
- **Visualizations (Phase 6):** State transition diagrams

### Data Flow

**Create State:**
1. User fills AddStateForm
2. Form validates (name unique, required fields)
3. POST /api/system-states
4. Backend validates with Yup
5. Prisma creates record
6. React Query optimistic update
7. UI updates instantly

**Edit State:**
1. User clicks state in list
2. Detail panel loads
3. User clicks Edit
4. Form pre-populates
5. PUT /api/system-states/:id
6. Optimistic update
7. UI reflects changes

**Delete State:**
1. User clicks Delete
2. Check usage: GET /api/system-states/:id/usage
3. If used → Show warning modal with affected items
4. If not used → Confirm delete
5. DELETE /api/system-states/:id (soft delete, sets deletedAt)
6. UI removes from list

### Component Interaction

```
SystemStatesPage (Container)
├── SystemStatesList (Left Panel)
│   ├── StateListItem (Repeating)
│   └── AddStateButton
├── SystemStateDetail (Right Panel)
│   ├── StateInfo (Display)
│   ├── EditStateForm (Edit Mode)
│   └── DeleteButton (with usage check)
└── useSystemStates (React Query Hook)
    ├── useStates() - GET all
    ├── useCreateState() - POST
    ├── useUpdateState() - PUT
    ├── useDeleteState() - DELETE
    └── useStateUsage() - GET usage
```

## Database Schema Changes

### New Table: SystemState

```prisma
model SystemState {
  id              String        @id @default(uuid())
  name            String        @unique
  description     String        @db.Text
  colorCode       String?       @default("🔵")
  sortOrder       Int           @default(autoincrement())

  // Optional metadata for context
  powerLevel      String?       // "OFF" | "LOW" | "MEDIUM" | "HIGH"
  motionLevel     String?       // "STATIONARY" | "SLOW" | "FAST"
  toolEngaged     Boolean?      // true | false
  notes           String?       @db.Text

  // Soft delete
  createdAt       DateTime      @default(now())
  updatedAt       DateTime      @updatedAt
  deletedAt       DateTime?

  // Relationships (will be added in future phases)
  operationalSteps OperationalStep[]
  stateRiskOverrides StateRiskOverride[]
  offRamps        OffRamp[]

  @@index([sortOrder])
  @@index([deletedAt])
}
```

**Indexes:**
- `name` - Unique index for constraint enforcement
- `sortOrder` - For efficient ordering in list view
- `deletedAt` - For filtering out soft-deleted records

**Migrations:**
```bash
cd packages/backend
npx prisma migrate dev --name add-system-state-table
```

## API Contracts

### GET /api/system-states
**Purpose:** Retrieve all system states (excluding soft-deleted)

**Query Params:**
- `includeDeleted` (optional, boolean) - Include soft-deleted states

**Response:**
```json
{
  "states": [
    {
      "id": "uuid",
      "name": "GRINDING",
      "description": "High-speed grinding operation with tool engaged",
      "colorCode": "🔴",
      "sortOrder": 3,
      "powerLevel": "HIGH",
      "motionLevel": "FAST",
      "toolEngaged": true,
      "notes": null,
      "createdAt": "2025-11-06T12:00:00Z",
      "updatedAt": "2025-11-06T12:00:00Z",
      "deletedAt": null
    }
  ]
}
```

### POST /api/system-states
**Purpose:** Create new system state

**Request:**
```json
{
  "name": "GRINDING",
  "description": "High-speed grinding operation with tool engaged",
  "colorCode": "🔴",
  "sortOrder": 3,
  "powerLevel": "HIGH",
  "motionLevel": "FAST",
  "toolEngaged": true,
  "notes": "Maximum risk state"
}
```

**Validation:**
- name: required, 1-50 chars, unique, alphanumeric + spaces/underscores/hyphens
- description: required, 10-500 chars
- colorCode: optional, emoji string
- sortOrder: optional integer (auto-assigned if not provided)
- powerLevel: optional, enum ["OFF", "LOW", "MEDIUM", "HIGH"]
- motionLevel: optional, enum ["STATIONARY", "SLOW", "FAST"]
- toolEngaged: optional boolean

**Response:**
```json
{
  "id": "uuid",
  "name": "GRINDING",
  ...
}
```

**Error Responses:**
- 400: Validation error (name already exists, invalid format)
- 500: Server error

### PUT /api/system-states/:id
**Purpose:** Update existing system state

**Request:** Same as POST (all fields optional except those being updated)

**Response:** Updated state object

**Error Responses:**
- 404: State not found
- 400: Validation error
- 500: Server error

### DELETE /api/system-states/:id
**Purpose:** Soft delete a system state (sets deletedAt)

**Query Params:**
- `force` (optional, boolean) - Force delete even if used (dangerous!)

**Response:**
```json
{
  "success": true,
  "message": "State deleted successfully"
}
```

**Error Responses:**
- 404: State not found
- 400: State is in use, cannot delete (if not forced)
- 500: Server error

### GET /api/system-states/:id/usage
**Purpose:** Check if state is used in other tables (for delete protection)

**Response:**
```json
{
  "id": "uuid",
  "name": "GRINDING",
  "isUsed": true,
  "usage": {
    "operationalSteps": 5,
    "stateRiskOverrides": 12,
    "offRamps": 3
  },
  "canDelete": false
}
```

## Integration Points

### Integrates With

**Future Phases:**
- **Cause & Effect (Phase 3):** StateRiskOverride references stateId
- **User Stories (Phase 4):** OperationalStep references stateId
- **Risk Assessment (Phase 5):** Dashboard filters by state
- **Visualizations (Phase 6):** State transition diagram uses states

**Current:**
- None (foundation feature)

### Shared Dependencies
- Prisma ORM (database access)
- Yup validation (backend + frontend)
- React Query (data fetching/caching)
- React Hook Form (form state management)

## Dependencies

### External Libraries
- **None new** - All dependencies already in project

### Internal Modules
- `packages/backend/src/utils/prismaUtils.ts` - Soft delete query helpers
- `packages/shared/src/types/` - Shared TypeScript types

## Technical Constraints

### Performance Requirements
- List view loads in < 100ms (even with 50+ states)
- CRUD operations complete in < 200ms
- Optimistic updates feel instant

### Browser/Platform Support
- Modern browsers (Chrome, Firefox, Safari, Edge)
- Responsive design (desktop-first, tablet-friendly)

### Scalability Considerations
- Expected max states per project: 10-15
- Absolute max supported: 100 (reasonable for any system)
- No pagination needed for list view

## Environment Configuration

### Environment Variables
- `DATABASE_URL` - PostgreSQL connection string (existing)
- `PORT` - Backend port (default: 8001, existing)

### Feature Flags
- None needed for this feature

## Known Issues / Gotchas

### Issue 1: Sort Order Conflicts
If two states have same sortOrder, display order is undefined. Mitigation: Auto-increment ensures uniqueness, UI prevents manual duplicates.

### Issue 2: Emoji Rendering
ColorCode uses emojis which may render differently across platforms. Mitigation: Use common emojis (🟢🟡🔴) that are widely supported.

### Issue 3: State Name Case Sensitivity
Database enforces uniqueness case-insensitively (PostgreSQL CITEXT or app-level check). Mitigation: Convert to uppercase for comparison before insert.

### Issue 4: Deletion While In Use
Users may try to delete states used in stories/risk overrides. Mitigation: Usage check endpoint + UI warning before delete.

## References

### Related Features
- Phase 3: Cause & Effect with State Overrides
- Phase 4: User Stories with Operational Steps
- Phase 5: Risk Assessment Dashboard

### Design Documents
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/SYSTEM_STATES_PAGE_DESIGN.md` - Complete UI design spec
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/STATE_BASED_FMEA_COMPLETE_DESIGN.md` - Overall system design

### External Documentation
- [Prisma Soft Deletes](https://www.prisma.io/docs/guides/soft-deletes)
- [React Query Optimistic Updates](https://tanstack.com/query/latest/docs/react/guides/optimistic-updates)

---
**Last Updated:** 2025-11-06 15:30
**Maintained By:** Development Team
**Status:** Ready for Implementation
