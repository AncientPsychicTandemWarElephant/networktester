# FMEA Creation Wizard - Feature Plan

## Overview

A multi-path wizard that guides users through FMEA creation, reducing learning curve by 70% and ensuring completeness from day one. The wizard supports 4 starting paths: Template-based, BOM Import, From Scratch, and Copy Existing.

**Key User Value:**
- 50% faster FMEA creation (15 minutes vs 2+ hours)
- 80% reduction in incomplete FMEAs
- Zero-to-productive in 5 minutes for new users
- Pre-built industry templates (12 industries)
- BOM import from Excel/CSV for automatic component hierarchy

## Key Features

### Welcome Screen (Step 0)

**Modal Overlay:**
- Full-screen modal with backdrop blur
- Close button (X icon, top-right)
- "Skip Wizard - I'm an Expert" link at bottom
- Keyboard navigation support (Tab, Enter, Escape)

**Title Section:**
- Large title: "Welcome to FMEA Studio"
- Subtitle: "Let's create your first FMEA"
- Icon: Welcome hand wave emoji

**Path Selection Cards (4 cards in 2x2 grid):**

**Card 1: Use Industry Template (Recommended)**
- Icon: Template document icon
- Title: "Use Industry Template"
- Subtitle: "Start with proven failure modes and best practices"
- Time estimate badge: "~5 minutes"
- Blue "Recommended" ribbon badge
- Hover effect: card lifts with shadow
- Click handler navigates to Template Selection step

**Card 2: Import from BOM**
- Icon: Excel file icon
- Title: "Import from BOM"
- Subtitle: "Upload bill of materials for automatic component hierarchy"
- Time estimate badge: "~3 minutes"
- Hover effect: card lifts
- Click handler navigates to BOM Upload step

**Card 3: Copy Existing FMEA**
- Icon: Copy/duplicate icon
- Title: "Copy Existing FMEA"
- Subtitle: "Reuse a previous FMEA as starting point"
- Time estimate badge: "~2 minutes"
- Hover effect: card lifts
- Click handler navigates to Copy Selection step

**Card 4: Create from Scratch**
- Icon: Pencil/edit icon
- Title: "Create from Scratch"
- Subtitle: "Guided step-by-step FMEA creation"
- Time estimate badge: "~15 minutes"
- Hover effect: card lifts
- Click handler navigates to Project Setup step

**Progress Indicator:**
- Step dots at bottom: Step 1 of 5 (varies by path)
- Current step highlighted blue
- Completed steps green checkmark
- Future steps gray

### Template-Based Path

**Step A.1: Industry Selection**

**Industry Dropdown:**
- Label: "Select Your Industry"
- Large dropdown with 12 options:
  - Robotics & Automation
  - Automotive
  - Medical Devices
  - Aerospace
  - Consumer Electronics
  - Industrial Equipment
  - HVAC
  - Manufacturing
  - Oil & Gas
  - Food & Beverage
  - Pharmaceutical
  - Energy & Utilities
- Searchable dropdown (type to filter)
- Icons for each industry

**Description Panel:**
- Right side panel shows industry description
- Example applications for selected industry
- Updates when dropdown selection changes

**Actions:**
- Back button (returns to Welcome)
- Continue button (navigates to Template Selection)

**Step A.2: Template Selection**

**Template Gallery:**
- 3-8 template cards displayed in grid (3 per row)
- Each card shows:
  - Template name (e.g., "Industrial Robot FMEA")
  - Template icon/illustration
  - Component count badge (e.g., "47 components")
  - Failure mode count badge (e.g., "156 failure modes")
  - Brief description (2 lines)
  - Complexity rating (1-5 stars)
  - Preview button (eye icon)
  - Select button (checkmark icon)

**Filter/Sort Controls:**
- Search input: "Search templates..."
- Sort dropdown: Most Popular, Recently Added, Complexity (Low to High)
- Filter by complexity checkboxes (1-5 stars)

