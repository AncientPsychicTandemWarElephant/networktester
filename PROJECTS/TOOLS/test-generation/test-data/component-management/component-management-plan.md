# Component Management - Feature Plan

## Overview

Component Management provides CRUD operations for components, failure modes, and root causes with inline editing capabilities and link management. This is the foundational data entry system for FMEA analysis.

**Key User Value:**
- Create component hierarchies (System → Subsystem → Component → Part)
- Define failure modes with 5M categorization
- Identify root causes for each failure
- Link components, failures, and causes together
- Inline AG Grid editing for fast data entry

## Key Features

### Component Grid (AG Grid)

**Grid Columns (8 columns):**
- Component Name column (width: 250px, inline editable, sortable)
- Component Type column (width: 150px, inline editable dropdown: System, Subsystem, Component, Part)
- Description column (width: 300px, inline editable textarea)
- Verification Status column (width: 150px, inline editable dropdown, status badge renderer)
- Parent Component column (width: 200px, shows parent name, read-only)
- Children Count column (width: 100px, shows count of child components)
- Failure Modes Count column (width: 150px, shows linked failures count)
- Actions column (width: 120px, edit/delete/add child buttons)

**Grid Features:**
- Row selection checkbox (multi-select)
- Inline editing (click cell to edit)
- Debounced save (500ms after typing)
- Sort by column (click header)
- Filter by component type
- Search input (filters all columns)
- Row drag-to-reorder (within same parent)
- Expand/collapse rows (tree view for hierarchy)

**Hierarchy Tree View:**
- Indent indicator (visual line showing parent-child)
- Expand/collapse icon (triangle) for rows with children
- Parent rows bold text
- Child rows indented 20px per level
- Depth limit: 5 levels max

**Toolbar:**
- "+ New Component" button (opens ComponentForm)
- Bulk Actions dropdown (Delete Selected, Change Status, Export)
- View toggle: Grid View / Tree View radio buttons
- Search input with search icon
- Filter dropdown (All Types, Systems Only, Subsystems Only, etc.)
- Refresh button

**Empty State:**
- "No components found" message
- "Create your first component" button
- Illustration icon

### Component Form Modal

**Modal Structure:**
- Overlay with backdrop blur
- Title: "Create Component" or "Edit Component"
- Close button (X icon)
- Form with React Hook Form
- Cancel and Save buttons

**Form Fields (7 fields):**
1. **Component Name Input:**
   - Label: "Component Name"
   - Required indicator (red asterisk)
   - Text input
   - Placeholder: "e.g., Robot Gripper Assembly"
   - Validation: 3-100 characters

2. **Component Type Dropdown:**
   - Label: "Component Type"
   - Required indicator
   - Options: System, Subsystem, Component, Part
   - Tooltip explaining each type

3. **Parent Component Selector:**
   - Label: "Parent Component"
   - Optional field
   - Autocomplete dropdown
   - Shows hierarchical tree in dropdown
   - Validation: can't select self or descendant

4. **Description Textarea:**
   - Label: "Description"
   - Optional field
   - 4 rows tall
   - Placeholder: "Describe the component..."
   - Character counter (500 char max)

5. **Verification Status Dropdown:**
   - Label: "Verification Status"
   - Options: Draft, In Review, Verified, Archived
   - Default: Draft
   - Color-coded options

6. **Supplier Input:**
   - Label: "Supplier"
   - Optional field
   - Autocomplete from previous suppliers

7. **Part Number Input:**
   - Label: "Part Number"
   - Optional field
   - Placeholder: "e.g., GRP-001-A"

**Form Actions:**
- Cancel button (gray)
- "Save Component" button (blue, primary action)
- Loading spinner during save

### Failure Mode Grid (AG Grid)

