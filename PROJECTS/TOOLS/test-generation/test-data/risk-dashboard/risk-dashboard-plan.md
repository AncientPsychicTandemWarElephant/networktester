# Risk Assessment Dashboard - Feature Plan

## Overview

The Risk Assessment Dashboard provides comprehensive FMEA analysis with RPN calculations, risk matrices, and mitigation tracking. This is the central hub for understanding risk distribution across all failure modes.

**Key User Value:**
- Executive summary of risk across the entire system
- Visual 2D risk matrix (Severity vs Occurrence)
- 80/20 Pareto analysis for prioritization
- Track mitigation actions with before/after RPN comparison
- Export standard FMEA reports (Excel/PDF)

## Key Features

### Dashboard Summary View

**KPI Cards (5 cards total):**
- Total Failure Modes KPI card (displays count, icon: 📋)
- Critical Risks KPI card (RPN > 200, red badge, subtitle: "RPN > 200", icon: 🔴)
- High Risks KPI card (RPN 121-200, orange badge, subtitle: "RPN 121-200", icon: 🟠)
- Average RPN KPI card (displays rounded average, icon: 📊)
- Open Mitigations KPI card (displays count of incomplete mitigations, icon: 🛠️)

**Top Risks Table:**
- AG Grid data grid with 5 columns: Rank, Component, Failure Mode, Category, RPN
- RPN column displays color-coded badges (green/yellow/orange/red)
- Category column displays 5M category badges (Man, Machine, Method, Material, Measurement, Environment)
- Shows top 10 highest RPN failure modes
- Sortable columns (click header to sort)
- Row click navigation to failure mode details

**Risk Distribution Pie Chart:**
- Recharts PieChart component showing risk by 5M category
- Color-coded segments (different color per category)
- Interactive hover tooltips showing category name and total RPN
- Legend displaying all 6 categories
- Responsive container (fills parent width)

**Refresh Button:**
- Button with RefreshIcon and "Refresh" label
- Click handler triggers data refetch
- Shows loading spinner when refreshing
- Located in dashboard header (top-right)

### Risk Matrix View

**2D Grid Visualization:**
- 10x10 grid (Severity 1-10 on Y-axis, Occurrence 1-10 on X-axis)
- CSS Grid layout with 100 cells total
- Each cell is clickable div element
- Color-coded zones:
  - Green cells (Low Risk: S ≤ 3 OR O ≤ 3)
  - Yellow cells (Medium Risk: S 4-6 AND O 4-6)
  - Orange cells (High Risk: S 7-8 AND O 7-8)
  - Red cells (Critical Risk: S 9-10 OR O 9-10)

**Cell Contents:**
- Cell count badge (how many failure modes in this cell)
- Total RPN label for cell
- Hover tooltip showing "S: X, O: Y"
- Click opens modal with failure mode details

**Axis Labels:**
- Y-axis label: "Severity →" (vertical text)
- X-axis label: "← Occurrence →" (horizontal text below grid)

**Legend:**
- 4 legend items showing color boxes with labels:
  - Green box + "Low Risk" text
  - Yellow box + "Medium Risk" text
  - Orange box + "High Risk" text
  - Red box + "Critical Risk" text

**Cell Detail Modal:**
- Modal overlay with backdrop
- Title showing "Failures at S=X, O=Y"
- Bulleted list of failure modes in that cell
- Each list item shows: description, RPN value, Detection rating
- Close button (X icon)

### Pareto Chart View

**Chart Container:**
- Recharts ComposedChart (bars + line combined)
- Responsive container (100% width, 400px height)
- Cartesian grid with dashed lines

**Chart Elements:**
- Blue bars showing individual failure mode RPN values
- Orange line showing cumulative percentage
- Red reference line at 80% threshold
- X-axis with rotated labels (-45 degrees, failure mode descriptions)
- Dual Y-axes:
  - Left Y-axis: RPN values (0 to max RPN)
  - Right Y-axis: Cumulative % (0% to 100%)

