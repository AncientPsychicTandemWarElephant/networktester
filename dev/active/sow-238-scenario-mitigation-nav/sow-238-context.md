# sow-238: Scenario ↔ Mitigation Navigation - Context

**Last Updated:** 2025-11-22

---

## Link Table: ScenarioMitigation

```prisma
model ScenarioMitigation {
  id              String           @id @default(uuid())
  scenarioId      String
  mitigationId    String
  testStatus      String?          // "validated" | "failed" | "not_tested"
  effectiveness   Int?             // 1-5 rating from scenario test
  createdAt       DateTime         @default(now())

  scenario        Scenario         @relation(fields: [scenarioId], references: [id])
  mitigation      MitigationAction @relation(fields: [mitigationId], references: [id])

  @@unique([scenarioId, mitigationId])
}
```

**Note:** Tracks test-validated mitigation effectiveness.

---

## API Contracts

### GET /api/v1/scenarios/:id/mitigations
### GET /api/v1/mitigations/:id/scenarios

---

**Last Updated:** 2025-11-22
