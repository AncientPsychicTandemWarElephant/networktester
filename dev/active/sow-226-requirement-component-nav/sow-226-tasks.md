# sow-226: Requirement ↔ Component Navigation - Task Checklist

**Last Updated:** 2025-11-22
**Status:** Not Started

---

## Task Checklist

### Phase 1: RequirementsPage → Components (1 hour)

- [ ] **Task 1:** Add imports to RequirementsPage.tsx
  - Import RelatedEntitiesPanel
  - Import useNavigate

- [ ] **Task 2:** Add state and handlers
  - Add selectedRequirement state
  - Add handleRowClick handler

- [ ] **Task 3:** Update layout to split-panel
  - Wrap grid in split-panel-layout div
  - Add RelatedEntitiesPanel conditionally

- [ ] **Task 4:** Configure RelatedEntitiesPanel
  - sourceEntity: requirement
  - targetEntityType: "component"
  - linkTable: "RequirementComponentLink"
  - onNavigate handler

- [ ] **Task 5:** Add CSS for split-panel layout
  - Add to RequirementsPage.css

---

### Phase 2: ComponentsPage → Requirements (1 hour)

- [ ] **Task 6:** Update ComponentsPage to use Accordion
  - Import Accordion component
  - Wrap existing panel + new panel in Accordion

- [ ] **Task 7:** Create first AccordionItem (Failure Modes)
  - Move existing failuremode panel into accordion
  - Add count to title

- [ ] **Task 8:** Create second AccordionItem (Requirements)
  - Add new requirement panel
  - Configure RelatedEntitiesPanel

- [ ] **Task 9:** Update ComponentsPage CSS
  - Style for stacked accordion panels

---

### Phase 3: Testing (30-45 min)

- [ ] **Task 10:** Create E2E test file
- [ ] **Task 11:** Test: Requirement → Components navigation
- [ ] **Task 12:** Test: Component → Requirements navigation
- [ ] **Task 13:** Test: Round-trip navigation
- [ ] **Task 14:** Test: Empty state (no components)
- [ ] **Task 15:** Run all tests and verify pass

---

**Task Completion:** 0/15 (0%)
**Estimated Time Remaining:** 2-3 hours