**Grid Columns (10 columns):**
- Component Name column (read-only link)
- Failure Mode Description column (250px, inline editable)
- Category column (150px, dropdown: MAN, MACHINE, METHOD, MATERIAL, MEASUREMENT, ENVIRONMENT)
- Severity column (80px, number input 1-10, center-aligned)
- Occurrence column (80px, number input 1-10, center-aligned)
- Detection column (80px, number input 1-10, center-aligned)
- RPN column (100px, calculated, color-coded badge)
- Mitigation Strategy column (200px, inline editable textarea)
- Root Causes Count column (120px, shows linked causes count)
- Actions column (100px, edit/delete/add cause buttons)

**RPN Color Coding:**
- Critical badge (RPN > 200, red background)
- High badge (RPN 121-200, orange background)
- Medium badge (RPN 41-120, yellow background)
- Low badge (RPN ≤ 40, green background)

**Inline Editing:**
- Click S/O/D cell to edit (number input appears)
- RPN auto-calculates on S/O/D change
- Save icon appears on successful save
- Error icon appears on validation error

**Toolbar:**
- "+ New Failure Mode" button
- Filter by category dropdown
- Filter by RPN range sliders (min/max)
- Search input
- Export to Excel button

### Root Cause Grid (AG Grid)

**Grid Columns (6 columns):**
- Failure Mode column (shows parent failure, read-only link)
- Root Cause Description column (300px, inline editable)
- Category column (150px, 5M dropdown)
- Contributing Factors column (250px, inline editable textarea)
- Link Strength column (100px, slider 1-10, indicates causal strength)
- Actions column (80px, edit/delete buttons)

**Link Strength Indicator:**
- Visual bar chart in cell
- Color gradient: red (weak 1-3), yellow (moderate 4-7), green (strong 8-10)
- Hover shows tooltip: "Weak" / "Moderate" / "Strong"
- Click opens slider editor

**Toolbar:**
- "+ New Root Cause" button
- Filter by category dropdown
- Search input

### Link Management Panel

**Three-Column Layout:**

**Column 1: Components List**
- Scrollable list of all components
- Each item shows: component name + type badge
- Click to select (blue highlight)
- Selected state persists
- Shows count: "X components"

**Column 2: Failure Modes List**
- Scrollable list of all failure modes
- Each item shows: description + RPN badge
- Click to select (blue highlight)
- Filtered by selected component (if any)
- Shows count: "X failure modes"

**Column 3: Root Causes List**
- Scrollable list of all root causes
- Each item shows: description + category badge
- Click to select (blue highlight)
- Filtered by selected failure mode (if any)
- Shows count: "X root causes"

**Link Type Selector:**
- 3 radio buttons at top:
  - "Component → Failure Mode" (default)
  - "Failure Mode → Root Cause"
  - "Failure Mode → Failure Mode (Cascade)"

**Create Link Action:**
- "Create Link" button (disabled until valid selections made)
- Link Strength slider (1-10)
- Notes textarea (optional)
- Shows validation errors (e.g., "Link already exists", "Would create circular cascade")

**Existing Links Display:**
- Below each item, shows count of existing links
- Click count badge to see link details
- Delete link button (X icon)

### Navigation & Layout

**Page Header:**
- Title: "Component Management"
- Breadcrumb: "Home > Component Management"
- View selector: Components / Failure Modes / Root Causes / Link Manager tabs

**Tab Navigation:**
- 4 tabs: Components, Failure Modes, Root Causes, Link Manager
- Active tab blue underline
- Tab click switches grid view

**Sidebar (Left):**
- Component tree navigator (collapsible)
- Shows full hierarchy
- Click node to filter grid to that component
- Expand/collapse all button
- Search within tree input

**Main Content Area:**
- AG Grid (fills remaining space)
- Toolbar above grid
- Status bar below grid (shows row count, selection count)

**Loading States:**
- Grid skeleton loader (10 placeholder rows)
- Spinner overlay on refresh
- Inline loading indicator for slow saves

