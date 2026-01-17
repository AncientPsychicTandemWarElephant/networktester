# WinTestLab v7 - Desktop Application Testing Strategy

## Testing Philosophy

"Test the testers on Windows" - As a Windows desktop testing platform, WinTestLab v7 must demonstrate exceptional quality through comprehensive testing focused on local execution, Windows integration, and single-user workflows.

## Desktop Testing Pyramid

```
         /\
        /  \  Desktop E2E Tests (15%)
       /    \  - Critical desktop workflows
      /      \  - Windows integration testing
     /--------\
    /          \  Integration Tests (25%)  
   /            \  - SQLite operations
  /              \  - Local API testing
 /                \  - File system testing
/------------------\
/                    \  Unit Tests (60%)
/                      \  - Business logic
/                        \  - SQLite operations
/                          \  - Windows utilities
```

## Coverage Requirements

### Desktop Application Targets
- **Unit Test Coverage**: 90% minimum (reduced from cloud 95%)
- **Integration Test Coverage**: 75% minimum (reduced from cloud 80%)
- **Desktop E2E Coverage**: Critical paths 100%
- **Performance Benchmarks**: Local operations <50ms (p95)
- **Windows Compatibility**: Windows 10/11 covered

### Module-Specific Requirements

| Module | Unit | Integration | Desktop E2E | Performance |
|--------|------|-------------|-------------|-------------|
| Test Management | 90% | 80% | 100% | <25ms |
| Execution Engine | 90% | 85% | 100% | <50ms |
| Browser Automation | 85% | 80% | 100% | <100ms |
| Validation Engine | 95% | 75% | 90% | <50ms |
| Evidence Collection | 90% | 75% | 80% | <75ms |
| Reporting | 90% | 70% | 90% | <200ms |
| Human Collaboration | 85% | 75% | 100% | <50ms |
| Windows Integration | 90% | 85% | 100% | <25ms |

---

## 1. Unit Testing Strategy

### Framework & Tools for Desktop
```python
# pytest.ini - Desktop configuration
[tool:pytest]
minversion = 7.0
testpaths = tests/unit
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts = 
    --strict-markers
    --cov=app
    --cov-report=term-missing
    --cov-report=html
    --cov-fail-under=90
    --tb=short
    -v

markers =
    windows: Windows-specific tests
    sqlite: SQLite database tests
    filesystem: File system tests
    integration: Integration with Windows services
```

### SQLite Database Testing
```python
# tests/unit/test_sqlite_operations.py
import pytest
import sqlite3
import tempfile
import os
from pathlib import Path
from app.database.sqlite_manager import SQLiteManager

class TestSQLiteOperations:
    @pytest.fixture
    def temp_db_path(self):
        """Create temporary SQLite database for testing"""
        temp_dir = tempfile.mkdtemp()
        db_path = Path(temp_dir) / "test_wintestlab.db"
        yield str(db_path)
        # Cleanup
        if db_path.exists():
            os.unlink(db_path)
        os.rmdir(temp_dir)
    
    @pytest.fixture
    def sqlite_manager(self, temp_db_path):
        """SQLite manager with test database"""
        manager = SQLiteManager(temp_db_path)
        manager.initialize_schema()
        return manager
    
    async def test_create_test_plan_sqlite(self, sqlite_manager):
        # Arrange
        plan_data = {
            "name": "Desktop Test Plan",
            "test_type": "E2E",
            "status": "draft"
        }
        
        # Act
        result = await sqlite_manager.create_test_plan(plan_data)
        
        # Assert
        assert result.id is not None
        assert result.name == "Desktop Test Plan"
        assert result.test_type == "E2E"
    
    async def test_sqlite_transaction_rollback(self, sqlite_manager):
        # Test SQLite transaction behavior
        try:
            async with sqlite_manager.transaction():
                await sqlite_manager.create_test_plan({"name": "Test"})
                # Simulate error
                raise Exception("Rollback test")
        except Exception:
            pass
        
        # Verify rollback
        count = await sqlite_manager.count_test_plans()
        assert count == 0
    
    @pytest.mark.sqlite
    async def test_sqlite_foreign_keys(self, sqlite_manager):
        # Test foreign key constraints
        plan = await sqlite_manager.create_test_plan({"name": "Parent Plan"})
        case = await sqlite_manager.create_test_case({
            "test_plan_id": plan.id,
            "name": "Child Case"
        })
        
        # Delete parent - should cascade
        await sqlite_manager.delete_test_plan(plan.id)
        
        # Verify cascade delete
        case_exists = await sqlite_manager.get_test_case(case.id)
        assert case_exists is None
```

