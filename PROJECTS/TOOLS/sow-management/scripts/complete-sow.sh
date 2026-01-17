#!/bin/bash

# complete-sow.sh - Mark a SoW as complete
# Usage: ./scripts/complete-sow.sh sow-111 [options]

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Default values
KEEP_WORKTREE=false
AUTO_MERGE=false
PROJECT_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"

# Help message
show_help() {
    cat << EOF
Usage: ./scripts/complete-sow.sh SOW_ID [OPTIONS]

Mark a Statement of Work (SoW) as complete.

This script:
  1. Moves dev-docs from /dev/active/ to /dev/completed/
  2. Deletes git worktree (unless --keep-worktree)
  3. Updates SOW_INDEX.md status to COMPLETED
  4. Optionally merges branch (if --merge)

Arguments:
  SOW_ID          SoW identifier (e.g., sow-111)

Options:
  --keep-worktree         Don't delete the git worktree
  --merge                 Auto-merge branch to current branch
  -h, --help              Show this help message

Examples:
  ./scripts/complete-sow.sh sow-111
  ./scripts/complete-sow.sh sow-115 --keep-worktree
  ./scripts/complete-sow.sh sow-123 --merge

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
        --keep-worktree)
            KEEP_WORKTREE=true
            shift
            ;;
        --merge)
            AUTO_MERGE=true
            shift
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

echo -e "${BLUE}=== Completing SoW: $SOW_ID ===${NC}\n"

# Find dev-docs directory in /dev/active/
DEV_ACTIVE="$PROJECT_ROOT/dev/active"
SOW_DIR=$(find "$DEV_ACTIVE" -maxdepth 1 -type d -name "${SOW_ID}-*" | head -1)

if [[ -z "$SOW_DIR" ]]; then
    echo -e "${RED}Error: Could not find dev-docs for $SOW_ID in $DEV_ACTIVE${NC}"
    echo -e "${YELLOW}Looking for directory matching: ${SOW_ID}-*${NC}"
    exit 1
fi

DIR_NAME=$(basename "$SOW_DIR")
echo -e "${GREEN}Found dev-docs:${NC} $DIR_NAME\n"

# Find worktree
WORKTREE_DIR="$PROJECT_ROOT/worktrees/$DIR_NAME"
WORKTREE_EXISTS=false
if [[ -d "$WORKTREE_DIR" ]]; then
    WORKTREE_EXISTS=true
    echo -e "${GREEN}Found worktree:${NC} $WORKTREE_DIR"
else
    echo -e "${YELLOW}No worktree found:${NC} $WORKTREE_DIR (may have been removed manually)"
fi
echo ""

# Find branch
BRANCH_NAME=$(git worktree list | grep "$DIR_NAME" | awk '{print $3}' | tr -d '[]' || echo "")
if [[ -z "$BRANCH_NAME" ]] && [[ "$WORKTREE_EXISTS" == true ]]; then
    # Try to get branch from worktree directory
    BRANCH_NAME=$(cd "$WORKTREE_DIR" && git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "")
fi

if [[ -n "$BRANCH_NAME" ]]; then
    echo -e "${GREEN}Found branch:${NC} $BRANCH_NAME\n"
else
    echo -e "${YELLOW}Could not detect branch name${NC}\n"
fi

# Move dev-docs to completed
echo -e "${BLUE}[1/4] Moving dev-docs to /dev/completed/...${NC}"
COMPLETED_DIR="$PROJECT_ROOT/dev/completed"
mkdir -p "$COMPLETED_DIR"

if [[ -d "$COMPLETED_DIR/$DIR_NAME" ]]; then
    echo -e "${YELLOW}Warning: $DIR_NAME already exists in /dev/completed/${NC}"
    echo -e "${YELLOW}Removing old version...${NC}"
    rm -rf "$COMPLETED_DIR/$DIR_NAME"
fi

mv "$SOW_DIR" "$COMPLETED_DIR/"
echo -e "${GREEN}✓ Dev-docs moved to /dev/completed/$DIR_NAME${NC}\n"

