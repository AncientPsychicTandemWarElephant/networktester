# sow-237: Scenario ↔ Baseline Navigation - Context

**Last Updated:** 2025-11-22

---

## Architecture Decision: Baseline Linking

**Option A:** Use existing Version table
**Option B:** Create ScenarioBaseline link table

**Recommendation:** Option B (explicit link table)

---

## Link Table: ScenarioBaseline

```prisma
model ScenarioBaseline {
  id             String    @id @default(uuid())
  scenarioId     String
  baselineId     String
  compatible     Boolean   @default(true)
  createdAt      DateTime  @default(now())

  scenario       Scenario  @relation(fields: [scenarioId], references: [id])
  baseline       Version   @relation(fields: [baselineId], references: [id])

  @@unique([scenarioId, baselineId])
}
```

---

## API Contracts

### GET /api/v1/scenarios/:id/baselines
### GET /api/v1/baselines/:id/scenarios

---

**Last Updated:** 2025-11-22
