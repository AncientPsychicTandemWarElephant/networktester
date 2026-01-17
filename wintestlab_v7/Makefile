# WinTestLab v7 - Development Makefile
# Comprehensive automation for development, testing, and deployment

.PHONY: help
.DEFAULT_GOAL := help

# =============================================================================
# CONFIGURATION
# =============================================================================

# Docker Compose files
COMPOSE_FILE := docker-compose.yml
COMPOSE_CMD := docker-compose -f $(COMPOSE_FILE)

# Service names
SERVICES_CORE := postgres redis backend celery-worker celery-beat
SERVICES_MONITORING := prometheus grafana
SERVICES_PRODUCTION := nginx
SERVICES_ALL := $(SERVICES_CORE) $(SERVICES_MONITORING) $(SERVICES_PRODUCTION)

# Build targets
BUILD_TARGET ?= development
ENVIRONMENT ?= development

# Colors for output
RED := \033[0;31m
GREEN := \033[0;32m
YELLOW := \033[1;33m
BLUE := \033[0;34m
PURPLE := \033[0;35m
CYAN := \033[0;36m
WHITE := \033[1;37m
NC := \033[0m # No Color

# =============================================================================
# HELP SYSTEM
# =============================================================================

help: ## Display this help message
	@echo "$(CYAN)WinTestLab v7 - Development Commands$(NC)"
	@echo "======================================"
	@echo ""
	@echo "$(YELLOW)Quick Start:$(NC)"
	@echo "  make setup          - Initial project setup"
	@echo "  make up             - Start core services"
	@echo "  make logs           - Follow application logs"
	@echo "  make test           - Run test suite"
	@echo "  make clean          - Clean up everything"
	@echo ""
	@echo "$(YELLOW)Available Commands:$(NC)"
	@awk 'BEGIN {FS = ":.*##"} /^[a-zA-Z_-]+:.*##/ { printf "  $(GREEN)%-20s$(NC) %s\n", $$1, $$2 }' $(MAKEFILE_LIST)
	@echo ""
	@echo "$(YELLOW)Service Profiles:$(NC)"
	@echo "  core               - postgres, redis, backend, celery"
	@echo "  monitoring         - adds prometheus, grafana"
	@echo "  production         - adds nginx reverse proxy"
	@echo ""
	@echo "$(YELLOW)Examples:$(NC)"
	@echo "  make up-monitoring  - Start with monitoring"
	@echo "  make up-production  - Start production stack"
	@echo "  make logs-backend   - Follow backend logs only"

# =============================================================================
# ENVIRONMENT SETUP
# =============================================================================

setup: ## Initial project setup and environment preparation
	@echo "$(CYAN)Setting up WinTestLab v7 development environment...$(NC)"
	@if [ ! -f .env ]; then \
		echo "$(YELLOW)Creating .env from template...$(NC)"; \
		cp .env.example .env; \
		echo "$(GREEN)✓ Created .env file - please review and update values$(NC)"; \
	else \
		echo "$(GREEN)✓ .env file already exists$(NC)"; \
	fi
	@echo "$(YELLOW)Creating required directories...$(NC)"
	@mkdir -p logs uploads tmp infrastructure/{prometheus,grafana,nginx} .pytest_cache
	@echo "$(GREEN)✓ Directories created$(NC)"
	@echo "$(YELLOW)Setting up git hooks...$(NC)"
	@$(MAKE) setup-hooks
	@echo "$(CYAN)Setup complete! Next steps:$(NC)"
	@echo "  1. Review and update .env file"
	@echo "  2. Run 'make up' to start services"
	@echo "  3. Run 'make migrate' to initialize database"
	@echo "  4. Run 'make test' to verify everything works"

setup-hooks: ## Set up git pre-commit hooks
	@if [ -d .git ]; then \
		echo "$(YELLOW)Installing pre-commit hooks...$(NC)"; \
		echo '#!/bin/sh\nmake lint-check test-fast' > .git/hooks/pre-commit; \
		chmod +x .git/hooks/pre-commit; \
		echo "$(GREEN)✓ Pre-commit hooks installed$(NC)"; \
	else \
		echo "$(YELLOW)⚠ Not a git repository - skipping hooks$(NC)"; \
	fi

# =============================================================================
# DOCKER OPERATIONS
# =============================================================================

build: ## Build all Docker images
	@echo "$(CYAN)Building Docker images...$(NC)"
	$(COMPOSE_CMD) build --build-arg BUILD_TARGET=$(BUILD_TARGET)
	@echo "$(GREEN)✓ Build complete$(NC)"

pull: ## Pull latest Docker images
	@echo "$(CYAN)Pulling latest Docker images...$(NC)"
	$(COMPOSE_CMD) pull
	@echo "$(GREEN)✓ Images updated$(NC)"

up: ## Start core services (postgres, redis, backend, celery)
	@echo "$(CYAN)Starting WinTestLab v7 core services...$(NC)"
	$(COMPOSE_CMD) up -d $(SERVICES_CORE)
	@$(MAKE) status
	@echo "$(GREEN)✓ Services started$(NC)"
	@echo "$(CYAN)Access the application:$(NC)"
	@echo "  Backend API: http://localhost:8000"
	@echo "  API Docs: http://localhost:8000/docs"

up-monitoring: ## Start core services with monitoring (prometheus, grafana)
	@echo "$(CYAN)Starting WinTestLab v7 with monitoring...$(NC)"
	$(COMPOSE_CMD) --profile monitoring up -d $(SERVICES_CORE) $(SERVICES_MONITORING)
	@$(MAKE) status
	@echo "$(GREEN)✓ Services with monitoring started$(NC)"
	@echo "$(CYAN)Access the application:$(NC)"
	@echo "  Backend API: http://localhost:8000"
	@echo "  Prometheus: http://localhost:9090"
	@echo "  Grafana: http://localhost:3001 (admin/admin)"

up-production: ## Start production stack with nginx
	@echo "$(CYAN)Starting WinTestLab v7 production stack...$(NC)"
	$(COMPOSE_CMD) --profile production up -d $(SERVICES_ALL)
	@$(MAKE) status
	@echo "$(GREEN)✓ Production stack started$(NC)"
	@echo "$(CYAN)Access the application:$(NC)"
	@echo "  Frontend (via nginx): http://localhost:80"
	@echo "  Backend API: http://localhost:8000"

down: ## Stop all services
	@echo "$(CYAN)Stopping all services...$(NC)"
	$(COMPOSE_CMD) --profile monitoring --profile production down
	@echo "$(GREEN)✓ Services stopped$(NC)"

restart: ## Restart all running services
	@echo "$(CYAN)Restarting services...$(NC)"
	$(COMPOSE_CMD) restart
	@echo "$(GREEN)✓ Services restarted$(NC)"

status: ## Show status of all services
	@echo "$(CYAN)Service Status:$(NC)"
	@$(COMPOSE_CMD) ps
	@echo ""
	@echo "$(CYAN)Health Status:$(NC)"
	@$(COMPOSE_CMD) ps --format "table {{.Name}}\t{{.Status}}\t{{.Ports}}"

# =============================================================================
# DATABASE OPERATIONS
# =============================================================================

migrate: ## Run database migrations
	@echo "$(CYAN)Running database migrations...$(NC)"
	@if [ "$(ENVIRONMENT)" = "development" ]; then \
		$(COMPOSE_CMD) exec postgres psql -U wintestlab -d wintestlab_v7 -f /docker-entrypoint-initdb.d/001_add_foreign_keys.sql || true; \
		$(COMPOSE_CMD) exec postgres psql -U wintestlab -d wintestlab_v7 -f /docker-entrypoint-initdb.d/002_add_performance_indexes.sql || true; \
		$(COMPOSE_CMD) exec postgres psql -U wintestlab -d wintestlab_v7 -f /docker-entrypoint-initdb.d/003_data_retention_policies.sql || true; \
	else \
		$(COMPOSE_CMD) exec backend alembic upgrade head; \
	fi
	@echo "$(GREEN)✓ Migrations complete$(NC)"

migrate-create: ## Create a new migration (usage: make migrate-create MESSAGE="description")
	@if [ -z "$(MESSAGE)" ]; then \
		echo "$(RED)Error: Please provide a MESSAGE$(NC)"; \
		echo "Usage: make migrate-create MESSAGE=\"Add new table\""; \
		exit 1; \
	fi
	@echo "$(CYAN)Creating new migration: $(MESSAGE)$(NC)"
	$(COMPOSE_CMD) exec backend alembic revision --autogenerate -m "$(MESSAGE)"
	@echo "$(GREEN)✓ Migration created$(NC)"

db-reset: ## Reset database (DANGEROUS - destroys all data)
	@echo "$(RED)⚠ WARNING: This will destroy all database data!$(NC)"
	@read -p "Are you sure? Type 'yes' to continue: " confirm; \
	if [ "$$confirm" = "yes" ]; then \
		echo "$(CYAN)Resetting database...$(NC)"; \
		$(COMPOSE_CMD) down postgres; \
		docker volume rm wintestlab_v7_postgres_data || true; \
		$(COMPOSE_CMD) up -d postgres; \
		sleep 10; \
		$(MAKE) migrate; \
		echo "$(GREEN)✓ Database reset complete$(NC)"; \
	else \
		echo "$(YELLOW)Database reset cancelled$(NC)"; \
	fi

db-backup: ## Backup database
	@echo "$(CYAN)Creating database backup...$(NC)"
	@mkdir -p backups
	$(COMPOSE_CMD) exec postgres pg_dump -U wintestlab wintestlab_v7 > backups/backup_$(shell date +%Y%m%d_%H%M%S).sql
	@echo "$(GREEN)✓ Database backup created$(NC)"

db-shell: ## Open database shell
	@echo "$(CYAN)Opening database shell...$(NC)"
	$(COMPOSE_CMD) exec postgres psql -U wintestlab wintestlab_v7

# =============================================================================
# TESTING
# =============================================================================

test: ## Run full test suite
	@echo "$(CYAN)Running full test suite...$(NC)"
	$(COMPOSE_CMD) exec backend python -m pytest tests/ -v --tb=short --cov=. --cov-report=term-missing
	@echo "$(GREEN)✓ Tests complete$(NC)"

test-fast: ## Run tests without coverage (faster)
	@echo "$(CYAN)Running fast test suite...$(NC)"
	$(COMPOSE_CMD) exec backend python -m pytest tests/ -x -q
	@echo "$(GREEN)✓ Fast tests complete$(NC)"

test-unit: ## Run unit tests only
	@echo "$(CYAN)Running unit tests...$(NC)"
	$(COMPOSE_CMD) exec backend python -m pytest tests/unit/ -v
	@echo "$(GREEN)✓ Unit tests complete$(NC)"

test-integration: ## Run integration tests
	@echo "$(CYAN)Running integration tests...$(NC)"
	$(COMPOSE_CMD) exec backend python -m pytest tests/integration/ -v
	@echo "$(GREEN)✓ Integration tests complete$(NC)"

test-watch: ## Run tests in watch mode
	@echo "$(CYAN)Starting test watcher...$(NC)"
	$(COMPOSE_CMD) exec backend python -m pytest tests/ --tb=short -f

# =============================================================================
# DEVELOPMENT TOOLS
# =============================================================================

shell: ## Open backend shell
	@echo "$(CYAN)Opening backend shell...$(NC)"
	$(COMPOSE_CMD) exec backend bash

shell-python: ## Open Python REPL with app context
	@echo "$(CYAN)Opening Python shell...$(NC)"
	$(COMPOSE_CMD) exec backend python -c "from main import app; import asyncio; print('App context loaded')"

logs: ## Follow logs for all services
	$(COMPOSE_CMD) logs -f

logs-backend: ## Follow backend logs
	$(COMPOSE_CMD) logs -f backend

logs-celery: ## Follow celery worker logs
	$(COMPOSE_CMD) logs -f celery-worker celery-beat

logs-db: ## Follow database logs
	$(COMPOSE_CMD) logs -f postgres

lint: ## Run code linting and formatting
	@echo "$(CYAN)Running code linting...$(NC)"
	$(COMPOSE_CMD) exec backend python -m black --check backend/
	$(COMPOSE_CMD) exec backend python -m isort --check-only backend/
	$(COMPOSE_CMD) exec backend python -m flake8 backend/
	@echo "$(GREEN)✓ Linting complete$(NC)"

lint-fix: ## Fix code formatting issues
	@echo "$(CYAN)Fixing code formatting...$(NC)"
	$(COMPOSE_CMD) exec backend python -m black backend/
	$(COMPOSE_CMD) exec backend python -m isort backend/
	@echo "$(GREEN)✓ Code formatted$(NC)"

lint-check: ## Check code quality (for CI)
	@$(MAKE) lint

# =============================================================================
# MONITORING & DEBUGGING
# =============================================================================

health: ## Check health of all services
	@echo "$(CYAN)Checking service health...$(NC)"
	@echo "$(YELLOW)Backend API Health:$(NC)"
	@curl -s http://localhost:8000/api/v1/health | jq '.' || echo "Backend not responding"
	@echo ""
	@echo "$(YELLOW)Database Connection:$(NC)"
	@$(COMPOSE_CMD) exec postgres pg_isready -U wintestlab -d wintestlab_v7 && echo "✓ Database healthy" || echo "✗ Database unhealthy"
	@echo "$(YELLOW)Redis Connection:$(NC)"
	@$(COMPOSE_CMD) exec redis redis-cli ping && echo "✓ Redis healthy" || echo "✗ Redis unhealthy"

stats: ## Show resource usage statistics
	@echo "$(CYAN)Resource Usage:$(NC)"
	@docker stats --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.NetIO}}\t{{.BlockIO}}" --no-stream

inspect: ## Inspect running containers
	@echo "$(CYAN)Container Inspection:$(NC)"
	@$(COMPOSE_CMD) ps --format "table {{.Name}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}"

# =============================================================================
# DEPLOYMENT & PRODUCTION
# =============================================================================

build-production: ## Build production Docker images
	@echo "$(CYAN)Building production images...$(NC)"
	BUILD_TARGET=production $(MAKE) build
	@echo "$(GREEN)✓ Production build complete$(NC)"

deploy: ## Deploy to production (placeholder)
	@echo "$(YELLOW)Production deployment not implemented yet$(NC)"
	@echo "Configure your deployment pipeline here"

# =============================================================================
# CLEANUP OPERATIONS
# =============================================================================

clean: ## Clean up containers, images, and volumes
	@echo "$(CYAN)Cleaning up Docker resources...$(NC)"
	$(COMPOSE_CMD) --profile monitoring --profile production down -v --remove-orphans
	@docker system prune -f
	@echo "$(GREEN)✓ Cleanup complete$(NC)"

clean-volumes: ## Remove all volumes (DANGEROUS - destroys data)
	@echo "$(RED)⚠ WARNING: This will destroy all data!$(NC)"
	@read -p "Are you sure? Type 'yes' to continue: " confirm; \
	if [ "$$confirm" = "yes" ]; then \
		$(COMPOSE_CMD) --profile monitoring --profile production down -v; \
		docker volume prune -f; \
		echo "$(GREEN)✓ Volumes cleaned$(NC)"; \
	else \
		echo "$(YELLOW)Volume cleanup cancelled$(NC)"; \
	fi

clean-all: ## Complete cleanup including images
	@echo "$(RED)⚠ WARNING: This will remove all project Docker resources!$(NC)"
	@read -p "Are you sure? Type 'yes' to continue: " confirm; \
	if [ "$$confirm" = "yes" ]; then \
		$(MAKE) clean-volumes; \
		docker image prune -af; \
		echo "$(GREEN)✓ Complete cleanup finished$(NC)"; \
	else \
		echo "$(YELLOW)Complete cleanup cancelled$(NC)"; \
	fi

# =============================================================================
# CI/CD TARGETS
# =============================================================================

ci-test: ## Run tests for CI environment
	@echo "$(CYAN)Running CI test suite...$(NC)"
	docker-compose -f docker-compose.yml -f docker-compose.ci.yml up --build --abort-on-container-exit test
	@echo "$(GREEN)✓ CI tests complete$(NC)"

ci-lint: ## Run linting for CI environment
	@$(MAKE) lint-check

ci-build: ## Build for CI environment
	@$(MAKE) build-production

# =============================================================================
# DEVELOPMENT SHORTCUTS
# =============================================================================

dev: up ## Alias for 'up' - start development environment

stop: down ## Alias for 'down' - stop services

reset: ## Complete reset (down, clean, setup, up)
	@$(MAKE) down
	@$(MAKE) clean
	@$(MAKE) setup
	@$(MAKE) up

quick: ## Quick start (pull, up, migrate)
	@$(MAKE) pull
	@$(MAKE) up
	@sleep 10
	@$(MAKE) migrate