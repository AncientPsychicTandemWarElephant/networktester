# Operational User Stories - Context

## Project Information
**Project:** FMEASTUDIO
**Architecture:** Monorepo with pnpm workspaces
**Stack:** React 18 + TypeScript + Node.js + Express + PostgreSQL + Prisma

## Relevant Files

### Core Implementation Files

**Backend:**
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/prisma/schema.prisma` - Add UserStory, OperationalStep, OffRamp, MitigationLayer models
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/routes/userStories.routes.ts` - NEW: Create CRUD routes
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/services/userStories.service.ts` - NEW: Business logic service
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/middleware/validation.ts` - Add user story validation schemas
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/index.ts` - Register new routes

**Frontend:**
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/pages/UserStoriesPage.tsx` - NEW: Main page component
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/pages/UserStoriesPage.css` - NEW: Page styles
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/StoryListView.tsx` - NEW: List view component
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/StoryBuilder.tsx` - NEW: Story editor
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/StepEditor.tsx` - NEW: Step editor component
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/OffRampEditor.tsx` - NEW: Off-ramp editor
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/MitigationLayerEditor.tsx` - NEW: Mitigation editor
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/StoryFlowView.tsx` - NEW: Flow visualization
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/hooks/useUserStories.ts` - NEW: React Query hooks
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/App.tsx` - Add route for UserStoriesPage

**Shared Types:**
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/shared/src/types/userStory.ts` - NEW: TypeScript type definitions
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/shared/src/types/operationalStep.ts` - NEW: Step types
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/shared/src/types/offRamp.ts` - NEW: Off-ramp types

