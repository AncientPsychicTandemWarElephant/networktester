# Claude Code Hooks

## Overview

Hooks are automated scripts that run at specific points during Claude Code's execution. They enable powerful workflow automations like automatic error checking, code formatting, and quality validation.

This document covers two essential hooks:
1. **Build-Checking Hook** - Catches TypeScript errors immediately
2. **Prettier Auto-Format Hook** - Ensures consistent code formatting

## Hook Execution Flow

```
Claude starts responding
    ↓
Claude uses tools (Edit, Write, etc.)
    ↓
Claude finishes responding
    ↓
[STOP HOOK RUNS]
    ↓
1. Prettier formats edited files
    ↓
2. Build checker runs on affected packages
    ↓
3. Errors shown to Claude (if any)
    ↓
4. Claude fixes errors before next response
```

## Hook #1: Prettier Auto-Format Hook

### What It Does
Automatically formats any file Claude edits using Prettier, ensuring consistent code style without manual intervention.

### The Problem
Without this hook:
- Claude's code formatting can be inconsistent
- Missing trailing commas
- Inconsistent spacing and line breaks
- You have to manually run `npm run format`
- Git diffs show formatting-only changes

### The Solution
After Claude finishes any edit operation, automatically run Prettier on the edited files.

### Benefits
- ✅ Code is always perfectly formatted
- ✅ No manual formatting commands needed
- ✅ Consistent style across all files
- ✅ Cleaner git diffs
- ✅ No "formatting-only" commits

### How It Works
1. Hook tracks all Edit/Write operations during Claude's response
2. When Claude finishes, hook runs Prettier on edited files
3. Uses project's `.prettierrc` configuration
4. Happens automatically, no user intervention

### Example
```
Claude: [Edits src/components/Timeline.tsx]
Claude: [Finishes response]

Hook: [Detects Timeline.tsx was edited]
Hook: [Runs: npx prettier --write src/components/Timeline.tsx]
Hook: [File is now perfectly formatted]

Result: Code looks great, no manual work needed
```

### Configuration
Works with your existing Prettier config:

**PROJECTREPORTER** already has:
```json
// package.json
"format": "prettier --write \"packages/**/*.{ts,tsx,json,md}\""

// .prettierrc (example)
{
  "semi": true,
  "trailingComma": "es5",
  "singleQuote": true,
  "printWidth": 80,
  "tabWidth": 2
}
```

**CLAUDETECHMAP** would need Prettier config added first.

## Hook #2: Build-Checking Hook

### What It Does
Automatically runs TypeScript type checking and builds on edited packages, catching errors immediately after Claude makes changes.

### The Problem
Without this hook:
- Claude makes edits that introduce TypeScript errors
- You don't discover errors until hours later
- Claude may say "ignore those errors, they're unrelated"
- Errors accumulate and become harder to fix
- Manual build commands are tedious

### The Solution
After Claude finishes any edit operation, automatically run build/typecheck on the affected package and show errors immediately.

### Benefits
- ✅ Zero errors left behind
- ✅ Catch type errors within seconds
- ✅ Claude fixes them before moving on
- ✅ No manual build commands
- ✅ Prevents error accumulation

### How It Works

#### For Monorepos (PROJECTREPORTER)
1. Hook tracks which files were edited
2. Determines which workspace package was affected
3. Runs appropriate build command for that package
4. Shows TypeScript errors if any found

```
Claude: [Edits packages/frontend/src/components/Timeline.tsx]
Claude: [Finishes response]

Hook: [Detects edit in packages/frontend/]
Hook: [Runs: npm run build -w packages/frontend]
Hook: [Finds 2 TypeScript errors]
Hook: [Shows errors to Claude]

Claude: "I see 2 TypeScript errors, let me fix those..."
Claude: [Fixes the errors]
```

#### For Single Repos (CLAUDETECHMAP)
1. Hook runs project-wide typecheck
2. Shows errors if any found

```
Claude: [Edits backend/src/routes/nodes.ts]
Claude: [Finishes response]

Hook: [Runs: npm run type-check]
Hook: [Finds 1 error: Property 'workspaceId' does not exist]
Hook: [Shows error to Claude]

Claude: "I see a type error, fixing now..."
```

