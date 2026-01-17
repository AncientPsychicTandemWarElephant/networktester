# Dev Docs System

## Overview

The Dev Docs System is a structured approach to prevent context loss during long features. It creates three markdown files at the start of each feature that serve as a "single source of truth" that survives conversation compactions.

## The Problem It Solves

When working on complex features:
- Claude can "lose the plot" after context compaction
- You have to re-explain what you were working on
- Progress tracking is manual and error-prone
- Important decisions get forgotten

## The Solution: Three-File System

### 1. `[feature]-plan.md`
The approved implementation plan containing:
- **Executive Summary**: High-level overview of the feature
- **Implementation Phases**: Broken down into logical steps
- **Detailed Tasks**: What needs to be done
- **Technical Considerations**: Risks, constraints, dependencies
- **Success Criteria**: How to know when it's complete
- **Estimated Timeline**: Realistic time estimates

### 2. `[feature]-context.md`
Critical information needed to work on the feature:
- **Relevant File Paths**: Key files that will be modified
- **Architecture Decisions**: Why certain approaches were chosen
- **Database Schema Changes**: New tables, columns, relationships
- **API Contracts**: Endpoint specifications
- **Integration Points**: How this connects to existing systems
- **Dependencies**: External libraries, services, other features
- **"Last Updated" Timestamp**: Track when context was last refreshed

### 3. `[feature]-tasks.md`
A living checklist that gets updated during implementation:
- **Task Checklist**: Items from the plan, marked complete as you go
- **Next Steps**: What to work on next
- **Blockers**: Any issues preventing progress
- **Notes**: Important discoveries during implementation
- **"Last Updated" Timestamp**: Track progress

## File Structure

```
~/dev/
└── active/
    ├── multi-user-support/
    │   ├── multi-user-support-plan.md
    │   ├── multi-user-support-context.md
    │   └── multi-user-support-tasks.md
    ├── timeline-visualization/
    │   ├── timeline-visualization-plan.md
    │   ├── timeline-visualization-context.md
    │   └── timeline-visualization-tasks.md
    └── api-optimization/
        ├── api-optimization-plan.md
        ├── api-optimization-context.md
        └── api-optimization-tasks.md
```

## Workflow

### Step 1: Planning
```
You: "I want to add real-time collaboration to PROJECTREPORTER"
Claude: [Enters planning mode]
Claude: [Researches codebase, creates comprehensive plan]
You: [Reviews and approves plan]
```

### Step 2: Create Dev Docs
```
You: /create-dev-docs realtime-collaboration
Claude: [Creates three files in ~/dev/active/realtime-collaboration/]
Claude: "Dev docs created at ~/dev/active/realtime-collaboration/"
```

### Step 3: Implementation
```
You: "Start implementing"
Claude: [Reads the dev docs]
Claude: [Works through tasks, updates tasks.md]
Claude: [Updates context.md with new decisions]
```

### Step 4: Surviving Compaction
```
[Context gets full, conversation compacts]
You: "Continue with realtime collaboration"
Claude: [Reads ~/dev/active/realtime-collaboration/ files]
Claude: "I can see we've completed the WebSocket server setup
        and client connection logic. Next up is implementing
        the collaborative editing conflict resolution. Shall
        I continue with that?"
```

### Step 5: Completion
```
[All tasks complete]
You: "Archive this feature"
Claude: [Moves ~/dev/active/realtime-collaboration/ to ~/dev/completed/]
```

## Example: Real Dev Docs

### Example: `timeline-visualization-context.md`
```markdown
# Timeline Visualization - Context

## Relevant Files
- `/packages/frontend/src/components/Timeline.tsx` - Main component
- `/packages/backend/src/routes/projects.ts` - Project data API
- `/packages/shared/src/types/project.ts` - Shared type definitions
- `/packages/backend/prisma/schema.prisma` - Database schema

## Key Decisions
- **Visualization Library**: Using D3.js (same as CLAUDETECHMAP)
  - Rationale: Already familiar, powerful, performant
- **Data Calculation**: Server-side calculation for performance
  - Rationale: Complex date math, caching opportunities
- **Real-time Updates**: WebSocket for live collaboration
  - Rationale: Multiple users may be viewing same project

## Database Schema
```sql
model ProjectEvent {
  id          String   @id @default(uuid())
  projectId   String
  timestamp   DateTime
  eventType   String   // 'milestone', 'task', 'note', 'status_change'
  description String
  metadata    Json?    // Flexible additional data
  createdBy   String
  project     Project  @relation(fields: [projectId], references: [id])

  @@index([projectId, timestamp])
}
```

## Integration Points
- Integrates with ProjectsService for data access
- Uses existing WebSocket infrastructure from live updates
- Shares D3.js utilities with CLAUDETECHMAP tech tree
- Timeline events trigger notifications via NotificationService

## Dependencies
- d3 ^7.8.5 (timeline rendering)
- date-fns ^2.30.0 (date manipulation)
- @tanstack/react-query (data fetching)

## Technical Constraints
- Must handle 1000+ events efficiently
- Timeline must be responsive (mobile-friendly)
- Support zooming and panning for large timelines
- Lazy load events outside viewport

Last Updated: 2025-10-29 14:30
```

