# sow-236: Scenario ↔ FailureMode Navigation - Context

**Last Updated:** 2025-11-22

---

## Link Table: ScenarioFailure

```prisma
model ScenarioFailure {
  id             String      @id @default(uuid())
  scenarioId     String
  causeEffectId  String
  testStatus     String?     // "passed" | "failed" | "not_tested"
  createdAt      DateTime    @default(now())

  scenario       Scenario    @relation(fields: [scenarioId], references: [id])
  causeEffect    CauseEffect @relation(fields: [causeEffectId], references: [id])

  @@unique([scenarioId, causeEffectId])
}
```

---

## API Contracts

### GET /api/v1/scenarios/:id/failure-modes
### GET /api/v1/cause-effects/:id/scenarios

---

**Last Updated:** 2025-11-22