### Windows File System Testing
```python
# tests/unit/test_windows_filesystem.py
import pytest
import os
import tempfile
from pathlib import Path
from app.utils.windows_filesystem import WindowsFileManager

class TestWindowsFileSystem:
    @pytest.fixture
    def temp_artifacts_dir(self):
        """Create temporary artifacts directory"""
        temp_dir = tempfile.mkdtemp(prefix="wintestlab_")
        yield Path(temp_dir)
        # Cleanup
        import shutil
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    @pytest.fixture
    def file_manager(self, temp_artifacts_dir):
        return WindowsFileManager(temp_artifacts_dir)
    
    @pytest.mark.windows
    def test_create_artifact_directory(self, file_manager):
        # Act
        screenshot_dir = file_manager.create_artifact_directory("screenshots")
        
        # Assert
        assert screenshot_dir.exists()
        assert screenshot_dir.is_dir()
        assert "screenshots" in str(screenshot_dir)
    
    @pytest.mark.windows
    def test_windows_path_handling(self, file_manager):
        # Test Windows-specific path handling
        file_path = file_manager.get_artifact_path("test.png", "screenshots")
        
        # Should use Windows path separators
        assert "\\" in str(file_path) or file_path.is_absolute()
        assert file_path.suffix == ".png"
    
    @pytest.mark.windows
    def test_file_permissions_windows(self, file_manager, temp_artifacts_dir):
        # Create test file
        test_file = temp_artifacts_dir / "test.txt"
        test_file.write_text("test content")
        
        # Test Windows file permissions
        result = file_manager.check_file_permissions(test_file)
        assert result["readable"] is True
        assert result["writable"] is True
```

### Windows Registry Testing (if applicable)
```python
# tests/unit/test_windows_registry.py
import pytest
from unittest.mock import patch, MagicMock
from app.utils.windows_registry import RegistryManager

class TestWindowsRegistry:
    @pytest.fixture
    def registry_manager(self):
        return RegistryManager()
    
    @pytest.mark.windows
    @patch('winreg.OpenKey')
    @patch('winreg.QueryValueEx')
    def test_read_registry_value(self, mock_query, mock_open, registry_manager):
        # Arrange
        mock_key = MagicMock()
        mock_open.return_value = mock_key
        mock_query.return_value = ("test_value", 1)
        
        # Act
        result = registry_manager.read_value("HKEY_LOCAL_MACHINE", "SOFTWARE\\Test", "TestValue")
        
        # Assert
        assert result == "test_value"
        mock_open.assert_called_once()
        mock_query.assert_called_once_with(mock_key, "TestValue")
```

---

## 2. Integration Testing Strategy

### Local API Integration Tests
```python
# tests/integration/test_local_api.py
import pytest
from fastapi.testclient import TestClient
from app.main import app

class TestLocalAPIIntegration:
    @pytest.fixture
    def client(self):
        """Test client for local API"""
        return TestClient(app)
    
    @pytest.fixture
    def auth_headers(self, client):
        # Local desktop authentication
        response = client.post("/auth/login", json={
            "username": "admin",
            "password": "admin"  # Default desktop credentials
        })
        token = response.json()["data"]["access_token"]
        return {"Authorization": f"Bearer {token}"}
    
    def test_local_test_execution_flow(self, client, auth_headers):
        # 1. Create test plan (local SQLite)
        plan_response = client.post(
            "/api/v1/test-plans",
            json={"name": "Local Integration Test", "test_type": "E2E"},
            headers=auth_headers
        )
        assert plan_response.status_code == 201
        plan_id = plan_response.json()["data"]["id"]
        
        # 2. Add test case
        case_response = client.post(
            f"/api/v1/test-plans/{plan_id}/test-cases",
            json={
                "name": "Local Test Case",
                "steps": [{"action": "navigate", "target": "http://localhost:3000"}]
            },
            headers=auth_headers
        )
        assert case_response.status_code == 201
        
        # 3. Execute locally
        exec_response = client.post(
            "/api/v1/executions",
            json={"test_plan_id": plan_id, "environment": "local"},
            headers=auth_headers
        )
        assert exec_response.status_code == 202
        
        # 4. Check local results
        exec_id = exec_response.json()["data"]["execution_id"]
        result_response = client.get(
            f"/api/v1/executions/{exec_id}",
            headers=auth_headers
        )
        assert result_response.status_code == 200
```

