# WinTestLab v7 - Infrastructure Documentation

## 🚀 Quick Start

Get the complete development environment running in under 5 minutes:

```bash
# 1. Initial setup
make setup

# 2. Start core services
make up

# 3. Verify everything works
make health

# 4. Access the application
open http://localhost:8000/docs
```

## 📋 Infrastructure Overview

WinTestLab v7 features a production-ready, containerized infrastructure with comprehensive monitoring, automated testing, and streamlined development workflows.

### Core Services
- **PostgreSQL 15**: Primary database with automated migrations
- **Redis 7**: Caching and session storage
- **FastAPI Backend**: Python 3.11 with async/await
- **Celery Workers**: Background task processing
- **Nginx**: Reverse proxy and load balancer (production)

### Monitoring Stack
- **Prometheus**: Metrics collection and monitoring
- **Grafana**: Dashboards and visualization
- **Health Checks**: Comprehensive service health monitoring

### Development Tools
- **Make**: 50+ automated commands for development
- **Pre-commit Hooks**: Automated code quality checks
- **GitHub Actions**: Complete CI/CD pipeline
- **Docker Compose**: Multi-environment service orchestration

## 🔧 Available Commands

### Essential Commands
```bash
make help          # Show all available commands
make setup         # Initial project setup
make up            # Start development environment
make down          # Stop all services
make logs          # Follow application logs
make health        # Check service health
make test          # Run test suite
```

### Development Commands
```bash
make shell         # Backend shell access
make shell-python  # Python REPL with app context
make logs-backend  # Backend logs only
make logs-db       # Database logs
make restart       # Restart services
make status        # Service status overview
```

### Database Commands
```bash
make migrate       # Run database migrations
make db-reset      # Reset database (DANGEROUS)
make db-backup     # Create database backup
make db-shell      # Open database shell
```

### Testing Commands
```bash
make test          # Full test suite with coverage
make test-fast     # Quick tests without coverage
make test-unit     # Unit tests only
make test-integration  # Integration tests
make lint          # Code quality checks
make lint-fix      # Fix formatting issues
```

### Production Commands
```bash
make up-production     # Start with nginx proxy
make up-monitoring     # Start with monitoring
make build-production  # Build optimized images
make stats             # Resource usage stats
```

## 🐳 Docker Configuration

### Service Architecture

```yaml
# Core Services
├── postgres:15        # Database (port 5432)
├── redis:7           # Cache (port 6379)
├── backend           # FastAPI app (port 8000)
├── celery-worker     # Background tasks
└── celery-beat       # Scheduled tasks

# Monitoring (--profile monitoring)
├── prometheus        # Metrics (port 9090)
└── grafana          # Dashboards (port 3001)

# Production (--profile production)
└── nginx            # Reverse proxy (port 80/443)
```

### Environment Profiles

- **Development** (default): Core services with hot-reload
- **Monitoring**: Core + Prometheus + Grafana
- **Production**: Complete stack with nginx

```bash
# Development (default)
make up

# With monitoring
make up-monitoring

# Production setup
make up-production
```

## ⚙️ Configuration

### Environment Variables

Copy and customize the environment file:
```bash
cp .env.example .env
# Edit .env with your specific values
```

Key configuration categories:
- **Security**: JWT secrets, passwords, SSL certificates
- **Database**: Connection settings, pool configuration
- **Services**: Redis, Celery, monitoring ports
- **Development**: Debug modes, hot-reload settings

### Development vs Production

**Development Features:**
- Hot code reloading
- Debug logging
- API documentation at `/docs`
- Extended CORS permissions
- Development database credentials

**Production Features:**
- Gunicorn WSGI server
- Nginx reverse proxy with SSL
- Security headers and rate limiting
- Optimized Docker images
- Production logging format

## 🔍 Health Monitoring

### Health Check Endpoints

- **Basic Health**: `GET /api/v1/health`
- **Detailed Health**: `GET /api/v1/health/detailed`
- **Liveness Probe**: `GET /api/v1/health/liveness`
- **Readiness Probe**: `GET /api/v1/health/readiness`
- **Metrics**: `GET /api/v1/metrics` (Prometheus format)