**Bar Styling:**
- First N bars (contributing to 80%) colored red (#F44336)
- Remaining bars colored blue (#2196F3)
- Bar width auto-calculated based on data count

**Summary Card Above Chart:**
- Bold text showing vital few count (e.g., "12 failure modes")
- Text: "account for 80% of total risk"
- Total RPN display
- 80% threshold RPN value display

**Tooltip:**
- Recharts Tooltip component
- Shows failure mode description, RPN, and cumulative %
- Custom formatter for percentage display

**Legend:**
- Recharts Legend component
- Two items: "RPN" (blue) and "Cumulative %" (orange)

### Mitigation Tracker

**Grid View (AG Grid):**
- 9 columns total:
  1. Failure Mode Description column (width: 250px)
  2. Mitigation Type column (width: 180px, formatted dropdown values)
  3. Status column (width: 150px, inline editable dropdown, custom cell renderer with status badges)
  4. Owner column (width: 120px, inline editable text)
  5. Due Date column (width: 120px, inline editable date, formatted as "MMM dd, yyyy")
  6. RPN Before column (width: 100px, read-only, styled cell)
  7. RPN After column (width: 100px, read-only, styled cell)
  8. Effectiveness column (width: 120px, calculated percentage reduction)
  9. Actions column (width: 80px, edit/delete buttons)

**Status Badges:**
- PLANNED badge (gray background)
- IN_PROGRESS badge (blue background)
- IMPLEMENTED badge (green background)
- VERIFIED badge (dark green background)
- CANCELLED badge (red background)

**Overdue Highlighting:**
- Row background turns light red if due date < today AND status not completed
- Due date cell shows warning icon
- Cell class: "overdue-cell"

**Filter Controls:**
- Status filter dropdown (All Statuses, Planned, In Progress, Implemented, Verified)
- Located in tracker header
- Triggers grid data refetch on change

**Create Mitigation Button:**
- "+ Create Mitigation" button in tracker header
- Opens MitigationForm modal on click
- Primary action button styling (blue background)

**Inline Editing:**
- Click cell to edit (for editable columns)
- Debounced save (300ms after typing stops)
- Shows save indicator (checkmark icon) on success
- Shows error indicator (X icon) on failure
- onCellValueChanged event handler

### Mitigation Form Modal

**Modal Structure:**
- Modal overlay with backdrop blur
- Title: "Create Mitigation Action" (or "Edit Mitigation Action")
- Close button (X icon, top-right)
- Form with React Hook Form
- Cancel and Submit buttons at bottom

**Form Fields (8 fields):**
1. **Failure Mode Select Dropdown:**
   - Label: "Failure Mode"
   - Required field indicator (red asterisk)
   - Dropdown shows all failure modes sorted by RPN descending
   - Option format: "{description} (RPN: {rpn})"

2. **Mitigation Type Dropdown:**
   - Label: "Mitigation Type"
   - Required field indicator
   - 9 options: Mechanical Hard Stop, Software Stop, Redundancy, Procedural Control, Design Change, Material Change, Inspection, Maintenance, Other
   - Tooltip explaining each type

3. **Description Textarea:**
   - Label: "Description"
   - Required field indicator
   - Multi-line textarea (3 rows)
   - Placeholder: "Describe the mitigation action..."
   - Character counter (500 char max)

4. **Owner Text Input:**
   - Label: "Owner"
   - Optional field
   - Placeholder: "Person responsible"
   - Autocomplete from previous owner names

5. **Due Date Picker:**
   - Label: "Due Date"
   - Optional field
   - Date picker component (calendar popup)
   - Validation: must be future date
   - Format display: "MMM dd, yyyy"

6. **Projected Ratings (3 number inputs in a row):**
   - Severity After input (1-10 range)
   - Occurrence After input (1-10 range)
   - Detection After input (1-10 range)
   - Each with tooltip explaining the scale
   - All optional

7. **Projected RPN Display:**
   - Read-only calculated field
   - Shows "RPN After: X" (auto-calculated from S/O/D after)
   - Color-coded badge (green/yellow/orange/red)
   - Shows "N/A" if not all after values provided

8. **Effectiveness Preview:**
   - Shows percentage reduction: "X% RPN reduction"
   - Calculated from RPN Before vs RPN After
   - Only shown if RPN After is calculated

**Current RPN Display:**
- Shows "Current RPN: X" above form
- Retrieved from selected failure mode
- Color-coded badge

**Form Actions:**
- Cancel button (gray, closes modal)
- Submit button (blue, "Create Mitigation" or "Save Changes")
- Loading spinner on submit button when saving
- Form validation errors displayed inline (red text below fields)

### FMEA Report Generator

**Configuration Panel:**

**Report Type Selector:**
- Radio buttons for report format:
  - Excel radio button (selected by default)
  - PDF radio button

**Filters Section:**
- Include Components checkbox (checked by default)
- Include Mitigations checkbox (checked by default)

**Category Multi-Select:**
- Label: "Categories to Include"
- 6 checkboxes for 5M categories + Environment (all checked by default)
- MAN checkbox
- MACHINE checkbox
- METHOD checkbox
- MATERIAL checkbox
- MEASUREMENT checkbox
- ENVIRONMENT checkbox

**RPN Range Inputs:**
- Minimum RPN number input (default: 0, min: 0, max: 1000)
- Maximum RPN number input (default: 1000, min: 0, max: 1000)
- Validation: min must be ≤ max

**Component Selector:**
- Multi-select dropdown
- Shows all components in hierarchical tree
- "Select All" checkbox at top
- Clear All link

**Preview Section:**
- Shows row count: "X failure modes will be exported"
- Shows file size estimate: "~Y KB"
- Warning if no data matches filters

**Export Buttons:**
- "📊 Download Excel" button (green background)
  - Click handler generates XLSX file
  - Shows progress bar during generation
  - Auto-downloads file: "FMEA_Report_YYYY-MM-DD.xlsx"
  - Success toast notification

- "📄 Download PDF" button (red background)
  - Click handler generates PDF
  - Shows progress spinner during generation
  - Auto-downloads file: "FMEA_Report_YYYY-MM-DD.pdf"
  - Success toast notification

**Export Progress Indicator:**
- Progress bar component (0-100%)
- Shows current step: "Generating workbook..." or "Rendering PDF..."
- Cancel button (X icon) to abort export

### Navigation & Layout

**Page Header:**
- Title: "Risk Assessment Dashboard"
- Breadcrumb: "Home > Risk Assessment"
- Refresh button (icon + "Refresh" text)
- Export button (icon + "Export" text, opens export dialog)

**Tab Navigation:**
- 4 tabs switching between views:
  - Dashboard tab (default active)
  - Risk Matrix tab
  - Pareto Analysis tab
  - Mitigations tab
- Active tab highlighted (blue underline)
- Tab click handler switches view

**Loading States:**
- Dashboard skeleton loader (placeholder cards + table)
- Grid loading spinner overlay
- Chart loading spinner
- "Loading..." text

**Error States:**
- Error boundary with retry button
- "Failed to load data" message
- Network error toast notifications
- Validation error messages (red text below inputs)

**Empty States:**
- "No failure modes found" message with illustration
- "Create your first failure mode" call-to-action button
- "No mitigations yet" empty state in mitigation grid

## User Workflows

### Primary Workflow: View Risk Summary

**Steps:**
1. User navigates to Risk Assessment page from sidebar menu
2. Dashboard loads with loading skeleton (0.5s)
3. Dashboard renders with 5 KPI cards at top
4. User sees top 10 risks table below KPI cards
5. User sees risk distribution pie chart on right side
6. User clicks Refresh button to update data
7. Dashboard shows loading spinner (0.3s)
8. Updated data displays with fade-in animation

**Alternative Path: Navigate to specific risk:**
1. User clicks on failure mode in top risks table
2. System navigates to Failure Mode detail page
3. Detail page shows all related information

### Secondary Workflow: Explore Risk Matrix

**Steps:**
1. User clicks "Risk Matrix" tab in navigation
2. Risk Matrix view loads (10x10 grid)
3. User sees color-coded cells representing risk zones
4. User hovers over cell (S=8, O=7)
5. Tooltip displays: "S: 8, O: 7"
6. User clicks on cell
7. Modal opens showing 3 failure modes in that cell
8. User clicks on failure mode in modal
9. System navigates to Failure Mode detail page

**Alternative Path: Use legend to understand zones:**
1. User looks at legend at bottom of matrix
2. Legend shows 4 color boxes with risk level labels
3. User understands color coding

### Tertiary Workflow: Analyze Pareto Chart

**Steps:**
1. User clicks "Pareto Analysis" tab
2. Pareto chart view loads
3. User sees blue bars (individual RPNs) and orange line (cumulative %)
4. User sees summary card: "12 failure modes account for 80% of total risk"
5. User hovers over bar at position 5
6. Tooltip shows: "Motor Overheating, RPN: 192, Cumulative: 65%"
7. User identifies first 12 bars are red (vital few)
8. User clicks on bar
9. System navigates to that failure mode

**Alternative Path: Identify low-impact failures:**
1. User scrolls to right side of chart
2. User sees blue bars with low RPN values
3. User identifies failures below 80% threshold are lower priority

### Quaternary Workflow: Track Mitigations

**Steps:**
1. User clicks "Mitigations" tab
2. Mitigation tracker grid loads with all mitigations
3. User sees 8 columns of information
4. User filters by status: "Planned"
5. Grid updates to show only planned mitigations
6. User clicks on status cell for mitigation #3
7. Inline dropdown editor appears
8. User selects "IN_PROGRESS"
9. Cell saves automatically (checkmark appears)
10. Grid row updates, moving out of filtered view

**Alternative Path: Create new mitigation:**
1. User clicks "+ Create Mitigation" button
2. Mitigation Form modal opens
3. User selects failure mode from dropdown
4. User selects mitigation type: "Mechanical Hard Stop"
5. User enters description: "Add physical limit switch"
6. User sets owner: "John Smith"
7. User sets due date: 2 weeks from today
8. User enters projected ratings: S=3, O=4, D=2
9. Form shows projected RPN: 24 (down from 192)
10. Form shows effectiveness: 87% reduction
11. User clicks "Create Mitigation"
12. Modal closes, grid refreshes
13. New mitigation appears in grid with "PLANNED" status

### Quinary Workflow: Export FMEA Report

**Steps:**
1. User clicks "Export" button in dashboard header
2. FMEA Report Generator dialog opens
3. User sees configuration options
4. User selects report type: Excel (radio button selected)
5. User checks "Include Mitigations" checkbox
6. User sets RPN range: Min=100, Max=1000 (to export only high risks)
7. User selects categories: MACHINE and METHOD only (unchecks others)
8. Preview shows: "45 failure modes will be exported (~120 KB)"
9. User clicks "📊 Download Excel" button
10. Progress bar appears: "Generating workbook... 50%"
11. Progress completes: "Generating workbook... 100%"
12. Excel file downloads: "FMEA_Report_2025-11-10.xlsx"
13. Toast notification: "Excel report downloaded successfully"
14. User opens Excel file, sees formatted FMEA table with 45 rows

**Alternative Path: Export PDF:**
1. Steps 1-7 same as above
2. User clicks "📄 Download PDF" button instead
3. Progress spinner shows: "Rendering PDF..."
4. PDF file downloads: "FMEA_Report_2025-11-10.pdf"
5. Toast notification: "PDF report downloaded successfully"
6. User opens PDF, sees title page + summary + FMEA table

## Success Criteria

### Functional Requirements

- [ ] Dashboard displays 5 KPI cards with accurate counts
- [ ] Top 10 risks table shows highest RPN failures sorted correctly
- [ ] Risk distribution pie chart displays all 6 categories with correct proportions
- [ ] Refresh button updates all dashboard data within 2 seconds
- [ ] Risk Matrix displays 10x10 grid with correct color zones
- [ ] Risk Matrix cells show accurate counts and total RPN
- [ ] Risk Matrix cell click opens modal with correct failure modes
- [ ] Pareto chart displays bars and cumulative line correctly
- [ ] Pareto chart highlights vital few (first N bars contributing to 80%)
- [ ] Pareto summary card shows correct vital few count
- [ ] Mitigation tracker grid displays all 9 columns
- [ ] Mitigation tracker allows inline editing of status, owner, due date
- [ ] Mitigation tracker highlights overdue items in red
- [ ] Mitigation tracker status filter works correctly (filters rows)
- [ ] Create Mitigation button opens modal
- [ ] Mitigation Form validates all required fields
- [ ] Mitigation Form calculates RPN After automatically
- [ ] Mitigation Form shows effectiveness percentage
- [ ] Mitigation Form submits and creates new mitigation record
- [ ] Export dialog shows correct configuration options
- [ ] Excel export generates valid XLSX file with formatted table
- [ ] PDF export generates valid PDF with summary and tables
- [ ] Export respects filters (RPN range, categories, components)

### Performance Requirements

- [ ] Dashboard loads within 1.5 seconds for 100 failure modes
- [ ] Dashboard loads within 3 seconds for 500 failure modes
- [ ] Risk Matrix renders within 1 second
- [ ] Pareto chart renders within 1 second
- [ ] Mitigation grid loads within 1 second for 50 mitigations
- [ ] Inline editing saves within 500ms
- [ ] Excel export completes within 5 seconds for 200 rows
- [ ] PDF export completes within 10 seconds for 200 rows
- [ ] Refresh operation completes within 2 seconds

### Data Validation Requirements

- [ ] KPI cards show 0 when no data exists
- [ ] Top risks table shows empty state when no failure modes
- [ ] Risk Matrix shows empty cells when no failures in that zone
- [ ] Pareto chart shows empty state when no failure modes
- [ ] Mitigation grid shows empty state when no mitigations
- [ ] RPN Before auto-populated from failure mode (read-only)
- [ ] RPN After calculated only when all 3 ratings provided
- [ ] Effectiveness shown only when both RPN Before and After exist
- [ ] Due date must be future date (validation error if past)
- [ ] Severity/Occurrence/Detection must be 1-10 (validation error otherwise)
- [ ] Export shows warning if no data matches filters

### User Experience Requirements

- [ ] All loading states show spinners or skeletons
- [ ] All error states show user-friendly error messages
- [ ] All success actions show toast notifications
- [ ] All tooltips display on hover within 200ms
- [ ] All modals have close button and ESC key handler
- [ ] All forms have Cancel and Submit buttons
- [ ] All grids are sortable by clicking column headers
- [ ] All color coding is consistent (red=critical, orange=high, yellow=medium, green=low)
- [ ] All text is readable with sufficient contrast
- [ ] All interactive elements have hover states
- [ ] All buttons have loading states during async operations

## Technical Details

### Frontend Components

**Pages:**
- `RiskAssessmentPage.tsx` - Main container page
- `RiskDashboard.tsx` - Dashboard view with KPI cards
- `RiskMatrix.tsx` - 2D matrix visualization
- `ParetoChart.tsx` - Pareto analysis chart
- `MitigationTracker.tsx` - AG Grid for mitigations

**Components:**
- `KPICard.tsx` - Reusable KPI card
- `TopRisksTable.tsx` - AG Grid for top 10 risks
- `RiskDistributionChart.tsx` - Pie chart
- `RiskMatrixCell.tsx` - Individual matrix cell
- `RiskMatrixModal.tsx` - Cell detail modal
- `MitigationForm.tsx` - Create/edit mitigation form
- `StatusBadge.tsx` - Colored status badge
- `RPNBadge.tsx` - Colored RPN badge
- `FMEAReportGenerator.tsx` - Export dialog

**Hooks:**
- `useRiskDashboard.ts` - React Query hook for dashboard data
- `useRiskMatrix.ts` - React Query hook for matrix data
- `useParetoAnalysis.ts` - React Query hook for pareto data
- `useMitigations.ts` - React Query hook for mitigations

**Utilities:**
- `excelExport.ts` - Excel export logic using xlsx library
- `pdfExport.ts` - PDF export logic using jsPDF + html2canvas

### Backend Endpoints

**Risk Analytics:**
- `GET /api/risk/dashboard` - Dashboard summary statistics
- `GET /api/risk/matrix` - Risk matrix data (S vs O grid)
- `GET /api/risk/pareto` - Pareto analysis data

**Mitigations:**
- `POST /api/mitigations` - Create mitigation action
- `GET /api/mitigations` - List all mitigations (with filters)
- `GET /api/mitigations/:id` - Get single mitigation
- `PATCH /api/mitigations/:id` - Update mitigation
- `DELETE /api/mitigations/:id` - Delete mitigation

### Database Models

**MitigationAction:**
- id (UUID)
- causeEffectId (foreign key)
- actionType (enum: 9 types)
- description (string)
- owner (string, nullable)
- dueDate (datetime, nullable)
- completedDate (datetime, nullable)
- status (enum: PLANNED, IN_PROGRESS, IMPLEMENTED, VERIFIED, CANCELLED)
- rpnBefore (integer, auto-populated)
- severityAfter (integer, nullable, 1-10)
- occurrenceAfter (integer, nullable, 1-10)
- detectionAfter (integer, nullable, 1-10)
- rpnAfter (integer, calculated)
- estimatedCost (decimal, nullable)
- implementationNotes (text, nullable)
- verificationMethod (text, nullable)
- createdAt (datetime)
- updatedAt (datetime)

**Relations:**
- MitigationAction.causeEffect → CauseEffect (many-to-one)
- CauseEffect.mitigationActions → MitigationAction[] (one-to-many)
