#!/bin/bash
# CLAUDEMASTER-ready project setup script

PROJECT_NAME=$1
if [ -z "$PROJECT_NAME" ]; then
    echo "Usage: ./setup-new-project.sh <project-name>"
    exit 1
fi

# Create project structure
mkdir -p "$PROJECT_NAME"/{.claudemaster,frontend,backend,database,docs}

# Create CLAUDEMASTER metadata
cat > "$PROJECT_NAME/.claudemaster/project.json" << EOF
{
  "id": "proj-$(date +%s)",
  "name": "$PROJECT_NAME",
  "created": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
  "type": "web-application",
  "status": "active",
  "agents": [],
  "stack": {
    "frontend": ["react", "typescript", "vite"],
    "backend": ["node", "express", "typescript"],
    "database": ["postgresql"],
    "ports": {
      "frontend": 4000,
      "backend": 8001,
      "database": 5432
    }
  },
  "claudemaster": {
    "version": "1.0.0",
    "integrated": false,
    "ready": true
  }
}
EOF

# Create history tracking
cat > "$PROJECT_NAME/.claudemaster/history.json" << EOF
{
  "sessions": [],
  "total_sessions": 0,
  "last_updated": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")"
}
EOF

# Create CLAUDE.md
cat > "$PROJECT_NAME/CLAUDE.md" << EOF
# $PROJECT_NAME - AI Assistant Documentation

## Project Overview
- **Created**: $(date -u +"%Y-%m-%d")
- **Purpose**: [Add project description]
- **Stack**: React + Node + PostgreSQL
- **Ports**: Frontend (4000), Backend (8001), DB (5432)
- **CLAUDEMASTER Ready**: Yes

## Architecture Decisions
- [Document key decisions here]

## Development Sessions
### Session 1 - $(date -u +"%Y-%m-%d")
- Initial project setup with CLAUDEMASTER integration readiness
- Created project structure and metadata

## Integration Notes
This project is pre-configured for CLAUDEMASTER integration. When CLAUDEMASTER
is ready, it will automatically detect this project through the .claudemaster
directory and import all development history.
EOF

# Create .gitignore
cat > "$PROJECT_NAME/.gitignore" << EOF
node_modules/
dist/
build/
.env
.env.local
*.log
.DS_Store
coverage/
.vscode/
.idea/
EOF

# Create development tracking script
cat > "$PROJECT_NAME/.claudemaster/track-session.sh" << EOF
#!/bin/bash
# Track development session for CLAUDEMASTER

SESSION_ID="session-\$(date +%s)"
DESCRIPTION=\$1

if [ -z "\$DESCRIPTION" ]; then
    echo "Usage: ./track-session.sh \"Description of work done\""
    exit 1
fi

# Add session to history
node -e "
const fs = require('fs');
const history = JSON.parse(fs.readFileSync('.claudemaster/history.json'));
history.sessions.push({
    id: '\$SESSION_ID',
    date: new Date().toISOString(),
    agent: 'claude-terminal',
    description: '\$DESCRIPTION',
    timestamp: Date.now()
});
history.total_sessions++;
history.last_updated = new Date().toISOString();
fs.writeFileSync('.claudemaster/history.json', JSON.stringify(history, null, 2));
console.log('Session tracked: ' + '\$SESSION_ID');
"
EOF

chmod +x "$PROJECT_NAME/.claudemaster/track-session.sh"

echo "✅ Project '$PROJECT_NAME' created with CLAUDEMASTER integration ready!"
echo "📁 Location: $(pwd)/$PROJECT_NAME"
echo "🚀 Next steps:"
echo "   cd $PROJECT_NAME"
echo "   # Start development..."
echo "   ./.claudemaster/track-session.sh \"Description of work\""