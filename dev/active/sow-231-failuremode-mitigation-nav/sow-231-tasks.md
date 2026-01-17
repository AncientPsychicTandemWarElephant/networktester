# sow-231: FailureMode → Mitigation Navigation - Task Checklist

**Last Updated:** 2025-11-22
**Status:** Not Started

---

## Task Checklist

### Phase 1: CauseEffectPage → Mitigations (1.5 hours)

- [ ] **Task 1:** Create MitigationPanel.tsx component
  - Accept failureModeId prop
  - Fetch mitigations via React Query
  - Group by status

- [ ] **Task 2:** Add status badge rendering
  - Planned: 🟡 Yellow
  - In Progress: 🔵 Blue
  - Complete: ✅ Green

- [ ] **Task 3:** Add effectiveness rating display
  - Stars: ★★★★★ (1-5)
  - Show as inline rating

- [ ] **Task 4:** Add RPN delta display
  - Show: "RPN: 120 → 40 (↓ 67%)"
  - Color code: green for reduction, red for increase

- [ ] **Task 5:** Add fourth AccordionItem to CauseEffectPage
  - Title: "Mitigations (count)"
  - Use custom MitigationPanel component

- [ ] **Task 6:** Wire up navigation to MitigationsPage
  - Click mitigation → navigate with ID
  - Pass status filter if applicable

---

### Phase 2: Testing (45 min)

- [ ] **Task 7:** Create E2E test file
- [ ] **Task 8:** Test: FailureMode → Mitigation navigation
- [ ] **Task 9:** Test: Status badge colors display correctly
- [ ] **Task 10:** Test: RPN reduction calculation
- [ ] **Task 11:** Test: Empty state (no mitigations)
- [ ] **Task 12:** Test: Group by status works
- [ ] **Task 13:** Run all tests

---

**Task Completion:** 0/13 (0%)
**Estimated Time Remaining:** 2-3 hours
