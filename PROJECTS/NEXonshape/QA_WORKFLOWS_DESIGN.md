# NEXonshape QA Workflows - Design Document

**Created**: 2025-11-13
**Version**: 1.0

## Overview

This document outlines the design for two key QA workflows using the Onshape API:
1. **Automated Drawing Generation** - Generate PDF drawings when parts/assemblies are released
2. **Design Decision Log Integration** - Link engineering decisions to Onshape parts via a local database

---

## Use Case 1: Automated Drawing Generation on Release

### Problem Statement

When parts or assemblies are released for manufacturing, engineering drawings must be generated as PDFs and distributed to the QA and manufacturing teams. Currently this is a manual, error-prone process.

### Solution

Automate drawing PDF generation triggered by Onshape release events, ensuring:
- Immediate availability of drawings upon release
- Consistent file naming and organization
- Audit trail of what was generated and when
- QA team notification

### Architecture

```
┌─────────────────┐
│ Onshape Release │ (Engineer creates release)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Webhook Trigger │ (Release.created event)
└────────┬────────┘
         │
         ▼
┌─────────────────────────────┐
│ NEXonshape Release Handler  │
│                             │
│ 1. Validate release event   │
│ 2. Get released items       │
│ 3. Find associated drawings │
│ 4. Export drawings to PDF   │
│ 5. Store in folder structure│
│ 6. Update tracking DB       │
│ 7. Notify QA team           │
└─────────────────────────────┘
         │
         ▼
┌─────────────────────────────┐
│ Manufacturing Folder        │
│                             │
│ /releases/                  │
│   ├── PROJ-001/             │
│   │   ├── R1.0/             │
│   │   │   ├── PART-123.pdf  │
│   │   │   ├── ASM-456.pdf   │
│   │   │   └── manifest.json │
│   │   └── R1.1/             │
│   └── PROJ-002/             │
└─────────────────────────────┘
```

### Onshape API Endpoints Required

**1. Webhooks**
- `POST /api/webhooks` - Register webhook for release events
- Webhook event: `release.created` or `release.updated`

**2. Release Management**
- `GET /api/releases/{rid}` - Get release details
- `GET /api/releases/{rid}/items` - Get items in release (parts/assemblies)

**3. Documents & Elements**
- `GET /api/documents/{did}` - Get document info
- `GET /api/documents/{did}/w/{wid}/elements` - List elements (find drawings)

**4. Drawing Export**
- `POST /api/drawings/d/{did}/w/{wid}/e/{eid}/export` - Export drawing to PDF
- Method: Asynchronous translation (polling for completion)

**5. Metadata**
- `GET /api/metadata/d/{did}/w/{wid}/e/{eid}` - Get part/assembly metadata
- Used to link drawings to parts

### Data Flow

```python
# Webhook receives event
{
  "event": "release.created",
  "releaseId": "abc123",
  "documentId": "doc456",
  "workspaceId": "wks789",
  "timestamp": "2025-11-13T10:30:00Z",
  "userId": "user001"
}

# Get release details
release = client.releases.get("abc123")
# {
#   "id": "abc123",
#   "name": "R1.0",
#   "description": "Initial release for manufacturing",
#   "items": ["part-001", "part-002", "asm-001"]
# }

# For each released item, find drawings
for item in release.items:
    drawings = find_drawings_for_part(item)
    for drawing in drawings:
        pdf_data = client.drawings.export_pdf(
            document_id=drawing.document_id,
            workspace_id=drawing.workspace_id,
            element_id=drawing.element_id
        )
        save_pdf(pdf_data, f"/releases/{project}/{release.name}/{item.name}.pdf")
```

### Folder Structure & Naming

```
/manufacturing_releases/
├── manifest.json           # Master index of all releases
├── PROJ-001-Robot-Arm/
│   ├── R1.0_2025-11-13/
│   │   ├── manifest.json   # Release metadata
│   │   ├── PART-ARM-001_Shoulder-Joint.pdf
│   │   ├── PART-ARM-002_Elbow-Joint.pdf
│   │   ├── ASM-ARM-100_Complete-Arm.pdf
│   │   └── BOM.csv         # Bill of Materials
│   └── R1.1_2025-11-20/
│       ├── manifest.json
│       └── ...
└── PROJ-002-Gripper/
    └── R1.0_2025-11-15/
        └── ...
```

