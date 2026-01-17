# PROJECTS/TOOLS - Shared Toolbox

**Purpose**: Central repository of reusable tools, scripts, and utilities developed across projects.

**Philosophy**: When you build something useful in one project, abstract it and save it here for future projects to benefit.

---

## Available Tools

### 1. doc-validator - AI Agent Documentation Validator

**Path**: `TOOLS/doc-validator/`
**Version**: 1.0.0
**Origin**: FMEASTUDIO (2025-11-07)

Automated validation for AI agent task documentation. Ensures documentation has sufficient detail for successful agent implementation.

**Quick Start**:
```bash
node /home/nicktrevean/PROJECTS/TOOLS/doc-validator/validate-execution-plan.js docs/PLAN.md
```

**Use Case**: Prevent AI agent hallucination by validating documentation quality before launching agents.

**Documentation**: See `doc-validator/README.md`

---

## Adding New Tools

### Guidelines

1. **One tool per directory**
2. **Include README.md** with usage examples
3. **Make scripts executable** (`chmod +x`)
4. **Add entry to this README** when adding tools
5. **Include origin project** in documentation
6. **License**: MIT unless specified otherwise

### Template Structure

```
TOOLS/
├── tool-name/
│   ├── README.md          # Complete documentation
│   ├── tool-script.js     # Main executable
│   ├── examples/          # Usage examples (optional)
│   └── tests/             # Tests (optional)
└── README.md              # This file
```

### Naming Conventions

- Use lowercase with hyphens: `doc-validator`, `code-analyzer`
- Script names should be descriptive: `validate-execution-plan.js`
- Avoid project-specific names

---

## Tool Categories

### Documentation Tools
- ✅ `doc-validator` - AI agent documentation validator

### Code Quality Tools
- (Future additions)

### Development Workflow
- (Future additions)

### Testing & Validation
- (Future additions)

---

## Installation Patterns

### Per-Project Installation

```bash
# Copy tool to project
cp -r /home/nicktrevean/PROJECTS/TOOLS/doc-validator .claude/scripts/

# Add to package.json
{
  "scripts": {
    "validate": "node .claude/scripts/doc-validator/validate-execution-plan.js"
  }
}
```

### Global Installation

```bash
# Add to PATH
echo 'export PATH="$PATH:/home/nicktrevean/PROJECTS/TOOLS"' >> ~/.bashrc
source ~/.bashrc
```

---

## Contributing Tools

When you build something reusable:

1. **Extract** the tool from your project
2. **Generalize** it (remove project-specific code)
3. **Document** it thoroughly
4. **Test** it in isolation
5. **Add** it to TOOLS/ with README
6. **Update** this index

---

## Future Additions

Candidates for shared tools:

- Git workflow automation scripts
- Code quality analyzers
- Test coverage reporters
- Performance monitoring tools
- Deployment automation
- Database migration tools

---

**Maintained By**: Active Claude Code sessions
**Last Updated**: 2025-11-07
**Total Tools**: 1
