# Visualizations Phase 2 - Tasks (OPTIONAL)

**STATUS:** OPTIONAL - Implement only if time allows after all core features complete

## Phase 1: Backend Data Endpoints

### Enhance Visualization Service
- [ ] Open `/packages/backend/src/services/visualizations.service.ts`
- [ ] Implement `getNetworkGraphData()` - Build nodes (all entities) + edges (relationships)
- [ ] Implement `getStoryFlowTimelineData(storyId)` - Build chronological timeline with branches
- [ ] Implement `getRiskFlowSankeyData()` - Build multi-level flow (failure → component → state → severity)

### Enhance Visualization Routes
- [ ] Open `/packages/backend/src/routes/visualizations.routes.ts`
- [ ] Implement GET `/api/visualizations/network-graph`
- [ ] Implement GET `/api/visualizations/story-flow-timeline/:storyId`
- [ ] Implement GET `/api/visualizations/risk-flow-sankey`

### Backend Testing
- [ ] Add tests to `/packages/backend/src/__tests__/visualizations.test.ts`
- [ ] Test network graph data structure
- [ ] Test timeline data chronology
- [ ] Test Sankey flow data
- [ ] Run tests: `npm test visualizations.test.ts`

## Phase 2: Advanced Visualization Components

### Shared Types
- [ ] Open `/packages/shared/src/types/visualizations.ts`
- [ ] Define `NetworkGraphData` interface
- [ ] Define `StoryFlowTimelineData` interface
- [ ] Define `RiskFlowSankeyData` interface

### React Query Hooks
- [ ] Open `/packages/frontend/src/hooks/useVisualizations.ts`
- [ ] Implement `useNetworkGraph()` hook
- [ ] Implement `useStoryFlowTimeline(storyId)` hook
- [ ] Implement `useRiskFlowSankey()` hook

### Enhance Visualizations Page
- [ ] Open `/packages/frontend/src/pages/VisualizationsPage.tsx`
- [ ] Add 3 new tabs: Network Graph, Story Flow, Risk Flow
- [ ] Total tabs now: 7 (4 from Phase 1 + 3 from Phase 2)

### Visualization 5: Network Graph
- [ ] Create `/packages/frontend/src/components/viz/NetworkGraph.tsx`
- [ ] Install vis-network OR use D3 force simulation
- [ ] Render nodes (all entities with type-specific icons/colors)
- [ ] Render edges (relationships)
- [ ] Apply force-directed layout (d3-force)
- [ ] Add node clustering by type
- [ ] Add hover tooltips (show entity details)
- [ ] Add click handler (navigate to entity detail)
- [ ] Implement zoom/pan
- [ ] Add entity type filter (show/hide components, failures, etc.)
- [ ] Add export to SVG button
- [ ] Optimize for large graphs (100+ nodes)

### Visualization 6: Story Flow Timeline
- [ ] Create `/packages/frontend/src/components/viz/StoryFlowTimeline.tsx`
- [ ] Use vis-timeline OR custom D3 horizontal timeline
- [ ] X-axis: Time (chronological sequence)
- [ ] Y-axis: Steps (one row per step or state lane)
- [ ] Render steps as blocks on timeline
- [ ] Color-code steps by state
- [ ] Render off-ramps as branching lines to failures
- [ ] Add hover tooltips (show step details, off-ramp likelihood)
- [ ] Add click handler (edit step/off-ramp)
- [ ] Implement timeline scrubbing (drag to navigate)
- [ ] Add export to SVG button

### Visualization 7: Risk Flow Sankey
- [ ] Create `/packages/frontend/src/components/viz/RiskFlowSankey.tsx`
- [ ] Use d3-sankey for layout
- [ ] Levels: Failures → Components → States → Severity
- [ ] Nodes: Entity boxes at each level
- [ ] Links: Flow with width proportional to RPN
- [ ] Color-code links by severity
- [ ] Add hover tooltips (show flow details)
- [ ] Add click handler (filter by node)
- [ ] Implement zoom/pan
- [ ] Add export to SVG button

### Export Functionality
- [ ] Reuse export utilities from Phase 1
- [ ] Test export quality for complex visualizations
- [ ] Ensure high resolution for presentations

## Phase 3: Testing & Polish

### Component Testing
- [ ] Test NetworkGraph renders
- [ ] Test StoryFlowTimeline renders
- [ ] Test RiskFlowSankey renders
- [ ] Test interactivity (click, hover, zoom)
- [ ] Run tests: `npm test`

### Integration Testing
- [ ] Test with complex datasets
- [ ] Test with minimal data
- [ ] Test export workflows

### E2E Testing
- [ ] Add to `/packages/FMEASTUDIO/tests/e2e/visualizations.spec.ts`
- [ ] Test: View network graph
- [ ] Test: Filter network by entity type
- [ ] Test: View story flow timeline
- [ ] Test: View risk flow Sankey
- [ ] Test: Export visualizations
- [ ] Run E2E: `npm run test:e2e`

### Performance Testing
- [ ] Test network graph with 100+ nodes
- [ ] Test timeline with 30+ steps
- [ ] Test Sankey with complex flows
- [ ] Optimize slow rendering

### UI/UX Testing
- [ ] Test with real data
- [ ] Verify visual clarity
- [ ] Test export quality

### Accessibility Audit
- [ ] Keyboard navigation
- [ ] Screen reader support
- [ ] Color contrast

### Cross-Browser Testing
- [ ] Chrome, Firefox, Safari, Edge

## Documentation

- [ ] User guide for advanced visualizations
- [ ] Document network graph interpretation
- [ ] Document timeline layout
- [ ] Document Sankey flow reading

## Code Review & Quality

- [ ] TypeScript type checking passes
- [ ] Linting passes
- [ ] Formatting applied
- [ ] No console errors

## Next Steps

**IMPORTANT:** Only implement Phase 2 if:
1. All core features (Phases 1-7) are complete
2. Time and budget allow
3. User research indicates need for advanced visualizations

Otherwise, defer to post-MVP enhancement phase.

## Completed Tasks Summary

[Tasks will be checked off IF this optional phase is implemented]

## Blockers

- **Hard Blocker:** Must complete all core phases first
- **Soft Blocker:** Time/budget constraints may prevent implementation

## Notes

- Phase 2 is **OPTIONAL** - Not required for MVP
- Estimated 12-16 hours - Significant investment
- Consider user feedback before implementing
- May be better as paid add-on feature

---
**Last Updated:** 2025-11-06 18:15
**Progress:** 0/60 tasks completed (0%) - NOT STARTED
**Estimated Completion:** Optional - Post-MVP