**Preview Modal (opens on Preview button click):**
- Modal overlay
- Title: "{Template Name} Preview"
- Read-only component tree preview (first 10 components)
- Read-only failure mode list (first 10 failures)
- Sample RPN distribution chart
- Close button and Select button

**Actions:**
- Back button (returns to Industry Selection)
- Continue disabled until template selected

**Step A.3: Template Customization**

**Project Details Section:**

**Project Name Input:**
- Label: "Project Name"
- Required indicator (red asterisk)
- Pre-filled with: "{Template Name} - FMEA"
- Text input, editable
- Validation: 3-100 characters

**Project Description Textarea:**
- Label: "Project Description"
- Optional field
- Multi-line textarea (4 rows)
- Placeholder: "Describe your project..."

**Environment Customization Section:**

**Environment Type Dropdown:**
- Label: "Operating Environment"
- Options: Clean Room, Outdoor, Underwater, High Temperature, Cryogenic, Vacuum, Standard Lab, Industrial Floor
- Affects failure mode severity ratings
- Tooltip explaining impact

**Operating Temperature Range:**
- Label: "Operating Temperature"
- Two number inputs: Min °C and Max °C
- Default: 0°C to 40°C
- Validation: min < max

**Safety Critical Toggle:**
- Label: "Safety Critical Application"
- Toggle switch (Yes/No)
- Default: No
- When Yes: increases severity ratings by 20%
- Tooltip explaining safety multiplier

**Cycle Rate Input:**
- Label: "Cycle Rate (cycles/min)"
- Number input
- Optional field
- Affects occurrence ratings for mechanical components

**Regulatory Requirements Multi-Select:**
- Label: "Regulatory Standards"
- Checkboxes: FDA, ISO 9001, ISO 13485, ASME, IEC 61508, None
- Multiple selection allowed

**Preview Panel (Right Side):**
- Shows real-time impact of customizations:
  - "47 components will be created"
  - "156 failure modes will be added"
  - "12 mitigations will be suggested"
  - "Average RPN adjusted by +15% (safety critical)"
  - "8 environment-specific failures added"

**Actions:**
- Back button (returns to Template Selection)
- "Create FMEA" button (primary action, blue)

**Step A.4: Template Application Progress**

**Progress Indicator:**
- Progress bar (0-100%)
- Current step text below bar:
  - "Creating components... (1/3)"
  - "Linking failure modes... (2/3)"
  - "Applying customizations... (3/3)"
- Animated progress bar fills left to right
- Completion time estimate: "~30 seconds remaining"

**Summary Card (after completion):**
- Green checkmark icon
- Title: "FMEA Created Successfully!"
- Statistics:
  - "47 components created"
  - "156 failure modes linked"
  - "12 mitigations suggested"
  - "8 high-risk items identified (RPN > 120)"
- Recommendations:
  - "Next: Review high-risk items"
  - "Consider: Add custom failure modes"

**Actions:**
- "Open FMEA" button (primary, navigates to main dashboard)
- "Create Another" button (secondary, returns to Welcome)

### BOM Import Path

**Step B.1: File Upload**

**Drag-and-Drop Zone:**
- Large dashed border rectangle
- Upload cloud icon
- Text: "Drag and drop BOM file here"
- "or" divider
- "Browse Files" button

**File Upload Button:**
- Opens file picker dialog
- Accepts: .xlsx, .xls, .csv, .txt
- Multiple file selection disabled

**Supported Formats List:**
- Excel (.xlsx, .xls)
- CSV (.csv)
- PLM exports (Windchill, Teamcenter format)

**File Validation:**
- Max file size: 5 MB
- Max rows: 10,000
- Shows error message if validation fails

**File Preview (after upload):**
- File name with size (e.g., "BOM_Robot.xlsx - 1.2 MB")
- Remove file button (X icon)
- Table preview showing first 10 rows
- Column headers from file displayed
- Row count: "Showing 10 of 247 rows"

**Actions:**
- Back button (returns to Welcome)
- Continue button (navigates to Column Mapping)

