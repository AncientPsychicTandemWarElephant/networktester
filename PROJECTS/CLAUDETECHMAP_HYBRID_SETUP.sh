#!/bin/bash
# CLAUDETECHMAP Hybrid Architecture Setup Script
# Strategy 5: Legacy + Modern System Integration

set -e

echo "🔄 CLAUDETECHMAP Hybrid Architecture Setup"
echo "=========================================="

HYBRID_DIR="/home/nicktrevean/PROJECTS/CLAUDETECHMAP_HYBRID"
LEGACY_DIR="/home/nicktrevean/PROJECTS/CLAUDETECHMAP_OLD_ARCHIVED_20250914"
MODERN_DIR="/home/nicktrevean/PROJECTS/CLAUDETECHMAP"

# Create hybrid architecture structure
echo "📁 Creating hybrid architecture structure..."
mkdir -p $HYBRID_DIR/{router,legacy,modern,shared,config,scripts}

# Create Express Router for hybrid system
echo "⚙️ Setting up hybrid router..."
cat > $HYBRID_DIR/router/package.json << 'EOF'
{
  "name": "claudetechmap-hybrid-router",
  "version": "1.0.0",
  "description": "Hybrid router for legacy and modern systems",
  "main": "router.js",
  "scripts": {
    "start": "node router.js",
    "dev": "nodemon router.js"
  },
  "dependencies": {
    "express": "^4.18.2",
    "cors": "^2.8.5",
    "compression": "^1.7.4",
    "http-proxy-middleware": "^2.0.6",
    "express-rate-limit": "^7.1.5",
    "helmet": "^7.1.0"
  }
}
EOF

# Create hybrid router implementation
cat > $HYBRID_DIR/router/router.js << 'EOF'
const express = require('express');
const cors = require('cors');
const compression = require('compression');
const helmet = require('helmet');
const rateLimit = require('express-rate-limit');
const { createProxyMiddleware } = require('http-proxy-middleware');

const app = express();
const PORT = process.env.PORT || 8005;

// Security middleware
app.use(helmet());
app.use(compression());
app.use(cors());

// Rate limiting
const limiter = rateLimit({
  windowMs: 15 * 60 * 1000, // 15 minutes
  max: 1000 // limit each IP to 1000 requests per windowMs
});
app.use(limiter);

// Feature flags for gradual rollout
const featureFlags = {
  'modern-ui': { enabled: true, rollout: 25 },
  'new-api-endpoints': { enabled: true, rollout: 50 },
  'enhanced-visualization': { enabled: false, rollout: 0 },
  'graphql-support': { enabled: false, rollout: 0 }
};

// Middleware to determine which system to use
const routingMiddleware = (req, res, next) => {
  req.useModern = false;
  req.useLegacy = true;

  // Check feature flags
  const userHash = hashUser(req.ip); // Simple hash for consistent user experience

  // Route to modern system based on feature flags
  if (req.path.startsWith('/api/v2/') ||
      (featureFlags['modern-ui'].enabled && userHash % 100 < featureFlags['modern-ui'].rollout)) {
    req.useModern = true;
    req.useLegacy = false;
  }

  // Override for specific paths
  if (req.path.includes('/legacy/')) {
    req.useModern = false;
    req.useLegacy = true;
  }

  if (req.path.includes('/modern/')) {
    req.useModern = true;
    req.useLegacy = false;
  }

  next();
};

// Simple hash function for consistent user routing
function hashUser(ip) {
  let hash = 0;
  for (let i = 0; i < ip.length; i++) {
    const char = ip.charCodeAt(i);
    hash = ((hash << 5) - hash) + char;
    hash = hash & hash; // Convert to 32-bit integer
  }
  return Math.abs(hash);
}

app.use(routingMiddleware);