**Manifest JSON Format:**
```json
{
  "release_id": "abc123",
  "release_name": "R1.0",
  "project": "PROJ-001-Robot-Arm",
  "timestamp": "2025-11-13T10:30:00Z",
  "engineer": "john.doe@company.com",
  "items": [
    {
      "type": "part",
      "name": "PART-ARM-001",
      "description": "Shoulder Joint Assembly",
      "drawing_file": "PART-ARM-001_Shoulder-Joint.pdf",
      "onshape_url": "https://cad.onshape.com/documents/...",
      "part_number": "ARM-001-R1",
      "revision": "R1.0"
    }
  ],
  "qa_status": "pending",
  "notified": ["qa-team@company.com", "manufacturing@company.com"]
}
```

### Notification System

**Email Template:**
```
Subject: [QA Review Required] Release R1.0 - PROJ-001-Robot-Arm

A new release has been created and drawings are ready for review:

Project: PROJ-001-Robot-Arm
Release: R1.0
Released by: John Doe
Release date: 2025-11-13 10:30 AM

Items in release:
- PART-ARM-001: Shoulder Joint Assembly
- PART-ARM-002: Elbow Joint Assembly
- ASM-ARM-100: Complete Arm Assembly

Drawings location:
/manufacturing_releases/PROJ-001-Robot-Arm/R1.0_2025-11-13/

Action required:
1. Review drawings for completeness
2. Verify dimensions and tolerances
3. Approve for manufacturing

Review link: http://qa-portal.company.com/releases/abc123
```

### Error Handling

**Scenarios to handle:**
1. **Drawing not found** - Part released but no drawing exists
   - Log warning, notify engineer, skip that item
2. **Export fails** - PDF generation error
   - Retry 3 times, then alert engineer
3. **Webhook delivery failure** - Webhook times out
   - Onshape retries automatically, ensure idempotency
4. **Storage failure** - Cannot write PDF to disk
   - Alert IT, queue for retry

### Database Schema (Tracking)

```sql
-- Track release processing
CREATE TABLE release_processing (
    id SERIAL PRIMARY KEY,
    release_id VARCHAR(50) UNIQUE NOT NULL,
    release_name VARCHAR(100),
    project VARCHAR(100),
    document_id VARCHAR(50),
    workspace_id VARCHAR(50),
    status VARCHAR(20), -- pending, processing, completed, failed
    created_at TIMESTAMP DEFAULT NOW(),
    processed_at TIMESTAMP,
    error_message TEXT
);

-- Track individual drawing exports
CREATE TABLE drawing_exports (
    id SERIAL PRIMARY KEY,
    release_id VARCHAR(50) REFERENCES release_processing(release_id),
    item_type VARCHAR(20), -- part, assembly
    item_name VARCHAR(100),
    part_number VARCHAR(50),
    drawing_element_id VARCHAR(50),
    pdf_filename VARCHAR(255),
    pdf_path TEXT,
    exported_at TIMESTAMP,
    file_size_bytes BIGINT,
    checksum VARCHAR(64) -- SHA256 of PDF for integrity
);

-- Track notifications
CREATE TABLE release_notifications (
    id SERIAL PRIMARY KEY,
    release_id VARCHAR(50) REFERENCES release_processing(release_id),
    recipient_email VARCHAR(255),
    notification_type VARCHAR(50), -- email, slack, etc.
    sent_at TIMESTAMP,
    status VARCHAR(20) -- sent, failed, pending
);
```

---

## Use Case 2: Design Decision Log Integration

### Problem Statement

Engineering decisions (why a design choice was made, what alternatives were considered, who approved it) are critical for:
- Future engineers understanding design rationale
- Quality audits and compliance
- Preventing repeated mistakes
- Traceability for recalls or failures

Currently these decisions live in:
- Email threads (lost)
- Meeting notes (scattered)
- Engineer's heads (undocumented)

### Solution

Create a bidirectional integration between Onshape parts and a local Design Decision Database:
- Engineers log decisions in database, linked to specific parts
- Decisions are referenced in Onshape via custom metadata
- QA can query decisions when reviewing designs
- Audit trail is maintained

