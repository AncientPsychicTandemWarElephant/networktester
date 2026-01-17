# Cause & Effect Matrix - Context

## Relevant Files

### Backend
- `/packages/backend/prisma/schema.prisma` - Components, C&E links, effects tables
- `/packages/backend/src/services/ComponentsService.ts` - Component CRUD + hierarchy
- `/packages/backend/src/services/CauseEffectService.ts` - C&E CRUD + RPN calculations
- `/packages/backend/src/routes/components.ts` - Components REST API
- `/packages/backend/src/routes/cause-effect.ts` - C&E REST API
- `/packages/backend/src/validators/cause-effect.validator.ts` - Yup schemas

### Frontend
- `/packages/frontend/src/components/CEMatrix/CommissioningView.tsx` - Boss's table view
- `/packages/frontend/src/components/CEMatrix/FailureAnalysisView.tsx` - 5Ms FMEA view
- `/packages/frontend/src/components/CEMatrix/Visualization.tsx` - D3.js diagrams
- `/packages/frontend/src/components/CEMatrix/AddEventDialog.tsx` - Add commissioning event
- `/packages/frontend/src/components/CEMatrix/AddFailureModeDialog.tsx` - Add failure
- `/packages/frontend/src/components/CEMatrix/ComponentEffectCell.tsx` - Editable cell
- `/packages/frontend/src/hooks/useCEMatrix.ts` - React Query hooks
- `/packages/frontend/src/utils/rpn-colors.ts` - RPN color scheme
- `/packages/frontend/src/utils/pdf-export.ts` - PDF generation

### Shared
- `/packages/shared/src/types/cause-effect.ts` - TypeScript interfaces
- `/packages/shared/src/types/component.ts` - Component types
- `/packages/shared/src/constants/cause-types.ts` - Enums and constants

### E2E Tests
- `/packages/e2e/tests/ce-matrix/commissioning-view.spec.ts` - Test commissioning UI
- `/packages/e2e/tests/ce-matrix/failure-analysis.spec.ts` - Test FMEA UI
- `/packages/e2e/tests/ce-matrix/visualization.spec.ts` - Test D3.js
- `/packages/e2e/tests/ce-matrix/pdf-export.spec.ts` - Test PDF generation

## Key Decisions

### Decision 1: Single Data Model with Discriminator
**Choice:** One `cause_effect_links` table serves both commissioning and failure analysis
**Discriminator:** `cause_type` field → COMMISSIONING_EVENT | FAILURE_MODE | OPERATOR_ACTION
**Rationale:**
- Boss wants "single source of truth"
- No duplicate data entry
- Engineers can cross-reference same event in both views
- Simplifies database queries and reporting

**Alternatives Rejected:**
- ❌ Separate tables for commissioning vs failures → Would create data duplication
- ❌ Single table with nullable fields → Too many NULLs, confusing schema
- ✅ Single table with discriminator + view-specific fields → Clean, extensible

### Decision 2: Three Separate UI Views from Same Data
**Views:**
1. **Commissioning View** (Boss) - Table format, components as columns
2. **Failure Analysis View** (Engineers) - 5Ms grouping, RPN sorting
3. **Visualization View** (Both) - D3.js fishbone + flow diagrams

**Rationale:**
- Different stakeholders need different mental models
- Boss is used to "IF-THEN" commissioning logic (deterministic)
- Engineers need "WHAT-IF" failure analysis (probabilistic)
- Both perspectives are valid and complementary
- Same underlying data prevents inconsistencies

### Decision 3: Auto-Link Failure Modes to Risk Assessments
**Integration Pattern:** 1:1 relationship
**When:** Creating a FAILURE_MODE in C&E matrix → Auto-create skeleton risk assessment
**Fields Auto-Populated:**
- Failure mode description → Risk assessment name
- Severity from C&E → Initial severity in risk assessment
- Occurrence from C&E → Initial occurrence in risk assessment
- Component reference → Risk assessment scope

**Rationale:**
- Prevents overlap between C&E matrix and risk assessment modules
- Ensures consistency (one RPN source of truth)
- Engineers can start with C&E matrix (visual) then refine in risk assessment (detailed)
- Linking preserves traceability

**Sync Behavior:**
- C&E matrix is primary for RPN values
- Risk assessment provides detailed analysis (controls, detectability)
- Changes in risk assessment sync back to C&E matrix
- Breaking link requires confirmation (prevents accidents)

