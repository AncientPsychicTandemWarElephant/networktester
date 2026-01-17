#!/bin/bash

# start-sow.sh - Start working on a SoW
# Usage: ./scripts/start-sow.sh sow-111 [options]

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Default values
CATEGORY=""
BRANCH_NAME=""
PROJECT_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"

# Help message
show_help() {
    cat << EOF
Usage: ./scripts/start-sow.sh SOW_ID [OPTIONS]

Start working on a Statement of Work (SoW).

This script:
  1. Creates dev-docs directory in /dev/active/
  2. Creates git worktree in /worktrees/
  3. Creates feature branch
  4. Updates SOW_INDEX.md status to ACTIVE

Arguments:
  SOW_ID          SoW identifier (e.g., sow-111)

Options:
  -b, --branch NAME       Custom branch name (default: feature/CATEGORY/SOW_ID-FEATURE)
  -c, --category CAT      Branch category (default: extracted from SoW)
  -h, --help              Show this help message

Examples:
  ./scripts/start-sow.sh sow-111
  ./scripts/start-sow.sh sow-115 -c wizard
  ./scripts/start-sow.sh sow-123 -b feature/dashboard/completeness

EOF
}

# Parse arguments
SOW_ID=""
while [[ $# -gt 0 ]]; do
    case $1 in
        -h|--help)
            show_help
            exit 0
            ;;
        -b|--branch)
            BRANCH_NAME="$2"
            shift 2
            ;;
        -c|--category)
            CATEGORY="$2"
            shift 2
            ;;
        *)
            if [[ -z "$SOW_ID" ]]; then
                SOW_ID="$1"
            else
                echo -e "${RED}Error: Unknown argument '$1'${NC}"
                show_help
                exit 1
            fi
            shift
            ;;
    esac
done

# Validate SOW_ID
if [[ -z "$SOW_ID" ]]; then
    echo -e "${RED}Error: SOW_ID is required${NC}"
    show_help
    exit 1
fi

# Validate SOW_ID format (sow-NNN)
if ! [[ "$SOW_ID" =~ ^sow-[0-9]{3}$ ]]; then
    echo -e "${RED}Error: SOW_ID must be in format 'sow-NNN' (e.g., sow-111)${NC}"
    exit 1
fi

echo -e "${BLUE}=== Starting SoW: $SOW_ID ===${NC}\n"

# Extract SoW details from SOW_INDEX.md
SOW_INDEX="$PROJECT_ROOT/docs/sow/SOW_INDEX.md"
if [[ ! -f "$SOW_INDEX" ]]; then
    echo -e "${YELLOW}Warning: SOW_INDEX.md not found at $SOW_INDEX${NC}"
    echo -e "${YELLOW}Continuing anyway...${NC}\n"
    SOW_TITLE="$SOW_ID"
    FEATURE_NAME="$SOW_ID"
else
    # Try to extract SoW info from index
    SOW_LINE=$(grep "| $SOW_ID " "$SOW_INDEX" || echo "")
    if [[ -z "$SOW_LINE" ]]; then
        echo -e "${YELLOW}Warning: $SOW_ID not found in SOW_INDEX.md${NC}"
        echo -e "${YELLOW}Continuing anyway...${NC}\n"
        SOW_TITLE="$SOW_ID"
        FEATURE_NAME="$SOW_ID"
    else
        # Extract title (3rd column)
        SOW_TITLE=$(echo "$SOW_LINE" | awk -F'|' '{print $4}' | xargs)
        # Convert title to feature name (lowercase, dash-separated)
        FEATURE_NAME=$(echo "$SOW_TITLE" | tr '[:upper:]' '[:lower:]' | tr ' ' '-' | sed 's/[^a-z0-9-]//g')
    fi
fi

