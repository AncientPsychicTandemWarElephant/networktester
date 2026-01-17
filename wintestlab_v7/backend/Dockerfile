# Multi-stage Docker build for WinTestLab v7 Backend
# Production-optimized with security best practices

# Base Python image with security updates
FROM python:3.11-slim-bookworm as base

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    DEBIAN_FRONTEND=noninteractive

# Install system dependencies and security updates
RUN apt-get update && apt-get install -y \
    # Essential packages
    curl \
    gcc \
    g++ \
    make \
    # PostgreSQL client
    postgresql-client \
    # Image processing libraries
    libjpeg-dev \
    libpng-dev \
    libwebp-dev \
    # Playwright dependencies
    libnss3 \
    libnspr4 \
    libatk-bridge2.0-0 \
    libdrm2 \
    libxkbcommon0 \
    libxcomposite1 \
    libxdamage1 \
    libxrandr2 \
    libgbm1 \
    libxss1 \
    libasound2 \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Create non-root user for security
RUN groupadd -r wintestlab && useradd --no-log-init -r -g wintestlab wintestlab

# Set working directory
WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install Playwright browsers (in separate layer for caching)
RUN playwright install chromium firefox webkit \
    && playwright install-deps

# ===== DEVELOPMENT STAGE =====
FROM base as development

# Install development dependencies
COPY requirements-dev.txt* ./
RUN if [ -f requirements-dev.txt ]; then pip install --no-cache-dir -r requirements-dev.txt; fi

# Create application directories
RUN mkdir -p /app/uploads /app/logs /app/tmp \
    && chown -R wintestlab:wintestlab /app

# Copy application code
COPY --chown=wintestlab:wintestlab . .

# Switch to non-root user
USER wintestlab

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8000/api/v1/health || exit 1

# Default command (development mode with hot reload)
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# ===== PRODUCTION STAGE =====
FROM base as production

# Production optimizations
ENV ENVIRONMENT=production \
    LOG_LEVEL=WARNING \
    DEBUG=false

# Create application directories with proper permissions
RUN mkdir -p /app/uploads /app/logs /app/tmp \
    && chown -R wintestlab:wintestlab /app

# Copy application code (production files only)
COPY --chown=wintestlab:wintestlab --exclude=.git \
     --exclude=.pytest_cache \
     --exclude=__pycache__ \
     --exclude=*.pyc \
     --exclude=tests \
     --exclude=.env* \
     . .

# Remove development files and optimize Python bytecode
RUN find . -type f -name "*.pyc" -delete \
    && find . -type d -name "__pycache__" -delete \
    && find . -type d -name ".pytest_cache" -delete \
    && python -m compileall . -q

# Switch to non-root user
USER wintestlab

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=60s --timeout=10s --start-period=120s --retries=3 \
    CMD curl -f http://localhost:8000/api/v1/health || exit 1

# Production command with Gunicorn
CMD ["gunicorn", "main:app", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", "--bind", "0.0.0.0:8000", "--access-logfile", "-", "--error-logfile", "-"]

# ===== TESTING STAGE =====
FROM development as testing

# Install test dependencies
COPY requirements-test.txt* ./
RUN if [ -f requirements-test.txt ]; then pip install --no-cache-dir -r requirements-test.txt; fi

# Copy test files
COPY --chown=wintestlab:wintestlab tests/ tests/

# Set test environment variables
ENV ENVIRONMENT=test \
    DATABASE_URL=postgresql+asyncpg://test:test@postgres:5432/wintestlab_test \
    REDIS_URL=redis://redis:6379/15

# Run tests by default
CMD ["python", "-m", "pytest", "tests/", "-v", "--tb=short"]