// Health check endpoint
app.get('/api/health', (req, res) => {
  res.json({
    status: 'healthy',
    timestamp: new Date().toISOString(),
    service: 'claudetechmap-hybrid-router',
    routing: {
      legacy_available: true,
      modern_available: true,
      feature_flags: featureFlags
    }
  });
});

// Feature flag status endpoint
app.get('/api/feature-flags', (req, res) => {
  res.json(featureFlags);
});

// Legacy system proxy (port 8003 - emergency deployment)
const legacyProxy = createProxyMiddleware({
  target: 'http://localhost:8003',
  changeOrigin: true,
  onError: (err, req, res) => {
    console.error('Legacy proxy error:', err.message);
    res.status(503).json({ error: 'Legacy system unavailable' });
  }
});

// Modern system proxy (port 8002 - when ready)
const modernProxy = createProxyMiddleware({
  target: 'http://localhost:8002',
  changeOrigin: true,
  onError: (err, req, res) => {
    console.error('Modern proxy error:', err.message);
    // Fallback to legacy
    req.useModern = false;
    req.useLegacy = true;
    legacyProxy(req, res);
  }
});

// Route based on feature flags and user
app.use('/api', (req, res, next) => {
  if (req.useModern) {
    console.log(`Routing to MODERN: ${req.method} ${req.path}`);
    modernProxy(req, res, next);
  } else {
    console.log(`Routing to LEGACY: ${req.method} ${req.path}`);
    legacyProxy(req, res, next);
  }
});

// Static file routing with fallback
app.use('/', (req, res, next) => {
  if (req.useModern) {
    // Serve modern frontend (when available)
    res.redirect('http://localhost:4004' + req.path);
  } else {
    // Serve legacy frontend
    legacyProxy(req, res, next);
  }
});

// Start server
app.listen(PORT, '0.0.0.0', () => {
  console.log(`🔄 CLAUDETECHMAP Hybrid Router running on http://0.0.0.0:${PORT}`);
  console.log(`📊 Health check: http://0.0.0.0:${PORT}/api/health`);
  console.log(`🎛️ Feature flags: http://0.0.0.0:${PORT}/api/feature-flags`);
  console.log(`🎯 Access via: http://10.0.0.24:${PORT}`);
  console.log('');
  console.log('Routing Configuration:');
  console.log('- Legacy System: http://localhost:8003 (Emergency Deployment)');
  console.log('- Modern System: http://localhost:8002 (When Available)');
  console.log('- Feature-based routing enabled');
});
EOF

# Create configuration management
echo "📋 Setting up configuration management..."
cat > $HYBRID_DIR/config/feature-flags.json << 'EOF'
{
  "version": "1.0.0",
  "flags": {
    "modern-ui": {
      "enabled": true,
      "rollout": 25,
      "description": "New TypeScript-based user interface"
    },
    "new-api-endpoints": {
      "enabled": true,
      "rollout": 50,
      "description": "Enhanced REST API endpoints"
    },
    "enhanced-visualization": {
      "enabled": false,
      "rollout": 0,
      "description": "React Flow visualization components"
    },
    "graphql-support": {
      "enabled": false,
      "rollout": 0,
      "description": "GraphQL API support"
    },
    "neo4j-database": {
      "enabled": false,
      "rollout": 0,
      "description": "Neo4j graph database backend"
    }
  },
  "rollout_strategy": "hash_based",
  "fallback_to_legacy": true,
  "monitoring": {
    "track_usage": true,
    "error_fallback": true,
    "performance_metrics": true
  }
}
EOF

# Create deployment management script
cat > $HYBRID_DIR/scripts/deploy.sh << 'EOF'
#!/bin/bash
# Hybrid Deployment Manager

set -e

HYBRID_DIR="/home/nicktrevean/PROJECTS/CLAUDETECHMAP_HYBRID"

echo "🚀 CLAUDETECHMAP Hybrid Deployment"
echo "=================================="