### SQLite Integration Tests
```python
# tests/integration/test_sqlite_integration.py
import pytest
import tempfile
from pathlib import Path
from app.database.sqlite_manager import SQLiteManager
from app.services.test_service import TestService

class TestSQLiteIntegration:
    @pytest.fixture
    async def sqlite_db(self):
        """Integration test SQLite database"""
        temp_dir = tempfile.mkdtemp()
        db_path = Path(temp_dir) / "integration_test.db"
        
        manager = SQLiteManager(str(db_path))
        await manager.initialize_schema()
        yield manager
        
        # Cleanup
        await manager.close()
        import shutil
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def test_service(self, sqlite_db):
        return TestService(sqlite_db)
    
    async def test_complete_test_lifecycle(self, test_service):
        # Create test plan
        plan = await test_service.create_test_plan({
            "name": "Integration Test Plan",
            "test_type": "E2E"
        })
        
        # Add test cases
        case1 = await test_service.create_test_case({
            "test_plan_id": plan.id,
            "name": "Test Case 1",
            "steps": [{"action": "click", "target": "#button"}]
        })
        
        # Execute test plan
        execution = await test_service.execute_test_plan(plan.id)
        
        # Verify results stored in SQLite
        results = await test_service.get_test_results(execution.id)
        assert len(results) > 0
        assert results[0].test_case_id == case1.id
    
    async def test_sqlite_performance_constraints(self, sqlite_db):
        # Test SQLite performance under load
        import time
        import asyncio
        
        start_time = time.time()
        
        # Create multiple test plans concurrently
        tasks = []
        for i in range(100):
            task = sqlite_db.create_test_plan({
                "name": f"Performance Test {i}",
                "test_type": "UNIT"
            })
            tasks.append(task)
        
        await asyncio.gather(*tasks)
        
        duration = time.time() - start_time
        assert duration < 5.0  # Should complete within 5 seconds
```

### Local File System Integration
```python
# tests/integration/test_filesystem_integration.py
import pytest
import tempfile
from pathlib import Path
from app.services.artifact_service import ArtifactService
from app.utils.windows_filesystem import WindowsFileManager

class TestFileSystemIntegration:
    @pytest.fixture
    def artifacts_root(self):
        temp_dir = tempfile.mkdtemp(prefix="wintestlab_artifacts_")
        yield Path(temp_dir)
        import shutil
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    @pytest.fixture
    def artifact_service(self, artifacts_root):
        file_manager = WindowsFileManager(artifacts_root)
        return ArtifactService(file_manager)
    
    async def test_screenshot_storage_workflow(self, artifact_service):
        # Simulate taking a screenshot
        screenshot_data = b"fake_png_data"
        
        # Store screenshot
        artifact = await artifact_service.store_screenshot(
            execution_id=1,
            test_result_id=1,
            screenshot_data=screenshot_data,
            filename="test_failure.png"
        )
        
        # Verify file exists
        assert Path(artifact.file_path).exists()
        assert Path(artifact.file_path).stat().st_size > 0
    
    async def test_artifact_cleanup_workflow(self, artifact_service):
        # Create old artifacts
        old_artifact = await artifact_service.store_log_file(
            execution_id=1,
            log_data="old log content",
            filename="old_test.log"
        )
        
        # Set old timestamp
        old_path = Path(old_artifact.file_path)
        import os, time
        old_time = time.time() - (35 * 24 * 60 * 60)  # 35 days ago
        os.utime(old_path, (old_time, old_time))
        
        # Run cleanup
        cleaned_count = await artifact_service.cleanup_old_artifacts(retention_days=30)
        
        # Verify cleanup
        assert cleaned_count > 0
        assert not old_path.exists()
```

---

