# sow-232: Commissioning ↔ Mitigation Navigation - Context

**Last Updated:** 2025-11-22

---

## Relevant File Paths

- `/packages/frontend/src/pages/CommissioningBoard.tsx`
- `/packages/frontend/src/pages/MitigationsPage.tsx`
- `/packages/backend/prisma/schema.prisma` - CommissioningActivityMitigation table

---

## Link Table: CommissioningActivityMitigation

```prisma
model CommissioningActivityMitigation {
  id                     String                @id @default(uuid())
  commissioningId        String
  mitigationId           String
  verificationStatus     String?               // "pending" | "verified" | "failed"
  createdAt              DateTime              @default(now())

  commissioning          CommissioningActivity @relation(fields: [commissioningId], references: [id])
  mitigation             MitigationAction      @relation(fields: [mitigationId], references: [id])

  @@unique([commissioningId, mitigationId])
}
```

---

## API Contracts

### GET /api/v1/commissioning/:id/mitigations
Response: `{ mitigations: MitigationAction[], total: number }`

### GET /api/v1/mitigations/:id/commissioning-activities
Response: `{ activities: CommissioningActivity[], total: number }`

---

**Last Updated:** 2025-11-22
