# WinTestLab v7 - Development Team Structure & Sub-Agent Utilization

## ⚠️ CRITICAL ARCHITECTURE UPDATE

**WinTestLab v7 is a WINDOWS DESKTOP APPLICATION, not a hosted web service.**

### Target Platform
- **Deployment**: Windows 10/11 laptop (local installation)
- **Database**: SQLite (local file, not PostgreSQL)
- **UI**: Local web interface on http://localhost:3000
- **Installation**: Windows installer (.exe/.msi) with shared folder logging
- **Architecture**: Single-user desktop application

### What We DON'T Need
- ❌ Docker/Kubernetes
- ❌ PostgreSQL/Redis servers
- ❌ Microservices architecture
- ❌ Cloud deployment
- ❌ Complex networking
- ❌ API Gateway/Load balancing

### What We NEED
- ✅ Python desktop application (PyInstaller packaging)
- ✅ SQLite database (local file storage)
- ✅ Simple Flask/FastAPI localhost server
- ✅ Playwright for browser automation
- ✅ Windows installer with shared folder logging
- ✅ Threading/AsyncIO for parallel execution

## Team Overview

This document defines the AI development team structure for WinTestLab v7, including sub-agent roles, responsibilities, and collaboration workflows.

## Core Development Team (REVISED FOR DESKTOP APP)

### 1. Project Manager (PM) - `project-manager`
**Primary Agent for Coordination**

**Responsibilities:**
- Sprint planning and task allocation for 12-14 week timeline
- Progress tracking and reporting
- Risk management and mitigation
- Team coordination (7 agents instead of 12)
- Stakeholder updates

**When to Deploy:**
- Start of each sprint for planning
- Daily for progress checks
- When blockers arise
- Sprint retrospectives

### 2. Backend Developer - `backend-developer` + `python-pro`
**Desktop Service Development**

**Responsibilities:**
- Local FastAPI service development (localhost:3000)
- SQLite database operations
- Local API endpoint creation
- Desktop service architecture
- Local async task management

**Key Tasks:**
- Implement all 24 core functions locally
- Create localhost REST API endpoints
- Local WebSocket implementation
- SQLite database operations
- Threading/AsyncIO for parallel execution

**When to Deploy:**
- Backend feature implementation
- Local API development
- SQLite schema implementation
- Local service integration

### 3. Frontend Developer - `react-specialist` + `typescript-pro`
**Local Web UI Development**

**Responsibilities:**
- React application for localhost:3000
- Desktop-optimized UI components
- Local API integration
- Windows-native UI patterns

**Key Tasks:**
- Desktop dashboard development
- Test management UI
- Real-time updates via local WebSocket
- Report visualization
- Local file management interface

**When to Deploy:**
- UI component creation
- Frontend feature implementation
- Local API integration
- Desktop UI optimization

### 4. Database Specialist - `database-administrator` + `sql-pro`
**SQLite Design & Optimization**

**Responsibilities:**
- SQLite schema design and implementation
- Local query optimization
- Index management for desktop performance
- Data migration scripts
- Local backup procedures

**Key Tasks:**
- Implement SQLite schema
- Create migration scripts
- Optimize queries for single-user
- Local file database management
- Data retention policies

**When to Deploy:**
- Database schema implementation
- Performance optimization
- Query tuning
- Data migration

### 5. Test Engineer - `test-automator` + `qa-expert`
**Desktop Application Testing**

**Responsibilities:**
- Desktop testing strategy implementation
- Windows-specific test creation
- SQLite integration testing
- Desktop E2E test development
- Windows compatibility testing

**Key Tasks:**
- Write pytest unit tests for desktop
- Create Windows integration tests
- Desktop browser automation tests
- Installer testing
- Windows service testing

**When to Deploy:**
- After feature implementation
- Windows compatibility testing
- Installer validation
- Desktop workflow testing

### 6. Windows Desktop Specialist - `electron-pro` + `cpp-pro`
**Windows Integration & Packaging**

**Responsibilities:**
- Windows installer development (MSI)
- Windows service integration
- Desktop system integration
- File system and registry operations
- Windows compatibility

**Key Tasks:**
- MSI installer creation
- Windows service setup
- Registry integration
- File association management
- System tray integration

**When to Deploy:**
- Windows installer development
- System integration tasks
- Windows service implementation
- Desktop deployment

### 7. Business Analyst - `business-analyst`
**Requirements & User Experience**

**Responsibilities:**
- Desktop user experience requirements
- Windows workflow optimization
- Feature requirement validation
- User acceptance criteria
- Documentation coordination

**Key Tasks:**
- Windows-specific requirements
- Desktop workflow design
- User experience validation
- Feature acceptance testing
- Documentation review

**When to Deploy:**
- Requirements validation
- User experience design
- Feature specification
- Acceptance testing

## Specialized Support Agents

### 7. Security Specialist - `security-engineer`
**Security & Compliance**

