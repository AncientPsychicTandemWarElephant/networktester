"""
WinTestLab v7.0 - Dashboard Routes
Executive dashboard and real-time metrics endpoints
"""

import json
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ..models.responses import StandardResponse
from ..dependencies import get_current_authenticated_user, get_database_manager
from ...database.models import User, TestStatus
from ...database.database_manager import DatabaseManager
from ...services.metrics_service import MetricsService

logger = logging.getLogger(__name__)
router = APIRouter()

# Request/Response Models
class DashboardFilter(BaseModel):
    test_suite_id: Optional[int] = None
    test_type: Optional[str] = None
    time_range: str = Field("24h", pattern="^(1h|6h|24h|7d|30d)$")
    refresh_interval: int = Field(300, ge=30, le=3600, description="Refresh interval in seconds")

class AlertThreshold(BaseModel):
    metric: str
    threshold_value: float
    comparison_type: str = Field("greater_than", pattern="^(greater_than|less_than|equals)$")
    severity: str = Field("medium", pattern="^(low|medium|high|critical)$")


@router.get("/overview", response_model=StandardResponse, summary="Get Dashboard Overview")
async def get_dashboard_overview(
    time_range: str = Query("24h", pattern="^(1h|6h|24h|7d|30d)$"),
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """Get executive dashboard overview with key metrics"""
    try:
        metrics_service = MetricsService(db_manager)
        
        # Parse time range
        time_ranges = {
            '1h': timedelta(hours=1),
            '6h': timedelta(hours=6),
            '24h': timedelta(days=1),
            '7d': timedelta(days=7),
            '30d': timedelta(days=30)
        }
        
        time_delta = time_ranges.get(time_range, timedelta(days=1))
        start_time = datetime.now() - time_delta
        
        async with db_manager.get_connection() as conn:
            # Get overall metrics
            dashboard_metrics = await metrics_service.get_dashboard_metrics()
            
            # Get recent test executions
            cursor = await conn.execute("""
                SELECT 
                    COUNT(*) as total_executions,
                    SUM(CASE WHEN status = 'passed' THEN 1 ELSE 0 END) as passed,
                    SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed,
                    SUM(CASE WHEN status = 'skipped' THEN 1 ELSE 0 END) as skipped,
                    AVG(execution_time_ms) as avg_execution_time,
                    MAX(created_at) as last_execution
                FROM test_results 
                WHERE created_at >= ?
            """, (start_time,))
            
            row = await cursor.fetchone()
            
            # Calculate execution metrics
            total_executions = row['total_executions'] or 0
            passed = row['passed'] or 0
            failed = row['failed'] or 0
            skipped = row['skipped'] or 0
            
            execution_metrics = {
                'total_executions': total_executions,
                'passed': passed,
                'failed': failed,
                'skipped': skipped,
                'pass_rate': (passed / total_executions) * 100 if total_executions > 0 else 0,
                'avg_execution_time': row['avg_execution_time'],
                'last_execution': row['last_execution']
            }
            
            # Get test suite status
            cursor = await conn.execute("""
                SELECT 
                    COUNT(*) as total_suites,
                    SUM(CASE WHEN status = 'active' THEN 1 ELSE 0 END) as active_suites,
                    SUM(CASE WHEN status = 'archived' THEN 1 ELSE 0 END) as archived_suites
                FROM test_suites
            """)
            
            suite_row = await cursor.fetchone()
            suite_metrics = {
                'total_suites': suite_row['total_suites'] or 0,
                'active_suites': suite_row['active_suites'] or 0,
                'archived_suites': suite_row['archived_suites'] or 0
            }
            
            # Get recent defects
            cursor = await conn.execute("""
                SELECT 
                    COUNT(*) as total_defects,
                    COUNT(CASE WHEN severity = 'critical' THEN 1 END) as critical,
                    COUNT(CASE WHEN severity = 'high' THEN 1 END) as high,
                    COUNT(CASE WHEN status = 'open' THEN 1 END) as open_defects
                FROM defects 
                WHERE created_at >= ?
            """, (start_time,))
            
            defect_row = await cursor.fetchone()
            defect_metrics = {
                'total_defects': defect_row['total_defects'] or 0,
                'critical_defects': defect_row['critical'] or 0,
                'high_defects': defect_row['high'] or 0,
                'open_defects': defect_row['open_defects'] or 0
            }
            
            # Get system health
            system_health = dashboard_metrics.get('system_health', {})
            
            # Calculate health score
            health_score = 100
            if not system_health.get('database_responsive', True):
                health_score -= 30
            if execution_metrics['pass_rate'] < 80:
                health_score -= 20
            if defect_metrics['critical_defects'] > 0:
                health_score -= 25
            if defect_metrics['open_defects'] > 10:
                health_score -= 15
            
            health_score = max(health_score, 0)
            
            # Generate health status
            if health_score >= 90:
                health_status = 'excellent'
            elif health_score >= 80:
                health_status = 'good'
            elif health_score >= 70:
                health_status = 'fair'
            else:
                health_status = 'poor'
            
            return StandardResponse(
                success=True,
                data={
                    'overview': {
                        'time_range': time_range,
                        'generated_at': datetime.now().isoformat(),
                        'health_score': health_score,
                        'health_status': health_status
                    },
                    'execution_metrics': execution_metrics,
                    'suite_metrics': suite_metrics,
                    'defect_metrics': defect_metrics,
                    'system_health': system_health,
                    'alerts': await _generate_alerts(execution_metrics, defect_metrics, system_health)
                }
            )
            
    except Exception as e:
        logger.error(f"Failed to get dashboard overview: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get dashboard overview: {str(e)}")


@router.get("/real-time-metrics", response_model=StandardResponse, summary="Get Real-Time Metrics")
async def get_real_time_metrics(
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """Get real-time metrics for live dashboard updates"""
    try:
        metrics_service = MetricsService(db_manager)
        
        # Get current metrics
        dashboard_metrics = await metrics_service.get_dashboard_metrics()
        
        async with db_manager.get_connection() as conn:
            # Get active test executions (running tests)
            cursor = await conn.execute("""
                SELECT COUNT(*) as active_executions
                FROM test_results 
                WHERE status = 'running'
            """)
            active_row = await cursor.fetchone()
            
            # Get recent activity (last 5 minutes)
            five_minutes_ago = datetime.now() - timedelta(minutes=5)
            cursor = await conn.execute("""
                SELECT 
                    COUNT(*) as recent_executions,
                    SUM(CASE WHEN status = 'passed' THEN 1 ELSE 0 END) as recent_passed,
                    SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as recent_failed
                FROM test_results 
                WHERE created_at >= ?
            """, (five_minutes_ago,))
            
            recent_row = await cursor.fetchone()
            
            # Get queue depth (pending tests)
            cursor = await conn.execute("""
                SELECT COUNT(*) as pending_tests
                FROM test_results 
                WHERE status = 'pending'
            """)
            queue_row = await cursor.fetchone()
            
            real_time_data = {
                'timestamp': datetime.now().isoformat(),
                'active_executions': active_row['active_executions'] or 0,
                'recent_activity': {
                    'executions_last_5min': recent_row['recent_executions'] or 0,
                    'passed_last_5min': recent_row['recent_passed'] or 0,
                    'failed_last_5min': recent_row['recent_failed'] or 0
                },
                'queue_depth': queue_row['pending_tests'] or 0,
                'system_metrics': dashboard_metrics.get('system_health', {}),
                'current_load': {
                    'cpu_usage': 0.0,  # Would be populated from system monitoring
                    'memory_usage': 0.0,
                    'disk_usage': 0.0
                }
            }
            
            return StandardResponse(
                success=True,
                data=real_time_data
            )
            
    except Exception as e:
        logger.error(f"Failed to get real-time metrics: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get real-time metrics: {str(e)}")


@router.get("/health-indicators", response_model=StandardResponse, summary="Get Health Indicators")
async def get_health_indicators(
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """Get system health indicators and status"""
    try:
        metrics_service = MetricsService(db_manager)
        dashboard_metrics = await metrics_service.get_dashboard_metrics()
        
        async with db_manager.get_connection() as conn:
            # Database health check
            db_start_time = datetime.now()
            await conn.execute("SELECT 1")
            db_response_time = (datetime.now() - db_start_time).total_seconds() * 1000
            
            # Check recent error rates
            one_hour_ago = datetime.now() - timedelta(hours=1)
            cursor = await conn.execute("""
                SELECT 
                    COUNT(*) as total_recent,
                    SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed_recent,
                    SUM(CASE WHEN status = 'error' THEN 1 ELSE 0 END) as error_recent
                FROM test_results 
                WHERE created_at >= ?
            """, (one_hour_ago,))
            
            recent_row = await cursor.fetchone()
            
            total_recent = recent_row['total_recent'] or 0
            error_rate = ((recent_row['failed_recent'] or 0) + (recent_row['error_recent'] or 0)) / total_recent * 100 if total_recent > 0 else 0
            
            # Check for system bottlenecks
            cursor = await conn.execute("""
                SELECT AVG(execution_time_ms) as avg_execution_time
                FROM test_results 
                WHERE created_at >= ? AND status IN ('passed', 'failed')
            """, (one_hour_ago,))
            
            perf_row = await cursor.fetchone()
            avg_execution_time = perf_row['avg_execution_time'] or 0
            
            # Health indicators
            indicators = {
                'database': {
                    'status': 'healthy' if db_response_time < 100 else 'degraded' if db_response_time < 500 else 'unhealthy',
                    'response_time_ms': db_response_time,
                    'threshold_ms': 100
                },
                'error_rate': {
                    'status': 'healthy' if error_rate < 5 else 'warning' if error_rate < 15 else 'critical',
                    'current_rate': error_rate,
                    'threshold': 5.0
                },
                'performance': {
                    'status': 'healthy' if avg_execution_time < 5000 else 'warning' if avg_execution_time < 10000 else 'degraded',
                    'avg_execution_time_ms': avg_execution_time,
                    'threshold_ms': 5000
                },
                'capacity': {
                    'status': 'healthy',  # Would be calculated from actual capacity metrics
                    'utilization_percent': 0.0,
                    'threshold': 80.0
                }
            }
            
            # Overall health status
            statuses = [indicator['status'] for indicator in indicators.values()]
            if 'critical' in statuses or 'unhealthy' in statuses:
                overall_status = 'critical'
            elif 'degraded' in statuses:
                overall_status = 'degraded'
            elif 'warning' in statuses:
                overall_status = 'warning'
            else:
                overall_status = 'healthy'
            
            return StandardResponse(
                success=True,
                data={
                    'overall_status': overall_status,
                    'indicators': indicators,
                    'last_check': datetime.now().isoformat(),
                    'system_info': dashboard_metrics.get('system_health', {})
                }
            )
            
    except Exception as e:
        logger.error(f"Failed to get health indicators: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get health indicators: {str(e)}")


@router.get("/trend-visualizations", response_model=StandardResponse, summary="Get Trend Visualization Data")
async def get_trend_visualizations(
    period: str = Query("7d", pattern="^(24h|7d|30d)$"),
    metrics: List[str] = Query(["execution_rate", "pass_rate", "performance"], description="Metrics to include"),
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """Get trend data formatted for visualization components"""
    try:
        # Parse time period
        periods = {
            '24h': (timedelta(hours=24), 'hour'),
            '7d': (timedelta(days=7), 'day'),
            '30d': (timedelta(days=30), 'day')
        }
        
        time_delta, group_by = periods.get(period, (timedelta(days=7), 'day'))
        start_time = datetime.now() - time_delta
        
        async with db_manager.get_connection() as conn:
            # Build date grouping
            if group_by == 'hour':
                date_format = "strftime('%Y-%m-%d %H:00:00', created_at)"
            else:  # day
                date_format = "DATE(created_at)"
            
            trend_data = {}
            
            # Execution rate trends
            if 'execution_rate' in metrics:
                cursor = await conn.execute(f"""
                    SELECT 
                        {date_format} as period,
                        COUNT(*) as executions
                    FROM test_results 
                    WHERE created_at >= ?
                    GROUP BY {date_format}
                    ORDER BY period ASC
                """, (start_time,))
                
                rows = await cursor.fetchall()
                trend_data['execution_rate'] = [
                    {'period': row['period'], 'value': row['executions']}
                    for row in rows
                ]
            
            # Pass rate trends
            if 'pass_rate' in metrics:
                cursor = await conn.execute(f"""
                    SELECT 
                        {date_format} as period,
                        COUNT(*) as total,
                        SUM(CASE WHEN status = 'passed' THEN 1 ELSE 0 END) as passed
                    FROM test_results 
                    WHERE created_at >= ?
                    GROUP BY {date_format}
                    ORDER BY period ASC
                """, (start_time,))
                
                rows = await cursor.fetchall()
                trend_data['pass_rate'] = [
                    {
                        'period': row['period'], 
                        'value': (row['passed'] / row['total']) * 100 if row['total'] > 0 else 0
                    }
                    for row in rows
                ]
            
            # Performance trends
            if 'performance' in metrics:
                cursor = await conn.execute(f"""
                    SELECT 
                        {date_format} as period,
                        AVG(execution_time_ms) as avg_time
                    FROM test_results 
                    WHERE created_at >= ? AND execution_time_ms IS NOT NULL
                    GROUP BY {date_format}
                    ORDER BY period ASC
                """, (start_time,))
                
                rows = await cursor.fetchall()
                trend_data['performance'] = [
                    {'period': row['period'], 'value': row['avg_time'] or 0}
                    for row in rows
                ]
            
            # Defect trends
            if 'defects' in metrics:
                cursor = await conn.execute(f"""
                    SELECT 
                        {date_format} as period,
                        COUNT(*) as defect_count
                    FROM defects 
                    WHERE created_at >= ?
                    GROUP BY {date_format}
                    ORDER BY period ASC
                """, (start_time,))
                
                rows = await cursor.fetchall()
                trend_data['defects'] = [
                    {'period': row['period'], 'value': row['defect_count']}
                    for row in rows
                ]
            
            return StandardResponse(
                success=True,
                data={
                    'period': period,
                    'group_by': group_by,
                    'start_time': start_time.isoformat(),
                    'trend_data': trend_data,
                    'chart_config': {
                        'time_format': '%Y-%m-%d %H:%M' if group_by == 'hour' else '%Y-%m-%d',
                        'data_points': len(next(iter(trend_data.values()), [])),
                        'metrics_included': metrics
                    }
                }
            )
            
    except Exception as e:
        logger.error(f"Failed to get trend visualizations: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get trend visualizations: {str(e)}")


@router.get("/alerts", response_model=StandardResponse, summary="Get Active Alerts")
async def get_active_alerts(
    severity: Optional[str] = Query(None, pattern="^(low|medium|high|critical)$"),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """Get active system alerts and notifications"""
    try:
        metrics_service = MetricsService(db_manager)
        dashboard_metrics = await metrics_service.get_dashboard_metrics()
        
        alerts = []
        
        # Generate alerts based on current metrics
        execution_summary = dashboard_metrics.get('execution_summary', {})
        defects = dashboard_metrics.get('defects', {})
        system_health = dashboard_metrics.get('system_health', {})
        
        # Pass rate alerts
        pass_rate = execution_summary.get('pass_rate_24h', 0)
        if pass_rate < 50:
            alerts.append({
                'id': 'pass_rate_critical',
                'type': 'performance',
                'severity': 'critical',
                'title': 'Critical Pass Rate',
                'message': f'Pass rate is critically low at {pass_rate:.1f}%',
                'created_at': datetime.now().isoformat(),
                'threshold': 50.0,
                'current_value': pass_rate
            })
        elif pass_rate < 80:
            alerts.append({
                'id': 'pass_rate_warning',
                'type': 'performance',
                'severity': 'medium',
                'title': 'Low Pass Rate',
                'message': f'Pass rate is below threshold at {pass_rate:.1f}%',
                'created_at': datetime.now().isoformat(),
                'threshold': 80.0,
                'current_value': pass_rate
            })
        
        # Critical defect alerts
        critical_defects = defects.get('critical_count', 0)
        if critical_defects > 0:
            alerts.append({
                'id': 'critical_defects',
                'type': 'quality',
                'severity': 'high',
                'title': 'Critical Defects Found',
                'message': f'{critical_defects} critical defects require immediate attention',
                'created_at': datetime.now().isoformat(),
                'threshold': 0,
                'current_value': critical_defects
            })
        
        # System health alerts
        if not system_health.get('database_responsive', True):
            alerts.append({
                'id': 'database_issue',
                'type': 'system',
                'severity': 'high',
                'title': 'Database Performance Issue',
                'message': 'Database response time is above acceptable threshold',
                'created_at': datetime.now().isoformat(),
                'details': system_health
            })
        
        # Performance alerts
        avg_execution_time = execution_summary.get('avg_execution_time', 0)
        if avg_execution_time > 10000:  # 10 seconds
            alerts.append({
                'id': 'slow_execution',
                'type': 'performance',
                'severity': 'medium',
                'title': 'Slow Test Execution',
                'message': f'Average execution time is {avg_execution_time:.0f}ms',
                'created_at': datetime.now().isoformat(),
                'threshold': 10000,
                'current_value': avg_execution_time
            })
        
        # Filter by severity if specified
        if severity:
            alerts = [alert for alert in alerts if alert['severity'] == severity]
        
        # Sort by severity and limit results
        severity_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
        alerts.sort(key=lambda x: severity_order.get(x['severity'], 4))
        alerts = alerts[:limit]
        
        return StandardResponse(
            success=True,
            data={
                'alerts': alerts,
                'total_alerts': len(alerts),
                'severity_breakdown': {
                    'critical': len([a for a in alerts if a['severity'] == 'critical']),
                    'high': len([a for a in alerts if a['severity'] == 'high']),
                    'medium': len([a for a in alerts if a['severity'] == 'medium']),
                    'low': len([a for a in alerts if a['severity'] == 'low'])
                },
                'generated_at': datetime.now().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"Failed to get active alerts: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get active alerts: {str(e)}")


async def _generate_alerts(execution_metrics: Dict[str, Any], defect_metrics: Dict[str, Any], 
                         system_health: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Generate alerts based on current metrics"""
    alerts = []
    
    # Pass rate alerts
    pass_rate = execution_metrics.get('pass_rate', 0)
    if pass_rate < 80:
        severity = 'critical' if pass_rate < 50 else 'high' if pass_rate < 70 else 'medium'
        alerts.append({
            'type': 'pass_rate',
            'severity': severity,
            'message': f'Pass rate is {pass_rate:.1f}% (below 80% threshold)',
            'metric_value': pass_rate,
            'threshold': 80
        })
    
    # Critical defect alerts
    critical_defects = defect_metrics.get('critical_defects', 0)
    if critical_defects > 0:
        alerts.append({
            'type': 'critical_defects',
            'severity': 'high',
            'message': f'{critical_defects} critical defects found',
            'metric_value': critical_defects,
            'threshold': 0
        })
    
    # System health alerts
    if not system_health.get('database_responsive', True):
        alerts.append({
            'type': 'system_health',
            'severity': 'medium',
            'message': 'Database performance degraded',
            'details': system_health
        })
    
    return alerts