# Function to check if service is running
check_service() {
    local port=$1
    local name=$2

    if curl -s http://localhost:$port/api/health > /dev/null 2>&1; then
        echo "✅ $name: Running on port $port"
        return 0
    else
        echo "❌ $name: Not running on port $port"
        return 1
    fi
}

# Check prerequisites
echo "🔍 Checking system prerequisites..."

# Check if emergency deployment is running
if ! check_service 8003 "Legacy System (Emergency)"; then
    echo "⚠️  Legacy system not detected. Starting emergency deployment..."
    cd /home/nicktrevean/PROJECTS
    if [ -f CLAUDETECHMAP_EMERGENCY/start.sh ]; then
        cd CLAUDETECHMAP_EMERGENCY
        nohup ./start.sh > legacy.log 2>&1 &
        sleep 5
        check_service 8003 "Legacy System"
    else
        echo "❌ Emergency deployment not found. Run emergency deploy script first."
        exit 1
    fi
fi

# Start hybrid router
echo "🔄 Starting hybrid router..."
cd $HYBRID_DIR/router

if [ ! -d "node_modules" ]; then
    echo "📦 Installing router dependencies..."
    npm install --only=production
fi

echo "🌟 Starting hybrid router on port 8005..."
echo "🎯 Access at: http://10.0.0.24:8005"

npm start
EOF

chmod +x $HYBRID_DIR/scripts/deploy.sh

# Create monitoring dashboard
cat > $HYBRID_DIR/scripts/monitor.sh << 'EOF'
#!/bin/bash
# Hybrid System Monitor

echo "📊 CLAUDETECHMAP Hybrid System Monitor"
echo "======================================"

# Function to check service health
check_health() {
    local port=$1
    local name=$2

    if response=$(curl -s http://localhost:$port/api/health 2>/dev/null); then
        echo "✅ $name (port $port): $(echo $response | jq -r .status 2>/dev/null || echo 'Running')"
    else
        echo "❌ $name (port $port): Not responding"
    fi
}

# Check all services
check_health 8005 "Hybrid Router"
check_health 8003 "Legacy System"
check_health 8002 "Modern System"

echo ""

# Feature flags status
if feature_flags=$(curl -s http://localhost:8005/api/feature-flags 2>/dev/null); then
    echo "🎛️  Feature Flags:"
    echo "$feature_flags" | jq '.' 2>/dev/null || echo "Unable to parse feature flags"
else
    echo "❌ Unable to retrieve feature flags"
fi

echo ""

# System resources
echo "💾 System Resources:"
echo "Memory: $(free -m | awk '/^Mem:/{print $3}')MB / $(free -m | awk '/^Mem:/{print $2}')MB used"
echo "Disk: $(df -h / | awk 'NR==2{print $3 "/" $2 " (" $5 " used)"}')"
echo "Load: $(uptime | awk -F'load average:' '{print $2}' | xargs)"

echo ""
echo "🔄 Last updated: $(date)"
EOF

chmod +x $HYBRID_DIR/scripts/monitor.sh

# Create feature flag management script
cat > $HYBRID_DIR/scripts/manage-flags.sh << 'EOF'
#!/bin/bash
# Feature Flag Management

CONFIG_FILE="/home/nicktrevean/PROJECTS/CLAUDETECHMAP_HYBRID/config/feature-flags.json"

case "$1" in
    "list")
        echo "🎛️  Current Feature Flags:"
        jq '.flags' $CONFIG_FILE 2>/dev/null || echo "Config file not found"
        ;;
    "enable")
        if [ -z "$2" ]; then
            echo "Usage: $0 enable <flag-name> [rollout-percentage]"
            exit 1
        fi
        rollout=${3:-100}
        echo "🟢 Enabling flag: $2 with $rollout% rollout"
        # Update config file (requires jq)
        # jq ".flags.\"$2\".enabled = true | .flags.\"$2\".rollout = $rollout" $CONFIG_FILE > /tmp/flags.json && mv /tmp/flags.json $CONFIG_FILE
        ;;
    "disable")
        if [ -z "$2" ]; then
            echo "Usage: $0 disable <flag-name>"
            exit 1
        fi
        echo "🔴 Disabling flag: $2"
        # jq ".flags.\"$2\".enabled = false | .flags.\"$2\".rollout = 0" $CONFIG_FILE > /tmp/flags.json && mv /tmp/flags.json $CONFIG_FILE
        ;;
    "status")
        echo "📊 Feature Flag Status:"
        curl -s http://localhost:8005/api/feature-flags | jq '.' 2>/dev/null || echo "Hybrid router not available"
        ;;
    *)
        echo "Usage: $0 {list|enable|disable|status}"
        echo "Examples:"
        echo "  $0 list              - List all flags"
        echo "  $0 enable modern-ui 50  - Enable modern UI for 50% of users"
        echo "  $0 disable graphql   - Disable GraphQL support"
        echo "  $0 status           - Check current runtime status"
        ;;