# Auto-detect category from SoW ID if not provided
if [[ -z "$CATEGORY" ]]; then
    # Try to extract from SOW_INDEX.md gap info
    # Look for "Gap X:" before the SoW line
    if [[ -f "$SOW_INDEX" ]]; then
        GAP_LINE=$(grep -B 20 "| $SOW_ID " "$SOW_INDEX" | grep "^### Gap" | tail -1 || echo "")
        if [[ -n "$GAP_LINE" ]]; then
            # Extract gap title (after colon)
            GAP_TITLE=$(echo "$GAP_LINE" | cut -d':' -f2- | xargs)
            CATEGORY=$(echo "$GAP_TITLE" | tr '[:upper:]' '[:lower:]' | tr ' ' '-' | sed 's/[^a-z0-9-]//g')
        fi
    fi

    # Fallback to "feature" if still empty
    if [[ -z "$CATEGORY" ]]; then
        CATEGORY="feature"
    fi
fi

# Construct directory name
DIR_NAME="${SOW_ID}-${FEATURE_NAME}"

# Construct branch name if not provided
if [[ -z "$BRANCH_NAME" ]]; then
    BRANCH_NAME="feature/${CATEGORY}/${SOW_ID}"
fi

echo -e "${GREEN}SoW Details:${NC}"
echo -e "  ID:        $SOW_ID"
echo -e "  Title:     $SOW_TITLE"
echo -e "  Category:  $CATEGORY"
echo -e "  Dir:       /dev/active/$DIR_NAME"
echo -e "  Branch:    $BRANCH_NAME"
echo -e "  Worktree:  /worktrees/$DIR_NAME"
echo ""

# Check if dev-docs directory already exists
DEV_DOCS_DIR="$PROJECT_ROOT/dev/active/$DIR_NAME"
if [[ -d "$DEV_DOCS_DIR" ]]; then
    echo -e "${RED}Error: Dev-docs directory already exists: $DEV_DOCS_DIR${NC}"
    echo -e "${YELLOW}If this is old work, remove it first:${NC}"
    echo -e "  rm -rf $DEV_DOCS_DIR"
    exit 1
fi

# Check if worktree already exists
WORKTREE_DIR="$PROJECT_ROOT/worktrees/$DIR_NAME"
if [[ -d "$WORKTREE_DIR" ]]; then
    echo -e "${RED}Error: Worktree already exists: $WORKTREE_DIR${NC}"
    echo -e "${YELLOW}If this is old work, remove it first:${NC}"
    echo -e "  git worktree remove worktrees/$DIR_NAME"
    exit 1
fi

# Create dev-docs directory
echo -e "${BLUE}[1/4] Creating dev-docs directory...${NC}"
mkdir -p "$DEV_DOCS_DIR"

# Create plan.md template
cat > "$DEV_DOCS_DIR/${DIR_NAME}-plan.md" << EOF
# $SOW_ID - $SOW_TITLE

**Implementation Plan**

## Executive Summary

[Brief 1-2 paragraph overview of what this SoW delivers]

## Implementation Phases

### Phase 1: [Name] (Xh)
- Task 1
- Task 2

### Phase 2: [Name] (Xh)
- Task 1
- Task 2

## Technical Considerations

- Key architecture decisions
- Dependencies
- Risks

## Success Criteria

- [ ] Criterion 1
- [ ] Criterion 2
- [ ] All tests pass
- [ ] Documentation updated

## Estimated Timeline

- Phase 1: Xh
- Phase 2: Xh
- **Total: X-Xh**

---

**Created:** $(date +%Y-%m-%d)
**Status:** In Progress
EOF

# Create context.md template
cat > "$DEV_DOCS_DIR/${DIR_NAME}-context.md" << EOF
# $SOW_ID - $SOW_TITLE

**Technical Context**

## Relevant File Paths

