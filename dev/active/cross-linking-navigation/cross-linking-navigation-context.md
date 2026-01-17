# Cross-Linking Navigation - Context

## Project Information
**Project:** FMEASTUDIO
**Architecture:** Monorepo with pnpm workspaces
**Stack:** React 18 + TypeScript + Node.js + Express + PostgreSQL + Prisma

## Relevant Files

### Backend
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/routes/search.routes.ts` - NEW: Global search
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/services/search.service.ts` - NEW: Search logic

### Frontend
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/GlobalSearch.tsx` - NEW: Search bar
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/Breadcrumbs.tsx` - NEW: Breadcrumb component
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/components/RelatedItemsPanel.tsx` - NEW: Related items
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/utils/navigationHelpers.ts` - ENHANCE: Add more helpers
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/hooks/useRecentlyViewed.ts` - NEW: Recent items tracking
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/App.tsx` - ENHANCE: Add global search, breadcrumbs

### Shared Types
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/shared/src/types/search.ts` - NEW: Search result types

### Test Files
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/backend/src/__tests__/search.test.ts` - NEW
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/packages/frontend/src/__tests__/GlobalSearch.test.tsx` - NEW

## Shared Technical Decisions

**IMPORTANT:** This feature uses calculations and patterns defined in:
- `/home/nicktrevean/dev/active/SHARED_TECHNICAL_DECISIONS.md`
- Search ranking algorithm (PostgreSQL full-text search)
- URL parameter conventions
- Error response standards

## Key Decisions

### Decision 1: Global Search Across All Entities
**Choice:** Single search box finds components, failures, states, stories
**Rationale:** Users don't know which tab entity is in, unified search improves UX
**Alternatives:** Per-tab search only → Rejected: Forces users to guess location

### Decision 2: URL Params for Filter State
**Choice:** Use search params (e.g., `?componentId=123&stateId=456`)
**Rationale:** Shareable URLs, browser back button works, standard React Router pattern
**Alternatives:** React Context/Redux → Rejected: Not shareable, lost on refresh

### Decision 3: Related Items Panels
**Choice:** Show related items on all detail views (top 3-5 with "View all" link)
**Rationale:** Users discover relationships without navigating away
**Alternatives:** No previews → Rejected: Forces unnecessary navigation

## Architecture Overview

### Global Search Flow
1. User types in search box (header)
2. Debounced API call: GET `/api/search?q=grinding`
3. Backend searches Components, Failures, States, Stories (full-text)
4. Returns mixed results grouped by entity type
5. UI shows results in dropdown
6. User clicks result → Navigate to detail view

### Filter Propagation Flow
1. User views Component "Grinding Head"
2. User clicks "View Failures (8) →"
3. Navigate to `/cause-effect?componentId=123`
4. C&E page reads `componentId` from URL
5. Auto-filter failures to show only those affecting component 123
6. Breadcrumb shows: Component Hierarchy > Grinding Head > Cause & Effect

### Related Items Panel
Component detail shows:
- Related Failures (top 3 by RPN)
- Related Stories (top 3 by usage)
- Risk Summary (by state)
- Quick Actions (View in C&E, View Risk Profile, etc.)

## API Contracts

### GET /api/search
**Query Params:**
- `q` (string, required) - Search query
- `type` (string, optional) - Filter by entity type (component, failure, state, story)
- `limit` (number, optional) - Max results per type (default: 5)

**Prisma Query Example:**
```typescript
import { calculateSearchScore } from '@/utils/searchUtils'; // See SHARED_TECHNICAL_DECISIONS.md

