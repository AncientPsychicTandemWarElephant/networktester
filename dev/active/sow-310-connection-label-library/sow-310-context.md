# SoW-310: Connection Label Library - Context

## Architecture Decisions

### Database Schema

```prisma
model ConnectionLabel {
  id              String   @id @default(uuid())
  projectId       String?  // null = system default (global)
  connectionType  String   // 'mechanical' | 'electrical' | 'software'
  value           String   // Display value, e.g., "Power Supply"
  description     String?  // Optional tooltip/help text
  color           String?  // Optional hex color override
  sortOrder       Int      @default(0)
  isSystem        Boolean  @default(false) // true = read-only default
  createdAt       DateTime @default(now())
  updatedAt       DateTime @updatedAt

  project         Project? @relation(fields: [projectId], references: [id], onDelete: Cascade)

  @@unique([projectId, connectionType, value])
  @@index([projectId])
  @@index([connectionType])
}
```

### Why Project-Scoped?

- Different projects may need different terminology
- Prevents namespace pollution across unrelated projects
- System defaults provide consistency baseline
- Easy to copy labels between projects later

### Label Priority/Display Order

1. System defaults (isSystem=true, projectId=null) - shown first
2. Project-level labels (projectId set) - shown after
3. "Add New Label" option - always at bottom

### Deletion Behavior

- System labels: Cannot be deleted (isSystem=true enforced in API)
- Project labels: Can be deleted
- Labels in use: Allow deletion, existing connections keep the label string value
  (label field on ComponentConnection stores the string, not a foreign key)

## Relevant Files

### Current Label Config
- `packages/frontend/src/config/connectionLabels.ts` - Hardcoded labels

### Connection Modal
- `packages/frontend/src/components/block-diagram/CreateConnectionModal.tsx`
- `packages/frontend/src/components/block-diagram/ConnectionLabelManager.tsx`

### Database
- `packages/backend/prisma/schema.prisma`
- `packages/backend/src/services/componentConnection.service.ts`

### Shared Types
- `packages/shared/src/index.ts`

## API Contract

### GET /api/v1/connection-labels

Query params:
- `connectionType` (optional): Filter by type
- `projectId` (optional): Filter by project (also returns system defaults)

Response:
```json
{
  "labels": [
    {
      "id": "uuid",
      "projectId": null,
      "connectionType": "mechanical",
      "value": "Bolt Connection",
      "description": "Fastener connection",
      "color": null,
      "sortOrder": 0,
      "isSystem": true,
      "createdAt": "2025-01-01T00:00:00Z"
    }
  ]
}
```

### POST /api/v1/connection-labels

Body:
```json
{
  "projectId": "project-uuid",
  "connectionType": "mechanical",
  "value": "Custom Cable",
  "description": "My custom label",
  "color": "#ff0000"
}
```

### PUT /api/v1/connection-labels/:id

Body: Same as POST (partial update)

### DELETE /api/v1/connection-labels/:id

No body. Returns 204 on success.
Returns 403 if trying to delete system label.

## Integration Points

- `CreateConnectionModal.tsx` uses dropdown → needs to fetch labels
- `ConnectionInfoPanel.tsx` shows label → no change needed (uses string)
- `ComponentConnection` model stores `label` as string → no change needed

## Last Updated

2025-11-27
