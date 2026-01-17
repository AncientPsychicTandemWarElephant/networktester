# WinTestLab v7 - Gap Analysis Action Plan

## Overview

Based on the architecture review, this document outlines the action plan to address identified gaps before implementation.

## Priority 1: Critical Gaps (Must Fix Before Sprint 1)

### 1.1 Database Schema Fixes

#### Missing Foreign Key Relationships
```sql
-- Add missing environment relationship
ALTER TABLE test_executions 
ADD CONSTRAINT fk_execution_environment 
FOREIGN KEY (environment_id) REFERENCES environments(id);

-- Add missing user relationships
ALTER TABLE test_results
ADD COLUMN reviewed_by UUID REFERENCES users(id);

ALTER TABLE browser_sessions
ADD COLUMN created_by UUID REFERENCES users(id);
```

#### Composite Indexes for Performance
```sql
-- Critical composite indexes for common queries
CREATE INDEX idx_executions_plan_status_date 
ON test_executions(test_plan_id, status, created_at DESC);

CREATE INDEX idx_results_execution_status_date 
ON test_results(execution_id, status, completed_at DESC);

CREATE INDEX idx_artifacts_execution_type 
ON test_artifacts(execution_id, artifact_type);

CREATE INDEX idx_sessions_execution_status 
ON browser_sessions(execution_id, status);
```

#### Automated Data Retention
```sql
-- Automated cleanup function
CREATE OR REPLACE FUNCTION cleanup_old_artifacts()
RETURNS void AS $$
BEGIN
    -- Delete old artifacts based on retention policy
    DELETE FROM test_artifacts 
    WHERE created_at < NOW() - INTERVAL '1 day' * retention_days
    AND retention_days IS NOT NULL;
    
    -- Archive old test results
    INSERT INTO archive.test_results 
    SELECT * FROM test_results 
    WHERE created_at < NOW() - INTERVAL '90 days';
    
    DELETE FROM test_results 
    WHERE created_at < NOW() - INTERVAL '90 days';
END;
$$ LANGUAGE plpgsql;

-- Schedule cleanup job
SELECT cron.schedule('cleanup-artifacts', '0 2 * * *', 'SELECT cleanup_old_artifacts()');
```

### 1.2 Missing API Endpoints

#### ClaudeTechMap Endpoints
```yaml
# Add to API_SPECIFICATIONS.md

POST /api/v1/claudetechmap/d3-tests:
  description: Test D3.js visualizations
  request:
    visualization_url: string
    test_scenarios: array
  response:
    test_results: object
    screenshots: array

POST /api/v1/claudetechmap/tech-tree-validation:
  description: Validate technology tree state
  request:
    expected_state: object
    user_progress: object
  response:
    validation_results: object
    state_diff: object
```

#### WebSocket Authentication
```python
# WebSocket authentication implementation
from fastapi import WebSocket, Query, HTTPException
from jose import jwt, JWTError

async def authenticate_websocket(
    websocket: WebSocket,
    token: str = Query(...)
):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            await websocket.close(code=1008)
            raise HTTPException(status_code=401)
        return user_id
    except JWTError:
        await websocket.close(code=1008)
        raise HTTPException(status_code=401)
```

### 1.3 Resource Management

#### Browser Session Limits
```python
# Browser pool configuration
class BrowserPoolConfig:
    MAX_SESSIONS = 10
    MAX_PER_USER = 3
    SESSION_TIMEOUT = 300  # 5 minutes
    CLEANUP_INTERVAL = 60  # 1 minute
    
class BrowserSessionManager:
    def __init__(self):
        self.sessions = {}
        self.semaphore = asyncio.Semaphore(self.MAX_SESSIONS)
        
    async def acquire_session(self, user_id: str):
        user_sessions = self.get_user_sessions(user_id)
        if len(user_sessions) >= self.MAX_PER_USER:
            raise ResourceExhausted("Max sessions per user reached")
            
        async with self.semaphore:
            session = await self.create_session()
            self.sessions[session.id] = {
                "session": session,
                "user_id": user_id,
                "created_at": datetime.now()
            }
            return session
```

## Priority 2: Timeline Adjustments

### Revised Sprint Timeline

