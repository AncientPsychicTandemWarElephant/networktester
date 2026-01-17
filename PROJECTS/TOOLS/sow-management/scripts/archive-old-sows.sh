#!/bin/bash

# archive-old-sows.sh - Archive old completed SoWs
# Usage: ./scripts/archive-old-sows.sh [--days N] [--dry-run]

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Default values
ARCHIVE_DAYS=30
DRY_RUN=false
PROJECT_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"

# Help message
show_help() {
    cat << EOF
Usage: ./scripts/archive-old-sows.sh [OPTIONS]

Archive completed SoWs older than N days.

This script:
  1. Finds SoWs in /dev/completed/ older than N days
  2. Determines phase from SoW number
  3. Moves to /dev/archive/phase-X/
  4. Updates SOW_INDEX.md status to ARCHIVED

Options:
  --days N                Archive after N days (default: 30)
  --dry-run               Show what would be archived without doing it
  -h, --help              Show this help message

Examples:
  ./scripts/archive-old-sows.sh
  ./scripts/archive-old-sows.sh --days 60
  ./scripts/archive-old-sows.sh --dry-run

EOF
}

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -h|--help)
            show_help
            exit 0
            ;;
        --days)
            ARCHIVE_DAYS="$2"
            shift 2
            ;;
        --dry-run)
            DRY_RUN=true
            shift
            ;;
        *)
            echo -e "${RED}Error: Unknown argument '$1'${NC}"
            show_help
            exit 1
            ;;
    esac
done

echo -e "${BLUE}=== Archiving Old SoWs ===${NC}\n"
echo -e "Archive threshold: ${YELLOW}$ARCHIVE_DAYS days${NC}"
if [[ "$DRY_RUN" == true ]]; then
    echo -e "Mode: ${YELLOW}DRY RUN (no changes will be made)${NC}"
fi
echo ""

# Find completed SoWs
COMPLETED_DIR="$PROJECT_ROOT/dev/completed"
if [[ ! -d "$COMPLETED_DIR" ]]; then
    echo -e "${YELLOW}No /dev/completed/ directory found${NC}"
    exit 0
fi

# Get current timestamp
CURRENT_TIME=$(date +%s)
ARCHIVE_THRESHOLD=$((CURRENT_TIME - (ARCHIVE_DAYS * 86400)))

# Count SoWs
ARCHIVED_COUNT=0
SKIPPED_COUNT=0