**Step B.2: Column Mapping**

**Mapping Instructions:**
- "Map your BOM columns to FMEA fields"
- "Required fields: Component Name, Hierarchy Level"
- "Optional fields can be mapped later"

**Column Mapping Table:**
- Two columns: "Your BOM Column" and "Maps To FMEA Field"
- 6 rows for common mappings:

1. **Component Name Mapping:**
   - Left: Auto-detected column (e.g., "Part Description")
   - Right: Dropdown showing "Component Name" (required)
   - Green checkmark if mapped

2. **Hierarchy Level Mapping:**
   - Left: Auto-detected column (e.g., "Level" or "Indent")
   - Right: Dropdown showing "Hierarchy Level" (required)
   - Green checkmark if mapped

3. **Component ID Mapping:**
   - Left: Auto-detected column (e.g., "Part Number")
   - Right: Dropdown showing "Component ID" (optional)
   - Gray checkmark if mapped

4. **Quantity Mapping:**
   - Left: Auto-detected column (e.g., "Qty")
   - Right: Dropdown showing "Quantity" (optional)
   - Gray checkmark if mapped

5. **Component Type Mapping:**
   - Left: Auto-detected column (e.g., "Category")
   - Right: Dropdown showing "Component Type" (optional)
   - Gray checkmark if mapped

6. **Supplier Mapping:**
   - Left: Auto-detected column (e.g., "Vendor")
   - Right: Dropdown showing "Supplier" (optional)
   - Gray checkmark if mapped

**Auto-Detection Indicator:**
- Badge next to auto-detected columns: "Auto-detected"
- Tooltip explaining detection logic

**Manual Override:**
- Each dropdown allows manual selection
- "Unmapped" option to skip column
- Warning icon if required field unmapped

**Validation Status:**
- Green banner: "All required fields mapped"
- Yellow banner: "Some fields unmapped (optional)"
- Red banner: "Missing required fields: Component Name"

**Actions:**
- Back button (returns to File Upload)
- Continue button (disabled until required fields mapped)

**Step B.3: Hierarchy Preview**

**Tree View Visualization:**
- Full component hierarchy displayed as collapsible tree
- Color-coded by level:
  - Level 1 (System): Dark blue
  - Level 2 (Subsystem): Blue
  - Level 3 (Component): Light blue
  - Level 4+ (Part): Gray
- Each node shows:
  - Component name
  - Indent lines showing parent-child
  - Expand/collapse triangle icon
  - Component count badge "(X children)"

**Statistics Card:**
- Total components: 247
- Systems (Level 1): 1
- Subsystems (Level 2): 8
- Components (Level 3): 42
- Parts (Level 4+): 196
- Max depth: 5 levels

**Warnings (if any):**
- Warning icon: "Hierarchy is 6 levels deep (recommended max: 5)"
- Warning icon: "Found 12 root components (recommended: 1 System)"
- Suggested fix button: "Auto-create System parent"

**Preview Controls:**
- Expand All button
- Collapse All button
- Search input (filters tree)

**Actions:**
- "Adjust Mappings" button (returns to Column Mapping)
- "Import" button (primary action, proceeds to import)

**Step B.4: Import Execution**

**Progress Bar:**
- Animated progress bar (0-100%)
- Current component being imported shown live:
  - "Importing: Robot Arm Base... (5/247)"
  - "Importing: Gripper Assembly... (42/247)"
- Import speed: ~50 components/second

**Live Import Feed:**
- Scrolling list showing last 10 imported components
- Green checkmark icon for each successful import
- Component name + component type

**Error Handling:**
- If error occurs:
  - Red X icon for failed component
  - Error message: "Failed to import: Duplicate component name"
  - Option to skip or retry

**Completion Summary:**
- Green checkmark icon
- Title: "Import Complete!"
- Statistics:
  - "247 components created"
  - "Component hierarchy established (5 levels)"
  - "0 errors"
- Next steps:
  - "Ready to add failure modes"
  - "Estimated 15 minutes to add failures for all components"