### Test Files
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/__tests__/userStories.test.ts` - NEW: Backend API tests
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/__tests__/UserStoriesPage.test.tsx` - NEW: Component tests
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/tests/e2e/userStories.spec.ts` - NEW: E2E tests

## Key Decisions

### Decision 1: Operational Stories, Not JIRA-Style Tasks
**Choice:** Stories describe **how the system operates**, not software development tasks
**Rationale:**
- FMEA analyzes operational workflows (e.g., "Weld Grinding Operation", "Emergency Shutdown")
- Not software dev stories ("As a user, I want to...") - those are for Agile/Scrum
- Focus on **system behavior** and **operational sequence**
- Each story maps to a real-world operational scenario
**Alternatives Considered:**
- JIRA-style user stories → Rejected: Wrong domain, causes confusion
- Process flows or procedures → Renamed to "Operational Stories" for clarity

### Decision 2: Steps Grouped by States
**Choice:** Each operational step is assigned to a system state
**Rationale:**
- States provide context (IDLE, DEPLOYMENT, GRINDING, etc.)
- Risk varies by state (state-based FMEA core concept)
- Natural grouping for visualization (steps in same state grouped together)
- Enables state-based risk analysis ("Which failures can occur during GRINDING state steps?")
**Alternatives Considered:**
- Free-form step sequences → Rejected: Loses state context
- Steps define their own mini-states → Rejected: Too complex

### Decision 3: Off-Ramps Link Steps to Failures
**Choice:** "Off-ramp" is a junction between operational step and failure mode
**Rationale:**
- Clear terminology: "During this step, these failures could occur (off-ramps)"
- Many-to-many relationship (step can have multiple failures, failure can affect multiple steps)
- Captures **operational context** of when/where failure occurs
- Enables scenario analysis: "What happens if this failure occurs at this step?"
**Alternatives Considered:**
- Direct step → failure relationship → Rejected: Doesn't capture mitigation layers
- "Failure points" or "risk nodes" → Less intuitive terminology

### Decision 4: Mitigation Layers Reduce Off-Ramp Likelihood
**Choice:** Each off-ramp can have mitigation layers (Preventive, Detective, Corrective)
**Rationale:**
- Mitigation layers are **controls** to prevent or detect failures
- Preventive: Stop failure from happening (e.g., "Redundant power supply")
- Detective: Detect failure when it occurs (e.g., "Voltage monitoring alarm")
- Corrective: Respond after failure (e.g., "Emergency shutdown procedure")
- Reduces off-ramp probability → impacts risk assessment
**Alternatives Considered:**
- No mitigation tracking → Rejected: Loses valuable FMEA context
- Mitigations at failure level only → Rejected: Context-specific mitigations vary by step

### Decision 5: Story Flow Visualization
**Choice:** Provide visual flowchart of story with states, steps, off-ramps
**Rationale:**
- Stories are easier to understand visually than as lists
- Shows flow: State A → Steps → State B → Steps → State C
- Highlights failure points (off-ramps) as risk nodes
- Useful for presentations and documentation
**Alternatives Considered:**
- Table view only → Rejected: Hard to grasp flow
- Text-based sequence → Rejected: Not intuitive

## Architecture Overview

Operational User Stories provide **scenario-based context** for FMEA. They answer:
- "How does the system operate in real-world scenarios?"
- "When/where do failures occur during operation?"
- "What controls prevent or detect failures at each step?"

### Data Flow

**Create Story:**
1. User fills story form (title, description, objective)
2. POST /api/user-stories
3. Backend creates UserStory record
4. UI navigates to Story Builder

**Add Steps:**
1. User clicks [+ Add Step] in Story Builder
2. StepEditor opens
3. User sets step description, state, sequence number
4. POST /api/user-stories/:id/steps
5. Backend creates OperationalStep record
6. UI updates story flow

**Link Off-Ramp (Failure):**
1. User selects step in flow
2. User clicks [+ Add Off-Ramp]
3. OffRampEditor opens with failure dropdown
4. User selects failure, sets likelihood (1-10)
5. POST /api/steps/:id/off-ramps
6. Backend creates OffRamp record
7. UI shows failure icon on step

**Add Mitigation Layer:**
1. User selects off-ramp
2. User clicks [+ Add Mitigation]
3. MitigationLayerEditor opens
4. User sets type (Preventive/Detective), description, effectiveness (1-10)
5. POST /api/off-ramps/:id/mitigations
6. Backend creates MitigationLayer record
7. UI shows mitigation shield icon

**Visualize Story:**
1. User clicks [View Flow] tab
2. Frontend fetches story with all relationships
3. StoryFlowView renders:
   - States as swim lanes
   - Steps as boxes within states
   - Off-ramps as branching paths to failures
   - Mitigation layers as protective shields
4. Interactive: hover for details, click to edit

### Component Interaction

```
UserStoriesPage (Container)
├── StoryListView (Left Panel)
│   ├── StoryListItem (Repeating)
│   └── AddStoryButton
├── StoryBuilder (Right Panel - Edit Mode)
│   ├── StoryInfoSection (Title, Description, Objective)
│   ├── StepsSection
│   │   ├── StepEditor (Add/Edit Step)
│   │   │   ├── StateSelector
│   │   │   ├── SequenceInput
│   │   │   └── DescriptionInput
│   │   ├── StepList (Drag-and-Drop Reordering)
│   │   └── OffRampEditor (Link Failures)
│   │       └── MitigationLayerEditor (Add Controls)
│   └── [Save] [Cancel] Buttons
├── StoryFlowView (Flow Visualization Mode)
│   ├── StateSwimLanes (One lane per state)
│   ├── StepNodes (Boxes in lanes)
│   ├── OffRampPaths (Failure branches)
│   ├── MitigationShields (Protective layers)
│   └── [Export as SVG/PNG] Button
└── useUserStories (React Query Hook)
    ├── useStories() - GET all
    ├── useStory(id) - GET single with all relationships
    ├── useCreateStory() - POST
    ├── useUpdateStory() - PUT
    ├── useDeleteStory() - DELETE
    ├── useCreateStep() - POST step
    ├── useDeleteStep() - DELETE step
    ├── useCreateOffRamp() - POST off-ramp
    ├── useDeleteOffRamp() - DELETE off-ramp
    ├── useCreateMitigation() - POST mitigation
    ├── useDeleteMitigation() - DELETE mitigation
