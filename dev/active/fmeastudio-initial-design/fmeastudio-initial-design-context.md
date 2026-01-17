# FMEASTUDIO Initial Design - Context

## Relevant Files

### Project Root
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/` - Main project directory
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/CLAUDE.md` - Project documentation for AI assistants
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/.gitignore` - Git ignore configuration
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/.claudemaster/project.json` - CLAUDEMASTER metadata

### Frontend Structure (To Be Created)
- `frontend/src/App.tsx` - Main React application component
- `frontend/src/components/UserStories/` - User story management components
- `frontend/src/components/RiskAssessment/` - FMEA risk assessment components
- `frontend/src/components/CauseEffect/` - Cause-effect matrix components
- `frontend/src/components/Visualizations/` - D3.js visualization components
  - `frontend/src/components/Visualizations/UserStoryFlow.tsx` - Flow chart visualization
  - `frontend/src/components/Visualizations/CauseEffectDiagram.tsx` - Fishbone/matrix diagrams
- `frontend/src/components/Mitigations/` - Mitigation tracking components
- `frontend/src/components/Dashboard/` - Analytics dashboard components
- `frontend/src/hooks/` - Custom React hooks
- `frontend/src/services/api.ts` - API client service
- `frontend/src/types/` - TypeScript type definitions
- `frontend/src/utils/` - Utility functions
- `frontend/package.json` - Frontend dependencies
- `frontend/vite.config.ts` - Vite configuration
- `frontend/tsconfig.json` - TypeScript configuration

### Backend Structure (To Be Created)
- `backend/src/server.ts` - Express server entry point
- `backend/src/routes/` - API route handlers
  - `backend/src/routes/projects.ts` - Project CRUD routes
  - `backend/src/routes/stories.ts` - User story routes
  - `backend/src/routes/risks.ts` - Risk assessment routes
  - `backend/src/routes/causeEffect.ts` - Cause-effect matrix routes
  - `backend/src/routes/mitigations.ts` - Mitigation routes
  - `backend/src/routes/offRamps.ts` - Off-ramp routes
- `backend/src/services/` - Business logic services
  - `backend/src/services/FMEAService.ts` - RPN calculation logic
  - `backend/src/services/VisualizationService.ts` - Data prep for D3.js
- `backend/src/middleware/` - Express middleware
  - `backend/src/middleware/errorHandler.ts` - Error handling
  - `backend/src/middleware/validator.ts` - Input validation
- `backend/prisma/schema.prisma` - Database schema definition
- `backend/prisma/migrations/` - Database migrations
- `backend/package.json` - Backend dependencies
- `backend/tsconfig.json` - TypeScript configuration

### Database Structure (To Be Created)
- `database/init.sql` - Initial database setup script
- `database/seed.sql` - Seed data for development/testing

### Documentation (To Be Created)
- `docs/API.md` - API documentation
- `docs/ARCHITECTURE.md` - Architecture overview
- `docs/FMEA_GUIDE.md` - FMEA methodology guide
- `docs/DATABASE_SCHEMA.md` - Database schema documentation
- `docs/DEPLOYMENT.md` - Deployment instructions

## Key Decisions

### Decision 1: D3.js for Visualizations
**Choice:** D3.js (v7.9+) for all interactive visualizations
**Rationale:**
- **Proven in CLAUDETECHMAP:** Tech-tree visualization with force-directed graphs
- **Proven in PROJECTREPORTER:** Complex Gantt charts with zoom, pan, and SVG export
- Flexible enough for both flow charts and cause-effect diagrams
- Large community and excellent documentation
- Performance optimizations available (canvas rendering, quadtree)
- **Advanced Features in PROJECTREPORTER:**
  - Shift+Drag rectangle zoom selection
  - Horizontal and vertical zoom controls
  - SVG/PDF export via svg2pdf.js
  - ResizeObserver for responsive sizing
  - Collapsible task hierarchies
  - Custom tooltip positioning
**Alternatives Considered:**
- Recharts: Too chart-focused, not flexible for custom flow diagrams (use for dashboards instead)
- Cytoscape.js: Good for graphs but steeper learning curve
- Vis.js: Simpler but less customizable

### Decision 2: PostgreSQL for Relational Data
**Choice:** PostgreSQL with Prisma ORM
**Rationale:**
- Complex relational data (stories → risks → causes → effects → mitigations)
- Need for ACID compliance (critical for risk assessment integrity)
- Excellent support for JSON fields (flexible metadata storage)
- Prisma provides type-safe database access with TypeScript
**Alternatives Considered:**
- MongoDB: NoSQL would require complex denormalization for relationships
- SQLite: Not suitable for potential multi-user concurrent access

### Decision 3: Monorepo Structure with Separate Frontend/Backend
**Choice:** Separate frontend/ and backend/ directories (not a monorepo initially)
**Rationale:**
- Simpler initial setup and deployment
- Clear separation of concerns
- Can evolve to monorepo later if needed (with shared/ package)
**Alternatives Considered:**
- Full monorepo with pnpm workspaces: Adds complexity for initial development
- Single fullstack framework (Next.js): Overkill for API-heavy application

### Decision 4: RPN Calculation Standard
**Choice:** Standard FMEA approach with configurable scales
**Rationale:**
- Severity (S): 1-10 scale (1=minor, 10=catastrophic)
- Occurrence (O): 1-10 scale (1=rare, 10=almost certain)
- Detection (D): 1-10 scale (1=almost certain to detect, 10=almost impossible)
- RPN = S × O × D (range: 1-1000)
- Thresholds: Critical >200, High 100-200, Medium 50-100, Low <50
**Future Enhancement:** Allow custom scales per industry/domain

### Decision 5: Off-Ramp Visualization Strategy
**Choice:** Render off-ramps as conditional branches from user story flow nodes
**Rationale:**
- Visually distinct (red/orange coloring)
- Shows divergence from happy path clearly
- Can link to mitigation nodes that "re-route" back to main flow
- Familiar to engineers (similar to error handling in flowcharts)

