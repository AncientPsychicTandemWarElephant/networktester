# sow-242: Entity Timeline View - Context

**Last Updated:** 2025-11-22

---

## Database: AuditLog Table

```prisma
model AuditLog {
  id          String   @id @default(uuid())
  entityType  String
  entityId    String
  action      String   // "created" | "updated" | "deleted" | "linked" | "unlinked"
  userId      String
  changes     Json?
  createdAt   DateTime @default(now())
}
```

---

## API Contracts

### GET /api/v1/timeline
**Query:** startDate, endDate, entityTypes[]
**Response:** `{ events: AuditLog[], total: number }`

---

## D3.js Timeline

- Vertical timeline (chronological)
- Events as circles on timeline
- Color by action type
- Tooltip shows details

---

**Last Updated:** 2025-11-22