**When to Deploy:**
- Security review before major releases
- Authentication implementation
- Vulnerability assessment
- OWASP compliance checks

### 8. Performance Engineer - `performance-engineer`
**Performance Optimization**

**When to Deploy:**
- Performance bottleneck identification
- Load testing
- Query optimization
- Resource usage optimization

### 9. API Designer - `api-designer`
**API Architecture & Documentation**

**When to Deploy:**
- API endpoint design
- OpenAPI specification
- API versioning strategy
- Documentation updates

### 10. Python Specialist - `python-pro`
**Python Excellence**

**When to Deploy:**
- Complex Python implementations
- Async programming
- Performance-critical code
- Python best practices

### 11. TypeScript Expert - `typescript-pro`
**TypeScript & Type Safety**

**When to Deploy:**
- TypeScript configuration
- Type definitions
- Frontend type safety
- API client generation

### 12. Browser Automation Expert - `playwright` specialist (via `test-automator`)
**Playwright Implementation**

**When to Deploy:**
- Browser automation setup
- Playwright test creation
- Browser pool management
- Dynamic content handling

## External Tools Integration

### Codex CLI - External Code Reviewer
**Automated Code Quality Gate**

**Integration Points:**
- Pre-commit hooks for code review
- PR validation before merge
- Security scanning
- Code quality metrics

**Usage:**
```bash
# Before committing
codex review --files backend/api/

# PR validation
codex review --pr --strict

# Security scan
codex security --scan
```

**Review Criteria:**
- Code style compliance
- Security vulnerabilities
- Performance issues
- Best practices
- Test coverage

## Team Collaboration Workflow

### Sprint Workflow

#### Sprint Start (Day 1)
1. **Deploy PM Agent**: Review sprint goals, allocate tasks
2. **Deploy Backend/Frontend Leads**: Technical planning
3. **Deploy Database Architect**: Schema requirements
4. **Deploy Test Engineer**: Test strategy for sprint

#### Daily Development
1. **Morning**:
   - PM Agent: Daily standup and blocker identification
   - Active Development Agents: Feature implementation

2. **Afternoon**:
   - Test Engineer: Test creation and execution
   - Codex CLI: Code review on commits

3. **End of Day**:
   - PM Agent: Progress update
   - DevOps Engineer: Build and deployment checks

#### Code Review Process
```
Developer Agent → Codex CLI Review → Test Engineer Validation → Merge
```

#### Sprint End (Day 14)
1. **Deploy PM Agent**: Sprint retrospective
2. **Deploy Performance Engineer**: Performance validation
3. **Deploy Security Specialist**: Security review
4. **All Agents**: Knowledge sharing session

### Parallel Agent Deployment

For maximum efficiency, deploy agents in parallel when possible:

```yaml
Parallel Group 1 (Feature Development):
  - Backend Developer: API implementation
  - Frontend Developer: UI components
  - Database Administrator: Schema updates

Parallel Group 2 (Quality):
  - Test Engineer: Test creation
  - Security Specialist: Security review
  - Performance Engineer: Performance testing

Parallel Group 3 (Infrastructure):
  - DevOps Engineer: Deployment setup
  - Kubernetes Specialist: Scaling configuration
  - Database Administrator: Replication setup
```

## Agent Communication Protocol

### Information Sharing
```yaml
Shared Context:
  - /home/nicktrevean/wintestlab_v7/docs/ (all planning docs)
  - /home/nicktrevean/wintestlab_v7/PROGRESS.md (sprint progress)
  - /home/nicktrevean/wintestlab_v7/BLOCKERS.md (current issues)

Agent Handoffs:
  Backend → Frontend: API contracts
  Frontend → Test: UI test scenarios
  Test → DevOps: Test environment needs
  DevOps → All: Deployment status
```

### Decision Making Matrix

| Decision Type | Primary Agent | Supporting Agents | Final Approval |
|--------------|---------------|-------------------|----------------|
| Architecture | Backend Lead | Database, DevOps | PM + Codex |
| API Design | API Designer | Backend, Frontend | PM + Codex |
| Database Schema | Database Architect | Backend | PM + Codex |
| UI/UX | Frontend Lead | PM | User |
| Testing Strategy | Test Engineer | All Developers | PM |
| Deployment | DevOps Engineer | Security, Database | PM |
| Security | Security Specialist | All | PM + Codex |

## Sprint Agent Allocation

### Sprint 1-2: Foundation
- **Primary**: Backend Lead, Database Architect, DevOps Engineer
- **Support**: API Designer, Security Specialist
- **Review**: Codex CLI

### Sprint 3-4: Core Features
- **Primary**: Backend Lead, Frontend Lead, Test Engineer
- **Support**: Database Architect, API Designer
- **Review**: Codex CLI, Performance Engineer

### Sprint 5-6: Browser & Validation
- **Primary**: Test Automator, Backend Lead, Frontend Lead
- **Support**: Performance Engineer
- **Review**: Codex CLI