# Delete worktree
if [[ "$WORKTREE_EXISTS" == true ]]; then
    echo -e "${BLUE}[2/4] Handling git worktree...${NC}"

    if [[ "$KEEP_WORKTREE" == true ]]; then
        echo -e "${YELLOW}⚠ Keeping worktree as requested${NC}\n"
    else
        # Check for uncommitted changes
        cd "$WORKTREE_DIR"
        if ! git diff-index --quiet HEAD --; then
            echo -e "${RED}Error: Worktree has uncommitted changes${NC}"
            echo -e "${YELLOW}Please commit or stash changes in $WORKTREE_DIR${NC}"
            echo -e "${YELLOW}Or use --keep-worktree to skip worktree deletion${NC}"
            exit 1
        fi

        cd "$PROJECT_ROOT"
        git worktree remove "$WORKTREE_DIR"
        echo -e "${GREEN}✓ Worktree removed${NC}\n"
    fi
else
    echo -e "${BLUE}[2/4] No worktree to handle${NC}\n"
fi

# Update SOW_INDEX.md
echo -e "${BLUE}[3/4] Updating SOW_INDEX.md...${NC}"
SOW_INDEX="$PROJECT_ROOT/docs/sow/SOW_INDEX.md"

if [[ -f "$SOW_INDEX" ]]; then
    TODAY=$(date +%Y-%m-%d)

    # Update status to COMPLETED and set completed date
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        sed -i '' "s/| $SOW_ID | \(.*\) | \(.*\) | [^|]* | \([^|]*\) | \([^|]*\) | \([^|]*\) | [^|]* |/| $SOW_ID | \1 | \2 | ✅ Done | \3 | \4 | \5 | $TODAY |/" "$SOW_INDEX"
    else
        # Linux
        sed -i "s/| $SOW_ID | \(.*\) | \(.*\) | [^|]* | \([^|]*\) | \([^|]*\) | \([^|]*\) | [^|]* |/| $SOW_ID | \1 | \2 | ✅ Done | \3 | \4 | \5 | $TODAY |/" "$SOW_INDEX"
    fi

    echo -e "${GREEN}✓ SOW_INDEX.md updated${NC}\n"
else
    echo -e "${YELLOW}⚠ SOW_INDEX.md not found - skipping update${NC}\n"
fi

# Handle branch merge
echo -e "${BLUE}[4/4] Handling branch merge...${NC}"

if [[ -z "$BRANCH_NAME" ]]; then
    echo -e "${YELLOW}⚠ Could not determine branch name - skipping merge${NC}\n"
elif [[ "$AUTO_MERGE" == true ]]; then
    CURRENT_BRANCH=$(git rev-parse --abbrev-ref HEAD)
    echo -e "Merging ${BLUE}$BRANCH_NAME${NC} into ${BLUE}$CURRENT_BRANCH${NC}..."

    if git merge --no-ff "$BRANCH_NAME" -m "Merge $SOW_ID: Complete"; then
        echo -e "${GREEN}✓ Branch merged successfully${NC}\n"

        # Ask if we should delete the branch
        read -p "Delete branch $BRANCH_NAME? [y/N] " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            git branch -d "$BRANCH_NAME"
            echo -e "${GREEN}✓ Branch deleted${NC}\n"
        fi
    else
        echo -e "${RED}✗ Merge failed - please resolve conflicts manually${NC}\n"
        exit 1
    fi
else
    echo -e "${YELLOW}Branch not merged automatically${NC}"
    echo -e "${YELLOW}To merge manually, run:${NC}"
    echo -e "  ${BLUE}git merge --no-ff $BRANCH_NAME${NC}\n"
fi

# Summary
echo -e "${GREEN}=== SoW Completed Successfully ===${NC}\n"
echo -e "${YELLOW}Summary:${NC}"
echo -e "  SoW ID:       $SOW_ID"
echo -e "  Dev-docs:     /dev/completed/$DIR_NAME"
echo -e "  Worktree:     $(if [[ "$KEEP_WORKTREE" == true ]]; then echo "Kept"; else echo "Removed"; fi)"
echo -e "  Status:       ✅ COMPLETED"
echo -e "  Completed:    $(date +%Y-%m-%d)"
echo ""

if [[ "$AUTO_MERGE" != true ]] && [[ -n "$BRANCH_NAME" ]]; then
    echo -e "${YELLOW}Don't forget to merge your branch:${NC}"
    echo -e "  ${BLUE}git merge --no-ff $BRANCH_NAME${NC}"
    echo ""
fi

echo -e "${YELLOW}After 30 days, this SoW will be auto-archived${NC}"
echo -e "  Run: ${BLUE}./scripts/archive-old-sows.sh${NC}"
echo ""