```

## Database Schema Changes

### New Table: UserStory

```prisma
model UserStory {
  id              String        @id @default(uuid())
  title           String
  description     String        @db.Text
  objective       String?       @db.Text

  // Metadata
  createdAt       DateTime      @default(now())
  updatedAt       DateTime      @updatedAt
  deletedAt       DateTime?

  // Relationships
  operationalSteps OperationalStep[]

  @@index([deletedAt])
}
```

### New Table: OperationalStep

```prisma
model OperationalStep {
  id              String        @id @default(uuid())
  userStoryId     String
  stateId         String

  sequenceNumber  Int           // Order within story
  description     String        @db.Text
  duration        Int?          // Optional: estimated duration in seconds
  notes           String?       @db.Text

  createdAt       DateTime      @default(now())
  updatedAt       DateTime      @updatedAt
  deletedAt       DateTime?

  userStory       UserStory     @relation(fields: [userStoryId], references: [id], onDelete: Cascade)
  state           SystemState   @relation(fields: [stateId], references: [id], onDelete: Restrict)
  offRamps        OffRamp[]

  @@unique([userStoryId, sequenceNumber])
  @@index([userStoryId])
  @@index([stateId])
}
```

### New Table: OffRamp

```prisma
model OffRamp {
  id                   String        @id @default(uuid())
  operationalStepId    String
  failureId            String

  likelihood           Int           @default(5)   // 1-10 (how likely this failure at this step)
  impact               String?       @db.Text      // Optional: context-specific impact description

  createdAt            DateTime      @default(now())
  updatedAt            DateTime      @updatedAt
  deletedAt            DateTime?

  operationalStep      OperationalStep @relation(fields: [operationalStepId], references: [id], onDelete: Cascade)
  failure              Failure       @relation(fields: [failureId], references: [id], onDelete: Cascade)
  mitigationLayers     MitigationLayer[]

  @@unique([operationalStepId, failureId])
  @@index([operationalStepId])
  @@index([failureId])
}
```

### New Table: MitigationLayer

```prisma
model MitigationLayer {
  id              String        @id @default(uuid())
  offRampId       String

  type            MitigationType
  description     String        @db.Text
  effectiveness   Int           @default(5)   // 1-10 (how effective this mitigation)
  implemented     Boolean       @default(false)  // Is this mitigation currently in place?

  createdAt       DateTime      @default(now())
  updatedAt       DateTime      @updatedAt
  deletedAt       DateTime?

  offRamp         OffRamp       @relation(fields: [offRampId], references: [id], onDelete: Cascade)

  @@index([offRampId])
}

