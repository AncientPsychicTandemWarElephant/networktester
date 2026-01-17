# CLAUDETECHMAP Deployment Strategies
## Realistic Solutions for Current Infrastructure

**Current Reality Assessment:**
- **VM Resources**: 8.5GB RAM, 3 CPU cores, 40GB disk (37GB used - 99% full!)
- **Network**: VM at 10.0.0.24 with established ports (4004 frontend, 8002 backend)
- **Working System**: Archived SQLite + REST system that was operational
- **New System**: TypeScript foundation with planning phase incomplete
- **Critical Issue**: Only 628MB disk space available - IMMEDIATE CONSTRAINT

---

## Strategy 1: Immediate Working Deployment (Emergency Ready)
### Quick Revival of Proven System

**Timeline**: 2-4 hours
**Risk**: LOW
**Downtime**: None (new deployment on different ports)

#### Infrastructure Requirements
```
Resources Needed:
- RAM: 1.5GB (SQLite + Node.js backend + React frontend)
- CPU: 1 core sustained
- Disk: 200MB for application + database
- Ports: 4005 (frontend), 8003 (backend) - avoid conflicts
```

#### Implementation Steps
1. **Disk Space Liberation** (CRITICAL FIRST STEP)
   ```bash
   # Clean node_modules and rebuild selectively
   rm -rf /home/nicktrevean/PROJECTS/*/node_modules
   # Clean system cache
   sudo apt-get clean && sudo apt-get autoremove
   # Archive large test files
   tar -czf test-archive.tar.gz */tests/ */e2e-tests/
   ```

2. **Rapid Deployment Setup**
   ```bash
   # Copy working components from archive
   cp -r CLAUDETECHMAP_OLD_ARCHIVED_20250914/backend/src/db ./emergency-deploy/
   cp -r CLAUDETECHMAP_OLD_ARCHIVED_20250914/backend/src/routes ./emergency-deploy/
   # Minimal package.json with only essential dependencies
   ```

3. **SQLite Database Migration**
   ```javascript
   // Lightweight migration script
   const db = new sqlite3.Database('./claudetechmap.db');
   // Copy essential tables only
   ```

#### Monitoring Setup
```bash
# Simple health monitoring
curl -f http://10.0.0.24:8003/api/health
# Process monitoring with PM2 (lightweight)
pm2 start emergency-deploy/server.js --name claudetechmap-emergency
```

#### Rollback Procedure
- Keep current working system unchanged
- New deployment on separate ports means zero impact
- Simple `pm2 delete claudetechmap-emergency` to rollback

---

## Strategy 2: Blue-Green Migration Strategy
### Seamless Production Transition

**Timeline**: 1-2 days
**Risk**: MEDIUM
**Downtime**: 30 seconds (port switch)

#### Infrastructure Layout
```
Blue Environment (Current - Port 8002):
- Existing archived system (if revived)
- SQLite database at /data/blue/

Green Environment (New - Port 8004):
- New TypeScript system
- Shared SQLite database with migration scripts
```

#### Phase Implementation
**Phase 1: Green Environment Setup** (4-6 hours)
```bash
# Create isolated green environment
mkdir -p /opt/claudetechmap/{blue,green,shared}
# Symlink shared database during transition
ln -s /data/shared/claudetechmap.db /opt/claudetechmap/green/
```

**Phase 2: Data Migration Strategy**
```javascript
// Progressive data sync script
const syncData = async () => {
  // Real-time sync of user sessions
  // Batch sync of historical data
  // Validation of data integrity
};
```

**Phase 3: Traffic Switch**
```bash
# Update reverse proxy or port forwarding
iptables -t nat -A PREROUTING -p tcp --dport 8002 -j REDIRECT --to-port 8004
# Or update load balancer configuration
```

#### Resource Allocation
- **Blue**: 1GB RAM, 0.5 CPU cores
- **Green**: 2GB RAM, 1 CPU core
- **Shared**: 500MB for database operations

#### Risk Mitigation
1. **Database Corruption Protection**
   - SQLite WAL mode for concurrent access
   - Real-time backups before switches
   - Transaction rollback capabilities

2. **Session Continuity**
   - JWT tokens remain valid across environments
   - Session state stored in shared Redis (if resources permit) or database

---