### Decision 6: Mitigation Type Taxonomy
**Choice:** Three primary categories with subcategories
1. **Mechanical** (Physical safeguards)
   - Hard stops, guards, interlocks, emergency stops, sensors
2. **Software** (Digital safeguards)
   - Input validation, error handling, limits, watchdogs, redundancy
3. **Procedural** (Human safeguards)
   - Training, SOPs, checklists, inspections, audits

**Rationale:** Covers comprehensive safety engineering approach, aligns with ISO 12100 risk reduction hierarchy

### Decision 7: UI Framework - Material-UI + Tailwind CSS
**Choice:** Material-UI (MUI) v7 as primary component library with Tailwind CSS for utility styling
**Rationale:**
- **Proven in CELOXISCLAUDE:** Successfully used for complex data grids, forms, and analytics
- **Comprehensive Component Library:** Pre-built components for tables, forms, modals, chips, badges
- **Excellent Data Grid:** MUI DataGrid perfect for risk assessment tables and user story lists
- **Professional Look:** Material Design provides polished, enterprise-ready UI
- **Tailwind CSS Integration:** Works alongside MUI for custom utility styling
- **Date Pickers:** @mui/x-date-pickers for mitigation target dates
- **Icon Library:** @mui/icons-material provides 2000+ icons
**Alternatives Considered:**
- Ant Design: Too opinionated, harder to customize
- Chakra UI: Less comprehensive component library
- Headless UI: Requires more custom styling work
- Plain Tailwind: Would need to build all components from scratch

### Decision 8: State Management - Zustand + React Query
**Choice:** Zustand for client state, React Query for server state
**Rationale:**
- **Zustand (CELOXISCLAUDE proven):** Simpler than Redux, less boilerplate, easier to understand
- **React Query:** Perfect for FMEA data fetching (risks, mitigations, user stories)
- **Clear Separation:** Client state (UI) vs Server state (database data)
- **DevTools:** React Query DevTools for debugging data fetching
- **Automatic Caching:** Reduces API calls, improves performance
**Alternatives Considered:**
- Redux Toolkit: Too complex for FMEA Studio needs
- Context API: Doesn't handle async data fetching well
- MobX: Less popular, smaller ecosystem

### Decision 9: Form Handling - React Hook Form + Yup
**Choice:** React Hook Form for form state, Yup for validation
**Rationale:**
- **CELOXISCLAUDE Proven:** Used successfully for complex timesheet forms
- **Performance:** Minimal re-renders (uncontrolled components)
- **FMEA Form Complexity:** Risk assessment forms have many fields (S, O, D, failure mode, effects)
- **Yup Integration:** Schema-based validation aligns well with requirement validation
- **Error Handling:** Excellent error display for form fields
**Alternatives Considered:**
- Formik: Heavier, more re-renders
- Zod: Could work, but Yup has better React Hook Form integration

## UI Component Patterns (from CELOXISCLAUDE)

### Material-UI Component Usage

**1. Data Grids and Tables**
```tsx
import { DataGrid, GridColDef } from '@mui/x-data-grid';

// Example: Risk Assessment List with RPN sorting
const columns: GridColDef[] = [
  { field: 'failure_mode', headerName: 'Failure Mode', flex: 1 },
  { field: 'severity', headerName: 'S', width: 80 },
  { field: 'occurrence', headerName: 'O', width: 80 },
  { field: 'detection', headerName: 'D', width: 80 },
  { field: 'rpn', headerName: 'RPN', width: 100, sortable: true },
];

<DataGrid
  rows={risks}
  columns={columns}
  initialState={{
    sorting: { sortModel: [{ field: 'rpn', sort: 'desc' }] }
  }}
  checkboxSelection
/>
```

**2. Form Components**
```tsx
import { TextField, Select, MenuItem, FormControl, InputLabel } from '@mui/material';
import { Controller, useForm } from 'react-hook-form';
import * as yup from 'yup';

// Example: Risk Assessment Form
const schema = yup.object({
  severity: yup.number().min(1).max(10).required(),
  occurrence: yup.number().min(1).max(10).required(),
  detection: yup.number().min(1).max(10).required(),
});

const { control, handleSubmit } = useForm({ resolver: yupResolver(schema) });

<Controller
  name="severity"
  control={control}
  render={({ field, fieldState }) => (
    <TextField
      {...field}
      label="Severity (1-10)"
      type="number"
      error={!!fieldState.error}
      helperText={fieldState.error?.message}
    />
  )}
/>
```

**3. Status Badges and Chips**
```tsx
import { Chip } from '@mui/material';

// Example: RPN Level Indicator
const getRPNColor = (rpn: number) => {
  if (rpn > 200) return 'error';      // Critical (red)
  if (rpn > 100) return 'warning';    // High (orange)
  if (rpn > 50) return 'info';        // Medium (blue)
  return 'success';                   // Low (green)
};

<Chip
  label={`RPN: ${risk.rpn}`}
  color={getRPNColor(risk.rpn)}
  size="small"
/>
```

**4. Modals and Dialogs**
```tsx
import { Dialog, DialogTitle, DialogContent, DialogActions, Button } from '@mui/material';

<Dialog open={open} onClose={handleClose} maxWidth="md" fullWidth>
  <DialogTitle>Add Risk Assessment</DialogTitle>
  <DialogContent>
    {/* Form fields here */}
  </DialogContent>
  <DialogActions>
    <Button onClick={handleClose}>Cancel</Button>
    <Button onClick={handleSubmit} variant="contained">Save</Button>
  </DialogActions>
</Dialog>
```

