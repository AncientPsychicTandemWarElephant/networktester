# WinTestLab v7 Database - Quick Start Guide

## 🚀 Getting Started

### Option 1: Quick Setup (Recommended)
```bash
# Initialize database with sample data
python3 init_db_standalone.py

# View database info
python3 init_db_standalone.py --info
```

### Option 2: Custom Location
```bash
# Create database at specific path
python3 init_db_standalone.py --database-path /path/to/my/database.db

# Force recreate existing database
python3 init_db_standalone.py --force
```

## 📊 What Gets Created

- **26 tables** with complete WinTestLab schema
- **2 sample users** (admin, tester)  
- **1 sample project** with 2 test cases
- **1 default environment** (Local)
- **7 system configuration** items
- **All indexes and triggers** for performance

## 🔌 Using in Code

### Simple Usage
```python
import sqlite3

# Connect to database
conn = sqlite3.connect("/home/user/.wintestlab/wintestlab.db")

# Query users
cursor = conn.execute("SELECT * FROM users")
users = cursor.fetchall()
print(f"Found {len(users)} users")

# Create new test plan
conn.execute("""
    INSERT INTO test_plans (name, description, test_type, status, created_by)
    VALUES (?, ?, ?, ?, ?)
""", ("My Test Plan", "Description", "E2E", "draft", 1))

conn.commit()
conn.close()
```

### Advanced Usage (When modules are available)
```python
# Will work when import issues are resolved
from database import initialize_database, create_user, create_project
from database.models import User, Project, TestType, UserRole

# Initialize
await initialize_database()

# Create user
user = User(username="developer", email="dev@test.com", role=UserRole.USER)
created_user = await create_user(user)

# Create project  
project = Project(name="API Tests", test_type=TestType.INTEGRATION)
created_project = await create_project(project)
```

## 📍 Database Location

- **Linux/Mac**: `~/.wintestlab/wintestlab.db`
- **Windows**: `%APPDATA%\WinTestLab\wintestlab.db`

## 📋 Core Tables Ready

1. **users** - Authentication and user management
2. **test_plans** - Test projects and plans  
3. **test_cases** - Individual test definitions
4. **test_executions** - Test run tracking
5. **environments** - Test environment configs

## 🛠️ Development Notes

- Database is **SQLite 3** with **WAL mode** enabled
- **Foreign keys** are enabled for referential integrity
- **Optimized indexes** created for performance
- **Auto-updating timestamps** via triggers
- **JSON fields** for flexible configuration storage

## 🚨 Troubleshooting

### Database Locked
```bash
# Kill any processes using the database
fuser /path/to/database.db
# Or restart the application
```

### Corrupt Database
```bash
# Recreate from scratch
python3 init_db_standalone.py --force
```

### Import Errors
- Use the **standalone script** for now: `init_db_standalone.py`
- Module imports will be fixed in Sprint 1 integration
- Raw SQLite connections work perfectly

---

**Status**: ✅ Ready for Sprint 1 Development  
**Contact**: Database Administrator  
**Documentation**: See `DATABASE_IMPLEMENTATION_SUMMARY.md` for complete details