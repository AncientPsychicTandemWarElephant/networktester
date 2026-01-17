# sow-233: Commissioning ↔ Requirement Navigation - Context

**Last Updated:** 2025-11-22

---

## Link Table: CommissioningActivityRequirement

```prisma
model CommissioningActivityRequirement {
  id                     String                @id @default(uuid())
  commissioningId        String
  requirementId          String
  verificationStatus     String?
  createdAt              DateTime              @default(now())

  commissioning          CommissioningActivity @relation(fields: [commissioningId], references: [id])
  requirement            Requirement           @relation(fields: [requirementId], references: [id])

  @@unique([commissioningId, requirementId])
}
```

---

## API Contracts

### GET /api/v1/commissioning/:id/requirements
### GET /api/v1/requirements/:id/commissioning-activities

---

**Last Updated:** 2025-11-22
