# CLAUDETECHMAP Git Repository Setup & Project Structure Guide

> Comprehensive implementation guide for Git repository structure, development workflow, and project configuration following CLAUDEMASTER integration patterns.

## Table of Contents

1. [Repository Structure](#repository-structure)
2. [Branching Strategy](#branching-strategy)
3. [Development Workflow](#development-workflow)
4. [CI/CD Pipeline](#cicd-pipeline)
5. [Project Configuration](#project-configuration)
6. [Integration Hooks](#integration-hooks)
7. [Documentation Structure](#documentation-structure)
8. [Security & Access Control](#security--access-control)
9. [Initial Setup Commands](#initial-setup-commands)

## Repository Structure

### Directory Layout

```
CLAUDETECHMAP/
├── .github/                        # GitHub specific configurations
│   ├── workflows/                  # CI/CD workflows
│   │   ├── main.yml               # Main CI/CD pipeline
│   │   ├── quality-gates.yml     # Quality checks workflow
│   │   ├── deploy-staging.yml    # Staging deployment
│   │   └── deploy-production.yml # Production deployment
│   ├── ISSUE_TEMPLATE/            # Issue templates
│   │   ├── bug_report.md
│   │   ├── feature_request.md
│   │   └── enhancement.md
│   └── PULL_REQUEST_TEMPLATE.md
│
├── visualization/                  # Frontend visualization application
│   ├── src/                       # Source code
│   │   ├── components/           # React/Vue components
│   │   │   ├── TechMap/         # Tech map visualization
│   │   │   ├── Roadmap/         # Roadmap components
│   │   │   ├── Integration/     # CLAUDEMASTER integration
│   │   │   └── shared/          # Shared components
│   │   ├── services/            # Service layer
│   │   ├── utils/               # Utility functions
│   │   ├── hooks/               # Custom React hooks
│   │   ├── store/               # State management
│   │   └── styles/              # Global styles
│   ├── public/                   # Static assets
│   ├── tests/                    # Test files
│   ├── package.json
│   ├── vite.config.ts           # Vite configuration
│   └── tsconfig.json
│
├── backend/                       # Backend API service
│   ├── api/                      # API routes
│   │   ├── v1/                  # API version 1
│   │   │   ├── tech_map/       # Tech map endpoints
│   │   │   ├── roadmap/        # Roadmap endpoints
│   │   │   └── integration/    # CLAUDEMASTER integration
│   ├── core/                    # Core business logic
│   ├── models/                  # Data models
│   ├── services/                # Service layer
│   ├── utils/                   # Utility functions
│   ├── tests/                   # Test files
│   ├── requirements.txt         # Python dependencies
│   └── app.py                   # Application entry point
│
├── deployment/                    # Deployment configurations
│   ├── docker/                   # Docker configurations
│   │   ├── Dockerfile.frontend
│   │   ├── Dockerfile.backend
│   │   └── docker-compose.yml
│   ├── kubernetes/              # K8s manifests
│   ├── nginx/                   # Nginx configs
│   └── scripts/                 # Deployment scripts
│
├── docs/                         # Documentation
│   ├── api/                     # API documentation
│   ├── architecture/            # Architecture docs
│   ├── development/             # Development guides
│   ├── deployment/              # Deployment guides
│   └── integration/             # Integration guides
│
├── scripts/                      # Development scripts
│   ├── setup/                   # Setup scripts
│   ├── quality/                 # Quality check scripts
│   └── utils/                   # Utility scripts
│
├── tests/                        # End-to-end tests
│   ├── e2e/                     # E2E test suites
│   ├── integration/             # Integration tests
│   ├── performance/             # Performance tests
│   └── fixtures/                # Test fixtures
│
├── .husky/                       # Git hooks
│   ├── pre-commit              # Pre-commit hook
│   ├── pre-push                # Pre-push hook
│   └── commit-msg              # Commit message hook
│
├── config/                       # Configuration files
│   ├── default.json            # Default config
│   ├── development.json        # Development config
│   ├── staging.json            # Staging config
│   └── production.json         # Production config
│
├── .gitignore                   # Git ignore rules
├── .gitattributes              # Git attributes
├── .env.example                # Environment variables example
├── docker-compose.yml          # Docker compose for development
├── Makefile                    # Make commands
├── README.md                   # Project documentation
├── CONTRIBUTING.md             # Contribution guidelines
├── LICENSE                     # License file
└── package.json               # Root package.json for scripts
```

### .gitignore Configuration

```gitignore
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
env/
venv/
.venv
ENV/
env.bak/
venv.bak/
*.egg-info/
.pytest_cache/
.coverage
htmlcov/
.mypy_cache/

# Node
node_modules/
npm-debug.log*
yarn-debug.log*
yarn-error.log*
.pnpm-debug.log*
dist/
build/
.vite/

# Environment
.env
.env.local
.env.*.local

# IDE
.vscode/
.idea/
*.swp
*.swo
*~
.DS_Store

# Testing
coverage/
.nyc_output/
test-results/
screenshots/
*.png
*.jpg
test_*.html

# Docker
docker-compose.override.yml

# CLAUDETECHMAP specific
.techmap/temp/
visualization_cache/
roadmap_exports/
integration_logs/

# Keep specific files
!backend/claudetechmap.db.example
!visualization/public/*.png
!docs/**/*.png
```

## Branching Strategy

### Branch Types

```
main                    # Production-ready code
├── develop            # Integration branch
│   ├── feature/*     # Feature branches
│   ├── bugfix/*      # Bug fix branches
│   ├── hotfix/*      # Emergency fixes
│   └── release/*     # Release preparation
└── experiment/*       # Experimental features
```

### Branch Naming Conventions

- **Feature**: `feature/CTM-XXX-description`
- **Bugfix**: `bugfix/CTM-XXX-description`
- **Hotfix**: `hotfix/CTM-XXX-description`
- **Release**: `release/v1.2.3`
- **Experiment**: `experiment/visualization-technique`

### Branch Protection Rules

```yaml
# .github/branch-protection.yml
main:
  required_reviews: 2
  dismiss_stale_reviews: true
  require_code_owner_reviews: true
  required_status_checks:
    - continuous-integration/github-actions
    - quality-gates
    - security-scan
  enforce_admins: false
  restrictions:
    users: ["lead-developer"]
    teams: ["tech-leads"]

develop:
  required_reviews: 1
  required_status_checks:
    - continuous-integration/github-actions
    - unit-tests
    - integration-tests
```

## Development Workflow

### Git Flow Process

```bash
# 1. Start new feature
git checkout develop
git pull origin develop
git checkout -b feature/CTM-123-tech-map-visualization

# 2. Make changes with conventional commits
git add .
git commit -m "feat(visualization): add interactive tech map component

- Implement D3.js-based visualization
- Add zoom and pan capabilities
- Connect to CLAUDEMASTER data source

Resolves: CTM-123"

# 3. Keep branch updated
git fetch origin
git rebase origin/develop

# 4. Push and create PR
git push -u origin feature/CTM-123-tech-map-visualization
```

### Commit Message Convention

```
<type>(<scope>): <subject>

<body>

<footer>
```

**Types:**
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation
- `style`: Code style changes
- `refactor`: Code refactoring
- `perf`: Performance improvements
- `test`: Test additions/changes
- `chore`: Build process/auxiliary tool changes

**Example:**
```
feat(visualization): implement real-time tech map updates

- Add WebSocket connection for live updates
- Implement efficient DOM diffing for performance
- Add animation transitions for node changes

Resolves: CTM-456
Co-authored-by: Claude <noreply@anthropic.com>
```

## CI/CD Pipeline

### GitHub Actions Workflow

```yaml
# .github/workflows/main.yml
name: CLAUDETECHMAP CI/CD

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main, develop]

env:
  NODE_VERSION: '18'
  PYTHON_VERSION: '3.11'

jobs:
  # Code Quality Checks
  quality-checks:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: ${{ env.PYTHON_VERSION }}
      
      - name: Set up Node.js
        uses: actions/setup-node@v4
        with:
          node-version: ${{ env.NODE_VERSION }}
          cache: 'npm'
      
      - name: Install dependencies
        run: |
          pip install -r backend/requirements.txt
          npm ci --prefix visualization
      
      - name: Run linters
        run: |
          # Python linting
          black --check backend/
          flake8 backend/
          mypy backend/
          
          # JavaScript/TypeScript linting
          npm run lint --prefix visualization
      
      - name: Security scan
        run: |
          pip install bandit safety
          bandit -r backend/
          safety check
          npm audit --prefix visualization

  # Unit Tests
  unit-tests:
    runs-on: ubuntu-latest
    needs: quality-checks
    strategy:
      matrix:
        component: [backend, visualization]
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up environment
        uses: ./.github/actions/setup-environment
        with:
          component: ${{ matrix.component }}
      
      - name: Run unit tests
        run: |
          if [ "${{ matrix.component }}" = "backend" ]; then
            cd backend
            pytest tests/unit -v --cov=. --cov-report=xml
          else
            cd visualization
            npm run test:unit -- --coverage
          fi
      
      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          file: ./coverage.xml
          flags: ${{ matrix.component }}

  # Integration Tests
  integration-tests:
    runs-on: ubuntu-latest
    needs: unit-tests
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_PASSWORD: test
          POSTGRES_DB: claudetechmap_test
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
      
      redis:
        image: redis:7
        options: >-
          --health-cmd "redis-cli ping"
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up environment
        uses: ./.github/actions/setup-environment
        with:
          component: all
      
      - name: Run integration tests
        run: |
          cd backend
          pytest tests/integration -v
          
          cd ../visualization
          npm run test:integration

  # Build and Push Docker Images
  build-images:
    runs-on: ubuntu-latest
    needs: [unit-tests, integration-tests]
    if: github.event_name == 'push'
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v2
      
      - name: Log in to Docker Hub
        uses: docker/login-action@v2
        with:
          username: ${{ secrets.DOCKER_USERNAME }}
          password: ${{ secrets.DOCKER_PASSWORD }}
      
      - name: Build and push backend
        uses: docker/build-push-action@v4
        with:
          context: ./backend
          push: true
          tags: |
            claudetechmap/backend:latest
            claudetechmap/backend:${{ github.sha }}
          cache-from: type=gha
          cache-to: type=gha,mode=max
      
      - name: Build and push frontend
        uses: docker/build-push-action@v4
        with:
          context: ./visualization
          push: true
          tags: |
            claudetechmap/frontend:latest
            claudetechmap/frontend:${{ github.sha }}
          cache-from: type=gha
          cache-to: type=gha,mode=max

  # Deploy to Staging
  deploy-staging:
    runs-on: ubuntu-latest
    needs: build-images
    if: github.ref == 'refs/heads/develop'
    environment: staging
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Deploy to staging
        run: |
          ./scripts/deploy.sh staging ${{ github.sha }}

  # Deploy to Production
  deploy-production:
    runs-on: ubuntu-latest
    needs: build-images
    if: github.ref == 'refs/heads/main'
    environment: production
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Deploy to production
        run: |
          ./scripts/deploy.sh production ${{ github.sha }}

  # CLAUDEMASTER Integration Tests
  claudemaster-integration:
    runs-on: ubuntu-latest
    needs: deploy-staging
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Test CLAUDEMASTER integration
        run: |
          cd tests
          pytest integration/claudemaster -v --staging
```

### Quality Gates Configuration

```yaml
# .github/workflows/quality-gates.yml
name: Quality Gates

on:
  pull_request:
    types: [opened, synchronize, reopened]

jobs:
  quality-gates:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      
      - name: Code coverage check
        run: |
          # Check minimum coverage threshold
          coverage_backend=$(cat backend/coverage.xml | grep -oP 'line-rate="\K[^"]+')
          coverage_frontend=$(cat visualization/coverage/coverage-summary.json | jq '.total.lines.pct')
          
          if (( $(echo "$coverage_backend < 80" | bc -l) )); then
            echo "Backend coverage below 80%"
            exit 1
          fi
          
          if (( $(echo "$coverage_frontend < 80" | bc -l) )); then
            echo "Frontend coverage below 80%"
            exit 1
          fi
      
      - name: Performance regression check
        run: |
          npm run test:performance --prefix visualization
          python backend/tests/performance/run_benchmarks.py
      
      - name: Security vulnerability check
        run: |
          # Check for known vulnerabilities
          pip install safety
          safety check --json
          
          npm audit --prefix visualization --audit-level=moderate
      
      - name: Documentation check
        run: |
          # Ensure documentation is updated
          ./scripts/check-docs.sh
```

## Project Configuration

### Package.json (Root)

```json
{
  "name": "claudetechmap",
  "version": "1.0.0",
  "description": "Multi-dimensional technology mapping and roadmap system integrated with CLAUDEMASTER",
  "private": true,
  "workspaces": [
    "visualization",
    "scripts"
  ],
  "scripts": {
    "dev": "concurrently \"npm run dev:backend\" \"npm run dev:frontend\"",
    "dev:backend": "cd backend && python app.py",
    "dev:frontend": "cd visualization && npm run dev",
    "build": "npm run build:frontend",
    "build:frontend": "cd visualization && npm run build",
    "test": "npm run test:backend && npm run test:frontend",
    "test:backend": "cd backend && pytest",
    "test:frontend": "cd visualization && npm test",
    "lint": "npm run lint:backend && npm run lint:frontend",
    "lint:backend": "cd backend && black . && flake8 .",
    "lint:frontend": "cd visualization && npm run lint",
    "format": "npm run format:backend && npm run format:frontend",
    "format:backend": "cd backend && black .",
    "format:frontend": "cd visualization && npm run format",
    "prepare": "husky install",
    "quality:check": "npm run lint && npm run test",
    "docker:build": "docker-compose build",
    "docker:up": "docker-compose up -d",
    "docker:down": "docker-compose down",
    "deploy:staging": "./scripts/deploy.sh staging",
    "deploy:production": "./scripts/deploy.sh production"
  },
  "devDependencies": {
    "concurrently": "^8.2.0",
    "husky": "^9.0.0"
  }
}
```

### Visualization package.json

```json
{
  "name": "claudetechmap-visualization",
  "version": "1.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc && vite build",
    "preview": "vite preview",
    "test": "vitest",
    "test:unit": "vitest run --reporter=verbose",
    "test:integration": "vitest run tests/integration",
    "test:e2e": "playwright test",
    "test:performance": "tsx scripts/test-performance.ts",
    "lint": "eslint . --ext ts,tsx --report-unused-disable-directives --max-warnings 0",
    "format": "prettier --write \"src/**/*.{ts,tsx,css}\"",
    "type-check": "tsc --noEmit",
    "analyze": "vite-bundle-visualizer",
    "storybook": "storybook dev -p 6006",
    "build-storybook": "storybook build"
  },
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "d3": "^7.8.0",
    "@visx/visx": "^3.0.0",
    "three": "^0.160.0",
    "@react-three/fiber": "^8.15.0",
    "@react-three/drei": "^9.92.0",
    "zustand": "^4.4.0",
    "react-query": "^3.39.0",
    "axios": "^1.6.0",
    "socket.io-client": "^4.5.0",
    "date-fns": "^3.0.0",
    "clsx": "^2.0.0",
    "react-router-dom": "^6.20.0"
  },
  "devDependencies": {
    "@types/react": "^18.2.0",
    "@types/react-dom": "^18.2.0",
    "@types/d3": "^7.4.0",
    "@types/three": "^0.160.0",
    "@typescript-eslint/eslint-plugin": "^6.14.0",
    "@typescript-eslint/parser": "^6.14.0",
    "@vitejs/plugin-react": "^4.2.0",
    "@vitest/ui": "^1.0.0",
    "@playwright/test": "^1.40.0",
    "@storybook/react-vite": "^7.6.0",
    "eslint": "^8.55.0",
    "eslint-plugin-react-hooks": "^4.6.0",
    "eslint-plugin-react-refresh": "^0.4.5",
    "prettier": "^3.1.0",
    "typescript": "^5.3.0",
    "vite": "^5.0.0",
    "vitest": "^1.0.0",
    "vite-bundle-visualizer": "^0.10.0"
  }
}
```

### Backend requirements.txt

```txt
# Core Framework
Flask==3.0.0
Flask-CORS==4.0.0
Flask-SocketIO==5.3.0
Flask-JWT-Extended==4.5.0
Flask-SQLAlchemy==3.1.0
Flask-Migrate==4.0.0

# Database
psycopg2-binary==2.9.0
SQLAlchemy==2.0.0
alembic==1.13.0

# Caching
redis==5.0.0
Flask-Caching==2.1.0

# Data Processing
pandas==2.1.0
numpy==1.25.0
networkx==3.2.0

# API & Serialization
marshmallow==3.20.0
python-dotenv==1.0.0

# Task Queue
celery==5.3.0

# Testing
pytest==7.4.0
pytest-cov==4.1.0
pytest-mock==3.12.0
pytest-asyncio==0.21.0

# Code Quality
black==23.12.0
flake8==7.0.0
mypy==1.7.0
bandit==1.7.0
safety==3.0.0

# Documentation
Sphinx==7.2.0
sphinx-rtd-theme==2.0.0

# Monitoring
prometheus-client==0.19.0

# Development
ipython==8.18.0
```

### Docker Configuration

```dockerfile
# deployment/docker/Dockerfile.frontend
FROM node:18-alpine AS builder

WORKDIR /app

# Copy package files
COPY package*.json ./
RUN npm ci --only=production

# Copy source code
COPY . .

# Build application
RUN npm run build

# Production stage
FROM nginx:alpine

# Copy built files
COPY --from=builder /app/dist /usr/share/nginx/html

# Copy nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Add health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD curl -f http://localhost/ || exit 1

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
```

```dockerfile
# deployment/docker/Dockerfile.backend
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create non-root user
RUN useradd -m -u 1001 appuser && chown -R appuser:appuser /app
USER appuser

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8000/api/health || exit 1

EXPOSE 8000

CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "4", "--timeout", "120", "app:app"]
```

### Environment Configuration

```bash
# .env.example
# Application
APP_NAME=CLAUDETECHMAP
APP_ENV=development
DEBUG=true

# Backend
FLASK_APP=app.py
FLASK_ENV=development
SECRET_KEY=your-secret-key-minimum-32-characters
JWT_SECRET_KEY=your-jwt-secret-key-minimum-32-chars

# Database
DATABASE_URL=postgresql://claudetechmap:password@localhost:5432/claudetechmap
REDIS_URL=redis://localhost:6379/0

# CLAUDEMASTER Integration
CLAUDEMASTER_API_URL=http://localhost:8000/api
CLAUDEMASTER_API_KEY=your-claudemaster-api-key
CLAUDEMASTER_WEBHOOK_SECRET=webhook-secret

# Frontend
VITE_API_URL=http://localhost:5000
VITE_WEBSOCKET_URL=ws://localhost:5000
VITE_CLAUDEMASTER_URL=http://localhost:3000

# Security
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:5173
CORS_ALLOW_CREDENTIALS=true

# Monitoring
PROMETHEUS_ENABLED=true
SENTRY_DSN=

# External Services
GITHUB_TOKEN=
SLACK_WEBHOOK_URL=
```

## Integration Hooks

### Git Hooks with Husky

```bash
# .husky/pre-commit
#!/usr/bin/env sh
. "$(dirname -- "$0")/_/husky.sh"

echo "🔍 Running pre-commit checks..."

# Run type checking
echo "📝 Type checking..."
npm run type-check --prefix visualization

# Run linting
echo "🎨 Linting code..."
npm run lint

# Run unit tests for changed files
echo "🧪 Running tests..."
npm run test:affected

# Check for security issues
echo "🔒 Security scan..."
npm audit --audit-level=moderate --prefix visualization
cd backend && safety check --json

echo "✅ Pre-commit checks passed!"
```

```bash
# .husky/pre-push
#!/usr/bin/env sh
. "$(dirname -- "$0")/_/husky.sh"

echo "🚀 Running pre-push checks..."

# Run full test suite
echo "🧪 Running full test suite..."
npm test

# Build check
echo "🏗️ Build verification..."
npm run build

# Integration tests
echo "🔗 Running integration tests..."
npm run test:integration

echo "✅ Pre-push checks passed!"
```

```bash
# .husky/commit-msg
#!/usr/bin/env sh
. "$(dirname -- "$0")/_/husky.sh"

# Validate commit message format
commit_regex='^(feat|fix|docs|style|refactor|perf|test|chore)(\([a-z]+\))?: .{1,50}'

if ! grep -qE "$commit_regex" "$1"; then
    echo "❌ Invalid commit message format!"
    echo "📝 Format: <type>(<scope>): <subject>"
    echo "📋 Types: feat, fix, docs, style, refactor, perf, test, chore"
    exit 1
fi
```

### CLAUDEMASTER Integration Hooks

```python
# backend/hooks/claudemaster_hooks.py
import requests
from flask import current_app
from typing import Dict, Any

class ClaudemasterIntegration:
    """Handles integration with CLAUDEMASTER system"""
    
    def __init__(self):
        self.api_url = current_app.config['CLAUDEMASTER_API_URL']
        self.api_key = current_app.config['CLAUDEMASTER_API_KEY']
        self.headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
    
    def notify_tech_map_update(self, data: Dict[str, Any]) -> None:
        """Notify CLAUDEMASTER of tech map updates"""
        webhook_data = {
            'event': 'tech_map_updated',
            'project_id': data.get('project_id'),
            'timestamp': data.get('timestamp'),
            'changes': data.get('changes'),
            'metadata': {
                'source': 'CLAUDETECHMAP',
                'version': '1.0.0'
            }
        }
        
        response = requests.post(
            f"{self.api_url}/webhooks/tech-map",
            json=webhook_data,
            headers=self.headers
        )
        response.raise_for_status()
    
    def sync_project_data(self, project_id: str) -> Dict[str, Any]:
        """Sync project data from CLAUDEMASTER"""
        response = requests.get(
            f"{self.api_url}/projects/{project_id}",
            headers=self.headers
        )
        response.raise_for_status()
        return response.json()
    
    def register_visualization_endpoint(self) -> None:
        """Register CLAUDETECHMAP visualization endpoint with CLAUDEMASTER"""
        registration_data = {
            'service': 'CLAUDETECHMAP',
            'endpoints': {
                'tech_map': '/api/v1/tech-map',
                'roadmap': '/api/v1/roadmap',
                'visualization': '/visualization'
            },
            'capabilities': [
                'real-time-updates',
                'interactive-visualization',
                '3d-rendering',
                'export-formats'
            ]
        }
        
        response = requests.post(
            f"{self.api_url}/integrations/register",
            json=registration_data,
            headers=self.headers
        )
        response.raise_for_status()
```

## Documentation Structure

```markdown
# docs/README.md
# CLAUDETECHMAP Documentation

## Quick Links
- [Getting Started](./development/getting-started.md)
- [API Reference](./api/reference.md)
- [Architecture Overview](./architecture/overview.md)
- [CLAUDEMASTER Integration](./integration/claudemaster.md)

## Documentation Organization

### /api
- API reference documentation
- Endpoint specifications
- Authentication guide
- Rate limiting information

### /architecture
- System architecture diagrams
- Component relationships
- Data flow documentation
- Technology decisions

### /development
- Setup instructions
- Development workflow
- Coding standards
- Testing guidelines

### /deployment
- Deployment procedures
- Environment configurations
- Monitoring setup
- Troubleshooting guides

### /integration
- CLAUDEMASTER integration guide
- Webhook configurations
- Data synchronization
- API mappings
```

### API Documentation Template

```yaml
# docs/api/tech-map-endpoints.yml
openapi: 3.0.0
info:
  title: CLAUDETECHMAP API
  version: 1.0.0
  description: Multi-dimensional technology mapping and roadmap visualization API

servers:
  - url: https://api.claudetechmap.com/v1
    description: Production server
  - url: http://localhost:5000/api/v1
    description: Development server

paths:
  /tech-map/{projectId}:
    get:
      summary: Get technology map for a project
      tags:
        - Technology Map
      parameters:
        - name: projectId
          in: path
          required: true
          schema:
            type: string
      responses:
        200:
          description: Technology map data
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/TechMap'
    
    put:
      summary: Update technology map
      tags:
        - Technology Map
      parameters:
        - name: projectId
          in: path
          required: true
          schema:
            type: string
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/TechMapUpdate'
      responses:
        200:
          description: Updated technology map

components:
  schemas:
    TechMap:
      type: object
      properties:
        id:
          type: string
        projectId:
          type: string
        nodes:
          type: array
          items:
            $ref: '#/components/schemas/TechNode'
        edges:
          type: array
          items:
            $ref: '#/components/schemas/TechEdge'
        metadata:
          type: object
```

## Security & Access Control

### Repository Access Configuration

```yaml
# .github/CODEOWNERS
# Global owners
* @tech-lead @lead-developer

# Frontend code owners
/visualization/ @frontend-team
/visualization/src/components/ @ui-specialists

# Backend code owners
/backend/ @backend-team
/backend/api/ @api-team

# Documentation owners
/docs/ @documentation-team

# DevOps owners
/deployment/ @devops-team
/.github/ @devops-team
```

### Security Policies

```markdown
# SECURITY.md
# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 1.x.x   | :white_check_mark: |
| < 1.0   | :x:                |

## Reporting a Vulnerability

Please report security vulnerabilities to security@claudetechmap.com

### Process:
1. Do not open public issues for security vulnerabilities
2. Email details to our security team
3. Include:
   - Description of the vulnerability
   - Steps to reproduce
   - Potential impact
   - Suggested fix (if any)

### Response Time:
- Initial response: 24 hours
- Status update: 72 hours
- Resolution timeline: Based on severity

## Security Measures

### Code Security
- Automated security scanning on all PRs
- Dependency vulnerability checks
- Static code analysis with Bandit (Python) and ESLint security plugins
- Container image scanning

### Access Control
- Two-factor authentication required for all contributors
- Signed commits required for main branch
- Regular access audits
- Principle of least privilege

### Data Protection
- Encryption at rest and in transit
- No sensitive data in repositories
- Environment variables for secrets
- Regular security training for team members
```

### Branch Protection Script

```bash
#!/bin/bash
# scripts/setup/configure-branch-protection.sh

REPO="claudetechmap/claudetechmap"
MAIN_BRANCH="main"
DEVELOP_BRANCH="develop"

# Configure main branch protection
gh api repos/$REPO/branches/$MAIN_BRANCH/protection \
  --method PUT \
  --field required_status_checks='{"strict":true,"contexts":["continuous-integration","security-scan","quality-gates"]}' \
  --field enforce_admins=false \
  --field required_pull_request_reviews='{"required_approving_review_count":2,"dismiss_stale_reviews":true,"require_code_owner_reviews":true}' \
  --field restrictions='{"users":[],"teams":["tech-leads"]}' \
  --field allow_force_pushes=false \
  --field allow_deletions=false

# Configure develop branch protection
gh api repos/$REPO/branches/$DEVELOP_BRANCH/protection \
  --method PUT \
  --field required_status_checks='{"strict":true,"contexts":["continuous-integration","unit-tests"]}' \
  --field enforce_admins=false \
  --field required_pull_request_reviews='{"required_approving_review_count":1,"dismiss_stale_reviews":true}' \
  --field restrictions=null \
  --field allow_force_pushes=false \
  --field allow_deletions=false

echo "✅ Branch protection configured successfully"
```

## Initial Setup Commands

### Complete Setup Script

```bash
#!/bin/bash
# scripts/setup/initial-setup.sh

echo "🚀 Setting up CLAUDETECHMAP repository..."

# 1. Initialize git repository
git init
git remote add origin git@github.com:claudetechmap/claudetechmap.git

# 2. Create initial branch structure
git checkout -b main
git checkout -b develop

# 3. Setup Git LFS for large files
git lfs install
git lfs track "*.png" "*.jpg" "*.gif" "*.pdf" "*.zip"
git add .gitattributes

# 4. Install dependencies
echo "📦 Installing dependencies..."
npm install
cd backend && pip install -r requirements.txt && cd ..
cd visualization && npm install && cd ..

# 5. Setup Git hooks
echo "🪝 Setting up Git hooks..."
npx husky install
npx husky add .husky/pre-commit "npm run quality:check"
npx husky add .husky/pre-push "npm test"
npx husky add .husky/commit-msg 'npx --no -- commitlint --edit ${1}'

# 6. Create environment files
echo "🔧 Creating environment files..."
cp .env.example .env
cp .env.example .env.local

# 7. Initialize database
echo "💾 Initializing database..."
cd backend
python -c "from app import db; db.create_all()"
cd ..

# 8. Setup branch protection (requires GH CLI)
if command -v gh &> /dev/null; then
    echo "🔒 Configuring branch protection..."
    ./scripts/setup/configure-branch-protection.sh
fi

# 9. Run initial quality checks
echo "✅ Running initial quality checks..."
npm run quality:check

# 10. Create initial commit
git add .
git commit -m "chore: initial project setup

- Configure repository structure
- Setup development environment
- Add CI/CD pipelines
- Configure branch protection
- Add documentation templates

Co-authored-by: Claude <noreply@anthropic.com>"

echo "✨ CLAUDETECHMAP setup complete!"
echo "📝 Next steps:"
echo "  1. Update .env with your configuration"
echo "  2. Run 'npm run dev' to start development"
echo "  3. Visit http://localhost:5173 for the frontend"
echo "  4. Visit http://localhost:5000 for the backend"
```

### Quick Development Start

```bash
# Clone and setup
git clone git@github.com:claudetechmap/claudetechmap.git
cd claudetechmap
./scripts/setup/initial-setup.sh

# Start development
npm run dev

# Run tests
npm test

# Build for production
npm run build
docker-compose build
```

### Makefile Commands

```makefile
# Makefile
.PHONY: help setup dev test build deploy clean

help:
	@echo "CLAUDETECHMAP Development Commands"
	@echo "================================="
	@echo "make setup    - Initial project setup"
	@echo "make dev      - Start development servers"
	@echo "make test     - Run all tests"
	@echo "make build    - Build for production"
	@echo "make deploy   - Deploy to staging"
	@echo "make clean    - Clean generated files"

setup:
	@./scripts/setup/initial-setup.sh

dev:
	@npm run dev

test:
	@npm test

build:
	@npm run build
	@docker-compose build

deploy-staging:
	@./scripts/deploy.sh staging

deploy-production:
	@./scripts/deploy.sh production

clean:
	@rm -rf node_modules
	@rm -rf visualization/node_modules
	@rm -rf visualization/dist
	@rm -rf backend/__pycache__
	@rm -rf backend/.pytest_cache
	@rm -rf .coverage
	@rm -rf htmlcov
	@find . -name "*.pyc" -delete
	@find . -name ".DS_Store" -delete

docker-up:
	@docker-compose up -d

docker-down:
	@docker-compose down

docker-logs:
	@docker-compose logs -f

quality-check:
	@npm run quality:check

format:
	@npm run format
```

## Summary

This comprehensive Git setup guide provides:

1. **Structured Repository Layout** - Clear organization following CLAUDEMASTER patterns
2. **Robust Branching Strategy** - Git Flow with protection rules
3. **Automated CI/CD Pipeline** - Complete GitHub Actions workflow
4. **Quality Gates** - Enforced code quality standards
5. **CLAUDEMASTER Integration** - Seamless connection hooks
6. **Security Best Practices** - Protected branches and access control
7. **Developer Experience** - Automated setup and tooling
8. **Documentation Standards** - Comprehensive docs structure

The setup ensures CLAUDETECHMAP maintains high quality standards while integrating smoothly with the CLAUDEMASTER ecosystem. All configurations follow proven patterns from CLAUDEMASTER while being tailored for visualization-first development.