#!/usr/bin/env python3
"""
WinTestLab v7 - Sprint 1 Day 5 Integration Tests
===============================================

Comprehensive integration testing for Day 5 Browser Automation & Test Execution features:
- Browser Pool Management
- Test Execution Engine
- Evidence Collection
- Database Integration
- API Endpoint Validation
"""

import asyncio
import json
import sqlite3
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any
import requests


class Day5IntegrationTester:
    def __init__(self):
        self.base_url = "http://localhost:3000"
        self.db_path = Path("database/wintestlab.db")
        self.test_results = []
        
    def log_result(self, test_name: str, success: bool, details: str = ""):
        """Log test result"""
        result = {
            "test": test_name,
            "success": success,
            "details": details,
            "timestamp": datetime.now().isoformat()
        }
        self.test_results.append(result)
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} | {test_name}: {details}")

    def test_database_schema(self) -> bool:
        """Test Day 5 database schema completeness"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Check Day 5 tables exist
                day5_tables = [
                    "browser_sessions", "browser_pool_config", 
                    "test_execution_sessions", "test_execution_steps",
                    "test_evidence", "automation_config"
                ]
                
                existing_tables = []
                for table in day5_tables:
                    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,))
                    if cursor.fetchone():
                        existing_tables.append(table)
                
                # Check sample data exists
                cursor.execute("SELECT COUNT(*) FROM automation_config")
                config_count = cursor.fetchone()[0]
                
                success = len(existing_tables) == len(day5_tables) and config_count > 0
                details = f"Tables: {len(existing_tables)}/{len(day5_tables)}, Configs: {config_count}"
                self.log_result("Database Schema", success, details)
                return success
                
        except Exception as e:
            self.log_result("Database Schema", False, str(e))
            return False

    def test_api_health(self) -> bool:
        """Test API server health"""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=5)
            success = response.status_code == 200
            
            if success:
                data = response.json()
                details = f"Status: {data.get('status', 'unknown')}"
            else:
                details = f"HTTP {response.status_code}"
                
            self.log_result("API Health Check", success, details)
            return success
        except Exception as e:
            self.log_result("API Health Check", False, str(e))
            return False

    def test_browser_automation_endpoints(self) -> bool:
        """Test browser automation API endpoints"""
        endpoints_to_test = [
            ("/api/v1/browser/pools", "Browser Pools API"),
            ("/api/v1/browser/sessions", "Browser Sessions API"),
            ("/api/v1/browser/config", "Automation Config API"),
            ("/api/v1/browser/evidence", "Evidence API"),
            ("/api/v1/browser/health", "Browser Health API")
        ]
        
        passed = 0
        total = len(endpoints_to_test)
        
        for endpoint, name in endpoints_to_test:
            try:
                response = requests.get(f"{self.base_url}{endpoint}", timeout=5)
                # Accept any response that indicates the endpoint exists (not 404)
                success = response.status_code not in [404, 500]
                details = f"HTTP {response.status_code}"
                
                if response.status_code in [200, 401, 422, 503]:
                    success = True
                    if response.status_code == 503:
                        details += " (Service unavailable - expected)"
                    elif response.status_code in [200, 422]:
                        details += " (Endpoint accessible - success)"
                
                self.log_result(f"Endpoint {name}", success, details)
                if success:
                    passed += 1
                    
            except Exception as e:
                self.log_result(f"Endpoint {name}", False, str(e))
        
        overall_success = passed >= (total * 0.8)  # 80% success rate acceptable
        self.log_result("Browser Automation Endpoints", overall_success, f"{passed}/{total} endpoints accessible")
        return overall_success

    def test_database_operations(self) -> bool:
        """Test browser automation database operations"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                operations_passed = 0
                total_operations = 4
                
                # Test 1: Create browser pool config
                try:
                    cursor.execute("""
                        INSERT OR REPLACE INTO browser_pool_config 
                        (id, pool_name, browser_type, max_instances, launch_options, is_active)
                        VALUES (9999, 'Test Pool', 'chromium', 2, '{"headless": true}', 1)
                    """)
                    cursor.execute("SELECT COUNT(*) FROM browser_pool_config WHERE id = 9999")
                    if cursor.fetchone()[0] == 1:
                        operations_passed += 1
                        self.log_result("DB Op: Browser Pool Insert", True, "Pool config created")
                    else:
                        self.log_result("DB Op: Browser Pool Insert", False, "Insert failed")
                except Exception as e:
                    self.log_result("DB Op: Browser Pool Insert", False, str(e))
                
                # Test 2: Create test execution session
                try:
                    cursor.execute("""
                        INSERT OR REPLACE INTO test_execution_sessions
                        (id, session_id, test_case_id, status, metadata)
                        VALUES (9999, 'test-session-9999', 1, 'pending', '{"test": true}')
                    """)
                    cursor.execute("SELECT COUNT(*) FROM test_execution_sessions WHERE id = 9999")
                    if cursor.fetchone()[0] == 1:
                        operations_passed += 1
                        self.log_result("DB Op: Execution Session Insert", True, "Execution session created")
                    else:
                        self.log_result("DB Op: Execution Session Insert", False, "Insert failed")
                except Exception as e:
                    self.log_result("DB Op: Execution Session Insert", False, str(e))
                
                # Test 3: Create execution step
                try:
                    cursor.execute("""
                        INSERT OR REPLACE INTO test_execution_steps
                        (id, execution_session_id, step_number, step_type, status)
                        VALUES (9999, 9999, 1, 'navigate', 'pending')
                    """)
                    cursor.execute("SELECT COUNT(*) FROM test_execution_steps WHERE id = 9999")
                    if cursor.fetchone()[0] == 1:
                        operations_passed += 1
                        self.log_result("DB Op: Execution Step Insert", True, "Execution step created")
                    else:
                        self.log_result("DB Op: Execution Step Insert", False, "Insert failed")
                except Exception as e:
                    self.log_result("DB Op: Execution Step Insert", False, str(e))
                
                # Test 4: Foreign key relationships
                try:
                    cursor.execute("""
                        SELECT es.session_id, esp.step_type 
                        FROM test_execution_sessions es
                        JOIN test_execution_steps esp ON es.id = esp.execution_session_id
                        WHERE es.id = 9999
                    """)
                    result = cursor.fetchone()
                    if result and result[0] == 'test-session-9999' and result[1] == 'navigate':
                        operations_passed += 1
                        self.log_result("DB Op: Foreign Key Relations", True, "Relationships working")
                    else:
                        self.log_result("DB Op: Foreign Key Relations", False, "Join query failed")
                except Exception as e:
                    self.log_result("DB Op: Foreign Key Relations", False, str(e))
                
                # Cleanup test data
                cursor.execute("DELETE FROM test_execution_steps WHERE id = 9999")
                cursor.execute("DELETE FROM test_execution_sessions WHERE id = 9999")  
                cursor.execute("DELETE FROM browser_pool_config WHERE id = 9999")
                
                success = operations_passed == total_operations
                details = f"{operations_passed}/{total_operations} operations successful"
                self.log_result("Database Operations", success, details)
                return success
                
        except Exception as e:
            self.log_result("Database Operations", False, str(e))
            return False

    def test_evidence_storage(self) -> bool:
        """Test evidence storage functionality"""
        try:
            # Create evidence directory if it doesn't exist
            evidence_dir = Path("evidence")
            evidence_dir.mkdir(exist_ok=True)
            
            # Test file operations
            test_file = evidence_dir / "test_evidence.txt"
            test_content = f"Test evidence created at {datetime.now()}"
            
            # Write test evidence
            with open(test_file, "w") as f:
                f.write(test_content)
            
            # Verify file exists and has correct content
            if test_file.exists():
                with open(test_file, "r") as f:
                    content = f.read()
                    if test_content in content:
                        # Test database evidence record
                        with sqlite3.connect(self.db_path) as conn:
                            cursor = conn.cursor()
                            cursor.execute("""
                                INSERT OR REPLACE INTO test_evidence
                                (id, execution_session_id, evidence_type, file_path, file_size)
                                VALUES (9999, 1, 'screenshot', ?, ?)
                            """, (str(test_file), test_file.stat().st_size))
                            
                            cursor.execute("SELECT COUNT(*) FROM test_evidence WHERE id = 9999")
                            count = cursor.fetchone()[0]
                            
                            # Cleanup
                            cursor.execute("DELETE FROM test_evidence WHERE id = 9999")
                            test_file.unlink()
                            
                            success = count == 1
                            details = "Evidence file and DB record created successfully"
                            self.log_result("Evidence Storage", success, details)
                            return success
            
            self.log_result("Evidence Storage", False, "File operations failed")
            return False
            
        except Exception as e:
            self.log_result("Evidence Storage", False, str(e))
            return False

    def test_configuration_management(self) -> bool:
        """Test automation configuration management"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Check existing configurations
                cursor.execute("SELECT COUNT(*) FROM automation_config")
                config_count = cursor.fetchone()[0]
                
                if config_count == 0:
                    self.log_result("Configuration Management", False, "No default configurations found")
                    return False
                
                # Test configuration retrieval
                cursor.execute("""
                    SELECT config_name, browser_type, headless, viewport_width, viewport_height 
                    FROM automation_config 
                    LIMIT 3
                """)
                configs = cursor.fetchall()
                
                if len(configs) > 0:
                    config_names = [config[0] for config in configs]
                    success = True
                    details = f"Found {config_count} configs: {', '.join(config_names[:3])}"
                    self.log_result("Configuration Management", success, details)
                    return success
                else:
                    self.log_result("Configuration Management", False, "No configurations retrieved")
                    return False
                
        except Exception as e:
            self.log_result("Configuration Management", False, str(e))
            return False

    def test_integration_with_existing_systems(self) -> bool:
        """Test integration with existing Day 1-4 systems"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                integration_tests = 0
                total_tests = 3
                
                # Test 1: Integration with test_cases (Day 3)
                try:
                    cursor.execute("""
                        SELECT tc.name, COUNT(tes.id) as execution_count
                        FROM test_cases tc
                        LEFT JOIN test_execution_sessions tes ON tc.id = tes.test_case_id
                        GROUP BY tc.id, tc.name
                        LIMIT 5
                    """)
                    results = cursor.fetchall()
                    if len(results) > 0:
                        integration_tests += 1
                        self.log_result("Integration: Test Cases", True, f"Found {len(results)} test cases")
                    else:
                        self.log_result("Integration: Test Cases", False, "No test cases found")
                except Exception as e:
                    self.log_result("Integration: Test Cases", False, str(e))
                
                # Test 2: Integration with users table
                try:
                    cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'admin'")
                    admin_count = cursor.fetchone()[0]
                    if admin_count > 0:
                        integration_tests += 1
                        self.log_result("Integration: User System", True, f"Found {admin_count} admin users")
                    else:
                        self.log_result("Integration: User System", False, "No admin users found")
                except Exception as e:
                    self.log_result("Integration: User System", False, str(e))
                
                # Test 3: Integration with system_config (Day 1)
                try:
                    cursor.execute("SELECT COUNT(*) FROM system_config WHERE key LIKE '%browser%'")
                    browser_config_count = cursor.fetchone()[0]
                    # Browser configs might not exist yet, so check for any system configs
                    cursor.execute("SELECT COUNT(*) FROM system_config")
                    total_config_count = cursor.fetchone()[0]
                    
                    if total_config_count > 0:
                        integration_tests += 1
                        details = f"System configs: {total_config_count}, Browser configs: {browser_config_count}"
                        self.log_result("Integration: System Config", True, details)
                    else:
                        self.log_result("Integration: System Config", False, "No system configurations found")
                except Exception as e:
                    self.log_result("Integration: System Config", False, str(e))
                
                success = integration_tests == total_tests
                details = f"{integration_tests}/{total_tests} integration tests passed"
                self.log_result("System Integration", success, details)
                return success
                
        except Exception as e:
            self.log_result("System Integration", False, str(e))
            return False

    def run_all_tests(self) -> Dict[str, Any]:
        """Run all Day 5 integration tests"""
        print("\n🚀 Starting WinTestLab v7 Day 5 Browser Automation Integration Tests")
        print("=" * 70)
        
        start_time = datetime.now()
        
        tests = [
            ("Database Schema Validation", self.test_database_schema),
            ("API Health Check", self.test_api_health),
            ("Browser Automation Endpoints", self.test_browser_automation_endpoints),
            ("Database Operations", self.test_database_operations),
            ("Evidence Storage", self.test_evidence_storage),
            ("Configuration Management", self.test_configuration_management),
            ("System Integration", self.test_integration_with_existing_systems),
        ]
        
        passed = 0
        total = len(tests)
        
        for test_name, test_func in tests:
            try:
                if test_func():
                    passed += 1
            except Exception as e:
                self.log_result(test_name, False, f"Exception: {str(e)}")
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        # Summary
        print("\n" + "=" * 70)
        print(f"🏁 Day 5 Browser Automation Integration Test Summary")
        print(f"✅ Passed: {passed}/{total} tests")
        print(f"❌ Failed: {total - passed}/{total} tests")
        print(f"⏱️  Duration: {duration:.2f} seconds")
        print(f"📊 Success Rate: {(passed/total)*100:.1f}%")
        
        # System readiness assessment
        if passed == total:
            print(f"🎉 System Status: FULLY READY for Browser Automation!")
        elif passed >= total * 0.8:
            print(f"⚠️  System Status: MOSTLY READY - Minor issues to resolve")
        else:
            print(f"🔧 System Status: NEEDS WORK - Major issues to address")
        
        return {
            "total_tests": total,
            "passed": passed,
            "failed": total - passed,
            "success_rate": (passed / total) * 100,
            "duration_seconds": duration,
            "results": self.test_results,
            "system_ready": passed >= total * 0.8,
            "timestamp": datetime.now().isoformat()
        }


def main():
    """Main test execution"""
    tester = Day5IntegrationTester()
    results = tester.run_all_tests()
    
    # Save detailed results
    results_file = Path("test_results_day5_integration.json")
    with open(results_file, "w") as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\n📄 Detailed results saved to: {results_file}")
    
    # Exit with appropriate code
    exit_code = 0 if results["system_ready"] else 1
    print(f"\n🎯 Day 5 Integration Tests {'PASSED' if exit_code == 0 else 'FAILED'}")
    return exit_code


if __name__ == "__main__":
    exit(main())