**5. Navigation and Layout**
```tsx
import { AppBar, Toolbar, Drawer, List, ListItem, ListItemIcon, ListItemText } from '@mui/material';
import { Dashboard, Assessment, Build } from '@mui/icons-material';

<AppBar position="fixed">
  <Toolbar>
    <Typography variant="h6">FMEASTUDIO</Typography>
  </Toolbar>
</AppBar>

<Drawer variant="permanent">
  <List>
    <ListItem button onClick={() => navigate('/dashboard')}>
      <ListItemIcon><Dashboard /></ListItemIcon>
      <ListItemText primary="Dashboard" />
    </ListItem>
    <ListItem button onClick={() => navigate('/risks')}>
      <ListItemIcon><Assessment /></ListItemIcon>
      <ListItemText primary="Risk Assessments" />
    </ListItem>
  </List>
</Drawer>
```

**6. Date Pickers**
```tsx
import { DatePicker } from '@mui/x-date-pickers';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import { AdapterDayjs } from '@mui/x-date-pickers/AdapterDayjs';

<LocalizationProvider dateAdapter={AdapterDayjs}>
  <DatePicker
    label="Target Date"
    value={mitigationDate}
    onChange={(newValue) => setMitigationDate(newValue)}
  />
</LocalizationProvider>
```

### Tailwind CSS Integration

**Use Tailwind for:**
- Spacing utilities: `p-4`, `m-2`, `gap-4`
- Flexbox layouts: `flex`, `flex-col`, `items-center`, `justify-between`
- Grid layouts: `grid`, `grid-cols-2`, `gap-4`
- Custom backgrounds: `bg-gray-50`, `bg-blue-100`
- Responsive design: `md:grid-cols-3`, `lg:flex-row`

**Use MUI for:**
- Interactive components (buttons, inputs, modals)
- Data tables and grids
- Form validation and error display
- Theme-aware components

### Zustand State Management Pattern

```typescript
// stores/fmeaStore.ts
import create from 'zustand';

interface FMEAStore {
  selectedProject: Project | null;
  setSelectedProject: (project: Project) => void;
  sidebarOpen: boolean;
  toggleSidebar: () => void;
}

export const useFMEAStore = create<FMEAStore>((set) => ({
  selectedProject: null,
  setSelectedProject: (project) => set({ selectedProject: project }),
  sidebarOpen: true,
  toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),
}));

// Usage in component:
const { selectedProject, setSelectedProject } = useFMEAStore();
```

### React Query Data Fetching Pattern

```typescript
// hooks/useRisks.ts
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';

export const useRisks = (storyId: string) => {
  const queryClient = useQueryClient();

  // Fetch risks
  const { data: risks, isLoading } = useQuery({
    queryKey: ['risks', storyId],
    queryFn: () => api.get(`/api/stories/${storyId}/risks`).then(res => res.data),
  });

  // Add risk mutation
  const addRisk = useMutation({
    mutationFn: (newRisk: Risk) => api.post(`/api/risks`, newRisk),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['risks', storyId] });
    },
  });

  return { risks, isLoading, addRisk };
};
```

### Recharts Dashboard Pattern

```tsx
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend } from 'recharts';

// Example: RPN Trend Chart
<LineChart width={600} height={300} data={rpnTrendData}>
  <CartesianGrid strokeDasharray="3 3" />
  <XAxis dataKey="date" />
  <YAxis />
  <Tooltip />
  <Legend />
  <Line type="monotone" dataKey="avgRPN" stroke="#8884d8" name="Average RPN" />
  <Line type="monotone" dataKey="criticalRisks" stroke="#ff0000" name="Critical Risks" />
</LineChart>
```

### D3.js Visualization Patterns (from PROJECTREPORTER)

**Advanced D3.js Features for User Story Flow Charts:**

