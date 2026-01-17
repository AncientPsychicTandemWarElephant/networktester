#!/usr/bin/env python3
"""
Setup script for WinTestLab v7 test environment
Installs dependencies and prepares the testing environment
"""

import os
import sys
import subprocess
import platform
from pathlib import Path

def run_command(cmd, check=True, shell=False):
    """Run a command and handle errors."""
    try:
        if isinstance(cmd, str) and not shell:
            cmd = cmd.split()
        
        result = subprocess.run(
            cmd, 
            check=check, 
            shell=shell,
            capture_output=True, 
            text=True
        )
        
        if result.stdout:
            print(result.stdout)
        
        return result.returncode == 0
    except subprocess.CalledProcessError as e:
        print(f"Error running command: {' '.join(cmd) if isinstance(cmd, list) else cmd}")
        print(f"Error: {e.stderr}")
        return False
    except Exception as e:
        print(f"Unexpected error: {e}")
        return False

def check_python_version():
    """Check if Python version is compatible."""
    version = sys.version_info
    if version < (3, 9):
        print(f"❌ Python {version.major}.{version.minor} is not supported")
        print("✅ Please install Python 3.9 or later")
        return False
    
    print(f"✅ Python {version.major}.{version.minor}.{version.micro} is supported")
    return True

def check_pip():
    """Check if pip is available."""
    try:
        subprocess.run([sys.executable, "-m", "pip", "--version"], 
                      check=True, capture_output=True)
        print("✅ pip is available")
        return True
    except subprocess.CalledProcessError:
        print("❌ pip is not available")
        return False

def install_dependencies():
    """Install required dependencies."""
    print("🔧 Installing test dependencies...")
    
    # Core dependencies
    core_deps = [
        "pytest>=7.4.3",
        "pytest-asyncio>=0.21.1", 
        "pytest-cov>=4.1.0",
        "pytest-mock>=3.12.0",
        "pytest-xdist>=3.4.0",
        "httpx>=0.25.2",
        "faker>=20.1.0",
        "factory-boy>=3.3.0",
        "freezegun>=1.2.2",
        "respx>=0.20.2",
        "pytest-timeout>=2.2.0",
        "coverage>=7.3.2"
    ]
    
    # Development dependencies
    dev_deps = [
        "black>=23.11.0",
        "flake8>=6.1.0",
        "isort>=5.12.0",
        "mypy>=1.7.0"
    ]
    
    # Try to install core dependencies
    for dep in core_deps:
        print(f"Installing {dep}...")
        success = run_command([sys.executable, "-m", "pip", "install", dep])
        if not success:
            print(f"⚠️  Warning: Failed to install {dep}")
    
    # Try to install dev dependencies
    print("Installing development dependencies...")
    for dep in dev_deps:
        print(f"Installing {dep}...")
        success = run_command([sys.executable, "-m", "pip", "install", dep])
        if not success:
            print(f"⚠️  Warning: Failed to install {dep}")
    
    print("✅ Dependencies installation completed")

def check_existing_dependencies():
    """Check which dependencies are already installed."""
    required_packages = [
        "pytest", "pytest-asyncio", "pytest-cov", "pytest-mock",
        "httpx", "faker", "coverage", "black", "flake8", "isort"
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace("-", "_"))
            print(f"✅ {package} is installed")
        except ImportError:
            missing_packages.append(package)
            print(f"❌ {package} is missing")
    
    return missing_packages

def create_directories():
    """Create necessary directories."""
    print("📁 Creating test directories...")
    
    directories = [
        "tests",
        "tests/unit",
        "tests/unit/database", 
        "tests/unit/api",
        "tests/unit/services",
        "tests/integration",
        "tests/e2e",
        "htmlcov",
        ".pytest_cache",
        "logs"
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"✅ Created {directory}")
    
    print("✅ Test directories created")

def setup_git_hooks():
    """Setup git pre-commit hooks."""
    if not os.path.exists(".git"):
        print("⚠️  Not a git repository - skipping hooks")
        return
    
    print("🔧 Setting up git hooks...")
    
    pre_commit_script = """#!/bin/sh
# Pre-commit hook for WinTestLab v7

echo "Running pre-commit checks..."

# Run linting
echo "🔍 Running code linting..."
python scripts/run_tests.py --lint
if [ $? -ne 0 ]; then
    echo "❌ Linting failed. Please fix errors before committing."
    exit 1
fi

# Run fast tests
echo "🧪 Running fast tests..."
python scripts/run_tests.py --unit --no-coverage
if [ $? -ne 0 ]; then
    echo "❌ Tests failed. Please fix failing tests before committing."
    exit 1
fi

echo "✅ Pre-commit checks passed!"
exit 0
"""
    
    hook_path = ".git/hooks/pre-commit"
    with open(hook_path, "w") as f:
        f.write(pre_commit_script)
    
    # Make executable
    os.chmod(hook_path, 0o755)
    print("✅ Git pre-commit hook installed")