## 3. Desktop End-to-End Testing Strategy

### Playwright Desktop Browser Testing
```python
# tests/e2e/test_desktop_workflows.py
import pytest
from playwright.async_api import async_playwright
import subprocess
import time

class TestDesktopWorkflows:
    @pytest.fixture
    async def desktop_app(self):
        """Start WinTestLab desktop application"""
        # Start the desktop app
        process = subprocess.Popen([
            "WinTestLab.exe", 
            "--test-mode",
            "--port=3001"
        ])
        
        # Wait for app to start
        time.sleep(5)
        
        yield "http://localhost:3001"
        
        # Cleanup
        process.terminate()
        process.wait()
    
    @pytest.fixture
    async def browser(self):
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)  # Show browser for desktop testing
            yield browser
            await browser.close()
    
    async def test_complete_desktop_test_workflow(self, browser, desktop_app):
        page = await browser.new_page()
        
        # 1. Connect to desktop app
        await page.goto(desktop_app)
        
        # 2. Login (desktop credentials)
        await page.fill("#username", "admin")
        await page.fill("#password", "admin")
        await page.click("#login-button")
        
        # 3. Create test plan
        await page.click("text=New Test Plan")
        await page.fill("#plan-name", "Desktop E2E Test")
        await page.select("#test-type", "E2E")
        await page.click("text=Create")
        
        # 4. Add test case
        await page.click("text=Add Test Case")
        await page.fill("#case-name", "Desktop Login Test")
        await page.fill("#steps", json.dumps([
            {"action": "navigate", "target": "http://example.com"},
            {"action": "click", "target": "#login"},
            {"action": "type", "target": "#username", "value": "test"}
        ]))
        await page.click("text=Save")
        
        # 5. Execute test
        await page.click("text=Execute")
        await page.wait_for_selector("text=Execution Started")
        
        # 6. Wait for completion (desktop should be faster)
        await page.wait_for_selector("text=Completed", timeout=60000)
        
        # 7. Verify local report
        await page.click("text=View Report")
        pass_rate = await page.text_content(".pass-rate")
        assert "100%" in pass_rate
        
        # 8. Check artifacts saved locally
        await page.click("text=Artifacts")
        screenshots = await page.query_selector_all(".artifact-screenshot")
        assert len(screenshots) > 0
```

### Windows Desktop Integration Testing
```python
# tests/e2e/test_windows_integration.py
import pytest
import subprocess
import psutil
from pathlib import Path

class TestWindowsIntegration:
    @pytest.mark.windows
    def test_windows_service_installation(self):
        """Test Windows service installation and management"""
        # Test service installation (requires admin rights)
        result = subprocess.run([
            "sc", "query", "WinTestLabService"
        ], capture_output=True, text=True)
        
        # Service should be queryable
        assert result.returncode == 0 or "does not exist" in result.stderr
    
    @pytest.mark.windows
    def test_windows_registry_integration(self):
        """Test registry entries for application"""
        try:
            import winreg
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"SOFTWARE\WinTestLab"
            )
            
            # Should have installation path
            install_path, _ = winreg.QueryValueEx(key, "InstallPath")
            assert Path(install_path).exists()
            
            winreg.CloseKey(key)
        except WindowsError:
            pytest.skip("Registry key not found - app not installed")
    
    @pytest.mark.windows
    def test_file_system_permissions(self):
        """Test Windows file system permissions"""
        app_data = Path.home() / "AppData" / "Roaming" / "WinTestLab"
        
        if app_data.exists():
            # Should be able to read/write in app data directory
            test_file = app_data / "permission_test.txt"
            test_file.write_text("permission test")
            assert test_file.read_text() == "permission test"
            test_file.unlink()
    
    @pytest.mark.windows
    def test_windows_compatibility(self):
        """Test Windows version compatibility"""
        import platform
        
        windows_version = platform.win32_ver()
        major_version = int(windows_version[1].split('.')[0])
        
        # Should support Windows 10 and 11
        assert major_version >= 10, f"Unsupported Windows version: {windows_version}"
```

