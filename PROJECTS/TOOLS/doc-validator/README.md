# AI Agent Documentation Validator

**Version**: 1.0.0
**Created**: 2025-11-07
**Author**: Claude Code
**Origin Project**: FMEASTUDIO
**License**: MIT

---

## Overview

Automated validation tool that ensures AI agent task documentation has sufficient detail for successful implementation. Prevents agent hallucination by catching documentation gaps BEFORE launching agents.

## The Problem It Solves

**Issue**: Task agents (like Claude Code's Task tool) need detailed implementation examples to succeed. When given only high-level specifications, agents hallucinate success while creating no actual files.

**Evidence from FMEASTUDIO Project**:
- Frontend docs (565 lines, 0 code examples): 5/5 agents hallucinated, 0 files created
- Backend docs (2,097 lines, 1,308 code lines): 100% agent success rate

**Solution**: This validator provides objective quality metrics to catch documentation gaps before launching agents, saving hours of wasted attempts.

---

## Installation

### Per-Project Installation

```bash
# Copy to your project
cp -r /home/nicktrevean/PROJECTS/TOOLS/doc-validator .claude/scripts/

# Make executable
chmod +x .claude/scripts/doc-validator/validate-execution-plan.js

# Add to package.json (optional)
{
  "scripts": {
    "validate:docs": "node .claude/scripts/doc-validator/validate-execution-plan.js"
  }
}
```

### Global Installation

```bash
# Link globally (run from TOOLS/doc-validator directory)
npm link

# Or add to PATH
echo 'export PATH="$PATH:/home/nicktrevean/PROJECTS/TOOLS/doc-validator"' >> ~/.bashrc
source ~/.bashrc
```

---

## Usage

### Basic Usage

```bash
# Validate single file
node validate-execution-plan.js docs/EXECUTION_PLAN.md

# Validate multiple files
node validate-execution-plan.js \
  docs/PHASE_8_PLAN.md \
  docs/PHASE_9_PLAN.md \
  CONTRACTS/api-contract.md
```

### Integration with Git Hooks

```bash
# .git/hooks/pre-commit
#!/bin/bash

for file in $(git diff --cached --name-only | grep "_PLAN.md$"); do
  node .claude/scripts/doc-validator/validate-execution-plan.js "$file"
  if [ $? -ne 0 ]; then
    echo "❌ Documentation validation failed for $file"
    exit 1
  fi
done
```

### CI/CD Integration

```yaml
# .github/workflows/validate-docs.yml
name: Validate Documentation

on:
  pull_request:
    paths:
      - 'docs/**/*_PLAN.md'
      - 'CONTRACTS/**/*.md'

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Validate Documentation Quality
        run: |
          find docs -name "*_PLAN.md" -exec \
            node .claude/scripts/doc-validator/validate-execution-plan.js {} \;
```

---

## Validation Criteria

### Complexity Detection

The validator automatically detects documentation complexity based on content:

| Complexity | Triggers | Examples |
|------------|----------|----------|
| **complex-frontend** | d3, visualization, chart, graph | D3.js components, interactive visualizations |
| **complex-backend** | algorithm, cascade, circular | Complex business logic, graph algorithms |
| **simple-frontend** | component, react, tsx | Standard React components |
| **simple-backend** | api, endpoint, backend | CRUD endpoints, simple services |

### Quality Requirements by Complexity

| Aspect | Simple Frontend | Complex Frontend | Simple Backend | Complex Backend |
|--------|----------------|-----------------|----------------|-----------------|
| **Min Lines** | 400 | 2000 | 300 | 1500 |
| **Min Code Lines** | 80 | 300 | 50 | 200 |
| **Min Examples** | 3 | 6 | 2 | 5 |
| **Min Avg Example Length** | 25 | 40 | 20 | 30 |

### Required Sections (All Complexities)

- ✅ Step-by-step task lists
- ✅ Error handling patterns
- ✅ Testing examples

### Additional Checks by Complexity

**Complex Frontend (D3.js, Visualizations)**:
- ✅ D3.js setup patterns (useRef, useEffect)
- ✅ Resize handling
- ✅ SVG structure examples
- ✅ Loading state handling

**Complex Backend (Algorithms, APIs)**:
- ✅ Complete validation schemas (Yup/Zod)
- ✅ Database query examples (Prisma, etc.)

---

## Output Interpretation

### Example Output (Failed Validation)

```
================================================================================
📄 visualizations-ui-contract.md
================================================================================

📊 Complexity Level: COMPLEX-FRONTEND

📈 Quality Score: 4/10 checks passed

📋 Metrics:
   Total lines: 566 (need 2000+) ❌
   Code example lines: 135 (need 300+) ❌
   Code examples: 10 (need 6+) ✅
   Avg lines per example: 14 (need 40+) ❌

🔍 Required Sections:
   Step-by-step task lists: ❌
   Testing examples: ✅
   Loading state handling: ✅
   D3.js setup patterns (useRef, useEffect): ❌
   Resize handling: ✅
   SVG structure examples: ❌

💡 Recommendations:
   - Add more content: 566/2000 (Total lines: 566 (need 2000+))
   - Add more content: 135/300 (Code example lines: 135 (need 300+))
   - Add missing section: Step-by-step task lists: ❌
   - Add missing section: D3.js setup patterns (useRef, useEffect): ❌
```

### Exit Codes

- `0` - All validations passed (ready for agent launch)
- `1` - One or more validations failed (improve docs first)

---

## Best Practices

### 1. Validate Early and Often

```bash
# Create draft
vim docs/PHASE_X_EXECUTION_PLAN.md

# Validate immediately
node validate-execution-plan.js docs/PHASE_X_EXECUTION_PLAN.md

# Fix gaps, re-validate
# Iterate until validation passes
```

### 2. Add Complete Code Examples

**❌ Don't do this (interface only)**:
```typescript
interface ComponentProps {
  data: Data[];
  width: number;
}
```

**✅ Do this (complete implementation)**:
```typescript
import React, { useRef, useEffect } from 'react';
import * as d3 from 'd3';

interface ComponentProps {
  data: Data[];
  width: number;
  height: number;
}

export const Component: React.FC<ComponentProps> = ({ data, width, height }) => {
  const svgRef = useRef<SVGSVGElement>(null);

  useEffect(() => {
    if (!data || !svgRef.current) return;

    const svg = d3.select(svgRef.current)
      .attr('viewBox', `0 0 ${width} ${height}`)
      .attr('preserveAspectRatio', 'xMidYMid meet');

    // Complete D3 implementation here (40+ lines)
    // ...
  }, [data, width, height]);

  return <svg ref={svgRef} style={{ width: '100%', height: 'auto' }} />;
};
```

### 3. Include Step-by-Step Tasks

**❌ Don't do this**:
"Create the component and add D3 visualization"

**✅ Do this**:
```typescript
// Tasks:
// 1. Create React component with D3 ref (useRef<SVGSVGElement>)
// 2. Set up SVG with responsive viewBox
// 3. Implement D3 force simulation
// 4. Add hover interactions with tooltips
// 5. Handle loading/error states with early returns
// 6. Add resize observer for responsive updates
```

### 4. Show Error Handling Patterns

```typescript
// Error handling example
if (!data || data.length === 0) {
  return <div className="empty-state">No data available</div>;
}

if (error) {
  return <div className="error-state">Error loading data: {error.message}</div>;
}

if (isLoading) {
  return <div className="loading-skeleton">Loading...</div>;
}
```

---

## Customization

### Adjusting Validation Rules

Edit the `validationRules` object in `validate-execution-plan.js`:

```javascript
const validationRules = {
  'complex-frontend': {
    minLines: 2000,        // Adjust minimum line count
    minCodeLines: 300,     // Adjust minimum code example lines
    minExamples: 6,        // Adjust minimum number of examples
    minExampleAvgLines: 40, // Adjust average example length
    requiredChecks: [      // Customize required sections
      'hasStepByStepTasks',
      'hasTestingExamples',
      // Add custom checks...
    ],
  },
};
```

### Adding Custom Checks

```javascript
// Add to checkRequiredSections() function
checks.hasMyCustomPattern = {
  test: /my-pattern|alternative-pattern/i.test(content),
  name: 'My custom pattern description',
};
```

---

## Real-World Results

### FMEASTUDIO Project Case Study

**Before Validation Tool**:
- 5 frontend agents launched with 565-line contract (no code examples)
- All 5 agents hallucinated success
- 0 files actually created
- 2-3 hours wasted

**After Validation Tool**:
- Validation immediately identified gaps (4/10 score)
- Created detailed 2,000+ line execution plan with code examples
- Validation passed (10/10 score)
- Agents succeeded on re-launch

**Time Saved**: 2-3 hours per documentation iteration

### Backend Success (Proven Pattern)

**Documentation**: 2,097 lines, 1,308 code example lines (9/9 validation score)
**Result**: 100% agent success rate across 6 waves, 30+ agents

---

## Troubleshooting

### "Complexity detected as 'unknown'"

**Cause**: Validator couldn't determine complexity from content/filename.

**Fix**: Add keywords to your documentation:
- Frontend: Add "component", "react", "frontend"
- Backend: Add "api", "endpoint", "backend"
- Complex: Add specific keywords ("d3", "algorithm", etc.)

### "Validation passed but agents still failed"

**Possible causes**:
1. Code examples are incomplete (missing imports, types)
2. Examples don't match project patterns
3. Missing context about project structure
4. Agents need reference to existing code

**Fix**: Add more complete, project-specific examples.

### "Too many false positives"

**Cause**: Validation rules too strict for your use case.

**Fix**: Adjust `validationRules` in the script for your needs.

---

## Integration Examples

### NPM Script

```json
{
  "scripts": {
    "docs:validate": "node .claude/scripts/doc-validator/validate-execution-plan.js",
    "docs:validate:all": "find docs -name '*_PLAN.md' -exec node .claude/scripts/doc-validator/validate-execution-plan.js {} \\;",
    "precommit": "npm run docs:validate:all"
  }
}
```

### Makefile

```makefile
.PHONY: validate-docs
validate-docs:
	@find docs -name "*_PLAN.md" -exec \
		node .claude/scripts/doc-validator/validate-execution-plan.js {} \;

.PHONY: validate-contracts
validate-contracts:
	@find CONTRACTS -name "*.md" -exec \
		node .claude/scripts/doc-validator/validate-execution-plan.js {} \;
```

### Pre-commit Hook (Husky)

```json
{
  "husky": {
    "hooks": {
      "pre-commit": "lint-staged"
    }
  },
  "lint-staged": {
    "docs/**/*_PLAN.md": [
      "node .claude/scripts/doc-validator/validate-execution-plan.js"
    ]
  }
}
```

---

## FAQ

**Q: Can I use this for non-AI documentation?**
A: Yes! The validation criteria (code examples, step-by-step tasks, completeness) apply to any technical documentation.

**Q: Does this work with languages other than TypeScript?**
A: The complexity detection and metrics work language-agnostically. Pattern-specific checks (D3, Prisma) are TypeScript-focused but can be customized.

**Q: How do I validate documentation for other AI tools (not Claude Code)?**
A: The validator works for any AI agent that consumes markdown documentation. Adjust validation rules based on your agent's needs.

**Q: Can I validate API contracts vs execution plans differently?**
A: Yes! The validator auto-detects complexity. API contracts typically score as "simple-backend" while execution plans score higher complexity.

---

## Contributing

This tool is part of the PROJECTS/TOOLS shared toolbox. Improvements welcome:

1. Add new complexity detection patterns
2. Create language-specific validation rules
3. Add integrations for other tools
4. Improve detection accuracy

---

## License

MIT License - Free to use, modify, and distribute.

---

## References

- **Origin**: FMEASTUDIO project (Wave 6 frontend documentation analysis)
- **Documentation**: `/home/nicktrevean/PROJECTS/FMEASTUDIO/DOCUMENTATION_VALIDATION_RESULTS.md`
- **Lessons Learned**: `/home/nicktrevean/PROJECTS/FMEASTUDIO/LESSONS_LEARNED.md`
- **Case Study**: 5 agent failures → validation tool created → 100% success on retry

---

**Last Updated**: 2025-11-07
**Maintained By**: Claude Code
**Contact**: Reference FMEASTUDIO project documentation