### Error Thresholds

The hook has smart error handling:

```typescript
if (errorCount === 0) {
  // No output, all good!
} else if (errorCount <= 5) {
  // Show errors directly to Claude
  console.log("TypeScript Errors Found:");
  console.log(errorOutput);
} else {
  // Too many errors, suggest agent
  console.log(`Found ${errorCount} TypeScript errors.`);
  console.log("Consider using the auto-error-resolver agent");
}
```

### Package Detection

For monorepos, the hook maps file paths to workspace packages:

```typescript
const packageMap = {
  'packages/frontend/': {
    name: 'frontend',
    command: 'npm run build -w packages/frontend'
  },
  'packages/backend/': {
    name: 'backend',
    command: 'npm run build -w packages/backend'
  },
  'packages/shared/': {
    name: 'shared',
    command: 'npm run build -w packages/shared'
  },
  // etc...
};
```

### Example Output

#### Success (No Errors)
```
[No output - everything is clean]
```

#### Few Errors (Shows Directly)
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📋 BUILD CHECK RESULTS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Package: frontend
Command: npm run build -w packages/frontend

❌ 2 TypeScript Errors Found:

src/components/Timeline.tsx:45:12 - error TS2339:
  Property 'timestamp' does not exist on type 'ProjectEvent'.

src/components/Timeline.tsx:67:8 - error TS2322:
  Type 'string | undefined' is not assignable to type 'string'.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

#### Many Errors (Suggests Agent)
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📋 BUILD CHECK RESULTS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Package: backend
Command: npm run build -w packages/backend

❌ 12 TypeScript Errors Found

Too many errors to display inline.

💡 Suggestion: Use the auto-error-resolver agent to
   systematically fix these errors.

To launch: /error-resolver backend

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

## Complete Hook Pipeline

When both hooks are active, here's the full flow:

```
Claude: "I'll add the Timeline component"
Claude: [Edits 3 files in packages/frontend/]
Claude: "Timeline component added with D3.js rendering"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🎨 AUTO-FORMAT HOOK
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Formatting 3 files...
✓ packages/frontend/src/components/Timeline.tsx
✓ packages/frontend/src/components/TimelineControls.tsx
✓ packages/frontend/src/hooks/useTimeline.ts
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔨 BUILD CHECK HOOK
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Checking package: frontend
Running: npm run build -w packages/frontend

✓ Build successful, no errors
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Claude: [Sees "Build successful"]
Claude: [Continues to next task]
```

## Implementation

### File Structure
```
~/.claude/hooks/
├── stop.ts                    # Combined hook (both features)
├── format-only-stop.ts        # Just Prettier (if you want only this)
└── build-check-only-stop.ts   # Just build checking (if you want only this)
```

### Installation

The hooks are implemented as TypeScript files in `~/.claude/hooks/`.

Claude Code automatically runs any hook files found:
- `stop.ts` - Runs after Claude finishes responding
- `user-prompt-submit.ts` - Runs before Claude sees your message (future use)
- `post-tool-use.ts` - Runs after each tool use (future use)

### Hook Code Structure

```typescript
import { StopHook } from '@anthropic-ai/claude-code';
import { execSync } from 'child_process';

export const hook: StopHook = async (params) => {
  // 1. Track edited files
  const editedFiles = [];

  for (const block of params.blocks) {
    if (block.type === 'tool_use' &&
        ['Edit', 'Write', 'MultiEdit'].includes(block.name)) {
      editedFiles.push(block.input.file_path);
    }
  }

  // 2. Run Prettier on edited files
  for (const file of editedFiles) {
    execSync(`npx prettier --write "${file}"`);
  }

  // 3. Determine affected packages
  const packages = detectAffectedPackages(editedFiles);

  // 4. Run builds and show errors
  for (const pkg of packages) {
    const result = execSync(pkg.buildCommand);
    if (hasErrors(result)) {
      console.log(formatErrors(result));
    }
  }
};
```

## Project-Specific Configuration

### PROJECTREPORTER (Monorepo)