### Decision 4: Database-Calculated RPN
**Implementation:** PostgreSQL GENERATED ALWAYS AS column
```sql
rpn INTEGER GENERATED ALWAYS AS (
  CASE WHEN severity IS NOT NULL AND occurrence IS NOT NULL
  THEN severity * occurrence
  ELSE NULL END
) STORED
```

**Rationale:**
- Ensures consistency (no manual calculation errors)
- Fast queries (indexed stored value, not computed on read)
- Impossible to enter incorrect RPN
- Database is source of truth

**Trade-off:**
- Can't manually override RPN (must change S or O)
- Acceptable because formula is universal (RPN = S × O × D, but D comes from risk assessment)

### Decision 5: Commissioning Events Generate Tests Automatically
**Pattern:** Event creation → Test template auto-generated
**Test Template:**
- Preconditions: System state before event
- Action: Event trigger (press button, cycle power, etc.)
- Expected Results: One assertion per affected component
- Pass Criteria: All component effects match expected state

**Rationale:**
- Boss wants commissioning verification automated
- Tests ensure "IF-THEN" logic works as designed
- Manual test creation is error-prone
- Templates are editable (engineers can refine)

### Decision 6: Cascading Effects as Separate Cause Links
**Pattern:** Effect can trigger another cause
**Implementation:** `is_cascading` flag on `cause_effects` + optional `triggers_cause_id`
**Example:**
```
Cause: Motor Driver Fails
  → Effect: Grinder Stops (cascading)
    → Cause: Grinder Stopped (new link)
      → Effect: Dust Collection Fails
      → Effect: Position Tracking Lost
```

**Rationale:**
- Captures complex failure modes
- Enables "failure tree analysis" visualization
- Important for SpaceX robot (highly interconnected systems)
- Prevents circular dependencies (validation rule)

### Decision 7: Component Hierarchy (Tree Structure)
**Schema:** `parent_component_id` self-reference
**Example:**
```
Robot System (root)
├── Juicebox (power supply)
│   ├── 72V Converter
│   └── Emergency Stop Circuit
├── Grinding Head
│   ├── Motor Driver
│   ├── Servo Encoder
│   └── Grinding Wheel
└── Robot Arm
    ├── Joint 1 (Shoulder)
    ├── Joint 2 (Elbow)
    └── Joint 3 (Wrist)
```

**Rationale:**
- Matches real system architecture
- Enables hierarchical failure analysis (subsystem view)
- Supports "roll-up" RPN calculations (highest risk subsystem)
- Future: Drill-down from system → subsystem → component

### Decision 8: PDF Export Format Matches Boss's Excel Template
**Reference:** SpaceX R1 sheet format
**Layout:**
- Landscape orientation (fits 50+ components)
- Components as columns (headers rotated 45° for space)
- Events as rows (left-aligned, bold)
- Cells show expected state text
- Color-coded: Green (verified), Red (failed), Gray (not tested)
- Header: Project name, date, revision, sign-off section
- Footer: Page numbers, "Generated by FMEASTUDIO"

**Rationale:**
- Boss is familiar with this format (low learning curve)
- Printable for meetings/sign-offs
- Matches industry standard commissioning documents
- SVG export available for engineers who want interactive version

## Database Schema

### Components Table
```sql
CREATE TABLE components (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  name VARCHAR(255) NOT NULL,
  type VARCHAR(50) NOT NULL CHECK (type IN ('MECHANICAL', 'ELECTRICAL', 'SOFTWARE', 'NETWORK', 'SENSOR', 'ACTUATOR')),
  description TEXT,
  parent_component_id UUID REFERENCES components(id) ON DELETE SET NULL,
  position INTEGER DEFAULT 0,  -- For UI column ordering
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW(),

  UNIQUE(project_id, name),
  CHECK (id != parent_component_id)  -- Prevent self-reference
);

CREATE INDEX idx_components_project ON components(project_id);
CREATE INDEX idx_components_parent ON components(parent_component_id);
```

