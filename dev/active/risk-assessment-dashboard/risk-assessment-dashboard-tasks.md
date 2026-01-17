# Risk Assessment Dashboard - Tasks

## Phase 1: Backend Analytics API

### Analytics Service Layer
- [ ] Create `/packages/backend/src/services/analytics.service.ts`
- [ ] Implement `calculateKPIs()` method
- [ ] Implement `getParetoData()` method
- [ ] Implement `getRiskByComponent()` method
- [ ] Implement `getRiskByState()` method
- [ ] Implement `getCriticalFailures()` method
- [ ] Implement `getMitigationEffectiveness()` method
- [ ] Add query optimization (indexes, eager loading)
- [ ] Add caching layer (optional, for performance)

### Analytics Routes
- [ ] Create `/packages/backend/src/routes/analytics.routes.ts`
- [ ] Implement GET `/api/analytics/kpis` route
- [ ] Implement GET `/api/analytics/pareto` route
- [ ] Implement GET `/api/analytics/by-component` route
- [ ] Implement GET `/api/analytics/by-state` route
- [ ] Implement GET `/api/analytics/critical-failures` route
- [ ] Implement GET `/api/analytics/mitigation-effectiveness` route
- [ ] Register routes in `/packages/backend/src/index.ts`

### Backend Testing
- [ ] Create `/packages/backend/src/__tests__/analytics.test.ts`
- [ ] Test: Calculate KPIs (total RPN, critical count, etc.)
- [ ] Test: Pareto data sorted correctly
- [ ] Test: Risk by component aggregation
- [ ] Test: Risk by state aggregation
- [ ] Test: Critical failures filter (RPN > 200)
- [ ] Test: Mitigation effectiveness calculation
- [ ] Run tests: `npm test analytics.test.ts`
- [ ] Verify 85%+ coverage

## Phase 2: Dashboard UI Components

### Shared Types
- [ ] Create `/packages/shared/src/types/analytics.ts`
- [ ] Define `DashboardKPIs` interface
- [ ] Define `ParetoData` interface
- [ ] Define `ComponentRisk` interface
- [ ] Define `StateRisk` interface
- [ ] Define `CriticalFailure` interface
- [ ] Define `MitigationEffectiveness` interface
- [ ] Export all types

### React Query Hooks
- [ ] Create `/packages/frontend/src/hooks/useAnalytics.ts`
- [ ] Implement `useKPIs()` hook
- [ ] Implement `useParetoData()` hook
- [ ] Implement `useRiskByComponent()` hook
- [ ] Implement `useRiskByState()` hook
- [ ] Implement `useCriticalFailures()` hook
- [ ] Implement `useMitigationEffectiveness()` hook
- [ ] Add error handling
- [ ] Add loading states

### Dashboard Page
- [ ] Create `/packages/frontend/src/pages/RiskDashboardPage.tsx`
- [ ] Create `/packages/frontend/src/pages/RiskDashboardPage.css`
- [ ] Set up responsive grid layout (CSS Grid)
- [ ] Add page header with title and refresh button
- [ ] Add date range filter (future enhancement placeholder)
- [ ] Handle loading state (skeleton loaders)
- [ ] Handle error state
- [ ] Implement auto-layout for dashboard sections

### Install Charting Library
- [ ] Choose chart library (Chart.js or Recharts)
- [ ] Install: `npm install chart.js react-chartjs-2` OR `npm install recharts`
- [ ] Configure chart defaults (colors, fonts, responsiveness)
- [ ] Create chart wrapper components

### KPI Cards Component
- [ ] Create `/packages/frontend/src/components/dashboard/KPICards.tsx`
- [ ] Display Total RPN card
- [ ] Display Critical Failures Count card
- [ ] Display Components at Risk card
- [ ] Display Mitigation Coverage % card
- [ ] Add color coding (green/yellow/red)
- [ ] Add trend indicators (up/down arrows, future)
- [ ] Responsive grid (4 cols desktop, 2 cols tablet, 1 col mobile)

### Pareto Chart Component
- [ ] Create `/packages/frontend/src/components/dashboard/ParetoChart.tsx`
- [ ] Set up combo chart (bar + line)
- [ ] X-axis: Failure names (sorted by RPN)
- [ ] Y-axis: RPN (bars)
- [ ] Secondary Y-axis: Cumulative % (line)
- [ ] Add 80% threshold line
- [ ] Add tooltip (show failure details)
- [ ] Add click handler (navigate to failure detail)
- [ ] Responsive sizing