### MSI Installer Testing
```python
# tests/e2e/test_installer.py
import pytest
import subprocess
import tempfile
from pathlib import Path

class TestMSIInstaller:
    @pytest.mark.windows
    @pytest.mark.installer
    def test_msi_installation(self):
        """Test MSI installer functionality"""
        msi_path = Path("dist/WinTestLab_Setup.msi")
        
        if not msi_path.exists():
            pytest.skip("MSI installer not found")
        
        # Test installation
        install_result = subprocess.run([
            "msiexec", "/i", str(msi_path),
            "/quiet", "/norestart"
        ], capture_output=True)
        
        assert install_result.returncode == 0
        
        # Verify installation
        program_files = Path("C:/Program Files/WinTestLab")
        assert program_files.exists()
        assert (program_files / "WinTestLab.exe").exists()
        
        # Test uninstallation
        uninstall_result = subprocess.run([
            "msiexec", "/x", str(msi_path),
            "/quiet", "/norestart"
        ], capture_output=True)
        
        assert uninstall_result.returncode == 0
```

---

## 4. Performance Testing Strategy (Local)

### Local Performance Benchmarks
```python
# tests/performance/test_local_performance.py
import pytest
import time
import asyncio
from app.services.test_service import TestService

class TestLocalPerformance:
    @pytest.mark.performance
    async def test_sqlite_query_performance(self, test_service):
        """Test SQLite query performance"""
        # Create test data
        plan = await test_service.create_test_plan({
            "name": "Performance Test Plan"
        })
        
        # Create 1000 test cases
        for i in range(1000):
            await test_service.create_test_case({
                "test_plan_id": plan.id,
                "name": f"Test Case {i}"
            })
        
        # Test query performance
        start_time = time.time()
        test_cases = await test_service.get_test_cases(plan.id)
        query_time = (time.time() - start_time) * 1000
        
        assert len(test_cases) == 1000
        assert query_time < 100  # Should complete within 100ms
    
    @pytest.mark.performance
    async def test_local_file_operations_performance(self, artifact_service):
        """Test local file operations performance"""
        start_time = time.time()
        
        # Create 100 screenshots
        tasks = []
        for i in range(100):
            task = artifact_service.store_screenshot(
                execution_id=1,
                test_result_id=i,
                screenshot_data=b"fake_data" * 1000,  # 1KB each
                filename=f"screenshot_{i}.png"
            )
            tasks.append(task)
        
        await asyncio.gather(*tasks)
        
        duration = (time.time() - start_time) * 1000
        assert duration < 5000  # Should complete within 5 seconds
    
    @pytest.mark.performance
    async def test_desktop_app_startup_time(self):
        """Test desktop application startup performance"""
        import subprocess
        
        start_time = time.time()
        
        process = subprocess.Popen([
            "WinTestLab.exe",
            "--test-mode",
            "--quick-start"
        ])
        
        # Wait for app to respond
        import requests
        for _ in range(30):  # 30 second timeout
            try:
                response = requests.get("http://localhost:3000/health", timeout=1)
                if response.status_code == 200:
                    break
            except requests.RequestException:
                time.sleep(1)
        
        startup_time = (time.time() - start_time) * 1000
        
        process.terminate()
        process.wait()
        
        assert startup_time < 10000  # Should start within 10 seconds
```

### Resource Usage Monitoring
```python
# tests/performance/test_resource_usage.py
import pytest
import psutil
import time

class TestResourceUsage:
    @pytest.mark.performance
    def test_memory_usage_limits(self):
        """Test memory usage stays within limits"""
        # Find WinTestLab process
        wintestlab_processes = []
        for proc in psutil.process_iter(['pid', 'name']):
            if 'wintestlab' in proc.info['name'].lower():
                wintestlab_processes.append(proc)
        
        if not wintestlab_processes:
            pytest.skip("WinTestLab process not running")
        
        # Monitor memory usage
        for proc in wintestlab_processes:
            memory_info = proc.memory_info()
            memory_mb = memory_info.rss / 1024 / 1024
            
            # Should not exceed 500MB under normal conditions
            assert memory_mb < 500, f"Memory usage too high: {memory_mb:.1f}MB"
    
    @pytest.mark.performance
    def test_cpu_usage_limits(self):
        """Test CPU usage stays reasonable"""
        # Monitor CPU usage over 30 seconds
        cpu_measurements = []
        
        for _ in range(30):
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_measurements.append(cpu_percent)
        
        avg_cpu = sum(cpu_measurements) / len(cpu_measurements)
        
        # Average CPU usage should not exceed 25%
        assert avg_cpu < 25, f"Average CPU usage too high: {avg_cpu:.1f}%"
```