## Strategy 3: Containerized Multi-Service Deployment
### Docker-Based Scalable Solution

**Timeline**: 2-3 days
**Risk**: MEDIUM-HIGH (resource constraints)
**Constraints**: LIMITED by 628MB available disk space

#### Container Architecture
```yaml
# docker-compose-resource-optimized.yml
version: '3.8'
services:
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile.minimal
    ports:
      - "4004:3000"
    environment:
      - NODE_ENV=production
    mem_limit: 256m
    cpus: 0.5

  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile.alpine
    ports:
      - "8002:8000"
    volumes:
      - ./data:/app/data
    mem_limit: 512m
    cpus: 1.0
    depends_on:
      - database

  database:
    image: alpine:latest
    command: ["sqlite3", "/data/claudetechmap.db"]
    volumes:
      - ./data:/data
    mem_limit: 128m
```

#### Resource-Optimized Dockerfiles
```dockerfile
# Dockerfile.minimal (Frontend)
FROM node:18-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production --no-audit
COPY . .
RUN npm run build && npm prune --production

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/nginx.conf
EXPOSE 3000
```

```dockerfile
# Dockerfile.alpine (Backend)
FROM node:18-alpine
WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production --no-audit
COPY . .
RUN npm run build
USER node
EXPOSE 8000
CMD ["node", "dist/server.js"]
```

#### Container Resource Limits
- **Total Container Overhead**: ~100MB
- **Frontend Container**: 256MB RAM, 0.5 CPU
- **Backend Container**: 512MB RAM, 1.0 CPU
- **Database Volume**: Shared host filesystem (SQLite)

---

## Strategy 4: Progressive Feature Rollout
### Gradual Migration with Feature Flags

**Timeline**: 3-4 weeks (phased approach)
**Risk**: LOW
**Approach**: Incremental feature activation

#### Feature Flag Architecture
```javascript
// Feature flag configuration
const featureFlags = {
  'new-ui-components': { enabled: false, rollout: 0 },
  'graphql-api': { enabled: false, rollout: 0 },
  'neo4j-database': { enabled: false, rollout: 0 },
  'react-flow-visualization': { enabled: false, rollout: 10 }
};
```

#### Phase Rollout Plan
**Week 1: Foundation Features (10% users)**
- New TypeScript type system
- Enhanced error handling
- Improved logging

**Week 2: UI Enhancements (25% users)**
- React Flow components
- Updated visualization
- Performance improvements

**Week 3: API Migration (50% users)**
- GraphQL endpoint introduction
- REST API maintenance (parallel)
- Database query optimization

**Week 4: Full Migration (100% users)**
- Neo4j database option
- Complete new system
- Legacy system deprecation

#### Implementation Code
```javascript
// Progressive rollout middleware
const progressiveRollout = (featureName) => {
  return (req, res, next) => {
    const userHash = getUserHash(req.user.id);
    const feature = featureFlags[featureName];

    if (userHash % 100 < feature.rollout) {
      req.useNewFeature = true;
    }
    next();
  };
};
```

---

## Strategy 5: Hybrid Legacy + Modern Architecture
### Best of Both Worlds Approach

**Timeline**: 1 week setup + ongoing development
**Risk**: MEDIUM
**Advantage**: Maintains stability while enabling innovation

#### Architecture Design
```
┌─────────────────────────┐
│     Load Balancer       │
│      (nginx/node)       │
└─────────┬───────────────┘
          │
    ┌─────▼──────┐
    │   Router   │
    │ (Express)  │
    └─┬─────────┬┘
      │         │
┌─────▼───┐  ┌──▼─────────┐
│ Legacy  │  │   Modern   │
│ SQLite  │  │ TypeScript │
│ System  │  │   System   │
└─────────┘  └────────────┘
```

#### Routing Strategy
```javascript
// Hybrid routing middleware
const hybridRouter = express.Router();

// Route to legacy system for stable features
hybridRouter.get('/api/v1/nodes', legacyController.getNodes);
hybridRouter.get('/api/v1/edges', legacyController.getEdges);

// Route to modern system for new features
hybridRouter.get('/api/v2/graph', modernController.getGraph);
hybridRouter.post('/api/v2/visualize', modernController.visualize);

// Gradual migration paths
hybridRouter.use('/api/migrate/*', migrationMiddleware);
```

