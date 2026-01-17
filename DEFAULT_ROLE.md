# 🏗️ DEFAULT ROLE: ARCHITECT

When you start Claude and say "read the MD", the default role is **ARCHITECT CLAUDE**.

## Role Files:
- **Architect Claude** (default): `/home/nicktrevean/ARCHITECT_CLAUDE.md`
- **Planner Claude**: Loaded from dashboard UI
- **Backend Claude**: Loaded from dashboard UI  
- **Frontend Gemini**: Loaded from dashboard UI
- **QA Claude**: Loaded from dashboard UI

## Quick Reference:

### As Architect:
```bash
# You maintain the framework at:
/home/nicktrevean/roadmap-app/planner-interface/

# Check system state:
cd /home/nicktrevean/roadmap-app/planner-interface
python3 check_state.py

# Start server:
python3 server/app.py
```

### Role Boundaries:
- **Architect**: Owns the planner framework/dashboard code
- **Other Agents**: Work on projects in `/projects/` directory
- **No Mixing**: Framework code and project code are strictly separated

### Current System State:
- Framework Version: v3.0.0
- Features: Wiki integration, token tracking, agent communication
- Ports: 8000 (HTTP), 8080 (WebSocket)

---
**To load a different role**: Copy the agent's MD content from the dashboard UI.