### Architecture

```
┌────────────────────────────────────────────────────┐
│              Onshape CAD System                    │
│                                                    │
│  Part: PART-ARM-001                                │
│  Custom Metadata:                                  │
│    - decision_ids: ["DEC-001", "DEC-005"]          │
│    - decision_summary: "Material selection..."     │
│    - last_decision_date: "2025-11-10"              │
└────────────────┬───────────────────────────────────┘
                 │
                 │ ◄──── Sync via NEXonshape API ────►
                 │
                 ▼
┌────────────────────────────────────────────────────┐
│          Design Decision Database                  │
│              (PostgreSQL)                          │
│                                                    │
│  Table: design_decisions                           │
│    - decision_id: "DEC-001"                        │
│    - onshape_part_id: "part-arm-001"               │
│    - decision_type: "Material Selection"           │
│    - description: "Selected 7075-T6 aluminum..."   │
│    - rationale: "High strength-to-weight ratio..." │
│    - alternatives_considered: [...]                │
│    - approved_by: "john.doe@company.com"           │
│    - decision_date: "2025-11-10"                   │
└────────────────────────────────────────────────────┘
```

### Workflow 1: Log Decision → Update Onshape

**Engineer creates decision:**
```python
# Via CLI or Web UI
decision = {
    "decision_id": "DEC-001",
    "part_number": "PART-ARM-001",
    "onshape_part_id": "xyz789",  # From Onshape
    "decision_type": "Material Selection",
    "description": "Select aluminum alloy for shoulder joint",
    "rationale": "7075-T6 provides optimal strength-to-weight ratio...",
    "alternatives": [
        {"material": "6061-T6", "rejected_reason": "Insufficient strength"},
        {"material": "Steel", "rejected_reason": "Too heavy"}
    ],
    "approved_by": "john.doe@company.com",
    "decision_date": "2025-11-10"
}

# Save to database
db.decisions.create(decision)

# Update Onshape metadata
client.metadata.update_part(
    part_id="xyz789",
    metadata={
        "decision_ids": ["DEC-001"],  # Append to existing
        "last_decision": "Material selection - 7075-T6",
        "last_decision_date": "2025-11-10"
    }
)
```

### Workflow 2: View Decisions in Onshape

**QA reviewer sees part in Onshape:**
- Custom metadata field shows: `decision_ids: ["DEC-001", "DEC-005"]`
- Clicks link → Opens decision viewer
- Sees full decision history with rationale

**Implementation:**
```python
# Get part metadata from Onshape
metadata = client.metadata.get_part(part_id="xyz789")

# Extract decision IDs
decision_ids = metadata.get("decision_ids", [])

# Fetch decisions from database
decisions = db.decisions.query(decision_id__in=decision_ids)

# Display in UI
for decision in decisions:
    print(f"{decision.decision_type}: {decision.description}")
    print(f"Rationale: {decision.rationale}")
    print(f"Approved by: {decision.approved_by}")
```

### Workflow 3: Search Decisions

**Use cases:**
- "Show me all material selection decisions"
- "What parts use 7075-T6 aluminum?"
- "Show decisions made last month"
- "Find all decisions by John Doe"

```python
# Search database
decisions = db.decisions.search(
    decision_type="Material Selection",
    material="7075-T6"
)

# For each decision, get Onshape part details
for decision in decisions:
    part = client.parts.get(decision.onshape_part_id)
    print(f"{part.name} uses 7075-T6 because: {decision.rationale}")
```

### Database Schema