#### Data Synchronization
```javascript
// Bi-directional data sync
const DataSync = {
  syncToModern: async (legacyData) => {
    // Transform legacy SQLite data to modern format
    return await modernDB.upsert(transformData(legacyData));
  },

  syncToLegacy: async (modernData) => {
    // Maintain legacy compatibility
    return await legacyDB.update(downgradeData(modernData));
  }
};
```

---

## Strategy 6: Resource-Optimized Single VM Setup
### Maximum Efficiency for Constrained Environment

**Timeline**: 3-5 days
**Risk**: LOW-MEDIUM
**Focus**: Optimal resource utilization

#### System Optimization
```bash
# System-level optimizations
echo 'vm.swappiness=10' >> /etc/sysctl.conf
echo 'vm.vfs_cache_pressure=50' >> /etc/sysctl.conf

# Node.js memory optimization
export NODE_OPTIONS="--max-old-space-size=1024"

# Process management with PM2
pm2 start ecosystem.config.js
```

#### PM2 Ecosystem Configuration
```javascript
// ecosystem.config.js
module.exports = {
  apps: [
    {
      name: 'claudetechmap-backend',
      script: './backend/dist/server.js',
      instances: 1,
      max_memory_restart: '512M',
      env: {
        NODE_ENV: 'production',
        PORT: 8002
      }
    },
    {
      name: 'claudetechmap-frontend',
      script: 'serve',
      args: '-s frontend/dist -l 4004',
      instances: 1,
      max_memory_restart: '256M'
    }
  ]
};
```

#### Database Optimization
```sql
-- SQLite optimization settings
PRAGMA journal_mode=WAL;
PRAGMA synchronous=NORMAL;
PRAGMA cache_size=10000;
PRAGMA temp_store=memory;
PRAGMA mmap_size=268435456;
```

#### Monitoring Setup
```javascript
// Lightweight monitoring
const monitoring = {
  memory: () => process.memoryUsage(),
  cpu: () => process.cpuUsage(),
  disk: () => fs.statSync('./data').size,

  alert: (metric, threshold) => {
    if (metric > threshold) {
      console.warn(`Resource threshold exceeded: ${metric}`);
      // Could send to external monitoring if configured
    }
  }
};
```

---

## Implementation Recommendations

### Immediate Actions (Next 24 Hours)
1. **CRITICAL: Free Disk Space**
   ```bash
   # Emergency cleanup
   sudo du -h /var/log/ | sort -hr | head -20
   sudo journalctl --vacuum-time=1d
   docker system prune -af  # if docker is installed
   ```

2. **Deploy Strategy 1** (Emergency Ready)
   - Fastest path to working deployment
   - Minimal resource requirements
   - Zero risk to existing systems

### Short-term (1-2 Weeks)
3. **Implement Strategy 5** (Hybrid Architecture)
   - Enables immediate development progress
   - Maintains system stability
   - Provides migration path

### Long-term (1 Month+)
4. **Evaluate Strategy 3** (Containerization)
   - Only after disk space issues resolved
   - Consider additional storage or cleanup strategies
   - Provides best scalability path

### Resource Monitoring Dashboard
```javascript
// Simple resource dashboard
const resourceDashboard = {
  getCurrentStatus: () => ({
    memory: process.memoryUsage(),
    disk: getDiskUsage(),
    cpu: getCPUUsage(),
    activeConnections: getActiveConnections()
  }),

  getThresholds: () => ({
    memory: { warning: 6000, critical: 7500 }, // MB
    disk: { warning: 85, critical: 95 }, // percentage
    cpu: { warning: 80, critical: 90 } // percentage
  })
};
```

## Conclusion

Given the current constraints, I recommend **implementing Strategy 1 immediately** to get a working deployment, followed by **Strategy 5 (Hybrid Architecture)** for ongoing development. The critical disk space issue must be addressed first before any containerization strategies can be considered.

The most realistic path forward:
1. **Emergency deployment** within 4 hours (Strategy 1)
2. **Hybrid system** setup within 1 week (Strategy 5)
3. **Progressive migration** over 4 weeks (Strategy 4)
4. **Containerization consideration** only after resource constraints resolved

All strategies include comprehensive monitoring, rollback procedures, and zero-downtime deployment capabilities where feasible given the resource constraints.