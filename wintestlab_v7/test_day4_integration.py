#!/usr/bin/env python3
"""
WinTestLab v7 - Sprint 1 Day 4 Integration Tests
================================================

Comprehensive integration testing for Day 4 reporting and analytics features:
- Reports Management API
- Analytics API  
- Dashboard API
- Export API
- Frontend-Backend Integration
"""

import asyncio
import json
import sqlite3
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any
import requests
import pytest


class Day4IntegrationTester:
    def __init__(self):
        self.base_url = "http://localhost:3000"
        self.api_token = None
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

    def authenticate(self) -> bool:
        """Authenticate and get API token"""
        try:
            auth_data = {
                "username": "admin",
                "password": "admin123"
            }
            response = requests.post(f"{self.base_url}/api/v1/auth/login", json=auth_data)
            if response.status_code == 200:
                data = response.json()
                self.api_token = data.get("access_token")
                self.log_result("Authentication", True, "Successfully authenticated")
                return True
            else:
                self.log_result("Authentication", False, f"Status: {response.status_code}")
                return False
        except Exception as e:
            self.log_result("Authentication", False, str(e))
            return False

    @property
    def headers(self) -> Dict[str, str]:
        """Get authorization headers"""
        if not self.api_token:
            return {}
        return {"Authorization": f"Bearer {self.api_token}"}

    def test_api_health(self) -> bool:
        """Test API server health"""
        try:
            response = requests.get(f"{self.base_url}/health")
            success = response.status_code == 200
            data = response.json() if success else {}
            details = f"Server status: {data.get('status', 'unknown')}"
            self.log_result("API Health Check", success, details)
            return success
        except Exception as e:
            self.log_result("API Health Check", False, str(e))
            return False

    def test_database_connection(self) -> bool:
        """Test SQLite database connection and Day 4 tables"""
        try:
            db_path = Path("database/wintestlab.db")
            if not db_path.exists():
                self.log_result("Database Connection", False, "Database file not found")
                return False
            
            with sqlite3.connect(db_path) as conn:
                cursor = conn.cursor()
                
                # Check Day 4 tables exist
                tables_to_check = ["Reports", "ReportMetrics", "export_jobs", "aggregated_metrics"]
                existing_tables = []
                
                for table in tables_to_check:
                    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,))
                    if cursor.fetchone():
                        existing_tables.append(table)
                
                success = len(existing_tables) == len(tables_to_check)
                details = f"Found tables: {', '.join(existing_tables)}"
                self.log_result("Database Connection", success, details)
                return success
                
        except Exception as e:
            self.log_result("Database Connection", False, str(e))
            return False

    def test_reports_api(self) -> bool:
        """Test Reports Management API endpoints"""
        try:
            # Test GET /api/v1/reports (list reports)
            response = requests.get(f"{self.base_url}/api/v1/reports", headers=self.headers)
            if response.status_code != 200:
                self.log_result("Reports API - List", False, f"Status: {response.status_code}")
                return False

            # Test POST /api/v1/reports (create report)
            new_report = {
                "name": "Integration Test Report",
                "description": "Test report created during integration testing",
                "report_type": "execution_summary",
                "category": "test_execution",
                "format": "html",
                "template": {"title": "Test Report", "sections": ["summary", "details"]},
                "parameters": {"date_range": "last_30_days"},
                "is_public": True,
                "access_level": "read_only"
            }
            
            response = requests.post(f"{self.base_url}/api/v1/reports", 
                                   json=new_report, headers=self.headers)
            if response.status_code not in [200, 201]:
                self.log_result("Reports API - Create", False, f"Status: {response.status_code}")
                return False
            
            report_data = response.json()
            report_id = report_data.get("data", {}).get("id")
            
            if not report_id:
                self.log_result("Reports API - Create", False, "No report ID returned")
                return False

            # Test GET /api/v1/reports/{id} (get specific report)
            response = requests.get(f"{self.base_url}/api/v1/reports/{report_id}", 
                                  headers=self.headers)
            if response.status_code != 200:
                self.log_result("Reports API - Get Specific", False, f"Status: {response.status_code}")
                return False

            self.log_result("Reports API", True, f"Created and retrieved report ID: {report_id}")
            return True
            
        except Exception as e:
            self.log_result("Reports API", False, str(e))
            return False

    def test_analytics_api(self) -> bool:
        """Test Analytics API endpoints"""
        try:
            # Test execution summary analytics
            response = requests.get(f"{self.base_url}/api/v1/analytics/execution-summary", 
                                  headers=self.headers, 
                                  params={"days": 30})
            if response.status_code != 200:
                self.log_result("Analytics API - Execution Summary", False, f"Status: {response.status_code}")
                return False

            # Test coverage analysis
            response = requests.get(f"{self.base_url}/api/v1/analytics/coverage-analysis", 
                                  headers=self.headers)
            if response.status_code != 200:
                self.log_result("Analytics API - Coverage Analysis", False, f"Status: {response.status_code}")
                return False

            # Test performance trends
            response = requests.get(f"{self.base_url}/api/v1/analytics/performance-trends", 
                                  headers=self.headers, 
                                  params={"days": 7})
            if response.status_code != 200:
                self.log_result("Analytics API - Performance Trends", False, f"Status: {response.status_code}")
                return False

            # Test quality score
            response = requests.get(f"{self.base_url}/api/v1/analytics/quality-score", 
                                  headers=self.headers)
            if response.status_code != 200:
                self.log_result("Analytics API - Quality Score", False, f"Status: {response.status_code}")
                return False

            self.log_result("Analytics API", True, "All analytics endpoints responding")
            return True
            
        except Exception as e:
            self.log_result("Analytics API", False, str(e))
            return False

    def test_dashboard_api(self) -> bool:
        """Test Dashboard API endpoints"""
        try:
            # Test overview dashboard
            response = requests.get(f"{self.base_url}/api/v1/dashboard/overview", 
                                  headers=self.headers)
            if response.status_code != 200:
                self.log_result("Dashboard API - Overview", False, f"Status: {response.status_code}")
                return False

            # Test real-time metrics
            response = requests.get(f"{self.base_url}/api/v1/dashboard/real-time-metrics", 
                                  headers=self.headers)
            if response.status_code != 200:
                self.log_result("Dashboard API - Real-time", False, f"Status: {response.status_code}")
                return False

            # Test health indicators
            response = requests.get(f"{self.base_url}/api/v1/dashboard/health-indicators", 
                                  headers=self.headers)
            if response.status_code != 200:
                self.log_result("Dashboard API - Health", False, f"Status: {response.status_code}")
                return False

            # Test alerts
            response = requests.get(f"{self.base_url}/api/v1/dashboard/alerts", 
                                  headers=self.headers)
            if response.status_code != 200:
                self.log_result("Dashboard API - Alerts", False, f"Status: {response.status_code}")
                return False

            self.log_result("Dashboard API", True, "All dashboard endpoints responding")
            return True
            
        except Exception as e:
            self.log_result("Dashboard API", False, str(e))
            return False

    def test_export_api(self) -> bool:
        """Test Export API endpoints"""
        try:
            # Test bulk export job creation
            export_request = {
                "export_type": "test_results",
                "format": "csv",
                "filters": {"status": "completed"},
                "date_range": {
                    "start_date": (datetime.now() - timedelta(days=30)).isoformat(),
                    "end_date": datetime.now().isoformat()
                }
            }
            
            response = requests.post(f"{self.base_url}/api/v1/export/bulk-export", 
                                   json=export_request, headers=self.headers)
            if response.status_code not in [200, 201, 202]:
                self.log_result("Export API - Bulk Export", False, f"Status: {response.status_code}")
                return False

            job_data = response.json()
            job_id = job_data.get("data", {}).get("job_id")
            
            if job_id:
                # Test job status check
                response = requests.get(f"{self.base_url}/api/v1/export/job-status/{job_id}", 
                                      headers=self.headers)
                if response.status_code != 200:
                    self.log_result("Export API - Job Status", False, f"Status: {response.status_code}")
                    return False

            # Test export templates
            response = requests.get(f"{self.base_url}/api/v1/export/templates", 
                                  headers=self.headers)
            if response.status_code != 200:
                self.log_result("Export API - Templates", False, f"Status: {response.status_code}")
                return False

            self.log_result("Export API", True, f"Export job created: {job_id}")
            return True
            
        except Exception as e:
            self.log_result("Export API", False, str(e))
            return False

    def test_end_to_end_workflow(self) -> bool:
        """Test complete end-to-end reporting workflow"""
        try:
            # 1. Create a report template
            report_template = {
                "name": "E2E Integration Report",
                "description": "End-to-end integration test report",
                "report_type": "custom",
                "category": "integration",
                "format": "json",
                "template": {
                    "title": "Integration Test Results",
                    "sections": ["execution_summary", "test_details", "metrics"]
                },
                "parameters": {"test_suite": "integration"},
                "is_public": False,
                "access_level": "admin_only"
            }
            
            # Create report
            response = requests.post(f"{self.base_url}/api/v1/reports", 
                                   json=report_template, headers=self.headers)
            if response.status_code not in [200, 201]:
                self.log_result("E2E Workflow - Create Report", False, f"Status: {response.status_code}")
                return False
                
            report_data = response.json()
            report_id = report_data.get("data", {}).get("id")
            
            # 2. Generate the report
            generation_params = {"include_details": True, "format": "json"}
            response = requests.post(f"{self.base_url}/api/v1/reports/{report_id}/generate", 
                                   json=generation_params, headers=self.headers)
            if response.status_code not in [200, 201, 202]:
                self.log_result("E2E Workflow - Generate Report", False, f"Status: {response.status_code}")
                return False
            
            # 3. Check analytics for the report
            response = requests.get(f"{self.base_url}/api/v1/analytics/execution-summary", 
                                  headers=self.headers, params={"days": 1})
            if response.status_code != 200:
                self.log_result("E2E Workflow - Analytics", False, f"Status: {response.status_code}")
                return False
            
            # 4. Export the results
            export_request = {
                "export_type": "custom_report",
                "report_id": report_id,
                "format": "json"
            }
            response = requests.post(f"{self.base_url}/api/v1/export/custom-export", 
                                   json=export_request, headers=self.headers)
            if response.status_code not in [200, 201, 202]:
                self.log_result("E2E Workflow - Export", False, f"Status: {response.status_code}")
                return False

            self.log_result("E2E Workflow", True, f"Complete workflow: Report {report_id} created, generated, analyzed, and exported")
            return True
            
        except Exception as e:
            self.log_result("E2E Workflow", False, str(e))
            return False

    def test_frontend_api_integration(self) -> bool:
        """Test frontend API integration patterns"""
        try:
            # Test dashboard data format for React components
            response = requests.get(f"{self.base_url}/api/v1/dashboard/overview", 
                                  headers=self.headers)
            if response.status_code != 200:
                return False
                
            dashboard_data = response.json()
            
            # Verify data structure for Chart.js integration
            required_fields = ["total_tests", "success_rate", "active_suites"]
            data_section = dashboard_data.get("data", {})
            
            has_required_fields = all(field in data_section for field in required_fields)
            
            # Test analytics data for visualization
            response = requests.get(f"{self.base_url}/api/v1/analytics/performance-trends", 
                                  headers=self.headers, params={"days": 7})
            if response.status_code != 200:
                return False
                
            trends_data = response.json()
            
            # Verify chart-ready data format
            chart_data = trends_data.get("data", {}).get("chart_data", [])
            has_chart_data = len(chart_data) > 0
            
            success = has_required_fields and has_chart_data
            details = f"Dashboard fields: {has_required_fields}, Chart data: {has_chart_data}"
            self.log_result("Frontend Integration", success, details)
            return success
            
        except Exception as e:
            self.log_result("Frontend Integration", False, str(e))
            return False

    def run_all_tests(self) -> Dict[str, Any]:
        """Run all integration tests"""
        print("\n🚀 Starting WinTestLab v7 Day 4 Integration Tests")
        print("=" * 60)
        
        start_time = datetime.now()
        
        # Core infrastructure tests
        tests = [
            ("API Health Check", self.test_api_health),
            ("Database Connection", self.test_database_connection),
            ("Authentication", self.authenticate),
            ("Reports API", self.test_reports_api),
            ("Analytics API", self.test_analytics_api),
            ("Dashboard API", self.test_dashboard_api),
            ("Export API", self.test_export_api),
            ("Frontend Integration", self.test_frontend_api_integration),
            ("End-to-End Workflow", self.test_end_to_end_workflow),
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
        print("\n" + "=" * 60)
        print(f"🏁 Integration Test Summary")
        print(f"✅ Passed: {passed}/{total} tests")
        print(f"❌ Failed: {total - passed}/{total} tests")
        print(f"⏱️  Duration: {duration:.2f} seconds")
        print(f"📊 Success Rate: {(passed/total)*100:.1f}%")
        
        return {
            "total_tests": total,
            "passed": passed,
            "failed": total - passed,
            "success_rate": (passed / total) * 100,
            "duration_seconds": duration,
            "results": self.test_results,
            "timestamp": datetime.now().isoformat()
        }


def main():
    """Main test execution"""
    tester = Day4IntegrationTester()
    results = tester.run_all_tests()
    
    # Save detailed results
    results_file = Path("test_results_day4_integration.json")
    with open(results_file, "w") as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\n📄 Detailed results saved to: {results_file}")
    
    # Exit with appropriate code
    exit_code = 0 if results["failed"] == 0 else 1
    print(f"\n🎯 Integration Tests {'PASSED' if exit_code == 0 else 'FAILED'}")
    return exit_code


if __name__ == "__main__":
    exit(main())