```sql
-- Main decisions table
CREATE TABLE design_decisions (
    id SERIAL PRIMARY KEY,
    decision_id VARCHAR(50) UNIQUE NOT NULL,

    -- Onshape linkage
    onshape_document_id VARCHAR(50),
    onshape_part_id VARCHAR(50),
    onshape_element_id VARCHAR(50),
    part_number VARCHAR(100),
    part_name VARCHAR(255),

    -- Decision details
    decision_type VARCHAR(100), -- Material, Geometry, Process, etc.
    title VARCHAR(255),
    description TEXT,
    rationale TEXT,

    -- Approval & tracking
    created_by VARCHAR(255),
    approved_by VARCHAR(255),
    decision_date DATE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    -- Metadata
    tags TEXT[], -- {material, critical, cost-driven}
    priority VARCHAR(20), -- low, medium, high, critical
    status VARCHAR(20) -- draft, approved, superseded
);

-- Alternatives considered
CREATE TABLE decision_alternatives (
    id SERIAL PRIMARY KEY,
    decision_id VARCHAR(50) REFERENCES design_decisions(decision_id),
    alternative_name VARCHAR(255),
    description TEXT,
    rejected_reason TEXT,
    estimated_cost DECIMAL(10,2),
    evaluated_by VARCHAR(255),
    evaluation_date DATE
);

-- Attachments (calculations, simulations, test results)
CREATE TABLE decision_attachments (
    id SERIAL PRIMARY KEY,
    decision_id VARCHAR(50) REFERENCES design_decisions(decision_id),
    attachment_type VARCHAR(50), -- calc, simulation, test, document
    filename VARCHAR(255),
    file_path TEXT,
    file_size_bytes BIGINT,
    uploaded_by VARCHAR(255),
    uploaded_at TIMESTAMP DEFAULT NOW(),
    description TEXT
);

-- Decision history (track changes)
CREATE TABLE decision_history (
    id SERIAL PRIMARY KEY,
    decision_id VARCHAR(50) REFERENCES design_decisions(decision_id),
    changed_by VARCHAR(255),
    changed_at TIMESTAMP DEFAULT NOW(),
    change_type VARCHAR(50), -- created, updated, approved, superseded
    old_value JSONB,
    new_value JSONB,
    change_reason TEXT
);

-- Link decisions together (one decision supersedes another)
CREATE TABLE decision_relationships (
    id SERIAL PRIMARY KEY,
    parent_decision_id VARCHAR(50) REFERENCES design_decisions(decision_id),
    child_decision_id VARCHAR(50) REFERENCES design_decisions(decision_id),
    relationship_type VARCHAR(50), -- supersedes, relates-to, depends-on
    created_at TIMESTAMP DEFAULT NOW()
);
```

### Onshape Custom Metadata Properties

**Part-level metadata fields to create in Onshape:**
```json
{
  "decision_ids": "DEC-001,DEC-005,DEC-012",
  "decision_count": "3",
  "last_decision_type": "Material Selection",
  "last_decision_summary": "Selected 7075-T6 for strength-to-weight",
  "last_decision_date": "2025-11-10",
  "decision_link": "http://decisions.company.com/parts/PART-ARM-001"
}
```

### API Sync Strategy

**Option 1: Real-time sync (Recommended)**
- Engineer logs decision → Immediately update Onshape metadata
- Webhook from Onshape → Update local DB if metadata changed externally

**Option 2: Periodic sync**
- Every 1 hour, sync decisions to Onshape
- Every 1 hour, check for metadata changes in Onshape

**Option 3: On-demand sync**
- Sync only when user requests it
- Good for low-volume usage

### User Interface Options

**1. Web Portal**
```
┌─────────────────────────────────────────────────┐
│  Design Decision Portal                         │
├─────────────────────────────────────────────────┤
│  Search: [Material Selection    ] [Search]      │
│                                                 │
│  Filters:                                       │
│  ☐ My Decisions                                 │
│  ☐ Pending Approval                             │
│  ☑ Approved                                      │
│  ☐ Last 30 days                                 │
├─────────────────────────────────────────────────┤
│  Results:                                       │
│                                                 │
│  DEC-001 | Material Selection | PART-ARM-001   │
│  Selected 7075-T6 aluminum for shoulder joint   │
│  Approved by: john.doe | 2025-11-10             │
│  [View Details] [View in Onshape]               │
│                                                 │
│  DEC-005 | Geometry Optimization | PART-ARM-002 │
│  Reduced wall thickness from 5mm to 3mm         │
│  Approved by: jane.smith | 2025-11-12           │
│  [View Details] [View in Onshape]               │
└─────────────────────────────────────────────────┘
```