# Iterate through completed SoWs
for SOW_DIR in "$COMPLETED_DIR"/*; do
    if [[ ! -d "$SOW_DIR" ]]; then
        continue
    fi

    DIR_NAME=$(basename "$SOW_DIR")

    # Extract SoW ID from directory name (sow-NNN-*)
    if [[ "$DIR_NAME" =~ ^(sow-[0-9]{3}) ]]; then
        SOW_ID="${BASH_REMATCH[1]}"
    else
        echo -e "${YELLOW}⚠ Skipping non-SoW directory: $DIR_NAME${NC}"
        SKIPPED_COUNT=$((SKIPPED_COUNT + 1))
        continue
    fi

    # Get completion date from SOW_INDEX.md
    SOW_INDEX="$PROJECT_ROOT/docs/sow/SOW_INDEX.md"
    COMPLETION_DATE=""

    if [[ -f "$SOW_INDEX" ]]; then
        # Extract completion date (last column)
        SOW_LINE=$(grep "| $SOW_ID " "$SOW_INDEX" || echo "")
        if [[ -n "$SOW_LINE" ]]; then
            # Get last field (completion date)
            COMPLETION_DATE=$(echo "$SOW_LINE" | awk -F'|' '{print $NF}' | xargs)
        fi
    fi

    # If no completion date in index, use directory modification time
    if [[ -z "$COMPLETION_DATE" ]] || [[ "$COMPLETION_DATE" == "-" ]]; then
        # Use directory modification time as fallback
        if [[ "$OSTYPE" == "darwin"* ]]; then
            # macOS
            DIR_MTIME=$(stat -f %m "$SOW_DIR")
        else
            # Linux
            DIR_MTIME=$(stat -c %Y "$SOW_DIR")
        fi
    else
        # Convert YYYY-MM-DD to timestamp
        DIR_MTIME=$(date -d "$COMPLETION_DATE" +%s 2>/dev/null || date -j -f "%Y-%m-%d" "$COMPLETION_DATE" +%s 2>/dev/null || echo "0")
    fi

    # Check if old enough to archive
    if [[ $DIR_MTIME -eq 0 ]] || [[ $DIR_MTIME -gt $ARCHIVE_THRESHOLD ]]; then
        DAYS_OLD=$(((CURRENT_TIME - DIR_MTIME) / 86400))
        echo -e "${BLUE}$SOW_ID${NC} - $DIR_NAME (${DAYS_OLD} days old) - ${YELLOW}TOO RECENT${NC}"
        SKIPPED_COUNT=$((SKIPPED_COUNT + 1))
        continue
    fi

    # Extract SoW number to determine phase
    SOW_NUM=$(echo "$SOW_ID" | sed 's/sow-//')
    PHASE=""

    if [[ $SOW_NUM -le 10 ]]; then
        PHASE="phase-1-to-7"
    elif [[ $SOW_NUM -le 40 ]]; then
        PHASE="phase-8-to-11"
    elif [[ $SOW_NUM -le 80 ]]; then
        PHASE="phase-12-to-13"
    elif [[ $SOW_NUM -le 110 ]]; then
        PHASE="phase-13s"
    elif [[ $SOW_NUM -le 200 ]]; then
        PHASE="phase-14"
    else
        PHASE="phase-15-plus"
    fi

    # Calculate days old
    DAYS_OLD=$(((CURRENT_TIME - DIR_MTIME) / 86400))

    echo -e "${BLUE}$SOW_ID${NC} - $DIR_NAME (${DAYS_OLD} days old) → ${GREEN}$PHASE${NC}"

    if [[ "$DRY_RUN" == false ]]; then
        # Create archive directory
        ARCHIVE_DIR="$PROJECT_ROOT/dev/archive/$PHASE"
        mkdir -p "$ARCHIVE_DIR"

        # Move to archive
        if [[ -d "$ARCHIVE_DIR/$DIR_NAME" ]]; then
            echo -e "  ${YELLOW}⚠ Already exists in archive - removing old version${NC}"
            rm -rf "$ARCHIVE_DIR/$DIR_NAME"
        fi

        mv "$SOW_DIR" "$ARCHIVE_DIR/"
        echo -e "  ${GREEN}✓ Moved to /dev/archive/$PHASE/${NC}"

        # Update SOW_INDEX.md
        if [[ -f "$SOW_INDEX" ]]; then
            if [[ "$OSTYPE" == "darwin"* ]]; then
                # macOS
                sed -i '' "s/| $SOW_ID | \(.*\) | \(.*\) | [^|]* |/| $SOW_ID | \1 | \2 | 📦 Archived |/" "$SOW_INDEX"
            else
                # Linux
                sed -i "s/| $SOW_ID | \(.*\) | \(.*\) | [^|]* |/| $SOW_ID | \1 | \2 | 📦 Archived |/" "$SOW_INDEX"
            fi
            echo -e "  ${GREEN}✓ SOW_INDEX.md updated${NC}"
        fi

        ARCHIVED_COUNT=$((ARCHIVED_COUNT + 1))
    else
        echo -e "  ${YELLOW}[DRY RUN] Would move to /dev/archive/$PHASE/${NC}"
        ARCHIVED_COUNT=$((ARCHIVED_COUNT + 1))
    fi

    echo ""
done

# Summary
echo -e "${GREEN}=== Archival Complete ===${NC}\n"
echo -e "${YELLOW}Summary:${NC}"
echo -e "  Archived:  $ARCHIVED_COUNT SoWs"
echo -e "  Skipped:   $SKIPPED_COUNT SoWs"
echo -e "  Threshold: $ARCHIVE_DAYS days"

if [[ "$DRY_RUN" == true ]]; then
    echo ""
    echo -e "${YELLOW}This was a dry run. No changes were made.${NC}"
    echo -e "Run without --dry-run to actually archive SoWs."
fi

echo ""
