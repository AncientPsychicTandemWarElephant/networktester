# Cause & Effect Matrix - Design Specification

## Overview

The Cause & Effect (C&E) Matrix in FMEASTUDIO serves **dual purposes**:
1. **Commissioning Logic Verification** - Testing system behavior during startup/commissioning
2. **Failure Mode Analysis** - Analyzing how failures propagate through the system

This document defines how we integrate both use cases into a unified system.

---

## The Two Mental Models

### Model 1: Commissioning Logic Matrix (Operations/Testing)

**Purpose:** Verify that intentional actions produce expected system responses

**Example:**
```
CAUSE: "Press E-stop button"
EFFECTS:
  - Juicebox → Enters error state
  - Grinding Head → Motor stops immediately
  - Rotator → Holds position
  - Linear Actuator → Retracts to safe position
```

**Use Case:** During commissioning, operator presses E-stop and verifies all these effects occur.

**Characteristics:**
- Discrete, intentional events
- Predictable, deterministic outcomes
- Binary (either happens or doesn't)
- Used to create commissioning test procedures
- Each row = A test case

### Model 2: Failure Analysis Matrix (Safety Engineering)

**Purpose:** Analyze how failures cascade through the system

**Example:**
```
CAUSE: "Motor driver fails" (Machine - 5Ms)
EFFECTS:
  - Rear Xtrax → Can't drive (impact: 10/10)
  - Front Xtrax → Small drag from pulling failed tracks (impact: 3/10)
  - System → Requires manual recovery
RPN: 144 (High Risk)
```

**Use Case:** During design, engineer identifies failure mode and creates mitigation strategy.

**Characteristics:**
- Failure modes (things that go wrong)
- Probabilistic outcomes (might happen)
- Has severity/occurrence/detection ratings
- Used to drive FMEA risk assessments
- Each row = A potential risk

---

## Unified Data Model

### CauseEffectLink Entity

```typescript
interface CauseEffectLink {
  // Core identification
  id: string;
  project_id: string;

  // Cause classification
  cause_type: 'COMMISSIONING_EVENT' | 'FAILURE_MODE' | 'OPERATOR_ACTION';
  cause_description: string;
  cause_component_id?: string;  // Which component is the source

  // For failure modes - 5Ms categorization
  category_5m?: 'Man' | 'Machine' | 'Material' | 'Method' | 'Measurement' | null;

  // Effects (one-to-many relationship)
  effects: CauseEffect[];

  // For failure modes - FMEA data
  severity?: number;  // 1-10 (if this is a failure mode)
  occurrence?: number;  // 1-10
  rpn?: number;  // Auto-calculated

  // For commissioning events - Testing
  is_testable: boolean;
  test_procedure?: string;
  verification_status?: 'NOT_TESTED' | 'PASS' | 'FAIL' | 'BLOCKED';

  // Traceability
  linked_risk_assessment_id?: string;
  linked_requirement_id?: string;
  linked_user_story_id?: string;
  linked_mitigation_id?: string;

  // Metadata
  created_at: Date;
  updated_at: Date;
  created_by: string;
}

interface CauseEffect {
  id: string;
  cause_effect_link_id: string;

  affected_component_id: string;
  effect_description: string;
  impact_weight: number;  // 1-10 (how strongly this cause affects this component)

  is_safety_critical: boolean;
  expected_behavior?: string;  // For commissioning events
  actual_behavior?: string;  // Filled during testing

  // For commissioning verification
  verification_status?: 'NOT_VERIFIED' | 'VERIFIED' | 'FAILED';
  verified_by?: string;
  verified_date?: Date;
}

interface Component {
  id: string;
  project_id: string;
  name: string;
  type: 'MECHANICAL' | 'ELECTRICAL' | 'SOFTWARE' | 'NETWORK';
  description?: string;
  parent_component_id?: string;  // For hierarchical components
}
```

---

## Database Schema

```sql
-- Components table (subsystems, modules, devices)
CREATE TABLE components (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
  name VARCHAR(255) NOT NULL,
  type VARCHAR(50) NOT NULL, -- MECHANICAL, ELECTRICAL, SOFTWARE, NETWORK
  description TEXT,
  parent_component_id UUID REFERENCES components(id),
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW(),
  INDEX idx_project_components (project_id)
);

-- Cause-Effect Links (main table)
CREATE TABLE cause_effect_links (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id UUID REFERENCES projects(id) ON DELETE CASCADE,

  -- Cause classification
  cause_type VARCHAR(50) NOT NULL, -- COMMISSIONING_EVENT, FAILURE_MODE, OPERATOR_ACTION
  cause_description TEXT NOT NULL,
  cause_component_id UUID REFERENCES components(id),

  -- 5Ms categorization (for failure modes)
  category_5m VARCHAR(50), -- Man, Machine, Material, Method, Measurement

  -- FMEA data (for failure modes)
  severity INTEGER CHECK (severity BETWEEN 1 AND 10),
  occurrence INTEGER CHECK (occurrence BETWEEN 1 AND 10),
  rpn INTEGER GENERATED ALWAYS AS (
    CASE WHEN severity IS NOT NULL AND occurrence IS NOT NULL
    THEN severity * occurrence
    ELSE NULL END
  ) STORED,

  -- Commissioning test data
  is_testable BOOLEAN DEFAULT FALSE,
  test_procedure TEXT,
  verification_status VARCHAR(50), -- NOT_TESTED, PASS, FAIL, BLOCKED

  -- Traceability links
  linked_risk_assessment_id UUID REFERENCES risk_assessments(id),
  linked_requirement_id UUID REFERENCES high_level_requirements(id),
  linked_user_story_id UUID REFERENCES user_stories(id),
  linked_mitigation_id UUID REFERENCES mitigations(id),

  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW(),
  created_by VARCHAR(255),

  INDEX idx_project_causes (project_id, cause_type),
  INDEX idx_category (project_id, category_5m),
  INDEX idx_rpn (project_id, rpn DESC)
);

-- Cause-Effect Relationships (effects of causes)
CREATE TABLE cause_effects (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  cause_effect_link_id UUID REFERENCES cause_effect_links(id) ON DELETE CASCADE,

  affected_component_id UUID REFERENCES components(id) NOT NULL,
  effect_description TEXT NOT NULL,
  impact_weight INTEGER CHECK (impact_weight BETWEEN 1 AND 10),

  is_safety_critical BOOLEAN DEFAULT FALSE,
  expected_behavior TEXT, -- For commissioning events
  actual_behavior TEXT, -- Filled during testing

  -- Verification tracking
  verification_status VARCHAR(50), -- NOT_VERIFIED, VERIFIED, FAILED
  verified_by VARCHAR(255),
  verified_date TIMESTAMP,

  created_at TIMESTAMP DEFAULT NOW(),

  INDEX idx_cause_effects (cause_effect_link_id),
  INDEX idx_component_effects (affected_component_id)
);
```

---

## UI Views

### View 1: Commissioning Logic Matrix

**Target User:** Operations team, commissioning engineers, your boss

**Layout:** Table with causes as rows, components as columns

```
┌────────────────────────┬──────────┬────────┬───────────────┬─────────┬────────────┐
│ Cause/Event            │ Juicebox │ Tether │ Grinding Head │ Rotator │ Lin. Act.  │
├────────────────────────┼──────────┼────────┼───────────────┼─────────┼────────────┤
│ E-Stop Activation      │ Error ⚠️  │ -      │ Grinder off 🛑 │ Stops 🛑 │ Retracts ✅ │
│ Power Loss (72V)       │ No power🔴│ -      │ Grinder off 🛑 │ Stops 🛑 │ Retracts ✅ │
│ Ethernet Comms Loss    │ No Eth ⚠️ │ No comm│ Grinder off 🛑 │ Stops 🛑 │ Locked 🔒  │
│ Manual Stop Command    │ Halt ✋   │ -      │ Stops 🛑      │ Stops 🛑 │ Stops 🛑   │
│ Grinder Stall Detected │ Flags ⚠️  │ -      │ Turns off 🛑  │ -       │ Retracts ✅ │
└────────────────────────┴──────────┴────────┴───────────────┴─────────┴────────────┘

[Filter: Show only Commissioning Events] [Export to PDF] [Generate Tests]
```

**Features:**
- Click cell → View detailed expected behavior
- Click row → Generate commissioning test procedure
- Color coding:
  - 🟢 Green = Verified/Tested
  - 🟡 Yellow = Pending test
  - 🔴 Red = Failed verification
  - ⚪ Gray = Not applicable (-)
- Export → Professional commissioning test matrix PDF

**Action Buttons:**
- **Generate Test Procedures** → Auto-creates test steps for each cause
- **Print Matrix** → Boss-friendly printable format
- **Test Mode** → During commissioning, check off each verified effect

### View 2: Failure Analysis Matrix

**Target User:** Safety engineers, designers, FMEA team

**Layout:** Fishbone diagram or table grouped by 5Ms

```
CATEGORY: Machine (5Ms)
┌─────────────────────────┬───────────────────────────┬─────┬─────────────────┐
│ Failure Mode            │ Affected Components       │ RPN │ Mitigation      │
├─────────────────────────┼───────────────────────────┼─────┼─────────────────┤
│ Motor driver fails      │ Rear Xtrax → Can't drive  │ 144 │ Redundant driver│
│ Vibration excessive     │ Position → Tracking loss  │ 135 │ Kalman filter   │
│ Sensor drift            │ Grinding → Depth error    │ 120 │ Calibration SOP │
└─────────────────────────┴───────────────────────────┴─────┴─────────────────┘

CATEGORY: Material (5Ms)
┌─────────────────────────┬───────────────────────────┬─────┬─────────────────┐
│ Failure Mode            │ Affected Components       │ RPN │ Mitigation      │
├─────────────────────────┼───────────────────────────┼─────┼─────────────────┤
│ Dust accumulation       │ Camera → Obscured view    │ 72  │ Vacuum system   │
│ Material inconsistency  │ Grinder → Uneven finish   │ 63  │ Inspection proc │
└─────────────────────────┴───────────────────────────┴─────┴─────────────────┘

[Filter by RPN >100] [Group by Category] [Show Fishbone Diagram]
```

**Features:**
- Click row → Open linked Risk Assessment (full FMEA details)
- Click "Add Mitigation" → Create mitigation for this failure
- Filter by RPN threshold
- Group by 5Ms category or by affected component
- Alternative view: Fishbone diagram (D3.js)

### View 3: Integrated Flow Visualization (D3.js)

**Target User:** Everyone - visual overview of both types

**Layout:** Interactive D3.js diagram showing cascading effects

```
LEGEND:
🔵 Blue solid arrows = Normal operation / Commissioning logic
🔴 Red dashed arrows = Failure propagation
🟢 Green boxes = Mitigations that interrupt cascade
🟡 Yellow diamonds = Decision points / off-ramps

EXAMPLE:
┌─────────────┐
│  E-Stop     │ ←─── COMMISSIONING EVENT
│  Pressed    │
└──────┬──────┘
       │ 🔵 (Triggers - testable logic)
       ├──→ [Juicebox] → Error State
       ├──→ [Grinder] → Stops
       ├──→ [Rotator] → Holds Position
       └──→ [Linear Actuator] → Retracts

┌─────────────┐
│Motor Driver │ ←─── FAILURE MODE
│   Fails     │
└──────┬──────┘
       │ 🔴 (Cascades - unintentional)
       ├──→ [Rear Xtrax] → Can't Drive (RPN 144)
       ├──→ [Front Xtrax] → Small Drag
       └──→ ❌ BLOCKED BY 🟢 [Redundant Driver Mitigation]
                          └──→ Failover to backup
```

**Interactions:**
- Hover over cause → Highlight all affected components
- Click cause → Show detailed effects panel
- Shift+Drag → Zoom to region
- Toggle: Show commissioning / Show failures / Show both

---

## Workflows

### Workflow 1: Creating Commissioning Logic

**User:** Commissioning engineer

**Steps:**
1. Click "Add Commissioning Event"
2. Select cause type: "Commissioning Event"
3. Describe: "Press E-stop button"
4. Select affected components from list
5. For each component, describe expected behavior:
   - Juicebox → "Enters error state within 100ms"
   - Grinding Head → "Motor stops immediately"
   - Rotator → "Holds current position"
   - Linear Actuator → "Retracts to safe position"
6. Mark as "Testable" ✓
7. Click "Generate Test Procedures"

**System generates:**
```
TEST PROCEDURE: E-STOP-001
Title: Verify E-stop functionality across all subsystems

Prerequisites:
- System powered on and in operational state
- All components initialized
- Safety barriers in place

Test Steps:
1. Verify system in normal operation mode
2. Press E-stop button (red mushroom button on panel)
3. Start timer
4. Observe and record:
   a. Juicebox display shows ERROR within 100ms
   b. Grinding motor comes to complete stop
   c. Rotator maintains position (no drift)
   d. Linear actuator begins retraction

Expected Results:
- Juicebox error state: <100ms
- Grinding motor stop: Immediate (no coast)
- Rotator position held: ±0.5mm
- Linear actuator retraction: Initiated within 200ms

Pass Criteria: All 4 subsystems respond as expected
Fail Criteria: Any subsystem fails to respond or responds incorrectly

Evidence Required:
- Video recording of E-stop press
- Timestamps from system log
- Position measurements

Linked Requirement: R-OP-001 (Adequate safety and stop functions)
```

### Workflow 2: Creating Failure Analysis

**User:** Safety engineer

**Steps:**
1. Click "Add Failure Mode"
2. Select cause type: "Failure Mode"
3. Select component: "Motor Driver (Rear Xtrax)"
4. Describe: "Complete failure of motor driver board"
5. Select 5M category: "Machine"
6. Add effects:
   - Rear Xtrax → "Can't drive" (impact weight: 10/10, safety critical ✓)
   - Front Xtrax → "Small drag from pulling failed tracks" (impact weight: 3/10)
7. Enter FMEA ratings:
   - Severity: 8 (Major - requires manual recovery)
   - Occurrence: 3 (Possible)
   - RPN auto-calculates: 24 (Medium risk)
8. Click "Link to Risk Assessment"
9. System creates risk assessment with RPN 24
10. User adds mitigation: "Install redundant motor driver with automatic failover"

**Result:** Full FMEA chain created from C&E matrix

### Workflow 3: Commissioning Verification

**User:** Field technician during commissioning

**Steps:**
1. Open "Commissioning Logic Matrix" view
2. Select test: "E-Stop Activation"
3. Click "Start Verification Mode"
4. System highlights all expected effects in yellow
5. User performs physical test (presses E-stop)
6. User checks off each effect as verified:
   - ✅ Juicebox error state - VERIFIED (took 87ms)
   - ✅ Grinder stopped - VERIFIED (immediate stop)
   - ✅ Rotator held position - VERIFIED (drift <0.2mm)
   - ✅ Linear actuator retracted - VERIFIED (started at 165ms)
7. User enters actual behavior for any deviations
8. Click "Complete Verification"
9. System marks row as "VERIFIED" with timestamp and username

**Evidence Capture:**
- Upload photos/videos
- Attach log files
- Record measurements
- Add notes

---

## API Endpoints

### Components API

```typescript
POST   /api/projects/:projectId/components
GET    /api/projects/:projectId/components
PUT    /api/components/:id
DELETE /api/components/:id
```

### Cause-Effect Links API

```typescript
// Create cause-effect link
POST   /api/projects/:projectId/cause-effect-links
Request: {
  cause_type: 'COMMISSIONING_EVENT' | 'FAILURE_MODE',
  cause_description: string,
  cause_component_id?: string,
  category_5m?: string,
  effects: [
    {
      affected_component_id: string,
      effect_description: string,
      impact_weight: number,
      is_safety_critical: boolean
    }
  ]
}

// Get all C&E links with filters
GET    /api/projects/:projectId/cause-effect-links
Query: ?cause_type=COMMISSIONING_EVENT&category=Machine&rpn_min=100

// Update C&E link
PUT    /api/cause-effect-links/:id

// Delete C&E link
DELETE /api/cause-effect-links/:id

// Get visualization graph data
GET    /api/projects/:projectId/cause-effect-graph
Response: {
  nodes: [...],  // Components
  links: [...]   // Cause-effect relationships
}

// Generate commissioning tests
POST   /api/cause-effect-links/:id/generate-tests
Response: {
  test_procedures: [...]
}

// Verify effect during commissioning
PATCH  /api/cause-effects/:id/verify
Request: {
  verification_status: 'VERIFIED' | 'FAILED',
  actual_behavior: string,
  verified_by: string,
  evidence_urls: string[]
}
```

---

## Integration with Other FMEA Features

### Integration 1: Risk Assessments

**Link:** Failure mode C&E links auto-create risk assessments

```typescript
// When user creates failure mode in C&E matrix
cause_effect_link = {
  cause_type: 'FAILURE_MODE',
  cause_description: 'Motor driver fails',
  severity: 8,
  occurrence: 3,
  rpn: 24
}

// System automatically creates linked risk assessment
risk_assessment = {
  failure_mode: 'Motor driver fails',
  effects: 'Rear Xtrax cannot drive, manual recovery required',
  severity: 8,
  occurrence: 3,
  detection: 5,  // User fills this in risk assessment view
  rpn: 120,  // Recalculated with detection rating
  linked_cause_effect_id: cause_effect_link.id
}
```

### Integration 2: Commissioning Tests

**Link:** Commissioning events auto-generate test templates

```typescript
// From C&E commissioning event
cause_effect_link = {
  cause_type: 'COMMISSIONING_EVENT',
  cause_description: 'Press E-stop',
  effects: [
    { component: 'Juicebox', expected: 'Error state' },
    { component: 'Grinder', expected: 'Stops immediately' }
  ]
}

// System generates commissioning tests
tests = [
  {
    test_type: 'functional',
    test_name: 'E-Stop Juicebox Response',
    procedure: 'Press E-stop, verify Juicebox error state',
    linked_cause_effect_id: cause_effect_link.id
  },
  {
    test_type: 'functional',
    test_name: 'E-Stop Grinder Stop',
    procedure: 'Press E-stop, verify grinder immediate stop',
    linked_cause_effect_id: cause_effect_link.id
  }
]
```

### Integration 3: Mitigations

**Link:** Failure cascades identify where mitigations should be placed

```typescript
// Failure cascade analysis
cause_effect_link = {
  cause: 'Motor driver fails',
  effects: [
    { component: 'Rear Xtrax', effect: "Can't drive", impact: 10 },
    { component: 'Front Xtrax', effect: 'Small drag', impact: 3 }
  ]
}

// User adds mitigation to interrupt cascade
mitigation = {
  description: 'Redundant motor driver with automatic failover',
  mitigation_type: 'mechanical',
  blocks_failure_cascade: true,
  linked_cause_effect_id: cause_effect_link.id
}

// Visualization shows mitigation blocking the cascade
```

### Integration 4: User Stories & Off-Ramps

**Link:** Commissioning events link to user story sequences

```typescript
// User story: "Robot begins grinding operation"
user_story = {
  title: 'Robot begins grinding operation',
  sequence: 3
}

// Normal operation commissioning event
commissioning_event = {
  cause: 'Operator presses START GRINDING button',
  linked_user_story_id: user_story.id,
  effects: [
    { component: 'Grinder', expected: 'Starts rotation at 3000 RPM' },
    { component: 'Linear Actuator', expected: 'Extends grinding head' }
  ]
}

// Off-ramp commissioning event
off_ramp_event = {
  cause: 'Operator presses EMERGENCY STOP during grinding',
  linked_user_story_id: user_story.id,
  is_off_ramp: true,
  effects: [
    { component: 'Grinder', expected: 'Immediate stop' },
    { component: 'Linear Actuator', expected: 'Retracts to safe position' }
  ]
}
```

---

## Export Formats

### Export 1: Commissioning Test Matrix (PDF)

Traditional format your boss expects:

```
PRO-271 SPACE X GRINDER ROBOT
COMMISSIONING TEST MATRIX
Date: 2025-11-20

┌────────────────────────┬──────────┬────────┬───────────────┬─────────┐
│ Event                  │ Juicebox │ Tether │ Grinding Head │ Rotator │
├────────────────────────┼──────────┼────────┼───────────────┼─────────┤
│ E-Stop Activation      │ Error    │ -      │ Motor off     │ Holds   │
│ Power Loss (72V)       │ No power │ -      │ Motor off     │ Stops   │
│ Ethernet Comms Loss    │ No Eth   │ No comm│ Motor off     │ Stops   │
└────────────────────────┴──────────┴────────┴───────────────┴─────────┘

TEST PROCEDURES:
[Detailed test steps for each event...]

VERIFICATION RECORD:
Event: ________________  Tested By: _______________  Date: ___________
Results: ☐ PASS  ☐ FAIL  ☐ BLOCKED
Comments: _______________________________________________________
```

### Export 2: Failure Analysis Report (PDF)

Safety-focused FMEA format:

```
PRO-271 SPACE X GRINDER ROBOT
FAILURE MODE & EFFECTS ANALYSIS
Cause & Effect Matrix Extract

CATEGORY: Machine Failures

1. Motor Driver Failure
   Affected Components:
   - Rear Xtrax: Cannot drive (Impact: Critical)
   - Front Xtrax: Small drag (Impact: Minor)

   Risk Rating: RPN 144 (High)
   Mitigation: Redundant motor driver with automatic failover
   Status: Mitigated

   Linked Requirements: R-CH-002 (Traverse up to 50 ft)
   Commissioning Tests: 4 tests (2 passed, 2 pending)

2. [Next failure mode...]
```

### Export 3: Visualization (SVG/PNG)

D3.js diagram export showing both commissioning logic and failure cascades

---

## Success Metrics

### For Commissioning Engineers:
- ✅ Can print classic matrix format
- ✅ Auto-generates test procedures
- ✅ Tracks verification status during commissioning
- ✅ Evidence capture (photos, logs, measurements)

### For Safety Engineers:
- ✅ Links failure modes to FMEA risk assessments
- ✅ 5Ms categorization for root cause analysis
- ✅ RPN-based prioritization
- ✅ Clear mitigation assignment

### For Management:
- ✅ Single source of truth (replaces Excel files)
- ✅ Requirements traceability
- ✅ Professional exports for documentation
- ✅ Complete audit trail

---

**Next Steps:**
1. Implement database schema
2. Build commissioning matrix UI (table view)
3. Build failure analysis UI (fishbone view)
4. Create D3.js integrated visualization
5. Implement test procedure auto-generation
6. Add verification tracking for commissioning