### Risk by Component Chart
- [ ] Create `/packages/frontend/src/components/dashboard/RiskByComponentChart.tsx`
- [ ] Set up horizontal bar chart
- [ ] X-axis: Total RPN
- [ ] Y-axis: Component names
- [ ] Color code by RPN severity
- [ ] Add tooltip (show component path, failures count)
- [ ] Add click handler (navigate to component detail)
- [ ] Handle long component names (truncation)

### Risk by State Chart
- [ ] Create `/packages/frontend/src/components/dashboard/RiskByStateChart.tsx`
- [ ] Set up stacked bar chart
- [ ] X-axis: State names
- [ ] Y-axis: RPN
- [ ] Stacks: Critical, High, Medium, Low
- [ ] Add state color indicators
- [ ] Add tooltip (show breakdown)
- [ ] Add click handler (filter critical failures table)

### Critical Failures Table
- [ ] Create `/packages/frontend/src/components/dashboard/CriticalFailuresTable.tsx`
- [ ] Display sortable table
- [ ] Columns: Failure Name, Base RPN, Max RPN, Max State, Components Affected
- [ ] Add row click (navigate to failure detail)
- [ ] Add sorting (by any column)
- [ ] Add filtering (by state, component)
- [ ] Add pagination (if > 20 critical failures)
- [ ] Color-code RPN cells
- [ ] Responsive table (horizontal scroll on mobile)

### Mitigation Effectiveness Chart
- [ ] Create `/packages/frontend/src/components/dashboard/MitigationEffectivenessChart.tsx`
- [ ] Set up bubble chart
- [ ] X-axis: Off-ramp likelihood (before mitigation)
- [ ] Y-axis: Average mitigation effectiveness
- [ ] Bubble size: Number of mitigation layers
- [ ] Color: Implemented vs Not Implemented
- [ ] Add tooltip (show failure, step, mitigations)
- [ ] Highlight vulnerable off-ramps (high likelihood, low effectiveness)

### Trend Chart Placeholder
- [ ] Create placeholder component "Trend Chart - Coming Soon"
- [ ] Explain: "Requires historical data snapshots"
- [ ] Show mockup or example
- [ ] Add to Phase 13S roadmap

### Route Integration
- [ ] Add RiskDashboardPage route to `/packages/frontend/src/App.tsx`
- [ ] Add route path: `/risk-dashboard`
- [ ] Add to tab navigation (5th tab)
- [ ] Add tab icon (📊 or 📈)
- [ ] Test navigation from other tabs

## Phase 3: Export & Interactivity

### Export Utilities
- [ ] Create `/packages/frontend/src/utils/exportUtils.ts`
- [ ] Install jsPDF: `npm install jspdf`
- [ ] Install xlsx: `npm install xlsx`
- [ ] Implement `exportDashboardToPDF()` function
- [ ] Implement `exportDashboardToExcel()` function
- [ ] Handle chart to image conversion (canvas)
- [ ] Add export buttons to dashboard header

### PDF Export
- [ ] Add [Export PDF] button
- [ ] Generate PDF document with jsPDF
- [ ] Include KPI cards section
- [ ] Include charts as images
- [ ] Include critical failures table
- [ ] Add header/footer with date, project name
- [ ] Preserve layout and colors
- [ ] Download file: `fmea-dashboard-{date}.pdf`
- [ ] Test across browsers

### Excel Export
- [ ] Add [Export Excel] button
- [ ] Generate Excel workbook with xlsx
- [ ] Sheet 1: KPI Summary
- [ ] Sheet 2: Pareto Data (raw numbers)
- [ ] Sheet 3: Risk by Component (raw data)
- [ ] Sheet 4: Risk by State (raw data)
- [ ] Sheet 5: Critical Failures (full table)
- [ ] Sheet 6: Mitigation Effectiveness (raw data)
- [ ] Add formatting (headers, colors)
- [ ] Download file: `fmea-dashboard-{date}.xlsx`

### Interactive Features
- [ ] Implement drill-down: Click Pareto bar → Filter critical table
- [ ] Implement drill-down: Click component bar → Navigate to component
- [ ] Implement drill-down: Click state bar → Filter failures by state
- [ ] Implement cross-highlighting: Hover component → Highlight in charts
- [ ] Add [Refresh Data] button
- [ ] Add auto-refresh toggle (future enhancement)
- [ ] Add filter panel (component, state, date range)

### Print-Friendly CSS
- [ ] Add `@media print` styles
- [ ] Hide navigation, buttons
- [ ] Optimize page breaks
- [ ] Ensure charts print clearly
- [ ] Test print preview