**Error States:**
- Toast notification for save errors
- Inline validation errors (red text below field)
- Error boundary with retry button

**Empty States:**
- "No components found" with icon
- "No failure modes found" with icon
- "No root causes found" with icon
- "Create your first..." call-to-action button

## User Workflows

### Primary Workflow: Create Component Hierarchy

**Steps:**
1. User clicks "+ New Component" button
2. ComponentForm modal opens
3. User enters name: "Robot Arm System"
4. User selects type: "System"
5. User enters description
6. User clicks "Save Component"
7. Modal closes, grid refreshes
8. New component appears in grid
9. User clicks "+ New Component" again
10. User enters name: "Gripper Assembly"
11. User selects type: "Subsystem"
12. User selects parent: "Robot Arm System"
13. User saves
14. New component appears as child in tree view

### Secondary Workflow: Add Failure Mode

**Steps:**
1. User switches to "Failure Modes" tab
2. User clicks "+ New Failure Mode" button
3. FailureModeForm modal opens
4. User selects component: "Gripper Assembly"
5. User enters description: "Gripper drops object"
6. User selects category: "MACHINE"
7. User sets S=8, O=6, D=4
8. Form shows calculated RPN: 192 (High Risk)
9. User enters mitigation strategy: "Add mechanical stop"
10. User saves
11. New failure mode appears in grid with orange RPN badge

### Tertiary Workflow: Link Root Cause

**Steps:**
1. User switches to "Root Causes" tab
2. User clicks "+ New Root Cause" button
3. RootCauseForm modal opens
4. User selects failure mode: "Gripper drops object"
5. User enters description: "Worn servo motor bearings"
6. User selects category: "MACHINE"
7. User enters contributing factors: "High cycle rate, no preventive maintenance"
8. User sets link strength: 8 (strong)
9. User saves
10. New root cause appears in grid, linked to failure mode

### Quaternary Workflow: Inline Edit

**Steps:**
1. User is viewing Failure Modes grid
2. User clicks on Severity cell for "Gripper drops object"
3. Cell becomes editable (number input appears)
4. User changes value from 8 to 9
5. User presses Enter or clicks outside cell
6. Cell saves with 300ms debounce
7. RPN auto-recalculates: 192 → 216
8. RPN badge changes from orange (High) to red (Critical)
9. Save checkmark icon appears briefly
10. Toast notification: "Failure mode updated"

### Quinary Workflow: Use Link Manager

**Steps:**
1. User switches to "Link Manager" tab
2. Three-column layout appears
3. User selects link type: "Component → Failure Mode"
4. User clicks on "Gripper Assembly" in left column (Component)
5. Component highlights blue
6. Middle column filters to show only failure modes for that component
7. User clicks on "Gripper drops object" in middle column
8. Failure mode highlights blue
9. User sets link strength slider to 9
10. User clicks "Create Link" button
11. Link created, toast notification appears
12. Under "Gripper Assembly", badge shows "1 failure mode"

## Success Criteria

### Functional Requirements

- [ ] Component grid displays all components with correct columns
- [ ] Component grid allows inline editing of name, type, description
- [ ] Component grid shows parent-child hierarchy with indents
- [ ] Component form validates required fields
- [ ] Component form prevents circular parent selection
- [ ] Failure mode grid displays all 10 columns
- [ ] Failure mode grid auto-calculates RPN when S/O/D changes
- [ ] Failure mode grid color-codes RPN badges correctly
- [ ] Root cause grid displays all 6 columns
- [ ] Root cause grid shows link strength indicator
- [ ] Link manager displays three-column layout
- [ ] Link manager creates valid links
- [ ] Link manager prevents duplicate links
- [ ] Link manager detects circular cascades
- [ ] All grids support sorting by clicking headers
- [ ] All grids support search filtering
- [ ] Toolbar buttons open correct modals
- [ ] Empty states display when no data
- [ ] Loading states show during async operations

