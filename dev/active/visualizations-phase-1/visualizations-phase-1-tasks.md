# Visualizations Phase 1 - Tasks

## Phase 1: Backend Data Endpoints

### Visualization Service Layer
- [ ] Create `/packages/backend/src/services/visualizations.service.ts`
- [ ] Implement `getStateTransitionData()` - Extract state transitions from user stories
- [ ] Implement `getHeatmapData()` - Build failure × state RPN matrix
- [ ] Implement `getComponentTreeData()` - Build hierarchical component structure with RPN
- [ ] Implement `getCascadeData()` - Build failure → component flow data

### Visualization Routes
- [ ] Create `/packages/backend/src/routes/visualizations.routes.ts`
- [ ] Implement GET `/api/visualizations/state-transitions`
- [ ] Implement GET `/api/visualizations/heatmap`
- [ ] Implement GET `/api/visualizations/component-tree`
- [ ] Implement GET `/api/visualizations/cascade`
- [ ] Register routes in `/packages/backend/src/index.ts`

### Backend Testing
- [ ] Create `/packages/backend/src/__tests__/visualizations.test.ts`
- [ ] Test state transition data extraction
- [ ] Test heatmap matrix generation
- [ ] Test component tree hierarchy
- [ ] Test cascade flow data
- [ ] Run tests: `npm test visualizations.test.ts`

## Phase 2: Visualization Components

### Install Libraries
- [ ] Install D3.js: `npm install d3 @types/d3`
- [ ] Install Recharts: `npm install recharts`
- [ ] Install html-to-image: `npm install html-to-image`

### Shared Types
- [ ] Create `/packages/shared/src/types/visualizations.ts`
- [ ] Define `StateTransitionData` interface
- [ ] Define `HeatmapData` interface
- [ ] Define `ComponentTreeData` interface
- [ ] Define `CascadeData` interface

### React Query Hooks
- [ ] Create `/packages/frontend/src/hooks/useVisualizations.ts`
- [ ] Implement `useStateTransitions()` hook
- [ ] Implement `useHeatmapData()` hook
- [ ] Implement `useComponentTree()` hook
- [ ] Implement `useCascadeData()` hook

### Visualizations Page
- [ ] Create `/packages/frontend/src/pages/VisualizationsPage.tsx`
- [ ] Create `/packages/frontend/src/pages/VisualizationsPage.css`
- [ ] Set up tab navigation (4 tabs: State Transition, Heatmap, Component Tree, Cascade)
- [ ] Add page header with export button
- [ ] Handle loading states
- [ ] Handle error states

### Visualization 1: State Transition Diagram
- [ ] Create `/packages/frontend/src/components/viz/StateTransitionDiagram.tsx`
- [ ] Set up SVG canvas with D3
- [ ] Render nodes (states) as circles
- [ ] Render edges (transitions) as arrows
- [ ] Apply force-directed layout (d3-force)
- [ ] Add state colors (from state colorCode)
- [ ] Add node labels (state names)
- [ ] Add edge labels (transition count)
- [ ] Implement zoom/pan (d3-zoom)
- [ ] Add hover tooltips
- [ ] Add click handler (navigate to state detail)
- [ ] Add export to SVG button

### Visualization 2: Risk Heatmap
- [ ] Create `/packages/frontend/src/components/viz/RiskHeatmap.tsx`
- [ ] Use Recharts or D3 heatmap
- [ ] X-axis: States
- [ ] Y-axis: Failures
- [ ] Cells: RPN value (color intensity)
- [ ] Color scale: White (low) → Red (high)
- [ ] Add cell hover tooltips (show S, O, D breakdown)
- [ ] Add click handler (navigate to failure/state)
- [ ] Add legend (color scale)
- [ ] Responsive sizing
- [ ] Add export to PNG button

### Visualization 3: Component Dependency Tree
- [ ] Create `/packages/frontend/src/components/viz/ComponentDependencyTree.tsx`
- [ ] Set up SVG canvas with D3
- [ ] Use d3-hierarchy to build tree layout
- [ ] Render nodes (components) as rectangles
- [ ] Render edges (parent-child) as lines
- [ ] Color nodes by total RPN (green → yellow → red)
- [ ] Add node labels (component names)
- [ ] Implement collapsible branches (click to expand/collapse)
- [ ] Add hover tooltips (show RPN, failures count)
- [ ] Implement zoom/pan
- [ ] Add export to SVG button

