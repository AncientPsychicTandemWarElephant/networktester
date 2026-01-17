# sow-229: DCP ↔ FailureMode Navigation - Context

**Last Updated:** 2025-11-22

---

## Relevant File Paths

- `/packages/frontend/src/pages/DCPsPage.tsx`
- `/packages/frontend/src/pages/CauseEffectPage.tsx`
- `/packages/backend/prisma/schema.prisma` - DCPFailureLink table

---

## Link Table: DCPFailureLink

```prisma
model DCPFailureLink {
  id             String      @id @default(uuid())
  dcpId          String
  causeEffectId  String
  rpnBefore      Int?
  rpnAfter       Int?
  createdAt      DateTime    @default(now())

  dcp            DesignChange @relation(fields: [dcpId], references: [id])
  causeEffect    CauseEffect  @relation(fields: [causeEffectId], references: [id])

  @@unique([dcpId, causeEffectId])
}
```

**Note:** Link table includes RPN tracking (before/after DCP implementation).

---

## API Contracts

### GET /api/v1/dcps/:id/failure-modes
Response: `{ failureModes: CauseEffect[], rpnReduction: number, total: number }`

### GET /api/v1/cause-effects/:id/dcps
Response: `{ dcps: DesignChange[], total: number }`

---

## Integration Points

CauseEffectPage panels:
1. Related Components
2. Affected Requirements
3. Related DCPs ← NEW
4. Mitigations (coming in sow-231)

---

**Last Updated:** 2025-11-22