### Cause-Effect Links Table
```sql
CREATE TABLE cause_effect_links (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,

  -- Discriminator
  cause_type VARCHAR(50) NOT NULL CHECK (cause_type IN ('COMMISSIONING_EVENT', 'FAILURE_MODE', 'OPERATOR_ACTION')),

  -- Core fields (all types)
  cause_description TEXT NOT NULL,
  cause_component_id UUID REFERENCES components(id) ON DELETE SET NULL,
  notes TEXT,

  -- For FAILURE_MODE (FMEA analysis)
  category_5m VARCHAR(50) CHECK (category_5m IN ('Man', 'Machine', 'Material', 'Method', 'Measurement')),
  severity INTEGER CHECK (severity BETWEEN 1 AND 10),
  occurrence INTEGER CHECK (occurrence BETWEEN 1 AND 10),
  rpn INTEGER GENERATED ALWAYS AS (
    CASE WHEN severity IS NOT NULL AND occurrence IS NOT NULL
    THEN severity * occurrence
    ELSE NULL END
  ) STORED,

  -- For COMMISSIONING_EVENT (testing)
  is_testable BOOLEAN DEFAULT FALSE,
  test_procedure TEXT,
  verification_status VARCHAR(50) CHECK (verification_status IN ('NOT_TESTED', 'IN_PROGRESS', 'PASS', 'FAIL', 'BLOCKED')),
  last_test_date TIMESTAMP,

  -- Traceability
  linked_risk_assessment_id UUID REFERENCES risk_assessments(id) ON DELETE SET NULL,
  linked_requirement_id UUID REFERENCES requirements(id) ON DELETE SET NULL,
  linked_user_story_id UUID REFERENCES user_stories(id) ON DELETE SET NULL,
  linked_mitigation_id UUID REFERENCES mitigations(id) ON DELETE SET NULL,

  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW(),
  created_by UUID REFERENCES users(id)
);

CREATE INDEX idx_ce_links_project ON cause_effect_links(project_id);
CREATE INDEX idx_ce_links_type ON cause_effect_links(project_id, cause_type);
CREATE INDEX idx_ce_links_rpn ON cause_effect_links(project_id, rpn DESC) WHERE rpn IS NOT NULL;
CREATE INDEX idx_ce_links_verification ON cause_effect_links(project_id, verification_status);
```

### Cause-Effects Junction Table
```sql
CREATE TABLE cause_effects (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  cause_link_id UUID NOT NULL REFERENCES cause_effect_links(id) ON DELETE CASCADE,
  affected_component_id UUID NOT NULL REFERENCES components(id) ON DELETE CASCADE,

  effect_description TEXT NOT NULL,
  expected_state VARCHAR(255),  -- "Off", "Stops", "Retracts", "Error state", etc.

  -- Cascading support
  is_cascading BOOLEAN DEFAULT FALSE,
  triggers_cause_id UUID REFERENCES cause_effect_links(id) ON DELETE SET NULL,

  created_at TIMESTAMP DEFAULT NOW(),

  UNIQUE(cause_link_id, affected_component_id),
  CHECK (cause_link_id != triggers_cause_id)  -- Prevent immediate circular reference
);

CREATE INDEX idx_effects_cause ON cause_effects(cause_link_id);
CREATE INDEX idx_effects_component ON cause_effects(affected_component_id);
CREATE INDEX idx_effects_cascading ON cause_effects(is_cascading) WHERE is_cascading = TRUE;
```

## Integration Points

### With Risk Assessments Module
- **1:1 Link:** FAILURE_MODE creates skeleton risk assessment
- **Sync:** RPN values sync bidirectionally
- **Navigation:** Click RPN in C&E matrix → Opens risk assessment detail
- **Validation:** Deleting C&E failure asks about orphaning risk assessment

### With User Stories Module
- **Linkage:** C&E events can validate user story acceptance criteria
- **Example:** User story "Emergency stop halts all operations" → Links to "E-Stop Activation" commissioning event
- **Coverage:** Dashboard shows which stories have C&E verification

### With Mitigations Module
- **Linkage:** FAILURE_MODE with high RPN prompts "Create Mitigation?"
- **Display:** Failure analysis view shows mitigation status per failure
- **Impact:** Mitigation reduces RPN → Color changes in C&E matrix

### With Tests Module
- **Auto-Generation:** COMMISSIONING_EVENT → Auto-creates test template
- **Status Sync:** Test execution updates `verification_status` in C&E matrix
- **Bidirectional:** Failed C&E test creates corrective action item

### With Requirements Module
- **Traceability:** All C&E links should trace to HLRs
- **Anti-Over-Engineering:** Unlinked C&E events show warning in dashboard
- **Coverage:** Requirements dashboard shows C&E coverage %

### With Dashboard Module
- **RPN Alerts:** High RPN failures show as dashboard alerts
- **Verification Status:** Commissioning test progress shown
- **Top Risks:** C&E failures sorted by RPN in dashboard widget

### With Export Module
- **PDF:** Commissioning matrix export for boss sign-off
- **SVG/PNG:** D3.js diagrams export for documentation
- **CSV:** Raw data export for external analysis
- **Excel:** Round-trip SpaceX format (import → edit → export)