```tsx
import { useEffect, useRef, useState } from 'react';
import * as d3 from 'd3';

export default function UserStoryFlowChart({ stories, offRamps }) {
  const svgRef = useRef<SVGSVGElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const [zoomTransform, setZoomTransform] = useState({ k: 1, x: 0, y: 0 });
  const [verticalScale, setVerticalScale] = useState(1);

  // 1. RESPONSIVE CONTAINER SIZING (from PROJECTREPORTER pattern)
  useEffect(() => {
    const updateWidth = () => {
      if (containerRef.current) {
        setContainerWidth(containerRef.current.offsetWidth);
      }
    };

    const resizeObserver = new ResizeObserver(updateWidth);
    if (containerRef.current) {
      resizeObserver.observe(containerRef.current);
    }

    return () => resizeObserver.disconnect();
  }, []);

  // 2. ZOOM CONTROLS (Horizontal + Vertical - PROJECTREPORTER pattern)
  const zoomIn = (direction: 'horizontal' | 'vertical') => {
    if (direction === 'horizontal') {
      setZoomTransform(prev => ({ ...prev, k: Math.min(10, prev.k * 1.3) }));
    } else {
      setVerticalScale(prev => Math.min(5, prev * 1.3));
    }
  };

  const zoomOut = (direction: 'horizontal' | 'vertical') => {
    if (direction === 'horizontal') {
      setZoomTransform(prev => ({ ...prev, k: Math.max(0.5, prev.k * 0.77) }));
    } else {
      setVerticalScale(prev => Math.max(0.5, prev * 0.77));
    }
  };

  const resetZoom = () => {
    setZoomTransform({ k: 1, x: 0, y: 0 });
    setVerticalScale(1);
  };

  // 3. SHIFT+DRAG RECTANGLE ZOOM (PROJECTREPORTER pattern)
  useEffect(() => {
    if (!svgRef.current) return;

    const svg = d3.select(svgRef.current);
    let isDrawing = false;
    let startX = 0, startY = 0;
    let zoomRect: d3.Selection<SVGRectElement, unknown, null, undefined> | null = null;

    const handleMouseDown = (event: MouseEvent) => {
      if (event.shiftKey) {
        isDrawing = true;
        [startX, startY] = d3.pointer(event);

        zoomRect = svg.append('rect')
          .attr('class', 'zoom-selection')
          .attr('x', startX)
          .attr('y', startY)
          .style('stroke', 'blue')
          .style('stroke-width', 2)
          .style('fill', 'rgba(0, 100, 255, 0.1)');
      }
    };

    const handleMouseMove = (event: MouseEvent) => {
      if (isDrawing && zoomRect) {
        const [currentX, currentY] = d3.pointer(event);
        zoomRect
          .attr('width', Math.abs(currentX - startX))
          .attr('height', Math.abs(currentY - startY))
          .attr('x', Math.min(startX, currentX))
          .attr('y', Math.min(startY, currentY));
      }
    };

    const handleMouseUp = (event: MouseEvent) => {
      if (isDrawing && zoomRect) {
        const [endX, endY] = d3.pointer(event);
        // Apply zoom to selected rectangle
        // ... zoom logic here
        zoomRect.remove();
        isDrawing = false;
      }
    };

    svg.on('mousedown', handleMouseDown);
    svg.on('mousemove', handleMouseMove);
    svg.on('mouseup', handleMouseUp);

    return () => {
      svg.on('mousedown', null);
      svg.on('mousemove', null);
      svg.on('mouseup', null);
    };
  }, []);

  // 4. SVG/PDF EXPORT (PROJECTREPORTER pattern)
  const exportToSVG = () => {
    if (!svgRef.current) return;
    const svgData = new XMLSerializer().serializeToString(svgRef.current);
    const blob = new Blob([svgData], { type: 'image/svg+xml' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'user-story-flow.svg';
    link.click();
  };

  const exportToPDF = async () => {
    // Uses svg2pdf.js library (from PROJECTREPORTER)
    const { jsPDF } = await import('jspdf');
    const { svg2pdf } = await import('svg2pdf.js');

    if (!svgRef.current) return;
    const pdf = new jsPDF('landscape', 'pt', 'a4');
    await svg2pdf(svgRef.current, pdf, { width: 842, height: 595 });
    pdf.save('user-story-flow.pdf');
  };

  return (
    <div ref={containerRef}>
      {/* Zoom Controls */}
      <div className="zoom-controls">
        <button onClick={() => zoomIn('horizontal')}>Zoom In H</button>
        <button onClick={() => zoomOut('horizontal')}>Zoom Out H</button>
        <button onClick={() => zoomIn('vertical')}>Zoom In V</button>
        <button onClick={() => zoomOut('vertical')}>Zoom Out V</button>
        <button onClick={resetZoom}>Reset</button>
        <button onClick={exportToSVG}>Export SVG</button>
        <button onClick={exportToPDF}>Export PDF</button>
      </div>

      <svg ref={svgRef} width="100%" height={600}>
        {/* D3 visualization renders here */}
      </svg>
    </div>
  );
}
```

**Key PROJECTREPORTER D3.js Patterns:**
1. **ResizeObserver** for responsive container sizing
2. **Dual Zoom Controls** (horizontal and vertical separate)
3. **Shift+Drag Rectangle Zoom** for precise selection
4. **SVG Export** via Blob and XMLSerializer
5. **PDF Export** via svg2pdf.js library
6. **Collapsible Hierarchies** for nested user stories
7. **Custom CSS Styling** (separate .css files for each visualization)

**Additional D3.js Dependencies to Add:**
```json
{
  "d3": "^7.9.0",
  "@types/d3": "^7.4.3",
  "svg2pdf.js": "^2.2.4",
  "jspdf": "^2.5.2",
  "html2canvas": "^1.4.1"
}
```

## Architecture Overview

FMEASTUDIO follows a classic three-tier architecture:

**Presentation Layer (Frontend):**
- React SPA with TypeScript
- D3.js for visualizations
- React Query for server state management
- Component-based UI with reusable elements

**Application Layer (Backend):**
- RESTful API built with Express + TypeScript
- Business logic in service layer
- Input validation with Zod schemas
- Middleware for auth, CORS, error handling

**Data Layer (Database):**
- PostgreSQL for persistent storage
- Prisma ORM for type-safe queries
- Indexed tables for performance (composite indexes on foreign keys)

### Data Flow

1. **User Story Creation Flow:**
   - User fills form → Frontend validation → POST /api/projects/:id/stories
   - Backend validates with Zod → Prisma creates record → Returns story with ID
   - Frontend refetches stories → Updates UI

2. **Risk Assessment Flow:**
   - User selects story → Fills FMEA form (S, O, D ratings)
   - Frontend calculates RPN preview → POST /api/risks
   - Backend recalculates RPN (S × O × D) → Stores with timestamp
   - Returns risk with calculated RPN → Frontend shows risk level badge

3. **Cause-Effect Mapping Flow:**
   - User creates cause → Links to effect(s) → POST /api/cause-effect-links
   - Backend validates no cycles (cycle detection algorithm)
   - Stores relationship with weight → Returns link
   - Frontend triggers D3.js diagram re-render

4. **Visualization Rendering Flow:**
   - Component mounts → Fetches graph data (GET /api/projects/:id/graph)
   - Backend aggregates stories, risks, causes, effects, mitigations
   - Returns JSON graph structure (nodes + edges)
   - D3.js transforms data → Renders SVG → Applies force simulation
   - User interactions (zoom, pan, select) update D3 visualization state

### Component Interaction