```typescript
const packages = [
  {
    path: 'packages/frontend/',
    name: 'frontend',
    buildCommand: 'npm run build -w packages/frontend',
    typecheckCommand: 'npm run typecheck -w packages/frontend'
  },
  {
    path: 'packages/backend/',
    name: 'backend',
    buildCommand: 'npm run build -w packages/backend',
    typecheckCommand: 'npm run typecheck -w packages/backend'
  },
  {
    path: 'packages/shared/',
    name: 'shared',
    buildCommand: 'npm run build -w packages/shared',
    typecheckCommand: 'npm run typecheck -w packages/shared'
  },
  {
    path: 'packages/e2e/',
    name: 'e2e',
    buildCommand: 'npm run build -w packages/e2e',
    typecheckCommand: 'npm run typecheck -w packages/e2e'
  }
];
```

### CLAUDETECHMAP (Split Repos)

```typescript
const repos = [
  {
    path: 'frontend/',
    name: 'frontend',
    typecheckCommand: 'cd frontend && npm run type-check'
  },
  {
    path: 'backend/',
    name: 'backend',
    typecheckCommand: 'cd backend && npm run type-check'
  }
];
```

## Best Practices

### 1. Let Hooks Work Silently
When everything is working, hooks produce no output. This is by design. Only speak up when there's an issue.

### 2. Don't Block on Formatting
Prettier should never fail. If a file can't be formatted, log a warning but don't stop the flow.

### 3. Quick Type Checks
Use `tsc --noEmit` for fast checking without full builds when possible.

### 4. Smart Error Display
- 0 errors: Silent
- 1-5 errors: Show them
- 6+ errors: Suggest the error-resolver agent

### 5. Project Detection
Automatically detect whether you're in a monorepo or single repo structure and adjust accordingly.

## Troubleshooting

### Hook Not Running
```bash
# Check if hook file exists
ls -la ~/.claude/hooks/

# Check if hook is valid TypeScript
tsc --noEmit ~/.claude/hooks/stop.ts

# Enable debug logging in hook
console.log('Hook starting...');
```

### Prettier Not Found
```bash
# Install Prettier locally
npm install -D prettier

# Or use global install
npm install -g prettier
```

### Build Commands Failing
```bash
# Test build command manually
cd /home/nicktrevean/PROJECTS/PROJECTREPORTER
npm run build -w packages/frontend

# Check if command exists in package.json
cat package.json | grep -A 5 "scripts"
```

### Wrong Package Detected
```typescript
// Add debug logging to package detection
console.log('Edited files:', editedFiles);
console.log('Detected packages:', packages);
```

## Performance Considerations

### Formatting is Fast
Prettier typically takes <100ms per file. Not noticeable to the user.

### Type Checking Can Be Slow
Full builds can take 5-30 seconds depending on project size.

**Optimization strategies:**
- Use `tsc --noEmit` instead of full builds when possible
- Only check affected packages in monorepos
- Cache build results (future enhancement)
- Skip checks for trivial edits (single-line changes)

## Future Enhancements

### Potential Additions
1. **Test Runner Hook** - Auto-run tests for affected files
2. **Lint Checking** - ESLint validation
3. **Git Pre-commit** - Stage formatted files automatically
4. **Performance Monitoring** - Track hook execution time
5. **Selective Checking** - Skip checks for documentation files
6. **Parallel Execution** - Check multiple packages simultaneously

### User-Prompt-Submit Hook (Future)
Could be used for:
- Skills auto-activation (as described in Reddit post)
- Project context injection
- Workspace detection

## Integration with Other Tools

### Works Great With
- **Dev Docs System** - Hooks keep docs clean while dev docs track progress
- **Skills System** - Hooks enforce quality while skills guide patterns
- **Planning Agents** - Hooks catch implementation errors

### Doesn't Replace
- Manual code review
- Integration testing
- Security audits
- Performance profiling

## Credits

Inspired by the hook system described in a Reddit post about managing a 300k LOC project solo with Claude Code. The core insight: **automated quality checks prevent error accumulation and maintain code quality without manual intervention.**

## See Also

- `/TOOLS/dev-docs/README.md` - Dev docs system documentation
- `/TOOLS/docs/WORKFLOW_GUIDE.md` - Complete workflow overview
- `~/.claude/hooks/stop.ts` - Hook implementation
