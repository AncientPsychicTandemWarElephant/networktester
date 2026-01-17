# sow-226: Requirement ↔ Component Navigation - Context

**Last Updated:** 2025-11-22
**Status:** Ready for Implementation

---

## Relevant File Paths

**Frontend Pages:**
- `/packages/frontend/src/pages/RequirementsPage.tsx` - Add RelatedEntitiesPanel
- `/packages/frontend/src/pages/ComponentsPage.tsx` - Add second RelatedEntitiesPanel
- `/packages/frontend/src/pages/RequirementsPage.css` - Split-panel layout
- `/packages/frontend/src/pages/ComponentsPage.css` - Update for multiple panels

**Database:**
- `/packages/backend/prisma/schema.prisma` - RequirementComponentLink table

**Testing:**
- `/packages/frontend/e2e/phase15-requirement-component-nav.spec.ts` - NEW

---

## Architecture Decisions

### Multiple RelatedEntitiesPanels on ComponentsPage

**Challenge:** ComponentsPage now has TWO navigation pairs:
1. Component → FailureMode (sow-225)
2. Component → Requirement (sow-226)

**Solution Options:**

**Option A: Tabbed Interface**
```tsx
<Tabs>
  <Tab label="Failure Modes">
    <RelatedEntitiesPanel targetEntityType="failuremode" />
  </Tab>
  <Tab label="Requirements">
    <RelatedEntitiesPanel targetEntityType="requirement" />
  </Tab>
</Tabs>
```

**Option B: Collapsible Panels**
```tsx
<Accordion>
  <AccordionItem title="Related Failure Modes (5)">
    <RelatedEntitiesPanel targetEntityType="failuremode" />
  </AccordionItem>
  <AccordionItem title="Satisfied Requirements (3)">
    <RelatedEntitiesPanel targetEntityType="requirement" />
  </AccordionItem>
</Accordion>
```

**Option C: Stacked Panels**
```tsx
<div className="related-panels-stack">
  <RelatedEntitiesPanel targetEntityType="failuremode" title="Failure Modes" />
  <RelatedEntitiesPanel targetEntityType="requirement" title="Requirements" />
</div>
```

**Recommendation:** Option B (Collapsible Accordion)
- Shows all relationships at once
- User can expand/collapse as needed
- Counts visible in headers
- No tab switching required

---

### Link Table: RequirementComponentLink

**Database Schema (Verified):**
```prisma
model RequirementComponentLink {
  id             String      @id @default(uuid())
  requirementId  String
  componentId    String
  createdAt      DateTime    @default(now())

  requirement    Requirement @relation(fields: [requirementId], references: [id])
  component      Component   @relation(fields: [componentId], references: [id])

  @@unique([requirementId, componentId])
}
```

---

## API Contracts

**Existing Endpoints:**

### GET /api/v1/requirements/:id/components
Response: `{ components: Component[], total: number }`

### GET /api/v1/components/:id/requirements
Response: `{ requirements: Requirement[], total: number }`

---

## Integration Points

### RequirementsPage Integration

```tsx
<RelatedEntitiesPanel
  sourceEntity={{
    type: 'requirement',
    id: selectedRequirement.id,
    name: selectedRequirement.title
  }}
  targetEntityType="component"
  linkTable="RequirementComponentLink"
  title="Implementing Components"
  onNavigate={(comp) => navigate(`/components?id=${comp.id}`)}
/>
```

### ComponentsPage Integration (Multiple Panels)

```tsx
{selectedComponent && (
  <Accordion>
    <AccordionItem title={`Failure Modes (${failureModesCount})`}>
      <RelatedEntitiesPanel
        sourceEntity={{ type: 'component', id: selectedComponent.id, name: selectedComponent.name }}
        targetEntityType="failuremode"
        linkTable="ComponentFailureLink"
      />
    </AccordionItem>

    <AccordionItem title={`Requirements (${requirementsCount})`}>
      <RelatedEntitiesPanel
        sourceEntity={{ type: 'component', id: selectedComponent.id, name: selectedComponent.name }}
        targetEntityType="requirement"
        linkTable="RequirementComponentLink"
      />
    </AccordionItem>
  </Accordion>
)}
```

---

## Notes

- ComponentsPage will accumulate multiple panels as Wave 14 progresses
- Consider extracting accordion pattern to shared component
- Requirements traceability is critical for compliance/audits
- This enables requirement coverage analysis

---

**Last Updated:** 2025-11-22