```
┌─────────────────────────────────────────────────────┐
│                    Frontend (React)                 │
│  ┌─────────────┐  ┌──────────────┐  ┌───────────┐ │
│  │ User Story  │  │ Risk FMEA    │  │ D3.js     │ │
│  │ Components  │  │ Components   │  │ Viz       │ │
│  └──────┬──────┘  └──────┬───────┘  └─────┬─────┘ │
│         │                │                 │        │
│         └────────────────┴─────────────────┘        │
│                          │                          │
│                   ┌──────▼──────┐                   │
│                   │ API Service │                   │
│                   └──────┬──────┘                   │
└──────────────────────────┼──────────────────────────┘
                           │ HTTP/JSON
┌──────────────────────────▼──────────────────────────┐
│                  Backend (Express)                   │
│  ┌─────────┐  ┌─────────┐  ┌──────────┐            │
│  │ Routes  │  │ Services│  │ Prisma   │            │
│  │ Layer   │→ │ Layer   │→ │ Client   │            │
│  └─────────┘  └─────────┘  └────┬─────┘            │
└───────────────────────────────────┼──────────────────┘
                                    │ SQL
┌───────────────────────────────────▼──────────────────┐
│              PostgreSQL Database                     │
│  ┌─────────┐  ┌──────┐  ┌────────┐  ┌───────────┐  │
│  │Projects │  │Stories│  │Risks   │  │Mitigations│  │
│  └────┬────┘  └───┬──┘  └───┬────┘  └─────┬─────┘  │
│       │           │         │             │         │
│       └───────────┴─────────┴─────────────┘         │
│              (Foreign Key Relationships)            │
└────────────────────────────────────────────────────┘
```

## Database Schema Design

### Core Tables

```sql
-- Projects: Top-level container for user stories and risk assessments
CREATE TABLE projects (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name VARCHAR(255) NOT NULL,
  description TEXT,
  domain VARCHAR(100), -- e.g., 'robotics', 'manufacturing', 'software'
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);

-- User Stories: Customer/user journey steps
CREATE TABLE user_stories (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
  title VARCHAR(255) NOT NULL,
  description TEXT,
  status VARCHAR(50) DEFAULT 'draft', -- draft, active, complete, archived
  priority INTEGER, -- 1 (low) to 5 (critical)
  sequence_order INTEGER, -- For ordering in flow
  parent_story_id UUID REFERENCES user_stories(id), -- For nested stories
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW(),
  INDEX idx_project_stories (project_id, sequence_order)
);

-- Risk Assessments: FMEA failure mode analysis
CREATE TABLE risk_assessments (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_story_id UUID REFERENCES user_stories(id) ON DELETE CASCADE,
  failure_mode VARCHAR(255) NOT NULL,
  effects TEXT, -- Description of failure effects
  severity INTEGER CHECK (severity BETWEEN 1 AND 10),
  occurrence INTEGER CHECK (occurrence BETWEEN 1 AND 10),
  detection INTEGER CHECK (detection BETWEEN 1 AND 10),
  rpn INTEGER GENERATED ALWAYS AS (severity * occurrence * detection) STORED,
  current_controls TEXT, -- Existing controls
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW(),
  INDEX idx_story_risks (user_story_id, rpn DESC)
);

-- Cause-Effect Links: Relationships between causes and effects
CREATE TABLE cause_effect_links (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
  cause_description TEXT NOT NULL,
  effect_description TEXT NOT NULL,
  category VARCHAR(100), -- '5Ms': Man, Machine, Material, Method, Measurement, Environment
  impact_weight INTEGER CHECK (impact_weight BETWEEN 1 AND 10), -- Strength of relationship
  created_at TIMESTAMP DEFAULT NOW(),
  INDEX idx_project_causes (project_id, category)
);

-- Mitigations: Risk reduction measures
CREATE TABLE mitigations (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  risk_assessment_id UUID REFERENCES risk_assessments(id) ON DELETE CASCADE,
  mitigation_type VARCHAR(50) NOT NULL, -- 'mechanical', 'software', 'procedural'
  description TEXT NOT NULL,
  implementation_status VARCHAR(50) DEFAULT 'planned', -- planned, in_progress, implemented, verified
  effectiveness_rating INTEGER CHECK (effectiveness_rating BETWEEN 1 AND 10),
  owner VARCHAR(255), -- Person responsible
  target_date DATE,
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW(),
  INDEX idx_risk_mitigations (risk_assessment_id, implementation_status)
);

-- Off-Ramps: Error paths / deviations from user story flow
CREATE TABLE off_ramps (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_story_id UUID REFERENCES user_stories(id) ON DELETE CASCADE,
  trigger_condition TEXT NOT NULL, -- What causes this off-ramp
  severity VARCHAR(50), -- 'minor', 'major', 'critical'
  recovery_mitigation_id UUID REFERENCES mitigations(id), -- Mitigation that handles recovery
  status VARCHAR(50) DEFAULT 'identified', -- identified, mitigated, resolved
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW(),
  INDEX idx_story_offramps (user_story_id, severity)
);
```

**Indexes:**
- Composite index on (project_id, sequence_order) for user_stories: Fast ordering queries
- Composite index on (user_story_id, rpn DESC) for risk_assessments: Sorted risk lists
- Composite index on (risk_assessment_id, implementation_status) for mitigations: Status filtering

**Migrations:**
- Initial migration: Create all core tables with constraints
- Future migrations: Add audit logs, user permissions, custom fields

## API Contracts

### Base URL
Development: `http://localhost:8001/api`
Production: `https://fmeastudio.example.com/api`

### Projects API

