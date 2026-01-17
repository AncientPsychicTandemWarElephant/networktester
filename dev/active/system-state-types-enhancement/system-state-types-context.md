# System State Types Enhancement - Technical Context

## Relevant File Paths

### Database Schema
- **Prisma Schema:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/prisma/schema.prisma`
  - Location of `SystemState` model definition
  - Location of `StateTransition` model
  - Enums to add: `StateType`, `Criticality`, `PermissionLevel`

### Shared Types
- **Type Definitions:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/shared/src/types/system-states.types.ts`
  - TypeScript interfaces for API contracts
  - Exports: `SystemStateResponse`, `CreateSystemStateRequest`, `UpdateSystemStateRequest`
  - Enums: `PowerLevel`, `MotionLevel` (existing)

### Backend Services
- **Service Layer:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/services/SystemStatesService.ts`
  - Business logic for CRUD operations
  - Method: `toResponse()` - maps Prisma model to API response
  - Method: `create()`, `update()`, `findAll()`, `findById()`

- **Routes:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/routes/system-states.routes.ts`
  - Express router for `/api/system-states`
  - Endpoints: GET /, GET /:id, POST /, PUT /:id, DELETE /:id, POST /:id/thumbnail

- **Backend Entry Point:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/index.ts`
  - Line 147: Registers system-states routes

### Frontend Components
- **Form Component:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/system-states/SystemStateForm.tsx`
  - React form for creating/editing states
  - Currently has: name, description, colorCode, powerLevel, motionLevel, toolEngaged, parentId
  - **Needs:** Remove colorCode, add stateType, criticality, requiresManualReset, expectedDuration

- **Node Component:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/system-states/SystemStateNode.tsx`
  - ReactFlow custom node for displaying states in flowchart
  - Currently displays: thumbnail, name, description, colorCode icon, power/motion badges
  - **Needs:** Background color tint by state type, state type badge, criticality badge, manual reset icon

- **Page Component:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/system-states/SystemStatesPage.tsx`
  - Main page for state management
  - Has flowchart canvas and state management UI
  - **Needs:** Filter by state type, color legend

- **Thumbnail Upload:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/system-states/SystemStateThumbnailUpload.tsx`
  - Component for uploading state thumbnails
  - No changes needed (works independently)

### Frontend Hooks
- **React Query Hooks:** `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/hooks/useSystemStates.ts`
  - Custom hooks: `useSystemStates()`, `useCreateSystemState()`, `useUpdateSystemState()`
  - Should automatically pick up new fields from shared types

---

## Architecture Decisions

### Decision 1: Remove colorCode Field
**Rationale:** Redundant with state type + thumbnail. State type provides semantic meaning and auto-assigns colors, while thumbnail provides visual customization.

**Impact:**
- **Database:** Migration will drop `colorCode` column
- **Backend:** Remove from validation and response mapping
- **Frontend:** Remove from form component and node display logic

**Migration Strategy:**
```sql
-- Existing colorCode values will be lost
-- Not a breaking change since colorCode was optional
ALTER TABLE "SystemState" DROP COLUMN "colorCode";
```

### Decision 2: Background Tint vs Border/Header
**Options Considered:**
1. Background tint (selected)
2. Colored left border stripe
3. Colored header bar

**Decision:** Background tint
**Rationale:**
- Less visually aggressive than header bar
- More elegant than left border
- Works well with existing white background
- Accessibility: sufficient contrast with tint + text labels

**Implementation:**
```tsx
// Color mapping with light tints for readability
const STATE_TYPE_COLORS = {
  STARTING: '#dcfce7',     // Light green
  IDLE: '#f3f4f6',         // Light gray
  OPERATIONAL: '#dbeafe',  // Light blue
  TRANSITION: '#fef3c7',   // Light yellow
  MAINTENANCE: '#fed7aa',  // Light orange
  FAULT: '#fee2e2',        // Light red
  SAFETY: '#f3e8ff',       // Light purple
  END: '#e5e7eb',          // Medium gray
}
```

### Decision 3: Keep Power/Motion/Tool Fields
**Rationale:** These fields provide complementary information to state type:
- **State Type:** Semantic classification (what kind of state)
- **Power/Motion/Tool:** Physical characteristics (what's happening mechanically)

**Example:**
- State: "Grinding" (OPERATIONAL)
- Power: HIGH
- Motion: FAST
- Tool: Engaged

This combination provides both high-level categorization and low-level detail.

### Decision 4: Keep Hierarchy (parentId)
**Rationale:** Hierarchical state organization is valuable for complex systems:

**Example Use Case:**
```
Fault (parent)
├─ Motor Fault
│  ├─ Overcurrent
│  └─ Overheat
├─ Sensor Fault
│  ├─ Sensor A Timeout
│  └─ Sensor B Out of Range
└─ Collision Detected
```

**Visual Indication:**
- Indentation in list views
- Nested grouping in flowchart
- Parent states can be "abstract" (grouping only, not enterable)

### Decision 5: Intelligent Default Criticality
**Auto-suggestion based on state type:**

```typescript
function getDefaultCriticality(stateType: StateType): Criticality {
  switch (stateType) {
    case StateType.SAFETY:
      return Criticality.CRITICAL
    case StateType.FAULT:
      return Criticality.HIGH
    case StateType.OPERATIONAL:
    case StateType.MAINTENANCE:
    case StateType.TRANSITION:
      return Criticality.MEDIUM
    case StateType.STARTING:
    case StateType.IDLE:
    case StateType.END:
      return Criticality.LOW
  }
}
```

User can always override the suggestion.

---

## Database Schema Changes

### Current SystemState Model

```prisma
model SystemState {
  id          String   @id @default(uuid())
  name        String
  description String?
  colorCode   String?  // ❌ TO BE REMOVED
  powerLevel  PowerLevel?
  motionLevel MotionLevel?
  toolEngaged Boolean?
  parentId    String?
  depth       Int @default(0)
  positionX   Float?
  positionY   Float?
  sortOrder   Int
  projectId   String

  parent          SystemState? @relation("StateHierarchy", fields: [parentId], references: [id])
  children        SystemState[] @relation("StateHierarchy")
  project         Project @relation(fields: [projectId], references: [id])
  Attachment      Attachment?
  transitionsFrom StateTransition[] @relation("FromState")
  transitionsTo   StateTransition[] @relation("ToState")

  createdAt   DateTime @default(now())
  updatedAt   DateTime @updatedAt
  deletedAt   DateTime?
}
```

### New SystemState Model (Phase 1)

```prisma
model SystemState {
  id              String   @id @default(uuid())
  name            String
  description     String?

  // ✅ NEW FIELDS - Phase 1
  stateType           StateType @default(OPERATIONAL)
  criticality         Criticality @default(MEDIUM)
  requiresManualReset Boolean @default(false)
  expectedDuration    String?  // "2 seconds", "indefinite", etc.

  // Keep existing
  powerLevel      PowerLevel?
  motionLevel     MotionLevel?
  toolEngaged     Boolean?
  parentId        String?
  depth           Int @default(0)
  positionX       Float?
  positionY       Float?
  sortOrder       Int
  projectId       String

  // Relations (unchanged)
  parent          SystemState? @relation("StateHierarchy", fields: [parentId], references: [id])
  children        SystemState[] @relation("StateHierarchy")
  project         Project @relation(fields: [projectId], references: [id])
  Attachment      Attachment?
  transitionsFrom StateTransition[] @relation("FromState")
  transitionsTo   StateTransition[] @relation("ToState")

  createdAt       DateTime @default(now())
  updatedAt       DateTime @updatedAt
  deletedAt       DateTime?
}

