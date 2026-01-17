# sow-225: Component ↔ FailureMode Navigation - Task Checklist

**Last Updated:** 2025-11-22
**Status:** Not Started

---

## Task Checklist

### Phase 1: ComponentsPage → FailureModes (1 hour)

- [ ] **Task 1:** Add RelatedEntitiesPanel import to ComponentsPage.tsx
  - Import: `import { RelatedEntitiesPanel } from '../components/RelatedEntitiesPanel';`
  - Import React Router: `import { useNavigate } from 'react-router-dom';`

- [ ] **Task 2:** Add state for selected component
  - Add: `const [selectedComponent, setSelectedComponent] = useState<Component | null>(null);`
  - Add: `const navigate = useNavigate();`

- [ ] **Task 3:** Add row click handler to AG Grid
  - Create: `const handleRowClick = (event: any) => { setSelectedComponent(event.data); }`
  - Add to AGGridReact: `onRowClicked={handleRowClick}`

- [ ] **Task 4:** Update ComponentsPage layout to split-panel
  - Wrap existing grid in `<div className="split-panel-layout">`
  - Add grid-panel div: `<div className="grid-panel">`
  - Add RelatedEntitiesPanel conditionally

- [ ] **Task 5:** Add RelatedEntitiesPanel component
  - sourceEntity: `{ type: 'component', id: selectedComponent.id, name: selectedComponent.name }`
  - targetEntityType: `"failuremode"`
  - linkTable: `"ComponentFailureLink"`
  - title: `"Related Failure Modes"`
  - onNavigate: `(fm) => navigate(\`/cause-effect?id=${fm.id}\`)`

- [ ] **Task 6:** Add split-panel CSS to ComponentsPage.css
  - Add: `.split-panel-layout { display: grid; grid-template-columns: 70% 30%; gap: 1rem; }`
  - Add: `.grid-panel { min-width: 0; }`
  - Add media query for mobile

---

### Phase 2: CauseEffectPage → Components (1 hour)

- [ ] **Task 7:** Add RelatedEntitiesPanel import to CauseEffectPage.tsx
  - Import: `import { RelatedEntitiesPanel } from '../components/RelatedEntitiesPanel';`
  - Import React Router: `import { useNavigate } from 'react-router-dom';`

- [ ] **Task 8:** Add state for selected failure mode
  - Add: `const [selectedFailureMode, setSelectedFailureMode] = useState<CauseEffect | null>(null);`
  - Add: `const navigate = useNavigate();`

- [ ] **Task 9:** Add row click handler to failure modes grid
  - Create: `const handleRowClick = (event: any) => { setSelectedFailureMode(event.data); }`
  - Add to AGGridReact: `onRowClicked={handleRowClick}`

- [ ] **Task 10:** Update CauseEffectPage layout to split-panel
  - Wrap existing grid in `<div className="split-panel-layout">`
  - Add grid-panel div
  - Add RelatedEntitiesPanel conditionally

- [ ] **Task 11:** Add RelatedEntitiesPanel component
  - sourceEntity: `{ type: 'failuremode', id: selectedFailureMode.id, name: selectedFailureMode.failureMode }`
  - targetEntityType: `"component"`
  - linkTable: `"ComponentFailureLink"`
  - title: `"Related Components"`
  - onNavigate: `(comp) => navigate(\`/components?id=${comp.id}\`)`

- [ ] **Task 12:** Add split-panel CSS to CauseEffectPage.css
  - Add: `.split-panel-layout { display: grid; grid-template-columns: 70% 30%; gap: 1rem; }`
  - Add: `.grid-panel { min-width: 0; }`
  - Add media query for mobile

---

### Phase 3: Testing (30-45 min)

- [ ] **Task 13:** Create E2E test file
  - File: `packages/frontend/e2e/phase15-component-failuremode-nav.spec.ts`
  - Setup: Import Playwright, create test suite

- [ ] **Task 14:** Write E2E test: Forward navigation
  - Navigate to /components
  - Click component row
  - Assert RelatedEntitiesPanel visible
  - Assert panel title "Related Failure Modes"
  - Click failure mode in panel
  - Assert navigation to /cause-effect

- [ ] **Task 15:** Write E2E test: Reverse navigation
  - Navigate to /cause-effect
  - Click failure mode row
  - Assert RelatedEntitiesPanel visible
  - Assert panel title "Related Components"
  - Click component in panel
  - Assert navigation to /components

- [ ] **Task 16:** Write E2E test: Multi-hop navigation
  - Start at /components
  - Click component A → failure mode X
  - Navigate to /cause-effect
  - Click component B → failure mode Y
  - Verify 3-hop path works

- [ ] **Task 17:** Write E2E test: Empty state
  - Create component with no failure modes
  - Click component
  - Assert panel shows "No failure modes linked"

- [ ] **Task 18:** Write E2E test: Keyboard navigation
  - Tab to grid row, press Enter
  - Verify panel appears
  - Tab to panel item, press Enter
  - Verify navigation works

- [ ] **Task 19:** Run E2E tests and verify all pass
  - Run: `pnpm test:e2e`
  - Fix any failing tests
  - Verify 85%+ coverage

---

### Polish (15-30 min)

- [ ] **Task 20:** Test responsive layout
  - Resize browser to mobile width
  - Verify panels stack vertically
  - Verify no horizontal scroll

- [ ] **Task 21:** Test with large datasets
  - Create component with 100+ failure modes
  - Verify panel scrolls correctly
  - Verify performance is acceptable (< 500ms)

- [ ] **Task 22:** Add loading states
  - Verify skeleton loader shows while fetching
  - Verify panel updates on selection change

- [ ] **Task 23:** Verify accessibility
  - Test with keyboard only (Tab, Enter, Esc)
  - Test with screen reader
  - Verify ARIA labels present

---

## Next Steps

1. Start with **Tasks 1-6** (ComponentsPage forward navigation)
2. Test manually in browser
3. Move to **Tasks 7-12** (CauseEffectPage reverse navigation)
4. Test bidirectional navigation manually
5. Write E2E tests **Tasks 13-19**
6. Polish with **Tasks 20-23**

---

## Blockers

- None identified yet

---

## Notes

- RelatedEntitiesPanel component already exists (Phase 15)
- No backend changes needed (endpoints exist)
- Pattern will be reused for SoWs 226-238
- Split-panel CSS can be extracted to shared stylesheet if needed
- Consider adding "Pin panel open" feature in future

---

**Task Completion:** 0/23 (0%)
**Estimated Time Remaining:** 2-3 hours
