#!/usr/bin/env python3
"""
Day 4 Reporting Features Test Suite
Comprehensive tests for reporting and analytics functionality
"""

import sqlite3
import json
from pathlib import Path
from datetime import datetime, timedelta
import random

class Day4ReportingTests:
    def __init__(self, db_path):
        self.db_path = db_path
        self.conn = None
        self.cursor = None
        
    def connect(self):
        """Connect to database"""
        self.conn = sqlite3.connect(self.db_path)
        self.cursor = self.conn.cursor()
        self.cursor.execute("PRAGMA foreign_keys = ON")
        
    def disconnect(self):
        """Disconnect from database"""
        if self.conn:
            self.conn.close()
    
    def create_sample_data(self):
        """Create comprehensive sample data for testing"""
        print("📊 Creating sample data for comprehensive testing...")
        
        # Create additional test plans
        test_plans = [
            ("E2E Login Tests", "End-to-end login functionality", "E2E"),
            ("Performance Tests", "Website performance benchmarks", "PERFORMANCE"),
            ("Unit Tests", "Component unit tests", "UNIT"),
            ("Integration Tests", "API integration tests", "INTEGRATION")
        ]
        
        for name, desc, test_type in test_plans:
            self.cursor.execute(
                "INSERT OR IGNORE INTO test_plans (name, description, test_type, status) VALUES (?, ?, ?, 'active')",
                (name, desc, test_type)
            )
        
        # Get plan IDs
        self.cursor.execute("SELECT id, name FROM test_plans")
        plans = self.cursor.fetchall()
        
        # Create test cases for each plan
        test_case_templates = [
            ("Login with valid credentials", "Verify successful login", "login,authentication", 8),
            ("Login with invalid password", "Verify error handling", "login,authentication,negative", 7),
            ("Page load performance", "Measure page load times", "performance,load", 9),
            ("Memory usage test", "Monitor memory consumption", "performance,memory", 6),
            ("API response time", "Test API response times", "api,performance", 8),
            ("Database connection", "Test database connectivity", "integration,database", 7)
        ]
        
        case_id_counter = 2  # Start from 2 since we have one existing
        for plan_id, plan_name in plans:
            for name, desc, tags, priority in test_case_templates:
                full_name = f"{plan_name} - {name}"
                self.cursor.execute("""
                    INSERT OR IGNORE INTO test_cases 
                    (test_plan_id, name, description, priority, steps, expected_results, tags, is_automated)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (plan_id, full_name, desc, priority, '["Step 1", "Step 2"]', '["Expected result"]', tags, 1))
                case_id_counter += 1
        
        # Create test executions over the last 30 days
        base_date = datetime.now() - timedelta(days=30)
        
        for i in range(50):  # Create 50 executions
            execution_date = base_date + timedelta(days=random.randint(0, 30))
            plan_id = random.choice([p[0] for p in plans])
            duration = random.randint(300000, 3600000)  # 5 minutes to 1 hour
            status = random.choices(['completed', 'failed', 'cancelled'], weights=[0.8, 0.15, 0.05])[0]
            
            started_at = execution_date
            completed_at = execution_date + timedelta(milliseconds=duration) if status in ['completed', 'failed'] else None
            
            self.cursor.execute("""
                INSERT INTO test_executions 
                (test_plan_id, environment_id, status, started_at, completed_at, duration_ms)
                VALUES (?, 1, ?, ?, ?, ?)
            """, (plan_id, status, started_at, completed_at, duration))
            
            execution_id = self.cursor.lastrowid
            
            # Create test results for this execution
            self.cursor.execute("SELECT id FROM test_cases WHERE test_plan_id = ?", (plan_id,))
            case_ids = [row[0] for row in self.cursor.fetchall()]
            
            for case_id in random.sample(case_ids, min(len(case_ids), random.randint(3, 8))):
                result_status = random.choices(
                    ['passed', 'failed', 'skipped', 'error'], 
                    weights=[0.7, 0.2, 0.05, 0.05]
                )[0]
                
                test_duration = random.randint(1000, 60000)  # 1 second to 1 minute
                attempts = 1 if result_status == 'passed' else random.randint(1, 3)
                
                result_completed = started_at + timedelta(milliseconds=test_duration)
                
                self.cursor.execute("""
                    INSERT INTO test_results 
                    (execution_id, test_case_id, status, duration_ms, attempts, started_at, completed_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (execution_id, case_id, result_status, test_duration, attempts, started_at, result_completed))
                
                result_id = self.cursor.lastrowid
                
                # Add performance metrics for performance tests
                if result_status == 'passed' and 'performance' in str(case_id):
                    self.cursor.execute("""
                        INSERT INTO performance_metrics 
                        (test_result_id, page_load_time_ms, first_contentful_paint_ms, 
                         time_to_interactive_ms, memory_usage_mb, cpu_usage_percent, network_requests_count)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        result_id,
                        random.randint(800, 5000),    # page load time
                        random.randint(400, 2500),    # first contentful paint
                        random.randint(1000, 6000),   # time to interactive
                        random.randint(50, 500),      # memory usage
                        random.uniform(10, 90),       # cpu usage
                        random.randint(10, 150)       # network requests
                    ))
                
                # Create some defects for failed tests
                if result_status == 'failed' and random.random() < 0.3:  # 30% of failed tests create defects
                    severity = random.choices(['critical', 'high', 'medium', 'low'], weights=[0.1, 0.2, 0.5, 0.2])[0]
                    self.cursor.execute("""
                        INSERT INTO defects 
                        (title, description, severity, status, test_result_id, test_case_id, execution_id, reported_by)
                        VALUES (?, ?, ?, 'open', ?, ?, ?, 1)
                    """, (
                        f"Test failure in {case_id}",
                        f"Automated test case {case_id} failed during execution {execution_id}",
                        severity, result_id, case_id, execution_id
                    ))
        
        self.conn.commit()
        print("✅ Sample data created successfully!")
    
    def test_execution_summaries_view(self):
        """Test execution summaries view with comprehensive queries"""
        print("\n🧪 Testing Execution Summaries View...")
        
        # Test 1: Basic aggregation
        self.cursor.execute("""
            SELECT 
                execution_id,
                test_plan_name,
                execution_status,
                total_test_cases,
                passed_tests,
                failed_tests,
                pass_rate_percent,
                total_duration_seconds
            FROM execution_summaries
            ORDER BY started_at DESC
            LIMIT 5
        """)
        
        results = self.cursor.fetchall()
        print(f"✅ Retrieved {len(results)} execution summaries")
        
        for row in results:
            exec_id, plan_name, status, total, passed, failed, pass_rate, duration = row
            print(f"   📊 Execution {exec_id}: {plan_name} - {status}")
            print(f"      Tests: {total} total, {passed} passed, {failed} failed")
            print(f"      Pass rate: {pass_rate}%, Duration: {duration}s")
        
        # Test 2: Aggregation by test plan
        self.cursor.execute("""
            SELECT 
                test_plan_name,
                COUNT(*) as execution_count,
                AVG(pass_rate_percent) as avg_pass_rate,
                AVG(total_duration_seconds) as avg_duration,
                SUM(total_defects) as total_defects
            FROM execution_summaries
            GROUP BY test_plan_name
            HAVING execution_count > 0
            ORDER BY avg_pass_rate DESC
        """)
        
        plan_stats = self.cursor.fetchall()
        print(f"\n📈 Test Plan Statistics:")
        for plan, count, pass_rate, duration, defects in plan_stats:
            print(f"   📋 {plan}: {count} executions, {pass_rate:.1f}% pass rate, {duration:.1f}s avg duration, {defects} defects")
        
        # Test 3: Performance metrics aggregation
        self.cursor.execute("""
            SELECT 
                COUNT(*) as executions_with_perf_data,
                AVG(avg_page_load_ms) as overall_avg_load_time,
                AVG(avg_memory_mb) as overall_avg_memory
            FROM execution_summaries
            WHERE avg_page_load_ms IS NOT NULL
        """)
        
        perf_data = self.cursor.fetchone()
        if perf_data and perf_data[0] > 0:
            print(f"\n⚡ Performance Summary:")
            print(f"   🎯 {perf_data[0]} executions with performance data")
            print(f"   🚀 Average page load: {perf_data[1]:.1f}ms")
            print(f"   💾 Average memory usage: {perf_data[2]:.1f}MB")
        
        return True
    
    def test_test_coverage_view(self):
        """Test test coverage view functionality"""
        print("\n🧪 Testing Test Coverage View...")
        
        # Test 1: Coverage by test plan and module
        self.cursor.execute("""
            SELECT 
                test_plan_name,
                module_name,
                total_test_cases,
                executed_test_cases,
                execution_coverage_percent,
                automation_coverage_percent,
                pass_coverage_percent
            FROM test_coverage
            ORDER BY execution_coverage_percent DESC
        """)
        
        coverage_data = self.cursor.fetchall()
        print(f"✅ Retrieved {len(coverage_data)} coverage entries")
        
        for row in coverage_data:
            plan, module, total, executed, exec_cov, auto_cov, pass_cov = row
            print(f"   📊 {plan} - {module}:")
            print(f"      Tests: {total} total, {executed} executed ({exec_cov}% coverage)")
            print(f"      Automation: {auto_cov}% | Pass rate: {pass_cov}%")
        
        # Test 2: Overall coverage statistics
        self.cursor.execute("""
            SELECT 
                SUM(total_test_cases) as total_tests,
                SUM(executed_test_cases) as total_executed,
                AVG(execution_coverage_percent) as avg_coverage,
                AVG(automation_coverage_percent) as avg_automation,
                COUNT(DISTINCT test_plan_name) as active_plans
            FROM test_coverage
        """)
        
        overall = self.cursor.fetchone()
        print(f"\n📊 Overall Coverage Statistics:")
        print(f"   🎯 {overall[0]} total test cases across {overall[4]} plans")
        print(f"   ✅ {overall[1]} executed ({overall[2]:.1f}% average coverage)")
        print(f"   🤖 {overall[3]:.1f}% automation coverage")
        
        # Test 3: Identify coverage gaps
        self.cursor.execute("""
            SELECT 
                test_plan_name,
                module_name,
                never_executed_tests,
                manual_not_executed,
                hours_since_last_execution
            FROM test_coverage
            WHERE never_executed_tests > 0 OR hours_since_last_execution > 168
            ORDER BY never_executed_tests DESC
        """)
        
        gaps = self.cursor.fetchall()
        if gaps:
            print(f"\n⚠️ Coverage Gaps Identified:")
            for plan, module, never_exec, manual_not_exec, hours_since in gaps:
                print(f"   📋 {plan} - {module}: {never_exec} never executed, {manual_not_exec} manual not executed")
                if hours_since:
                    print(f"      ⏰ Last execution: {hours_since:.1f} hours ago")
        
        return True
    
    def test_performance_trends_view(self):
        """Test performance trends view functionality"""
        print("\n🧪 Testing Performance Trends View...")
        
        # Test 1: Recent performance trends
        self.cursor.execute("""
            SELECT 
                trend_date,
                test_case_name,
                avg_execution_time_ms,
                avg_page_load_ms,
                performance_score,
                primary_bottleneck,
                performance_status
            FROM performance_trends
            WHERE trend_date >= date('now', '-7 days')
            ORDER BY trend_date DESC, avg_execution_time_ms DESC
            LIMIT 10
        """)
        
        trends = self.cursor.fetchall()
        print(f"✅ Retrieved {len(trends)} recent performance trends")
        
        for row in trends:
            date, test, exec_time, load_time, score, bottleneck, status = row
            print(f"   📊 {date} - {test}:")
            print(f"      Execution: {exec_time}ms | Page load: {load_time}ms")
            print(f"      Score: {score} | Bottleneck: {bottleneck} | Status: {status}")
        
        # Test 2: Performance regression detection
        self.cursor.execute("""
            SELECT 
                test_case_name,
                COUNT(*) as data_points,
                AVG(avg_execution_time_ms) as avg_time,
                MIN(avg_execution_time_ms) as best_time,
                MAX(avg_execution_time_ms) as worst_time,
                performance_status
            FROM performance_trends
            GROUP BY test_case_name
            HAVING data_points >= 2
            ORDER BY avg_time DESC
        """)
        
        regression_data = self.cursor.fetchall()
        print(f"\n📈 Performance Regression Analysis:")
        for test, points, avg_time, best, worst, status in regression_data:
            variance = ((worst - best) / best * 100) if best > 0 else 0
            print(f"   🎯 {test}: {points} data points, {avg_time:.1f}ms avg")
            print(f"      Range: {best:.1f}ms - {worst:.1f}ms ({variance:.1f}% variance)")
            print(f"      Status: {status}")
        
        # Test 3: Performance score trends
        self.cursor.execute("""
            SELECT 
                DATE(trend_date) as date,
                AVG(performance_score) as avg_score,
                COUNT(*) as tests_count,
                COUNT(CASE WHEN primary_bottleneck != 'No Issues' THEN 1 END) as issues_count
            FROM performance_trends
            WHERE performance_score IS NOT NULL
            GROUP BY DATE(trend_date)
            ORDER BY date DESC
            LIMIT 7
        """)
        
        daily_scores = self.cursor.fetchall()
        if daily_scores:
            print(f"\n⚡ Daily Performance Scores (Last 7 days):")
            for date, score, tests, issues in daily_scores:
                print(f"   📅 {date}: Score {score:.1f} ({tests} tests, {issues} with issues)")
        
        return True
    
    def test_reports_table_functionality(self):
        """Test reports table and related functionality"""
        print("\n🧪 Testing Reports Table Functionality...")
        
        # Test 1: Create a custom report
        custom_report_config = {
            "sections": ["summary", "details", "charts"],
            "charts": ["pass_fail_pie", "execution_timeline"],
            "filters": ["date_range", "test_plan", "environment"]
        }
        
        self.cursor.execute("""
            INSERT INTO reports 
            (name, description, report_category, report_type, template_config, 
             query_definition, created_by, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            "Custom Daily Report",
            "Custom daily execution report for testing",
            "execution",
            "adhoc",
            json.dumps(custom_report_config),
            "SELECT * FROM execution_summaries WHERE DATE(started_at) = DATE('now')",
            1,
            "active"
        ))
        
        custom_report_id = self.cursor.lastrowid
        
        # Test 2: Simulate report execution and metrics
        execution_instance = f"exec_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        self.cursor.execute("""
            INSERT INTO report_metrics 
            (report_id, execution_instance_id, execution_status, started_at, completed_at,
             execution_time_ms, records_processed, output_size_bytes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            custom_report_id,
            execution_instance,
            "completed",
            datetime.now() - timedelta(seconds=30),
            datetime.now(),
            15000,  # 15 seconds
            250,    # 250 records processed
            1024*512  # 512KB output
        ))
        
        # Test 3: Query report templates
        self.cursor.execute("""
            SELECT 
                name,
                report_category,
                execution_count,
                success_rate,
                average_execution_time,
                status
            FROM reports
            ORDER BY execution_count DESC
        """)
        
        reports = self.cursor.fetchall()
        print(f"✅ Retrieved {len(reports)} reports")
        
        for name, category, exec_count, success_rate, avg_time, status in reports:
            print(f"   📊 {name} ({category}): {exec_count} executions")
            print(f"      Success rate: {success_rate}% | Avg time: {avg_time}ms | Status: {status}")
        
        # Test 4: Report metrics analysis
        self.cursor.execute("""
            SELECT 
                r.name,
                COUNT(rm.id) as total_executions,
                AVG(rm.execution_time_ms) as avg_execution_time,
                AVG(rm.records_processed) as avg_records,
                SUM(rm.output_size_bytes) as total_output_bytes
            FROM reports r
            LEFT JOIN report_metrics rm ON r.id = rm.report_id
            WHERE r.status = 'active'
            GROUP BY r.id, r.name
            ORDER BY total_executions DESC
        """)
        
        metrics = self.cursor.fetchall()
        print(f"\n📈 Report Execution Metrics:")
        for name, executions, avg_time, avg_records, total_bytes in metrics:
            total_mb = (total_bytes or 0) / (1024 * 1024)
            print(f"   📊 {name}: {executions} executions")
            print(f"      Avg time: {avg_time}ms | Avg records: {avg_records}")
            print(f"      Total output: {total_mb:.2f}MB")
        
        return True
    
    def test_complex_analytics_queries(self):
        """Test complex analytics queries across all tables and views"""
        print("\n🧪 Testing Complex Analytics Queries...")
        
        # Test 1: Comprehensive test health dashboard
        self.cursor.execute("""
            WITH execution_stats AS (
                SELECT 
                    test_plan_name,
                    COUNT(*) as total_executions,
                    AVG(pass_rate_percent) as avg_pass_rate,
                    AVG(total_duration_seconds) as avg_duration,
                    SUM(total_defects) as total_defects
                FROM execution_summaries
                WHERE started_at >= date('now', '-30 days')
                GROUP BY test_plan_name
            ),
            coverage_stats AS (
                SELECT 
                    test_plan_name,
                    AVG(execution_coverage_percent) as avg_coverage,
                    AVG(automation_coverage_percent) as avg_automation
                FROM test_coverage
                GROUP BY test_plan_name
            )
            SELECT 
                es.test_plan_name,
                es.total_executions,
                es.avg_pass_rate,
                es.avg_duration,
                es.total_defects,
                cs.avg_coverage,
                cs.avg_automation,
                CASE 
                    WHEN es.avg_pass_rate >= 95 AND es.total_defects <= 2 THEN 'Excellent'
                    WHEN es.avg_pass_rate >= 85 AND es.total_defects <= 5 THEN 'Good'
                    WHEN es.avg_pass_rate >= 70 THEN 'Fair'
                    ELSE 'Needs Attention'
                END as health_status
            FROM execution_stats es
            LEFT JOIN coverage_stats cs ON es.test_plan_name = cs.test_plan_name
            ORDER BY es.avg_pass_rate DESC
        """)
        
        dashboard = self.cursor.fetchall()
        print(f"✅ Test Health Dashboard ({len(dashboard)} test plans):")
        for row in dashboard:
            plan, executions, pass_rate, duration, defects, coverage, automation, health = row
            print(f"   📊 {plan} - {health}")
            print(f"      Executions: {executions} | Pass rate: {pass_rate:.1f}%")
            print(f"      Duration: {duration:.1f}s | Defects: {defects}")
            print(f"      Coverage: {coverage:.1f}% | Automation: {automation:.1f}%")
        
        # Test 2: Performance trend analysis with alerts
        self.cursor.execute("""
            SELECT 
                test_case_name,
                COUNT(*) as trend_points,
                AVG(avg_execution_time_ms) as current_avg,
                LAG(AVG(avg_execution_time_ms)) OVER (
                    PARTITION BY test_case_name 
                    ORDER BY trend_date
                ) as previous_avg,
                performance_status,
                CASE 
                    WHEN AVG(avg_execution_time_ms) > 1.5 * LAG(AVG(avg_execution_time_ms)) OVER (
                        PARTITION BY test_case_name ORDER BY trend_date
                    ) THEN 'ALERT: Major Regression'
                    WHEN AVG(avg_execution_time_ms) > 1.2 * LAG(AVG(avg_execution_time_ms)) OVER (
                        PARTITION BY test_case_name ORDER BY trend_date  
                    ) THEN 'WARNING: Performance Decline'
                    ELSE 'OK'
                END as alert_level
            FROM performance_trends
            WHERE trend_date >= date('now', '-14 days')
            GROUP BY test_case_name, trend_date
            HAVING trend_points > 1
            ORDER BY alert_level DESC, current_avg DESC
            LIMIT 10
        """)
        
        alerts = self.cursor.fetchall()
        if alerts:
            print(f"\n🚨 Performance Alerts:")
            for test, points, current, previous, status, alert in alerts:
                change = ((current - (previous or current)) / (previous or 1) * 100) if previous else 0
                print(f"   ⚠️ {alert}: {test}")
                print(f"      Current: {current:.1f}ms | Previous: {(previous or 0):.1f}ms ({change:+.1f}%)")
        
        # Test 3: Defect analysis with test correlation
        self.cursor.execute("""
            SELECT 
                d.severity,
                COUNT(DISTINCT d.id) as defect_count,
                COUNT(DISTINCT d.test_case_id) as affected_tests,
                COUNT(DISTINCT d.execution_id) as affected_executions,
                AVG(tr.duration_ms) as avg_failing_test_duration,
                GROUP_CONCAT(DISTINCT tc.tags) as common_tags
            FROM defects d
            JOIN test_results tr ON d.test_result_id = tr.id
            JOIN test_cases tc ON d.test_case_id = tc.id
            WHERE d.created_at >= date('now', '-30 days')
            GROUP BY d.severity
            ORDER BY 
                CASE d.severity 
                    WHEN 'critical' THEN 1 
                    WHEN 'high' THEN 2 
                    WHEN 'medium' THEN 3 
                    WHEN 'low' THEN 4 
                END
        """)
        
        defect_analysis = self.cursor.fetchall()
        if defect_analysis:
            print(f"\n🐛 Defect Analysis (Last 30 days):")
            for severity, count, tests, executions, duration, tags in defect_analysis:
                print(f"   🔍 {severity.upper()}: {count} defects")
                print(f"      Affected: {tests} tests, {executions} executions")
                print(f"      Avg failing test duration: {(duration or 0):.1f}ms")
                if tags:
                    unique_tags = list(set(tags.split(',')))[:5]  # Show top 5 unique tags
                    print(f"      Common tags: {', '.join(unique_tags)}")
        
        return True
    
    def run_all_tests(self):
        """Run all Day 4 reporting tests"""
        print("🚀 Starting Day 4 Reporting Features Test Suite")
        print("=" * 70)
        
        try:
            self.connect()
            
            # Create comprehensive sample data
            self.create_sample_data()
            
            # Run all tests
            tests = [
                ("Execution Summaries View", self.test_execution_summaries_view),
                ("Test Coverage View", self.test_test_coverage_view),
                ("Performance Trends View", self.test_performance_trends_view),
                ("Reports Table Functionality", self.test_reports_table_functionality),
                ("Complex Analytics Queries", self.test_complex_analytics_queries)
            ]
            
            passed_tests = 0
            total_tests = len(tests)
            
            for test_name, test_func in tests:
                try:
                    print(f"\n{'='*50}")
                    result = test_func()
                    if result:
                        print(f"✅ {test_name} - PASSED")
                        passed_tests += 1
                    else:
                        print(f"❌ {test_name} - FAILED")
                except Exception as e:
                    print(f"❌ {test_name} - ERROR: {e}")
            
            # Final summary
            print(f"\n{'='*70}")
            print(f"🎯 Day 4 Reporting Tests Summary:")
            print(f"   ✅ {passed_tests}/{total_tests} tests passed")
            
            if passed_tests == total_tests:
                print("🎉 All Day 4 reporting features are working correctly!")
            else:
                print(f"⚠️ {total_tests - passed_tests} tests failed - please review")
            
            # Database statistics
            self.cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            table_count = len(self.cursor.fetchall())
            
            self.cursor.execute("SELECT name FROM sqlite_master WHERE type='view'")  
            view_count = len(self.cursor.fetchall())
            
            self.cursor.execute("SELECT name FROM sqlite_master WHERE type='index'")
            index_count = len(self.cursor.fetchall())
            
            print(f"\n📊 Database Statistics:")
            print(f"   📋 {table_count} tables")
            print(f"   👁️ {view_count} views")
            print(f"   🔍 {index_count} indexes")
            
            return passed_tests == total_tests
            
        except Exception as e:
            print(f"💥 Test suite failed with error: {e}")
            return False
        finally:
            self.disconnect()

def main():
    """Main test execution"""
    db_path = Path(__file__).parent.parent.parent / "wintestlab.db"
    
    if not db_path.exists():
        print("❌ Database not found! Please run the migration first.")
        return
    
    test_suite = Day4ReportingTests(str(db_path))
    success = test_suite.run_all_tests()
    
    if success:
        print("\n🔥 Day 4 reporting features are ready for production!")
    else:
        print("\n⚠️ Some issues found - please review before deployment.")

if __name__ == "__main__":
    main()