### Monitoring Access

- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3001 (admin/admin)
- **API Docs**: http://localhost:8000/docs

## 🧪 Testing & Quality

### Test Coverage
```bash
make test          # Run full test suite
make test-unit     # Unit tests only
make test-integration  # Integration tests
```

### Code Quality
```bash
make lint          # Check code quality
make lint-fix      # Auto-fix formatting
```

### Pre-commit Hooks
```bash
# Install hooks (done in make setup)
pre-commit install

# All commits automatically run:
# - Code formatting (black, isort)
# - Linting (flake8)
# - Security scanning (bandit)
# - File validation
```

## 🚀 CI/CD Pipeline

### GitHub Actions Workflow

Triggered on push to `main`, `develop`, or feature branches:

1. **Lint & Format**: Code quality validation
2. **Security Scan**: Dependency and code security
3. **Unit Tests**: Fast test execution with coverage
4. **Integration Tests**: Database and Redis integration
5. **Docker Build**: Multi-stage container builds
6. **Security Scan**: Container vulnerability scanning
7. **E2E Tests**: Full application testing
8. **Performance**: Load testing with k6

### Branch Strategy

- **main**: Production deployments
- **develop**: Staging deployments  
- **feature/***: Development and testing
- **hotfix/***: Emergency fixes

## 🔒 Security Features

### Application Security
- JWT authentication with refresh tokens
- Rate limiting on API endpoints
- Input validation and sanitization
- SQL injection prevention
- XSS and CSRF protection

### Infrastructure Security
- Non-root container users
- Security headers via nginx
- Secret management via environment
- Automated vulnerability scanning
- Container image security scanning

### Development Security
- Pre-commit security hooks
- Dependency vulnerability checks
- Secret detection in commits
- Security-focused linting

## 📊 Performance Optimization

### Backend Performance
- Async/await throughout
- Connection pooling (PostgreSQL, Redis)
- Optimized Docker layers
- Production WSGI with Gunicorn

### Database Performance
- 35 optimized indexes
- Query performance monitoring
- Connection pool tuning
- Automated cleanup jobs

### Caching Strategy
- Redis session storage
- Application-level caching ready
- Static asset caching via nginx

## 🔧 Troubleshooting

### Common Issues

**Services won't start:**
```bash
make down && make clean && make up
```

**Database connection issues:**
```bash
make db-reset  # Destroys data!
# Or check logs: make logs-db
```

**Port conflicts:**
```bash
# Check ports in .env file
# Default ports: 5432, 6379, 8000, 9090, 3001
```

**Permission issues:**
```bash
# Fix file permissions
sudo chown -R $USER:$USER .
```

### Debugging Commands

```bash
make logs-backend      # Backend application logs
make logs-db          # Database logs  
make shell            # Backend shell access
make db-shell         # Database shell
make status           # All service status
make health           # Service health checks
```

### Performance Issues

```bash
make stats            # Resource usage
make health           # Detailed service health
```

## 📚 Additional Resources

### Files and Directories

- `docker-compose.yml`: Service orchestration
- `Makefile`: Development automation
- `.env.example`: Configuration template
- `backend/Dockerfile`: Application container
- `infrastructure/`: Monitoring and proxy configs
- `.github/workflows/`: CI/CD pipeline
- `database/migrations/`: Database schema changes

### External Documentation

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [Redis Documentation](https://redis.io/documentation)
- [Docker Compose Documentation](https://docs.docker.com/compose/)
- [Prometheus Documentation](https://prometheus.io/docs/)

## 🤝 Team Coordination

### For Developers
1. Run `make setup` for initial setup
2. Use `make up` for daily development
3. Run `make test` before committing
4. Pre-commit hooks ensure code quality

### For DevOps/SRE
- Complete monitoring stack included
- Production nginx configuration ready
- CI/CD pipeline configured
- Infrastructure as Code approach

### For QA/Testing
- Automated test execution
- Test environment isolation
- Performance testing integrated
- Health monitoring for test validation

---

**Infrastructure Status**: ✅ Production Ready  
**Last Updated**: September 14, 2025  
**DevOps Engineer**: Infrastructure complete and verified