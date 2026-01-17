# sow-230: DCP ↔ Requirement Navigation - Context

**Last Updated:** 2025-11-22

---

## Relevant File Paths

- `/packages/frontend/src/pages/DCPsPage.tsx`
- `/packages/frontend/src/pages/RequirementsPage.tsx`
- `/packages/backend/prisma/schema.prisma` - DCPRequirementLink table

---

## Link Table: DCPRequirementLink

```prisma
model DCPRequirementLink {
  id             String       @id @default(uuid())
  dcpId          String
  requirementId  String
  impactType     String?      // "improves" | "affects" | "violates"
  createdAt      DateTime     @default(now())

  dcp            DesignChange @relation(fields: [dcpId], references: [id])
  requirement    Requirement  @relation(fields: [requirementId], references: [id])

  @@unique([dcpId, requirementId])
}
```

**Note:** impactType tracks whether DCP improves, affects, or violates requirement.

---

## API Contracts

### GET /api/v1/dcps/:id/requirements
Response: `{ requirements: Requirement[], impactSummary: object, total: number }`

### GET /api/v1/requirements/:id/dcps
Response: `{ dcps: DesignChange[], total: number }`

---

## Integration Points

**DCPsPage panels:**
1. Addressed Failure Modes (sow-229)
2. Affected Requirements (sow-230) ← NEW

**RequirementsPage panels:**
1. Implementing Components (sow-226)
2. Related Failure Modes (sow-227)
3. Related DCPs (sow-230) ← NEW

---

**Last Updated:** 2025-11-22