### Performance Requirements

- [ ] Component grid loads within 1 second for 100 components
- [ ] Failure mode grid loads within 1.5 seconds for 200 failures
- [ ] Inline editing saves within 500ms
- [ ] Search filters results within 300ms
- [ ] Tree view expands/collapses within 100ms

### Data Validation Requirements

- [ ] Component name required (3-100 chars)
- [ ] Component type required
- [ ] Failure mode description required
- [ ] S/O/D must be 1-10 (validation error otherwise)
- [ ] RPN calculated as S × O × D
- [ ] Link strength must be 1-10
- [ ] Parent component can't be self or descendant
- [ ] Duplicate links prevented
- [ ] Circular cascades prevented

### User Experience Requirements

- [ ] All inline edits save automatically (no save button needed)
- [ ] All save operations show success toast
- [ ] All errors show user-friendly messages
- [ ] All modals have close button and ESC key handler
- [ ] All forms have validation error messages
- [ ] All grids show empty states when no data
- [ ] All loading states show spinners
- [ ] Color coding is consistent across views

## Technical Details

### Frontend Components

**Pages:**
- `ComponentManagementPage.tsx` - Main container
- `ComponentGrid.tsx` - AG Grid for components
- `FailureModeGrid.tsx` - AG Grid for failures
- `RootCauseGrid.tsx` - AG Grid for causes
- `LinkManagementPanel.tsx` - Three-column link UI

**Components:**
- `ComponentForm.tsx` - Create/edit component modal
- `FailureModeForm.tsx` - Create/edit failure mode modal
- `RootCauseForm.tsx` - Create/edit root cause modal
- `ComponentTreeNavigator.tsx` - Sidebar tree view
- `LinkStrengthSlider.tsx` - Slider for link strength
- `RPNBadge.tsx` - Color-coded RPN display
- `StatusBadge.tsx` - Status indicator
- `CategoryBadge.tsx` - 5M category indicator

**Hooks:**
- `useComponents.ts` - React Query hook
- `useFailureModes.ts` - React Query hook
- `useRootCauses.ts` - React Query hook
- `useLinks.ts` - React Query hook

### Backend Endpoints

**Components:**
- `POST /api/components` - Create component
- `GET /api/components` - List all components (with hierarchy)
- `GET /api/components/:id` - Get single component
- `PATCH /api/components/:id` - Update component
- `DELETE /api/components/:id` - Delete component (soft delete)

**Failure Modes:**
- `POST /api/cause-effects` - Create failure mode
- `GET /api/cause-effects?type=FAILURE_MODE` - List failures
- `PATCH /api/cause-effects/:id` - Update failure (auto-recalc RPN)
- `DELETE /api/cause-effects/:id` - Delete failure

**Root Causes:**
- `POST /api/cause-effects` - Create root cause
- `GET /api/cause-effects?type=ROOT_CAUSE` - List causes

**Links:**
- `POST /api/cause-effects/links` - Create link
- `GET /api/cause-effects/links` - List links (with filters)
- `DELETE /api/cause-effects/links/:id` - Delete link

### Database Models

**Component:**
- id, componentName, componentType, description, verificationStatus, supplier, partNumber, parentId, deletedAt, version, createdAt, updatedAt

**CauseEffect:**
- id, type (FAILURE_MODE/ROOT_CAUSE), description, category, severity, occurrence, detection, rpn (calculated), mitigationStrategy, contributingFactors, deletedAt, version, createdAt, updatedAt

**ComponentFailureLink:**
- id, componentId, causeEffectId, strength (1-10), notes, deletedAt, createdAt, updatedAt

**FailureCauseLink:**
- id, failureModeId, rootCauseId, strength (1-10), notes, deletedAt, createdAt, updatedAt

**FailureCascadeLink:**
- id, sourceFailureId, targetFailureId, strength (1-10), notes, deletedAt, createdAt, updatedAt