**Actions:**
- "Next: Add Failure Modes" button (navigates to Failure Mode step)
- "View Components" button (navigates to Component Management)

### From Scratch Path

**Step C.1: Project Setup**

**Project Name Input:**
- Label: "Project Name"
- Required indicator
- Text input
- Placeholder: "e.g., Robotic Welding Cell FMEA"
- Validation: 3-100 characters

**Project Description Textarea:**
- Label: "Project Description"
- Optional field
- 4 rows tall
- Placeholder: "Describe your FMEA project..."

**FMEA Type Radio Buttons:**
- Label: "FMEA Type"
- 3 options:
  - Design FMEA (dFMEA) - Default selected
  - Process FMEA (pFMEA)
  - System FMEA (sFMEA)
- Tooltip for each explaining difference

**Industry Dropdown:**
- Label: "Industry"
- Same 12 industries as Template path
- Affects suggested failure modes

**Safety Critical Toggle:**
- Same as Template path
- Toggle switch

**Actions:**
- Back button (returns to Welcome)
- Continue button (navigates to Add Components)

**Step C.2: Add Components**

**Inline Grid:**
- AG Grid-like table with 3 columns:
  - Component Name (editable text input)
  - Component Type (editable dropdown)
  - Description (editable textarea)
- 5 empty rows initially
- "+ Add Row" button adds new row
- Delete row button (X icon) on each row
- Drag handle for row reordering

**Hierarchy Controls:**
- Indent button (right arrow) - makes selected row a child
- Outdent button (left arrow) - promotes row to parent level
- Visual indent indicator (margin on left)

**Quick-Add from Library:**
- Dropdown labeled "Quick Add Common Components"
- Shows 20 common components for selected industry
- Examples: Motor, Sensor, Controller, Power Supply, Valve, Pump
- Select component auto-fills next empty row

**Tree Preview Panel (Right Side):**
- Live tree visualization showing hierarchy
- Updates as user adds/indents components
- Color-coded by level
- Expandable/collapsible nodes

**Validation:**
- Warning if 0 components added
- Warning if > 100 components: "Consider using BOM import for large projects"
- Warning if all components at same level (no hierarchy)

**Actions:**
- Back button (returns to Project Setup)
- "Skip to Failure Modes" button (skips ahead with current components)
- Continue button (saves components, navigates to Add Failure Modes)

**Step C.3: Add Failure Modes**

**Component-by-Component Wizard:**
- Progress indicator: "Component 2 of 5 completed"
- Large component name displayed: "What can go wrong with {Component Name}?"
- Component type and description shown as context

**Autocomplete Failure Mode Input:**
- Large text input with autocomplete
- Placeholder: "Type a failure mode..."
- Suggestions from template library:
  - For "Motor": Overheats, Fails to Start, Stalls, Overcurrent, Bearing Wear
  - For "Sensor": False Positive, False Negative, Drift, No Signal
- Up to 10 suggestions shown
- Click suggestion to add
- Enter to add custom failure mode

**Added Failure Modes List:**
- Shows all failure modes added for this component
- Each item shows:
  - Failure mode description
  - Category badge (5M)
  - Delete button (X icon)
- Drag to reorder

**Smart Suggestions (AI-powered):**
- Based on component type and 5M categories
- "Common {category} failures for {component type}:"
- 3-5 suggestions shown as chips
- Click chip to add failure mode

**Actions:**
- "Skip This Component" button
- Back button (returns to previous component or Add Components)
- Continue button (proceeds to next component)
- After last component: Continue navigates to Rate Severity

**Step C.4: Rate Severity (for all failure modes)**

**Failure Mode Card:**
- Shows: Component name + Failure mode description
- Progress: "5 of 23 failure modes rated"

**Severity Rating Scale:**
- Visual 1-10 scale with color gradient:
  - 1-2: Minor (green background)
  - 3-4: Low (yellow-green)
  - 5-6: Moderate (yellow)
  - 7-8: High (orange)
  - 9-10: Critical (red)