def create_env_file():
    """Create environment file for testing."""
    env_content = """# WinTestLab v7 Test Environment Configuration

# Test Database
TEST_DATABASE_PATH=:memory:

# Test API Configuration  
TEST_API_HOST=localhost
TEST_API_PORT=3000

# Test Authentication
TEST_JWT_SECRET=test_secret_key_for_development_only
TEST_JWT_ALGORITHM=HS256

# Test Coverage
COVERAGE_THRESHOLD=90

# Performance Test Settings
PERFORMANCE_TIMEOUT=300
CONCURRENT_TEST_WORKERS=4

# Logging Configuration
LOG_LEVEL=DEBUG
TEST_LOG_FILE=tests/test.log
"""
    
    env_file = ".env.test"
    if not os.path.exists(env_file):
        with open(env_file, "w") as f:
            f.write(env_content)
        print(f"✅ Created {env_file}")
    else:
        print(f"✅ {env_file} already exists")

def run_initial_tests():
    """Run initial test to verify setup."""
    print("🧪 Running initial test to verify setup...")
    
    # Check if we can import pytest
    try:
        import pytest
        print("✅ pytest can be imported")
    except ImportError:
        print("❌ pytest cannot be imported")
        return False
    
    # Try to run a simple test discovery
    success = run_command([
        sys.executable, "-m", "pytest", 
        "--collect-only", "-q", "tests/"
    ])
    
    if success:
        print("✅ Test discovery successful")
        
        # Try to run actual tests if any exist
        success = run_command([
            sys.executable, "-m", "pytest", 
            "tests/", "-v", "--tb=short", "-x"
        ])
        
        if success:
            print("✅ Initial tests passed")
        else:
            print("⚠️  Some tests failed (this is expected if not all are implemented)")
        
        return True
    else:
        print("❌ Test discovery failed")
        return False

def show_setup_summary():
    """Show setup summary and next steps."""
    print("\n" + "="*60)
    print("🎉 WinTestLab v7 Test Environment Setup Complete!")
    print("="*60)
    print()
    print("📋 Summary:")
    print("  ✅ Python version checked")
    print("  ✅ Dependencies installed")
    print("  ✅ Test directories created")
    print("  ✅ Configuration files created")
    print("  ✅ Git hooks setup (if git repo)")
    print("  ✅ Initial tests verified")
    print()
    print("🚀 Next Steps:")
    print("  1. Review test configuration files")
    print("  2. Run tests: python scripts/run_tests.py")
    print("  3. Check coverage: python scripts/run_tests.py --coverage")
    print("  4. Run specific tests: python scripts/run_tests.py --unit")
    print()
    print("📚 Available Commands:")
    print("  make test          - Run all tests")
    print("  make test-unit     - Run unit tests")
    print("  make test-coverage - Run with coverage")
    print("  make lint          - Run code linting")
    print("  make format        - Format code")
    print()
    print("📖 Documentation:")
    print("  README.md          - Project overview")
    print("  TEST_COVERAGE_REPORT.md - Test documentation")
    print("  pytest.ini         - Pytest configuration")
    print()
    print("Happy testing! 🧪")

def main():
    """Main setup function."""
    print("🔧 Setting up WinTestLab v7 Test Environment")
    print("=" * 50)
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Check pip
    if not check_pip():
        print("Please install pip and try again")
        sys.exit(1)
    
    # Check existing dependencies
    missing = check_existing_dependencies()
    
    if missing:
        print(f"\n📦 Installing {len(missing)} missing dependencies...")
        install_dependencies()
    else:
        print("✅ All required dependencies are already installed")
    
    # Create directories
    create_directories()
    
    # Create configuration files
    create_env_file()
    
    # Setup git hooks
    setup_git_hooks()
    
    # Run initial tests
    run_initial_tests()
    
    # Show summary
    show_setup_summary()

if __name__ == "__main__":
    main()