#!/bin/bash

# WinTestLab v7 - Infrastructure Setup Verification Script
# This script verifies that all infrastructure components are properly configured

set -e

echo "🔍 WinTestLab v7 Infrastructure Verification"
echo "=========================================="
echo

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Verification results
PASSED=0
FAILED=0

verify_file() {
    local file_path="$1"
    local description="$2"
    
    if [ -f "$file_path" ]; then
        echo -e "${GREEN}✓${NC} $description"
        ((PASSED++))
        return 0
    else
        echo -e "${RED}✗${NC} $description (missing: $file_path)"
        ((FAILED++))
        return 1
    fi
}

verify_directory() {
    local dir_path="$1"
    local description="$2"
    
    if [ -d "$dir_path" ]; then
        echo -e "${GREEN}✓${NC} $description"
        ((PASSED++))
        return 0
    else
        echo -e "${RED}✗${NC} $description (missing: $dir_path)"
        ((FAILED++))
        return 1
    fi
}

echo -e "${BLUE}Docker Configuration:${NC}"
verify_file "docker-compose.yml" "Docker Compose configuration"
verify_file "backend/Dockerfile" "Backend Dockerfile"
verify_file ".env.example" "Environment configuration template"
echo

echo -e "${BLUE}Development Automation:${NC}"
verify_file "Makefile" "Development automation (50+ commands)"
verify_file ".pre-commit-config.yaml" "Pre-commit hooks configuration"
verify_file "backend/requirements-dev.txt" "Development dependencies"
echo

echo -e "${BLUE}CI/CD Pipeline:${NC}"
verify_directory ".github/workflows" "GitHub Actions directory"
verify_file ".github/workflows/test.yml" "Complete CI/CD pipeline"
echo

echo -e "${BLUE}Infrastructure Configuration:${NC}"
verify_directory "infrastructure" "Infrastructure configuration directory"
verify_file "infrastructure/prometheus/prometheus.yml" "Prometheus monitoring config"
verify_file "infrastructure/grafana/datasources/prometheus.yml" "Grafana datasource config"
verify_file "infrastructure/nginx/nginx.conf" "Nginx reverse proxy config"
verify_file "infrastructure/nginx/conf.d/wintestlab.conf" "Nginx server configuration"
echo

echo -e "${BLUE}Database Configuration:${NC}"
verify_directory "database/migrations" "Database migrations directory"
verify_file "database/migrations/001_add_foreign_keys.sql" "Foreign keys migration"
verify_file "database/migrations/002_add_performance_indexes.sql" "Performance indexes migration"
verify_file "database/migrations/003_data_retention_policies.sql" "Data retention policies"
verify_file "database/init/00_init.sql" "Database initialization script"
echo

echo -e "${BLUE}Backend API Configuration:${NC}"
verify_file "backend/main.py" "FastAPI application"
verify_file "backend/core/config.py" "Application configuration"
verify_file "backend/api/health.py" "Health check endpoints"
verify_file "backend/api/metrics.py" "Prometheus metrics endpoint"
verify_file "backend/requirements.txt" "Python dependencies"
echo

echo -e "${BLUE}Quick Start Verification:${NC}"

# Check if make is available
if command -v make >/dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} Make command available"
    ((PASSED++))
else
    echo -e "${RED}✗${NC} Make command not found"
    ((FAILED++))
fi

# Check if docker is available
if command -v docker >/dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} Docker command available"
    ((PASSED++))
else
    echo -e "${RED}✗${NC} Docker command not found"
    ((FAILED++))
fi

# Check if docker-compose is available
if command -v docker-compose >/dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} Docker Compose command available"
    ((PASSED++))
else
    echo -e "${RED}✗${NC} Docker Compose command not found"
    ((FAILED++))
fi

echo

# Summary
echo "=========================================="
echo -e "${BLUE}Verification Summary:${NC}"
echo -e "  ${GREEN}Passed: $PASSED${NC}"
echo -e "  ${RED}Failed: $FAILED${NC}"
echo

if [ $FAILED -eq 0 ]; then
    echo -e "${GREEN}🎉 All infrastructure components verified successfully!${NC}"
    echo
    echo -e "${YELLOW}Next Steps:${NC}"
    echo "1. Copy .env.example to .env and update values"
    echo "2. Run 'make setup' for initial setup"
    echo "3. Run 'make up' to start services"
    echo "4. Run 'make health' to verify service health"
    echo "5. Visit http://localhost:8000/docs for API documentation"
    echo
    exit 0
else
    echo -e "${RED}❌ Infrastructure verification failed!${NC}"
    echo "Please check the missing files and directories above."
    echo
    exit 1
fi