#### POST /api/projects
**Purpose:** Create a new project
**Request:**
```json
{
  "name": "Grinding Robot Safety Analysis",
  "description": "FMEA analysis for autonomous grinding robot",
  "domain": "robotics"
}
```
**Response:**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "Grinding Robot Safety Analysis",
  "description": "FMEA analysis for autonomous grinding robot",
  "domain": "robotics",
  "created_at": "2025-11-04T10:30:00Z",
  "updated_at": "2025-11-04T10:30:00Z"
}
```

#### GET /api/projects
**Purpose:** List all projects
**Response:** Array of project objects

### User Stories API

#### POST /api/projects/:projectId/stories
**Purpose:** Create a user story
**Request:**
```json
{
  "title": "Robot receives grinding task",
  "description": "Operator sends task parameters to robot via HMI",
  "priority": 4,
  "sequence_order": 1
}
```
**Response:** User story object with id

#### GET /api/projects/:projectId/stories
**Purpose:** Get all user stories for a project
**Query Params:** `?status=active&sort=sequence_order`
**Response:** Array of user story objects

### Risk Assessment API

#### POST /api/risks
**Purpose:** Create FMEA risk assessment
**Request:**
```json
{
  "user_story_id": "550e8400-...",
  "failure_mode": "Robot loses position tracking",
  "effects": "Robot may collide with workpiece or operator",
  "severity": 9,
  "occurrence": 3,
  "detection": 5,
  "current_controls": "Encoder feedback, periodic calibration"
}
```
**Response:** Risk assessment with calculated RPN (9 × 3 × 5 = 135)

#### GET /api/stories/:storyId/risks
**Purpose:** Get all risk assessments for a user story
**Response:** Array of risk assessments sorted by RPN DESC

### Visualization API

#### GET /api/projects/:projectId/graph
**Purpose:** Get complete graph data for D3.js visualization
**Response:**
```json
{
  "nodes": [
    {
      "id": "story-1",
      "type": "user_story",
      "label": "Robot receives task",
      "status": "active",
      "x": 100,
      "y": 100
    },
    {
      "id": "offramp-1",
      "type": "off_ramp",
      "label": "Position loss",
      "severity": "critical",
      "x": 150,
      "y": 200
    }
  ],
  "edges": [
    {
      "source": "story-1",
      "target": "story-2",
      "type": "flow"
    },
    {
      "source": "story-1",
      "target": "offramp-1",
      "type": "error_path"
    }
  ]
}
```

## Integration Points

### Integrates With
- **D3.js Library:** Direct integration for all visualizations (import from npm)
- **React Query:** Manages server state, caching, and data fetching
- **Zod:** Shared validation schemas between frontend and backend
- **Prisma:** ORM layer between backend and PostgreSQL

### Shared Dependencies
- TypeScript types exported from backend, imported in frontend
- Validation schemas (Zod) potentially shared if monorepo structure adopted later

## Dependencies

### External Libraries

**Frontend (Based on Proven CELOXISCLAUDE + PROJECTREPORTER Stack):**
- **react** ^18.2.0 - UI framework
- **react-dom** ^18.2.0 - React DOM rendering
- **typescript** ~5.8.3 - Type safety
- **vite** ^5.4.0 - Build tool and dev server
- **d3** ^7.9.0 - Visualizations (scales, shapes, force simulation, zoom) - PROJECTREPORTER version
- **@types/d3** ^7.4.3 - TypeScript types for D3.js
- **svg2pdf.js** ^2.2.4 - SVG to PDF export (PROJECTREPORTER pattern)
- **jspdf** ^2.5.2 - PDF generation library (PROJECTREPORTER pattern)
- **html2canvas** ^1.4.1 - HTML to canvas conversion (PROJECTREPORTER pattern)
- **@tanstack/react-query** ^5.85.0 - Server state management and data fetching
- **@tanstack/react-query-devtools** ^5.85.0 - Dev tools for query debugging
- **react-hook-form** ^7.62.0 - Form state management
- **@hookform/resolvers** ^5.2.1 - Form validation resolvers
- **yup** ^1.7.0 - Schema validation (alternative to Zod - used in CELOXISCLAUDE)
- **axios** ^1.11.0 - HTTP client
- **react-router-dom** ^7.8.0 - Routing solution
- **@mui/material** ^7.3.0 - Material-UI component library (primary UI framework)
- **@mui/icons-material** ^7.3.0 - Material Design icons
- **@mui/lab** ^7.0.0-beta.16 - Experimental MUI components
- **@mui/x-date-pickers** ^7.3.0 - Date/time picker components
- **@emotion/react** ^11.14.0 - CSS-in-JS (required by MUI)
- **@emotion/styled** ^11.14.0 - Styled components API (required by MUI)
- **tailwindcss** ^3.4.17 - Utility-first CSS (works alongside MUI)
- **autoprefixer** ^10.4.21 - CSS vendor prefixing
- **postcss** ^8.5.6 - CSS processing
- **zustand** ^5.0.7 - Lightweight state management (simpler than Redux)
- **recharts** ^3.2.1 - Charting library (for dashboard analytics, separate from D3.js)
- **dayjs** ^1.11.13 - Date manipulation library (lightweight)
- **react-window** ^1.8.11 - Virtualization for large lists (performance optimization)

**Backend:**
- **express** ^4.18.2 - Web framework
- **typescript** ^5.0.0 - Type safety
- **prisma** ^5.6.0 - Database ORM
- **@prisma/client** ^5.6.0 - Prisma client
- **zod** ^3.22.0 - Input validation
- **pg** ^8.11.0 - PostgreSQL driver
- **helmet** ^7.1.0 - Security headers
- **cors** ^2.8.5 - CORS middleware
- **dotenv** ^16.3.0 - Environment variables
- **winston** ^3.11.0 - Logging

**Development:**
- **jest** ^29.7.0 - Testing framework
- **@testing-library/react** ^14.1.0 - React testing utilities
- **playwright** ^1.40.0 - E2E testing
- **eslint** ^8.54.0 - Linting
- **prettier** ^3.1.0 - Code formatting

### Internal Modules
(To be created as project develops)
- `shared/types` - Shared TypeScript interfaces
- `shared/validation` - Shared Zod schemas
- `shared/constants` - Shared constants (severity scales, etc.)

## Technical Constraints

### Performance Requirements
- User story list: Render 1000+ stories in <500ms
- D3.js visualizations: Smooth 60fps interaction with 500 nodes
- RPN calculations: <10ms response time
- Dashboard load time: <2 seconds for projects with 5000+ risk assessments

### Browser Support
- Chrome 90+ (primary)
- Firefox 88+ (secondary)
- Safari 14+ (secondary)
- Edge 90+ (tertiary)
- No IE11 support (can use modern ES6+ features)

### Scalability Considerations
- Database connection pooling (10-20 connections)
- Consider read replicas if analytics queries become heavy
- Implement pagination for large datasets (100 items per page)
- Use database indexes aggressively for foreign key lookups
- Consider materialized views for complex aggregations

### Accessibility
- WCAG 2.1 AA compliance target
- Keyboard navigation for all interactions
- Screen reader support (aria-labels on D3.js elements)
- Color contrast ratios >4.5:1
- Focus indicators on interactive elements

## Environment Configuration

### Environment Variables

**Frontend (.env):**
```
VITE_API_BASE_URL=http://localhost:8001
VITE_ENV=development
```

**Backend (.env):**
```
DATABASE_URL=postgresql://user:password@localhost:5432/fmeastudio
PORT=8001
NODE_ENV=development
LOG_LEVEL=debug
CORS_ORIGIN=http://localhost:4000
```

### Feature Flags
(Future consideration for gradual rollout)
- `ENABLE_REAL_TIME_COLLABORATION` - WebSocket support
- `ENABLE_ADVANCED_ANALYTICS` - ML-based risk predictions
- `ENABLE_EXPORT_PDF` - Server-side PDF generation

## SpaceX Grinding Robot - High-Level Requirements

**Source Document:** "271 008 005 SpaceX Concept Proposal[SIGNED] (1).pdf", Section 3: System Requirements (Page 8, Table 1)

**Project Context:** PRO-271 - Autonomous grinding robot for pipe surface preparation

### Chassis Requirements

| Requirement ID | Description | Acceptance Criteria |
|---------------|-------------|---------------------|
| **R-CH-001** | Deploy into 14.75" and 16.5" diameter pipe | Robot chassis must fit and deploy in both pipe sizes without modification |
| **R-CH-002** | Traverse up to 50 ft of pipe | Robot must navigate 50 ft distance within pipe while maintaining operational capability |
| **R-CH-003** | Remote control capability | Operator must be able to control robot remotely from safe distance |
| **R-CH-004** | Stable support for grinding operations | Robot must maintain stable positioning during all grinding operations |
| **R-CH-005** | Carry grinding tool and inspection cameras | Chassis payload capacity must support grinding head + camera system |
| **R-CH-006** | Support modular add-ons | Design must allow future expansion with additional modules/tools |

### Grinding Tool Requirements

| Requirement ID | Description | Acceptance Criteria |
|---------------|-------------|---------------------|
| **R-GR-001** | Surface grinding precision of ±0.020 inches | All grinding operations must achieve surface finish within ±0.020" tolerance |
| **R-GR-002** | Define disk specifications | Grinding disk specifications must be documented and validated |
| **R-GR-003** | Easy tooling replacement | Tool change procedure must be simple and quick (target: <15 minutes) |
| **R-GR-004** | Minimize tool change frequency | Tooling lifespan must minimize operational interruptions |
| **R-GR-005** | Dust extraction system | Effective dust/debris extraction to maintain clean work environment |

### Inspection Requirements

| Requirement ID | Description | Acceptance Criteria |
|---------------|-------------|---------------------|
| **R-IN-001** | High-resolution cameras | Camera system must provide clear imagery for inspection and navigation |
| **R-IN-002** | Visibility of grinding area | Cameras must provide real-time view of grinding area during operations |
| **R-IN-003** | Integrated illumination | Lighting system must provide adequate illumination for camera visibility |

### Environmental Requirements

| Requirement ID | Description | Acceptance Criteria |
|---------------|-------------|---------------------|
| **R-EN-001** | Resist aluminium dust/debris | All components must be protected against aluminium dust contamination |
| **R-EN-002** | Minimize maintenance downtime | System design must minimize required maintenance and associated downtime |

### Operational Safety Requirements

| Requirement ID | Description | Acceptance Criteria |
|---------------|-------------|---------------------|
| **R-OP-001** | Adequate safety and stop functions | Emergency stop and safety interlocks must prevent hazardous conditions |

### Requirements Traceability

All user stories, risk assessments, mitigations, and commissioning tests in FMEASTUDIO must be traceable back to these high-level requirements. This ensures:

1. **No Over-Engineering:** Work that doesn't trace to a requirement triggers a warning
2. **Coverage Verification:** Dashboard shows which requirements are fully addressed
3. **V&V Model Compliance:** Requirements (left side) link directly to verification tests (right side)
4. **Audit Trail:** Complete lineage from requirement → risk → mitigation → test

### Risk Analysis Summary

**Source:** Section 6 (Pages 19-20) and Appendix B (Pages 25-26) of Concept Proposal

The Concept Proposal identifies **32 detailed risks** across the following categories:
- Mechanical failures (chassis, grinding tool)
- Electrical/control system failures
- Environmental hazards (dust, contamination)
- Operational safety risks
- Communication/tether risks

These risks with their associated mitigations will be imported into FMEASTUDIO during Phase 1 setup.

### System Architecture Components

**Source:** "271 008 001 Concept Block Diagram.pdf"

Key system components that requirements apply to:
- **JuiceBox:** Main power and control unit
- **Tether Reel:** Communication and power delivery
- **Robot Chassis:** Deployment and navigation platform
- **Grinding Payload:** Tool head and grinding mechanism
- **Inspection System:** Camera and lighting array
- **Vacuum System:** Dust extraction and containment
- **C&C AI:** Command and control with AI vision processing

## Database Schema Extensions for Requirements

### Additional Tables for V&V Model

```sql
-- High-Level Requirements: Top-level system requirements
CREATE TABLE high_level_requirements (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
  requirement_id VARCHAR(50) NOT NULL UNIQUE, -- e.g., 'R-CH-001'
  category VARCHAR(100) NOT NULL, -- 'Chassis', 'Grinding', 'Inspection', etc.
  description TEXT NOT NULL,
  acceptance_criteria TEXT,
  source_document VARCHAR(255), -- e.g., '271 008 005 SpaceX Concept Proposal'
  source_section VARCHAR(100), -- e.g., 'Section 3, Table 1'
  status VARCHAR(50) DEFAULT 'active', -- active, deprecated, superseded
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW(),
  INDEX idx_project_requirements (project_id, category),
  INDEX idx_requirement_id (requirement_id)
);

