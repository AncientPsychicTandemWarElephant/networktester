# Tools Documentation Index

Quick reference for all Claude Code workflow tools.

## 📚 Main Documentation

| Document | Description | Lines |
|----------|-------------|-------|
| [README.md](../README.md) | Overview and quick start guide | 410 |
| [INSTALLATION_SUMMARY.md](../INSTALLATION_SUMMARY.md) | What was installed and how to use it | 276 |
| [dev-docs/README.md](../dev-docs/README.md) | Complete dev docs system guide | 345 |
| [hooks/README.md](../hooks/README.md) | Hooks implementation guide | 484 |

## 🎯 Quick Links

### Getting Started
- [What are these tools?](../README.md#quick-start)
- [How to use dev docs](../dev-docs/README.md#workflow)
- [How hooks work](../hooks/README.md#hook-execution-flow)

### Usage Examples
- [Starting a new feature](../README.md#example-1-starting-a-new-feature)
- [Surviving compaction](../README.md#example-2-surviving-compaction)
- [Error caught immediately](../README.md#example-3-type-error-caught-immediately)

### Reference
- [Dev docs file structure](../dev-docs/README.md#file-structure)
- [Hook configuration](../hooks/README.md#project-specific-configuration)
- [Troubleshooting](../README.md#troubleshooting)

## 🛠️ Installed Components

### Slash Commands
- `/create-dev-docs` - Create three-file dev docs for a feature
  - Location: `~/.claude/commands/create-dev-docs.md`
  - Documentation: [create-dev-docs guide](../dev-docs/README.md)

### Hooks
- `stop.ts` - Auto-format and build checking
  - Location: `~/.claude/hooks/stop.ts`
  - Documentation: [hooks guide](../hooks/README.md)

## 📖 Detailed Guides

### Dev Docs System

**Core Concepts:**
1. [Three-file system](../dev-docs/README.md#the-solution-three-file-system)
2. [Workflow steps](../dev-docs/README.md#workflow)
3. [Real examples](../dev-docs/README.md#example-real-dev-docs)

**Best Practices:**
- [Update regularly](../dev-docs/README.md#update-regularly)
- [Be specific in context](../dev-docs/README.md#be-specific-in-context)
- [Keep tasks granular](../dev-docs/README.md#keep-tasks-granular)

### Hooks System

**Features:**
1. [Prettier auto-format](../hooks/README.md#hook-1-prettier-auto-format-hook)
2. [Build checking](../hooks/README.md#hook-2-build-checking-hook)
3. [Complete pipeline](../hooks/README.md#complete-hook-pipeline)

**Configuration:**
- [PROJECTREPORTER setup](../hooks/README.md#projectreporter-monorepo)
- [CLAUDETECHMAP setup](../hooks/README.md#claudetechmap-split-repos)
- [Custom projects](../README.md#custom-project-configuration)

## 🔍 Common Tasks

### Create Dev Docs for New Feature
```bash
/create-dev-docs my-feature-name
```
→ [Full guide](../dev-docs/README.md#workflow)

### Update Dev Docs Before Compaction
1. Mark completed tasks in `tasks.md`
2. Add new decisions to `context.md`
3. Update "Next Steps" section
→ [Update guide](../dev-docs/README.md#update-before-compacting)

### Add New Project to Hooks
Edit `~/.claude/hooks/stop.ts` and add to `PROJECT_CONFIGS`
→ [Configuration guide](../README.md#custom-project-configuration)

### Disable Hooks Temporarily
```bash
mv ~/.claude/hooks/stop.ts ~/.claude/hooks/stop.ts.disabled
```
→ [Advanced usage](../README.md#disable-hooks-temporarily)

## 🐛 Troubleshooting

| Issue | Solution | Link |
|-------|----------|------|
| Hook not running | Check file exists and permissions | [Guide](../README.md#hook-not-running) |
| Prettier not found | Install with npm | [Guide](../README.md#prettier-not-found) |
| Type checking fails | Test command manually | [Guide](../README.md#type-checking-fails) |
| Dev docs not created | Check command exists | [Guide](../README.md#dev-docs-not-created) |

## 📊 Statistics

**Documentation:**
- Total lines: 1,239
- Number of examples: 15+
- Troubleshooting sections: 4

**Implementation:**
- Slash commands: 1
- Hooks: 1 (combined)
- Configured projects: 3

**Features:**
- Auto-formatting: ✅
- Build checking: ✅
- Dev docs: ✅
- Error detection: ✅

## 🎓 Learning Path

### Beginner
1. Read [README.md](../README.md)
2. Try `/create-dev-docs test-feature`
3. Edit a file and watch hooks work

### Intermediate
4. Read [dev-docs/README.md](../dev-docs/README.md)
5. Read [hooks/README.md](../hooks/README.md)
6. Start a real feature with dev docs

### Advanced
7. Customize hooks for your projects
8. Create additional slash commands
9. Develop your own workflow patterns

## 🔗 External Resources

- [Original Reddit post](https://www.reddit.com/r/ClaudeCode/comments/1oivs81/)
- [Claude Code documentation](https://docs.claude.com/en/docs/claude-code)
- [Prettier documentation](https://prettier.io/docs/en/)
- [TypeScript handbook](https://www.typescriptlang.org/docs/handbook/intro.html)

## 📝 Credits

These tools are inspired by a Reddit user who managed a 300k LOC solo rewrite using similar workflows. Core insights:

1. **External Memory** - Dev docs survive compaction
2. **Automated Quality** - Hooks prevent error accumulation
3. **Systematic Approach** - Planning + docs + hooks = success

## 🚀 Next Steps

1. **Read the guides** - Start with [README.md](../README.md)
2. **Test the tools** - Try `/create-dev-docs test`
3. **Build something** - Use these tools on a real feature
4. **Give feedback** - Document what works for you

---

**Last Updated:** 2025-10-29
**Version:** 1.0.0