**2. CLI Tool**
```bash
# Create decision
nexonshape decisions create \
  --part PART-ARM-001 \
  --type "Material Selection" \
  --description "Select aluminum alloy" \
  --rationale "High strength-to-weight ratio required"

# Link decision to Onshape
nexonshape decisions link DEC-001 --part-id xyz789

# Search decisions
nexonshape decisions search --type "Material Selection"

# Export decision report
nexonshape decisions export DEC-001 --format pdf
```

**3. Onshape Extension (Advanced)**
- Embed decision viewer directly in Onshape UI
- Click part → See decisions in side panel
- Create decisions without leaving Onshape

---

## Implementation Roadmap

### Phase 1: Foundation (Week 1)
**Goal:** Basic Onshape API integration
- ✅ Authentication (API keys)
- ✅ Document/Part/Assembly operations
- ✅ Metadata read/write
- ✅ Basic export (PDF, STEP)

### Phase 2: Drawing Automation (Week 2)
**Goal:** Automated drawing generation
- Webhook registration and handling
- Release management API integration
- Drawing export to PDF
- Folder structure and manifest generation
- Basic notification system (email)

### Phase 3: Decision Database (Week 3)
**Goal:** Local decision tracking
- PostgreSQL database setup
- Decision CRUD operations
- CLI tool for decision management
- Basic sync to Onshape metadata

### Phase 4: Integration & UI (Week 4)
**Goal:** Bidirectional sync and user interface
- Webhook for Onshape metadata changes
- Web portal for decision management
- Advanced search and filtering
- Decision reports (PDF export)

### Phase 5: QA Workflow (Week 5)
**Goal:** Complete QA integration
- Release → Drawing → QA notification flow
- Decision review during QA process
- Approval workflows
- Audit trail and compliance reporting

---

## Technical Stack

### Backend
```python
# Core dependencies
{
  "fastapi": "^0.104.0",        # API server for webhooks
  "requests": "^2.31.0",        # Onshape API client
  "sqlalchemy": "^2.0.0",       # Database ORM
  "psycopg2": "^2.9.0",         # PostgreSQL driver
  "pydantic": "^2.5.0",         # Data validation
  "celery": "^5.3.0",           # Background tasks (PDF generation)
  "redis": "^5.0.0",            # Celery broker
  "pytest": "^7.4.0",           # Testing
}
```

### Database
- PostgreSQL 15+ (decision database)
- Redis (task queue for background jobs)

### File Storage
- Local filesystem (for PDF storage)
- Or S3-compatible storage (MinIO, AWS S3)

### Notifications
- SMTP for email
- Optional: Slack webhooks

---

## Security Considerations

1. **Onshape API Keys**
   - Store in environment variables or secrets manager
   - Never commit to git
   - Rotate every 90 days

2. **Webhook Verification**
   - Verify webhook signatures from Onshape
   - Use HTTPS for webhook endpoint
   - Implement rate limiting

3. **Database Access**
   - Use connection pooling
   - Encrypted connections (SSL)
   - Regular backups

4. **PDF Storage**
   - Access control (only authorized users)
   - Audit trail of who accessed what
   - Retention policy (how long to keep)

---

## Next Steps

1. **Validate assumptions**
   - Confirm Onshape has release webhooks
   - Verify drawing export API supports PDF
   - Test metadata API limits

2. **Create proof-of-concept**
   - Simple webhook receiver
   - Export one drawing to PDF
   - Write one decision to database

3. **Define decision types**
   - Material Selection
   - Geometry Optimization
   - Manufacturing Process
   - Cost Reduction
   - Safety/Compliance
   - (What others do you need?)

4. **Define approval workflow**
   - Who approves decisions?
   - What constitutes approval?
   - How are decisions superseded?

---

**Questions for Discussion:**

1. **Drawing automation:**
   - How are drawings currently linked to parts? (Naming convention? Metadata?)
   - What format for drawing PDFs? (Single page? Multi-page?)
   - Where should PDFs be stored? (Network share? S3? Both?)

2. **Decision logging:**
   - What decision types are most common in your workflow?
   - Who should approve decisions? (Lead engineer? Manager? QA?)
   - Should decisions be required for certain changes? (Material change = must log decision)

3. **Integration:**
   - Do you have an existing QA portal/system?
   - Preferred notification method? (Email? Slack? Teams?)
   - Any compliance requirements? (ISO 9001? FDA? Aerospace?)