| Sprint | Original | Revised | Justification |
|--------|----------|---------|---------------|
| Sprint 1 | 2 weeks | 2 weeks | No change |
| Sprint 2 | 2 weeks | 2 weeks | No change |
| Sprint 3 | 2 weeks | 2 weeks | No change |
| Sprint 4 | 2 weeks | 2 weeks | No change |
| Sprint 5 | 2 weeks | **3 weeks** | Browser automation complexity |
| Sprint 6 | 2 weeks | **3 weeks** | Visual testing with OpenCV |
| Sprint 7 | 2 weeks | 2 weeks | No change |
| Sprint 8 | 2 weeks | **3 weeks** | WebRTC collaborative features |
| Sprint 9 | 2 weeks | 2 weeks | No change |
| Sprint 10 | 2 weeks | **3 weeks** | Extended for proper deployment |
| **Sprint 11** | - | **2 weeks** | Integration buffer |

**New Total Duration: 26 weeks** (was 20 weeks)

## Priority 3: Technical Risk Mitigation

### 3.1 Circuit Breaker Implementation
```python
from circuitbreaker import circuit

class CircuitBreakerConfig:
    FAILURE_THRESHOLD = 5
    RECOVERY_TIMEOUT = 60
    EXPECTED_EXCEPTION = (ConnectionError, TimeoutError)

@circuit(failure_threshold=5, recovery_timeout=60)
async def call_external_service(url: str):
    async with httpx.AsyncClient() as client:
        response = await client.get(url, timeout=5.0)
        return response.json()
```

### 3.2 Cache Invalidation Strategy
```python
class CacheInvalidation:
    def __init__(self, redis_client):
        self.redis = redis_client
        self.patterns = {
            "test_plan": "test_plan:*",
            "execution": "execution:*",
            "user": "user:*"
        }
    
    async def invalidate_test_plan(self, plan_id: str):
        # Invalidate specific plan
        await self.redis.delete(f"test_plan:{plan_id}")
        
        # Invalidate related lists
        await self.redis.delete("test_plans:list:*")
        
        # Invalidate user's plans
        user_id = await self.get_plan_owner(plan_id)
        await self.redis.delete(f"user:{user_id}:plans")
```

### 3.3 Deployment Configuration
```yaml
# docker-compose.production.yml
version: '3.8'

services:
  backend:
    image: wintestlab/backend:v7
    deploy:
      replicas: 3
      restart_policy:
        condition: on-failure
        delay: 5s
        max_attempts: 3
      resources:
        limits:
          cpus: '2'
          memory: 2G
        reservations:
          cpus: '1'
          memory: 1G
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s

  postgres:
    image: postgres:15
    deploy:
      placement:
        constraints:
          - node.role == manager
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./backups:/backups
    environment:
      POSTGRES_REPLICATION_MODE: master
      POSTGRES_REPLICATION_USER: replicator
      POSTGRES_REPLICATION_PASSWORD: ${REPLICATION_PASSWORD}

  postgres_replica:
    image: postgres:15
    deploy:
      replicas: 2
    environment:
      POSTGRES_REPLICATION_MODE: slave
      POSTGRES_MASTER_HOST: postgres
      POSTGRES_REPLICATION_USER: replicator
      POSTGRES_REPLICATION_PASSWORD: ${REPLICATION_PASSWORD}
```

## Priority 4: Documentation Completeness

### 4.1 API Versioning Strategy
```python
# api/versioning.py
from fastapi import APIRouter, Header
from typing import Optional

def get_api_version(
    accept: Optional[str] = Header(None),
    x_api_version: Optional[str] = Header(None)
) -> str:
    # Priority: explicit header > accept header > default
    if x_api_version:
        return x_api_version
    if accept and "version=" in accept:
        return accept.split("version=")[1].split(",")[0]
    return "v1"

# Usage
@router.get("/test-plans")
async def get_test_plans(version: str = Depends(get_api_version)):
    if version == "v1":
        return await get_test_plans_v1()
    elif version == "v2":
        return await get_test_plans_v2()
```

