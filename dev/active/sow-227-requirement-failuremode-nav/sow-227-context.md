# sow-227: Requirement ↔ FailureMode Navigation - Context

**Last Updated:** 2025-11-22
**Status:** Ready for Implementation

---

## Relevant File Paths

**Frontend Pages:**
- `/packages/frontend/src/pages/RequirementsPage.tsx`
- `/packages/frontend/src/pages/CauseEffectPage.tsx`
- `/packages/frontend/src/pages/RequirementsPage.css`
- `/packages/frontend/src/pages/CauseEffectPage.css`

**Database:**
- `/packages/backend/prisma/schema.prisma` - RequirementFailureLink table

---

## Architecture Decisions

### Multiple Panels Strategy

**RequirementsPage Panels:**
1. Implementing Components (sow-226)
2. Related Failure Modes (sow-227) ← NEW

**CauseEffectPage Panels:**
1. Related Components (sow-225)
2. Affected Requirements (sow-227) ← NEW
3. Mitigations (sow-231) - coming later

**Solution:** Use Accordion/collapsible panels for all.

---

### Link Table: RequirementFailureLink

```prisma
model RequirementFailureLink {
  id             String      @id @default(uuid())
  requirementId  String
  causeEffectId  String
  createdAt      DateTime    @default(now())

  requirement    Requirement @relation(fields: [requirementId], references: [id])
  causeEffect    CauseEffect @relation(fields: [causeEffectId], references: [id])

  @@unique([requirementId, causeEffectId])
}
```

---

## API Contracts

### GET /api/v1/requirements/:id/failure-modes
Response: `{ failureModes: CauseEffect[], total: number }`

### GET /api/v1/cause-effects/:id/requirements
Response: `{ requirements: Requirement[], total: number }`

---

## Integration Points

### RequirementsPage (Accordion with 2 panels)

```tsx
<Accordion>
  <AccordionItem title="Implementing Components">
    <RelatedEntitiesPanel targetEntityType="component" />
  </AccordionItem>
  <AccordionItem title="Related Failure Modes">
    <RelatedEntitiesPanel
      targetEntityType="failuremode"
      linkTable="RequirementFailureLink"
    />
  </AccordionItem>
</Accordion>
```

### CauseEffectPage (Accordion with 2+ panels)

```tsx
<Accordion>
  <AccordionItem title="Related Components">
    <RelatedEntitiesPanel targetEntityType="component" />
  </AccordionItem>
  <AccordionItem title="Affected Requirements">
    <RelatedEntitiesPanel
      targetEntityType="requirement"
      linkTable="RequirementFailureLink"
    />
  </AccordionItem>
</Accordion>
```

---

## Notes

- Critical for safety requirements analysis
- Helps identify which failures violate safety requirements
- Supports requirement traceability for compliance

---

**Last Updated:** 2025-11-22