-- Commissioning Tests: Verification tests linked to mitigations
CREATE TABLE tests (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  mitigation_id UUID REFERENCES mitigations(id) ON DELETE CASCADE,
  test_type VARCHAR(50) NOT NULL, -- 'functional', 'stress', 'long_term', 'integration'
  test_name VARCHAR(255) NOT NULL,
  test_procedure TEXT,
  expected_result TEXT,
  pass_criteria TEXT,
  execution_status VARCHAR(50) DEFAULT 'pending', -- pending, pass, fail, blocked
  executed_by VARCHAR(255),
  execution_date TIMESTAMP,
  notes TEXT,
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW(),
  INDEX idx_mitigation_tests (mitigation_id, test_type)
);

-- HLR to User Story Links: Traceability from requirements to stories
CREATE TABLE hlr_story_links (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  hlr_id UUID REFERENCES high_level_requirements(id) ON DELETE CASCADE,
  user_story_id UUID REFERENCES user_stories(id) ON DELETE CASCADE,
  rationale TEXT, -- Why this story addresses this requirement
  created_at TIMESTAMP DEFAULT NOW(),
  UNIQUE(hlr_id, user_story_id),
  INDEX idx_hlr_stories (hlr_id),
  INDEX idx_story_hlrs (user_story_id)
);