### 4.2 Disaster Recovery Procedures
```bash
#!/bin/bash
# disaster_recovery.sh

# 1. Database Recovery
restore_database() {
    echo "Restoring database from backup..."
    LATEST_BACKUP=$(ls -t /backups/*.backup | head -1)
    pg_restore -h localhost -U postgres -d wintestlab_v7 $LATEST_BACKUP
}

# 2. Redis Recovery
restore_redis() {
    echo "Restoring Redis from snapshot..."
    cp /backups/redis/dump.rdb /var/lib/redis/dump.rdb
    systemctl restart redis
}

# 3. Artifact Recovery
restore_artifacts() {
    echo "Restoring artifacts from S3..."
    aws s3 sync s3://wintestlab-artifacts-backup /artifacts/
}

# 4. Verify Recovery
verify_recovery() {
    curl -f http://localhost:8000/health || exit 1
    echo "Recovery successful"
}
```

### 4.3 Monitoring Configuration
```yaml
# prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'wintestlab-backend'
    static_configs:
      - targets: ['backend:8000']
    metrics_path: '/metrics'
  
  - job_name: 'postgres'
    static_configs:
      - targets: ['postgres-exporter:9187']
  
  - job_name: 'redis'
    static_configs:
      - targets: ['redis-exporter:9121']

# Alert rules
rule_files:
  - 'alerts.yml'

# alerts.yml
groups:
  - name: wintestlab
    rules:
      - alert: HighErrorRate
        expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.05
        annotations:
          summary: "High error rate detected"
      
      - alert: DatabaseConnectionPool
        expr: pg_stat_database_numbackends > 80
        annotations:
          summary: "Database connection pool nearly exhausted"
```

## Priority 5: Testing Strategy Refinements

### 5.1 Adjusted Coverage Targets
- **Unit Tests**: 90% (was 95%) - More realistic
- **Integration Tests**: 80% (unchanged)
- **E2E Tests**: Critical paths only (unchanged)

### 5.2 Security Scanning Tools
```yaml
# .github/workflows/security.yml
name: Security Scan

on: [push, pull_request]

jobs:
  security:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      
      - name: Run Bandit (Python Security)
        run: |
          pip install bandit
          bandit -r backend/ -f json -o bandit-report.json
      
      - name: Run Safety (Dependency Check)
        run: |
          pip install safety
          safety check --json > safety-report.json
      
      - name: Run OWASP ZAP
        uses: zaproxy/action-full-scan@v0.4.0
        with:
          target: 'http://localhost:8000'
      
      - name: Run Trivy (Container Security)
        uses: aquasecurity/trivy-action@master
        with:
          image-ref: 'wintestlab/backend:v7'
```

## Implementation Schedule

### Week 1: Database & API Fixes
- [ ] Apply database schema fixes
- [ ] Add missing API endpoints
- [ ] Implement WebSocket authentication
- [ ] Update API documentation

### Week 2: Resource Management & Caching
- [ ] Implement browser session limits
- [ ] Set up cache invalidation
- [ ] Configure connection pooling
- [ ] Add circuit breakers

### Week 3: Deployment & Monitoring
- [ ] Create production Docker configs
- [ ] Set up Prometheus monitoring
- [ ] Configure alerting rules
- [ ] Write disaster recovery procedures

### Week 4: Testing & Security
- [ ] Adjust test coverage targets
- [ ] Set up security scanning
- [ ] Create load testing environment
- [ ] Update CI/CD pipelines

### Week 5: Documentation & Review
- [ ] Complete all documentation gaps
- [ ] Review timeline adjustments
- [ ] Final architecture review
- [ ] Sprint 1 preparation

## Success Criteria

- [ ] All database relationships properly defined
- [ ] 100% API endpoint coverage for planned functions
- [ ] Resource limits implemented and tested
- [ ] Deployment configuration production-ready
- [ ] Security scanning integrated into CI/CD
- [ ] Documentation complete and reviewed
- [ ] Timeline realistic and approved

## Risk Register

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| Browser resource leaks | High | Medium | Implement strict timeouts and monitoring |
| Database performance | High | Low | Add read replicas and caching |
| WebRTC complexity | Medium | High | Consider simpler alternatives first |
| Timeline overrun | High | Medium | Added buffer sprint and adjusted estimates |

---

**Document Version**: 1.0  
**Created**: September 14, 2025  
**Status**: Ready for Execution  
**Review Date**: Before Sprint 1 start