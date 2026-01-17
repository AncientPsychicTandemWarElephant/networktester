# sow-231: FailureMode → Mitigation Navigation - Context

**Last Updated:** 2025-11-22

---

## Relevant File Paths

- `/packages/frontend/src/pages/CauseEffectPage.tsx`
- `/packages/frontend/src/pages/MitigationsPage.tsx` (reference)
- `/packages/backend/prisma/schema.prisma` - MitigationAction model

---

## MitigationAction Model

```prisma
model MitigationAction {
  id             String      @id @default(uuid())
  causeEffectId  String
  description    String
  status         String      // "planned" | "in_progress" | "complete"
  effectiveness  Int?        // 1-5 rating
  rpnBefore      Int?
  rpnAfter       Int?
  owner          String?
  dueDate        DateTime?
  createdAt      DateTime    @default(now())
  updatedAt      DateTime    @updatedAt

  causeEffect    CauseEffect @relation(fields: [causeEffectId], references: [id])
}
```

**Note:** Direct foreign key relationship (not link table).

---

## API Contracts

### GET /api/v1/cause-effects/:id/mitigations

**Response:**
```typescript
{
  mitigations: MitigationAction[];
  rpnReduction: number; // Total RPN reduction
  total: number;
}
```

---

## Custom Mitigation Panel Component

RelatedEntitiesPanel is too generic. Create custom MitigationPanel:

```tsx
<MitigationPanel
  failureModeId={selectedFailureMode.id}
  onNavigate={(mitigation) => navigate(`/mitigations?id=${mitigation.id}`)}
/>
```

**Features:**
- Group by status
- Show progress indicators
- Show RPN delta with arrows (↓ 120 → 40)
- Effectiveness stars (★★★★☆)
- Status badges (🟡 Planned, 🔵 In Progress, ✅ Complete)

---

## Integration Points

CauseEffectPage accordion:
1. Related Components
2. Affected Requirements
3. Related DCPs
4. Mitigations ← NEW (custom component)

---

**Last Updated:** 2025-11-22