- Large clickable numbers (1 through 10)
- Selected number highlights with blue border

**Inline Help:**
- Tooltip on each number:
  - 1: "No effect on performance"
  - 5: "Moderate performance degradation"
  - 10: "Catastrophic failure, safety risk"
- Expandable help panel: "What is Severity?"

**Quick Actions:**
- "Skip All" button (sets all remaining to default 5)
- "Apply to Similar" button (sets same rating for similar failures)

**Actions:**
- Back button (returns to Add Failure Modes)
- Continue button (proceeds to next failure mode)
- After last failure: Continue navigates to Rate Occurrence

**Step C.5: Rate Occurrence (same UI as Severity)**

**Visual Scale:**
- 1-2: Rare (<0.01%)
- 3-4: Low (0.01-0.1%)
- 5-6: Moderate (0.1-1%)
- 7-8: High (1-10%)
- 9-10: Very High (>10%)

**Step C.6: Rate Detection (same UI as Severity)**

**Visual Scale:**
- 1-2: Almost Certain Detection
- 3-4: High Detection
- 5-6: Moderate Detection
- 7-8: Low Detection
- 9-10: Cannot Detect

**Step C.7: Summary & Launch**

**Summary Card:**
- Green checkmark icon
- Title: "FMEA Created!"
- Statistics:
  - "5 components created"
  - "23 failure modes identified"
  - "8 high-risk items (RPN > 120)"
  - "Average RPN: 95"

**Risk Breakdown:**
- Critical risks (RPN > 200): 2
- High risks (RPN 121-200): 6
- Medium risks (RPN 41-120): 12
- Low risks (RPN ≤ 40): 3

**Next Recommended Steps:**
- Checklist with icons:
  - "Add root causes for high-risk failures"
  - "Define mitigations for RPN > 100"
  - "Review and verify all ratings"
  - "Export FMEA report"

**Actions:**
- "Open FMEA" button (primary, navigates to dashboard)
- "Create Another" button (returns to Welcome)

### Copy Existing FMEA Path

**FMEA Selection List:**
- List of all existing FMEAs (sorted by last modified)
- Each list item shows:
  - FMEA name
  - Date created (e.g., "Created Nov 5, 2025")
  - Last modified (e.g., "Modified 2 days ago")
  - Component count badge
  - Failure mode count badge
  - Preview button (eye icon)
  - Copy button (copy icon)

**Search and Filter:**
- Search input: "Search FMEAs..."
- Sort dropdown: Recently Modified, Date Created, Name A-Z
- Filter by date range

**Preview Modal:**
- Same structure as Template Preview
- Shows summary statistics and sample data

**Copy Options Dialog (opens on Copy button click):**

**New FMEA Name Input:**
- Label: "New FMEA Name"
- Pre-filled with: "{Original Name} - Copy"
- Editable text input

**Copy Options Checkboxes:**
- "Copy components only" checkbox
- "Copy components + failure modes" checkbox (default)
- "Copy everything (including mitigations, ratings)" checkbox

**Preview:**
- Shows what will be copied based on selections
- "47 components, 156 failure modes, 12 mitigations"

**Actions:**
- Cancel button
- "Create Copy" button (primary action)

**Copy Progress:**
- Progress bar showing copy operation
- "Copying components... (1/3)"
- Success message: "FMEA copied successfully"

**Actions:**
- "Open FMEA" button (navigates to copied FMEA)

### Wizard State Management

**Progress Persistence:**
- Wizard state saved to localStorage after each step
- Resume banner appears if user closed wizard mid-way
- Banner shows: "Resume your FMEA creation? (Last step: Add Components)"
- Resume button and Start Over button

**Back Button Behavior:**
- All steps have Back button to previous step
- Navigating back preserves entered data
- Confirmation dialog if user tries to close wizard: "Your progress will be saved. Close wizard?"

**Keyboard Shortcuts:**
- Enter: Proceed to next step (if validation passes)
- Escape: Close wizard (with confirmation)
- Tab: Navigate through form fields