---

## 5. Windows-Specific Testing

### Windows Service Testing
```python
# tests/windows/test_service.py
import pytest
import subprocess
import time

class TestWindowsService:
    @pytest.mark.windows
    @pytest.mark.service
    def test_service_lifecycle(self):
        """Test Windows service start/stop/restart"""
        service_name = "WinTestLabService"
        
        # Test service status
        result = subprocess.run([
            "sc", "query", service_name
        ], capture_output=True, text=True)
        
        if result.returncode != 0:
            pytest.skip("Service not installed")
        
        # Test service stop
        stop_result = subprocess.run([
            "sc", "stop", service_name
        ], capture_output=True, text=True)
        
        time.sleep(2)
        
        # Test service start
        start_result = subprocess.run([
            "sc", "start", service_name
        ], capture_output=True, text=True)
        
        assert start_result.returncode == 0
        
        # Verify service is running
        query_result = subprocess.run([
            "sc", "query", service_name
        ], capture_output=True, text=True)
        
        assert "RUNNING" in query_result.stdout
```

### Windows Event Log Testing
```python
# tests/windows/test_event_logging.py
import pytest
try:
    import win32evtlog
    import win32evtlogutil
    WINDOWS_AVAILABLE = True
except ImportError:
    WINDOWS_AVAILABLE = False

class TestWindowsEventLogging:
    @pytest.mark.skipif(not WINDOWS_AVAILABLE, reason="Windows event log not available")
    @pytest.mark.windows
    def test_application_event_logging(self):
        """Test application writes to Windows Event Log"""
        # Trigger an event in the application
        from app.logging.windows_logger import WindowsEventLogger
        
        logger = WindowsEventLogger("WinTestLab")
        logger.log_info("Test event from unit test")
        
        # Check if event was written
        hand = win32evtlog.OpenEventLog(None, "Application")
        
        try:
            events = win32evtlog.ReadEventLog(
                hand,
                win32evtlog.EVENTLOG_BACKWARDS_READ | win32evtlog.EVENTLOG_SEQUENTIAL_READ,
                0
            )
            
            # Look for our test event in recent events
            test_event_found = False
            for event in events[:10]:  # Check last 10 events
                if "WinTestLab" in str(event.SourceName):
                    test_event_found = True
                    break
            
            assert test_event_found
            
        finally:
            win32evtlog.CloseEventLog(hand)
```

---

## 6. Security Testing (Desktop Focus)

### Local Security Testing
```python
# tests/security/test_desktop_security.py
import pytest
from pathlib import Path
import stat

class TestDesktopSecurity:
    @pytest.mark.security
    def test_file_permissions_security(self):
        """Test secure file permissions on artifacts"""
        app_data = Path.home() / "AppData" / "Roaming" / "WinTestLab"
        
        if not app_data.exists():
            pytest.skip("Application data directory not found")
        
        # Check database file permissions
        db_file = app_data / "wintestlab.db"
        if db_file.exists():
            file_stat = db_file.stat()
            
            # On Windows, check that file is not world-readable
            # This is a simplified check
            assert file_stat.st_mode & stat.S_IROTH == 0
    
    @pytest.mark.security
    def test_sql_injection_prevention(self, test_service):
        """Test SQLite injection prevention"""
        malicious_input = "'; DROP TABLE test_plans; --"
        
        # Should not cause SQL injection
        plan = await test_service.create_test_plan({
            "name": malicious_input,
            "test_type": "E2E"
        })
        
        # Plan should be created with escaped input
        assert plan.name == malicious_input
        
        # Verify tables still exist
        plans = await test_service.get_test_plans()
        assert len(plans) >= 1
    
    @pytest.mark.security
    def test_path_traversal_prevention(self, artifact_service):
        """Test path traversal prevention in file operations"""
        malicious_filename = "../../../../../../etc/passwd"
        
        # Should not allow path traversal
        with pytest.raises(ValueError):
            await artifact_service.store_screenshot(
                execution_id=1,
                test_result_id=1,
                screenshot_data=b"test",
                filename=malicious_filename
            )
```

