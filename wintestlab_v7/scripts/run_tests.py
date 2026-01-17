#!/usr/bin/env python3
"""
Test runner script for WinTestLab v7
Provides convenient test execution with various options
"""

import sys
import subprocess
import argparse
import os
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def run_command(cmd, cwd=None):
    """Run a command and return the result."""
    print(f"Running: {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=cwd or project_root, capture_output=True, text=True)
    if result.stdout:
        print(result.stdout)
    if result.stderr:
        print(result.stderr, file=sys.stderr)
    return result.returncode == 0

def run_unit_tests(coverage=True, verbose=False):
    """Run unit tests."""
    cmd = ["python", "-m", "pytest", "tests/unit/"]
    
    if coverage:
        cmd.extend(["--cov=src", "--cov-report=html", "--cov-report=term-missing"])
    
    if verbose:
        cmd.append("-v")
    
    cmd.extend(["-m", "unit"])
    
    print("🧪 Running unit tests...")
    return run_command(cmd)

def run_integration_tests(verbose=False):
    """Run integration tests."""
    cmd = ["python", "-m", "pytest", "tests/integration/"]
    
    if verbose:
        cmd.append("-v")
    
    cmd.extend(["-m", "integration"])
    
    print("🔗 Running integration tests...")
    return run_command(cmd)

def run_database_tests(coverage=False, verbose=False):
    """Run database-specific tests."""
    cmd = ["python", "-m", "pytest", "tests/"]
    
    if coverage:
        cmd.extend(["--cov=src/database", "--cov-report=html", "--cov-report=term-missing"])
    
    if verbose:
        cmd.append("-v")
    
    cmd.extend(["-m", "database"])
    
    print("💾 Running database tests...")
    return run_command(cmd)

def run_api_tests(coverage=False, verbose=False):
    """Run API-specific tests."""
    cmd = ["python", "-m", "pytest", "tests/"]
    
    if coverage:
        cmd.extend(["--cov=src/api", "--cov-report=html", "--cov-report=term-missing"])
    
    if verbose:
        cmd.append("-v")
    
    cmd.extend(["-m", "api"])
    
    print("🌐 Running API tests...")
    return run_command(cmd)

def run_auth_tests(verbose=False):
    """Run authentication tests."""
    cmd = ["python", "-m", "pytest", "tests/"]
    
    if verbose:
        cmd.append("-v")
    
    cmd.extend(["-m", "auth"])
    
    print("🔐 Running authentication tests...")
    return run_command(cmd)

def run_slow_tests(verbose=False):
    """Run slow/performance tests."""
    cmd = ["python", "-m", "pytest", "tests/"]
    
    if verbose:
        cmd.append("-v")
    
    cmd.extend(["-m", "slow", "--timeout=300"])
    
    print("🐌 Running slow/performance tests...")
    return run_command(cmd)

def run_all_tests(coverage=True, verbose=False, skip_slow=False):
    """Run all tests."""
    cmd = ["python", "-m", "pytest", "tests/"]
    
    if coverage:
        cmd.extend(["--cov=src", "--cov-report=html", "--cov-report=term-missing", "--cov-report=xml"])
    
    if verbose:
        cmd.append("-v")
    
    if skip_slow:
        cmd.extend(["-m", "not slow"])
    
    print("🚀 Running all tests...")
    return run_command(cmd)

def run_specific_test_file(file_path, verbose=False):
    """Run tests from a specific file."""
    cmd = ["python", "-m", "pytest", file_path]
    
    if verbose:
        cmd.append("-v")
    
    print(f"📄 Running tests from {file_path}...")
    return run_command(cmd)

def run_parallel_tests(workers=4, coverage=False, verbose=False):
    """Run tests in parallel."""
    cmd = ["python", "-m", "pytest", "tests/", "-n", str(workers)]
    
    if coverage:
        cmd.extend(["--cov=src", "--cov-report=html", "--cov-report=term-missing"])
    
    if verbose:
        cmd.append("-v")
    
    print(f"⚡ Running tests in parallel with {workers} workers...")
    return run_command(cmd)

def generate_coverage_report():
    """Generate coverage report."""
    print("📊 Generating coverage report...")
    
    # Generate HTML report
    html_success = run_command(["python", "-m", "coverage", "html"])
    
    # Generate XML report (for CI/CD)
    xml_success = run_command(["python", "-m", "coverage", "xml"])
    
    if html_success:
        print("✅ HTML coverage report generated in htmlcov/")
    
    if xml_success:
        print("✅ XML coverage report generated as coverage.xml")
    
    return html_success and xml_success

def lint_code():
    """Run code linting."""
    print("🔍 Running code linting...")
    
    # Run flake8
    flake8_success = run_command(["python", "-m", "flake8", "src/", "tests/"])
    
    # Run black (dry run)
    black_success = run_command(["python", "-m", "black", "--check", "src/", "tests/"])
    
    # Run isort (dry run)
    isort_success = run_command(["python", "-m", "isort", "--check-only", "src/", "tests/"])
    
    return flake8_success and black_success and isort_success

def format_code():
    """Format code using black and isort."""
    print("🎨 Formatting code...")
    
    # Run black
    black_success = run_command(["python", "-m", "black", "src/", "tests/"])
    
    # Run isort
    isort_success = run_command(["python", "-m", "isort", "src/", "tests/"])
    
    if black_success and isort_success:
        print("✅ Code formatting completed")
    
    return black_success and isort_success

def check_dependencies():
    """Check if test dependencies are installed."""
    print("🔧 Checking test dependencies...")
    
    required_packages = [
        "pytest", "pytest-asyncio", "pytest-cov", "pytest-mock", 
        "httpx", "faker", "factory-boy", "coverage"
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace("-", "_"))
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print(f"❌ Missing packages: {', '.join(missing_packages)}")
        print("Install with: pip install " + " ".join(missing_packages))
        return False
    
    print("✅ All test dependencies are installed")
    return True

def main():
    """Main function."""
    parser = argparse.ArgumentParser(description="WinTestLab v7 Test Runner")
    
    parser.add_argument("--unit", action="store_true", help="Run unit tests only")
    parser.add_argument("--integration", action="store_true", help="Run integration tests only")
    parser.add_argument("--database", action="store_true", help="Run database tests only")
    parser.add_argument("--api", action="store_true", help="Run API tests only")
    parser.add_argument("--auth", action="store_true", help="Run authentication tests only")
    parser.add_argument("--slow", action="store_true", help="Run slow/performance tests only")
    parser.add_argument("--file", type=str, help="Run specific test file")
    parser.add_argument("--parallel", type=int, default=0, help="Run tests in parallel (specify worker count)")
    
    parser.add_argument("--no-coverage", action="store_true", help="Skip coverage reporting")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument("--skip-slow", action="store_true", help="Skip slow tests")
    
    parser.add_argument("--lint", action="store_true", help="Run code linting")
    parser.add_argument("--format", action="store_true", help="Format code")
    parser.add_argument("--coverage-report", action="store_true", help="Generate coverage report only")
    parser.add_argument("--check-deps", action="store_true", help="Check dependencies")
    
    args = parser.parse_args()
    
    # Check dependencies first
    if args.check_deps or not any([
        args.unit, args.integration, args.database, args.api, args.auth, 
        args.slow, args.file, args.parallel, args.lint, args.format, args.coverage_report
    ]):
        if not check_dependencies():
            return 1
    
    success = True
    
    # Handle specific actions
    if args.lint:
        success = lint_code()
    elif args.format:
        success = format_code()
    elif args.coverage_report:
        success = generate_coverage_report()
    elif args.file:
        success = run_specific_test_file(args.file, args.verbose)
    elif args.parallel > 0:
        success = run_parallel_tests(args.parallel, not args.no_coverage, args.verbose)
    elif args.unit:
        success = run_unit_tests(not args.no_coverage, args.verbose)
    elif args.integration:
        success = run_integration_tests(args.verbose)
    elif args.database:
        success = run_database_tests(not args.no_coverage, args.verbose)
    elif args.api:
        success = run_api_tests(not args.no_coverage, args.verbose)
    elif args.auth:
        success = run_auth_tests(args.verbose)
    elif args.slow:
        success = run_slow_tests(args.verbose)
    else:
        # Run all tests by default
        success = run_all_tests(not args.no_coverage, args.verbose, args.skip_slow)
    
    if success:
        print("✅ All tests passed!")
        return 0
    else:
        print("❌ Some tests failed!")
        return 1

if __name__ == "__main__":
    sys.exit(main())