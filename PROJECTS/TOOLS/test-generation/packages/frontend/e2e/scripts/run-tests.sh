#!/bin/bash

###############################################################################
# FMEASTUDIO E2E Test Runner
# Comprehensive test execution script with reporting and error handling
###############################################################################

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Test configuration
BACKEND_URL="http://localhost:8001"
FRONTEND_URL="http://localhost:4001"
MAX_RETRIES=3
RETRY_DELAY=5

###############################################################################
# Helper Functions
###############################################################################

print_header() {
    echo -e "\n${BLUE}═══════════════════════════════════════════════════════════════${NC}"
    echo -e "${BLUE}  $1${NC}"
    echo -e "${BLUE}═══════════════════════════════════════════════════════════════${NC}\n"
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ $1${NC}"
}

check_service() {
    local url=$1
    local name=$2
    local retries=0

    while [ $retries -lt $MAX_RETRIES ]; do
        if curl -s --connect-timeout 5 "$url" > /dev/null 2>&1; then
            print_success "$name is running at $url"
            return 0
        fi

        retries=$((retries + 1))
        if [ $retries -lt $MAX_RETRIES ]; then
            print_warning "$name not ready, retrying in ${RETRY_DELAY}s... (attempt $retries/$MAX_RETRIES)"
            sleep $RETRY_DELAY
        fi
    done

    print_error "$name is not running at $url"
    return 1
}

###############################################################################
# Pre-flight Checks
###############################################################################

preflight_checks() {
    print_header "Pre-flight Checks"

    # Check Node.js
    if command -v node > /dev/null 2>&1; then
        NODE_VERSION=$(node --version)
        print_success "Node.js: $NODE_VERSION"
    else
        print_error "Node.js not found"
        exit 1
    fi

    # Check npm
    if command -v npm > /dev/null 2>&1; then
        NPM_VERSION=$(npm --version)
        print_success "npm: $NPM_VERSION"
    else
        print_error "npm not found"
        exit 1
    fi

    # Check Playwright
    if [ -d "../../node_modules/@playwright/test" ]; then
        print_success "Playwright is installed"
    else
        print_warning "Playwright not found, installing..."
        npm install -D @playwright/test
        npx playwright install
    fi

    # Check backend
    check_service "$BACKEND_URL/api/health" "Backend API" || {
        print_warning "Backend not running. Please start it with: npm run dev:backend"
        exit 1
    }

    # Check frontend
    check_service "$FRONTEND_URL" "Frontend App" || {
        print_warning "Frontend not running. Please start it with: npm run dev:frontend"
        exit 1
    }

    print_success "All pre-flight checks passed!"
}

###############################################################################
# Test Execution
###############################################################################

run_all_tests() {
    print_header "Running All Tests (94 scenarios)"

    npx playwright test \
        --reporter=list,html,json,junit \
        "$@"

    local exit_code=$?

    if [ $exit_code -eq 0 ]; then
        print_success "All tests passed!"
    else
        print_error "Some tests failed (exit code: $exit_code)"
    fi

    return $exit_code
}

run_feature_tests() {
    local feature=$1
    print_header "Running Feature: $feature"

    npx playwright test "$feature" \
        --reporter=list,html \
        "$@"

    local exit_code=$?

    if [ $exit_code -eq 0 ]; then
        print_success "Feature tests passed!"
    else
        print_error "Feature tests failed (exit code: $exit_code)"
    fi

    return $exit_code
}

run_specific_test() {
    local test_pattern=$1
    print_header "Running Test: $test_pattern"

    npx playwright test -g "$test_pattern" \
        --reporter=list \
        "$@"

    local exit_code=$?

    if [ $exit_code -eq 0 ]; then
        print_success "Test passed!"
    else
        print_error "Test failed (exit code: $exit_code)"
    fi

    return $exit_code
}

###############################################################################
# Report Generation
###############################################################################

generate_report() {
    print_header "Generating Test Reports"

    if [ -f "playwright-report/index.html" ]; then
        print_success "HTML report generated: playwright-report/index.html"
        print_info "View report: npx playwright show-report"
    fi

    if [ -f "test-results.json" ]; then
        print_success "JSON report generated: test-results.json"

        # Parse JSON for summary
        if command -v jq > /dev/null 2>&1; then
            local total=$(jq '.suites | length' test-results.json 2>/dev/null || echo "N/A")
            print_info "Total test suites: $total"
        fi
    fi

    if [ -f "test-results.xml" ]; then
        print_success "JUnit report generated: test-results.xml"
    fi
}

###############################################################################
# Cleanup
###############################################################################

cleanup_test_data() {
    print_header "Cleaning Up Test Data"

    # Call cleanup API endpoint
    if curl -X POST -s "$BACKEND_URL/api/reset-database" > /dev/null 2>&1; then
        print_success "Test data cleaned up"
    else
        print_warning "Could not clean up test data automatically"
    fi
}

###############################################################################
# Main Script
###############################################################################

show_usage() {
    cat << EOF
FMEASTUDIO E2E Test Runner

Usage: $0 [command] [options]

Commands:
    all                 Run all 94 test scenarios
    feature <name>      Run specific feature tests
                        Options:
                          01-database-schema-foundation (22 scenarios)
                          02-state-based-risk-assessment (19 scenarios)
                          03-operational-user-stories (17 scenarios)
                          04-component-hierarchy-system (20 scenarios)
                          05-risk-assessment-dashboard (16 scenarios)
    test <pattern>      Run specific test by pattern (e.g., "DSF--S001")
    preflight           Run pre-flight checks only
    report              Show test report
    cleanup             Clean up test data
    help                Show this help message

Options:
    --headed            Run tests in headed mode (see browser)
    --debug             Run tests in debug mode
    --ui                Run tests in UI mode
    --workers=N         Number of parallel workers (default: 1)

Examples:
    $0 all                                    # Run all tests
    $0 feature 01-database-schema-foundation  # Run feature 1
    $0 test "DSF--S001"                      # Run specific test
    $0 all --headed                          # Run all tests with visible browser
    $0 all --ui                              # Run all tests in UI mode

EOF
}

main() {
    case "${1:-all}" in
        all)
            shift
            preflight_checks
            run_all_tests "$@"
            generate_report
            ;;
        feature)
            if [ -z "$2" ]; then
                print_error "Feature name required"
                show_usage
                exit 1
            fi
            shift 2
            preflight_checks
            run_feature_tests "$@"
            generate_report
            ;;
        test)
            if [ -z "$2" ]; then
                print_error "Test pattern required"
                show_usage
                exit 1
            fi
            shift 2
            preflight_checks
            run_specific_test "$@"
            ;;
        preflight)
            preflight_checks
            ;;
        report)
            npx playwright show-report
            ;;
        cleanup)
            cleanup_test_data
            ;;
        help|--help|-h)
            show_usage
            ;;
        *)
            print_error "Unknown command: $1"
            show_usage
            exit 1
            ;;
    esac
}

# Execute main function
main "$@"