## User Workflows

### Primary Workflow: Template-Based Creation

**Steps:**
1. User clicks "New FMEA" button
2. Welcome Screen appears with 4 path options
3. User clicks "Use Industry Template" card
4. Industry Selection step loads
5. User selects "Robotics & Automation" from dropdown
6. User clicks Continue
7. Template Selection step shows 6 robot templates
8. User clicks Preview on "Industrial Robot FMEA"
9. Preview modal shows sample components and failures
10. User clicks Select in preview modal
11. Template Customization step loads
12. Form pre-filled with template name
13. User enters project name: "Welding Robot FMEA"
14. User toggles Safety Critical to Yes
15. User selects environment: Industrial Floor
16. Preview panel updates: "+20% severity adjustment"
17. User clicks "Create FMEA"
18. Progress bar animates: Creating components... 50%
19. Progress completes with success summary
20. User clicks "Open FMEA"
21. Navigates to Risk Dashboard with populated data

### Secondary Workflow: BOM Import

**Steps:**
1-3. Same as primary workflow
4. User clicks "Import from BOM" card
5. File Upload step appears
6. User drags BOM_Robot.xlsx file into drop zone
7. File validates (1.2 MB, 247 rows)
8. Table preview shows first 10 rows
9. User clicks Continue
10. Column Mapping step shows auto-detected mappings
11. All required fields mapped (green checkmarks)
12. User clicks Continue
13. Hierarchy Preview shows 247-component tree
14. Tree color-coded by level, expandable
15. User clicks "Import"
16. Progress bar: Importing... 50/247
17. Import completes with success message
18. User clicks "Next: Add Failure Modes"
19. Wizard transitions to Failure Mode step

### Tertiary Workflow: From Scratch with Inline Grid

**Steps:**
1-3. Same as primary workflow
4. User clicks "Create from Scratch" card
5. Project Setup step appears
6. User enters name: "Packaging Machine FMEA"
7. User selects FMEA type: Process FMEA
8. User selects industry: Manufacturing
9. User clicks Continue
10. Add Components step shows inline grid
11. User types in first row: "Conveyor System"
12. User selects type: System
13. User clicks "+ Add Row"
14. User types: "Drive Motor"
15. User clicks Indent button
16. "Drive Motor" becomes child of "Conveyor System"
17. Tree preview updates on right side
18. User adds 5 total components
19. User clicks Continue
20. Add Failure Modes wizard starts
21. Shows: "What can go wrong with Conveyor System?"
22. User types: "Belt" in autocomplete
23. Suggestions appear: Belt Slips, Belt Breaks, Belt Misaligned
24. User clicks "Belt Slips" suggestion
25. Failure added to list
26. User continues through all components
27. User proceeds to Rate Severity
28. User clicks number 7 for first failure
29. Failure mode advances to next
30. User completes all ratings
31. Summary shows: 5 components, 23 failures created
32. User clicks "Open FMEA"

## Success Criteria

### Functional Requirements

- [ ] Welcome screen displays 4 path option cards
- [ ] All path cards clickable and navigate to correct step
- [ ] Template path shows industry dropdown with 12 options
- [ ] Template selection shows 3-8 templates per industry
- [ ] Template customization calculates impact preview
- [ ] BOM upload accepts .xlsx, .xls, .csv files
- [ ] BOM upload validates file size (max 5 MB) and row count (max 10,000)
- [ ] Column mapping auto-detects common column patterns
- [ ] Hierarchy preview displays tree with correct parent-child relationships
- [ ] From Scratch inline grid allows adding/editing components
- [ ] From Scratch hierarchy controls (indent/outdent) work correctly
- [ ] Failure mode autocomplete shows relevant suggestions
- [ ] S/O/D rating screens display 1-10 scales with colors
- [ ] Summary screen calculates correct statistics
- [ ] Copy Existing shows list of all FMEAs
- [ ] Copy options dialog allows selective copying
- [ ] Wizard state persists to localStorage
- [ ] Resume banner appears if wizard closed mid-session
- [ ] All steps have working Back button
- [ ] Progress indicator shows current step correctly