### Visualization 4: Failure Cascade Diagram
- [ ] Create `/packages/frontend/src/components/viz/FailureCascadeDiagram.tsx`
- [ ] Set up SVG canvas with D3
- [ ] Use d3-sankey for Sankey diagram layout
- [ ] Nodes: Failures (left), Components (middle), States (right)
- [ ] Links: Flow from failure → component → state
- [ ] Link width: Proportional to RPN
- [ ] Color links by severity
- [ ] Add hover tooltips (show flow details)
- [ ] Add click handler (navigate to failure/component/state)
- [ ] Implement zoom/pan
- [ ] Add export to SVG button

### Export Functionality
- [ ] Create export utility functions
- [ ] Implement `exportSVG(element, filename)` - Download SVG directly
- [ ] Implement `exportPNG(element, filename)` - Convert SVG to PNG via html-to-image
- [ ] Add export buttons to each visualization
- [ ] Test export quality across browsers

### Route Integration
- [ ] Add VisualizationsPage route to `/packages/frontend/src/App.tsx`
- [ ] Add route path: `/visualizations`
- [ ] Add to tab navigation (6th tab)
- [ ] Add tab icon (📊 or 🎨)

## Phase 3: Testing & Polish

### Component Testing
- [ ] Create `/packages/frontend/src/__tests__/VisualizationsPage.test.tsx`
- [ ] Test: Page renders with all 4 tabs
- [ ] Test: State transition diagram renders
- [ ] Test: Heatmap renders
- [ ] Test: Component tree renders
- [ ] Test: Cascade diagram renders
- [ ] Run tests: `npm test VisualizationsPage`

### Integration Testing
- [ ] Test visualization data accuracy
- [ ] Test interactivity (zoom, pan, hover)
- [ ] Test drill-down navigation
- [ ] Test export SVG workflow
- [ ] Test export PNG workflow

### E2E Testing
- [ ] Create `/packages/FMEASTUDIO/tests/e2e/visualizations.spec.ts`
- [ ] Test: Navigate to Visualizations page
- [ ] Test: View state transition diagram
- [ ] Test: Click state → Navigate to detail
- [ ] Test: View heatmap
- [ ] Test: Export heatmap as PNG
- [ ] Test: View component tree
- [ ] Test: View cascade diagram
- [ ] Run E2E: `npm run test:e2e`

### Performance Testing
- [ ] Measure visualization render time (< 2s target)
- [ ] Test with 100+ nodes (large graph)
- [ ] Test zoom/pan smoothness (60fps)
- [ ] Test export time (< 3s)

### UI/UX Testing
- [ ] Test responsive sizing
- [ ] Test with minimal data (1 state, 1 failure)
- [ ] Test with typical data (10 states, 50 failures)
- [ ] Test with large data (15 states, 100 failures)
- [ ] Test tooltips accuracy
- [ ] Test color contrast
- [ ] Test export image quality

### Accessibility Audit
- [ ] Keyboard navigation works
- [ ] Focus indicators visible
- [ ] Screen reader announces visualization type
- [ ] Interactive elements accessible
- [ ] Color not sole indicator (add labels)

### Cross-Browser Testing
- [ ] Chrome (latest)
- [ ] Firefox (latest)
- [ ] Safari (latest)
- [ ] Edge (latest)
- [ ] Test D3 visualizations across browsers
- [ ] Test export functionality

## Documentation

- [ ] Create user guide: "How to Interpret Visualizations"
- [ ] Document state transition diagram
- [ ] Document heatmap color scale
- [ ] Document component tree layout
- [ ] Document cascade diagram flow
- [ ] Add FAQ: "What does this visualization show?"

## Code Review & Quality

- [ ] TypeScript type checking passes
- [ ] Linting passes
- [ ] Formatting applied
- [ ] No console errors
- [ ] Check bundle size impact (D3 adds ~200KB)

## Next Steps

1. **Immediate:** Create backend visualization service
2. **Then:** Build state transition diagram
3. **Then:** Build other 3 visualizations
4. **Finally:** Test and polish

## Completed Tasks Summary

[Tasks will be checked off during implementation]

## Blockers

- **Hard Blocker:** Must complete all previous phases

## Notes

- D3.js learning curve steep - may take longer than estimated
- Consider using react-flow instead of D3 for state transition (easier)
- Heatmap could use Recharts instead of D3 (faster to implement)
- Export quality may vary across browsers

---
**Last Updated:** 2025-11-06 17:45
**Progress:** 0/85 tasks completed (0%)
**Estimated Completion:** 9-13 hours (Week 5)
