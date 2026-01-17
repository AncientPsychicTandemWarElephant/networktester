# sow-235: Scenario ↔ Component Navigation - Context

**Last Updated:** 2025-11-22

---

## Link Table: ScenarioComponent

```prisma
model ScenarioComponent {
  id            String     @id @default(uuid())
  scenarioId    String
  componentId   String
  createdAt     DateTime   @default(now())

  scenario      Scenario   @relation(fields: [scenarioId], references: [id])
  component     Component  @relation(fields: [componentId], references: [id])

  @@unique([scenarioId, componentId])
}
```

---

## API Contracts

### GET /api/v1/scenarios/:id/components
### GET /api/v1/components/:id/scenarios

---

**Last Updated:** 2025-11-22
