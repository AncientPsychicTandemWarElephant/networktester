# sow-246: Documentation and User Guide - Context

**Last Updated:** 2025-11-22

---

## Relevant File Paths

**New Files:**
- `/docs/USER_GUIDE_NAVIGATION.md` (NEW)
- `/docs/videos/wave-14-walkthrough.mp4` (NEW)
- `/docs/screenshots/wave14/` (NEW - directory)

**Existing Files to Update:**
- `/docs/API_DOCUMENTATION.md`
- `/CLAUDE.md`
- `/README.md`
- `/docs/ARCHITECTURE.md`

---

## Screenshot Requirements

**Capture 10+ screenshots:**

1. ComponentsPage with RelatedEntitiesPanel (Failure Modes)
2. CauseEffectPage with RelatedEntitiesPanel (Components)
3. RequirementsPage with Accordion (Components, Failures)
4. Multi-hop navigation sequence (3 screenshots)
5. Relationship Graph (full screen)
6. Traceability Matrix (4 tabs)
7. Quick Nav Sidebar (open state)
8. Entity Timeline view
9. Batch Relationship Editor modal

**Screenshot Guidelines:**
- 1920x1080 resolution
- Annotate with arrows/highlights (use draw.io or similar)
- Save as PNG (optimized)
- Descriptive filenames: `01-components-failure-modes-panel.png`

---

## Video Walkthrough Tools

**Recording:**
- OBS Studio (free, open-source)
- Loom (browser-based)
- QuickTime (Mac)

**Editing:**
- DaVinci Resolve (free)
- iMovie (Mac)
- Windows Video Editor

**Alternative:** Animated GIFs (smaller file size, auto-play)
- Use ScreenToGif (Windows)
- Use Kap (Mac)
- Convert video → GIF with ffmpeg

---

## API Documentation Format

**Template for each endpoint:**

```markdown
### GET /api/v1/components/:id/failure-modes

**Description:** Get all failure modes linked to a component.

**Parameters:**
- `id` (path, required): Component UUID
- `search` (query, optional): Filter by failure mode name
- `severity` (query, optional): Filter by min severity (1-10)

**Response (200):**
```json
{
  "failureModes": [
    {
      "id": "uuid",
      "failureMode": "Overheating",
      "severity": 8,
      "occurrence": 5,
      "detection": 6,
      "rpn": 240
    }
  ],
  "total": 5
}
```

**Errors:**
- `404`: Component not found
- `500`: Server error

**Example:**
```bash
curl -X GET "http://localhost:8001/api/v1/components/abc123/failure-modes?severity=7"
```
```

---

## Documentation Hierarchy

```
docs/
├── USER_GUIDE_NAVIGATION.md    ← Main user guide
├── API_DOCUMENTATION.md         ← Technical API reference
├── ARCHITECTURE.md              ← System design decisions
├── screenshots/
│   └── wave14/
│       ├── 01-components-failure-modes-panel.png
│       ├── 02-causeeffect-components-panel.png
│       ├── ... (10+ images)
└── videos/
    └── wave-14-walkthrough.mp4
```

---

**Last Updated:** 2025-11-22