## Dependencies

### External Libraries
```json
{
  "@mui/material": "^7.3.0",
  "@mui/x-data-grid": "^7.3.0",
  "d3": "^7.9.0",
  "@types/d3": "^7.4.3",
  "svg2pdf.js": "^2.2.4",
  "jspdf": "^2.5.2",
  "react-hook-form": "^7.62.0",
  "yup": "^1.7.0",
  "@tanstack/react-query": "^5.85.0",
  "zustand": "^5.0.7"
}
```

### Internal Modules (Required)
- ✅ Projects (base entity)
- ✅ Requirements (traceability)
- ✅ User Stories (acceptance criteria)
- ✅ Risk Assessments (1:1 integration)
- ✅ Mitigations (linking)
- ✅ Tests (auto-generation)

## Technical Constraints

### Performance
- Must render 50+ components × 100+ events = 5,000 cells in <2 seconds
- RPN filtering/sorting must be <500ms
- D3.js must handle 10+ level cascading chains smoothly
- WebSocket updates must not cause UI flicker

### Browser Support
- Chrome 90+ (primary)
- Edge 90+ (secondary)
- Firefox 88+ (secondary)
- Safari 14+ (low priority, no iOS requirement)

### Data Limits
- Max 100 components per project (SpaceX robot has ~50)
- Max 500 commissioning events per project
- Max 200 failure modes per project
- Max 10 cascade levels (prevent infinite loops)

### Security
- Role-based access: View, Edit, Delete C&E data
- Audit log: Track who changed what RPN values
- No client-side RPN calculation (database only, prevent tampering)

## Reference Materials

### SpaceX Project Files
- **Excel:** `/srv/sambashare/FMEASTUDIO/Project Input/271 008 003 REV1 Cause and Effect Matrix.xlsx`
  - R0 sheet: Detailed component-level failure analysis
  - R1 sheet: Boss's preferred simplified commissioning format
- **Risk Analysis:** `/srv/sambashare/FMEASTUDIO/Project Input/271 008 002 REV1 Risk Analysis.xlsx`

### FMEASTUDIO Design Docs
- **Architecture:** `~/dev/active/fmeastudio-initial-design/architecture-review.md`
- **C&E Design:** `~/dev/active/fmeastudio-initial-design/cause-effect-matrix-design.md`
- **Main Context:** `~/dev/active/fmeastudio-initial-design/fmeastudio-initial-design-context.md`

### Code Examples (Other Projects)
- **D3.js Patterns:** `/home/nicktrevean/PROJECTS/PROJECTREPORTER/packages/frontend/src/components/GanttChart.tsx`
- **Material-UI DataGrid:** `/home/nicktrevean/PROJECTS/CELOXISCLAUDE/packages/frontend/src/components/`
- **Prisma Schema:** `/home/nicktrevean/PROJECTS/PROJECTREPORTER/packages/backend/prisma/schema.prisma`

## Example Data (SpaceX Robot)

### Sample Components
```
1. Juicebox (ELECTRICAL)
2. Grinding Head (MECHANICAL)
3. Vacuum Pump (MECHANICAL)
4. Robot Arm (MECHANICAL)
5. PLC (SOFTWARE)
6. Network Switch (NETWORK)
7. E-Stop Button (ELECTRICAL)
8. Motor Driver (ELECTRICAL)
9. Servo Encoder (SENSOR)
10. Force Sensor (SENSOR)
```

### Sample Commissioning Event
```
Cause Type: COMMISSIONING_EVENT
Description: "E-Stop Activation"
Effects:
  - Juicebox: "Off"
  - Grinding Head: "Stops"
  - Vacuum Pump: "Off"
  - Robot Arm: "Retracts to safe position"
  - PLC: "Enter safe state"
  - Network Switch: "-" (no change)
Is Testable: TRUE
Verification Status: PASS
```

### Sample Failure Mode
```
Cause Type: FAILURE_MODE
Description: "Motor driver fails"
Component: Motor Driver
Category 5M: Machine
Severity: 8 (loss of grinding capability)
Occurrence: 4 (occasional failures in similar hardware)
RPN: 32
Effects:
  - Grinding Head: "Stops immediately"
  - Robot Arm: "Position lost" (cascading)
  - Vacuum Pump: "Continues running" (no effect)
  - PLC: "Error state"
Linked Risk Assessment: risk-001
Linked Mitigation: mit-005 (Add redundant motor driver)
```

---

**Last Updated:** 2025-11-04
**Status:** Context Complete, Ready for Implementation
