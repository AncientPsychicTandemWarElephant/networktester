"""
WinTestLab v7.0 - Metrics Collection Service
Background service for collecting and aggregating test execution metrics
"""

import logging
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
import json
from dataclasses import asdict

from ..database.models import ReportMetric, TestStatus, TestType
from ..database.database_manager import DatabaseManager
from ..core.reliability import with_retry, handle_errors

logger = logging.getLogger(__name__)

class MetricsCollectionError(Exception):
    """Metrics collection specific errors"""
    pass

class MetricsService:
    """Service for collecting and aggregating test execution metrics"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
        self._collection_interval = 300  # 5 minutes
        self._running = False
        
    async def start_collection(self):
        """Start background metrics collection"""
        self._running = True
        logger.info("Starting metrics collection service")
        
        while self._running:
            try:
                await self.collect_metrics()
                await asyncio.sleep(self._collection_interval)
            except Exception as e:
                logger.error(f"Metrics collection error: {str(e)}")
                await asyncio.sleep(60)  # Short delay on error
    
    async def stop_collection(self):
        """Stop background metrics collection"""
        self._running = False
        logger.info("Stopping metrics collection service")
    
    @with_retry(max_attempts=3)
    async def collect_metrics(self):
        """Collect all types of metrics"""
        try:
            logger.debug("Starting metrics collection cycle")
            
            # Collect different types of metrics
            await asyncio.gather(
                self.collect_execution_metrics(),
                self.collect_performance_metrics(),
                self.collect_coverage_metrics(),
                self.collect_quality_metrics(),
                return_exceptions=True
            )
            
            logger.debug("Metrics collection cycle completed")
            
        except Exception as e:
            logger.error(f"Failed to collect metrics: {str(e)}")
            raise MetricsCollectionError(f"Metrics collection failed: {str(e)}")
    
    async def collect_execution_metrics(self):
        """Collect test execution metrics"""
        try:
            async with self.db_manager.get_connection() as conn:
                # Get execution stats for the last hour
                one_hour_ago = datetime.now() - timedelta(hours=1)
                
                cursor = await conn.execute("""
                    SELECT 
                        COUNT(*) as total_executions,
                        SUM(CASE WHEN status = 'passed' THEN 1 ELSE 0 END) as passed,
                        SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed,
                        SUM(CASE WHEN status = 'skipped' THEN 1 ELSE 0 END) as skipped,
                        AVG(execution_time_ms) as avg_execution_time,
                        MAX(execution_time_ms) as max_execution_time,
                        MIN(execution_time_ms) as min_execution_time
                    FROM test_results 
                    WHERE created_at >= ?
                """, (one_hour_ago,))
                
                row = await cursor.fetchone()
                if row and row['total_executions'] > 0:
                    metrics = {
                        'timestamp': datetime.now(),
                        'period': '1h',
                        'total_executions': row['total_executions'],
                        'passed': row['passed'],
                        'failed': row['failed'],
                        'skipped': row['skipped'],
                        'pass_rate': (row['passed'] / row['total_executions']) * 100,
                        'avg_execution_time': row['avg_execution_time'],
                        'max_execution_time': row['max_execution_time'],
                        'min_execution_time': row['min_execution_time']
                    }
                    
                    await self._store_aggregated_metric('execution_summary', metrics)
                    
        except Exception as e:
            logger.error(f"Failed to collect execution metrics: {str(e)}")
    
    async def collect_performance_metrics(self):
        """Collect performance and resource usage metrics"""
        try:
            async with self.db_manager.get_connection() as conn:
                # Get performance trends
                cursor = await conn.execute("""
                    SELECT 
                        test_type,
                        AVG(execution_time_ms) as avg_time,
                        PERCENTILE_90(execution_time_ms) as p90_time,
                        PERCENTILE_95(execution_time_ms) as p95_time,
                        COUNT(*) as execution_count,
                        DATE(created_at) as execution_date
                    FROM test_results 
                    WHERE created_at >= DATE('now', '-7 days')
                    GROUP BY test_type, DATE(created_at)
                    ORDER BY execution_date DESC
                """)
                
                rows = await cursor.fetchall()
                
                for row in rows:
                    performance_metrics = {
                        'timestamp': datetime.now(),
                        'test_type': row['test_type'],
                        'execution_date': row['execution_date'],
                        'avg_execution_time': row['avg_time'],
                        'p90_execution_time': row.get('p90_time', row['avg_time']),
                        'p95_execution_time': row.get('p95_time', row['avg_time']),
                        'execution_count': row['execution_count'],
                        'performance_trend': await self._calculate_performance_trend(
                            row['test_type'], row['avg_time']
                        )
                    }
                    
                    await self._store_aggregated_metric('performance_trend', performance_metrics)
                    
        except Exception as e:
            logger.error(f"Failed to collect performance metrics: {str(e)}")
    
    async def collect_coverage_metrics(self):
        """Collect test coverage metrics"""
        try:
            async with self.db_manager.get_connection() as conn:
                # Get coverage by test suite/module
                cursor = await conn.execute("""
                    SELECT 
                        ts.name as test_suite,
                        COUNT(DISTINCT tc.id) as total_test_cases,
                        COUNT(DISTINCT CASE WHEN tr.status = 'passed' THEN tc.id END) as passed_test_cases,
                        COUNT(DISTINCT CASE WHEN tr.status = 'failed' THEN tc.id END) as failed_test_cases,
                        COUNT(DISTINCT CASE WHEN tr.created_at >= DATE('now', '-1 day') THEN tc.id END) as recent_executions
                    FROM test_suites ts
                    LEFT JOIN test_cases tc ON ts.id = tc.test_suite_id
                    LEFT JOIN test_results tr ON tc.id = tr.test_case_id
                    GROUP BY ts.id, ts.name
                """)
                
                rows = await cursor.fetchall()
                
                for row in rows:
                    total = row['total_test_cases'] or 1  # Avoid division by zero
                    coverage_metrics = {
                        'timestamp': datetime.now(),
                        'test_suite': row['test_suite'],
                        'total_test_cases': row['total_test_cases'],
                        'passed_test_cases': row['passed_test_cases'],
                        'failed_test_cases': row['failed_test_cases'],
                        'coverage_percentage': (row['passed_test_cases'] / total) * 100,
                        'execution_frequency': row['recent_executions'],
                        'coverage_trend': await self._calculate_coverage_trend(row['test_suite'])
                    }
                    
                    await self._store_aggregated_metric('coverage_analysis', coverage_metrics)
                    
        except Exception as e:
            logger.error(f"Failed to collect coverage metrics: {str(e)}")
    
    async def collect_quality_metrics(self):
        """Collect quality and reliability metrics"""
        try:
            async with self.db_manager.get_connection() as conn:
                # Get defect density and quality indicators
                cursor = await conn.execute("""
                    SELECT 
                        DATE(tr.created_at) as execution_date,
                        COUNT(*) as total_tests,
                        COUNT(DISTINCT CASE WHEN d.id IS NOT NULL THEN tr.id END) as tests_with_defects,
                        COUNT(DISTINCT d.id) as total_defects,
                        AVG(CASE WHEN tr.status = 'passed' THEN 1.0 ELSE 0.0 END) as pass_rate,
                        COUNT(DISTINCT CASE WHEN d.severity = 'critical' THEN d.id END) as critical_defects,
                        COUNT(DISTINCT CASE WHEN d.severity = 'high' THEN d.id END) as high_defects
                    FROM test_results tr
                    LEFT JOIN defects d ON tr.id = d.test_result_id
                    WHERE tr.created_at >= DATE('now', '-30 days')
                    GROUP BY DATE(tr.created_at)
                    ORDER BY execution_date DESC
                """)
                
                rows = await cursor.fetchall()
                
                for row in rows:
                    total_tests = row['total_tests'] or 1
                    quality_metrics = {
                        'timestamp': datetime.now(),
                        'execution_date': row['execution_date'],
                        'total_tests': row['total_tests'],
                        'defect_density': (row['total_defects'] / total_tests) * 100,
                        'pass_rate': row['pass_rate'] * 100,
                        'quality_score': await self._calculate_quality_score(
                            row['pass_rate'], row['total_defects'], total_tests
                        ),
                        'critical_defects': row['critical_defects'],
                        'high_defects': row['high_defects'],
                        'reliability_trend': await self._calculate_reliability_trend(row['pass_rate'])
                    }
                    
                    await self._store_aggregated_metric('quality_analysis', quality_metrics)
                    
        except Exception as e:
            logger.error(f"Failed to collect quality metrics: {str(e)}")
    
    async def get_dashboard_metrics(self) -> Dict[str, Any]:
        """Get current dashboard metrics"""
        try:
            async with self.db_manager.get_connection() as conn:
                metrics = {}
                
                # Current execution stats
                cursor = await conn.execute("""
                    SELECT 
                        COUNT(*) as total_executions,
                        SUM(CASE WHEN status = 'passed' THEN 1 ELSE 0 END) as passed,
                        SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed,
                        AVG(execution_time_ms) as avg_execution_time
                    FROM test_results 
                    WHERE created_at >= DATE('now', '-1 day')
                """)
                
                row = await cursor.fetchone()
                if row:
                    total = row['total_executions'] or 1
                    metrics['execution_summary'] = {
                        'total_executions_24h': row['total_executions'],
                        'passed_24h': row['passed'],
                        'failed_24h': row['failed'],
                        'pass_rate_24h': (row['passed'] / total) * 100,
                        'avg_execution_time': row['avg_execution_time']
                    }
                
                # Active test suites
                cursor = await conn.execute("""
                    SELECT COUNT(*) as active_suites
                    FROM test_suites 
                    WHERE status = 'active'
                """)
                row = await cursor.fetchone()
                metrics['test_suites'] = {'active_count': row['active_suites'] if row else 0}
                
                # Recent defects
                cursor = await conn.execute("""
                    SELECT 
                        COUNT(*) as total_defects,
                        COUNT(CASE WHEN severity = 'critical' THEN 1 END) as critical_count,
                        COUNT(CASE WHEN status = 'open' THEN 1 END) as open_count
                    FROM defects 
                    WHERE created_at >= DATE('now', '-7 days')
                """)
                row = await cursor.fetchone()
                if row:
                    metrics['defects'] = {
                        'total_week': row['total_defects'],
                        'critical_count': row['critical_count'],
                        'open_count': row['open_count']
                    }
                
                # System health indicators
                metrics['system_health'] = await self._get_system_health()
                
                return metrics
                
        except Exception as e:
            logger.error(f"Failed to get dashboard metrics: {str(e)}")
            raise MetricsCollectionError(f"Failed to retrieve dashboard metrics: {str(e)}")
    
    async def get_trend_analysis(self, metric_type: str, period_days: int = 30) -> List[Dict[str, Any]]:
        """Get trend analysis for specific metric type"""
        try:
            async with self.db_manager.get_connection() as conn:
                
                if metric_type == 'execution_trends':
                    cursor = await conn.execute("""
                        SELECT 
                            DATE(created_at) as date,
                            COUNT(*) as executions,
                            SUM(CASE WHEN status = 'passed' THEN 1 ELSE 0 END) as passed,
                            AVG(execution_time_ms) as avg_time
                        FROM test_results 
                        WHERE created_at >= DATE('now', '-{} days')
                        GROUP BY DATE(created_at)
                        ORDER BY date ASC
                    """.format(period_days))
                    
                elif metric_type == 'performance_trends':
                    cursor = await conn.execute("""
                        SELECT 
                            DATE(created_at) as date,
                            test_type,
                            AVG(execution_time_ms) as avg_time,
                            COUNT(*) as execution_count
                        FROM test_results 
                        WHERE created_at >= DATE('now', '-{} days')
                        GROUP BY DATE(created_at), test_type
                        ORDER BY date ASC, test_type
                    """.format(period_days))
                    
                elif metric_type == 'quality_trends':
                    cursor = await conn.execute("""
                        SELECT 
                            DATE(tr.created_at) as date,
                            COUNT(*) as total_tests,
                            COUNT(DISTINCT d.id) as defects,
                            AVG(CASE WHEN tr.status = 'passed' THEN 1.0 ELSE 0.0 END) as pass_rate
                        FROM test_results tr
                        LEFT JOIN defects d ON tr.id = d.test_result_id
                        WHERE tr.created_at >= DATE('now', '-{} days')
                        GROUP BY DATE(tr.created_at)
                        ORDER BY date ASC
                    """.format(period_days))
                
                else:
                    raise MetricsCollectionError(f"Unknown metric type: {metric_type}")
                
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]
                
        except Exception as e:
            logger.error(f"Failed to get trend analysis: {str(e)}")
            raise MetricsCollectionError(f"Failed to retrieve trend analysis: {str(e)}")
    
    async def calculate_coverage_percentage(self, test_suite_id: Optional[int] = None) -> float:
        """Calculate test coverage percentage"""
        try:
            async with self.db_manager.get_connection() as conn:
                if test_suite_id:
                    cursor = await conn.execute("""
                        SELECT 
                            COUNT(DISTINCT tc.id) as total_cases,
                            COUNT(DISTINCT CASE WHEN tr.status = 'passed' THEN tc.id END) as covered_cases
                        FROM test_cases tc
                        LEFT JOIN test_results tr ON tc.id = tr.test_case_id
                        WHERE tc.test_suite_id = ?
                    """, (test_suite_id,))
                else:
                    cursor = await conn.execute("""
                        SELECT 
                            COUNT(DISTINCT tc.id) as total_cases,
                            COUNT(DISTINCT CASE WHEN tr.status = 'passed' THEN tc.id END) as covered_cases
                        FROM test_cases tc
                        LEFT JOIN test_results tr ON tc.id = tr.test_case_id
                    """)
                
                row = await cursor.fetchone()
                if row and row['total_cases'] > 0:
                    return (row['covered_cases'] / row['total_cases']) * 100
                return 0.0
                
        except Exception as e:
            logger.error(f"Failed to calculate coverage: {str(e)}")
            return 0.0
    
    async def _store_aggregated_metric(self, metric_type: str, data: Dict[str, Any]):
        """Store aggregated metric data"""
        try:
            async with self.db_manager.get_connection() as conn:
                await conn.execute("""
                    INSERT INTO aggregated_metrics (
                        metric_type, data, created_at
                    ) VALUES (?, ?, ?)
                """, (metric_type, json.dumps(data, default=str), datetime.now()))
                await conn.commit()
                
        except Exception as e:
            logger.error(f"Failed to store aggregated metric: {str(e)}")
    
    async def _calculate_performance_trend(self, test_type: str, current_time: float) -> str:
        """Calculate performance trend (improving/declining/stable)"""
        try:
            async with self.db_manager.get_connection() as conn:
                cursor = await conn.execute("""
                    SELECT AVG(execution_time_ms) as avg_time
                    FROM test_results 
                    WHERE test_type = ? 
                    AND created_at >= DATE('now', '-14 days')
                    AND created_at < DATE('now', '-7 days')
                """, (test_type,))
                
                row = await cursor.fetchone()
                if row and row['avg_time']:
                    previous_avg = row['avg_time']
                    change_percent = ((current_time - previous_avg) / previous_avg) * 100
                    
                    if change_percent < -5:
                        return 'improving'
                    elif change_percent > 5:
                        return 'declining'
                    else:
                        return 'stable'
                
                return 'unknown'
                
        except Exception as e:
            logger.error(f"Failed to calculate performance trend: {str(e)}")
            return 'unknown'
    
    async def _calculate_coverage_trend(self, test_suite: str) -> str:
        """Calculate coverage trend"""
        try:
            # Simplified trend calculation
            current_coverage = await self.calculate_coverage_percentage()
            
            # For now, return stable - would need historical data for real trend
            if current_coverage >= 80:
                return 'good'
            elif current_coverage >= 60:
                return 'moderate'
            else:
                return 'needs_improvement'
                
        except Exception as e:
            logger.error(f"Failed to calculate coverage trend: {str(e)}")
            return 'unknown'
    
    async def _calculate_quality_score(self, pass_rate: float, defects: int, total_tests: int) -> float:
        """Calculate overall quality score"""
        try:
            # Quality score based on pass rate, defect density, and test coverage
            pass_score = pass_rate * 100  # 0-100
            defect_penalty = min((defects / total_tests) * 100, 50)  # Max 50 point penalty
            coverage_bonus = min(await self.calculate_coverage_percentage() * 0.1, 10)  # Max 10 point bonus
            
            quality_score = max(pass_score - defect_penalty + coverage_bonus, 0)
            return min(quality_score, 100)  # Cap at 100
            
        except Exception as e:
            logger.error(f"Failed to calculate quality score: {str(e)}")
            return 0.0
    
    async def _calculate_reliability_trend(self, current_pass_rate: float) -> str:
        """Calculate reliability trend"""
        try:
            if current_pass_rate >= 0.95:
                return 'excellent'
            elif current_pass_rate >= 0.85:
                return 'good'
            elif current_pass_rate >= 0.70:
                return 'moderate'
            else:
                return 'poor'
                
        except Exception as e:
            logger.error(f"Failed to calculate reliability trend: {str(e)}")
            return 'unknown'
    
    async def _get_system_health(self) -> Dict[str, Any]:
        """Get system health indicators"""
        try:
            async with self.db_manager.get_connection() as conn:
                # Check database responsiveness
                start_time = datetime.now()
                await conn.execute("SELECT 1")
                db_response_time = (datetime.now() - start_time).total_seconds() * 1000
                
                # Get database size
                cursor = await conn.execute("SELECT page_count * page_size as size FROM pragma_page_count(), pragma_page_size()")
                row = await cursor.fetchone()
                db_size_mb = (row['size'] / 1024 / 1024) if row else 0
                
                return {
                    'database_responsive': db_response_time < 100,  # Under 100ms
                    'database_response_time_ms': db_response_time,
                    'database_size_mb': db_size_mb,
                    'timestamp': datetime.now().isoformat()
                }
                
        except Exception as e:
            logger.error(f"Failed to get system health: {str(e)}")
            return {
                'database_responsive': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }