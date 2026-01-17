# CLAUDE.md - Spec-Driven Development Guide

## 🎯 Project Development Methodology: SPEC-DRIVEN DEVELOPMENT

This project follows **Spec-Driven Development** methodology using GitHub's Spec-Kit framework.

### Core Principle
**Specifications drive implementation, not the other way around.**

## 📋 Development Workflow

### 1. SPECIFY Phase (`/specify`)
**ALWAYS START HERE** - Define WHAT you want to build, not HOW.

```
/specify [feature description]
```

Example:
```
/specify Build a real-time monitoring dashboard that displays test execution metrics, 
agent activity logs, and system performance indicators with automatic alerts for failures
```

This creates:
- Feature specification document
- Success criteria
- User requirements
- Acceptance tests

### 2. PLAN Phase (`/plan`)
**Define technical approach** - HOW you'll implement the specification.

```
/plan [technical architecture and choices]
```

Example:
```
/plan Use React with TypeScript, WebSocket for real-time updates, Material-UI components,
Chart.js for visualizations, and Redux for state management
```

This creates:
- Technical architecture document
- Technology choices
- Integration points
- Implementation strategy

### 3. TASKS Phase (`/tasks`)
**Break down into actionable items** - Generate specific implementation tasks.

```
/tasks
```

This creates:
- Ordered task list
- Dependencies
- Test requirements
- Implementation checklist

## 🔧 Implementation Rules

### MANDATORY Requirements

1. **Spec First, Code Second**
   - NEVER write code without a specification
   - NEVER modify code without updating the spec
   - Specifications are the source of truth

2. **Test-Driven Development**
   - Write tests BEFORE implementation
   - Tests must cover all specification requirements
   - Use real environments, not mocks when possible

3. **Feature Branches**
   - Each feature gets its own branch
   - Branch name follows: `feature/[feature-name]`
   - Specs stored in: `.specify/features/[feature-name]/`

4. **Documentation**
   - Update specs when requirements change
   - Document decisions in ADRs (Architecture Decision Records)
   - Keep CONSTITUTION.md updated with project principles

## 📁 Project Structure

```
.
├── .specify/
│   ├── features/          # Feature specifications
│   ├── templates/         # Spec templates
│   ├── scripts/           # Automation scripts
│   └── memory/
│       └── constitution.md # Project principles
├── .claude/
│   └── commands/          # Claude slash commands
├── tests/
│   ├── unit/             # Unit tests
│   ├── integration/      # Integration tests
│   └── e2e/              # End-to-end tests
└── src/                  # Implementation code
```

## 🚀 Quick Start

### For New Features:
1. `/specify` - Describe what you want
2. `/plan` - Define technical approach
3. `/tasks` - Get implementation tasks
4. Implement following the tasks
5. Validate against specifications

### For Bug Fixes:
1. Update relevant specification
2. Write failing test
3. Fix implementation
4. Verify test passes

### For Refactoring:
1. Ensure specs are current
2. Ensure tests cover current behavior
3. Refactor implementation
4. Verify tests still pass

## 📊 Testing Strategy

### Test Pyramid
```
        /\
       /e2e\      <- Few, comprehensive
      /------\
     /integr. \   <- Some, component-level
    /----------\
   /   unit     \ <- Many, focused
  /--------------\
```

### Test Requirements
- **Unit Tests**: Every function/method
- **Integration Tests**: Component interactions
- **E2E Tests**: Critical user journeys
- **Performance Tests**: Response times, load handling
- **Security Tests**: Input validation, auth checks

## 🔍 Code Review Checklist

Before submitting PR:
- [ ] Specification exists and is current
- [ ] Tests written and passing
- [ ] Code matches specification
- [ ] Documentation updated
- [ ] Performance acceptable
- [ ] Security considered
- [ ] Error handling complete
- [ ] Logging appropriate

## 🎓 Best Practices

1. **Keep Specs Living Documents**
   - Update as you learn
   - Version control changes
   - Link to implementation

2. **Use Semantic Versioning**
   - MAJOR: Breaking changes
   - MINOR: New features
   - PATCH: Bug fixes

3. **Maintain Backwards Compatibility**
   - Deprecate gracefully
   - Provide migration paths
   - Document breaking changes

4. **Monitor and Measure**
   - Track spec compliance
   - Measure test coverage
   - Monitor performance

## 🛠 Tooling

### Required Tools
- **Spec-Kit**: `uvx --from git+https://github.com/github/spec-kit.git specify init`
- **Testing Framework**: Project-specific (Jest, Pytest, etc.)
- **Coverage Tools**: Maintain >80% coverage
- **Linting**: Enforce code standards

### Recommended VS Code Extensions
- Claude Code
- Spec-Kit Helper
- Test Explorer
- Coverage Gutters

## 📚 Resources

- [Spec-Kit Documentation](https://github.com/github/spec-kit)
- [Spec-Driven Development Guide](https://github.com/github/spec-kit/blob/main/spec-driven.md)
- [Project Constitution](./specify/memory/constitution.md)
- [Feature Specifications](./.specify/features/)

## ⚠️ Important Notes

1. **This is not optional** - All development MUST follow spec-driven workflow
2. **Specs are contracts** - They define what the code MUST do
3. **Tests are validation** - They prove the code meets the spec
4. **Documentation is communication** - Keep it current and clear

## 🤝 Contributing

1. Read and understand this guide
2. Follow the spec-driven workflow
3. Write comprehensive tests
4. Update documentation
5. Submit PR with spec reference

---

**Remember: The spec is the source of truth. If the code doesn't match the spec, the code is wrong.**