### Backend
- \`packages/backend/src/...\`

### Frontend
- \`packages/frontend/src/...\`

### Shared
- \`packages/shared/src/...\`

## Architecture Decisions

### Decision 1: [Title]
**Context:** Why this decision matters
**Decision:** What we decided
**Rationale:** Why we chose this approach

## Database Schema

\`\`\`prisma
// Relevant Prisma models
\`\`\`

## API Contracts

### Endpoint: [Method] /api/v1/...
**Request:**
\`\`\`typescript
// Request type
\`\`\`

**Response:**
\`\`\`typescript
// Response type
\`\`\`

## Integration Points

- Integration 1: How it connects
- Integration 2: How it connects

## Dependencies

- Internal: Other SoWs that must be complete first
- External: Libraries, services, etc.

---

**Last Updated:** $(date +%Y-%m-%d)
EOF

# Create tasks.md template
cat > "$DEV_DOCS_DIR/${DIR_NAME}-tasks.md" << EOF
# $SOW_ID - $SOW_TITLE

**Task Tracking**

## Task Checklist

### Phase 1: [Name]
- [ ] Task 1
- [ ] Task 2

### Phase 2: [Name]
- [ ] Task 1
- [ ] Task 2

### Testing
- [ ] Unit tests written
- [ ] Integration tests pass
- [ ] Manual testing complete

### Documentation
- [ ] Code comments added
- [ ] Context.md updated
- [ ] SOW_INDEX.md updated

## Next Steps

1. [Specific next action]
2. [Specific next action]
3. [Specific next action]

## Blockers

- [ ] None currently

## Notes

### $(date +%Y-%m-%d)
- Started implementation
- Created dev-docs

---

**Last Updated:** $(date +%Y-%m-%d)
EOF

echo -e "${GREEN}✓ Dev-docs created${NC}\n"

# Create git worktree
echo -e "${BLUE}[2/4] Creating git worktree...${NC}"
cd "$PROJECT_ROOT"

# Check if branch already exists
if git show-ref --verify --quiet "refs/heads/$BRANCH_NAME"; then
    echo -e "${YELLOW}Warning: Branch $BRANCH_NAME already exists${NC}"
    echo -e "${YELLOW}Creating worktree from existing branch${NC}"
    git worktree add "worktrees/$DIR_NAME" "$BRANCH_NAME"
else
    # Create new branch from current branch
    CURRENT_BRANCH=$(git rev-parse --abbrev-ref HEAD)
    echo -e "Creating new branch from $CURRENT_BRANCH"
    git worktree add -b "$BRANCH_NAME" "worktrees/$DIR_NAME" "$CURRENT_BRANCH"
fi

echo -e "${GREEN}✓ Worktree created${NC}\n"

# Update SOW_INDEX.md
echo -e "${BLUE}[3/4] Updating SOW_INDEX.md...${NC}"
if [[ -f "$SOW_INDEX" ]]; then
    # Update status to ACTIVE and set started date
    TODAY=$(date +%Y-%m-%d)

    # Use sed to update the line (portable version)
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        sed -i '' "s/| $SOW_ID | \(.*\) | \(.*\) | [^|]* | \([^|]*\) | \([^|]*\) | [^|]* |/| $SOW_ID | \1 | \2 | 🟡 Active | \3 | \4 | $TODAY |/" "$SOW_INDEX"
    else
        # Linux
        sed -i "s/| $SOW_ID | \(.*\) | \(.*\) | [^|]* | \([^|]*\) | \([^|]*\) | [^|]* |/| $SOW_ID | \1 | \2 | 🟡 Active | \3 | \4 | $TODAY |/" "$SOW_INDEX"
    fi

    echo -e "${GREEN}✓ SOW_INDEX.md updated${NC}\n"
else
    echo -e "${YELLOW}⚠ SOW_INDEX.md not found - skipping update${NC}\n"
fi

# Summary
echo -e "${BLUE}[4/4] Setup complete!${NC}\n"

echo -e "${GREEN}=== SoW Started Successfully ===${NC}\n"
echo -e "${YELLOW}Next Steps:${NC}"
echo -e "1. Review design docs: ${BLUE}docs/sow/phase-*/gap-*/${NC}"
echo -e "2. Update implementation plan: ${BLUE}$DEV_DOCS_DIR/${DIR_NAME}-plan.md${NC}"
echo -e "3. Start coding in worktree: ${BLUE}cd worktrees/$DIR_NAME${NC}"
echo -e "4. Update tasks as you go: ${BLUE}$DEV_DOCS_DIR/${DIR_NAME}-tasks.md${NC}"
echo -e "5. When done, run: ${BLUE}./scripts/complete-sow.sh $SOW_ID${NC}"
echo ""