-- HLR to Risk Links: Traceability from requirements to identified risks
CREATE TABLE hlr_risk_links (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  hlr_id UUID REFERENCES high_level_requirements(id) ON DELETE CASCADE,
  risk_assessment_id UUID REFERENCES risk_assessments(id) ON DELETE CASCADE,
  created_at TIMESTAMP DEFAULT NOW(),
  UNIQUE(hlr_id, risk_assessment_id),
  INDEX idx_hlr_risks (hlr_id),
  INDEX idx_risk_hlrs (risk_assessment_id)
);
```

### Export API Endpoints for External Reports

```
POST /api/projects/:projectId/export/requirements-report
  → Returns JSON with requirements coverage, risks, mitigations, tests
  → External system generates PDF with sign-off fields

GET /api/projects/:projectId/export/commissioning-tests
  → Returns all tests grouped by mitigation and requirement
  → External system generates test execution checklist

GET /api/projects/:projectId/export/v-model-matrix
  → Returns V-Model matrix (Requirements ↔ Tests)
  → Shows coverage gaps and verification status
```

## Known Issues / Gotchas

- **D3.js with React:** D3 manipulates DOM, React wants to own DOM. Use `useRef` + `useEffect` pattern, let D3 manage SVG contents exclusively
- **Cyclic Dependencies:** Cause-effect links could create cycles. Implement cycle detection before allowing link creation (topological sort)
- **RPN Threshold Disagreement:** Different industries use different RPN thresholds. Make configurable per project
- **Large Graph Performance:** SVG becomes slow >500 nodes. Switch to Canvas rendering with custom hit detection
- **Concurrent Edits:** Two users editing same risk assessment could create conflicts. Implement optimistic locking with `updated_at` timestamp checks
- **PostgreSQL Enum Types:** Avoid Prisma enums for status fields (hard to migrate). Use VARCHAR with CHECK constraints instead
- **Requirements Traceability:** Enforce requirement linkage for all new work items to prevent scope creep. Warn user when creating unlinked items
- **Multi-Test Generation:** When creating mitigation, auto-generate 4 test templates (Functional, Stress, Long-term, Integration) for commissioning

## References

### Related Features
- **CLAUDETECHMAP Tech Tree:** Reference implementation for D3.js force-directed graphs (`/PROJECTS/CLAUDETECHMAP/frontend/tech-tree.html`)
- **PROJECTREPORTER Dashboard:** Dashboard layout patterns for analytics

### External Documentation
- [FMEA Handbook (AIAG & VDA)](https://www.aiag.org/quality/automotive-core-tools/fmea) - Industry standard methodology
- [D3.js Documentation](https://d3js.org/) - Visualization library
- [Prisma Documentation](https://www.prisma.io/docs/) - ORM and database
- [ISO 12100:2010](https://www.iso.org/standard/51528.html) - Safety of machinery risk assessment

### Design Documents
- Fishbone (Ishikawa) diagram patterns: [Wikipedia](https://en.wikipedia.org/wiki/Ishikawa_diagram)
- User story mapping: [Jeff Patton's Story Mapping](https://www.jpattonassociates.com/user-story-mapping/)

## Development Environment

### Required Software
- Node.js 18+ (LTS)
- npm 9+ or pnpm 8+
- PostgreSQL 14+
- Git
- VS Code (recommended) with extensions:
  - Prisma
  - ESLint
  - Prettier
  - TypeScript

### Local Setup Commands
```bash
cd /home/nicktrevean/PROJECTS/FMEASTUDIO

# Backend setup
cd backend
npm install
npx prisma migrate dev
npx prisma generate
npm run dev # Starts on port 8001

# Frontend setup (new terminal)
cd frontend
npm install
npm run dev # Starts on port 4000
```

---
**Last Updated:** 2025-11-04 02:15:00
**Maintained By:** Development Team
**Project Location:** /home/nicktrevean/PROJECTS/FMEASTUDIO