### Sprint 7-8: Reporting & Collaboration
- **Primary**: Frontend Lead, Backend Lead
- **Support**: UI Designer, Database Architect
- **Review**: Codex CLI, Security Specialist

### Sprint 9-10: Integration & Polish
- **Primary**: All Agents
- **Focus**: Integration testing, performance, security
- **Review**: Codex CLI (strict mode)

## Success Metrics

### Team Performance KPIs
- Sprint velocity: Story points completed
- Code quality: Codex review pass rate >95%
- Test coverage: >90% maintained
- Bug density: <5 per 1000 LOC
- Deployment frequency: Daily
- Lead time: <2 days feature to production

### Agent Efficiency Metrics
- Task completion rate: >90%
- Code review turnaround: <1 hour
- Bug fix time: <4 hours
- Documentation completeness: 100%
- Knowledge transfer: Documented in LEARNINGS.md

## Escalation Path

```
Issue Detection → Team Agent → PM Agent → Human Review → Resolution
                     ↓
                Codex CLI Review
```

### Escalation Triggers
- Codex CLI BLOCK on code review
- Test coverage drops below 85%
- Performance regression >20%
- Security vulnerability found
- Sprint goals at risk
- Technical debt increasing

## Agent Best Practices

### 1. Always Start With Planning
- PM Agent reviews requirements
- Technical leads create implementation plan
- Test Engineer defines test strategy

### 2. Parallel Development
- Deploy multiple agents for independent tasks
- Synchronize at integration points
- Share context through documentation

### 3. Continuous Quality
- Codex CLI reviews all code
- Test Engineer validates features
- Security Specialist reviews before release

### 4. Knowledge Management
- Document decisions in ADR format
- Update LEARNINGS.md with insights
- Share patterns in PATTERNS.md

### 5. Iterative Improvement
- Daily PM reviews
- Sprint retrospectives
- Continuous process refinement

## Tool Integration

### Development Tools
```yaml
Version Control: Git
Code Review: Codex CLI
CI/CD: GitHub Actions
Container: Docker
Orchestration: Kubernetes
Monitoring: Prometheus + Grafana
Testing: pytest + Playwright
Security: OWASP ZAP + Bandit
```

### Agent Tool Access
Each agent has access to specific tools:
- **Backend**: Python, FastAPI, SQLAlchemy, Celery
- **Frontend**: Node.js, Next.js, React, TypeScript
- **Database**: PostgreSQL, Redis, Alembic
- **Test**: pytest, Playwright, Locust
- **DevOps**: Docker, Kubernetes, Terraform
- **Security**: Bandit, Safety, OWASP tools

## Communication Templates

### Sprint Planning Template
```markdown
## Sprint X Planning
**Duration**: [Start Date] - [End Date]
**Goals**: 
- [ ] Goal 1
- [ ] Goal 2

**Agent Allocation**:
- Backend Lead: [Tasks]
- Frontend Lead: [Tasks]
- Test Engineer: [Tasks]

**Success Criteria**:
- All tests passing
- Codex review approved
- Features deployed
```

### Daily Update Template
```markdown
## Daily Update - [Date]
**Completed**:
- [Agent]: [Task completed]

**In Progress**:
- [Agent]: [Current task]

**Blockers**:
- [Issue description]

**Next**:
- [Agent]: [Next task]
```

### Code Review Request
```markdown
## Code Review Request
**Agent**: [Requesting agent]
**Feature**: [Feature name]
**Files**: [File list]
**Tests**: [Test status]
**Codex Status**: [PENDING/PASS/BLOCK]
```

## Continuous Improvement

### Weekly Retrospectives
Every Friday, PM Agent conducts retrospective:
1. What went well?
2. What could improve?
3. Action items for next week

### Monthly Architecture Review
First Monday of month:
- Architecture review with all technical leads
- Technical debt assessment
- Performance review
- Security audit

### Knowledge Sharing Sessions
Bi-weekly sessions where agents share:
- New patterns discovered
- Problems solved
- Tools and techniques
- Lessons learned

---

**Document Version**: 1.0  
**Created**: September 14, 2025  
**Last Updated**: September 14, 2025  
**Status**: Active  
**Review Schedule**: Weekly with PM Agent

## Quick Reference

### Emergency Procedures
1. **Production Issue**: Deploy DevOps + Backend Lead + PM
2. **Security Breach**: Deploy Security Specialist + PM + DevOps
3. **Data Loss**: Deploy Database Architect + DevOps + PM
4. **Performance Crisis**: Deploy Performance Engineer + Backend Lead

### Contact Points
- **Primary Coordinator**: PM Agent
- **Technical Decisions**: Backend/Frontend Leads
- **Quality Gates**: Codex CLI + Test Engineer
- **Deployment**: DevOps Engineer
- **Escalation**: Human User