enum MitigationType {
  PREVENTIVE      // Stop failure from happening
  DETECTIVE       // Detect failure when it occurs
  CORRECTIVE      // Respond after failure
}
```

**Indexes:**
- UserStory: deletedAt
- OperationalStep: userStoryId, stateId, (userStoryId, sequenceNumber) unique
- OffRamp: operationalStepId, failureId, (operationalStepId, failureId) unique
- MitigationLayer: offRampId

**Cascade Rules:**
- Delete story → Cascade delete OperationalSteps
- Delete step → Cascade delete OffRamps
- Delete off-ramp → Cascade delete MitigationLayers
- Delete state → RESTRICT (prevent if OperationalStep exists, show warning)
- Delete failure → Cascade delete OffRamps (removes linkage, doesn't delete story/step)

**Migrations:**
```bash
cd packages/backend
npx prisma migrate dev --name add-user-story-tables
```

## API Contracts

### GET /api/user-stories
**Purpose:** Retrieve all operational user stories

**Query Params:**
- `includeDeleted` (boolean, optional) - Include soft-deleted stories
- `stateId` (string, optional) - Filter by stories using this state

**Response:**
```json
{
  "stories": [
    {
      "id": "uuid",
      "title": "Weld Grinding Operation",
      "description": "Complete workflow for grinding weld seam on automotive part",
      "objective": "Remove weld seam to spec while maintaining surface finish",
      "createdAt": "2025-11-06T12:00:00Z",
      "updatedAt": "2025-11-06T12:00:00Z",
      "deletedAt": null,
      "stepsCount": 8,
      "offRampsCount": 12,
      "statesUsed": ["IDLE", "DEPLOYMENT", "GRINDING", "RETRACTION"]
    }
  ]
}
```

### GET /api/user-stories/:id
**Purpose:** Retrieve single story with all relationships

**Response:**
```json
{
  "id": "uuid",
  "title": "Weld Grinding Operation",
  "description": "Complete workflow for grinding weld seam",
  "objective": "Remove weld seam to spec",
  "createdAt": "2025-11-06T12:00:00Z",
  "updatedAt": "2025-11-06T12:00:00Z",
  "deletedAt": null,

  "operationalSteps": [
    {
      "id": "uuid",
      "sequenceNumber": 1,
      "description": "System initializes, checks all sensors",
      "stateId": "uuid",
      "stateName": "IDLE",
      "stateColor": "🟢",
      "duration": 5,
      "notes": null,

      "offRamps": [
        {
          "id": "uuid",
          "failureId": "uuid",
          "failureName": "Sensor Drift",
          "likelihood": 3,
          "impact": "Initialization fails, operation cannot start",

          "mitigationLayers": [
            {
              "id": "uuid",
              "type": "PREVENTIVE",
              "description": "Regular sensor calibration schedule",
              "effectiveness": 8,
              "implemented": true
            },
            {
              "id": "uuid",
              "type": "DETECTIVE",
              "description": "Self-test diagnostic at startup",
              "effectiveness": 9,
              "implemented": true
            }
          ]
        }
      ]
    }
  ]
}
```

### POST /api/user-stories
**Purpose:** Create new operational user story

**Request:**
```json
{
  "title": "Weld Grinding Operation",
  "description": "Complete workflow for grinding weld seam on automotive part",
  "objective": "Remove weld seam to spec while maintaining surface finish"
}
```

**Validation:**
- title: required, 5-200 chars
- description: required, 10-1000 chars
- objective: optional, max 500 chars

**Response:** Created story object

**Error Responses:**
- 400: Validation error
- 500: Server error

### PUT /api/user-stories/:id
**Purpose:** Update existing user story

**Request:** Same as POST (all fields optional)

**Response:** Updated story object

**Error Responses:**
- 404: Story not found
- 400: Validation error
- 500: Server error

### DELETE /api/user-stories/:id
**Purpose:** Soft delete a user story (and cascade to steps, off-ramps)

**Response:**
```json
{
  "success": true,
  "message": "Story and all related data deleted successfully"
}
```

**Error Responses:**
- 404: Story not found
- 500: Server error

### POST /api/user-stories/:id/steps
**Purpose:** Add operational step to story

**Request:**
```json
{
  "stateId": "uuid",
  "sequenceNumber": 3,
  "description": "Deploy grinding head to weld seam position",
  "duration": 8,
  "notes": null
}
```

**Validation:**
- stateId: required, valid SystemState UUID
- sequenceNumber: required, positive integer, unique within story
- description: required, 5-500 chars
- duration: optional, positive integer (seconds)

**Response:** Created step object

**Error Responses:**
- 404: Story or state not found
- 400: Validation error, duplicate sequence number
- 500: Server error

### DELETE /api/steps/:id
**Purpose:** Delete operational step (and cascade to off-ramps)

**Response:**
```json
{
  "success": true,
  "message": "Step and all related off-ramps deleted successfully"
}
```

**Error Responses:**
- 404: Step not found
- 500: Server error

### POST /api/steps/:id/off-ramps
**Purpose:** Link failure to step via off-ramp

**Request:**
```json
{
  "failureId": "uuid",
  "likelihood": 5,
  "impact": "Deployment position inaccurate, grinding misaligned"
}
```

**Validation:**
- failureId: required, valid Failure UUID
- likelihood: required, 1-10 integer
- impact: optional, max 500 chars

**Response:** Created off-ramp object

**Error Responses:**
- 404: Step or failure not found
- 400: Validation error, duplicate off-ramp
- 500: Server error

### DELETE /api/off-ramps/:id
**Purpose:** Delete off-ramp (and cascade to mitigation layers)

**Response:**
```json
{
  "success": true,
  "message": "Off-ramp and all mitigations deleted successfully"
}
```

**Error Responses:**
- 404: Off-ramp not found
- 500: Server error

### POST /api/off-ramps/:id/mitigations
**Purpose:** Add mitigation layer to off-ramp

**Request:**
```json
{
  "type": "PREVENTIVE",
  "description": "Redundant position sensor with voting algorithm",
  "effectiveness": 9,
  "implemented": true
}
```

**Validation:**
- type: required, enum [PREVENTIVE, DETECTIVE, CORRECTIVE]
- description: required, 10-500 chars
- effectiveness: required, 1-10 integer
- implemented: required, boolean

**Response:** Created mitigation layer object

**Error Responses:**
- 404: Off-ramp not found
- 400: Validation error
- 500: Server error

### DELETE /api/mitigations/:id
**Purpose:** Delete mitigation layer

**Response:**
```json
{
  "success": true,
  "message": "Mitigation layer deleted successfully"
}
```

**Error Responses:**
- 404: Mitigation not found
- 500: Server error

## Integration Points

### Integrates With
- **System States (Phase 2):** OperationalStep references stateId
- **Failures (Phase 3):** OffRamp references failureId
- **Component Hierarchy:** Components used in stories (future enhancement)
- **Risk Assessment Dashboard (Phase 5):** Story-based risk analysis
- **Visualizations (Phase 6):** Story flow diagrams, Sankey diagrams

### Shared Dependencies
- Prisma ORM (database access)
- Yup validation (backend + frontend)
- React Query (data fetching/caching)
- React Hook Form (form state management)
- D3.js or similar (flow visualization)
- react-beautiful-dnd or dnd-kit (drag-and-drop reordering)

## Dependencies

### External Libraries
- **react-beautiful-dnd** or **@dnd-kit/core** - Drag-and-drop step reordering
- **D3.js** or **react-flow** - Flow visualization (optional, may use simpler approach)

### Internal Modules
- `packages/frontend/src/utils/flowDiagramUtils.ts` - Flow diagram generation helpers
- `packages/shared/src/types/` - Shared TypeScript types

## Technical Constraints

### Performance Requirements
- Story list loads in < 200ms
- Story detail with all relationships loads in < 500ms
- Step reordering feels instant (optimistic updates)
- Flow visualization renders in < 1s (even with 20+ steps)

### Browser/Platform Support
- Modern browsers (Chrome, Firefox, Safari, Edge)
- Responsive design (desktop-first, tablet-friendly)
- Flow visualization may need horizontal scroll on complex stories

### Scalability Considerations
- Expected max stories per project: 20-50
- Expected max steps per story: 10-30
- Expected max off-ramps per step: 1-10
- Flow visualization tested with 30 steps, 50 off-ramps

## Environment Configuration

### Environment Variables
- `DATABASE_URL` - PostgreSQL connection string (existing)
- `PORT` - Backend port (default: 8001, existing)

### Feature Flags
- None needed for this feature

## Known Issues / Gotchas

### Issue 1: Step Reordering Complexity
Drag-and-drop with sequence number updates requires careful state management. Mitigation: Use proven library, optimistic updates, revert on error.

### Issue 2: Flow Visualization Complexity
Complex stories (20+ steps, 50+ off-ramps) hard to visualize clearly. Mitigation: Zoom controls, collapsible sections, export to high-res image.

### Issue 3: Orphaned Off-Ramps
If failure is deleted, OffRamp records cascade delete automatically (good). If state is deleted, RESTRICT prevents deletion if steps exist (good).

### Issue 4: Mitigation Effectiveness Calculation
How do mitigation effectiveness values (1-10) impact off-ramp likelihood? Future enhancement: Auto-adjust likelihood based on mitigations.

## References

### Related Features
- Phase 2: System States Management (foundation)
- Phase 3: State-Based Risk Assessment (foundation)
- Phase 5: Risk Assessment Dashboard
- Phase 6: Visualizations (Story Flow, Sankey)

### Design Documents
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/USER_STORIES_OPERATIONAL_FLOW_DESIGN.md` - Complete UI design spec
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/STATE_BASED_FMEA_COMPLETE_DESIGN.md` - Overall system design
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/OFF_RAMP_CONCEPT.md` - Off-ramp methodology

### External Documentation
- [React Beautiful DnD](https://github.com/atlassian/react-beautiful-dnd) - Drag-and-drop library
- [React Flow](https://reactflow.dev/) - Flow diagram library (optional)
- [D3.js Hierarchy](https://d3js.org/d3-hierarchy) - Tree/flow layouts

---
**Last Updated:** 2025-11-06 17:15
**Maintained By:** Development Team
**Status:** Ready for Implementation (after State-Based Risk)