### Performance Requirements

- [ ] Welcome screen loads within 300ms
- [ ] Template selection loads within 1 second
- [ ] BOM file parses within 2 seconds for 1000 rows
- [ ] Hierarchy preview renders within 1 second for 500 components
- [ ] Template application completes within 5 seconds
- [ ] Copy operation completes within 3 seconds

### Data Validation Requirements

- [ ] Project name required (3-100 chars)
- [ ] FMEA type required
- [ ] At least 1 component required in From Scratch path
- [ ] Component name required (3-100 chars)
- [ ] File upload rejects files > 5 MB
- [ ] Column mapping requires Component Name and Hierarchy Level
- [ ] S/O/D ratings must be 1-10

### User Experience Requirements

- [ ] All modals have close button and ESC key support
- [ ] All forms have Cancel and Continue/Submit buttons
- [ ] All loading operations show progress indicators
- [ ] All validation errors display user-friendly messages
- [ ] All tooltips appear on hover within 200ms
- [ ] All autocomplete suggestions appear within 300ms
- [ ] Color coding is consistent (green=success, red=error, blue=selected)
- [ ] Empty states show helpful messages

## Technical Details

### Frontend Components

**Pages:**
- `WizardModal.tsx` - Main wizard container
- `WelcomeStep.tsx` - Path selection
- `TemplateSelectStep.tsx` - Template gallery
- `TemplateCustomizeStep.tsx` - Customization form
- `BOMUploadStep.tsx` - File upload
- `BOMMapStep.tsx` - Column mapping
- `BOMPreviewStep.tsx` - Hierarchy preview
- `ScratchSetupStep.tsx` - Project setup
- `ScratchComponentsStep.tsx` - Inline grid
- `ScratchFailuresStep.tsx` - Failure mode wizard
- `ScratchRatingsStep.tsx` - S/O/D rating screens
- `SummaryStep.tsx` - Final summary
- `CopySelectStep.tsx` - FMEA list

**Components:**
- `PathCard.tsx` - Path selection card
- `TemplateCard.tsx` - Template display card
- `FileDropZone.tsx` - Drag-and-drop upload
- `ColumnMapper.tsx` - Column mapping table
- `TreePreview.tsx` - Hierarchy visualization
- `InlineComponentGrid.tsx` - Editable grid
- `RatingScale.tsx` - 1-10 visual scale
- `ProgressBar.tsx` - Wizard progress

**Hooks:**
- `useWizardState.ts` - Wizard state management
- `useTemplates.ts` - Template fetching
- `useBOMParser.ts` - BOM file parsing
- `useWizardProgress.ts` - Progress persistence

**Utilities:**
- `bomParser.ts` - Excel/CSV parsing (xlsx library)
- `columnDetector.ts` - Auto-detect column mappings
- `hierarchyBuilder.ts` - Build tree from flat BOM
- `templateApplicator.ts` - Apply template with customizations

### Backend Endpoints

**Wizard:**
- `GET /api/wizard/templates?industry={industry}` - List templates
- `POST /api/wizard/apply-template` - Apply template with customizations
- `POST /api/wizard/import-bom` - Import BOM file
- `GET /api/wizard/progress` - Get saved wizard state
- `POST /api/wizard/progress` - Save wizard state
- `DELETE /api/wizard/progress` - Clear wizard state

**Templates:**
- Template data stored in database
- 12 industry templates pre-loaded
- Each template includes: componentData (JSON), failureModeData (JSON), customization rules

### Database Models

**Template:**
- id, name, description, industry, complexity (1-5), featured (boolean), popularity (integer), componentData (JSON), failureModeData (JSON), customization (JSON), createdAt, updatedAt

**WizardProgress:**
- id, userId (always "single-user" for MVP), currentStep, path, data (JSON), createdAt, updatedAt