## Phase 4: Testing & Polish

### Component Testing
- [ ] Create `/packages/frontend/src/__tests__/RiskDashboardPage.test.tsx`
- [ ] Test: Page renders with loading state
- [ ] Test: Page renders with all sections
- [ ] Test: KPI cards display correct values
- [ ] Create `/packages/frontend/src/__tests__/ParetoChart.test.tsx`
- [ ] Test: Chart renders with data
- [ ] Test: Click bar navigates correctly
- [ ] Test all other dashboard components
- [ ] Run tests: `npm test RiskDashboardPage`

### Integration Testing
- [ ] Test full dashboard load (all API calls in parallel)
- [ ] Test filter interactions
- [ ] Test drill-down flows
- [ ] Test export PDF workflow
- [ ] Test export Excel workflow
- [ ] Test cross-highlighting
- [ ] Test error handling (API failures)

### E2E Testing
- [ ] Create `/packages/FMEASTUDIO/tests/e2e/dashboard.spec.ts`
- [ ] Test: Navigate to Risk Dashboard
- [ ] Test: Verify all sections load
- [ ] Test: Click Pareto bar filters table
- [ ] Test: Export PDF downloads
- [ ] Test: Export Excel downloads
- [ ] Test: Verify PDF content
- [ ] Test: Verify Excel content
- [ ] Run E2E: `npm run test:e2e`

### Analytics Accuracy Testing
- [ ] Verify Total RPN calculation (sum all failures)
- [ ] Verify Critical count (RPN > 200)
- [ ] Verify Pareto 80/20 rule
- [ ] Verify Risk by Component aggregation
- [ ] Verify Risk by State aggregation
- [ ] Verify Mitigation Coverage % calculation
- [ ] Test with edge cases (0 failures, 1 failure, 100 failures)

### UI/UX Testing
- [ ] Test responsive layout (desktop, tablet, mobile)
- [ ] Test with minimal data (1 failure)
- [ ] Test with typical data (50 failures)
- [ ] Test with large data (100+ failures)
- [ ] Test chart tooltips
- [ ] Test table sorting
- [ ] Test filter interactions
- [ ] Test print layout

### Accessibility Audit
- [ ] Keyboard navigation works
- [ ] Focus indicators visible
- [ ] Screen reader announces KPI values
- [ ] Charts have accessible labels
- [ ] Table is keyboard navigable
- [ ] Color contrast sufficient
- [ ] ARIA attributes where needed

### Performance Testing
- [ ] Measure page load time (< 2s target)
- [ ] Measure each API endpoint (< 500ms target)
- [ ] Measure chart render time (< 300ms target)
- [ ] Measure PDF export time (< 3s target)
- [ ] Test with 100 failures, 50 components, 15 states
- [ ] Check for memory leaks
- [ ] Optimize slow queries

### Cross-Browser Testing
- [ ] Chrome (latest)
- [ ] Firefox (latest)
- [ ] Safari (latest)
- [ ] Edge (latest)
- [ ] Test chart rendering across browsers
- [ ] Test PDF export across browsers

## Documentation

- [ ] Document KPI calculation formulas
- [ ] Explain Pareto principle application
- [ ] Create user guide: "How to Read the Risk Dashboard"
- [ ] Document export formats
- [ ] Add API documentation for analytics endpoints
- [ ] Create dashboard interpretation guide

## Code Review & Quality

- [ ] TypeScript type checking passes: `npm run typecheck`
- [ ] Linting passes: `npm run lint`
- [ ] Formatting applied: `npm run format`
- [ ] No console errors in browser
- [ ] No unused imports or variables
- [ ] Check bundle size impact
- [ ] Verify all tests pass: `npm test`

## Next Steps

1. **Immediate:** Start Phase 1 - Create analytics service and routes
2. **Then:** Build dashboard UI components
3. **Then:** Add export functionality
4. **Finally:** Test and polish

## Completed Tasks Summary

[Tasks will be checked off as completed during implementation]

## Blockers

- **Hard Blocker:** Must complete all previous phases (data exists to aggregate)

## Notes & Discoveries

- Charting library choice impacts bundle size (Chart.js ~200KB, Recharts ~300KB)
- PDF export quality depends on chart canvas resolution
- Consider server-side PDF generation for better quality (future)
- Trend chart requires time-series data (Phase 13S feature)
- Real-time dashboard updates (WebSocket) deferred to future

---
**Last Updated:** 2025-11-06 17:30
**Progress:** 0/120 tasks completed (0%)
**Estimated Completion:** 10-14 hours (Week 4)