---

## 7. Test Data Management (Local)

### SQLite Test Data Factory
```python
# tests/factories/sqlite_factories.py
import factory
from faker import Faker
from datetime import datetime, timedelta
import random

fake = Faker()

class TestPlanFactory(factory.Factory):
    class Meta:
        model = dict  # SQLite uses dictionaries
    
    name = factory.LazyAttribute(lambda x: f"Test Plan {fake.word()}")
    description = factory.LazyAttribute(lambda x: fake.text(max_nb_chars=200))
    test_type = factory.Iterator(["UNIT", "INTEGRATION", "E2E", "PERFORMANCE"])
    status = factory.Iterator(["draft", "active", "archived"])
    created_at = factory.LazyAttribute(lambda x: datetime.now().isoformat())

class TestCaseFactory(factory.Factory):
    class Meta:
        model = dict
    
    name = factory.LazyAttribute(lambda x: f"Test Case {fake.sentence(nb_words=3)}")
    description = factory.LazyAttribute(lambda x: fake.text())
    priority = factory.LazyAttribute(lambda x: random.randint(1, 10))
    steps = factory.LazyAttribute(lambda x: [
        {"action": "navigate", "target": fake.url()},
        {"action": "click", "target": f"#{fake.word()}"},
        {"action": "type", "target": f"#{fake.word()}", "value": fake.word()}
    ])
    expected_results = factory.LazyAttribute(lambda x: [
        {"condition": "element_visible", "target": f"#{fake.word()}"}
    ])

# Usage in tests
def create_test_data(sqlite_manager, num_plans=5, cases_per_plan=3):
    """Create test data for local testing"""
    plans = []
    for _ in range(num_plans):
        plan_data = TestPlanFactory()
        plan = await sqlite_manager.create_test_plan(plan_data)
        
        for _ in range(cases_per_plan):
            case_data = TestCaseFactory(test_plan_id=plan.id)
            await sqlite_manager.create_test_case(case_data)
        
        plans.append(plan)
    
    return plans
```

### Local Test Data Cleanup
```python
# tests/conftest.py - Desktop test configuration
import pytest
import tempfile
import shutil
from pathlib import Path

@pytest.fixture(scope="session")
def test_artifacts_dir():
    """Session-level artifacts directory for testing"""
    temp_dir = tempfile.mkdtemp(prefix="wintestlab_test_")
    yield Path(temp_dir)
    shutil.rmtree(temp_dir, ignore_errors=True)

@pytest.fixture(autouse=True)
async def cleanup_test_data(sqlite_manager):
    """Automatic test data cleanup"""
    yield
    
    # Clean up test data after each test
    await sqlite_manager.execute(
        "DELETE FROM test_results WHERE id IN "
        "(SELECT tr.id FROM test_results tr "
        " JOIN test_executions te ON tr.execution_id = te.id "
        " WHERE te.created_at > datetime('now', '-1 hour'))"
    )
    
    await sqlite_manager.execute(
        "DELETE FROM test_executions WHERE created_at > datetime('now', '-1 hour')"
    )
    
    await sqlite_manager.execute(
        "DELETE FROM test_plans WHERE name LIKE 'Test %'"
    )
    
    await sqlite_manager.commit()
```

---

## 8. Continuous Testing (Desktop CI/CD)

### Local Development Testing
```yaml
# .github/workflows/desktop-tests.yml
name: Desktop Application Tests

on: 
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  unit-tests:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Setup Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: |
          pip install -r requirements-test.txt
          pip install -e .
      
      - name: Run Unit Tests
        run: |
          pytest tests/unit --cov --cov-fail-under=90 -v
      
      - name: Upload Coverage
        uses: codecov/codecov-action@v3

  integration-tests:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Setup Test Database
        run: |
          python -m app.database.init_sqlite
      
      - name: Run Integration Tests
        run: |
          pytest tests/integration --cov-fail-under=75 -v

  e2e-tests:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Install Playwright
        run: |
          pip install playwright
          playwright install chromium
      
      - name: Build Desktop App
        run: |
          python setup.py build
      
      - name: Run E2E Tests
        run: |
          pytest tests/e2e -v --tb=short

  windows-specific-tests:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Run Windows Integration Tests
        run: |
          pytest tests/windows -m windows -v
```

