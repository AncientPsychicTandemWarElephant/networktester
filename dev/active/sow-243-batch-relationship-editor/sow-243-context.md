# sow-243: Batch Relationship Editor - Context

**Last Updated:** 2025-11-22

---

## Relevant File Paths

- `/packages/frontend/src/components/BulkOperationsModal.tsx` (existing - enhance)
- `/packages/backend/src/services/bulkOperations.ts` (existing - add methods)

---

## API Contracts

### POST /api/v1/bulk/link-entities

**Request:**
```typescript
{
  sourceIds: string[];
  targetIds: string[];
  linkType: 'ComponentFailureLink' | 'RequirementComponentLink' | ...;
}
```

**Response:**
```typescript
{
  created: number;
  errors: string[];
}
```

---

**Last Updated:** 2025-11-22