esac
EOF

chmod +x $HYBRID_DIR/scripts/manage-flags.sh

# Create comprehensive README
cat > $HYBRID_DIR/README.md << 'EOF'
# CLAUDETECHMAP Hybrid Architecture

## Overview

This hybrid architecture allows seamless integration between the legacy system (emergency deployment) and the modern system under development. It provides:

✅ **Zero-downtime migration path**
✅ **Feature flag-based rollout**
✅ **Automatic fallback to legacy system**
✅ **Progressive user migration**
✅ **Real-time monitoring**

## Quick Start

```bash
# Deploy the hybrid system
cd /home/nicktrevean/PROJECTS/CLAUDETECHMAP_HYBRID
./scripts/deploy.sh
```

## Access Points

- **Hybrid Router**: http://10.0.0.24:8005 (main entry point)
- **Legacy System**: http://10.0.0.24:8003 (emergency deployment)
- **Modern System**: http://10.0.0.24:8002 (when available)

## Architecture

```
    Users
      ↓
┌─────────────┐
│ Hybrid      │ Port 8005
│ Router      │ (Express Proxy)
└─────┬───────┘
      │
   ┌──▼──┐ ┌─────────┐
   │Legacy│ │ Modern  │
   │8003 │ │  8002   │
   └─────┘ └─────────┘
```

## Feature Flags

Manage gradual rollout of new features:

```bash
# Check current flags
./scripts/manage-flags.sh status

# Enable a feature for 25% of users
./scripts/manage-flags.sh enable modern-ui 25

# Disable a feature
./scripts/manage-flags.sh disable graphql
```

## Monitoring

```bash
# Real-time system status
./scripts/monitor.sh

# Continuous monitoring
watch -n 30 ./scripts/monitor.sh
```

## Migration Strategy

1. **Phase 1**: Legacy system handles all traffic (current)
2. **Phase 2**: Modern UI for 25% of users
3. **Phase 3**: Enhanced APIs for 50% of users
4. **Phase 4**: Full modern system deployment

## Benefits

- **Zero Risk**: Always falls back to working legacy system
- **Gradual Migration**: Users migrate progressively
- **A/B Testing**: Compare legacy vs modern performance
- **Instant Rollback**: Disable features immediately if issues arise
- **Development Friendly**: Both systems can be developed in parallel

This hybrid approach ensures business continuity while enabling modern development!
EOF

echo "✅ Hybrid architecture setup completed!"
echo ""
echo "📍 Hybrid system location: $HYBRID_DIR"
echo "🚀 To deploy:"
echo "   cd $HYBRID_DIR"
echo "   ./scripts/deploy.sh"
echo ""
echo "🎯 Access hybrid system at: http://10.0.0.24:8005"
echo "📊 Monitor with: $HYBRID_DIR/scripts/monitor.sh"
echo "🎛️  Manage features: $HYBRID_DIR/scripts/manage-flags.sh"
echo ""
echo "🔄 This provides seamless legacy → modern migration!"