async function globalSearch(query: string, type?: string, limit: number = 5) {
  const lowerQuery = query.toLowerCase();

  // Search components
  const components = !type || type === 'component' ? await prisma.component.findMany({
    where: {
      deletedAt: null,
      OR: [
        { name: { contains: query, mode: 'insensitive' } },
        { description: { contains: query, mode: 'insensitive' } }
      ]
    },
    select: { id: true, name: true, path: true, createdAt: true },
    take: limit
  }) : [];

  // Search failures
  const failures = !type || type === 'failure' ? await prisma.failure.findMany({
    where: {
      deletedAt: null,
      OR: [
        { name: { contains: query, mode: 'insensitive' } },
        { description: { contains: query, mode: 'insensitive' } },
        { cause: { contains: query, mode: 'insensitive' } },
        { effect: { contains: query, mode: 'insensitive' } }
      ]
    },
    select: { id: true, name: true, category: true, createdAt: true },
    take: limit
  }) : [];

  // Search states
  const states = !type || type === 'state' ? await prisma.systemState.findMany({
    where: {
      deletedAt: null,
      OR: [
        { name: { contains: query, mode: 'insensitive' } },
        { description: { contains: query, mode: 'insensitive' } }
      ]
    },
    select: { id: true, name: true, colorCode: true, createdAt: true },
    take: limit
  }) : [];

  // Search user stories
  const stories = !type || type === 'story' ? await prisma.userStory.findMany({
    where: {
      deletedAt: null,
      OR: [
        { title: { contains: query, mode: 'insensitive' } },
        { description: { contains: query, mode: 'insensitive' } }
      ]
    },
    select: { id: true, title: true, createdAt: true },
    take: limit
  }) : [];

  // Count steps for stories
  const storiesWithSteps = await Promise.all(stories.map(async (story) => ({
    ...story,
    stepsCount: await prisma.operationalStep.count({
      where: { userStoryId: story.id, deletedAt: null }
    })
  })));

  // Score and sort results
  const componentResults = components.map(c => ({
    ...c,
    type: 'component',
    score: calculateSearchScore(query, { name: c.name, description: '' })
  })).sort((a, b) => b.score - a.score);

  const failureResults = failures.map(f => ({
    ...f,
    type: 'failure',
    score: calculateSearchScore(query, { name: f.name, description: '' })
  })).sort((a, b) => b.score - a.score);

  const stateResults = states.map(s => ({
    ...s,
    type: 'state',
    color: s.colorCode,
    score: calculateSearchScore(query, { name: s.name, description: '' })
  })).sort((a, b) => b.score - a.score);

  const storyResults = storiesWithSteps.map(s => ({
    id: s.id,
    title: s.title,
    type: 'story',
    stepsCount: s.stepsCount,
    score: calculateSearchScore(query, { name: s.title, description: '' })
  })).sort((a, b) => b.score - a.score);

  const totalResults = componentResults.length + failureResults.length +
                      stateResults.length + storyResults.length;

  return {
    query,
    results: {
      components: componentResults.map(({ score, createdAt, ...rest }) => rest),
      failures: failureResults.map(({ score, createdAt, ...rest }) => rest),
      states: stateResults.map(({ score, createdAt, ...rest }) => rest),
      stories: storyResults.map(({ score, ...rest }) => rest)
    },
    totalResults
  };
}
```

**Response:**
```json
{
  "query": "grinding",
  "results": {
    "components": [
      { "id": "uuid", "name": "Grinding Head", "type": "component", "path": "Robot > Grinding Module" }
    ],
    "failures": [
      { "id": "uuid", "name": "Grinding Tool Wear", "type": "failure", "category": "Mechanical" }
    ],
    "states": [
      { "id": "uuid", "name": "GRINDING", "type": "state", "color": "🔴" }
    ],
    "stories": [
      { "id": "uuid", "title": "Weld Grinding Operation", "type": "story", "stepsCount": 8 }
    ]
  },
  "totalResults": 12
}
```

## Integration Points
- **All previous features:** Search and navigate across all entities

## Dependencies
- **React Router:** useNavigate, useSearchParams, useLocation
- **Optional:** Fuse.js for fuzzy search (client-side)

## Technical Constraints
- Search completes in < 500ms
- URL params limited to 2000 chars (browser limit)
- Breadcrumbs max depth: 5 levels

## Known Issues / Gotchas
- Search results ordering (relevance scoring needed)
- URL params may get long with many filters
- Breadcrumbs complex with non-linear navigation

## References
- `/home/nicktrevean/PROJECTS/FMEASTUDIO/CROSS_LINKING_AND_NAVIGATION_ANALYSIS.md` - Complete design

---
**Last Updated:** 2025-11-06 18:00
**Status:** Ready for Implementation