// ✅ NEW ENUMS
enum StateType {
  STARTING
  IDLE
  OPERATIONAL
  TRANSITION
  MAINTENANCE
  FAULT
  SAFETY
  END
}

enum Criticality {
  LOW
  MEDIUM
  HIGH
  CRITICAL
}

// EXISTING ENUMS (unchanged)
enum PowerLevel {
  OFF
  LOW
  MEDIUM
  HIGH
}

enum MotionLevel {
  STATIONARY
  SLOW
  FAST
}
```

### Migration Strategy

```prisma
// Migration: add_state_types
// Steps:
// 1. Add new enums
// 2. Add new columns with defaults
// 3. Remove colorCode column (data loss acceptable - was optional)

-- Step 1: Create enums
CREATE TYPE "StateType" AS ENUM ('STARTING', 'IDLE', 'OPERATIONAL', 'TRANSITION', 'MAINTENANCE', 'FAULT', 'SAFETY', 'END');
CREATE TYPE "Criticality" AS ENUM ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL');

-- Step 2: Add new columns
ALTER TABLE "SystemState" ADD COLUMN "stateType" "StateType" NOT NULL DEFAULT 'OPERATIONAL';
ALTER TABLE "SystemState" ADD COLUMN "criticality" "Criticality" NOT NULL DEFAULT 'MEDIUM';
ALTER TABLE "SystemState" ADD COLUMN "requiresManualReset" BOOLEAN NOT NULL DEFAULT false;
ALTER TABLE "SystemState" ADD COLUMN "expectedDuration" TEXT;

-- Step 3: Remove old column
ALTER TABLE "SystemState" DROP COLUMN "colorCode";
```

**Data Impact:**
- All existing states will default to `stateType=OPERATIONAL`, `criticality=MEDIUM`
- colorCode data will be lost (acceptable - was optional visual customization)
- All other fields preserved

---

## API Contracts

### SystemStateResponse (Updated)

```typescript
export interface SystemStateResponse {
  id: string
  name: string
  description: string | null

  // ✅ NEW FIELDS
  stateType: StateType
  criticality: Criticality
  requiresManualReset: boolean
  expectedDuration: string | null

  // Keep existing
  powerLevel: PowerLevel | null
  motionLevel: MotionLevel | null
  toolEngaged: boolean | null
  parentId: string | null
  depth: number
  positionX: number | null
  positionY: number | null
  sortOrder: number