### Performance Regression Testing
```python
# tests/regression/test_performance_regression.py
import pytest
import json
from pathlib import Path

class TestPerformanceRegression:
    BASELINE_FILE = Path("tests/baselines/performance_baselines.json")
    
    @classmethod
    def load_baselines(cls):
        if cls.BASELINE_FILE.exists():
            return json.loads(cls.BASELINE_FILE.read_text())
        return {}
    
    @classmethod
    def save_baselines(cls, baselines):
        cls.BASELINE_FILE.parent.mkdir(exist_ok=True)
        cls.BASELINE_FILE.write_text(json.dumps(baselines, indent=2))
    
    @pytest.mark.performance
    async def test_sqlite_query_regression(self, test_service):
        import time
        
        baselines = self.load_baselines()
        
        # Measure current performance
        start_time = time.time()
        await test_service.get_test_plans()
        current_time = (time.time() - start_time) * 1000
        
        baseline_key = "sqlite_query_test_plans"
        baseline_time = baselines.get(baseline_key)
        
        if baseline_time is None:
            # First run - establish baseline
            baselines[baseline_key] = current_time
            self.save_baselines(baselines)
            pytest.skip("Baseline established")
        
        # Check for regression (allow 20% variance)
        threshold = baseline_time * 1.2
        assert current_time < threshold, f"Performance regression: {current_time:.1f}ms > {threshold:.1f}ms"
        
        # Update baseline if significantly improved
        if current_time < baseline_time * 0.8:
            baselines[baseline_key] = current_time
            self.save_baselines(baselines)
```

---

## 9. Test Execution Matrix (Desktop)

| Test Type | Frequency | Duration | Blocking | Environment |
|-----------|-----------|----------|----------|-------------|
| Unit | Every commit | <3 min | Yes | Local Dev |
| Integration | Every PR | <8 min | Yes | Local CI |
| Desktop E2E | Every PR | <20 min | Yes | Windows CI |
| Windows Integration | Daily | <15 min | No | Windows Test |
| Performance | Daily | <10 min | No | Local Perf |
| Security | Weekly | <30 min | No | Security Test |
| Installer | Weekly | <45 min | No | Clean Windows |

---

## 10. Success Criteria (Desktop)

### Sprint Completion
- [ ] All unit tests passing (90% coverage)
- [ ] All integration tests passing (75% coverage)
- [ ] Critical desktop workflows tested
- [ ] Local performance benchmarks met (<50ms p95)
- [ ] Windows compatibility verified (10/11)
- [ ] Security scan clean (local threats)
- [ ] SQLite operations validated

### Release Criteria (Desktop)
- [ ] Zero critical bugs
- [ ] All regression tests passing
- [ ] Performance within desktop SLA
- [ ] Windows installer tested
- [ ] File system permissions verified
- [ ] Service installation/removal tested
- [ ] Offline functionality verified
- [ ] Local data backup/restore tested

---

## Key Changes from Cloud Strategy

### Removed Complexity:
- ❌ Distributed system testing
- ❌ Multi-tenant testing  
- ❌ Cloud infrastructure testing
- ❌ External service integration
- ❌ Scalability testing
- ❌ Network partition testing
- ❌ Container orchestration testing

### Added Desktop Focus:
- ✅ SQLite database testing
- ✅ Windows service testing
- ✅ MSI installer testing
- ✅ Windows registry testing
- ✅ Local file system testing
- ✅ Desktop browser automation
- ✅ Windows compatibility testing
- ✅ Single-user workflow testing

### Adjusted Targets:
- **Coverage**: Reduced from 95% to 90% unit, 80% to 75% integration
- **Performance**: Changed from <100ms to <50ms for local operations
- **Test Distribution**: More E2E tests (15% vs 10%) for desktop workflows
- **Execution Time**: Faster due to local execution (20 min total vs 30 min)

---

**Document Version**: 1.0  
**Last Updated**: September 14, 2025  
**Test Framework**: pytest + Playwright (Desktop Focus)  
**Target Coverage**: 90% unit, 75% integration  
**Target Platform**: Windows 10/11 Desktop Application  
**Status**: Planning Phase - Ready for Implementation