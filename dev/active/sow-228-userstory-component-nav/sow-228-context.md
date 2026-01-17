# sow-228: UserStory ↔ Component Navigation - Context

**Last Updated:** 2025-11-22

---

## Relevant File Paths

- `/packages/frontend/src/pages/UserStoriesPage.tsx`
- `/packages/frontend/src/pages/ComponentsPage.tsx`
- `/packages/backend/prisma/schema.prisma` - ComponentStoryLink table

---

## Link Table: ComponentStoryLink

```prisma
model ComponentStoryLink {
  id           String     @id @default(uuid())
  componentId  String
  userStoryId  String
  createdAt    DateTime   @default(now())

  component    Component  @relation(fields: [componentId], references: [id])
  userStory    UserStory  @relation(fields: [userStoryId], references: [id])

  @@unique([componentId, userStoryId])
}
```

---

## API Contracts

### GET /api/v1/user-stories/:id/components
Response: `{ components: Component[], total: number }`

### GET /api/v1/components/:id/user-stories
Response: `{ userStories: UserStory[], total: number }`

---

## Integration Points

ComponentsPage now has 3 panels:
1. Failure Modes
2. Requirements
3. User Stories ← NEW

---

**Last Updated:** 2025-11-22
