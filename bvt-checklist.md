# CLAUDEMASTER WebUI BVT Checklist

## Based on Sprint 1 Requirements

### ✅ Completed Tests
- [x] Server connectivity (HTTP 200)
- [x] Security headers present
- [x] React application loads
- [x] Mobile meta tags configured
- [x] PWA support indicators
- [x] API health endpoint accessible

### 📋 Manual Verification Required

#### 1. Three-Panel Dashboard Layout
- [ ] **Project Hierarchy Panel (Left)**
  - [ ] Shows Goals → Epics → Tasks structure
  - [ ] Expandable/collapsible tree view
  - [ ] Visual hierarchy with indentation
  - [ ] Progress indicators for each level

- [ ] **Agent List Panel (Center)**
  - [ ] ⚠️ CRITICAL: Displays as VERTICAL LIST (not cards)
  - [ ] Shows agent name, status, last activity
  - [ ] Real-time status updates (Active/Idle/Error)
  - [ ] Click to view agent details
  - [ ] Search/filter functionality

- [ ] **Live Activity Feed (Right)**
  - [ ] Real-time updates (≤2 second latency)
  - [ ] Shows agent actions chronologically
  - [ ] Timestamp for each activity
  - [ ] Auto-scroll for new activities
  - [ ] Pause/resume feed functionality

#### 2. Approval System
- [ ] **UI/UX Approvals**
  - [ ] 🎨 emoji indicator visible
  - [ ] Approve/Reject buttons
  - [ ] Preview of proposed changes
  - [ ] Approval history log

- [ ] **Plan Divergence Approvals**
  - [ ] ⚠️ emoji indicator visible
  - [ ] Shows divergence details
  - [ ] Impact assessment
  - [ ] Override/Reject options

#### 3. Mobile Experience (375px width)
- [ ] **Touch Optimization**
  - [ ] All buttons/links ≥44px touch targets
  - [ ] No hover-only interactions
  - [ ] Touch-friendly spacing

- [ ] **Responsive Layout**
  - [ ] Panels stack vertically on mobile
  - [ ] Hamburger menu for navigation
  - [ ] No horizontal scrolling
  - [ ] Readable text without zooming

- [ ] **Gestures**
  - [ ] Swipe to navigate between panels
  - [ ] Pull-to-refresh activity feed
  - [ ] Long-press for context menus

#### 4. Real-time Features
- [ ] **WebSocket Connection**
  - [ ] Connection indicator
  - [ ] Auto-reconnect on disconnect
  - [ ] Offline mode handling

- [ ] **Live Updates**
  - [ ] Agent status changes immediate
  - [ ] Activity feed real-time
  - [ ] No manual refresh needed
  - [ ] Update animations smooth

#### 5. Navigation & Routing
- [ ] **No Navigation Traps**
  - [ ] Back button works everywhere
  - [ ] Clear breadcrumbs
  - [ ] Exit routes from all pages
  - [ ] Deep linking support

- [ ] **Route Consistency**
  - [ ] URLs update with navigation
  - [ ] Browser refresh maintains state
  - [ ] Bookmarkable pages

#### 6. Accessibility
- [ ] **Keyboard Navigation**
  - [ ] Tab order logical
  - [ ] Skip links present
  - [ ] Focus indicators visible
  - [ ] All functions keyboard accessible

- [ ] **Screen Reader**
  - [ ] ARIA labels present
  - [ ] Landmark regions defined
  - [ ] Dynamic updates announced
  - [ ] Form labels associated

#### 7. Performance
- [ ] **Load Times**
  - [ ] Initial load <3 seconds
  - [ ] Time to interactive <5 seconds
  - [ ] Smooth scrolling (60fps)

- [ ] **Resource Usage**
  - [ ] No memory leaks
  - [ ] Efficient re-renders
  - [ ] Lazy loading implemented

### 🐛 Known Issues to Verify

1. **Agent List Display Format**
   - Must be vertical list, NOT card layout
   - Previous versions had cards (incorrect)

2. **Approval Emoji Indicators**
   - 🎨 for UI/UX approvals
   - ⚠️ for plan divergence
   - Must be clearly visible

3. **Mobile Panel Stacking**
   - Panels should stack vertically
   - Swipe gestures between panels
   - No desktop-only features

### 📊 Success Criteria

- Component tests: >95% pass rate
- Integration tests: >90% pass rate  
- Lighthouse score: >85
- Touch target compliance: >90%
- E2E user journeys: >95% success
- 2-second real-time update latency
- Zero navigation traps
- WCAG 2.1 AA compliant