  // Thumbnail (already exists)
  thumbnail: {
    id: string
    filename: string
    url: string
  } | null

  createdAt: string
  updatedAt: string
  deletedAt: string | null
}

// ✅ NEW ENUMS
export enum StateType {
  STARTING = 'STARTING',
  IDLE = 'IDLE',
  OPERATIONAL = 'OPERATIONAL',
  TRANSITION = 'TRANSITION',
  MAINTENANCE = 'MAINTENANCE',
  FAULT = 'FAULT',
  SAFETY = 'SAFETY',
  END = 'END',
}

export enum Criticality {
  LOW = 'LOW',
  MEDIUM = 'MEDIUM',
  HIGH = 'HIGH',
  CRITICAL = 'CRITICAL',
}
```

### CreateSystemStateRequest (Updated)

```typescript
export interface CreateSystemStateRequest {
  name: string
  description?: string

  // ✅ NEW FIELDS
  stateType?: StateType  // Default: OPERATIONAL
  criticality?: Criticality  // Default: auto-suggested by stateType
  requiresManualReset?: boolean  // Default: false
  expectedDuration?: string

  // Keep existing
  powerLevel?: PowerLevel
  motionLevel?: MotionLevel
  toolEngaged?: boolean
  parentId?: string
}
```

---

## Integration Points

### 1. Attachment Service (Unchanged)
The thumbnail upload feature works independently. No changes needed to:
- `/packages/backend/src/services/attachment.service.ts`
- `/packages/frontend/src/components/system-states/SystemStateThumbnailUpload.tsx`

### 2. State Transition Service (Future Enhancement)
Currently handles edges between states. Phase 2+ will add:
- Transition conditions (when can this transition occur?)
- Transition actions (what happens during transition?)
- Transition types (Normal/Error/Emergency/Override)

### 3. FMEA Integration (Future Enhancement)
Phase 4 will link states to:
- Failure Modes (what can go wrong in this state?)
- Causes (what triggers entry into this state?)
- Mitigations (what safety measures are active?)

---

## Color Accessibility

### Contrast Requirements (WCAG AA)
- Text on tinted background must have 4.5:1 contrast ratio
- All selected tints have been tested with black text (#111827)

### Color Blind Friendly
- Shapes/icons used alongside colors (state type badge)
- Text labels always present
- No critical information conveyed by color alone

### High Contrast Mode (Future)
- Phase 2 could add user preference for high contrast
- Would use bold borders instead of background tints

---

## Testing Strategy

### Unit Tests (Backend)
```typescript
// Test state type defaults
describe('SystemStatesService', () => {
  it('should default to OPERATIONAL state type', async () => {
    const state = await service.create({ name: 'Test State' })
    expect(state.stateType).toBe(StateType.OPERATIONAL)
  })

  it('should auto-suggest criticality based on state type', async () => {
    const safetyState = await service.create({
      name: 'E-Stop',
      stateType: StateType.SAFETY
    })
    expect(safetyState.criticality).toBe(Criticality.CRITICAL)
  })
})
```

### Component Tests (Frontend)
```typescript
// Test form rendering
describe('SystemStateForm', () => {
  it('should render state type dropdown with 8 options', () => {
    render(<SystemStateForm onSubmit={jest.fn()} onCancel={jest.fn()} />)
    const dropdown = screen.getByLabelText('State Type')
    expect(dropdown).toHaveOptions(8)
  })

  it('should auto-select criticality when state type changes', () => {
    // User selects SAFETY → criticality auto-suggests CRITICAL
  })
})
```

### E2E Tests (Playwright)
```typescript
test('State type affects node background color', async ({ page }) => {
  await page.goto('http://localhost:4001/system-states')

  // Create FAULT state
  await createState({ name: 'Motor Fault', stateType: 'FAULT' })

  // Verify node has red tint background
  const node = page.locator('[data-state-name="Motor Fault"]')
  await expect(node).toHaveCSS('background-color', 'rgb(254, 226, 226)')
})
```

---

## Dependencies

### External Packages (No New Dependencies)
- Existing: `prisma`, `@prisma/client`, `react`, `react-flow`, `typescript`
- No new packages required for Phase 1

### Internal Dependencies
- Phase 1 blocks: Nothing (can start immediately)
- Phase 1 enables: Phase 2 (documentation fields), Phase 3 (transition enhancements), Phase 4 (FMEA integration)

---

## Performance Considerations

### Database Queries
- New enum fields are integers internally (fast)
- No new JOINs required (fields on same table)
- Indexes unchanged

### Frontend Rendering
- Background color tint is CSS only (no performance impact)
- State type badge is simple text (no icons/images to load)
- ReactFlow handles node rendering efficiently

### Migration Downtime
- Expected: < 5 seconds (small table, simple column operations)
- No data transformation required (only defaults)

---

**Last Updated:** 2025-11-21 14:15
**Review Status:** Draft
**Technical Debt:** None identified
