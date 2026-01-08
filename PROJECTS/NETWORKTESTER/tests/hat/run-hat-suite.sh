#!/bin/bash
# run-hat-suite.sh - Hardware Acceptance Test Suite Runner
# Runs all HAT tests in sequence and reports overall results
#
# Usage: ./run-hat-suite.sh [--skip-agent] [--verbose]
#
# Options:
#   --skip-agent    Skip tests that require Agent Pi (HAT-005, HAT-006)
#   --verbose       Show detailed output from each test
#
# Exit codes:
#   0 - All critical tests passed
#   1 - One or more critical tests failed

set -e

# Parse arguments
SKIP_AGENT=false
VERBOSE=false

for arg in "$@"; do
    case $arg in
        --skip-agent)
            SKIP_AGENT=true
            ;;
        --verbose)
            VERBOSE=true
            ;;
        --help|-h)
            echo "Usage: $0 [--skip-agent] [--verbose]"
            echo ""
            echo "Options:"
            echo "  --skip-agent    Skip tests that require Agent Pi"
            echo "  --verbose       Show detailed output"
            exit 0
            ;;
    esac
done

# Determine script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Output formatting
BOLD="\033[1m"
RED="\033[31m"
GREEN="\033[32m"
YELLOW="\033[33m"
RESET="\033[0m"

echo ""
echo -e "${BOLD}========================================"
echo "  HARDWARE ACCEPTANCE TEST SUITE"
echo "  $(date '+%Y-%m-%d %H:%M:%S')"
echo -e "========================================${RESET}"
echo ""

# Test definitions: name, script, requires_agent
declare -a TESTS=(
    "HAT-001:hat-001.sh:false"
    "HAT-002:hat-002.sh:false"
    "HAT-003:hat-003.sh:false"
    "HAT-004:hat-004.sh:false"
    "HAT-005:hat-005.sh:true"
    "HAT-006:hat-006.sh:true"
)

PASSED=0
FAILED=0
SKIPPED=0
WARNED=0

for test_def in "${TESTS[@]}"; do
    IFS=':' read -r test_name test_script requires_agent <<< "$test_def"
    script_path="${SCRIPT_DIR}/${test_script}"

    # Skip agent tests if requested
    if [ "$requires_agent" == "true" ] && [ "$SKIP_AGENT" == "true" ]; then
        echo -e "${YELLOW}[SKIP]${RESET} $test_name - Skipped (--skip-agent)"
        ((SKIPPED++))
        continue
    fi

    # Check script exists and is executable
    if [ ! -x "$script_path" ]; then
        if [ -f "$script_path" ]; then
            chmod +x "$script_path"
        else
            echo -e "${RED}[SKIP]${RESET} $test_name - Script not found: $script_path"
            ((SKIPPED++))
            continue
        fi
    fi

    echo -e "${BOLD}>>> Running $test_name...${RESET}"

    # Run test and capture output
    if [ "$VERBOSE" == "true" ]; then
        "$script_path" && result=0 || result=$?
        if [ $result -eq 0 ]; then
            echo -e "${GREEN}[PASS]${RESET} $test_name"
            ((PASSED++))
        elif [ $result -eq 2 ]; then
            echo -e "${YELLOW}[SKIP]${RESET} $test_name - Requires root privileges"
            ((SKIPPED++))
        else
            echo -e "${RED}[FAIL]${RESET} $test_name (exit code: $result)"
            ((FAILED++))
        fi
    else
        # Capture output for non-verbose mode
        output=$("$script_path" 2>&1) && result=0 || result=$?

        if [ $result -eq 0 ]; then
            # Check for warnings in output
            if echo "$output" | grep -q "\[WARN\]"; then
                echo -e "${YELLOW}[WARN]${RESET} $test_name - Completed with warnings"
                ((WARNED++))
            else
                echo -e "${GREEN}[PASS]${RESET} $test_name"
            fi
            ((PASSED++))
        elif [ $result -eq 2 ]; then
            echo -e "${YELLOW}[SKIP]${RESET} $test_name - Requires root privileges"
            ((SKIPPED++))
        else
            echo -e "${RED}[FAIL]${RESET} $test_name"
            echo "--- Output ---"
            echo "$output"
            echo "--------------"
            ((FAILED++))
        fi
    fi

    echo ""
done

# Summary
echo -e "${BOLD}========================================"
echo "  SUMMARY"
echo -e "========================================${RESET}"
echo -e "  ${GREEN}Passed:${RESET}  $PASSED"
echo -e "  ${RED}Failed:${RESET}  $FAILED"
echo -e "  ${YELLOW}Skipped:${RESET} $SKIPPED"
if [ "$WARNED" -gt 0 ]; then
    echo -e "  ${YELLOW}Warnings:${RESET} $WARNED"
fi
echo ""

# Determine overall result
if [ "$FAILED" -eq 0 ]; then
    echo -e "  ${GREEN}${BOLD}RESULT: ALL TESTS PASSED${RESET}"
    if [ "$WARNED" -gt 0 ]; then
        echo -e "  ${YELLOW}(with $WARNED warning(s) - review recommended)${RESET}"
    fi
    exit 0
else
    echo -e "  ${RED}${BOLD}RESULT: $FAILED TEST(S) FAILED${RESET}"
    echo ""
    echo "  Review failed tests before deployment."
    exit 1
fi