### Example: `timeline-visualization-tasks.md`
```markdown
# Timeline Visualization - Tasks

## Phase 1: Backend API
- [x] Add ProjectEvent model to Prisma schema
- [x] Create migration
- [x] Add GET /api/projects/:id/timeline endpoint
- [x] Add POST /api/projects/:id/events endpoint
- [x] Implement timeline data aggregation service
- [x] Add pagination support for large timelines
- [ ] Write unit tests for timeline service
- [ ] Add WebSocket event broadcasting

## Phase 2: Frontend Component
- [ ] Create TimelineVisualization component
- [ ] Integrate D3.js timeline rendering
- [ ] Add zoom and pan controls
- [ ] Add event creation form
- [ ] Connect to backend API via React Query
- [ ] Add real-time updates via WebSocket
- [ ] Implement viewport-based lazy loading

## Phase 3: Testing & Polish
- [ ] Write E2E tests for timeline interaction
- [ ] Performance testing with 1000+ events
- [ ] Add loading states and skeletons
- [ ] Error handling and retry logic
- [ ] Mobile responsive design
- [ ] Accessibility (keyboard navigation, screen readers)
- [ ] Documentation and storybook examples

## Next Steps
- Start Phase 2: Create the TimelineVisualization component
- Reference CLAUDETECHMAP tech-tree.html for D3.js patterns

## Blockers
- None currently

## Notes
- Consider using D3's zoom behavior from CLAUDETECHMAP
- May need to extract shared D3 utilities into @projectreporter/d3-utils package

Last Updated: 2025-10-29 14:30
```

## Benefits

### 1. Context Survival
Your progress and context survives compactions. Claude can pick up exactly where it left off.

### 2. Progress Tracking
At a glance, see what's done and what's left. No more "wait, did we implement that?"

### 3. Context Switching
Work on multiple features. Each has its own isolated docs.

### 4. Historical Record
These docs become project history. Future you (or team members) can understand:
- Why decisions were made
- What was considered and rejected
- How the feature evolved

### 5. Debugging Aid
When something breaks, the context docs help understand what was supposed to happen.

### 6. Onboarding
New team members can read completed dev docs to understand features.

## Best Practices

### Update Regularly
- Mark tasks complete **immediately** after finishing them
- Update context.md when you make important decisions
- Add notes to tasks.md about discoveries or gotchas

### Be Specific in Context
Don't write: "Uses the database"
Write: "Uses ProjectEvent table with compound index on (projectId, timestamp) for efficient querying"

### Keep Tasks Granular
Bad task: "Build frontend"
Good tasks:
- [ ] Create TimelineVisualization component
- [ ] Add D3.js timeline rendering
- [ ] Implement zoom controls
- [ ] Connect to backend API

### Use the "Next Steps" Section
Always keep 1-3 concrete next steps in tasks.md. This makes resuming work trivial.

### Archive When Complete
Move completed features to ~/dev/completed/ or ~/dev/archive/ to keep the active directory clean.

## Integration with Claude Code

The `/create-dev-docs` slash command automates creation of these files:

```bash
# Usage
/create-dev-docs feature-name

# Example
/create-dev-docs timeline-visualization
```

Claude will:
1. Create the directory structure
2. Populate plan.md from the approved plan (or recent conversation)
3. Extract context.md from codebase research
4. Generate tasks.md checklist from the plan
5. Confirm creation and show file locations

## Tips for Success

### Start Every Feature with Planning
Before creating dev docs, spend time planning:
1. Enter planning mode (or use strategic-plan-architect agent)
2. Research the codebase
3. Create a comprehensive plan
4. Review and refine the plan
5. THEN create dev docs from the approved plan

### Don't Skip the Context File
It's tempting to focus on plan and tasks, but the context file is crucial:
- Helps Claude understand the "why" not just the "what"
- Prevents repeating architectural discussions
- Documents integration points that are easy to forget

### Update Before Compacting
When you're running low on context:
1. Run `/update-dev-docs` (or manually update files)
2. Mark all completed tasks
3. Add any new tasks discovered
4. Update context with new decisions
5. Add clear "next steps"
6. Then compact the conversation

### Use for Large Tasks Only
Don't create dev docs for:
- Simple bug fixes
- Trivial updates
- Single-file changes

DO create dev docs for:
- New features (3+ files affected)
- Architecture changes
- Complex refactoring
- Multi-session work

## Related Tools

- **Build-Checking Hook**: Catches errors during implementation
- **Prettier Hook**: Keeps code formatted as you work
- **Skills**: Maintain consistency with architectural patterns
- **Strategic Planning Agent**: Creates thorough plans for complex features

## Troubleshooting

### "Claude isn't reading the dev docs"
Make sure to explicitly mention them:
- "Continue with [feature-name]" → Claude should auto-read
- If not: "Read the dev docs in ~/dev/active/[feature-name] and continue"

### "The docs are getting stale"
Set a reminder to update them every 30-60 minutes during active work. The `/update-dev-docs` command makes this easy.

### "Too much overhead"
Start simple:
- Minimal plan.md (just phases and tasks)
- Focus on context.md (the most valuable)
- Keep tasks.md updated (easiest to maintain)

As you see value, expand the detail level.

## Credits

This system is inspired by the workflow shared by a Reddit user who used it to successfully manage a 300k LOC solo rewrite over 6 months. The core insight: **Claude needs external memory to maintain context across long features.**

## See Also

- `/TOOLS/hooks/README.md` - Build checking and formatting hooks
- `/TOOLS/docs/WORKFLOW_GUIDE.md` - Complete workflow overview
- `.claude/commands/create-dev-docs.md` - Slash command implementation
